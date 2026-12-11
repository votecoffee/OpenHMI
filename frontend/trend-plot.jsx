import React, { useId } from 'react';
import { useLocalization } from './localization-core.jsx';
import { goodSample, yPosition } from './trend-samples.mjs';

const gridTimes = [0, 150, 300, 450, 600];

export const Trace = React.memo(function Trace({ series, start, seconds }) {
  const segments = [];
  let points = null;
  for (const row of series.samples) {
    if (!goodSample(row, series.digital)) {
      points = null;
      continue;
    }
    const x = 600 * (row.epoch - start) / seconds;
    const y = series.digital ? (row.value ? 5 : 23) : yPosition(row.value, series.range);
    if (!points) {
      points = [];
      segments.push(points);
    }
    if (series.digital && points.length) points.push([x, points.at(-1)[1]]);
    points.push([x, y]);
  }
  return <g data-trend-tag={series.tag}>{segments.map((points, index) => points.length === 1
    ? <circle key={index} cx={points[0][0]} cy={points[0][1]} r="2" fill={series.color} />
    : <polyline key={index} points={points.map(point => point.join(',')).join(' ')} fill="none"
      stroke={series.color} strokeDasharray={series.dash} strokeWidth="1.6" vectorEffect="non-scaling-stroke" />)}</g>;
}, (previous, next) => {
  const before = previous.series, after = next.series;
  return previous.start === next.start && previous.seconds === next.seconds && before.samples === after.samples
    && before.tag === after.tag && before.digital === after.digital && before.color === after.color
    && before.dash === after.dash && before.range?.[0] === after.range?.[0] && before.range?.[1] === after.range?.[1];
});

export function TrendPlot({ analog, digital, start, seconds, historical, label, cursor, pinned, setCursor, hasHistory }) {
  const clipId = useId();
  const { ui } = useLocalization();
  function inspect(fraction, pinned) {
    const position = Math.max(0, Math.min(1, fraction));
    if (!pinned) setCursor({ fraction: position });
    else if (hasHistory) setCursor({ epoch: start + position * seconds });
  }
  function point(event) {
    if (!event.isPrimary || pinned && event.pointerType === 'mouse' && event.type === 'pointermove') return;
    const matrix = event.currentTarget.getScreenCTM();
    if (!matrix) return;
    const location = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    if (Number.isFinite(location.x)) inspect(location.x / 600, event.pointerType !== 'mouse');
  }
  function key(event) {
    if (event.key === 'Escape' && cursor !== null) { event.preventDefault(); setCursor(null); return; }
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    inspect((cursor ?? 0.5) + (event.key === 'ArrowLeft' ? -0.01 : 0.01), true);
  }
  const pointer = { onPointerMove: point, onPointerDown: point };
  const line = height => cursor != null && <line className="trend-cursor" data-trend-cursor=""
    x1={cursor * 600} x2={cursor * 600} y1="0" y2={height} vectorEffect="non-scaling-stroke" />;
  return <div className="trend-plot" dir="ltr" tabIndex={0} aria-label={ui('trendTimeline', { label })}
    onPointerLeave={event => {
      if (event.pointerType === 'mouse') setCursor(previous => previous?.epoch === undefined ? null : previous);
    }} onKeyDown={key}>
    {analog.length > 0 && <div className="trend-plot-row">
      <span>{ui('trendAnalog')}</span>
      <svg role="img" aria-label={ui('trendPlot', { label })} viewBox="0 0 600 160" preserveAspectRatio="none" {...pointer}>
        <defs><clipPath id={clipId}><rect width="600" height="160" /></clipPath></defs>
        <path className="trend-grid" d="M0 40H600 M0 80H600 M0 120H600" />
        {gridTimes.map(x => <path key={x} className="trend-grid" d={`M${x} 0V160`} />)}
        <g clipPath={`url(#${clipId})`}>{analog.filter(item => item.range).map(item => <Trace key={item.binding} series={item} start={start} seconds={seconds} />)}</g>
        {line(160)}
      </svg>
    </div>}
    {digital.map(item => <div className="trend-plot-row trend-lane" key={item.binding} data-trend-lane={item.tag}>
      <span title={item.tag}>{item.tag}</span>
      <svg role="img" aria-label={ui('trendBooleanHistory', { tag: item.tag })} viewBox="0 0 600 28" preserveAspectRatio="none" {...pointer}>
        <path className="trend-grid" d="M0 5H600 M0 23H600" />
        {gridTimes.map(x => <path key={x} className="trend-grid" d={`M${x} 0V28`} />)}
        <Trace series={item} start={start} seconds={seconds} />
        {line(28)}
      </svg>
    </div>)}
    <div className="trend-plot-row"><span>{ui('time')}</span><div className="trend-time">
      <span>{ui('trendSeconds', { count: -seconds })}</span><span>{ui(historical ? 'trendEnd' : 'trendNow')}</span>
    </div></div>
  </div>;
}
