import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { TagGrid, TagGridFields, GridSearchField, GridSortField } from '../frontend/tag-grid.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';
import { resolveFaceplateControl } from '../frontend/faceplate-model.mjs';
import { GridColumnFields } from '../frontend/grid-column-fields.jsx';
import { gridColumns } from '../frontend/grid-columns.mjs';
import { filterGridRows } from '../frontend/grid-search.mjs';
import { sortGridRows } from '../frontend/grid-sort.mjs';

export function tagGridContract(request) {
  let searchEdited;
  const field = GridSearchField({ value: false, onChange: next => { searchEdited = next; } });
  field.props.children.find(child => child?.type === 'input').props.onChange({ target: { checked: true } });
  let sortEdited;
  GridSortField({ value: false, onChange: next => { sortEdited = next; } }).props.children
    .find(child => child?.type === 'input').props.onChange({ target: { checked: true } });
  let rows = request.control.rows, edited = false;
  function walk(node) {
    if (!node || typeof node !== 'object') return;
    const children = [node.props?.children].flat(Infinity); children.forEach(walk);
    if (node.type === 'label' && children.includes('Row tag') && !edited) {
      edited = true; children.find(child => child?.type === 'select').props.onChange({ target: { value: 'Ready' } });
    }
  }
  walk(TagGridFields({ value: rows, onChange: next => { rows = next; }, catalog: request.catalog }));
  let columns = request.control.columns, moved = false;
  function columnWalk(node, action) {
    if (!node || typeof node !== 'object') return;
    const children = [node.props?.children].flat(Infinity); children.forEach(child => columnWalk(child, action));
    if (action === 'show' && node.type === 'label' && children.filter(item => typeof item === 'string').join('') === 'Show Tag column') children.find(child => child?.type === 'input').props.onChange({ target: { checked: true } });
    if (action === 'move' && !moved && node.type === 'button' && children.includes('Move column down') && !node.props.disabled) { moved = true; node.props.onClick(); }
  }
  if (request.editColumns) for (const action of ['show', 'move']) columnWalk(GridColumnFields({ value: columns, onChange: next => { columns = next; } }), action);
  const render = (control, live) => renderToStaticMarkup(<Localization project={request.project}>
    <Live.Provider value={live}><TagGrid {...control} /></Live.Provider></Localization>);
  return { edited: rows, columns, searchEdited, sortEdited,
    sorted: (request.sorts ?? []).map(sort => sortGridRows(request.control.rows, sort.key, sort.direction, sort.language ?? request.language ?? 'en',
      row => request.labels?.[row.id] ?? row.label).map(row => row.id)),
    filtered: (request.searches ?? []).map(query => filterGridRows(request.control.rows, query,
    row => request.labels?.[row.id] ?? row.label).map(row => row.id)),
    normalizedColumns: (request.columnCases ?? []).map(gridColumns), project: toProject(toEditor(request.project)),
    resolved: resolveFaceplateControl({ ...request.control, rows: [{ ...request.control.rows[0], tag: '$.Value' }] }, { id: 'instance', root_tag: 'Machine' }),
    html: request.lives.map(live => render(request.control, live)),
    paged: render({ ...request.control, page_size: 1 }, request.lives[0]) };
}
