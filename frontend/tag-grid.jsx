import React, { useContext } from 'react';
import { Live, Quality, tagValue } from './live-quality.jsx';
import { useLocalization } from './localization.jsx';
import { formatNumeric } from './control-common.jsx';
import { useGridPage } from './grid-page-state.jsx';
import './tag-grid.css';

export function TagGrid({ id, label, rows = [], page_size = 10 }) {
  const live = useContext(Live), { text, ui, language } = useLocalization();
  const size = Number.isInteger(page_size) && page_size >= 1 && page_size <= 50 ? page_size : 10;
  const [selected, setPage] = useGridPage(id, JSON.stringify([size, rows.map(row => row.id)]));
  const pages = Math.max(1, Math.ceil(rows.length / size));
  const page = Math.min(selected, pages - 1);
  return <article className="hmi-control hmi-tag-grid" data-control="tag_grid">
    <div className="tag-grid-scroll"><table><caption className="hmi-label">{text(`control.${id}.label`, label)}</caption>
      <thead><tr><th scope="col">{ui('gridName')}</th><th scope="col">{ui('gridValue')}</th><th scope="col">{ui('gridQuality')}</th></tr></thead>
      <tbody>{rows.slice(page * size, (page + 1) * size).map(row => {
        const sample = tagValue(live, row.tag, row.value_type);
        const clipped = sample.valid && row.value_type === 'string' && sample.value.length > 2000;
        const value = !sample.valid ? '—' : row.value_type === 'number' ? formatNumeric(sample.value, row.decimals, language.code)
          : row.value_type === 'boolean' ? ui(sample.value ? 'on' : 'off')
            : sample.value.slice(0, 2000).replace(/[\uD800-\uDBFF]$/, '') + (clipped ? '…' : '');
        return <tr key={row.id} data-row-id={row.id}><th scope="row">{text(`control.${id}.row.${row.id}.label`, row.label)}</th>
          <td><span className="tag-grid-value">{value}</span> {sample.valid && text(`control.${id}.row.${row.id}.unit`, row.unit)}{clipped && <small> ({ui('gridTruncated')})</small>}</td>
          <td>{sample.valid ? ui('gridGood') : <Quality problem={sample.problem} tag={row.tag} />}</td></tr>;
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
