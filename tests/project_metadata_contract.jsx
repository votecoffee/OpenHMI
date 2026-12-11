import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { getSettings } from '../frontend/project-metadata.mjs';
import { getSettings as legacySettings, ProjectSettings } from '../frontend/project-settings.jsx';
import { AlarmSettings } from '../frontend/alarm-settings.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function projectMetadataContract(request) {
  const settings = getSettings(request.project);
  const props = { settings, catalog: request.catalog, onChange() {} };
  return { compatible: getSettings === legacySettings, settings, defaults: getSettings({}),
    project: toProject(toEditor(request.project), request.project),
    canonical: renderToStaticMarkup(<AlarmSettings {...props} />),
    composed: renderToStaticMarkup(<ProjectSettings {...props} tab="alarms" controls={request.project.controls}
      title={request.project.title} layout={request.project.layout} />) };
}
