import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { TagGrid, TagGridFields } from '../frontend/tag-grid.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';
import { resolveFaceplateControl } from '../frontend/faceplate-model.mjs';

export function tagGridContract(request) {
  let rows = request.control.rows, edited = false;
  function walk(node) {
    if (!node || typeof node !== 'object') return;
    const children = [node.props?.children].flat(Infinity); children.forEach(walk);
    if (node.type === 'label' && children.includes('Row tag') && !edited) {
      edited = true; children.find(child => child?.type === 'select').props.onChange({ target: { value: 'Ready' } });
    }
  }
  walk(TagGridFields({ value: rows, onChange: next => { rows = next; }, catalog: request.catalog }));
  const render = (control, live) => renderToStaticMarkup(<Localization project={request.project}>
    <Live.Provider value={live}><TagGrid {...control} /></Live.Provider></Localization>);
  return { edited: rows, project: toProject(toEditor(request.project)),
    resolved: resolveFaceplateControl({ ...request.control, rows: [{ ...request.control.rows[0], tag: '$.Value' }] }, { id: 'instance', root_tag: 'Machine' }),
    html: request.lives.map(live => render(request.control, live)),
    paged: render({ ...request.control, page_size: 1 }, request.lives[0]) };
}
