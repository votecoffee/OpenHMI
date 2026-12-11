import React, { useContext, useEffect, useState } from 'react';
import { recipeTransferPaths, recipeTransferPath, readRecipeTransferStatus, dispatchRecipeTransfer } from './recipe-transfer-api.mjs';
import { isRecipeTransferPage, requireRecipeTransferReceipt, recipeTransferFailureMessage } from './recipe-transfer-responses.mjs';
import { SecurityContext } from './security-controls.jsx';
import { allowed as hasPermission } from './security-access.mjs';

export function RecipeTransferPanel({ source, session, reason, dirty, busy, setBusy, loadingAllowed, setMessage }) {
  const { session: hmiSession } = useContext(SecurityContext);
  const canInspectCommand = hasPermission(hmiSession, 'runtime.operate');
  const [data, setData] = useState(null);
  const [selection, setSelection] = useState(null);
  const [filters, setFilters] = useState({ profile: '', production: '' });
  const [applied, setApplied] = useState(filters);
  const [before, setBefore] = useState(null);
  const [error, setError] = useState('');
  const [refreshVersion, setRefreshVersion] = useState(0);
  const [loadedVersion, setLoadedVersion] = useState(0);
  const [receipt, setReceipt] = useState(null);
  const identity = session.user?.name;
  const { historyQuery, endpoint } = recipeTransferPaths(applied, before, selection ? selection.id : null);
  useEffect(() => {
    if (!identity) { setData(null); return; }
    let stopped = false, timer;
    async function refresh() {
      try {
        const result = await readRecipeTransferStatus(endpoint);
        if (!isRecipeTransferPage(result)) throw new Error('Invalid recipe transfer status response');
        if (!stopped) {
          setData({ ...result, historyQuery });
          if (result.profiles.length) setSelection(previous => previous ?? { id: result.profiles[0].id, revision: result.active_revision });
          setLoadedVersion(refreshVersion);
          setError('');
        }
      }
      catch (problem) { if (!stopped) {
        if ([401, 403].includes(problem.status)) setData(null);
        setError(problem.message);
      } }
      if (!stopped) timer = setTimeout(refresh, 1000);
    }
    refresh(); return () => { stopped = true; clearTimeout(timer); };
  }, [identity, endpoint, historyQuery, refreshVersion]);
  if (!identity) return null;
  if (!data || (!data.profiles.length && !data.has_history)) {
    return error ? <p role="alert">PLC transfer status unavailable: {error}</p> : null;
  }
  const target = selection && selection.revision === data.active_revision && data.profiles.some(item => item.id === selection.id)
    ? selection.id : '';
  const unresolved = data.unresolved_profiles.includes(target);
  const waitingForStatus = loadedVersion !== refreshVersion;
  const allowed = identity && session.user.roles.some(role => ['operator', 'engineer', 'administrator'].includes(role));
  const verified = data.verified?.profile_id === target ? data.verified : null;
  const history = data.historyQuery === historyQuery ? data.items : null;
  async function dispatch() {
    if (!target) return;
    if (!source || !reason.trim()) { setMessage('Choose a recipe revision and enter a transfer reason.'); return; }
    setBusy(true); setReceipt(null);
    try {
      const result = requireRecipeTransferReceipt(
        await dispatchRecipeTransfer(target, source.id, source.version, selection.revision, reason),
        { profileId: target, revisionId: source.id, revisionVersion: source.version });
      setMessage(`PLC transfer requested. Transaction ${result.transaction.id}. Completion requires PLC acknowledgement and a verified running copy.${result.audit_status === 'pending' ? ' Activity journal finalization is pending.' : ''}`);
      setReceipt({ id: result.transaction.id, identity });
      setBefore(null);
      setRefreshVersion(version => version + 1);
    } catch (problem) {
      setMessage(recipeTransferFailureMessage(problem));
      setBefore(null); setRefreshVersion(version => version + 1);
    }
    finally { setBusy(false); }
  }
  return <section aria-label="PLC recipe transfers" className="recipe-transfer-panel"><h2>PLC recipe transfer</h2>
    <p>The PLC decides whether this recipe can run. Library edits and approval changes do not change its running copy.</p>
    {data.profiles.length > 0 ? <>
      <label>PLC transfer target<select aria-label="PLC transfer target" value={target} onChange={event => {
        setSelection({ id: event.target.value, revision: data.active_revision });
      }}><option value="" disabled>Select a PLC transfer target</option>
        {data.profiles.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      {!target && <p role="status">Review and select a PLC transfer target for the applied project.</p>}
      <button disabled={!target || !source || dirty || busy || !allowed || !loadingAllowed || unresolved || waitingForStatus || !!error} onClick={dispatch}>Transfer revision to PLC</button>
    </> : <p>No PLC transfer targets are configured. Recorded transfers are available below.</p>}
    {receipt && receipt.identity === identity && canInspectCommand && <p>
      <a href={`/commands?transaction=${receipt.id}`}>View command transaction #{receipt.id}</a>
    </p>}
    {waitingForStatus && !error && <p role="status">Waiting for the latest PLC transfer status.</p>}
    {unresolved && <p role="status">This target has an unresolved transfer. Verify its outcome before another request.</p>}
    {error && <p role="alert">PLC transfer status unavailable: {error}. Retained records may be outdated.</p>}
    {target && !error && data.verified_profile === target && !verified && <p>No verified transfer for the applied target configuration.</p>}
    {verified && <div className="loaded-recipe"><div>{verified.snapshot.content.image_id && <img className="recipe-image" src={`/api/recipe-images/${verified.snapshot.content.image_id}`} alt={verified.snapshot.content.title} />}</div><div><strong>Verified transfer record: {verified.snapshot.content.title}</strong><p>{verified.snapshot.code} · revision {verified.snapshot.number} · {verified.snapshot.production_approved ? 'Production approved' : 'Test / not production approved'}</p><p>Verified at {verified.transaction.updated_at}. This is historical evidence; the PLC may change its running copy independently.</p></div></div>}
    <h3>Transfer history</h3>
    <form className="operations-filters" onSubmit={event => {
      event.preventDefault();
      setApplied({ ...filters, profile: filters.profile.trim() });
      setBefore(null);
    }}>
      <label>History target ID<input value={filters.profile} maxLength={60}
        onChange={event => setFilters({ ...filters, profile: event.target.value })} /></label>
      <label>Captured production status<select aria-label="Captured production status" value={filters.production}
        onChange={event => setFilters({ ...filters, production: event.target.value })}>
        <option value="">All production states</option>
        <option value="true">Production approved</option>
        <option value="false">Test / not production approved</option>
      </select></label>
      <button>Apply transfer history filters</button>
    </form>
    <table className="recipe-history"><thead><tr><th>Recipe / transfer</th><th>Captured target</th><th>Production status</th><th>PLC outcome</th><th>Details</th></tr></thead><tbody>{history?.map(item => <tr key={item.id}>
      <td>{item.snapshot.content.title} · {item.snapshot.code} r{item.snapshot.number}<br />
        {canInspectCommand ? <a href={`/commands?transaction=${item.id}`}>Transfer #{item.id}</a> : `Transfer #${item.id}`} · sequence {item.transaction.sequence}</td>
      <td>{item.profile.name} ({item.profile_id})
        {!data.profiles.some(profile => profile.id === item.profile_id) && <><br />Retired target</>}</td>
      <td>{item.snapshot.production_approved ? 'Production approved' : 'Test / not production approved'}<br />{item.snapshot.approved_by && `Approved by ${item.snapshot.approved_by}`}</td>
      <td>{item.transaction.state}{item.transaction.result_code !== null ? ` · result ${item.transaction.result_code}` : ''}</td>
      <td><details><summary>Transfer details</summary><p>Requested by {item.snapshot.transferred_by}: {item.snapshot.transfer_reason}</p><p>{item.transaction.error}</p>{item.transaction.events.map((event, i) => <p key={i}>{event.state}: {event.detail}</p>)}<p>Content hash: {item.snapshot.content_hash}</p><p>Transfer hash: {item.transfer_hash}</p>
        <p><a href={recipeTransferPath(item.id, { download: true })}>Download recipe transfer JSON</a></p>
        <a href={`/activity?search=${encodeURIComponent(item.transaction.operation_id)}`}>Operator activity</a></details></td>
    </tr>)}</tbody></table>
    {history?.length === 0 && <p>{applied.profile || applied.production ? 'No recipe transfers match these filters.' : 'No recipe transfers on this page.'}</p>}
    <button onClick={() => setBefore(null)}>Newest transfers</button> <button disabled={!!error || !history || !data.has_more} onClick={() => setBefore(data.next_before_id)}>Older transfers</button>
  </section>;
}
