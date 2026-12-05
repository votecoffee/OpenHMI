import React from 'react';

const decimals = [0, 1, 2, 3, 4];

export function chartSeries(tag, radar) {
  return { tag, label: '', decimals: 1, ...(radar ? { unit: '', minimum: 0, maximum: 100 } : {}) };
}

export function ChartFields({ value = [], onChange, catalog, kind }) {
  const radar = kind === 'radar', pie = kind === 'pie';
  const tags = catalog.tags.filter(tag => tag.type === 'number');
  const minimum = radar ? 3 : pie ? 2 : 1, maximum = kind === 'bar' ? 12 : 8;
  const rowName = radar ? 'axis' : pie ? 'slice' : 'bar';
  const nextTag = tags.find(item => !value.some(row => row.tag === item.name));
  const edit = (index, key, next) => onChange(value.map((row, i) => i === index ? { ...row, [key]: next } : row));
  return <fieldset className="chart-fields"><legend>{radar ? 'Radar axes' : pie ? 'Pie slices' : 'Bar series'}</legend>
    {value.map((row, index) => <fieldset key={index}><legend>{rowName[0].toUpperCase() + rowName.slice(1)} {index + 1}</legend>
      <label>Tag<select value={row.tag} onChange={event => edit(index, 'tag', event.target.value)}>
        {!tags.some(tag => tag.name === row.tag) && <option value={row.tag}>{row.tag}</option>}
        {tags.filter(tag => !pie || tag.name === row.tag || !value.some(item => item.tag === tag.name))
          .map(tag => <option key={tag.name} value={tag.name}>{tag.name}</option>)}
      </select></label>
      <label>Series label<input maxLength={100} value={row.label ?? ''} onChange={event => edit(index, 'label', event.target.value)} /></label>
      <label>Decimal places<select value={row.decimals} onChange={event => edit(index, 'decimals', Number(event.target.value))}>
        {decimals.map(value => <option key={value}>{value}</option>)}
      </select></label>
      {radar && <>
        <label>Units<input maxLength={30} value={row.unit ?? ''} onChange={event => edit(index, 'unit', event.target.value)} /></label>
        {['minimum', 'maximum'].map(field => <label key={field}>{field === 'minimum' ? 'Axis minimum' : 'Axis maximum'}
          <input type="number" step="any" value={row[field] ?? ''}
            onChange={event => edit(index, field, Number.isFinite(event.target.valueAsNumber) ? event.target.valueAsNumber : null)} />
        </label>)}
      </>}
      <button type="button" disabled={value.length <= minimum} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove {rowName}</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= maximum || !nextTag}
      onClick={() => onChange([...value, chartSeries(nextTag.name, radar)])}>Add {rowName}</button>
  </fieldset>;
}

export function XYFields({ value = [], onChange, catalog }) {
  const tags = catalog.tags.filter(tag => tag.type === 'number');
  const update = (index, field, next) => onChange(value.map((row, i) => i === index ? { ...row, [field]: next } : row));
  return <fieldset className="chart-fields"><legend>XY series</legend>
    {value.map((row, index) => <fieldset key={index}><legend>Point {index + 1}</legend>
      {[['x_tag', 'X tag'], ['y_tag', 'Y tag']].map(([field, label]) => <label key={field}>{label}
        <select value={row[field]} onChange={event => update(index, field, event.target.value)}>
          {!tags.some(tag => tag.name === row[field]) && <option value={row[field]}>{row[field]}</option>}
          {tags.map(tag => <option key={tag.name} value={tag.name}>{tag.name}</option>)}
        </select>
      </label>)}
      <label>Series label<input maxLength={100} value={row.label}
        onChange={event => update(index, 'label', event.target.value)} /></label>
      <button type="button" disabled={value.length <= 1} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove point</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 8 || !tags.length}
      onClick={() => onChange([...value, { x_tag: tags[0].name, y_tag: (tags[1] || tags[0]).name, label: '' }])}>Add point</button>
  </fieldset>;
}
