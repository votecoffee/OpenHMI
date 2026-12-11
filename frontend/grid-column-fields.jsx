import React from 'react';
import { gridColumns, gridColumnNames } from './grid-columns.mjs';

export function GridColumnFields({ value, onChange }) {
  const columns = gridColumns(value);
  const move = (index, direction) => { const next = [...columns]; [next[index], next[index + direction]] = [next[index + direction], next[index]]; onChange(next); };
  return <fieldset className="chart-fields"><legend>Grid columns</legend>
    {['unit', 'tag'].map(key => <label key={key}><input type="checkbox" checked={columns.some(column => column.key === key)} onChange={event => onChange(event.target.checked
      ? [...columns, { key, label: gridColumnNames[key] }] : columns.filter(column => column.key !== key))} />Show {gridColumnNames[key]} column</label>)}
    {columns.map((column, index) => <fieldset key={column.key}><legend>{gridColumnNames[column.key]} column</legend>
      <label>Column label<input value={column.label} maxLength={120} onChange={event => {
        const label = event.target.value;
        if ([...label].length >= 1 && [...label].length <= 60) onChange(columns.map(item => item.key === column.key ? { ...item, label } : item));
      }} /></label>
      <button type="button" disabled={index === 0} onClick={() => move(index, -1)}>Move column up</button>
      <button type="button" disabled={index === columns.length - 1} onClick={() => move(index, 1)}>Move column down</button>
    </fieldset>)}<p>Name, Value and Quality are always present. Units and Tag are optional.</p>
  </fieldset>;
}
