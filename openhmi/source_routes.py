"""Bounded, authorized source preview and audited draft-only staging."""
import sqlite3
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .project_source import read_json
from .source_transfer import SourceRequest, MAX_SOURCE_REQUEST
from .source_reconciliation import SourceReconciliation, checked_images
from .projects import RevisionConflict


def add_source_routes(app, store, security, validate, activity):
    service = SourceReconciliation(store, validate)
    router = APIRouter(prefix='/api/project/source')

    async def receive(http):
        security.require(http, 'project.edit')
        raw = bytearray()
        async for chunk in http.stream():
            if len(raw) + len(chunk) > MAX_SOURCE_REQUEST:
                raise HTTPException(413, 'Source transfer exceeds its byte limit')
            raw.extend(chunk)
        try:
            body = SourceRequest.model_validate(read_json(bytes(raw), max_bytes=MAX_SOURCE_REQUEST))
        except (ValueError, TypeError, RecursionError) as error:
            raise HTTPException(422, 'Source request schema or JSON is invalid') from error
        if body.project_instance != app.state.project_instance:
            raise HTTPException(409, 'A different project is open; refresh before source reconciliation')
        return body

    def authorize(http, candidate, current):
        principal = security.require(http, 'project.edit')
        if candidate.identity_publication != current.identity_publication:
            security.require(http, 'security.manage')
        return (principal.name, principal.provider) if principal else ('unsecured-simulation', 'simulation')

    def invoke(body, http, *, stage=False):
        def operation(ticket=None):
            try:
                images = checked_images(body)
                with store._lock:
                    guard = lambda candidate, current: authorize(http, candidate, current)
                    preview = service.preview(body, images, guard)
                    if not stage:
                        return {**preview, 'project_instance': app.state.project_instance}
                    if not preview['ready']:
                        raise RevisionConflict('Resolve source conflicts and validation diagnostics before staging')
                    actor = authorize(http, body.source.project, body.source.project)
                    ticket.dispatch(candidate_hash=preview['candidate_hash'])
                    result = service.stage(body, images, guard, actor)
                    ticket.confirm(**result)
                    return {**result, 'project_instance': app.state.project_instance}
            except RevisionConflict as error:
                raise HTTPException(409, str(error)) from error
            except sqlite3.Error as error:
                raise HTTPException(503, 'Source staging storage failed; verify draft and operation status before retrying') from error
            except (ValueError, OSError, KeyError, TypeError, RecursionError) as error:
                raise HTTPException(422, 'Invalid source: ' + str(error)[:500]) from error

        if stage:
            return activity.run(http, 'project_source_stage', body.source.project_id,
                dict(expected_revision=body.expected_revision, base_revision=body.source.base_revision,
                     base_hash=body.source.base_hash, reason=body.reason,
                     source_version=body.source.version, secret_references=body.source.secret_references,
                     reconciliation=body.reconciliation, choices=body.choices), operation)
        return operation()

    async def respond(http, *, stage=False):
        try:
            body = await receive(http)
            result = await run_in_threadpool(lambda: invoke(body, http, stage=stage))
            return JSONResponse(result, headers={'Cache-Control': 'private, no-store'})
        except HTTPException as error:
            error.headers = {**(error.headers or {}), 'Cache-Control': 'private, no-store'}
            raise

    @router.post('/preview')
    async def preview(http: Request):
        return await respond(http)

    @router.post('/stage')
    async def stage(http: Request):
        return await respond(http, stage=True)

    app.include_router(router)
