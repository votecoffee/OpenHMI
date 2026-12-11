"""A bounded, typed live-tag dataset; no query language or mutable cells."""
from typing import Literal
from pydantic import Field, model_validator
from .control_models_base import StrictModel, ControlBase


class TagGridRow(StrictModel):
    id: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,59}$')
    label: str = Field(min_length=1, max_length=100)
    tag: str = Field(min_length=1, max_length=200)
    value_type: Literal['number', 'boolean', 'string'] = 'number'
    decimals: int = Field(default=1, ge=0, le=6)
    unit: str = Field(default='', max_length=30)


class TagGridControl(ControlBase):
    kind: Literal['tag_grid']
    page_size: int = Field(default=10, ge=1, le=50)
    rows: list[TagGridRow] = Field(min_length=1, max_length=200)

    @model_validator(mode='after')
    def unique_rows(self):
        if len({row.id for row in self.rows}) != len(self.rows):
            raise ValueError('Grid row identities must be unique')
        return self
