import { isSourcePreview, sourcePreviewRequest, MAX_SOURCE_REQUEST_BYTES } from '../frontend/source-preview-api.mjs';
import { previewLiveSnapshot } from '../frontend/source-preview-model.mjs';
import { renderSourceSnapshot } from '../frontend/source-snapshot.jsx';

export function sourcePreviewContract(request) {
  const checks = (request.replies ?? []).map(data => isSourcePreview(data, request.request));
  const parsed = (request.texts ?? []).map(text => {
    try { return { request: sourcePreviewRequest(text, request.context) }; }
    catch (error) { return { error: error.message }; }
  });
  const cached = (request.cacheCases ?? []).map(item => previewLiveSnapshot(item.live, item.candidate));
  let html;
  if (request.project) {
    globalThis.fetch = () => { throw new Error('Snapshot rendering must not dispatch a fetch'); };
    html = renderSourceSnapshot(request.project, 'overview', request.catalog, request.live);
  }
  return { checks, parsed, cached, html, maxRequestBytes: MAX_SOURCE_REQUEST_BYTES };
}
