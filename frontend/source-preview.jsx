import React, { useContext, useEffect, useRef, useState } from 'react';
import { readRuntimeSnapshot } from './api.mjs';
import { SecurityContext } from './security-controls.jsx';
import { allowed } from './security-access.mjs';
import { Live } from './live-quality.jsx';
import { projectScreens } from './model.mjs';
import { previewSource, isSourcePreviewContext, MAX_SOURCE_REQUEST_BYTES } from './source-preview-api.mjs';
import { renderSourceSnapshot, snapshotDocument } from './source-snapshot.jsx';
import { loadPreviewImages, loadPreviewStyles, releasePreviewImages } from './source-preview-assets.mjs';
import './source-preview.css';

export function SourcePreview({ catalog }) {
  const { session } = useContext(SecurityContext) ?? {}, live = useContext(Live);
  const canEdit = allowed(session, 'project.edit');
  const owner = session?.user ? `${session.user.provider}:${session.user.name}` : session?.configured ? 'signed-out' : 'unsecured';
  const [context, setContext] = useState(null), [text, setText] = useState(''), [snapshot, setSnapshot] = useState(null);
  const [report, setReport] = useState(null), [busy, setBusy] = useState(false), [message, setMessage] = useState('');
  const [confirmed, setConfirmed] = useState(false), [authorizedOwner, setAuthorizedOwner] = useState(null);
  const generation = useRef(0), styles = useRef(null), pending = useRef(null);
  useEffect(() => () => releasePreviewImages(snapshot?.images), [snapshot?.images]);

  async function refresh() {
    pending.current?.abort();
    const current = ++generation.current;
    setConfirmed(false); setBusy(true);
    try {
      const state = await readRuntimeSnapshot('/api/project');
      if (!isSourcePreviewContext(state)) throw new Error('Source project context is malformed or unsupported');
      if (generation.current === current) { setContext(state); setMessage('Project context refreshed. Validate the working request before review.'); }
    } catch (error) {
      if (generation.current === current) {
        setContext(null); setMessage(error.message);
        if (error.project_changed || [401, 403].includes(error.status)) { setSnapshot(null); setReport(null); setText(''); }
      }
    } finally { if (generation.current === current) setBusy(false); }
  }

  useEffect(() => {
    pending.current?.abort();
    generation.current++;
    setText(''); setSnapshot(null); setReport(null); setContext(null); setConfirmed(false); setAuthorizedOwner(owner);
    if (canEdit) refresh();
    return () => { generation.current++; pending.current?.abort(); };
  }, [canEdit, owner]);

  function edit(value) {
    pending.current?.abort();
    generation.current++; setBusy(false); setText(value); setConfirmed(false); setReport(null);
    setMessage('Working request changed. Validate to update the rendered preview.');
  }

  async function validate() {
    pending.current?.abort();
    const controller = new AbortController(); pending.current = controller;
    const current = ++generation.current, submitted = text;
    setBusy(true); setConfirmed(false); setMessage('Validating source preview…');
    let images;
    try {
      const { data, request } = await previewSource(submitted, context, { signal: controller.signal });
      if (generation.current !== current) return;
      setReport(data);
      if (!data.ready) { setMessage('Source has conflicts or validation diagnostics. Showing the last valid rendered preview.'); return; }
      const project = data.candidate_project;
      images = await loadPreviewImages(project, request, context, { signal: controller.signal });
      const css = styles.current ?? await loadPreviewStyles({ signal: controller.signal }); styles.current = css;
      const screenId = projectScreens(project).some(screen => screen.id === snapshot?.screenId) ? snapshot.screenId : 'overview';
      const html = snapshotDocument(renderSourceSnapshot(project, screenId, catalog, live), css, images);
      if (generation.current !== current) { releasePreviewImages(images); return; }
      setSnapshot({ project, images, css, html, screenId, hash: data.candidate_hash, revision: data.draft_revision,
        secretReferences: Object.keys(request.source.secret_references ?? {}).sort() });
      images = null;
      setConfirmed(true); setMessage('Validated read-only preview. No draft was staged or applied.');
    } catch (error) {
      releasePreviewImages(images);
      if (generation.current === current) {
        setMessage(error.message + ' Showing the last valid rendered preview.');
        if (error.project_changed || [401, 403].includes(error.status)) { setSnapshot(null); setReport(null); setText(''); }
      }
    } finally { if (generation.current === current) { setBusy(false); pending.current = null; } }
  }

  function renderCached(screenId = snapshot.screenId) {
    try {
      const html = snapshotDocument(renderSourceSnapshot(snapshot.project, screenId, catalog, live), snapshot.css, snapshot.images);
      setSnapshot(previous => ({ ...previous, screenId, html }));
    } catch (error) { setMessage(error.message + ' Previous rendered preview retained.'); }
  }

  function choose(path, value) {
    try {
      const request = JSON.parse(text);
      request.choices = { ...(request.choices ?? {}) };
      if (value) request.choices[path] = value; else delete request.choices[path];
      edit(JSON.stringify(request, null, 2));
      setReport(previous => previous ?? { ...report, conflicts: report.conflicts.map(item => item.path === path ? { ...item, choice: value || null } : item) });
      setMessage('Choice updated in the working request. Validate again before review.');
    } catch (error) { setMessage(error.message); }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
    const link = document.createElement('a'); link.href = url; link.download = 'openhmi-source-working-request.json';
    link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  if (!canEdit || owner !== authorizedOwner) return <main className="source-preview"><h1>Source preview</h1><p>Sign in with project.edit permission to review source.</p></main>;
  return <main className="source-preview"><h1>Source preview</h1>
    <p>Render a prepared source request without operating equipment. Values use existing cached samples; changed bindings wait for data. This page adds no acquisition demand.</p>
    <button onClick={refresh} disabled={busy}>Refresh project context</button>
    {context && <p>Draft revision {context.draft_revision} · {context.project_id}</p>}
    <label>Prepared source request<input type="file" accept="application/json,.json" disabled={busy} onChange={async event => {
      const file = event.target.files?.[0]; if (!file) return;
      if (file.size > MAX_SOURCE_REQUEST_BYTES) { setMessage('Source request exceeds 97 MiB'); return; }
      const current = ++generation.current;
      pending.current?.abort();
      setBusy(false);
      try { const value = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(await file.arrayBuffer()); if (generation.current === current) edit(value); }
      catch (error) { if (generation.current === current) setMessage(error.message); }
    }} /></label>
    <label>Working request JSON<textarea rows={8} value={text} onChange={event => edit(event.target.value)} /></label>
    <button onClick={validate} disabled={busy || !context || !text}>Validate and preview</button>
    <button onClick={download} disabled={!text}>Download working request</button>
    <p role="status" aria-label="Source preview status">{message}</p>
    {snapshot && !confirmed && <p role="alert">Showing the last valid preview. Current edits or context have not been confirmed.</p>}
    {report?.conflicts?.length > 0 && <fieldset disabled={busy}><legend>Resolve reported conflicts</legend>{report.conflicts.map(item =>
      <label key={item.path}>{item.path}<select aria-label={`Choice ${item.path}`} value={item.choice ?? ''} onChange={event => choose(item.path, event.target.value)}>
        <option value="">Choose explicitly</option><option value="local">Local source</option><option value="current">Current server</option>
      </select><details><summary>Base / local / current values</summary><pre>{JSON.stringify({ base: item.base, local: item.local, current: item.current }, null, 2)}</pre></details></label>)}</fieldset>}
    {report?.diagnostics?.map((item, index) => <p role="alert" key={index}>{item.code}: {item.message}</p>)}
    {snapshot && <section aria-label="Last valid source preview"><p>Candidate {snapshot.hash} · reviewed draft revision {snapshot.revision}</p>
      {snapshot.secretReferences.length > 0 && <p>Destination-only initial values: {snapshot.secretReferences.join(', ')}. Source placeholders are empty; staging retains the destination values.</p>}
      <label>Preview screen<select value={snapshot.screenId} onChange={event => renderCached(event.target.value)}>{projectScreens(snapshot.project).map(screen => <option key={screen.id} value={screen.id}>{screen.title}</option>)}</select></label>
      <button onClick={() => renderCached()}>Refresh cached values</button>
      <p>Read-only snapshot: scripts, camera frames, history polling and control actions do not run. Stage a reviewed request through the existing source API; Apply remains separate.</p>
      <iframe title="Read-only source screen preview" sandbox="allow-same-origin" srcDoc={snapshot.html} />
    </section>}
  </main>;
}
