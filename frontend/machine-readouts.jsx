import React, { useContext } from 'react';
import { Live, Quality, tagValue } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { symbols } from './machine-symbols.mjs';

export function Bitfield({ id, label, tag, bits = [] }) {
  const live = useContext(Live);
  const { text, ui } = useLocalization();
  const sample = tagValue(live, tag, 'number');
  const inRange = sample.valid && Number.isInteger(sample.value) && sample.value >= -(2 ** 31) && sample.value < 2 ** 32;
  const word = inRange ? sample.value >>> 0 : null;
  return <article className="hmi-control" data-control="bitfield">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {!sample.valid ? <Quality problem={sample.problem} tag={tag} /> : word === null
      ? <strong className="range-deviation">{ui('bitfieldRange')}</strong>
      : <code dir="ltr">0x{word.toString(16).toUpperCase().padStart(8, '0')}</code>}
    <ul className="hmi-bitfield">
      {bits.map(({ bit, label }) => {
        const on = word !== null && ((word >>> bit) & 1) === 1;
        return <li key={bit} data-bit={bit}>
          <span className="bitfield-position">{ui('bitfieldPosition', { bit })}</span>
          <span>{text(`control.${id}.bit.${bit}`, label)}</span>
          {word === null ? <span role="img" aria-label={ui('machineUnavailable')}>—</span>
            : <strong>{ui(on ? 'on' : 'off')}</strong>}
        </li>;
      })}
    </ul>
  </article>;
}

export function StackLight({ id, label, lamps = [], orientation = 'vertical' }) {
  const live = useContext(Live);
  const { text, ui } = useLocalization();
  return <article className="hmi-control" data-control="stack_light">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    <ul className={`hmi-stack-light ${orientation}`}>
      {lamps.map((lamp, index) => {
        const sample = tagValue(live, lamp.tag, 'boolean');
        const state = !sample.valid ? 'unavailable' : sample.value === lamp.active_when ? 'on' : 'off';
        return <li key={index} data-lamp-state={state}>
          <span className="stack-lamp" style={{ '--lamp-color': lamp.color }} aria-hidden="true" />
          <span className="stack-lamp-label">{text(`control.${id}.lamp.${index}`, lamp.label)}</span>
          {sample.valid ? <strong>{ui(state)}</strong> : <Quality problem={sample.problem} tag={lamp.tag} />}
        </li>;
      })}
    </ul>
  </article>;
}

export function readState(live, tag) {
  const sample = tagValue(live, tag, 'number');
  return sample.valid && !Number.isSafeInteger(sample.value) ? { ...sample, valid: false, problem: 'badData' } : sample;
}

export function StateReadout({ id, tag, sample, states }) {
  const { text, ui } = useLocalization();
  if (!sample.valid) return <Quality problem={sample.problem} tag={tag} />;
  const state = states.find(item => item.value === sample.value);
  if (!state) return <strong>{ui('machineUnknownState', { value: sample.value })}</strong>;
  return <strong className="machine-state-value">
    <span style={{ color: state.color }} aria-hidden="true">{symbols[state.symbol]}</span>
    {text('control.' + id + '.state.' + state.value, state.label)}
  </strong>;
}

export function MultiState({ id, label, tag, states = [] }) {
  const live = useContext(Live);
  const { text } = useLocalization();
  return <article className="hmi-control" data-control="multi_state">
    <span className="hmi-label">{text('control.' + id + '.label', label)}</span>
    <StateReadout id={id} tag={tag} sample={readState(live, tag)} states={states} />
  </article>;
}

export function PermissiveList({ id, label, checks = [] }) {
  const live = useContext(Live);
  const { text, ui } = useLocalization();
  const rows = checks.map(check => ({ ...check, ...tagValue(live, check.tag, 'boolean') }));
  const status = rows.some(row => !row.valid) ? 'machineUnavailable'
    : rows.every(row => row.value === row.expected) ? 'machineReady' : 'machineBlocked';
  return <article className="hmi-control" data-control="permissives">
    <span className="hmi-label">{text('control.' + id + '.label', label)}</span>
    <strong>{ui(status)}</strong>
    <ul className="machine-permissives">{rows.map((row, index) => <li key={index}>
      <span>{text('control.' + id + '.check.' + index, row.label)}</span>
      {row.valid ? <strong>{row.value === row.expected ? '✓ ' + ui('machineReady') : '× ' + ui('machineBlocked')}</strong>
        : <Quality problem={row.problem} tag={row.tag} />}
    </li>)}</ul>
  </article>;
}
