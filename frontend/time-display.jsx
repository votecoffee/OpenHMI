import React from 'react';
import { useValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { TagReference } from './control-common.jsx';
import { formatUtcEpoch } from './utc-time.mjs';

function formatDuration(value, sourceUnit, decimals) {
  const scale = 10 ** decimals;
  const ticks = Math.round(value * (sourceUnit === 'milliseconds' ? scale / 1000 : scale));
  if (value < 0 || !Number.isSafeInteger(ticks)) return '';
  const fraction = ticks % scale;
  const whole = (ticks - fraction) / scale;
  const hours = Math.floor(whole / 3600);
  const minutes = Math.floor(whole / 60) % 60;
  const clock = [hours, minutes, whole % 60].map(part => String(part).padStart(2, '0')).join(':');
  return decimals ? clock + '.' + String(fraction).padStart(decimals, '0') : clock;
}

export function TimeDisplay({ id, label, tag, puck, source_unit, decimals = 0, duration = false }) {
  const { value, valid, problem } = useValue(tag, 'number');
  const { text, ui } = useLocalization();
  const reading = valid ? (duration ? formatDuration(value, source_unit, decimals) : formatUtcEpoch(value)) : '';
  return <article className="hmi-control hmi-time-display" data-control={duration ? 'duration' : 'date_time_display'}>
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {!valid ? <Quality problem={problem} tag={tag} /> : reading ? <strong className="hmi-value">{reading}</strong>
      : <strong className="range-deviation">{ui(duration ? 'durationInvalid' : 'dateTimeInvalid')}</strong>}
    <TagReference tag={tag} puck={puck} />
  </article>;
}
