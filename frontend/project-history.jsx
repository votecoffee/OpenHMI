import React, { useContext, useEffect, useRef, useState } from 'react';
import { api, json } from './api.mjs';
import { readProjectHistorySnapshot, readRevisionComparison } from './project-history-api.mjs';
import { SecurityContext } from './security-controls.jsx';
import { allowed } from './security-access.mjs';
import { scanBrowserRecoveries, removeReviewedRecovery, recoveryPrefix } from './recovery-cache.mjs';
import { BrowserRecoveryCleanup } from './recovery-cleanup.jsx';
import { createRecoveryReviewLoader } from './recovery-review-loader.mjs';
import './project-history.css';

import { Changes } from './project-changes.jsx';
import { MergeReview } from './merge-review.jsx';
import { exportCandidate } from './recovery-export.mjs';
export { MergeReview } from './merge-review.jsx';
export { exportCandidate } from './recovery-export.mjs';

export function ProjectHistory() {
  const { session } = useContext(SecurityContext);
  const permitted = allowed(session, 'project.edit');
  const [data, setData] = useState(null), [recovery, setRecovery] = useState(null);
  const [before, setBefore] = useState(null), [recoveryBefore, setRecoveryBefore] = useState(null);
  const [compare, setCompare] = useState(null), [selected, setSelected] = useState(null), [scope, setScope] = useState('screens');
  const [comparisonError, setComparisonError] = useState('');
  const [reason, setReason] = useState('Restore reviewed screen revision');
  const [message, setMessage] = useState(''), [candidate, setCandidate] = useState(null), [busy, setBusy] = useState(false);
  const [browserCopies, setBrowserCopies] = useState([]);
  const [browserRecoveryAvailable, setBrowserRecoveryAvailable] = useState(null);
  const [browserCleanup, setBrowserCleanup] = useState(null);
  const [comparisonGeneration, setComparisonGeneration] = useState(0);
  const [historyError, setHistoryError] = useState('');
  const historyGeneration = useRef(0);
  const loader = useRef(null);
  if (!loader.current) loader.current = createRecoveryReviewLoader({
    readProject: () => readProjectHistorySnapshot('/api/project'),
    readRecovery: id => readProjectHistorySnapshot(`/api/project/recoveries/${id}`),
    onCandidate: copy => { setMessage(''); setCandidate(copy); },
    onError: setMessage,
  });
  const reviewLoader = loader.current;
  useEffect(() => {
    reviewLoader.invalidate(); historyGeneration.current++; setCandidate(null);
    return () => { reviewLoader.invalidate(); historyGeneration.current++; };
  }, [permitted, session?.user?.name, session?.user?.provider]);
  function selectCandidate(copy) { reviewLoader.invalidate(); setCandidate(copy); }
  async function refresh() {
    const request = ++historyGeneration.current;
    let history, copies, project;
    try {
      [history, copies, project] = await Promise.all([
        readProjectHistorySnapshot(`/api/project/revisions${before ? `?before_revision=${before}` : ''}`),
        readProjectHistorySnapshot(`/api/project/recoveries${recoveryBefore ? `?before_id=${recoveryBefore}` : ''}`),
        readProjectHistorySnapshot('/api/project'),
      ]);
    } catch (error) {
      if (request === historyGeneration.current) { setHistoryError(error.message); setMessage(error.message); }
      return;
    }
    if (request !== historyGeneration.current) return;
    setData(history); setRecovery(copies);
    setHistoryError('');
    setMessage(previous => previous === historyError ? '' : previous);
    setComparisonGeneration(value => value + 1);
    const browser = scanBrowserRecoveries(recoveryPrefix(project.project_id, session?.user));
    setBrowserCopies(browser.copies); setBrowserRecoveryAvailable(browser.available);
  }
  useEffect(() => { if (permitted) refresh(); }, [permitted, before, recoveryBefore, session?.user?.name, session?.user?.provider]);
  useEffect(() => {
    let stopped = false;
    setCompare(null); setComparisonError('');
    if (permitted && selected !== null) readRevisionComparison(selected, scope).then(result => { if (!stopped) setCompare(result); }).catch(error => { if (!stopped) setComparisonError(error.message); });
    return () => { stopped = true; };
  }, [selected, scope, comparisonGeneration, permitted, session?.user?.name, session?.user?.provider]);
  async function stage() {
    setBusy(true);
    try { const result = await api(`/api/project/revisions/${selected}/stage`, json('POST', { expected_revision: compare.draft_revision, scope, reason })); setMessage(`Staged draft ${result.draft_revision}. Previous draft retained as recovery ${result.preserved_recovery_id}. Open the editor to review and Apply live.`); setCompare(null); setSelected(null); await refresh(); }
    catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  }
  function importRecovery(event) {
    const file = event.currentTarget.files[0];
    event.currentTarget.value = '';
    if (file) reviewLoader.importFile(file);
  }
  function cleanupBrowserCopy(record) {
    const status = removeReviewedRecovery(record.key, record.candidate);
    setBrowserCleanup(status === 'removed' || status === 'missing' ? null : { ...record, status });
  }
  function accepted(result) {
    if (candidate.browser_key) cleanupBrowserCopy({ key: candidate.browser_key, candidate });
    selectCandidate(null);
    setMessage(`Recovered merged draft ${result.draft_revision}; open the editor to review and Apply live.`);
    refresh();
  }
  if (!permitted) return <section className="engineering"><h1>Project revisions</h1><p>Sign in with project editing permission to inspect and recover project revisions.</p></section>;
  return <section className="engineering operations" aria-label="Project revisions"><h1>Project revisions and recovery</h1>
    <p>Applied revisions contain project configuration. Restoring stages a draft for review; Apply live records a new revision. PLC memory, recipes, accounts and operation histories are not rolled back.</p>
    <p role="status">{message}</p><div className="operations-actions"><button onClick={refresh}>Refresh project history</button><a href="/">Open staged draft in editor</a></div>
    {historyError && <p role="alert">Project history unavailable. {historyError}{data && ' Showing the last received history. Refresh before staging a revision.'}</p>}
    <table className="project-changes"><thead><tr><th>Revision</th><th>Recorded user / time</th><th>Reason / source</th><th /></tr></thead><tbody>{data?.items.map(item => <tr key={item.revision}><td>{item.revision}{item.revision === data.active_revision ? ' · active' : ''}{item.baseline ? ' · baseline' : ''}</td><td>{item.actor} ({item.provider})<br />{item.timestamp}</td><td>{item.reason}{item.source_revision ? ` · derived from revision ${item.source_revision}` : ''}</td><td><button onClick={() => setSelected(item.revision)}>Compare revision {item.revision}</button></td></tr>)}</tbody></table>
    <button onClick={() => setBefore(null)}>Newest revisions</button> <button disabled={!!historyError || !data?.has_more} onClick={() => setBefore(data.next_before_revision)}>Older revisions</button>
    {selected !== null && <section aria-label="Revision comparison"><h2>Compare revision {selected}</h2><label>Restore scope<select aria-label="Restore scope" value={scope} onChange={event => setScope(event.target.value)}><option value="screens">Screens and presentation only</option><option value="project">Full project configuration</option></select></label>
      {comparisonError && <p role="alert" aria-label="Revision comparison status">{comparisonError}</p>}
      {compare?.scope === scope && compare?.revision.revision === selected && <><p>Changes to the current draft:</p><Changes items={compare.changes} /><details><summary>Changes from the active project</summary><Changes items={compare.active_changes} /></details>
        <label>Restore reason<input aria-label="Restore reason" maxLength={1000} value={reason} onChange={event => setReason(event.target.value)} /></label><button disabled={busy || !!historyError || !reason.trim()} onClick={stage}>Stage revision as draft</button><button onClick={() => exportCandidate({ project: compare.revision.project, revision: compare.revision.revision })}>Export revision JSON</button></>}
    </section>}
    <h2>Browser recovery copies</h2>
    <BrowserRecoveryCleanup cleanup={browserCleanup} onRetry={() => { cleanupBrowserCopy(browserCleanup); refresh(); }} />
    {browserRecoveryAvailable === false && <p role="status" aria-label="Browser recovery list status">Browser recovery storage is unavailable or could not be fully read. Refresh project history to retry. Readable browser copies and server recovery copies remain available.</p>}
    {browserCopies.map((item, index) => <p key={item.key}>{item.candidate.local.title} · base draft {item.candidate.base_revision} <button onClick={() => selectCandidate({ ...item.candidate, browser_key: item.key })}>Review browser copy {index + 1}</button></p>)}{browserRecoveryAvailable === true && !browserCopies.length && <p>No retained browser candidates for this project and account.</p>}
    <h2>Retained recovery copies</h2><label>Import local recovery JSON<input aria-label="Import local recovery JSON" type="file" accept="application/json,.json" onChange={importRecovery} /></label><table className="project-changes"><thead><tr><th>Time / user</th><th>Reason</th><th /></tr></thead><tbody>{recovery?.items.map(item => <tr key={item.id}><td>{item.timestamp}<br />{item.actor} ({item.provider})</td><td>{item.reason}</td><td><button onClick={() => reviewLoader.serverCopy(item.id)}>Review recovery {item.id.slice(0, 8)}</button></td></tr>)}</tbody></table>
    <button onClick={() => setRecoveryBefore(null)}>Newest recovery copies</button> <button disabled={!!historyError || !recovery?.has_more} onClick={() => setRecoveryBefore(recovery.next_before_id)}>Older recovery copies</button>
    {candidate && <MergeReview candidate={candidate} onClose={() => selectCandidate(null)} onAccepted={accepted} />}
  </section>;
}
