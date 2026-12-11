"""Protected, size-bounded portable control package endpoints."""
import json
import sqlite3
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from .control_package_models import MAX_REQUEST, PackageExport, PackageImport, PackagePreview
from .control_package_service import ControlPackages
from .projects import RevisionConflict


def add_control_package_routes(app,store,images,security,validate):
    service=ControlPackages(store,images,security,validate)
    router=APIRouter(prefix='/api/control-packages')

    async def invoke(http,model,callback):
        security.require(http,'project.edit')
        raw=bytearray()
        async for chunk in http.stream():
            if len(raw)+len(chunk)>MAX_REQUEST:
                raise HTTPException(413,'Control package request exceeds 20 MiB')
            raw.extend(chunk)
        try:
            data=json.loads(raw)
            json.dumps(data,allow_nan=False)
            body=model.model_validate(data)
            if body.project_instance != app.state.project_instance:
                raise HTTPException(409,'A different project is open. Refresh before transferring controls.')
            return await run_in_threadpool(callback,body)
        except RevisionConflict as error:
            raise HTTPException(409,str(error)) from error
        except ValidationError as error:
            raise HTTPException(422,'Control package schema is invalid') from error
        except sqlite3.Error as error:
            raise HTTPException(503,'Control package storage is unavailable; no package was staged') from error
        except (ValueError,TypeError,KeyError,RecursionError,OSError) as error:
            raise HTTPException(422,'Invalid control package: '+str(error)[:500]) from error

    @router.post('/export')
    async def export(http:Request):
        result=await invoke(http,PackageExport,service.export)
        return Response(result,media_type='application/json',headers={
            'Content-Disposition':'attachment; filename="openhmi-controls.json"','Cache-Control':'no-store'})

    @router.post('/preview',response_model=PackagePreview)
    async def preview(http:Request):
        result=await invoke(http,PackageImport,service.preview)
        return {**result,'project_instance':app.state.project_instance}

    @router.post('/import')
    async def stage(http:Request):
        result=await invoke(http,PackageImport,service.stage)
        return {**result,'project_instance':app.state.project_instance}

    app.include_router(router)
