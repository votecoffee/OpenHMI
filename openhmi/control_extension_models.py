"""Saved, data-only requirements and explicit legacy control migrations."""
from typing import Literal

from pydantic import Field

from .control_models_base import StrictModel
from .control_extension_registry import extension_requirement, migrate_control_properties


class NumericStepperRequirement(StrictModel):
    id: Literal['openhmi.numeric-stepper']
    contract_version: int = Field(ge=1, le=1)
    revision: int = Field(ge=1, le=1)


class LedDisplayRequirement(StrictModel):
    id: Literal['openhmi.led-display']
    contract_version: int = Field(ge=1, le=1)
    revision: int = Field(ge=1, le=1)


def led_display_requirement() -> LedDisplayRequirement:
    return LedDisplayRequirement.model_validate(extension_requirement('led_display'))


def numeric_stepper_requirement() -> NumericStepperRequirement:
    return NumericStepperRequirement.model_validate(extension_requirement('stepper'))


def migrate_numeric_stepper_properties(properties):
    """Unversioned legacy -> revision 1; never replace an explicit requirement.

    No migrations from numbered revisions exist yet. Canonical model validation
    rejects unsupported requirements and unknown fields after this data-only step.
    """
    return migrate_control_properties('stepper', properties)
