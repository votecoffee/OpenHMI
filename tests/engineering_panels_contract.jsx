import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { EngineeringSettings } from '../frontend/engineering.jsx';
import { CommandSettings } from '../frontend/engineering-commands.jsx';
import { ScreenSettings } from '../frontend/engineering-screens.jsx';
import { ConnectionSettings } from '../frontend/engineering-connections.jsx';
import { FaceplateSettings } from '../frontend/engineering-faceplates.jsx';
import { HistorySettings } from '../frontend/engineering-history.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function engineeringPanelsContract(request) {
  const props = { settings: request.project, onChange() {}, editScope() {},
    catalog: { security_groups: ['Operators'] }, projectInstance: 'a'.repeat(32) };
  const panels = { commands: CommandSettings, screens: ScreenSettings, connections: ConnectionSettings,
    faceplates: FaceplateSettings, history: HistorySettings };
  return {
    project: toProject(toEditor(request.project), request.project),
    panels: Object.fromEntries(Object.entries(panels).map(([tab, Component]) => [tab, {
      canonical: renderToStaticMarkup(<Component {...props} />),
      composed: renderToStaticMarkup(<EngineeringSettings tab={tab} {...props} />),
    }])),
  };
}
