import React, { useState } from 'react';
import { Members } from './udt-members.jsx';
import { useEngineeringDraft } from './engineering-draft.jsx';

export function FaceplateSettings({ settings, onChange, editScope }) {
  const { message, identifier, setIdentifier, name, setName, update, add } = useEngineeringDraft(settings, onChange);
  const [members, setMembers] = useState({});
  const [udt, setUdt] = useState('');
  return <section className="engineering" aria-label="Faceplate definitions"><h2>UDT faceplate definitions</h2><p>Declare member types, then design controls with relative $.Member tags. Instances bind the definition to a compatible root UDT.</p>
    {settings.faceplates.map((item, i) => <fieldset key={item.id}><legend>{item.name}</legend><label>Required UDT type<input value={item.udt_type} onChange={event => update('faceplates', i, { udt_type: event.target.value })} /></label>
      <Members value={item.members} change={next => update('faceplates', i, { members: next })} /><button onClick={() => editScope(`faceplate:${item.id}`)}>Design {item.name}</button></fieldset>)}
    <label>Faceplate ID<input value={identifier} onChange={event => setIdentifier(event.target.value)} /></label><label>Faceplate name<input value={name} onChange={event => setName(event.target.value)} /></label><label>UDT type<input value={udt} onChange={event => setUdt(event.target.value)} /></label>
    <Members value={members} change={setMembers} /><button onClick={() => add('faceplates', { id: identifier, name: name || identifier, udt_type: udt, members, controls: [] })}>Add faceplate definition</button><p role="status">{message}</p>
  </section>;
}
