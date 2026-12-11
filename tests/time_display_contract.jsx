import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { TimeDisplay } from '../frontend/time-display.jsx';
import { TimeDisplay as legacyTimeDisplay } from '../frontend/display-controls.jsx';
import { MAX_UTC_EPOCH, validUtcEpoch, utcFieldValue, formatUtcEpoch, readUtcField } from '../frontend/utc-time.mjs';
import { MAX_UTC_EPOCH as legacyMaximum, formatUtcEpoch as legacyFormat } from '../frontend/edit-control.jsx';
import { Live } from '../frontend/live-quality.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function timeDisplayContract(request) {
  return { compatible: TimeDisplay === legacyTimeDisplay && formatUtcEpoch === legacyFormat && MAX_UTC_EPOCH === legacyMaximum,
    maximum: MAX_UTC_EPOCH,
    epochs: request.epochs.map(epoch => ({ valid: validUtcEpoch(epoch), field: utcFieldValue(epoch), display: formatUtcEpoch(epoch) })),
    fields: request.fields.map(readUtcField), project: toProject(toEditor(request.project), request.project),
    html: request.cases.map(({ control, live }) => renderToStaticMarkup(<Localization project={request.project}>
      <Live.Provider value={live}><TimeDisplay {...control} duration={control.kind === 'duration'} /></Live.Provider>
    </Localization>)) };
}
