import React from 'react';
import { useValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization.jsx';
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

export const annotationSymbols = {
  arrow: { label: 'Arrow', path: 'M4 12h15m-6-6 6 6-6 6' },
  info: { label: 'Information', path: 'M12 11v6m0-10v.2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z' },
  warning: { label: 'Warning', path: 'M12 3 22 21H2zm0 7v4m0 3v.2' },
  check: { label: 'Check mark', path: 'm4 12 5 5L20 6' },
  circle: { label: 'Circle', path: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z' },
  diamond: { label: 'Diamond', path: 'm12 2 10 10-10 10L2 12z' },
};

export function StaticLabel({ id, label, font_size, alignment, weight }) {
  const { text } = useLocalization();
  return <div className="hmi-annotation hmi-static-label" data-control="label"
    style={{ fontSize: font_size, textAlign: alignment, fontWeight: weight }}>
    {text(`control.${id}.label`, label)}
  </div>;
}

export function ScreenSymbol({ id, label, symbol, size, rotation }) {
  const { text } = useLocalization();
  return <div className="hmi-annotation hmi-symbol" data-control="symbol">
    <svg role="img" aria-label={text(`control.${id}.label`, label)} viewBox="0 0 24 24" width={size} height={size}
      fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d={annotationSymbols[symbol]?.path} transform={`rotate(${rotation} 12 12)`} />
    </svg>
  </div>;
}

export function ProgressBar({ id, label, tag, unit, decimals, minimum, maximum, puck }) {
  const { value, valid, problem } = useValue(tag, 'number');
  const { text, ui } = useLocalization();
  const title = text(`control.${id}.label`, label);
  const reading = valid ? `${value.toFixed(decimals)} ${text(`control.${id}.unit`, unit)}`.trim() : '';
  const span = maximum - minimum;
  const outside = valid && (value < minimum || value > maximum);
  return <article className="hmi-control hmi-progress" data-control="progress">
    <span className="hmi-label">{title}</span>
    {valid ? <strong className="hmi-value">{reading}</strong> : <Quality problem={problem} tag={tag} />}
    {!(0 < span && Number.isFinite(span)) ? <Quality problem="badRange" /> : valid && <>
      <progress aria-label={title} aria-valuetext={reading} max={1}
        value={Math.max(0, Math.min(1, (value - minimum) / span))} />
      <div className="analog-scale"><span>{minimum}</span>
        {outside && <strong>{ui('outOfScale')}</strong>}<span>{maximum}</span></div>
    </>}
    <TagReference tag={tag} puck={puck} />
  </article>;
}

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
