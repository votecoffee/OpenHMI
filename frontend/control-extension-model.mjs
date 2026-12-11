// Data-only saved contract. No factories, discovery, transport or code imports.
import { extensionManifest } from './control-extension-registry.mjs';

export function controlExtensionRequirement(kind) {
  const { id, contract_version, revision } = extensionManifest(kind);
  return { id, contract_version, revision };
}

export function numericStepperRequirement() {
  return controlExtensionRequirement('stepper');
}

export function migrateControlExtension(kind, properties) {
  const manifest = extensionManifest(kind), expected = controlExtensionRequirement(kind);
  const requirement = Object.hasOwn(properties, 'extension') ? properties.extension : expected;
  if (!requirement || typeof requirement !== 'object' || Array.isArray(requirement)
      || Object.keys(requirement).length !== Object.keys(expected).length
      || Object.entries(expected).some(([key, value]) => requirement[key] !== value)) {
    throw new Error(`${manifest.label} requires ${expected.id} contract ${expected.contract_version} revision ${expected.revision}; saved requirement is incompatible`);
  }
  // Preserve explicit zero/invalid values for canonical validation; do not repair
  // or downgrade an explicitly versioned control. Return independent metadata.
  const defaults = Object.fromEntries(Object.entries(manifest.default_values).filter(([key]) => !Object.hasOwn(properties, key)));
  return { ...properties, ...defaults,
    extension: { ...requirement } };
}

export const migrateNumericStepper = properties => migrateControlExtension('stepper', properties);
