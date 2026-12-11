import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { numericStepperManifest, defineControlExtension, migrateNumericStepper } from '../frontend/control-extension-sdk.jsx';
import { createNumericStepper } from '../frontend/extensions/numeric-stepper.jsx';
import { createPaletteFields } from '../frontend/palette-fields.jsx';
import { createConfig } from '../frontend/controls.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';

export function controlExtensionContract(request) {
  if (request.migrations) return request.migrations.map(control => {
    const before = JSON.stringify(control);
    try { return { control: migrateNumericStepper(control), unchanged: before === JSON.stringify(control) }; }
    catch (error) { return { error: error.message, unchanged: before === JSON.stringify(control) }; }
  });
  const catalog = { tags: [{ name: 'Dose', type: 'number', writable: true }],
    actions: [], security_groups: [], faceplates: [] };
  const definition = createNumericStepper(catalog, createPaletteFields(catalog));
  const errors = (request.invalid ?? []).map(change => {
    try { defineControlExtension({ ...numericStepperManifest, ...change }, definition); return null; }
    catch (error) { return error.message; }
  });
  const incomplete = [null, { ...definition, render: null },
    { ...definition, fields: {} }, { ...definition, defaultProps: {} }].map(candidate => {
    try { defineControlExtension(numericStepperManifest, candidate); return null; }
    catch (error) { return error.message; }
  });
  const reordered = Object.fromEntries(Object.entries(numericStepperManifest).reverse());
  const config = createConfig(catalog);
  const control = request.control ?? { kind: 'stepper', id: 'dose', ...definition.defaultProps };
  const project = { title: 'Extension fixture', columns: 2, controls: [control] };
  const { render: Render } = definition;
  return { manifest: numericStepperManifest, errors, incomplete,
    reorderedAccepted: defineControlExtension(reordered, definition) === definition,
    paletteDefaults: config.components.NumericStepper.defaultProps,
    project: toProject(toEditor(project), project),
    html: renderToStaticMarkup(<Localization project={{}}><Live.Provider value={request.live ?? { values: {}, connected: false }}>
      <Render {...control} />
    </Live.Provider></Localization>),
  };
}
