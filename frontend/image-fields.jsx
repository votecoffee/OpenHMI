import React, { useState } from 'react';
import { uploadProjectImage } from './api.mjs';
import { ProjectImagePicker } from './image-picker.jsx';
import { projectImagePath as imagePath } from './project-image-ref.mjs';

export function ImageField({ label, value, onChange, readOnly }) {
  const [candidate, setCandidate] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function upload(event) {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    setCandidate('');
    setError('');
    setBusy(true);
    try {
      const { id } = await uploadProjectImage(file);
      setCandidate(id);
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return <fieldset className="state-image-field" disabled={readOnly}>
    <legend>{label}</legend>
    {value && <img src={imagePath(value)} alt="Current image" />}
    <label>Upload {label}<input type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} onChange={upload} /></label>
    <ProjectImagePicker disabled={busy || readOnly} onSelect={asset => {
      onChange(asset.id);
      setCandidate('');
      setError('');
    }} />
    {busy && <p role="status">Uploading image...</p>}
    {error && <p role="alert">{error}</p>}
    {candidate && <>
      <img src={imagePath(candidate)} alt="Uploaded image preview" />
      <button type="button" onClick={() => { onChange(candidate); setCandidate(''); }}>Use uploaded image</button>
    </>}
    {value && <button type="button" disabled={busy} onClick={() => { onChange(''); setCandidate(''); }}>Clear image</button>}
  </fieldset>;
}

export function ImageStatesFields({ id, value = [], onChange, readOnly }) {
  const next = Array.from({ length: 32 }, (_, code) => code).find(code => !value.some(state => state.value === code));
  const edit = (index, fields) => onChange(value.map((state, i) => i === index ? { ...state, ...fields } : state));
  return <fieldset className="chart-fields" disabled={readOnly}><legend>State images</legend>
    {value.map((state, index) => <fieldset key={index}><legend>State {index + 1}</legend>
      <label>Code<input type="number" step="1" value={state.value ?? ''} onChange={event => {
        const code = event.target.valueAsNumber;
        edit(index, { value: Number.isSafeInteger(code) ? code : null });
      }} /></label>
      <label>State label<input maxLength={100} value={state.label}
        onChange={event => edit(index, { label: event.target.value })} /></label>
      <ImageField key={id + ':' + index + ':' + state.value} label="Image" value={state.image}
        onChange={image => edit(index, { image })} />
      <button type="button" disabled={value.length <= 2}
        onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove state</button>
    </fieldset>)}
    <button type="button" disabled={value.length >= 32} onClick={() => onChange([
      ...value, { value: next, label: 'State ' + next, image: '' },
    ])}>Add state</button>
  </fieldset>;
}
