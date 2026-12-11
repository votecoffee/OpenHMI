// Public build-time authoring boundary. Projects contain data, never factories.
import React from 'react';
import { EditControl } from './edit-control.jsx';
import { migrateControlExtension } from './control-extension-model.mjs';
import { extensionManifest } from './control-extension-registry.mjs';
import { LedDisplay } from './display-controls.jsx';
export { numericStepperRequirement, migrateNumericStepper } from './control-extension-model.mjs';
export { controlExtensionRequirement, migrateControlExtension } from './control-extension-model.mjs';
export { controlExtensionContracts } from './control-extension-registry.mjs';

export const numericStepperManifest = extensionManifest('stepper');
export const ledDisplayManifest = extensionManifest('led_display');

const sameData = (a, b) => a === b || (a && b && typeof a === 'object' && typeof b === 'object'
  && Array.isArray(a) === Array.isArray(b) && Object.keys(a).length === Object.keys(b).length
  && Object.keys(a).every(key => Object.hasOwn(b, key) && sameData(a[key], b[key])));

// v1 admits only reviewed registrations backed by an existing strict saved model.
// A future discovery/installation policy must not weaken this allowlist.
export function defineControlExtension(manifest, definition) {
  let expected;
  try { expected = extensionManifest(manifest?.kind); } catch {}
  if (!expected || !sameData(manifest, expected)) throw new Error('Missing or incompatible control extension registration');
  if (!definition || typeof definition.render !== 'function' || !definition.fields
      || !definition.defaultProps || expected.editor_fields.some(field => !Object.hasOwn(definition.fields, field))
      || Object.entries(expected.default_values).some(([key, value]) => !sameData(definition.defaultProps[key], value))) {
    throw new Error(`Incomplete control extension: ${expected.component} fields, defaults and renderer required`);
  }
  migrateControlExtension(expected.kind, definition.defaultProps);
  return definition;
}

// Uses the same quality, security, touch entry, limits and audited value route.
export function NumericStepperRuntime(props) {
  return <ControlExtensionRuntime kind="stepper" control={EditControl} properties={{ ...props, stepper: true }} />;
}

export function LedDisplayRuntime(props) {
  return <ControlExtensionRuntime kind="led_display" control={LedDisplay} properties={props} />;
}

function ControlExtensionRuntime({ kind, control: Control, properties }) {
  let control;
  try { control = migrateControlExtension(kind, properties); }
  catch (error) {
    return <article className="hmi-control" data-control={kind} role="alert">
      <strong>{extensionManifest(kind).label} unavailable</strong><p>{error.message}</p>
    </article>;
  }
  return <Control {...control} />;
}
