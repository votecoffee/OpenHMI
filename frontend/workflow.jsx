import React, { useContext } from 'react';
import { Live, Quality, tagValue } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { TagReference } from './control-common.jsx';
import './workflow.css';

export function Workflow({ id, label, tag, steps = [], orientation = 'vertical', puck }) {
  const live = useContext(Live), { text, ui } = useLocalization();
  const sample = tagValue(live, tag, 'number');
  const valid = sample.valid && Number.isInteger(sample.value);
  const index = valid ? steps.findIndex(step => step.value === sample.value) : -1;
  return <article className="hmi-control hmi-workflow" data-control="workflow">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {!valid ? <Quality problem={sample.problem || 'badData'} tag={tag} />
      : index < 0 ? <Quality text={ui('workflowUnknown', { value: sample.value })} />
        : <strong>{ui('workflowPosition', { index: index + 1, count: steps.length })}</strong>}
    <ol className={`workflow-steps workflow-${orientation}`} aria-label={text(`control.${id}.label`, label)}>
      {steps.map((step, position) => <li key={step.id} data-step-id={step.id} aria-current={index === position ? 'step' : undefined}>
        <span aria-hidden="true">{position + 1}.</span><span>{text(`control.${id}.step.${step.id}`, step.label)}</span>
        {index === position && <strong>▶ {ui('workflowCurrent')}</strong>}
      </li>)}
    </ol><TagReference tag={tag} puck={puck} />
  </article>;
}

export function WorkflowFields({ value = [], onChange }) {
  const edit = (index, patch) => onChange(value.map((row, i) => i === index ? { ...row, ...patch } : row));
  const move = (index, direction) => { const next = [...value]; [next[index], next[index + direction]] = [next[index + direction], next[index]]; onChange(next); };
  return <fieldset className="chart-fields"><legend>Workflow steps</legend>{value.map((row, index) =>
    <fieldset key={row.id}><legend>Step {index + 1}</legend>
      <label>Step code<input type="number" min="-2147483648" max="2147483647" step="1" value={row.value ?? ''} onChange={event => edit(index, { value: Number.isSafeInteger(event.target.valueAsNumber) ? event.target.valueAsNumber : null })} /></label>
      <label>Step label<input value={row.label} maxLength={200} onChange={event => { if ([...event.target.value].length <= 100) edit(index, { label: event.target.value }); }} /></label>
      <button type="button" disabled={index === 0} onClick={() => move(index, -1)}>Move step up</button>
      <button type="button" disabled={index === value.length - 1} onClick={() => move(index, 1)}>Move step down</button>
      <button type="button" disabled={value.length <= 2} onClick={() => onChange(value.filter((_, i) => i !== index))}>Remove step</button>
    </fieldset>)}<button type="button" disabled={value.length >= 32} onClick={() => onChange([...value,
      { id: 'step_' + Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join(''), value: Array.from({ length: 33 }, (_, i) => i).find(code => !value.some(step => step.value === code)), label: 'New step' }])}>Add step</button>
    <p>Read-only PLC position. Reordering does not issue commands or imply that other steps completed.</p>
  </fieldset>;
}
