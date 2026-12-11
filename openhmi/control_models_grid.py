"""A bounded, typed live-tag dataset; no query language or mutable cells."""
from typing import Literal
from pydantic import Field, model_validator, model_serializer
from .control_models_base import StrictModel, ControlBase


class TagGridRow(StrictModel):
    id: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,59}$')
    label: str = Field(min_length=1, max_length=100)
    tag: str = Field(min_length=1, max_length=200)
    value_type: Literal['number', 'boolean', 'string'] = 'number'
    decimals: int = Field(default=1, ge=0, le=6)
    unit: str = Field(default='', max_length=30)


class TagGridColumn(StrictModel):
    key: Literal['name', 'value', 'quality', 'unit', 'tag']
    label: str = Field(min_length=1, max_length=60)


def default_columns():
    return [TagGridColumn(key=key, label=label) for key, label in [('name', 'Name'), ('value', 'Value'), ('quality', 'Quality')]]


class TagGridControl(ControlBase):
    kind: Literal['tag_grid']
    page_size: int = Field(default=10, ge=1, le=50)
    rows: list[TagGridRow] = Field(min_length=1, max_length=200)
    search_enabled: bool = False
    sort_enabled: bool = False
    export_enabled: bool = False
    columns: list[TagGridColumn] = Field(default_factory=default_columns, min_length=3, max_length=5)

    @model_serializer(mode='wrap')
    def serialize(self, handler):
        data = handler(self)
        if not self.search_enabled:
            data.pop('search_enabled', None)  # Preserve pre-search project/source hashes.
        if not self.sort_enabled:
            data.pop('sort_enabled', None)
        if not self.export_enabled:
            data.pop('export_enabled', None)
        if self.columns == default_columns():
            data.pop('columns', None)  # Preserve existing grid source hashes.
        return data

    @model_validator(mode='after')
    def unique_rows(self):
        if len({row.id for row in self.rows}) != len(self.rows):
            raise ValueError('Grid row identities must be unique')
        keys = [column.key for column in self.columns]
        if len(set(keys)) != len(keys) or not {'name', 'value', 'quality'} <= set(keys):
            raise ValueError('Grid columns require unique Name, Value and Quality keys')
        return self
