import React from 'react';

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

export function GridExportField({ value = false, onChange }) {
  return <label><input type="checkbox" checked={value} onChange={event => onChange(event.target.checked)} />Allow snapshot CSV export</label>;
}
