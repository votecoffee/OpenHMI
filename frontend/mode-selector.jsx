import React, { useContext, useState } from 'react';
import { writeControlValue } from './runtime-api.mjs';
import { Live, tagValue } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { SecurityContext, SecurityLock } from './security-controls.jsx';
import { allowed } from './security-access.mjs';
import { readState, StateReadout } from './machine-readouts.jsx';

export function ModeSelector({ id, label, tag, confirmed_tag, states = [], presentation,
  security_groups = [], enabled_tag, instance_enabled_tag, puck }) {
  const live = useContext(Live);
  const { session } = useContext(SecurityContext) || {};
  const { text, ui } = useLocalization();
  const [selection, setSelection] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const permitted = allowed(session, 'runtime.write', security_groups);
  const requested = readState(live, tag);
  const confirmed = readState(live, confirmed_tag);
  const revision = live.activeRevision;
  const staleSelection = selection !== null && selection.revision !== revision;
  const selected = staleSelection ? '' : selection?.value ?? '';
  const enabled = [enabled_tag, instance_enabled_tag].every(source => {
    if (!source) return true;
    const condition = tagValue(live, source, 'boolean');
    return condition.valid && condition.value === true;
  });
  const disabled = puck?.isEditing || !permitted || !enabled || !requested.valid || !confirmed.valid || revision == null || busy;
  const controlLabel = text('control.' + id + '.label', label);
  const optionLabel = state => text('control.' + id + '.state.' + state.value, state.label);
  function select(value) {
    setMessage('');
    setSelection(value === '' ? null : { value, revision });
  }
  async function submit(event) {
    event.preventDefault();
    if (disabled || staleSelection || selected === '' || !states.some(state => state.value === selected)) return;
    setBusy(true);
    setMessage('');
    try {
      const result = await writeControlValue(id, selected, selection.revision);
      setSelection(null);
      setMessage(result.audit_status === 'pending' ? ui('valueWritePending', { id: result.operation_id }) : ui('valueWritten'));
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }
  return <article className="hmi-control security-protected" data-control="mode_selector">
    <span className="hmi-label">{controlLabel}</span>
    <div>{ui('machineRequestedMode')} <StateReadout id={id} tag={tag} sample={requested} states={states} /></div>
    <div>{ui('machineConfirmedMode')} <StateReadout id={id} tag={confirmed_tag} sample={confirmed} states={states} /></div>
    {requested.valid && confirmed.valid && requested.value !== confirmed.value && <small>{ui('machineWaitingMode')}</small>}
    <form className="machine-mode-options" onSubmit={submit}>
      {presentation === 'segments' ? <div className="machine-mode-segments" role="group" aria-label={controlLabel}>
        {states.map(state => <button key={state.value} type="button" disabled={disabled} aria-pressed={selected === state.value}
          onClick={() => select(state.value)}>{optionLabel(state)}</button>)}
      </div> : <select aria-label={controlLabel} value={selected} disabled={disabled}
        onChange={event => select(event.target.value === '' ? '' : Number(event.target.value))}>
        <option value="">{ui('machineChooseMode')}</option>
        {states.map(state => <option key={state.value} value={state.value}>{optionLabel(state)}</option>)}
      </select>}
      <button disabled={disabled || staleSelection || selected === ''}>{busy ? ui('working') : ui('machineRequestMode')}</button>
    </form>
    <span role="status" className="command-feedback">{staleSelection ? ui('editRevisionChanged') : message}</span>
    {!permitted && !puck?.isEditing && <SecurityLock label={controlLabel} permission="runtime.write" groups={security_groups} />}
  </article>;
}
