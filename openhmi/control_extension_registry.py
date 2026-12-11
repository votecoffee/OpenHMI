"""Explicit reviewed descriptors; no project-driven discovery or imports."""
from copy import deepcopy


_CONTRACTS = {
    'stepper': dict(contract_version=1, id='openhmi.numeric-stepper', revision=1,
        kind='stepper', component='NumericStepper', label='Numeric Stepper',
        binding_fields=['tag', 'minimum_tag', 'maximum_tag', 'visible_tag', 'enabled_tag', 'color_tag'],
        write_fields=['tag'], services=['quality', 'security', 'localization', 'protected-write', 'udt'],
        editor_fields=['step'], default_values={'step': 1}),
    'led_display': dict(contract_version=1, id='openhmi.led-display', revision=1,
        kind='led_display', component='LedDisplay', label='LED Display',
        binding_fields=['tag', 'visible_tag', 'enabled_tag', 'color_tag'],
        write_fields=[], services=['quality', 'localization', 'udt'],
        editor_fields=['digits'], default_values={'digits': 5}),
}


def extension_manifest(kind: str) -> dict:
    if kind not in _CONTRACTS:
        raise ValueError('Unknown reviewed control extension: ' + str(kind))
    return deepcopy(_CONTRACTS[kind])


def extension_kinds() -> tuple[str, ...]:
    return tuple(_CONTRACTS)


def extension_requirement(kind: str) -> dict:
    manifest = extension_manifest(kind)
    return {key: manifest[key] for key in ('id', 'contract_version', 'revision')}


def migrate_control_properties(kind: str, properties):
    """Only unversioned -> current; explicit requirements remain untouched."""
    requirement = extension_requirement(kind)
    if isinstance(properties, dict) and 'extension' not in properties:
        return {**properties, 'extension': requirement}
    return properties
