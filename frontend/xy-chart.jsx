import React, { useContext } from 'react';
import { Live, tagValue, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { validRange, percentage, readout, chartColors } from './chart-values.mjs';
import './charts.css';

export function XYChart({ id, label, series = [], decimals, x_minimum, x_maximum, x_unit, y_minimum, y_maximum, y_unit }) {
  const live = useContext(Live);
  const { text, ui, language } = useLocalization();
  const title = text(`control.${id}.label`, label);
  const xUnit = text(`control.${id}.x_unit`, x_unit);
  const yUnit = text(`control.${id}.y_unit`, y_unit);
  const scaleOK = validRange(x_minimum, x_maximum) && validRange(y_minimum, y_maximum);
  const rows = series.map((item, index) => {
    const x = tagValue(live, item.x_tag, 'number');
    const y = tagValue(live, item.y_tag, 'number');
    const outside = scaleOK && (x.valid && (x.value < x_minimum || x.value > x_maximum)
      || y.valid && (y.value < y_minimum || y.value > y_maximum));
    return { ...item, x, y, outside, label: text(`control.${id}.series.${index}.label`, item.label || item.x_tag + ' / ' + item.y_tag) };
  });
  const axisScale = (axis, unit, minimum, maximum) => ui('xyAxisScale', {
    axis: unit ? `${axis} (${unit})` : axis, minimum, maximum,
  });
  const reading = (state, tag, unit) => state.valid
    ? <strong className="chart-value">{readout(state.value, decimals, language.code)} {unit}</strong>
    : <Quality problem={state.problem} tag={tag} />;
  return <article className="hmi-control hmi-chart" data-control="xy">
    <span className="hmi-label">{title}</span>
    {!scaleOK && <Quality problem="badRange" />}
    <div className="chart-plot-content">
      {scaleOK && <div className="xy-plot">
        <svg role="img" aria-label={ui('xyPlot', { label: title })} viewBox="0 0 160 124" dir="ltr">
          <path className="xy-grid" d="M50 12V112 M80 12V112 M110 12V112 M20 37H140 M20 62H140 M20 87H140" />
          <rect className="xy-axis" x="20" y="12" width="120" height="100" />
          <text className="xy-axis-label" x="148" y="114">X</text><text className="xy-axis-label" x="8" y="13">Y</text>
          {rows.map((row, index) => {
            if (row.outside || !row.x.valid || !row.y.valid) return null;
            const x = 20 + 1.2 * percentage(row.x.value, x_minimum, x_maximum);
            const y = 112 - percentage(row.y.value, y_minimum, y_maximum);
            return <g key={index} data-xy-point={index + 1}>
              <circle cx={x} cy={y} r="6" fill={chartColors[index]} />
              <text x={x} y={y} textAnchor="middle" dominantBaseline="central">{index + 1}</text>
            </g>;
          })}
        </svg>
        <small>{axisScale('X', xUnit, x_minimum, x_maximum)}</small>
        <small>{axisScale('Y', yUnit, y_minimum, y_maximum)}</small>
      </div>}
      <ul className="chart-series">
        {rows.map((row, index) => <li key={index} data-xy-series={index + 1}>
          <div className="chart-row">
            <span><span className="chart-key" style={{ backgroundColor: chartColors[index] }}>{index + 1}</span> {row.label}</span>
            <span>X {reading(row.x, row.x_tag, xUnit)}</span>
            <span>Y {reading(row.y, row.y_tag, yUnit)}</span>
          </div>
          {row.outside && <strong className="range-deviation">{ui('outOfScale')}</strong>}
        </li>)}
      </ul>
    </div>
  </article>;
}
