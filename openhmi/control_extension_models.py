"""Saved, data-only requirements and explicit legacy control migrations."""
from typing import Literal

from pydantic import Field

from .control_models_base import StrictModel


class NumericStepperRequirement(StrictModel):
    id: Literal['openhmi.numeric-stepper']
    contract_version: int = Field(ge=1, le=1)
    revision: int = Field(ge=1, le=1)


def numeric_stepper_requirement() -> NumericStepperRequirement:
    return NumericStepperRequirement(id='openhmi.numeric-stepper', contract_version=1, revision=1)


def migrate_numeric_stepper_properties(properties):
    """Unversioned legacy -> revision 1; never replace an explicit requirement.

    No migrations from numbered revisions exist yet. Canonical model validation
    rejects unsupported requirements and unknown fields after this data-only step.
    """
    if isinstance(properties, dict) and 'extension' not in properties:
        return {**properties, 'extension': numeric_stepper_requirement().model_dump()}
    return properties
