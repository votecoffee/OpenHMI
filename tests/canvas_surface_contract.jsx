import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { CanvasSurface } from '../frontend/canvas-surface.jsx';
import { CanvasSurface as legacySurface } from '../frontend/canvas.jsx';
import { projectImagePath, projectImageName } from '../frontend/project-image-ref.mjs';
import * as legacyImages from '../frontend/image-picker.jsx';
import { topObjects, memberIDs, lookup } from '../frontend/canvas-objects.mjs';
import { StaticLabel } from '../frontend/annotation-controls.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function canvasSurfaceContract(request) {
  const data = toEditor(request.project);
  const config = { components: { StaticLabel: { defaultProps: {}, render: StaticLabel } } };
  const render = Surface => renderToStaticMarkup(<Localization project={request.project}><Surface data={data} config={config} /></Localization>);
  return { compatible: CanvasSurface === legacySurface && projectImagePath === legacyImages.projectImagePath && projectImageName === legacyImages.projectImageName,
    project: toProject(data, request.project), canonical: render(CanvasSurface), legacy: render(legacySurface),
    top: topObjects(data.root.props.layout).map(([id]) => id), members: [...memberIDs(data.root.props.layout)],
    ownLookup: lookup({}, 'constructor') === undefined && lookup({ a: 0 }, 'a') === 0,
    imagePath: projectImagePath(request.image), imageNames: [projectImageName({ id: request.image, name: '背景' }), projectImageName({ id: request.image, name: '' })] };
}
