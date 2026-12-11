import React from 'react';
import { symbols } from './machine-symbols.mjs';

export function StateFields({ value = [], onChange }) {
  const edit = (index, key, next) => onChange(value.map((row, i) => i === index ? { ...row, [key]: next } : row));
  const next = Array.from({ length: 32 }, (_, code) => code).find(code => !value.some(row => row.value === code));
  return <fieldset className="chart-fields"><legend>Machine state codes</legend>
    {value.map((row, index) => <fieldset key={index}><legend>State {index + 1}</legend>
      <label>Code<input type="number" step="1" value={row.value ?? ''} onChange={event => {
        const code = event.target.valueAsNumber;
        edit(index, 'value', Number.isSafeInteger(code) ? code : null);
      }} /></label>
      <label>State label<input maxLength={100} value={row.label} onChange={event => edit(index, 'label', event.target.value)} /></label>
      <label>Symbol<select value={row.symbol} onChange={event => edit(index, 'symbol', event.target.value)}>
        {Object.keys(symbols).map(symbol => <option key={symbol}>{symbol}</option>)}
      </select></label>
      <label>Symbol color<input type="color" value={row.color} onChange={event => edit(index, 'color', event.target.value)} /></label>
      <button type="button" disabled={value.length <= 2} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove state</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 32} onClick={() => onChange([
      ...value, { value: next, label: 'State ' + next, symbol: 'diamond', color: '#555555' },
    ])}>Add state</button>
  </fieldset>;
}

function BooleanTagField({ label, tag, tags, onChange }) {
  return <label>{label}<select value={tag} onChange={event => onChange(event.target.value)}>
    {!tags.some(item => item.name === tag) && <option value={tag}>{tag}</option>}
    {tags.map(item => <option key={item.name}>{item.name}</option>)}
  </select></label>;
}

const bitPositions = Array.from({ length: 32 }, (_, bit) => bit);

export function BitfieldFields({ value = [], onChange }) {
  const used = new Set(value.map(item => item.bit));
  const next = bitPositions.find(bit => !used.has(bit));
  const edit = (index, fields) => onChange(value.map((item, i) => i === index ? { ...item, ...fields } : item));
  return <fieldset className="chart-fields"><legend>Displayed bits</legend>
    {value.map((item, index) => <fieldset key={index}><legend>Bit {item.bit}</legend>
      <label>Bit position<select value={item.bit} onChange={event => edit(index, { bit: Number(event.target.value) })}>
        {bitPositions.filter(bit => bit === item.bit || !used.has(bit)).map(bit => <option key={bit}>{bit}</option>)}
      </select></label>
      <label>Bit label<input maxLength={100} value={item.label}
        onChange={event => edit(index, { label: event.target.value })} /></label>
      <button type="button" disabled={value.length <= 1}
        onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove bit</button>
    </fieldset>)}
    <button type="button" disabled={next === undefined}
      onClick={() => onChange([...value, { bit: next, label: 'Bit ' + next }])}>Add bit</button>
  </fieldset>;
}

export function StackLightFields({ value = [], onChange, catalog }) {
  const tags = catalog.tags.filter(tag => tag.type === 'boolean');
  const nextTag = tags.find(tag => !value.some(lamp => lamp.tag === tag.name)) || tags[0];
  const edit = (index, key, next) => onChange(value.map((lamp, i) => i === index ? { ...lamp, [key]: next } : lamp));
  return <fieldset className="chart-fields"><legend>Stack light lamps</legend>
    {value.map((lamp, index) => <fieldset key={index}><legend>Lamp {index + 1}</legend>
      <BooleanTagField label="Lamp tag" tag={lamp.tag} tags={tags} onChange={tag => edit(index, 'tag', tag)} />
      <label>Lamp label<input maxLength={100} value={lamp.label}
        onChange={event => edit(index, 'label', event.target.value)} /></label>
      <label>Active when<select value={String(lamp.active_when)}
        onChange={event => edit(index, 'active_when', event.target.value === 'true')}>
        <option value="true">Tag is true</option><option value="false">Tag is false</option>
      </select></label>
      <label>Active color<input type="color" value={lamp.color}
        onChange={event => edit(index, 'color', event.target.value)} /></label>
      <button type="button" disabled={value.length <= 1} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove lamp</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 6 || !nextTag} onClick={() => onChange([
      ...value, { tag: nextTag.name, label: nextTag.name, active_when: true, color: '#555555' },
    ])}>Add lamp</button>
  </fieldset>;
}

export function PermissiveFields({ value = [], onChange, catalog }) {
  const tags = catalog.tags.filter(tag => tag.type === 'boolean');
  const edit = (index, key, next) => onChange(value.map((row, i) => i === index ? { ...row, [key]: next } : row));
  return <fieldset className="chart-fields"><legend>Permissive checks</legend>
    {value.map((row, index) => <fieldset key={index}><legend>Check {index + 1}</legend>
      <BooleanTagField label="Check tag" tag={row.tag} tags={tags} onChange={tag => edit(index, 'tag', tag)} />
      <label>Check label<input maxLength={100} value={row.label} onChange={event => edit(index, 'label', event.target.value)} /></label>
      <label>Ready when<select value={String(row.expected)} onChange={event => edit(index, 'expected', event.target.value === 'true')}>
        <option value="true">Tag is true</option><option value="false">Tag is false</option>
      </select></label>
      <button type="button" disabled={value.length <= 1} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove check</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 32 || !tags.length} onClick={() => onChange([
      ...value, { tag: tags[0].name, label: tags[0].name, expected: true },
    ])}>Add check</button>
  </fieldset>;
}
