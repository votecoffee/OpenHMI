// Explicit reviewed data, never populated from a saved project or a URL.
const freeze = value => {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
};
export const controlExtensionContracts = freeze({
  stepper: { contract_version: 1, id: 'openhmi.numeric-stepper', revision: 1,
    kind: 'stepper', component: 'NumericStepper', label: 'Numeric Stepper',
    binding_fields: ['tag', 'minimum_tag', 'maximum_tag', 'visible_tag', 'enabled_tag', 'color_tag'],
    write_fields: ['tag'], services: ['quality', 'security', 'localization', 'protected-write', 'udt'],
    editor_fields: ['step'], default_values: { step: 1 } },
  led_display: { contract_version: 1, id: 'openhmi.led-display', revision: 1,
    kind: 'led_display', component: 'LedDisplay', label: 'LED Display',
    binding_fields: ['tag', 'visible_tag', 'enabled_tag', 'color_tag'],
    write_fields: [], services: ['quality', 'localization', 'udt'],
    editor_fields: ['digits'], default_values: { digits: 5 } },
});

export function extensionManifest(kind) {
  if (!Object.hasOwn(controlExtensionContracts, kind)) throw new Error(`Unknown reviewed control extension: ${kind}`);
  return controlExtensionContracts[kind];
}
