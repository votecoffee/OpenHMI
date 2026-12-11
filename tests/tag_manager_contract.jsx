import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { TagManager } from '../frontend/tag-manager.jsx';
import { engineeringCatalog } from '../frontend/engineering-catalog.mjs';
import { engineeringCatalog as legacyCatalog } from '../frontend/engineering.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function tagManagerContract(request) {
  return {
    compatible: engineeringCatalog === legacyCatalog,
    project: toProject(toEditor(request.project), request.project),
    catalog: engineeringCatalog(request.catalog, request.project),
    html: renderToStaticMarkup(<TagManager settings={request.project} onChange={() => {}} />),
  };
}
