import React, { useContext } from 'react';
import { Live, tagValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { readout, chartColors } from './chart-values.mjs';
import './charts.css';

function PiePlot({ shares, label }) {
  const point = (fraction, radius) => {
    const angle = (fraction - 0.25) * 2 * Math.PI;
    return [50 + radius * Math.cos(angle), 50 + radius * Math.sin(angle)];
  };
  let edge = 0;
  return <svg className="pie-plot" role="img" aria-label={label} viewBox="0 0 100 100">
    {shares.map((share, index) => {
      if (share === 0) return null;
      const start = edge;
      edge += share;
      const [x, y] = point(start + share / 2, share === 1 ? 0 : 29);
      return <g key={index} data-pie-slice={index + 1} fill={chartColors[index]}>
        {share === 1 ? <circle cx="50" cy="50" r="44" /> : <path d={
          `M50,50 L${point(start, 44)} A44,44 0 ${share > 0.5 ? 1 : 0} 1 ${point(edge, 44)} Z`
        } />}
        {share >= 0.1 && <text x={x} y={y} textAnchor="middle" dominantBaseline="central">{index + 1}</text>}
      </g>;
    })}
  </svg>;
}

export function PieChart({ id, label, series = [], unit, puck }) {
  const live = useContext(Live);
  const { text, ui, language } = useLocalization();
  const title = text(`control.${id}.label`, label);
  const units = text(`control.${id}.unit`, unit);
  const rows = series.map((item, index) => ({
    ...item, ...tagValue(live, item.tag, 'number'),
    label: text(`control.${id}.series.${index}.label`, item.label || item.tag),
  }));
  const complete = rows.length >= 2 && rows.every(row => row.valid && row.value >= 0);
  const peak = complete ? Math.max(...rows.map(row => row.value)) : 0;
  // Scale before summing so finite input values cannot overflow the total.
  const weights = peak > 0 ? rows.map(row => row.value / peak) : [];
  const total = weights.reduce((sum, weight) => sum + weight, 0);
  const shares = weights.map(weight => weight / total);
  return <article className="hmi-control hmi-chart" data-control="pie">
    <span className="hmi-label">{title}</span>
    {!shares.length && <small role="status">{ui(complete ? 'pieZero' : 'pieUnavailable')}</small>}
    <div className="chart-plot-content">
      {!!shares.length && <PiePlot shares={shares} label={ui('piePlot', { label: title })} />}
      <ul className="chart-series">
        {rows.map((row, index) => <li key={index} data-chart-tag={row.tag}>
          <div className="chart-row">
            <span><span className="chart-key" style={{ backgroundColor: chartColors[index] }}>{index + 1}</span> {row.label}</span>
            {row.valid ? <strong className="chart-value">{readout(row.value, row.decimals, language.code)} {units}</strong>
              : <Quality problem={row.problem} tag={row.tag} />}
            {shares.length > 0 && <span className="pie-share">{readout(shares[index] * 100, 1, language.code)}%</span>}
          </div>
          {row.valid && row.value < 0 && <strong className="range-deviation">{ui('pieNegative')}</strong>}
          {puck?.isEditing && <span className="hmi-source">{row.tag}</span>}
        </li>)}
      </ul>
    </div>
  </article>;
}
