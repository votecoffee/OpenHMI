"""Parent-owned integration of trusted JSON workers with audited HMI actions."""

from contextlib import contextmanager
import logging

from fastapi import HTTPException

from .screens import enabled, expanded_controls
from .script_host import ScriptHost, WorkerBusy, WorkerCallFailed, WorkerUnavailable


class ScriptActions:
    def __init__(self, path, application, *, call_timeout=5):
        self.host = ScriptHost(path, call_timeout=call_timeout)
        self.application = application
        self._catalog = ()
        self._error = None

    def start(self):
        try:
            self.host.start()
            catalog = self.host.status()['actions']
            if {item['name'] for item in catalog}.intersection(
                    item['name'] for item in self.application.actions(include_workers=False)):
                raise ValueError('Worker action conflicts with an existing action')
            self._catalog = tuple((item['name'], item['label']) for item in catalog)
            self._error = None
        except Exception:
            self._error = 'Worker startup unavailable; check the runtime log'
            logging.exception('Python computation worker startup failed')
            # Faulted hosts already reap their child. A catalog conflict must too.
            if self.host.status()['phase'] == 'ready':
                self.host.close()

    def actions(self):
        # Retain the configured catalog after a fault so bindings stay identifiable.
        return [dict(name=name, label=label) for name, label in self._catalog]

    def has_action(self, name):
        return any(action == name for action, _ in self._catalog)

    def status(self):
        return {**self.host.status(), 'catalog': self.actions(), 'startup_error': self._error}

    def close(self):
        self.host.close()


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
        values = application.driver.snapshot()
        for control in matches:
            principal = security.require(http, 'runtime.operate', control.get('security_groups', []))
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
        if not scripts.has_action(name):
            raise HTTPException(404, 'Python computation action is unavailable')

        @contextmanager
        def dispatch_guard(worker_request_id):
            with project_guard():
                current, current_controls = authorize()
                if current != identity or current_controls != controls:
                    raise HTTPException(409, 'Project or operator identity changed before worker dispatch')
                ticket.dispatch(worker_request_id=worker_request_id,
                                active_revision=identity[0]['active_revision'], control_ids=controls)
                yield

        try:
            result = scripts.host.invoke(name, {'control_ids': controls, 'operation_id': ticket.id},
                                         identity[0], dispatch_guard=dispatch_guard)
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
            # Returned JSON is never interpreted as a tag write or command.
            return {'ok': True, 'result': result}

    return activity.run(http, 'python_action', request.control_id or name,
                        {'action': name, 'control_id': request.control_id, 'worker': True}, execute)
