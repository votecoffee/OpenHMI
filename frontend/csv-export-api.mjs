import { projectRequestHeaders } from './api.mjs';

const instanceId = value => typeof value === 'string' && /^[a-f0-9]{32}$/.test(value);
const changedProject = () => {
  const error = new Error('History export project identity could not be confirmed. Reload before exporting history.');
  error.project_context = true;
  return error;
};

// Navigation downloads cannot send API headers, so retain the originating pin in
// the URL. Never replace an existing, conflicting source with the current pin.
export function projectCsvPath(path, projectInstance = projectRequestHeaders()['X-OpenHMI-Project']) {
  if (!instanceId(projectInstance)) throw changedProject();
  const [route, query = ''] = path.split('?');
  if (!/^\/api\/(?:history(?:\/full)?\.csv|trend-captures\/[1-9]\d*\/csv)$/.test(route)) {
    throw new Error('Unsupported history CSV export path');
  }
  const params = new URLSearchParams(query);
  if (params.has('project_instance') && params.getAll('project_instance').some(value => value !== projectInstance)) {
    throw changedProject();
  }
  params.set('project_instance', projectInstance);
  return route + '?' + params;
}

export function historyExportPath({ tags, seconds = 3600, start = null, end = null, complete = false, projectInstance }) {
  const params = new URLSearchParams({ tags });
  if (end !== null) params.set('end', String(end));
  if (start !== null) params.set('start', String(start));
  else params.set('seconds', String(seconds));
  return projectCsvPath((complete ? '/api/history/full.csv?' : '/api/history.csv?') + params, projectInstance);
}

export async function fetchHistoryCsv(path) {
  const headers = projectRequestHeaders();
  const expected = headers['X-OpenHMI-Project'];
  const response = await fetch(projectCsvPath(path, expected), {
    method: 'GET', headers, cache: 'no-store', signal: AbortSignal.timeout(30000),
  });
  try {
    if (!response.ok) {
      const error = new Error(`History export failed (HTTP ${response.status}).`);
      error.status = response.status;
      throw error;
    }
    if (response.headers.get('X-OpenHMI-Project') !== expected) throw changedProject();
    if (response.status !== 200 || response.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'text/csv'
      || !/^attachment;\s*filename=(?:"[^"\r\n]+\.csv"|[^;"\r\n]+\.csv)$/i.test(response.headers.get('Content-Disposition')?.trim() ?? '')) {
      throw new Error('Server did not return a history CSV file; no file was prepared.');
    }
    return response; // The caller owns the accepted body and its download lifetime.
  } catch (error) {
    await response.body?.cancel().catch(() => {});
    throw error;
  }
}
