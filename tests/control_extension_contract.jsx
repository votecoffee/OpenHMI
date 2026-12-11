import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { defineControlExtension } from '../frontend/control-extension-sdk.jsx';
import { createNumericStepper } from '../frontend/extensions/numeric-stepper.jsx';
import { createLedDisplay } from '../frontend/extensions/led-display.jsx';
import { controlExtensionContracts, migrateControlExtension } from '../frontend/control-extension-sdk.jsx';
import { createPaletteFields } from '../frontend/palette-fields.jsx';
import { createConfig } from '../frontend/controls.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';

export function controlExtensionContract(request) {
  if (request.migrations) return request.migrations.map(control => {
    const before = JSON.stringify(control);
    try { return { control: migrateControlExtension(request.kind ?? 'stepper', control), unchanged: before === JSON.stringify(control) }; }
    catch (error) { return { error: error.message, unchanged: before === JSON.stringify(control) }; }
  });
  const catalog = { tags: [{ name: 'Dose', type: 'number', writable: true }],
    actions: [], security_groups: [], faceplates: [] };
  const kind = request.kind ?? 'stepper';
  const manifest = controlExtensionContracts[kind];
  const definition = (kind === 'led_display' ? createLedDisplay : createNumericStepper)(catalog, createPaletteFields(catalog));
  const errors = (request.invalid ?? []).map(change => {
    try { defineControlExtension({ ...manifest, ...change }, definition); return null; }
    catch (error) { return error.message; }
  });
  const incomplete = [null, { ...definition, render: null },
    { ...definition, fields: {} }, { ...definition, defaultProps: {} }].map(candidate => {
    try { defineControlExtension(manifest, candidate); return null; }
    catch (error) { return error.message; }
  });
  const reordered = Object.fromEntries(Object.entries(manifest).reverse());
  const config = createConfig(catalog);
  const control = request.control ?? { kind, id: 'dose', ...definition.defaultProps };
  const project = { title: 'Extension fixture', columns: 2, controls: [control] };
  const { render: Render } = definition;
  return { manifest, errors, incomplete,
    reorderedAccepted: defineControlExtension(reordered, definition) === definition,
    paletteDefaults: config.components[manifest.component].defaultProps,
    project: toProject(toEditor(project), project),
    html: renderToStaticMarkup(<Localization project={{}}><Live.Provider value={request.live ?? { values: {}, connected: false }}>
      <Render {...control} />
    </Live.Provider></Localization>),
  };
}
