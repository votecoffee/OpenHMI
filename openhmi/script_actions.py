"""Parent-owned integration of trusted JSON workers with audited HMI actions."""

from contextlib import contextmanager
import logging
import hashlib
from threading import Lock
import time

from fastapi import HTTPException
from pydantic import ValidationError

from .screens import enabled, expanded_controls
from .script_host import ScriptHost, WorkerBusy, WorkerCallFailed, WorkerUnavailable
from .script_protocol import CommandProposal, ProtocolError
from .script_commands import submit_proposal
from .script_samples import capture_samples


class ScriptActions:
    def __init__(self, path, application, *, call_timeout=5):
        self.host = ScriptHost(path, call_timeout=call_timeout)
        self.application = application
        self._catalog = ()
        self._error = None
        self._source_sha256 = None
        self._recovery_error = None
        self._recovery_gate = Lock()

    def _digest(self):
        if not self.host.path.is_file():
            raise ValueError('Worker source must be a regular file')
        with self.host.path.open('rb') as source:
            return hashlib.file_digest(source, 'sha256').hexdigest()

    def _accept_catalog(self):
        catalog = tuple((item['name'], item['label'], tuple(item.get('read_tags', [])), tuple(item.get('commands', [])))
                        for item in self.host.status()['actions'])
        if {item[0] for item in catalog}.intersection(item['name'] for item in self.application.actions(include_workers=False)):
            raise ValueError('Worker action conflicts with an existing action')
        if self._catalog and sorted(self._catalog) != sorted(catalog):
            raise ValueError('Worker action catalog changed')
        self._catalog = catalog

    def start(self):
        try:
            self._source_sha256 = self._digest()
            self.host.start(source_sha256=self._source_sha256)
            self._accept_catalog()
            self._error = None
        except Exception:
            self._error = 'Worker startup unavailable; check the runtime log'
            logging.exception('Python computation worker startup failed')
            # Faulted hosts already reap their child. A catalog conflict must too.
            if self.host.status()['phase'] == 'ready':
                self.host.close()

    def actions(self):
        # Retain the configured catalog after a fault so bindings stay identifiable.
        return [dict(name=name, label=label) for name, label, _, _ in self._catalog]

    def read_tags(self, name):
        return next((tags for action, _, tags, _ in self._catalog if action == name), ())

    def commands(self, name):
        return next((commands for action, _, _, commands in self._catalog if action == name), ())

    def has_action(self, name):
        return any(action == name for action, _, _, _ in self._catalog)

    def status(self):
        state = self.host.status()
        remaining = max(0, self.host.restart_limit + 1 - state['attempts'])
        delay = max(0.0, min(30.0, state['retry_at'] - time.monotonic()))
        catalog = [dict(name=name, label=label, read_tags=list(tags), commands=list(commands))
                   for name, label, tags, commands in self._catalog]
        return {**state, 'catalog': catalog, 'startup_error': self._error,
                'source_sha256': self._source_sha256, 'recovery_error': self._recovery_error,
                'restart_limit': self.host.restart_limit, 'remaining_attempts': remaining,
                'retry_after_seconds': delay,
                'can_restart': bool(state['phase'] == 'fault' and remaining and not delay
                                    and self._source_sha256 and not self._recovery_error
                                    and not self._recovery_gate.locked())}

    def recover(self, expected_attempts, spawn_guard):
        if not self._recovery_gate.acquire(blocking=False):
            raise HTTPException(409, 'Python worker recovery is already in progress')
        try:
            state = self.status()
            if state['attempts'] != expected_attempts or state['phase'] != 'fault':
                raise HTTPException(409, 'Worker state changed. Refresh diagnostics before recovery.')
            if not state['remaining_attempts'] or state['retry_after_seconds'] > 0 or not self._source_sha256 or self._recovery_error:
                raise HTTPException(409, 'Worker recovery is unavailable. Refresh diagnostics or restart the reviewed runtime.')
            try:
                unchanged = self._digest() == self._source_sha256
            except (OSError, ValueError):
                unchanged = False
            if not unchanged:
                self._recovery_error = 'Selected source changed or is unavailable; relaunch the runtime after reviewing it.'
                raise HTTPException(409, self._recovery_error)
            try:
                self.host.start(source_sha256=self._source_sha256, spawn_guard=spawn_guard)
                self._accept_catalog()
            except (WorkerUnavailable, WorkerBusy, OSError, ValueError, TimeoutError) as error:
                if self.host.status()['phase'] == 'ready':
                    self.host.close()
                    self._recovery_error = 'Worker catalog changed; relaunch the runtime after review.'
                raise HTTPException(503, 'Worker recovery did not complete. Review diagnostics and Activity before another attempt.') from error
            self._error = None
        finally:
            self._recovery_gate.release()

    def close(self):
        self.host.close()

    def invoke(self, *args, **kwargs):
        # Keep actions out until recovery has accepted the complete catalog.
        if not self._recovery_gate.acquire(blocking=False):
            raise WorkerBusy('Worker action or recovery already in progress')
        try:
            return self.host.invoke(*args, **kwargs)
        finally:
            self._recovery_gate.release()


