import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { CanvasTabs } from '../frontend/canvas-tabs.jsx';
import { Localization } from '../frontend/localization.jsx';
import { scopedScreen } from '../frontend/model.mjs';

export function canvasTabsContract(request) {
  const mounted = [];
  const html = renderToStaticMarkup(<Localization project={request.project}><CanvasTabs id="tabs" container={request.container}
    renderMember={member => { mounted.push(member); return <span>{member}</span>; }} /></Localization>);
  return { html, mounted, scoped: scopedScreen(request.project, 'details') };
}
