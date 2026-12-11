import React, { useState } from 'react';
import { useEngineeringDraft } from './engineering-draft.jsx';

export function ScreenSettings({ settings, onChange, editScope }) {
  const { message, identifier, setIdentifier, name, setName, update, add } = useEngineeringDraft(settings, onChange);
  const [popup, setPopup] = useState(false);
  return <section className="engineering" aria-label="Screen settings"><h2>Screens and popups</h2>
    <p>Each screen requests its own tag update rate. Shared tags use the fastest active request.</p>
    <label>Overview tag update rate (ms)<input type="number" min="100" max="60000" value={settings.update_ms} onChange={event => onChange({ ...settings, update_ms: Number(event.target.value) })} /></label>
    <button onClick={() => editScope('overview')}>Edit overview</button>
    <table><thead><tr><th>ID</th><th>Title</th><th>Update ms</th><th>Popup</th><th /></tr></thead><tbody>{settings.screens.map((screen, i) => <tr key={screen.id}><td>{screen.id}</td><td><input aria-label={`${screen.id} title`} value={screen.title} onChange={event => update('screens', i, { title: event.target.value })} /></td>
      <td><input aria-label={`${screen.id} update rate`} type="number" min="100" max="60000" value={screen.update_ms} onChange={event => update('screens', i, { update_ms: Number(event.target.value) })} /></td>
      <td>{screen.popup ? 'Popup' : 'Screen'}</td><td><button onClick={() => editScope(screen.id)}>Edit {screen.title}</button></td></tr>)}</tbody></table>
    <label>New screen ID<input value={identifier} onChange={event => setIdentifier(event.target.value)} /></label><label>New screen title<input value={name} onChange={event => setName(event.target.value)} /></label>
    <label><input type="checkbox" checked={popup} onChange={event => setPopup(event.target.checked)} />Popup screen</label>
    <button onClick={() => add('screens', { id: identifier, title: name || identifier, columns: 2, update_ms: 500, popup, controls: [] })}>Add screen</button><p role="status">{message}</p>
  </section>;
}
