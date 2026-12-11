"""Data-only source transfer contract; preparation does not contact a server."""
import base64
from typing import Literal
from pydantic import Field, model_validator
from .control_models_base import StrictModel
from .project_source import ProjectSource, MAX_SOURCE, MAX_IMAGES, read_source_files

MAX_SOURCE_REQUEST = MAX_SOURCE * 2 + MAX_IMAGES * 4 // 3 + 1024 * 1024


class SourceRequest(StrictModel):
    project_instance: str = Field(pattern=r'^[a-f0-9]{32}$')
    expected_revision: int = Field(ge=1, le=9223372036854775807)
    source: ProjectSource
    images: dict[str, str] = Field(default_factory=dict, max_length=1000)
    reason: str = Field(min_length=1, max_length=1000, pattern=r'\S')
    reconciliation: Literal['strict', 'merge'] = 'strict'
    choices: dict[str, Literal['local', 'current']] = Field(default_factory=dict, max_length=20000)

    @model_validator(mode='after')
    def merge_requirements(self):
        if self.reconciliation == 'merge' and (self.source.version < 2 or self.source.base_project is None):
            raise ValueError('Three-way reconciliation requires a source v2/v3 base snapshot')
        if self.reconciliation == 'strict' and self.choices:
            raise ValueError('Conflict choices require merge reconciliation')
        return self


def prepare_source_request(directory, project_instance, reason, expected_revision=None, *, reconciliation='strict', choices=None):
    source, images = read_source_files(directory)
    return SourceRequest(project_instance=project_instance,
                         expected_revision=source.base_revision if expected_revision is None else expected_revision,
                         source=source, reason=reason,
                         reconciliation=reconciliation, choices={} if choices is None else choices,
                         images={key: base64.b64encode(raw).decode('ascii') for key, raw in images.items()})
