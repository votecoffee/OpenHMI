import React, { useId, useRef, useState } from 'react';
import { useLocalization } from './localization-core.jsx';
import { GridPageScope } from './grid-page-state.jsx';
import './canvas-tabs.css';

export function CanvasTabs({ id, container, renderMember, editing, preview }) {
  const { text, ui } = useLocalization(), prefix = useId(), refs = useRef({});
  const panels = container.panels;
  const [selected, select] = useState(panels[0].id), [focused, focus] = useState(panels[0].id);
  const chosen = panels.find(panel => panel.id === (editing ? preview : selected)) ?? panels[0];
  const focusId = panels.some(panel => panel.id === focused) ? focused : chosen.id;
  return <GridPageScope key={JSON.stringify([id, container.members])}><div className="canvas-tabs"><div role="tablist" aria-label={ui('canvasTabs')}>
    {panels.map((panel, index) => <button key={panel.id} type="button" role="tab" id={`${prefix}-tab-${panel.id}`}
      ref={node => { refs.current[panel.id] = node; }} aria-selected={chosen.id === panel.id}
      aria-controls={`${prefix}-panel-${panel.id}`} tabIndex={focusId === panel.id ? 0 : -1} disabled={editing}
      onClick={() => { select(panel.id); focus(panel.id); }} onKeyDown={event => {
        const next = event.key === 'ArrowRight' ? (index + 1) % panels.length : event.key === 'ArrowLeft' ? (index + panels.length - 1) % panels.length : event.key === 'Home' ? 0 : event.key === 'End' ? panels.length - 1 : null;
        if (next !== null) { event.preventDefault(); focus(panels[next].id); refs.current[panels[next].id]?.focus(); }
      }}>{text(`control.${id}.panel.${panel.id}`, panel.label)}</button>)}
  </div>{panels.map(panel => <div key={panel.id} role="tabpanel" id={`${prefix}-panel-${panel.id}`} aria-labelledby={`${prefix}-tab-${panel.id}`} hidden={panel.id !== chosen.id} tabIndex={panel.id === chosen.id ? 0 : -1}>
    {panel.id === chosen.id && panel.members.map(member => <div key={member} className="canvas-member">{renderMember(member)}</div>)}
  </div>)}</div></GridPageScope>;
}

export function CanvasTabFields({ container, change, preview, setPreview, labels }) {
  const edit = (id, patch) => change({ ...container, panels: container.panels.map(panel => panel.id === id ? { ...panel, ...patch } : panel) });
  return <fieldset><legend>Tab panels</legend>
    <label>Preview panel<select value={container.panels.some(panel => panel.id === preview) ? preview : container.panels[0].id} onChange={event => setPreview(event.target.value)}>
      {container.panels.map(panel => <option key={panel.id} value={panel.id}>{panel.label}</option>)}
    </select></label>
    {container.panels.map(panel => <fieldset key={panel.id}><legend>{panel.label}</legend>
      <label>Panel label<input value={panel.label} maxLength={200} onChange={event => { if ([...event.target.value].length >= 1 && [...event.target.value].length <= 100) edit(panel.id, { label: event.target.value }); }} /></label>
      <button type="button" disabled={container.panels.length <= 2} onClick={() => {
        const panels = container.panels.filter(item => item.id !== panel.id).map((item, i) => i === 0 ? { ...item, members: [...item.members, ...panel.members] } : item);
        change({ ...container, panels });
      }}>Remove panel</button>
    </fieldset>)}
    <button type="button" disabled={container.panels.length >= 20} onClick={() => {
      const id = 'panel_' + Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('');
      change({ ...container, panels: [...container.panels, { id, label: 'New panel', members: [] }] }); setPreview(id);
    }}>Add panel</button>
    {container.members.map(member => <label key={member}>{labels(member)} panel<select value={container.panels.find(panel => panel.members.includes(member)).id} onChange={event => change({ ...container,
      panels: container.panels.map(panel => ({ ...panel, members: [...panel.members.filter(item => item !== member), ...(panel.id === event.target.value ? [member] : [])] })) })}>
      {container.panels.map(panel => <option key={panel.id} value={panel.id}>{panel.label}</option>)}
    </select></label>)}
    <p>Only the selected panel mounts widgets. Switching discards unsent local edits. All panel tags keep the screen subscription.</p>
  </fieldset>;
}
