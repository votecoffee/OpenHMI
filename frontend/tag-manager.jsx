import React, { useRef, useState } from 'react';
import { browseConnectionTags } from './engineering-api.mjs';
import { Members } from './udt-members.jsx';

function structureInitial(members, values) {
  const result = Object.create(null);
  for (const [path, type] of Object.entries(members)) {
    const parts = path.match(/[^.\[\]]+/g) || [];
    if (!parts.length || parts.some(part => ['__proto__', 'constructor', 'prototype'].includes(part))) throw new Error('Invalid member path');
    let parent = result;
    for (let i = 0; i < parts.length - 1; i++) parent = parent[parts[i]] ??= /^\d+$/.test(parts[i + 1]) ? [] : Object.create(null);
    parent[parts.at(-1)] = values[path] ?? (type === 'boolean' ? false : type === 'string' ? '' : 0);
  }
  return result;
}

export function TagManager({ settings, onChange }) {
  const [message, setMessage] = useState('');
  const [name, setName] = useState('');
  const [path, setPath] = useState('');
  const [connection, setConnection] = useState('');
  const [datatype, setDatatype] = useState('number');
  const [initial, setInitial] = useState('0');
  const [members, setMembers] = useState({});
  const [memberInitial, setMemberInitial] = useState({});
  const [udt, setUdt] = useState('');
  const [browse, setBrowse] = useState([]);
  const browseRequest = useRef(0);
  const [filter, setFilter] = useState('');
  function update(field, index, patch) { onChange({ ...settings, [field]: settings[field].map((item, i) => i === index ? { ...item, ...patch } : item) }); }
  function addTag(value) {
    if (settings.tags.some(item => item.name === value.name)) { setMessage('That ID/name already exists.'); return; }
    onChange({ ...settings, tags: [...settings.tags, value] }); setName(''); setMessage('Added to the draft. Apply live to activate.');
  }
  const visibleTags = browse.filter(item => item.address.toLowerCase().includes(filter.toLowerCase())).slice(0, 500);
  const selectedTag = browse.find(item => item.address === path);
  const dimensions = selectedTag?.dimensions?.filter(size => size > 0) || [];
  return <section className="engineering" aria-label="Tag manager"><h2>Tag manager</h2><p>Logical names keep screens independent of PLC addresses. Built-in simulation tags remain available.</p>
    <label>Browse connection<select value={connection} onChange={event => {
      browseRequest.current++;
      setConnection(event.target.value);
      setBrowse([]);
      setPath('');
      setMessage('');
    }}><option value="">Local HMI tags</option>{settings.connections.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
    <button disabled={!connection} onClick={async () => {
      const request = ++browseRequest.current;
      try {
        const state = await browseConnectionTags(connection);
        if (request !== browseRequest.current) return;
        setBrowse(state.tags);
        setMessage(state.error || `${state.tags.length} PLC tags available`);
      } catch (error) {
        if (request === browseRequest.current) setMessage(error.message);
      }
    }}>Browse PLC tags</button>
    <label>Filter PLC tags<input value={filter} onChange={event => setFilter(event.target.value)} /></label>
    {browse.length > 0 && <select aria-label="PLC tag" size="6" value={visibleTags.some(item => item.address === path) ? path : ''} onChange={event => {
      const tag = browse.find(item => item.address === event.target.value);
      if (tag) {
        setPath(tag.address);
        setDatatype(tag.type);
        setMembers(tag.members || {});
        setUdt(tag.udt_type || '');
      }
    }}>{visibleTags.map(item => <option key={item.address} value={item.address}>{item.address} · {item.plc_type || item.udt_type || item.type}</option>)}</select>}
    {selectedTag && <div role="group" aria-label="PLC tag metadata">
      <p>PLC type {selectedTag.plc_type || selectedTag.udt_type || selectedTag.type} · External access {selectedTag.external_access || 'Unknown'}</p>
      {dimensions.length > 0 && <p>Array dimensions {dimensions.join(' × ')}. Enter an indexed address to bind one element.</p>}
      {selectedTag.numeric_range && <p>PLC numeric range {selectedTag.numeric_range.join(' to ')}</p>}
      {selectedTag.string_capacity_bytes != null && <p>PLC STRING capacity {selectedTag.string_capacity_bytes} bytes</p>}
    </div>}
    <label>Logical tag name<input value={name} onChange={event => setName(event.target.value)} /></label><label>PLC address<input disabled={!connection} value={path} onChange={event => setPath(event.target.value)} /></label>
    <label>Tag type<select value={datatype} onChange={event => { setDatatype(event.target.value); setInitial(event.target.value === 'boolean' ? 'false' : event.target.value === 'struct' ? '{}' : '0'); }}>{['boolean', 'number', 'integer', 'string', 'struct'].map(type => <option key={type}>{type}</option>)}</select></label>
    {!connection && datatype !== 'struct' && <label>Initial value<input type={datatype === 'boolean' ? 'checkbox' : datatype === 'string' ? 'text' : 'number'} value={initial} checked={datatype === 'boolean' ? initial === 'true' : undefined} onChange={event => setInitial(datatype === 'boolean' ? String(event.target.checked) : event.target.value)} /></label>}
    {datatype === 'struct' && <><label>Tag UDT type<input value={udt} onChange={event => setUdt(event.target.value)} /></label><Members value={members} change={setMembers} /></>}
    {!connection && datatype === 'struct' && <fieldset><legend>Initial member values</legend>{Object.entries(members).map(([member, type]) => <label key={member}>{member}<input aria-label={`${member} initial value`} type={type === 'boolean' ? 'checkbox' : type === 'string' ? 'text' : 'number'} checked={type === 'boolean' ? !!memberInitial[member] : undefined} value={memberInitial[member] ?? (type === 'string' ? '' : 0)} onChange={event => setMemberInitial({ ...memberInitial, [member]: type === 'boolean' ? event.target.checked : type === 'string' ? event.target.value : Number(event.target.value) })} /></label>)}</fieldset>}
    <button onClick={() => { try { const value = connection ? 0 : datatype === 'struct' ? structureInitial(members, memberInitial) : datatype === 'string' ? initial : datatype === 'boolean' ? initial === 'true' : Number(initial); addTag({ name, connection, address: connection ? path : '', type: datatype, initial: value, writable: false, scale: 1, offset: 0, members: datatype === 'struct' ? members : {}, udt_type: datatype === 'struct' ? udt : '' }); } catch { setMessage('Initial value must match the selected type.'); } }}>Add tag</button>
    <table><thead><tr><th>Logical tag</th><th>Source / address</th><th>Type</th><th>Writable</th><th>Scale</th><th>Offset</th></tr></thead><tbody>{settings.tags.map((tag, i) => <tr key={tag.name}><td>{tag.name}</td><td>{tag.connection || 'Local'} / {tag.address}</td><td>{tag.udt_type || tag.type}</td>
      <td><input aria-label={`${tag.name} writable`} type="checkbox" checked={tag.writable} onChange={event => update('tags', i, { writable: event.target.checked })} /></td>
      <td><input aria-label={`${tag.name} scale`} type="number" step="any" disabled={!tag.connection || !['number', 'integer'].includes(tag.type)} value={tag.scale} onChange={event => update('tags', i, { scale: Number(event.target.value) })} /></td>
      <td><input aria-label={`${tag.name} offset`} type="number" step="any" disabled={!tag.connection || !['number', 'integer'].includes(tag.type)} value={tag.offset} onChange={event => update('tags', i, { offset: Number(event.target.value) })} /></td></tr>)}</tbody></table><p role="status">{message}</p>
  </section>;
}
