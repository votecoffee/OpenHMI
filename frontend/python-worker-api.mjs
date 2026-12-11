import { api, json, projectRequestHeaders, readRuntimeSnapshot } from './api.mjs';

const phases = new Set(['stopped', 'starting', 'ready', 'busy', 'fault', 'closed']);
const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const integer = (value, min, max) => Number.isSafeInteger(value) && value >= min && value <= max;
const text = (value, max) => typeof value === 'string' && [...value].length <= max;
const nullableText = value => value === null || text(value, 500);
const id = value => typeof value === 'string' && /^[a-f0-9]{32}$/.test(value);
const readTags = value => value === undefined || (Array.isArray(value) && value.length <= 32
  && new Set(value).size === value.length
  && value.every(tag => typeof tag === 'string' && !/[\r\n\u2028\u2029]/.test(tag)
    && /^[A-Za-z][A-Za-z0-9_.\[\]:-]{0,360}$/.test(tag)));
const catalog = value => Array.isArray(value) && value.length <= 100
  && new Set(value.map(item => item?.name)).size === value.length
  && value.every(item => record(item) && typeof item.name === 'string' && /^[a-z][a-z0-9_]{0,99}$/.test(item.name)
    && text(item.label, 100) && [...item.label].length > 0 && readTags(item.read_tags)
    && (item.commands === undefined || (Array.isArray(item.commands) && item.commands.length <= 16
      && new Set(item.commands).size === item.commands.length
      && item.commands.every(command => typeof command === 'string' && !/[\r\n\u2028\u2029]/.test(command)
        && /^[A-Za-z][A-Za-z0-9_-]{0,59}$/.test(command)))));

export function isPythonWorkerStatus(data) {
  return record(data) && id(data.project_instance) && integer(data.active_revision, 1, Number.MAX_SAFE_INTEGER)
    && phases.has(data.phase) && catalog(data.actions) && catalog(data.catalog)
    && integer(data.attempts, 0, 11) && integer(data.restart_limit, 0, 10)
    && integer(data.remaining_attempts, 0, 11) && data.remaining_attempts === Math.max(0, data.restart_limit + 1 - data.attempts)
    && Number.isFinite(data.retry_at) && data.retry_at >= 0
    && Number.isFinite(data.retry_after_seconds) && data.retry_after_seconds >= 0 && data.retry_after_seconds <= 30
    && typeof data.can_restart === 'boolean'
    && (data.source_sha256 === null || (typeof data.source_sha256 === 'string' && /^[a-f0-9]{64}$/.test(data.source_sha256)))
    && (data.request_id === null || id(data.request_id)) && (data.phase !== 'busy' || id(data.request_id))
    && nullableText(data.error) && nullableText(data.startup_error) && nullableText(data.recovery_error)
    && (!data.can_restart || (data.phase === 'fault' && data.remaining_attempts > 0
      && data.retry_after_seconds === 0 && data.source_sha256 !== null && !data.recovery_error));
}

function requireStatus(data, expected) {
  if (!isPythonWorkerStatus(data) || data.project_instance !== expected) {
    const error = new Error('Python worker status could not be confirmed. Refresh diagnostics before recovery.');
    error.operation_id = data?.operation_id;
    error.audit_status = data?.audit_status;
    throw error;
  }
  return data;
}

export async function readPythonWorker() {
  try {
    const data = await readRuntimeSnapshot('/api/python-worker');
    return requireStatus(data, projectRequestHeaders()['X-OpenHMI-Project']);
  } catch (error) {
    if (error.status === 404) return null;
    throw error;
  }
}

export async function restartPythonWorker(snapshot, reason = '') {
  if (!isPythonWorkerStatus(snapshot) || !snapshot.can_restart || !text(reason, 500)) {
    throw new Error('A current, eligible worker status is required before recovery.');
  }
  const data = await api('/api/python-worker/restart', { ...json('POST', {
    project_instance: snapshot.project_instance, expected_revision: snapshot.active_revision,
    expected_attempts: snapshot.attempts, reason,
  }), signal: AbortSignal.timeout(12000) });
  return requireStatus(data, snapshot.project_instance);
}
