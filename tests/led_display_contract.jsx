import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { LedDisplay } from '../frontend/led-display.jsx';
import { LedDisplay as legacyLedDisplay } from '../frontend/display-controls.jsx';
import { LedDisplayRuntime } from '../frontend/control-extension-sdk.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function ledDisplayContract(request) {
  const render = (Control, { control, live }) => renderToStaticMarkup(<Localization project={request.project}>
    <Live.Provider value={live}><Control {...control} /></Live.Provider></Localization>);
  return { compatible: LedDisplay === legacyLedDisplay,
    project: toProject(toEditor(request.project), request.project),
    canonical: request.cases.map(item => render(LedDisplay, item)), sdk: request.cases.map(item => render(LedDisplayRuntime, item)),
    invalid: (request.invalid_cases ?? []).map(item => render(LedDisplay, item)) };
}
