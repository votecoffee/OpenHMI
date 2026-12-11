// Public build-time authoring boundary. Projects contain data, never factories.
import React from 'react';
import { EditControl } from './edit-control.jsx';
import { migrateNumericStepper } from './control-extension-model.mjs';
export { numericStepperRequirement, migrateNumericStepper } from './control-extension-model.mjs';

export const numericStepperManifest = Object.freeze({
  contract_version: 1, id: 'openhmi.numeric-stepper', revision: 1,
  kind: 'stepper', component: 'NumericStepper',
  binding_fields: Object.freeze(['tag', 'minimum_tag', 'maximum_tag', 'visible_tag', 'enabled_tag', 'color_tag']),
  write_fields: Object.freeze(['tag']),
  services: Object.freeze(['quality', 'security', 'localization', 'protected-write', 'udt']),
});

// v1 admits only reviewed registrations backed by an existing strict saved model.
// A future discovery/installation policy must not weaken this allowlist.
export function defineControlExtension(manifest, definition) {
  if (!manifest || Object.keys(manifest).length !== Object.keys(numericStepperManifest).length
      || Object.entries(numericStepperManifest).some(([key, value]) =>
        JSON.stringify(manifest[key]) !== JSON.stringify(value))) {
    throw new Error('Missing or incompatible control extension: NumericStepper contract v1 revision 1 required');
  }
  if (!definition || typeof definition.render !== 'function' || !definition.fields
      || !definition.defaultProps || !Object.hasOwn(definition.fields, 'step')
      || definition.defaultProps.step !== 1) {
    throw new Error('Incomplete control extension: NumericStepper fields, defaults and renderer required');
  }
  return definition;
}

// Uses the same quality, security, touch entry, limits and audited value route.
export function NumericStepperRuntime(props) {
  let control;
  try { control = migrateNumericStepper(props); }
  catch (error) {
    return <article className="hmi-control" data-control="stepper" role="alert">
      <strong>Numeric Stepper unavailable</strong><p>{error.message}</p>
    </article>;
  }
  return <EditControl {...control} stepper />;
}
