import React, { useState } from 'react';

export function Members({ value, change }) {
  const [name, setName] = useState('');
  const [type, setType] = useState('boolean');
  return <fieldset><legend>UDT members</legend>{Object.entries(value).map(([key, kind]) => <div key={key}>{key} · {kind} <button onClick={() => change(Object.fromEntries(Object.entries(value).filter(([member]) => member !== key)))}>Remove {key}</button></div>)}
    <label>Member path<input value={name} onChange={event => setName(event.target.value)} placeholder="Status.Running" /></label>
    <label>Member type<select value={type} onChange={event => setType(event.target.value)}>{['boolean', 'number', 'integer', 'string'].map(item => <option key={item}>{item}</option>)}</select></label>
    <button onClick={() => { if (name.trim()) { change({ ...value, [name.trim()]: type }); setName(''); } }}>Add member</button>
  </fieldset>;
}
