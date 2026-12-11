import React, { useContext } from 'react';
import { Live, tagValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { validRange, percentage, readout } from './chart-values.mjs';
import './charts.css';

function RadarPlot({ rows, label }) {
  if (rows.length < 3) return null;
  function point(index, fraction) {
    const angle = index * 2 * Math.PI / rows.length - Math.PI / 2;
    return [120 + 88 * fraction * Math.cos(angle), 120 + 88 * fraction * Math.sin(angle)];
  }
  const profile = rows.map((row, index) => row.valid && row.configured ? point(index, row.position / 100) : null);
  return <svg className="radar-plot" role="img" aria-label={label} viewBox="0 0 240 240">
    {[0.25, 0.5, 0.75, 1].map(fraction => <polygon key={fraction} className="radar-grid"
      points={rows.map((_, index) => point(index, fraction).join(',')).join(' ')} />)}
    {rows.map((_, index) => {
      const [x, y] = point(index, 1), [labelX, labelY] = point(index, 1.2);
      return <g key={index}><line className="radar-grid" x1="120" y1="120" x2={x} y2={y} />
        <text x={labelX} y={labelY} textAnchor="middle" dominantBaseline="middle">{index + 1}</text></g>;
    })}
    {profile.every(Boolean) && <polygon data-radar-profile="" className="radar-profile" points={profile.map(point => point.join(',')).join(' ')} />}
    {profile.map((point, index) => point && <circle key={index} className="radar-dot" cx={point[0]} cy={point[1]} r="3" />)}
  </svg>;
}

export function ProcessChart({ id, label, series = [], minimum, maximum, unit, radar, live, puck }) {
  const { text, ui, language } = useLocalization();
  const title = text(`control.${id}.label`, label);
  const scaleOK = radar || validRange(minimum, maximum);
  const rows = series.map((item, index) => {
    const low = radar ? item.minimum : minimum, high = radar ? item.maximum : maximum;
    const { value, valid, problem } = tagValue(live, item.tag, 'number');
    const configured = validRange(low, high);
    const prefix = `control.${id}.series.${index}`;
    return {
      ...item, label: text(prefix + '.label', item.label || item.tag),
      unit: radar ? text(prefix + '.unit', item.unit) : text(`control.${id}.unit`, unit),
      low, high, value, valid, problem, configured, outside: valid && configured && (value < low || value > high),
      position: valid && configured ? percentage(value, low, high) : 0,
    };
  });
  const zero = !radar && scaleOK ? percentage(0, minimum, maximum) : 0;
  const legend = <ul className="chart-series">
    {rows.map((row, index) => <li key={index} data-chart-tag={row.tag}>
      <div className="chart-row"><span>{radar && `${index + 1}. `}{row.label}</span>
        {row.valid ? <strong className="chart-value">{readout(row.value, row.decimals, language.code)} {row.unit}</strong>
          : <Quality problem={row.problem} tag={row.tag} />}
      </div>
      {radar ? <small>{row.configured ? `${row.low} – ${row.high} ${row.unit || ''}` : <Quality problem="badRange" />}</small>
        : scaleOK && <div className={row.valid ? 'bar-track' : 'bar-track chart-invalid'} aria-hidden="true" dir="ltr">
          {row.valid && <span className="bar-fill" data-bar-fill="" style={{
            left: Math.min(zero, row.position) + '%', width: Math.abs(zero - row.position) + '%',
          }} />}
          <span className="bar-zero" style={{ left: zero + '%' }} />
        </div>}
      {row.outside && <strong className="range-deviation">{ui('outOfScale')}</strong>}
      {puck?.isEditing && <span className="hmi-source">{row.tag}</span>}
    </li>)}
  </ul>;
  return <article className="hmi-control hmi-chart" data-control={radar ? 'radar' : 'bar'}>
    <span className="hmi-label">{title}</span>
    {!scaleOK && <Quality problem="badRange" />}
    {radar ? <div className="chart-plot-content"><RadarPlot rows={rows} label={title} />{legend}</div> : legend}
    {!radar && scaleOK && <div className="analog-scale" dir="ltr">
      <span>{minimum}</span><span>{text(`control.${id}.unit`, unit)}</span><span>{maximum}</span>
    </div>}
  </article>;
}

export function LiveChart(props) {
  const live = useContext(Live);
  return <ProcessChart {...props} live={live} />;
}
