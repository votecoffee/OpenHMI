import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Workflow, WorkflowFields } from '../frontend/workflow.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { createConfig } from '../frontend/controls.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function workflowContract(request) {
  let steps = request.control.steps;
  function visit(node) {
    if (!node || typeof node !== 'object') return;
    const children = [node.props?.children].flat(Infinity);
    children.forEach(visit);
    if (node.type === 'button' && children.includes('Move step down') && !node.props.disabled && !moved) {
      moved = true; node.props.onClick();
    }
  }
  let moved = false;
  visit(WorkflowFields({ value: steps, onChange: next => { steps = next; } }));
  const config = createConfig(request.catalog);
  return { reordered: steps, renderer: config.components.Workflow.render === undefined ? false : true,
    project: toProject(toEditor(request.project)),
    html: request.lives.map(live => renderToStaticMarkup(<Localization project={request.project}>
      <Live.Provider value={live}><Workflow {...request.control} /></Live.Provider>
    </Localization>)) };
}
