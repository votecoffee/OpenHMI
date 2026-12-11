// Reference extension: imports only the supported authoring boundary.
import { defineControlExtension, numericStepperManifest, NumericStepperRuntime, numericStepperRequirement } from '../control-extension-sdk.jsx';

export function createNumericStepper(catalog, fields) {
  const { numericEditFields, browserTag, sliderTag, numericDefaults } = fields;
  return defineControlExtension(numericStepperManifest, {
    label: 'Numeric stepper',
    fields: { ...numericEditFields,
      tag: browserTag('Tag', 'Choose a writable numeric tag', sliderTag),
      step: { type: 'number', label: 'Increment', min: 0.00000001, max: 1e12 } },
    defaultProps: { ...numericDefaults, label: 'Setpoint', unit: '',
      tag: catalog.tags.find(sliderTag)?.name || '', minimum: 0, maximum: 100,
      step: 1, security_groups: [], extension: numericStepperRequirement() },
    render: NumericStepperRuntime,
  });
}
