import { projectRequestHeaders } from './api.mjs';
import { isAppliedProjectSnapshot } from './project-api.mjs';

export const MAX_SOURCE_REQUEST_BYTES = 97 * 1024 * 1024;
const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
export const isSourcePreviewContext = value => record(value) && /^[a-f0-9]{32}$/.test(value.project_instance)
  && /^[a-f0-9]{32}$/.test(value.project_id) && Number.isSafeInteger(value.draft_revision) && value.draft_revision > 0;

export function sourcePreviewRequest(text, context) {
  if (new TextEncoder().encode(text).length > MAX_SOURCE_REQUEST_BYTES) throw new Error('Source request exceeds 97 MiB');
  const body = JSON.parse(text);
  if (!isSourcePreviewContext(context) || !record(body) || body.project_instance !== context.project_instance
      || body.source?.project_id !== context.project_id || !Number.isSafeInteger(body.expected_revision)
      || body.expected_revision !== context.draft_revision) throw new Error('Request identity/revision does not match this project context. Refresh context and prepare a request for the opened project.');
  return body;
}

export function isSourcePreview(data, request) {
  if (!record(data) || data.project_instance !== request.project_instance
      || data.project_id !== request.source.project_id || data.draft_revision !== request.expected_revision
      || !Number.isSafeInteger(data.active_revision) || data.active_revision < 1 || typeof data.ready !== 'boolean'
      || data.reconciliation !== (request.reconciliation ?? 'strict') || !Array.isArray(data.conflicts)
      || !Array.isArray(data.diagnostics) || !Array.isArray(data.changes)
      || !Number.isSafeInteger(data.image_count) || data.image_count < 0 || data.image_count > 1000) return false;
  if (!data.conflicts.every(item => record(item) && typeof item.path === 'string'
      && [null, 'local', 'current'].includes(item.choice)
      && ['base', 'local', 'current'].every(key => record(item[key]) && typeof item[key].exists === 'boolean'))
      || !data.diagnostics.every(item => record(item) && typeof item.code === 'string' && typeof item.message === 'string')) return false;
  return data.ready ? data.conflicts.every(item => item.choice !== null) && data.diagnostics.length === 0
    && /^[a-f0-9]{64}$/.test(data.candidate_hash)
    && isAppliedProjectSnapshot({ project_instance: data.project_instance, revision: data.draft_revision, project: data.candidate_project })
    : data.candidate_hash === null && data.candidate_project === null;
}

export async function previewSource(text, context, { signal } = {}) {
  const request = sourcePreviewRequest(text, context);
  const response = await fetch('/api/project/source/preview', { method: 'POST', cache: 'no-store',
    headers: { ...projectRequestHeaders(), 'Content-Type': 'application/json' }, body: text,
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(30000)]) : AbortSignal.timeout(30000) });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const error = new Error(typeof data?.detail === 'string' ? data.detail : `Source preview failed (HTTP ${response.status})`);
    error.status = response.status;
    throw error;
  }
  if (response.headers.get('X-OpenHMI-Project') !== context.project_instance) {
    const error = new Error('Source preview project identity could not be confirmed');
    error.project_changed = /^[a-f0-9]{32}$/.test(response.headers.get('X-OpenHMI-Project'));
    await response.body?.cancel().catch(() => {});
    throw error;
  }
  const data = await response.json();
  if (!isSourcePreview(data, request)) throw new Error('Source preview response is incompatible or malformed');
  return { data, request };
}
