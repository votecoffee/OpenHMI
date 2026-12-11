"""Read-only PLC workflow position; no inferred completion or command contract."""
from typing import Literal
from pydantic import Field, model_validator
from .control_models_base import StrictModel, ControlBase


class WorkflowStep(StrictModel):
    id: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,59}$')
    value: int = Field(ge=-2147483648, le=2147483647)
    label: str = Field(min_length=1, max_length=100)


class WorkflowControl(ControlBase):
    kind: Literal['workflow']
    tag: str = Field(min_length=1, max_length=200)
    orientation: Literal['vertical', 'horizontal'] = 'vertical'
    steps: list[WorkflowStep] = Field(min_length=2, max_length=32)

    @model_validator(mode='after')
    def unique_steps(self):
        if len({step.id for step in self.steps}) != len(self.steps) or len({step.value for step in self.steps}) != len(self.steps):
            raise ValueError('Workflow step identities and codes must be unique')
        return self
