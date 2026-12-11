import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as legacy from '../frontend/state-image.jsx';
import { ImageField, ImageStatesFields } from '../frontend/image-fields.jsx';
import { ProjectPicture, StaticImage, StateImage, MultiStateImage, MotionImage } from '../frontend/image-controls.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function imageControlsContract(request) {
  const controls = { image: StaticImage, state_image: StateImage, multi_state_image: MultiStateImage,
    position_image: MotionImage, rotation_image: MotionImage };
  const names = { image: 'StaticImage', state_image: 'StateImage', multi_state_image: 'MultiStateImage',
    position_image: 'MotionImage', rotation_image: 'MotionImage' };
  const render = (item, old) => {
    const control = { ...request.project.controls[item.index], ...item.patch };
    const Control = old ? legacy[names[control.kind]] : controls[control.kind];
    return renderToStaticMarkup(<Localization project={request.project}><Live.Provider value={item.live}>
      <Control {...control} rotation={control.kind === 'rotation_image'} />
    </Live.Provider></Localization>);
  };
  const field = (old, readOnly) => renderToStaticMarkup(React.createElement(old ? legacy.ImageField : ImageField,
    { label: 'Machine image', value: request.image, readOnly, onChange() {} }));
  const states = old => renderToStaticMarkup(React.createElement(old ? legacy.ImageStatesFields : ImageStatesFields,
    { id: 'states', value: request.project.controls[2].states, readOnly: true, onChange() {} }));
  return { compatible: ProjectPicture === legacy.ProjectPicture && ImageField === legacy.ImageField
      && ImageStatesFields === legacy.ImageStatesFields && Object.entries(names).every(([kind, name]) => controls[kind] === legacy[name]),
    project: toProject(toEditor(request.project), request.project),
    canonical: request.cases.map(item => render(item, false)), legacy: request.cases.map(item => render(item, true)),
    fields: [false, true].map(readOnly => ({ canonical: field(false, readOnly), legacy: field(true, readOnly) })),
    states: { canonical: states(false), legacy: states(true) } };
}
