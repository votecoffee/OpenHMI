import React, { useContext, useEffect, useState } from 'react';
import { Live, Quality, tagValue } from './live-quality.jsx';
import { useLocalization } from './localization.jsx';
import { formatNumeric } from './control-common.jsx';
import { useGridPage } from './grid-page-state.jsx';
import { gridColumns, gridColumnNames } from './grid-columns.mjs';
import { filterGridRows } from './grid-search.mjs';
import { sortGridRows } from './grid-sort.mjs';
import './tag-grid.css';

export function TagGrid({ id, label, rows = [], page_size = 10, search_enabled = false, sort_enabled = false, columns: configuredColumns }) {
  const live = useContext(Live), { text, ui, language } = useLocalization();
  const size = Number.isInteger(page_size) && page_size >= 1 && page_size <= 50 ? page_size : 10;
  const columns = gridColumns(configuredColumns);
  const membership = JSON.stringify([id, search_enabled, sort_enabled, rows.map(row => row.id), columns.map(column => column.key)]);
  const [search, setSearch] = useState({ membership, query: '' });
  useEffect(() => setSearch(previous => previous.membership === membership ? previous : { membership, query: '' }), [membership]);
  const query = search_enabled && search.membership === membership ? search.query : '';
  const [sorting, setSorting] = useState({ membership, key: '', direction: '' });
  useEffect(() => setSorting(previous => previous.membership === membership ? previous : { membership, key: '', direction: '' }), [membership]);
  const order = sort_enabled && sorting.membership === membership ? sorting : { key: '', direction: '' };
  const rowLabel = row => text(`control.${id}.row.${row.id}.label`, row.label);
  const matches = sortGridRows(filterGridRows(rows, query, rowLabel), order.key, order.direction, language.code, rowLabel);
  const [selected, setPage] = useGridPage(id, JSON.stringify(query || order.key ? [size, rows.map(row => row.id), query, order.key, order.direction] : [size, rows.map(row => row.id)]));
  const pages = Math.max(1, Math.ceil(matches.length / size));
  const page = Math.min(selected, pages - 1);
  const unitColumn = columns.some(column => column.key === 'unit');
  const heading = column => text(`control.${id}.column.${column.key}`, column.label === gridColumnNames[column.key]
    ? ui({ name: 'gridName', value: 'gridValue', quality: 'gridQuality', unit: 'gridUnits', tag: 'gridTag' }[column.key]) : column.label);
  function sort(key) {
    setPage(0);
    const direction = order.key !== key || !order.direction ? 'ascending' : order.direction === 'ascending' ? 'descending' : '';
    setSorting({ membership, key: direction ? key : '', direction });
  }
  return <article className="hmi-control hmi-tag-grid" data-control="tag_grid">
    {search_enabled && <div className="tag-grid-search">
      <label>{ui('gridSearch')}<input type="search" value={query} maxLength={200}
        onChange={event => { setPage(0); setSearch({ membership, query: event.target.value }); }} /></label>
      <button type="button" disabled={!query} onClick={() => { setPage(0); setSearch({ membership, query: '' }); }}>{ui('gridClearSearch')}</button>
      <span role="status">{ui('gridMatches', { count: matches.length, total: rows.length })}</span>
    </div>}
    <div className="tag-grid-scroll"><table><caption className="hmi-label">{text(`control.${id}.label`, label)}</caption>
      <thead><tr>{columns.map(column => {
        const sortable = sort_enabled && ['name', 'tag'].includes(column.key);
        const direction = order.key === column.key ? order.direction : 'none';
        return <th key={column.key} scope="col" aria-sort={sortable ? direction : undefined}>{sortable
          ? <button type="button" className="tag-grid-sort" aria-label={ui('gridSortBy', { column: heading(column) })} onClick={() => sort(column.key)}>
            {heading(column)} <span aria-hidden="true">{direction === 'ascending' ? '▲' : direction === 'descending' ? '▼' : '↕'}</span></button>
          : heading(column)}</th>;
      })}</tr></thead>
      <tbody>{matches.length === 0 && <tr><td colSpan={columns.length}>{ui('gridNoMatches')}</td></tr>}{matches.slice(page * size, (page + 1) * size).map(row => {
        const sample = tagValue(live, row.tag, row.value_type);
        const clipped = sample.valid && row.value_type === 'string' && sample.value.length > 2000;
        const value = !sample.valid ? '—' : row.value_type === 'number' ? formatNumeric(sample.value, row.decimals, language.code)
          : row.value_type === 'boolean' ? ui(sample.value ? 'on' : 'off')
            : sample.value.slice(0, 2000).replace(/[\uD800-\uDBFF]$/, '') + (clipped ? '…' : '');
        return <tr key={row.id} data-row-id={row.id}>{columns.map(column => column.key === 'name'
          ? <th key={column.key} scope="row">{text(`control.${id}.row.${row.id}.label`, row.label)}</th>
          : <td key={column.key} data-column={column.key}>{column.key === 'value' ? <><span className="tag-grid-value">{value}</span> {sample.valid && !unitColumn && text(`control.${id}.row.${row.id}.unit`, row.unit)}{clipped && <small> ({ui('gridTruncated')})</small>}</>
            : column.key === 'quality' ? sample.valid ? ui('gridGood') : <Quality problem={sample.problem} tag={row.tag} />
              : column.key === 'unit' ? text(`control.${id}.row.${row.id}.unit`, row.unit) : row.tag}</td>)}</tr>;
      })}</tbody></table></div>
    <nav aria-label={text(`control.${id}.label`, label)}><button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>{ui('gridPrevious')}</button>
      <span>{ui('gridPage', { page: page + 1, count: pages })}</span>
      <button type="button" disabled={page === pages - 1} onClick={() => setPage(page + 1)}>{ui('gridNext')}</button></nav>
  </article>;
}

