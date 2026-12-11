"""Source candidate computation over the existing ID-aware three-way rules."""
from fastapi import HTTPException
from pydantic import ValidationError
from .project_models import Project
from .project_diff import merge_project


def source_candidate(request, current, authorize, validate):
    details = {'conflicts': [], 'diagnostics': []}
    if request.reconciliation == 'merge':
        result = merge_project(request.source.base_project.model_dump(), request.source.project.model_dump(),
                               current.model_dump(), request.choices)
        details['conflicts'] = result['conflicts']
        details['changes'] = result['changes']
        if not result['complete']:
            return None, details
        try:
            candidate = Project.model_validate(result['project'])
        except ValidationError as error:
            details['diagnostics'] = [dict(code='source.merge.schema', severity='error', file='project.openhmi.json',
                                          location=list(item['loc']), message=item['msg'])
                                      for item in error.errors(include_input=False, include_url=False)]
            return None, details
    else:
        candidate = request.source.project
    authorize(candidate, current)
    try:
        validate(candidate, supplied_images=request.source.assets)
    except HTTPException as error:
        if request.reconciliation != 'merge' or error.status_code != 422:
            raise
        details['diagnostics'] = [dict(code='source.merge.binding', severity='error', file='project.openhmi.json', message=str(error.detail))]
        return None, details
    return candidate, details
