import React from 'react';
import { MAX_UTC_EPOCH, utcFieldValue, readUtcField } from './utc-time.mjs';

export function ChoiceFields({ value, onChange }) {
  const numeric = typeof value[0]?.value !== 'string';
  const next = Array.from({ length: 32 }, (_, index) => numeric ? index : String(index))
    .find(candidate => !value.some(option => option.value === candidate));
  const update = (index, fields) => onChange(value.map((option, i) => i === index ? { ...option, ...fields } : option));
  return <fieldset className="chart-fields"><legend>Choices</legend>
    <label>Value type<select value={numeric ? 'integer' : 'string'} onChange={event => {
      const integer = event.target.value === 'integer';
      onChange(value.map((option, index) => ({ ...option, value: integer ? index : String(option.value) })));
    }}><option value="integer">Integer</option><option value="string">Text</option></select></label>
    {value.map((option, index) => <fieldset key={index}><legend>Choice {index + 1}</legend>
      <label>Choice label<input maxLength={100} value={option.label} onChange={event => update(index, { label: event.target.value })} /></label>
      <label>Tag value<input type={numeric ? 'number' : 'text'} step={numeric ? 1 : undefined} maxLength={4096}
        value={option.value ?? ''} onChange={event => update(index, { value: numeric
          ? Number.isSafeInteger(event.target.valueAsNumber) ? event.target.valueAsNumber : null
          : event.target.value })} /></label>
      <button type="button" disabled={value.length <= 2}
        onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove choice</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 32} onClick={() => onChange([
      ...value, { value: next, label: 'Choice ' + (value.length + 1) },
    ])}>Add choice</button>
  </fieldset>;
}

export function DateTimeLimit({ label, value, onChange }) {
  return <label>{label}<input type="datetime-local" step="1"
    min={utcFieldValue(0)} max={utcFieldValue(MAX_UTC_EPOCH)} value={utcFieldValue(value)}
    onChange={event => onChange(readUtcField(event.target.value))} /></label>;
}
