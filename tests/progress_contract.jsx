import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { ProgressBar } from '../frontend/process-controls.jsx';
import { ProgressBar as legacyProgressBar } from '../frontend/display-controls.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function progressContract(request) {
  const render = (Control, { control, live }) => renderToStaticMarkup(<Localization project={request.project}>
    <Live.Provider value={live}><Control {...control} /></Live.Provider></Localization>);
  return { compatible: ProgressBar === legacyProgressBar, project: toProject(toEditor(request.project), request.project),
    canonical: request.cases.map(item => render(ProgressBar, item)), legacy: request.cases.map(item => render(legacyProgressBar, item)) };
}
