"""Spawned trusted Python computation endpoint; no HMI services are imported."""

import importlib.util
import hashlib
from pathlib import Path
import sys
import time

from .script_protocol import (ActionDefinition, Failure, Invoke, Ready, Result,
                              CommandProposal, CommandResult, StartupError, Stop, Stopped, encode)
from .script_transport import receive_message, send_message


def propose_command(command, value=None):
    """Return this from a declared action; only the parent may submit the command."""
    return CommandProposal(command=command, value=value)


class WorkerRegistry:
    def __init__(self):
        self._actions = {}

    def register_action(self, name, label, callback, *, read_tags=None, commands=None):
        action = ActionDefinition(name=name, label=label, read_tags=[] if read_tags is None else read_tags,
                                  commands=[] if commands is None else commands)
        if name in self._actions or len(self._actions) >= 100 or not callable(callback):
            raise ValueError('Invalid or duplicate worker action')
        self._actions[name] = (action, callback)


def worker_main(connection, path, source_sha256=None):
    connection.setblocking(False)
    try:
        registry = WorkerRegistry()
        try:
            spec = importlib.util.spec_from_file_location('openhmi_worker_handlers', path)
            if spec is None or spec.loader is None:
                raise ValueError('Unable to load worker module')
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            if source_sha256 is None:
                spec.loader.exec_module(module)
            else:
                source = Path(path).read_bytes()
                if hashlib.sha256(source).hexdigest() != source_sha256:
                    raise ValueError('Worker source identity changed')
                # Compile the verified bytes, not a timestamp-based bytecode cache.
                exec(compile(source, path, 'exec'), module.__dict__)
            module.register_worker(registry)
            actions = dict(registry._actions)
            send_message(connection, Ready(version=1, kind='ready',
                         actions=[item[0] for item in actions.values()]), deadline=time.monotonic() + 2)
        except BaseException:
            send_message(connection, StartupError(version=1, kind='startup_error'),
                         deadline=time.monotonic() + 2)
            return
        while True:
            request = receive_message(connection)
            if isinstance(request, Stop):
                send_message(connection, Stopped(version=1, kind='stopped'), deadline=time.monotonic() + 2)
                return
            if not isinstance(request, Invoke):
                return
            if request.action not in actions:
                response = Failure(version=1, kind='failure', request_id=request.request_id,
                                   code='unknown_action')
            else:
                try:
                    value = actions[request.action][1](request.payload, request.context.model_dump())
                except BaseException:
                    response = Failure(version=1, kind='failure', request_id=request.request_id,
                                       code='handler_error')
                else:
                    try:
                        if isinstance(value, CommandProposal):
                            if value.command not in actions[request.action][0].commands:
                                raise ValueError('Command was not declared for this action')
                            response = CommandResult(version=1, kind='command_result',
                                request_id=request.request_id, command=value.command, value=value.value)
                        else:
                            response = Result(version=1, kind='result', request_id=request.request_id, value=value)
                        # Include encoding/byte-size errors in the invalid-result response.
                        encode(response)
                    except (ValueError, TypeError, RecursionError, UnicodeError):
                        response = Failure(version=1, kind='failure', request_id=request.request_id,
                                           code='invalid_result')
            send_message(connection, response, deadline=time.monotonic() + 2)
    except (OSError, EOFError, ValueError, TimeoutError):
        pass
    finally:
        connection.close()
