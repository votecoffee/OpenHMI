"""Single-flight computation worker ownership; no automatic request replay."""

import math
from copy import deepcopy
from contextlib import nullcontext
import re
import multiprocessing
from pathlib import Path
import socket
from threading import Event, Lock
import time
import uuid

from .script_protocol import (CommandProposal, CommandResult, Failure, Invoke, ProtocolError, Ready, Result,
                              StartupError, Stop, Stopped, encode)
from .script_transport import WorkerCancelled, receive_message, send_message
from .script_worker import worker_main


class WorkerBusy(RuntimeError):
    pass


class WorkerUnavailable(RuntimeError):
    pass


class WorkerCallFailed(RuntimeError):
    def __init__(self, code, request_id, *, uncertain):
        super().__init__(code)
        self.code, self.request_id, self.uncertain = code, request_id, uncertain


class ScriptHost:
    """Explicitly started worker for trusted JSON functions, not legacy app callbacks.

    One call at a time; additional callers are rejected without a queue. Restarts
    are explicit and lifetime-budgeted. A failed call is never resubmitted.
    """
    def __init__(self, path, *, startup_timeout=5.0, call_timeout=5.0,
                 restart_limit=2, backoff=0.25):
        for value, maximum in ((startup_timeout, 300), (call_timeout, 300), (backoff, 30)):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= maximum:
                raise ValueError('Worker duration is outside its finite positive range')
        if type(restart_limit) is not int or not 0 <= restart_limit <= 10:
            raise ValueError('Worker restart limit must be between zero and ten')
        self.path = Path(path).resolve()
        self.startup_timeout, self.call_timeout = startup_timeout, call_timeout
        self.restart_limit, self.backoff = restart_limit, backoff
        self._gate, self._state_lock, self._closing = Lock(), Lock(), Event()
        self._process = self._connection = None
        self._state = dict(phase='stopped', actions=[], attempts=0, error=None,
                           request_id=None, retry_at=0.0)

    def status(self):
        """Cached host state only; status viewing performs no I/O or restart."""
        with self._state_lock:
            return {**self._state, 'actions': deepcopy(self._state['actions'])}

    def _update(self, **values):
        with self._state_lock:
            self._state.update(values)

    def _acquire(self):
        if not self._gate.acquire(blocking=False):
            raise WorkerBusy('Worker operation already in progress')

    def _dispose(self, *, graceful=False):
        if self._connection is not None:
            self._connection.close()
            self._connection = None
        process = self._process
        if process is not None:
            if process.pid is None:
                process.close()
                self._process = None
                return
            if graceful:
                process.join(0.25)
            if process.is_alive():
                process.terminate()
            process.join(0.5)
            if process.is_alive():
                process.kill()
                process.join(0.5)
            if process.is_alive():
                # Retain ownership; do not spawn a replacement over a live process.
                raise WorkerUnavailable('Worker process could not be reaped')
            process.close()
            self._process = None

    def _fault(self, code):
        attempts = self.status()['attempts']
        self._update(phase='fault', actions=[], request_id=None, error=code,
                     retry_at=time.monotonic() + min(30.0, self.backoff * 2 ** max(0, attempts - 1)))
        self._dispose()

    def start(self, *, source_sha256=None, spawn_guard=None):
        if source_sha256 is not None and (not isinstance(source_sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', source_sha256)):
            raise ValueError('Invalid worker source identity')
        self._acquire()
        child = None
        guard_accepted = spawn_guard is None
        try:
            status = self.status()
            if self._closing.is_set():
                raise WorkerUnavailable('Worker host is closed')
            if self._process is not None:
                raise WorkerUnavailable('Worker process is already owned')
            if status['attempts'] >= self.restart_limit + 1:
                raise WorkerUnavailable('Worker restart budget exhausted')
            if time.monotonic() < status['retry_at']:
                raise WorkerUnavailable('Worker restart backoff is active')
            self._update(phase='starting', attempts=status['attempts'] + 1, error=None)
            deadline = time.monotonic() + self.startup_timeout
            try:
                self._connection, child = socket.socketpair()
                self._connection.setblocking(False)
                process = multiprocessing.get_context('spawn').Process(
                    target=worker_main, args=(child, str(self.path), source_sha256) if source_sha256 else (child, str(self.path)), daemon=True,
                    name='OpenHMI-Python-worker')
                self._process = process
                with spawn_guard(status['attempts'] + 1) if spawn_guard is not None else nullcontext():
                    guard_accepted = True
                    process.start()
                child.close()
                child = None
                message = receive_message(self._connection, deadline=deadline,
                                          cancelled=self._closing.is_set)
                if isinstance(message, StartupError):
                    raise WorkerUnavailable('Worker module initialization failed')
                if not isinstance(message, Ready):
                    raise ProtocolError('Expected worker ready message')
                self._update(phase='ready', actions=[action.model_dump() for action in message.actions],
                             retry_at=0.0)
            except BaseException:
                if not guard_accepted:
                    self._dispose()
                    self._update(**status)
                else:
                    self._fault('startup_failed')
                raise
        finally:
            if child is not None:
                child.close()
            self._gate.release()

    def invoke(self, action, payload, context, *, cancel=None, dispatch_guard=None):
        request = Invoke(version=1, kind='invoke', request_id=uuid.uuid4().hex,
                         action=action, payload=payload, context=context)
        encode(request)  # Reject invalid/oversized input before touching the worker.
        self._acquire()
        try:
            if self._closing.is_set() or self.status()['phase'] != 'ready':
                raise WorkerUnavailable('Worker is not ready')
            if action not in {item['name'] for item in self.status()['actions']}:
                raise KeyError(action)
            cancelled = lambda: self._closing.is_set() or (cancel is not None and cancel.is_set())
            if cancelled():
                raise WorkerCallFailed('cancelled', request.request_id, uncertain=False)
            deadline = time.monotonic() + self.call_timeout
            self._update(phase='busy', request_id=request.request_id)
            sending = False
            try:
                # Parent-only authorization/journal guard covers send, not the
                # potentially hung callback. The child never receives this hook.
                with dispatch_guard(request.request_id) if dispatch_guard is not None else nullcontext():
                    sending = True
                    send_message(self._connection, request, deadline=deadline, cancelled=cancelled)
                response = receive_message(self._connection, deadline=deadline, cancelled=cancelled)
                if not isinstance(response, (Result, CommandResult, Failure)) or response.request_id != request.request_id:
                    raise ProtocolError('Worker reply is not correlated with request')
                if isinstance(response, CommandResult):
                    declaration = next(item for item in self.status()['actions'] if item['name'] == action)
                    if response.command not in declaration.get('commands', []):
                        raise ProtocolError('Worker proposed an undeclared command')
            except (OSError, EOFError, ValueError, TimeoutError, WorkerCancelled) as error:
                if not sending:
                    self._update(phase='ready', request_id=None)
                    raise
                code = ('cancelled' if isinstance(error, WorkerCancelled) else
                        'deadline' if isinstance(error, TimeoutError) else 'transport_failed')
                self._fault(code)
                raise WorkerCallFailed(code, request.request_id, uncertain=True) from error
            except BaseException:
                if not sending:
                    self._update(phase='ready', request_id=None)
                    raise
                self._fault('interrupted')
                raise
            self._update(phase='ready', request_id=None)
            if isinstance(response, Failure):
                raise WorkerCallFailed(response.code, request.request_id, uncertain=True)
            if isinstance(response, CommandResult):
                return CommandProposal(command=response.command, value=response.value)
            return response.value
        finally:
            self._gate.release()

    def close(self):
        self._closing.set()
        if not self._gate.acquire(timeout=2):
            raise WorkerBusy('Worker shutdown still waiting for owned operation')
        try:
            graceful = False
            try:
                if self._connection is not None and self.status()['phase'] == 'ready':
                    deadline = time.monotonic() + 0.5
                    send_message(self._connection, Stop(version=1, kind='stop'), deadline=deadline)
                    graceful = isinstance(receive_message(self._connection, deadline=deadline), Stopped)
            except (OSError, EOFError, ValueError, TimeoutError):
                pass
            finally:
                self._dispose(graceful=graceful)
                self._update(phase='closed', actions=[], request_id=None)
        finally:
            self._gate.release()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *_):
        self.close()
