"""Optional cached status and explicit, audited computation-worker recovery."""

from contextlib import contextmanager
from fastapi import HTTPException, Request

from .operations_routes import can_view
from .script_contracts import WorkerRecoveryRequest, WorkerStatus


def add_script_routes(app, scripts, security, store, activity, commands):
    def snapshot():
        return WorkerStatus(project_instance=app.state.project_instance,
                            active_revision=store.snapshot()['active_revision'], **scripts.status()).model_dump()

    @app.get('/api/python-worker', response_model=WorkerStatus)
    def python_worker(request: Request):
        can_view(security, request, 'diagnostics.view')
        return snapshot()

    @contextmanager
    def project_guard():
        if not commands.lock.acquire(timeout=0.1):
            raise HTTPException(409, 'Project is busy; worker recovery was not queued or its confirmation was discarded')
        try:
            yield
        finally:
            commands.lock.release()

    @app.post('/api/python-worker/restart', response_model=WorkerStatus)
    def restart_worker(body: WorkerRecoveryRequest, request: Request):
        def authorize():
            user = security.require(request, 'project.edit')
            if body.project_instance != app.state.project_instance or body.expected_revision != store.snapshot()['active_revision']:
                raise HTTPException(409, 'Project changed. Refresh diagnostics before worker recovery.')
            return (user.name, user.provider, tuple(sorted(user.groups))) if user else None

        def recover(ticket):
            with project_guard():
                identity = authorize()

            @contextmanager
            def spawn_guard(attempt):
                with project_guard():
                    if authorize() != identity:
                        raise HTTPException(409, 'Operator identity changed before worker recovery')
                    ticket.dispatch(attempt=attempt, source_sha256=scripts.status()['source_sha256'])
                    yield

            scripts.recover(body.expected_attempts, spawn_guard)
            with project_guard():
                if authorize() != identity:
                    raise HTTPException(409, 'Operator identity changed; worker recovery confirmation was discarded')
                ticket.confirm(verification='worker_ready', attempt=scripts.status()['attempts'])
                return snapshot()

        return activity.run(request, 'python_worker_restart', 'selected_worker',
                            body.model_dump(), recover)
