import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as legacy from '../frontend/charts.jsx';
import { PieChart } from '../frontend/pie-chart.jsx';
import { XYChart } from '../frontend/xy-chart.jsx';
import { ProcessChart, LiveChart } from '../frontend/process-chart.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function chartRuntimeContract(request) {
  const render = (item, old) => {
    const control = { ...request.project.controls[item.index], ...item.patch };
    const Control = control.kind === 'pie' ? old ? legacy.PieChart : PieChart
      : control.kind === 'xy' ? old ? legacy.XYChart : XYChart : old ? legacy.LiveChart : LiveChart;
    return renderToStaticMarkup(<Localization project={request.project}><Live.Provider value={item.live}>
      <Control {...control} radar={control.kind === 'radar'} />
    </Live.Provider></Localization>);
  };
  return { compatible: PieChart === legacy.PieChart && XYChart === legacy.XYChart
      && ProcessChart === legacy.ProcessChart && LiveChart === legacy.LiveChart,
    project: toProject(toEditor(request.project), request.project),
    canonical: request.cases.map(item => render(item, false)), legacy: request.cases.map(item => render(item, true)) };
}
