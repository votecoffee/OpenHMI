// Read-only reference extension; host owns quality, localization and acquisition.
import { defineControlExtension, ledDisplayManifest, LedDisplayRuntime, controlExtensionRequirement } from '../control-extension-sdk.jsx';

export function createLedDisplay(catalog, fields) {
  return defineControlExtension(ledDisplayManifest, {
    label: 'Numeric LED display', fields: { ...fields.numericFields,
      digits: { type: 'number', label: 'Digit positions', min: 2, max: 12 } },
    defaultProps: { ...fields.numericDefaults, label: 'Numeric readout', digits: 5, extension: controlExtensionRequirement('led_display') },
    render: LedDisplayRuntime,
  });
}
