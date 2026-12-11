import React, { useContext, useEffect, useRef, useState } from 'react';
import { SecurityContext } from './security-controls.jsx';
import { allowed, canInspect } from './security-access.mjs';
import { readPythonWorker, restartPythonWorker } from './python-worker-api.mjs';

const labels = { stopped: 'Stopped', starting: 'Starting', ready: 'Ready', busy: 'Running an action',
  fault: 'Faulted', closed: 'Closed' };

export function PythonWorkerPanel() {
  const { session } = useContext(SecurityContext);
  const permitted = canInspect(session, 'diagnostics.view');
  const canRecover = allowed(session, 'project.edit');
  const actor = `${session?.user?.provider ?? ''}:${session?.user?.name ?? ''}`;
  const [state, setState] = useState(null), [reason, setReason] = useState('');
  const [notice, setNotice] = useState(''), [pending, setPending] = useState(false);
  const [recoveryError, setRecoveryError] = useState('');
  const sequence = useRef(0), busy = useRef(false);
  useEffect(() => {
    setState(null); setNotice(''); setRecoveryError(''); setReason(''); setPending(false); busy.current = false;
    let stopped = false, timer;
    ++sequence.current;
    async function tick() {
      if (!busy.current) {
        const token = ++sequence.current;
        try {
          const data = await readPythonWorker();
          if (!stopped && token === sequence.current) setState({ data, fresh: true, receivedAt: new Date() });
          if (data === null) return;
        } catch (error) {
          if (!stopped && token === sequence.current) setState(previous => ({
            ...(error.status === 401 || error.status === 403 ? {} : previous), fresh: false, error: error.message,
          }));
        }
      }
      if (!stopped) timer = setTimeout(tick, 2000);
    }
    if (permitted) tick();
    return () => { stopped = true; clearTimeout(timer); ++sequence.current; };
  }, [permitted, actor]);

  async function recover(event) {
    event.preventDefault();
    if (busy.current || !state?.fresh || !state.data?.can_restart || !canRecover) return;
    busy.current = true; setPending(true); setNotice(''); setRecoveryError('');
    const token = ++sequence.current;
    try {
      const data = await restartPythonWorker(state.data, reason);
      if (token === sequence.current) {
        setState({ data, fresh: true, receivedAt: new Date() }); setReason('');
        setNotice('Worker restarted. Review Activity for the previous action outcome.');
      }
    } catch (error) {
      if (token === sequence.current) {
        const operation = error.operation_id && !error.message.includes(error.operation_id) ? ` Operation ${error.operation_id}.` : '';
        setState(previous => ({ ...previous, fresh: false }));
        setRecoveryError(`${error.message}${operation} Review Activity before another attempt.`);
      }
    } finally {
      if (token === sequence.current) { busy.current = false; setPending(false); }
    }
  }

  if (!permitted) return null;
  const data = state?.data;
  return <section aria-label="Python computation worker">
    <h2>Python computation worker</h2>
    {(state?.error || recoveryError) && <p role="alert">
      {state?.error && <>{state.error}{data && <> Showing last confirmed status from {state.receivedAt.toLocaleTimeString()}.</>} </>}
      {recoveryError}
    </p>}
    {!state && <p role="status">Waiting for Python worker status.</p>}
    {state?.fresh && data === null && <p>No Python worker is selected for this project.</p>}
    {data && <>
      <p><strong>{labels[data.phase]}</strong> · Starts: {data.attempts} · Restarts remaining: {data.remaining_attempts}</p>
      {data.retry_after_seconds > 0 && <p>Recovery backoff: {data.retry_after_seconds.toFixed(1)} s at last check.</p>}
      {(data.error || data.startup_error || data.recovery_error) && <p>{data.recovery_error || data.startup_error || data.error}</p>}
      <p>Configured actions: {data.catalog.map(item => item.label).join(', ') || 'None registered'}</p>
      {data.source_sha256 && <p>Selected source: <code title={data.source_sha256}>{data.source_sha256.slice(0, 12)}</code></p>}
      <form onSubmit={recover}>
        <label>Recovery note (optional)<input maxLength={500} value={reason} disabled={pending || !canRecover}
          onChange={event => setReason(event.target.value)} /></label>
        <button type="submit" disabled={!state.fresh || !data.can_restart || !canRecover || pending}>
          {pending ? 'Restarting Python worker…' : 'Restart Python worker'}</button>
      </form>
      {!canRecover && <p>Project-edit permission is required to restart Python.</p>}
      <p>Recovery re-runs the unchanged selected module. Previous actions are not replayed.</p>
    </>}
    {notice && <p role="status">{notice}</p>}
  </section>;
}
