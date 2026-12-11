"""Browser document and static registrations; application resource ownership stays in server."""
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def add_web_routes(app, web: Path):
    @app.get("/", include_in_schema=False)
    @app.get("/runtime", include_in_schema=False)
    @app.get("/alarms", include_in_schema=False)
    @app.get("/recipes", include_in_schema=False)
    @app.get("/recipe-editor", include_in_schema=False)
    @app.get('/security', include_in_schema=False)
    @app.get('/projects', include_in_schema=False)
    @app.get('/activity', include_in_schema=False)
    @app.get('/diagnostics', include_in_schema=False)
    @app.get('/commands', include_in_schema=False)
    @app.get('/revisions', include_in_schema=False)
    @app.get('/control-packages', include_in_schema=False)
    @app.get('/source-preview', include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(web / "index.html")

    app.mount("/static", StaticFiles(directory=web), name="static")
