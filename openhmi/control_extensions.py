"""Public, data-only contracts for explicitly reviewed control registrations.

This module deliberately provides no package discovery, import hook or installer.
Saved project controls continue to use the canonical strict discriminated union.
"""
from typing import Literal

from pydantic import Field

from .control_models_base import StrictModel
from .control_models_inputs import NumericStepperControl


class ControlExtensionManifest(StrictModel):
    contract_version: int = Field(ge=1, le=1)
    id: str = Field(pattern=r'^[a-z][a-z0-9.-]{1,99}$')
    revision: int = Field(ge=1)
    kind: str = Field(min_length=1, max_length=100)
    component: str = Field(min_length=1, max_length=100)
    binding_fields: list[str] = Field(max_length=100)
    write_fields: list[str] = Field(max_length=100)
    services: list[Literal['quality', 'security', 'localization', 'protected-write', 'udt']]


NUMERIC_STEPPER_EXTENSION = ControlExtensionManifest(
    contract_version=1, id='openhmi.numeric-stepper', revision=1,
    kind='stepper', component='NumericStepper',
    binding_fields=['tag', 'minimum_tag', 'maximum_tag', 'visible_tag', 'enabled_tag', 'color_tag'],
    write_fields=['tag'],
    services=['quality', 'security', 'localization', 'protected-write', 'udt'],
)


def numeric_stepper_contract() -> dict:
    """Return independent metadata and the actual saved-property JSON schema."""
    return {'manifest': NUMERIC_STEPPER_EXTENSION.model_dump(),
            'schema': NumericStepperControl.model_json_schema()}


def validate_numeric_stepper(properties: dict) -> dict:
    """Normalize legacy/default values through the canonical saved model."""
    return NumericStepperControl.model_validate(properties).model_dump()


def numeric_stepper_dependencies(properties: dict) -> list[str]:
    """List declared tag dependencies in stable order, without acquiring data."""
    control = validate_numeric_stepper(properties)
    return list(dict.fromkeys(control[field] for field in
                              NUMERIC_STEPPER_EXTENSION.binding_fields if control[field]))
