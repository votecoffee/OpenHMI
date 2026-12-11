"""Public, data-only contracts for explicitly reviewed control registrations.

This module deliberately provides no package discovery, import hook or installer.
Saved project controls continue to use the canonical strict discriminated union.
"""
from typing import Literal

from pydantic import Field

from .control_models_base import StrictModel
from .control_models_inputs import NumericStepperControl
from .control_models_readouts import LedDisplayControl
from .control_extension_registry import extension_manifest, extension_kinds


class ControlExtensionManifest(StrictModel):
    contract_version: int = Field(ge=1, le=1)
    id: str = Field(pattern=r'^[a-z][a-z0-9.-]{1,99}$')
    revision: int = Field(ge=1)
    kind: str = Field(min_length=1, max_length=100)
    component: str = Field(min_length=1, max_length=100)
    label: str = Field(min_length=1, max_length=100)
    binding_fields: list[str] = Field(max_length=100)
    write_fields: list[str] = Field(max_length=100)
    services: list[Literal['quality', 'security', 'localization', 'protected-write', 'udt']]
    editor_fields: list[str] = Field(max_length=100)
    default_values: dict[str, int | float | str | bool] = Field(max_length=100)


NUMERIC_STEPPER_EXTENSION = ControlExtensionManifest.model_validate(extension_manifest('stepper'))
_MODELS = {'stepper': NumericStepperControl, 'led_display': LedDisplayControl}


def control_extension_contract(kind: str) -> dict:
    manifest = ControlExtensionManifest.model_validate(extension_manifest(kind)).model_dump()
    return {'manifest': manifest, 'schema': _MODELS[kind].model_json_schema()}


def control_extension_contracts() -> list[dict]:
    return [control_extension_contract(kind) for kind in extension_kinds()]


def validate_control_extension(kind: str, properties: dict) -> dict:
    extension_manifest(kind)  # Reject unknown registrations before model lookup.
    return _MODELS[kind].model_validate(properties).model_dump()


def control_extension_dependencies(kind: str, properties: dict) -> list[str]:
    control = validate_control_extension(kind, properties)
    return list(dict.fromkeys(control[field] for field in extension_manifest(kind)['binding_fields'] if control[field]))


def numeric_stepper_contract() -> dict:
    """Return independent metadata and the actual saved-property JSON schema."""
    return control_extension_contract('stepper')


def validate_numeric_stepper(properties: dict) -> dict:
    """Normalize legacy/default values through the canonical saved model."""
    return validate_control_extension('stepper', properties)


def numeric_stepper_dependencies(properties: dict) -> list[str]:
    """List declared tag dependencies in stable order, without acquiring data."""
    return control_extension_dependencies('stepper', properties)
