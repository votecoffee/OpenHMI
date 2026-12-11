// Data-only saved contract. No factories, discovery, transport or code imports.
export function numericStepperRequirement() {
  return { id: 'openhmi.numeric-stepper', contract_version: 1, revision: 1 };
}

export function migrateNumericStepper(properties) {
  const expected = numericStepperRequirement();
  const requirement = Object.hasOwn(properties, 'extension') ? properties.extension : expected;
  if (!requirement || typeof requirement !== 'object' || Array.isArray(requirement)
      || Object.keys(requirement).length !== Object.keys(expected).length
      || Object.entries(expected).some(([key, value]) => requirement[key] !== value)) {
    throw new Error('Numeric Stepper requires openhmi.numeric-stepper contract 1 revision 1; saved requirement is incompatible');
  }
  // Preserve explicit zero/invalid values for canonical validation; do not repair
  // or downgrade an explicitly versioned control. Return independent metadata.
  return { ...properties, ...(!Object.hasOwn(properties, 'step') ? { step: 1 } : {}),
    extension: { ...requirement } };
}
