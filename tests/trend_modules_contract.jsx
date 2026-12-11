import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { TrendFields } from '../frontend/trend-fields.jsx';
import { TrendFields as legacyFields } from '../frontend/trend.jsx';
import { Trace, TrendPlot } from '../frontend/trend-plot.jsx';
import { scale, yPosition, goodSample, holdChangeSamples, cursorValue } from '../frontend/trend-samples.mjs';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function trendModulesContract(request) {
  if (request.operation === 'trend_samples') return {
    scales: request.scales.map(({ settings, samples }) => scale(settings, samples)),
    positions: request.positions.map(({ value, range }) => yPosition(value, range)),
    good: request.good.map(({ row, digital }) => goodSample(row, digital)),
    holds: request.holds.map(({ samples, context, start, end }) => holdChangeSamples(samples, context, start, end)),
    cursors: request.cursors.map(({ series, epoch }) => cursorValue(series, epoch) ?? null),
  };
  const control = request.project.controls[0];
  const props = { value: { tags: control.tags, series: control.series }, onChange() {}, catalog: request.catalog };
  return {
    compatible: TrendFields === legacyFields,
    project: toProject(toEditor(request.project), request.project),
    canonical: renderToStaticMarkup(<TrendFields {...props} />),
    legacy: renderToStaticMarkup(React.createElement(legacyFields, props)),
    traces: request.traces.map(series => renderToStaticMarkup(<svg><Trace series={series} start={0} seconds={10} /></svg>)),
    plot: renderToStaticMarkup(<Localization project={request.project}>
      <TrendPlot {...request.plot} setCursor={() => {}} />
    </Localization>),
  };
}