def run_script_action(app, name, request, http, store, application, security,
                      activity, commands, *, expected_revision=None):
    scripts = application.script_actions

    @contextmanager
    def project_guard():
        # Do not queue a Python dispatch/completion behind a blocked PLC command
        # or Apply. A rejected completion keeps the dispatched outcome uncertain.
        # Tolerate the ordinary short command-poll critical section, but do not
        # let a stalled command consume the worker call/shutdown budget.
        if not commands.lock.acquire(timeout=0.1):
            raise HTTPException(409, 'Project is busy; Python action was not queued or its result was discarded')
        try:
            yield
        finally:
            commands.lock.release()

    def authorize():
        state = store.snapshot()
        if expected_revision is not None and expected_revision != state['active_revision']:
            raise HTTPException(409, 'The applied project changed. Review the updated button before trying again.')
        matches = [control for control in expanded_controls(state['active'])
                   if control.get('action') == name and control.get('mode', 'python') == 'python'
                   and (request.control_id is None or control['id'] == request.control_id)]
        if not matches:
            raise HTTPException(404, 'Action is not bound to this active control')
        principal = None
        for control in matches:
            principal = security.require(http, 'runtime.operate', control.get('security_groups', []))
        values = application.driver.snapshot()
        for control in matches:
            if not enabled(control, values):
                raise HTTPException(423, 'Control is disabled by its tag bindings')
        context = dict(project_instance=app.state.project_instance, active_revision=state['active_revision'],
                       user=principal.name if principal else None,
                       groups=sorted(principal.groups) if principal else [])
        # Provider matters even though the worker receives only the public snapshot.
        identity = (context, principal.provider if principal else None)
        return identity, [control['id'] for control in matches]

    def execute(ticket):
        with project_guard():
            identity, controls = authorize()
            # A request-time cached copy, not a worker-owned subscription or PLC read.
            # Keep values out of identity equality: they may legitimately change
            # while a computation is running. Project/operator fences still apply.
            tags = scripts.read_tags(name)
            snapshot = capture_samples(application.driver, tags) if tags else None
        if not scripts.has_action(name):
            raise HTTPException(404, 'Python computation action is unavailable')

        @contextmanager
        def dispatch_guard(worker_request_id):
            with project_guard():
                current, current_controls = authorize()
                if current != identity or current_controls != controls:
                    raise HTTPException(409, 'Project or operator identity changed before worker dispatch')
                inputs = ({'read_tags': list(tags), 'snapshot_captured_at': snapshot['captured_at']}
                          if snapshot is not None else {})
                ticket.dispatch(worker_request_id=worker_request_id,
                                active_revision=identity[0]['active_revision'], control_ids=controls, **inputs)
                yield

        try:
            payload = {'control_ids': controls, 'operation_id': ticket.id}
            if snapshot is not None:
                payload['tag_snapshot'] = snapshot
            result = scripts.invoke(name, payload,
                                         identity[0], dispatch_guard=dispatch_guard)
        except (ProtocolError, ValidationError) as error:
            raise HTTPException(413, 'Python worker input exceeds the bounded JSON contract; no action was dispatched') from error
        except WorkerBusy as error:
            raise HTTPException(409, 'Python worker is busy; no additional action was queued') from error
        except WorkerUnavailable as error:
            raise HTTPException(503, 'Python worker is unavailable; check its status before retrying') from error
        except WorkerCallFailed as error:
            raise HTTPException(503, f'Python worker call failed ({error.code}); request {error.request_id}') from error
        with project_guard():
            current, current_controls = authorize()
            if current != identity or current_controls != controls:
                raise HTTPException(409, 'Project or operator identity changed; worker result was discarded')
            ticket.confirm(verification='worker_returned')
            if isinstance(result, CommandProposal):
                submitted = submit_proposal(result, scripts.commands(name), http, security,
                                            application.driver.project, commands, ticket)
                return {**submitted, 'result': result.value}
            # Ordinary returned JSON is never interpreted as a tag write or command.
            return {'ok': True, 'result': result}

    return activity.run(http, 'python_action', request.control_id or name,
                        {'action': name, 'control_id': request.control_id, 'worker': True}, execute)
