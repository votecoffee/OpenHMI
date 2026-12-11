import React, { useState } from 'react';
import { readConnectionDiagnostics } from './engineering-api.mjs';
import { useEngineeringDraft } from './engineering-draft.jsx';

export function ConnectionSettings({ settings, onChange }) {
  const { message, setMessage, identifier, setIdentifier, name, setName, update, add } = useEngineeringDraft(settings, onChange);
  const [path, setPath] = useState('');
  return <section className="engineering" aria-label="Connection settings"><h2>ControlLogix connections</h2><p>Use a pycomm3 route such as IP/slot or IP/1/slot. Connections start disabled. Apply the draft to open enabled connections.</p>
    {settings.connections.map((item, i) => <fieldset key={item.id}><legend>{item.name} ({item.id})</legend>
      <label>Route<input aria-label={`${item.id} route`} value={item.path} onChange={event => update('connections', i, { path: event.target.value })} /></label>
      <label><input type="checkbox" checked={item.enabled} onChange={event => update('connections', i, { enabled: event.target.checked })} />Enabled</label>
      <label>Timeout seconds<input type="number" min="0.2" max="10" step="0.1" value={item.timeout_seconds} onChange={event => update('connections', i, { timeout_seconds: Number(event.target.value) })} /></label>
      <label><input type="checkbox" checked={item.program_tags} onChange={event => update('connections', i, { program_tags: event.target.checked })} />Discover program-scoped tags</label>
    </fieldset>)}
    <label>Connection ID<input value={identifier} onChange={event => setIdentifier(event.target.value)} /></label><label>Connection name<input value={name} onChange={event => setName(event.target.value)} /></label><label>PLC route<input value={path} onChange={event => setPath(event.target.value)} /></label>
    <button onClick={() => add('connections', { id: identifier, name: name || identifier, kind: 'logix', path, enabled: false, timeout_seconds: 2, program_tags: true })}>Add connection</button>
    <button onClick={async () => { try { const state = await readConnectionDiagnostics(); setMessage(JSON.stringify(state.connections, null, 2)); } catch (error) { setMessage(error.message); } }}>Refresh connection diagnostics</button><pre role="status">{message}</pre>
  </section>;
}
