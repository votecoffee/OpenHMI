import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { HistoryExport } from '../frontend/history-export.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function historyExportContract(request) {
  return {
    project: toProject(toEditor(request.project), request.project),
    html: renderToStaticMarkup(<HistoryExport tags={request.project.historian.tags}
      projectInstance={request.projectInstance} />),
  };
}
