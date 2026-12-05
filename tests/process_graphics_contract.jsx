import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as legacy from '../frontend/charts.jsx';
import { TankGraphic, GaugeGraphic } from '../frontend/process-graphics.jsx';
import { AnalogRange } from '../frontend/process-controls.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';

export function processGraphicsContract(request) {
  return { compatibility: { tank: legacy.TankGraphic === TankGraphic, gauge: legacy.GaugeGraphic === GaugeGraphic },
    html: request.cases.map(item => renderToStaticMarkup(
      <Localization project={{}}><Live.Provider value={item.live}>
        <AnalogRange {...item.control} />
      </Live.Provider></Localization>)) };
}
