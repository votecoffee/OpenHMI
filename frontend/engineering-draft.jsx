import { useState } from 'react';

export function useEngineeringDraft(settings, onChange) {
  const [message, setMessage] = useState('');
  const [identifier, setIdentifier] = useState('');
  const [name, setName] = useState('');
  function update(field, index, patch) { onChange({ ...settings, [field]: settings[field].map((item, i) => i === index ? { ...item, ...patch } : item) }); }
  function add(field, value) {
    if (!/^[A-Za-z][A-Za-z0-9_-]{0,59}$/.test(value.id || value.name) && field !== 'tags') { setMessage('Use an ID starting with a letter, then letters, numbers, underscores or hyphens.'); return; }
    if (settings[field].some(item => (item.id || item.name) === (value.id || value.name))) { setMessage('That ID/name already exists.'); return; }
    onChange({ ...settings, [field]: [...settings[field], value] }); setIdentifier(''); setName(''); setMessage('Added to the draft. Apply live to activate.');
  }
  return { message, setMessage, identifier, setIdentifier, name, setName, update, add };
}
