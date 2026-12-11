import React from 'react';
import { useValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { TagReference, formatNumeric } from './control-common.jsx';

export { LedDisplay } from './led-display.jsx';

export function TagQuality({ id, label, tag, show_age, puck }) {
  const { problem } = useValue(tag);
  const { text } = useLocalization();
  return <article className="hmi-control" data-control="tag_quality">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    <Quality problem={problem || 'tagGood'} tag={tag} showAge={show_age} />
    <TagReference tag={tag} puck={puck} />
  </article>;
}

export function NumericDisplay({ id, label, tag, unit, decimals, puck }) {
  const { value, valid, problem } = useValue(tag, 'number');
  const { text, language } = useLocalization();
  const formatted = valid ? formatNumeric(value, decimals, language.code) : '';
  return <article className="hmi-control hmi-numeric" data-control="numeric">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {valid ? <strong className="hmi-value">{formatted} <small>{text(`control.${id}.unit`, unit)}</small></strong> : <Quality problem={problem} tag={tag} />}
    <TagReference tag={tag} puck={puck} />
  </article>;
}

export { annotationSymbols, StaticLabel, ScreenSymbol } from './annotation-controls.jsx';

export { ProgressBar } from './process-controls.jsx';

export { TimeDisplay } from './time-display.jsx';

export function TextDisplay({ id, label, tag, puck }) {
  const { value, valid, problem } = useValue(tag, 'string');
  const { text } = useLocalization();
  return <article className="hmi-control" data-control="text">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {valid ? <strong className="hmi-text-value">{value}</strong> : <Quality problem={problem} tag={tag} />}
    <TagReference tag={tag} puck={puck} />
  </article>;
}

export function Indicator({ id, label, tag, on_text = 'ON', off_text = 'OFF', puck }) {
  const { value, valid, problem } = useValue(tag, 'boolean');
  const { text } = useLocalization();
  return <article className="hmi-control hmi-indicator" data-control="indicator">
    <span className="hmi-label">{text(`control.${id}.label`, label)}</span>
    {valid ? <strong className={`hmi-state ${value ? 'is-on' : ''}`}>
      <span className="binary-symbol" aria-hidden="true" />{value ? text(`control.${id}.on_text`, on_text) : text(`control.${id}.off_text`, off_text)}
    </strong> : <Quality problem={problem} tag={tag} />}
    <TagReference tag={tag} puck={puck} />
  </article>;
}
