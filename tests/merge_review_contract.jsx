import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { MergeReview } from '../frontend/merge-review.jsx';
import { Changes, valueText } from '../frontend/project-changes.jsx';
import { exportCandidate } from '../frontend/recovery-export.mjs';
import * as legacy from '../frontend/project-history.jsx';

export async function mergeReviewContract(request) {
  const render = Component => renderToStaticMarkup(<Component candidate={request.candidate} onAccepted={() => {}} onClose={() => {}} />);
  const before = JSON.stringify(request);
  const blobs = [], timers = [], clicked = [], revoked = [];
  const originalDocument = globalThis.document, originalTimer = globalThis.setTimeout;
  const originalCreate = URL.createObjectURL, originalRevoke = URL.revokeObjectURL;
  let exported;
  try {
    globalThis.document = { createElement: tag => {
      if (tag !== 'a') throw new Error('Unexpected export element');
      return { click() { clicked.push({ href: this.href, download: this.download }); } };
    } };
    globalThis.setTimeout = (callback, delay) => { timers.push({ callback, delay }); return timers.length; };
    URL.createObjectURL = blob => { blobs.push(blob); return 'blob:recovery-contract'; };
    URL.revokeObjectURL = url => revoked.push(url);
    exportCandidate(request.candidate);
    exported = JSON.parse(await blobs[0].text());
    timers.forEach(timer => timer.callback());
  } finally {
    if (originalDocument === undefined) delete globalThis.document;
    else globalThis.document = originalDocument;
    globalThis.setTimeout = originalTimer; URL.createObjectURL = originalCreate; URL.revokeObjectURL = originalRevoke;
  }
  return { compatible: MergeReview === legacy.MergeReview && exportCandidate === legacy.exportCandidate,
    canonical: render(MergeReview), legacy: render(legacy.MergeReview),
    values: request.values.map(valueText), tables: request.lists.map(items => renderToStaticMarkup(<Changes items={items} />)),
    exported, mediaType: blobs[0].type, clicked, delays: timers.map(timer => timer.delay), revoked,
    unchanged: JSON.stringify(request) === before };
}
