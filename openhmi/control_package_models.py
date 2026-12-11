"""Versioned data-only fragments; never contain runtime or account records."""
from typing import Annotated, Literal
from pydantic import Field, model_validator
from .project_models import Control, FaceplateDefinition, Language
from .canvas_models import CanvasLayout
from .control_models_base import StrictModel

MAX_PACKAGE = 16 * 1024 * 1024
MAX_REQUEST = MAX_PACKAGE + 4 * 1024 * 1024
Alias = Annotated[str,Field(min_length=1,max_length=361)]
Group = Annotated[str,Field(min_length=1,max_length=100)]


class TagRequirement(StrictModel):
    type: Literal['boolean', 'integer', 'number', 'string', 'struct']
    members: dict[str, Literal['boolean','integer','number','string']] = Field(default_factory=dict, max_length=500)
    udt_type: str = Field(default='', max_length=100)


class ControlPackage(StrictModel):
    format: Literal['openhmi.controls']
    version: int = Field(ge=1, le=1)
    controls: list[Control] = Field(max_length=100)
    layout: CanvasLayout | None = None
    faceplates: list[FaceplateDefinition] = Field(default_factory=list, max_length=100)
    languages: list[Language] = Field(default_factory=list, max_length=30)
    tags: dict[str, TagRequirement] = Field(default_factory=dict, max_length=5000)
    security_groups: list[str] = Field(default_factory=list, max_length=100)
    connections: list[str] = Field(default_factory=list, max_length=64)
    images: dict[str, str] = Field(default_factory=dict, max_length=8)

    @model_validator(mode='after')
    def consistent(self):
        ids = [control.id for control in self.controls]
        if len(ids) != len(set(ids)) or (self.layout and self.layout.boxes.keys() != set(ids)):
            raise ValueError('Package control IDs/layout are inconsistent')
        if not ids and not (self.layout and self.layout.decorations):
            raise ValueError('Select at least one control or decoration')
        for values in ([item.id for item in self.faceplates], [item.code for item in self.languages], self.security_groups, self.connections):
            if len(values) != len(set(values)):
                raise ValueError('Duplicate package dependency')
        if any(not key or len(key) > 361 for key in self.tags) or any(not item or len(item) > 100 for item in self.security_groups):
            raise ValueError('Package dependency name exceeds limits')
        if any(not name or len(name)>60 for name in self.connections):
            raise ValueError('Invalid package connection dependency')
        return self


class PackageExport(StrictModel):
    project_instance: str = Field(pattern=r'^[a-f0-9]{32}$')
    expected_revision: int = Field(ge=1, le=9223372036854775807)
    screen: str = Field(default='overview', max_length=60)
    selected_ids: list[str] = Field(min_length=1, max_length=190)


class PackageImport(StrictModel):
    project_instance: str = Field(pattern=r'^[a-f0-9]{32}$')
    expected_revision: int = Field(ge=1, le=9223372036854775807)
    package: ControlPackage
    screen: str = Field(default='overview', max_length=60)
    tags: dict[Alias, Alias] = Field(default_factory=dict, max_length=5000)
    security_groups: dict[Group, Group] = Field(default_factory=dict, max_length=100)
    connections: dict[Group, Group] = Field(default_factory=dict, max_length=64)
    x: int = Field(default=0, ge=0, le=4096)
    y: int = Field(default=0, ge=0, le=4096)


class MissingDependency(StrictModel):
    kind: Literal['tag','security_group','connection']
    source: Alias
    target: Alias
    expected_type: Literal['boolean','integer','number','string','struct'] | None = None


class PackagePreview(StrictModel):
    project_instance: str = Field(pattern=r'^[a-f0-9]{32}$')
    draft_revision: int = Field(ge=1,le=9223372036854775807)
    ready: bool
    unresolved: list[MissingDependency] = Field(max_length=5164)
    control_count: int = Field(ge=0,le=100)
    image_count: int = Field(ge=0,le=8)

    @model_validator(mode='after')
    def coherent(self):
        if self.ready != (not self.unresolved):
            raise ValueError('Inconsistent package preview')
        return self
