import React from 'react';
import { isFixed } from './trend-samples.mjs';

export function TrendFields({ value = { tags: ['TankLevel'], series: {} }, onChange, catalog }) {
  const { tags, series } = value;
  const available = catalog.tags.filter(tag => ['number', 'boolean'].includes(tag.type) && !tags.includes(tag.name));
  function update(tag, changes) {
    onChange({ tags, series: { ...series, [tag]: { ...series[tag], ...changes } } });
  }
  function remove(tag) {
    const next = { ...series };
    delete next[tag];
    onChange({ tags: tags.filter(name => name !== tag), series: next });
  }
  return <fieldset className="trend-fields"><legend>Trend tags</legend>
    {[...new Set(tags)].map(tag => {
      const settings = series[tag] || {};
      const digital = catalog.tags.find(item => item.name === tag)?.type === 'boolean';
      const fixed = isFixed(settings);
      return <fieldset key={tag}><legend>{tag}</legend>
        {digital ? <span>Boolean lane</span> : <>
          <label>Decimal places<select aria-label={tag + ' decimal places'} value={settings.decimals ?? 1}
            onChange={event => update(tag, { decimals: Number(event.target.value) })}>
            {Array.from({ length: 9 }, (_, index) => <option key={index}>{index}</option>)}
          </select></label>
          <label>Y-axis range<select aria-label={tag + ' Y-axis range'} value={fixed ? 'fixed' : 'auto'}
            onChange={event => update(tag, event.target.value === 'fixed' ? { minimum: 0, maximum: 100 } : { minimum: null, maximum: null })}>
            <option value="auto">Observed min/max</option><option value="fixed">Fixed</option>
          </select></label>
          {fixed && ['minimum', 'maximum'].map(field => <label key={field}>{field === 'minimum' ? 'Minimum' : 'Maximum'}
            <input type="number" step="any" aria-label={tag + ' ' + field} value={settings[field] ?? ''}
              onChange={event => update(tag, { [field]: Number.isFinite(event.target.valueAsNumber) ? event.target.valueAsNumber : null })} />
          </label>)}
        </>}
        <button type="button" aria-label={'Remove ' + tag} onClick={() => remove(tag)}>Remove tag</button>
      </fieldset>;
    })}
    <label>Add tag<select aria-label="Add trend tag" value="" disabled={tags.length >= 12 || !available.length}
      onChange={event => { if (event.target.value) onChange({ tags: [...tags, event.target.value], series }); }}>
      <option value="">Choose numeric or Boolean tag</option>
      {available.map(tag => <option key={tag.name} value={tag.name}>{tag.name} ({tag.type})</option>)}
    </select></label>
    {!tags.length && <small>Select at least one tag.</small>}
  </fieldset>;
}
