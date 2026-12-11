"""Optional, protected, read-only computation-worker status."""

from fastapi import Request

from .operations_routes import can_view


def add_script_routes(app, scripts, security):
    @app.get('/api/python-worker')
    def python_worker(request: Request):
        can_view(security, request, 'diagnostics.view')
        return scripts.status()