export function TagGridFields({ value = [], onChange, catalog }) {
  const tags = catalog.tags.filter(tag => ['number', 'boolean', 'string'].includes(tag.type));
  const edit = (index, patch) => onChange(value.map((row, i) => i === index ? { ...row, ...patch } : row));
  return <fieldset className="chart-fields"><legend>Grid tag rows</legend>{value.map((row, index) => <fieldset key={row.id}><legend>Row {index + 1}</legend>
    <label>Row label<input value={row.label} maxLength={200} onChange={event => { if ([...event.target.value].length <= 100) edit(index, { label: event.target.value }); }} /></label>
    <label>Row tag<select value={row.tag} onChange={event => { const tag = tags.find(tag => tag.name === event.target.value); if (tag) edit(index, { tag: tag.name, value_type: tag.type }); }}>
      <option value="">Choose a tag</option>{tags.map(tag => <option key={tag.name} value={tag.name}>{tag.name}</option>)}</select></label>
    <label>Decimal places<input type="number" min="0" max="6" value={row.decimals} onChange={event => { const decimals = event.target.valueAsNumber; if (Number.isInteger(decimals) && decimals >= 0 && decimals <= 6) edit(index, { decimals }); }} /></label>
    <label>Units<input value={row.unit} maxLength={60} onChange={event => { if ([...event.target.value].length <= 30) edit(index, { unit: event.target.value }); }} /></label>
    <button type="button" disabled={value.length <= 1} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove row</button>
  </fieldset>)}<button type="button" disabled={value.length >= 200 || !tags.length} onClick={() => onChange([...value,
    { id: 'row_' + Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join(''), label: 'New row', tag: tags[0].name, value_type: tags[0].type, decimals: 1, unit: '' }])}>Add row</button>
    <p>Read-only tag values. All configured rows share the screen subscription, including rows on other pages.</p>
  </fieldset>;
}

export function GridSearchField({ value = false, onChange }) {
  return <label><input type="checkbox" checked={value} onChange={event => onChange(event.target.checked)} />Allow row search</label>;
}

export function GridSortField({ value = false, onChange }) {
  return <label><input type="checkbox" checked={value} onChange={event => onChange(event.target.checked)} />Allow name/tag sorting</label>;
}
