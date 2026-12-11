import React, { useEffect, useState } from 'react';
import { api, json } from './api.mjs';
import { readMergePreview } from './project-history-api.mjs';
import { Changes, valueText } from './project-changes.jsx';
import { exportCandidate } from './recovery-export.mjs';
import './project-history.css';

export function MergeReview({ candidate, onAccepted, onClose }) {
  const [choices, setChoices] = useState({});
  const [preview, setPreview] = useState(null);
  const [reason, setReason] = useState('Recover local editor changes');
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [saved, setSaved] = useState('');
  const [refreshGeneration, setRefreshGeneration] = useState(0);
  const selection = JSON.stringify(choices);
  useEffect(() => {
    let stopped = false;
    setLoading(true);
    readMergePreview(candidate, choices).then(result => {
      if (!stopped) { setPreview(result); setMessage(''); }
    }).catch(error => { if (!stopped) { setPreview(null); setMessage(error.message); } }).finally(() => { if (!stopped) setLoading(false); });
    return () => { stopped = true; };
  }, [candidate.base, candidate.local, selection, refreshGeneration]);
  async function preserve() {
    setBusy(true);
    try { const result = await api('/api/project/recoveries', json('POST', { base: candidate.base, local: candidate.local, base_revision: candidate.base_revision, reason: reason || 'Retained local editor candidate' })); setSaved(result.id); setMessage('Recovery copy saved on the server.'); }
    catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  }
  async function merge() {
    setBusy(true);
    try { const result = await api('/api/project/merge', json('POST', { base: candidate.base, local: candidate.local, base_revision: candidate.base_revision, expected_revision: preview.draft_revision, choices, reason })); onAccepted(result); }
    catch (error) { setMessage(`${error.message} Refresh the comparison if the server changed.`); }
    finally { setBusy(false); }
  }
  return <div className="project-review-shade"><section role="dialog" aria-modal="true" aria-label="Recover editor changes" className="project-review">
    <h2>Recover editor changes</h2><p>Your local candidate remains separate from the server draft. Independent changes combine by object ID. Choose local or current for each overlap, then review the resulting changes. List order choices retain other additions.</p>
    <div className="operations-actions"><button onClick={() => exportCandidate(candidate)}>Export local recovery JSON</button><button disabled={busy || !!saved} onClick={preserve}>Save recovery copy on server</button><button disabled={busy} onClick={() => { setChoices({}); setRefreshGeneration(value => value + 1); }}>Refresh comparison</button><button disabled={busy} onClick={onClose}>Keep editing locally</button></div>
    {saved && <p>Server recovery ID: {saved}</p>}{message && <p role="status" aria-label="Recovery comparison status">{message}</p>}
    {loading ? <p>Comparing against the current server draft…</p> : preview && <>
      <h3>Overlapping changes</h3>{!preview.conflicts.length && <p>No overlapping changes. Review the combined draft below.</p>}
      {preview.conflicts.map((item, index) => <fieldset key={item.path}><legend>{item.path}</legend><p>Base: {valueText(item.base)}</p>
        <label><input type="radio" name={`conflict-${index}`} aria-label={`Use local ${item.path}`} checked={choices[item.path] === 'local'} onChange={() => setChoices({ ...choices, [item.path]: 'local' })} />Local: {valueText(item.local)}</label>
        <label><input type="radio" name={`conflict-${index}`} aria-label={`Use current ${item.path}`} checked={choices[item.path] === 'current'} onChange={() => setChoices({ ...choices, [item.path]: 'current' })} />Current: {valueText(item.current)}</label></fieldset>)}
      <h3>Changes to current server draft {preview.draft_revision}</h3><Changes items={preview.changes} />
      <label>Recovery reason<input aria-label="Recovery reason" value={reason} maxLength={1000} onChange={event => setReason(event.target.value)} /></label>
      <button disabled={busy || loading || !preview.complete || !reason.trim()} onClick={merge}>Save reviewed merged draft</button><p>Saving preserves both candidates and changes the draft only. Apply live remains a separate step in the editor.</p>
    </>}
  </section></div>;
}
