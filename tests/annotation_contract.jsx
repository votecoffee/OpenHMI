import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { annotationSymbols, StaticLabel, ScreenSymbol } from '../frontend/annotation-controls.jsx';
import * as legacy from '../frontend/display-controls.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function annotationContract(request) {
  const render = (control, old = false) => {
    const Control = control.kind === 'label' ? old ? legacy.StaticLabel : StaticLabel : old ? legacy.ScreenSymbol : ScreenSymbol;
    return renderToStaticMarkup(<Localization project={request.project}><Control {...control} /></Localization>);
  };
  return { compatible: annotationSymbols === legacy.annotationSymbols && StaticLabel === legacy.StaticLabel && ScreenSymbol === legacy.ScreenSymbol,
    symbolKeys: Object.keys(annotationSymbols), project: toProject(toEditor(request.project), request.project),
    canonical: request.project.controls.map(control => render(control)), legacy: request.project.controls.map(control => render(control, true)) };
}
