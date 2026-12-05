import { projectRequestHeaders } from './api.mjs';

// Links cannot send API headers. Keep the source pin in the URL without
// replacing a conflicting identity or permitting external download targets.
export function projectDownloadPath(path, projectInstance = projectRequestHeaders()['X-OpenHMI-Project']) {
  if (typeof projectInstance !== 'string' || !/^[a-f0-9]{32}$/.test(projectInstance)) throw sourceError();
  const [route, query = ''] = path.split('?');
  if (!/^\/api\/(?:history(?:\/full)?\.csv|trend-captures\/[1-9]\d*\/csv|activity\.csv|diagnostics\.json|alarms\/events\.csv|commands\/[1-9]\d*|recipe-transfers\/[1-9]\d*)$/.test(route)) {
    throw new Error('Unsupported project download path');
  }
  const params = new URLSearchParams(query);
  if (params.getAll('project_instance').some(value => value !== projectInstance)) throw sourceError();
  params.set('project_instance', projectInstance);
  return route + '?' + params;
}

function sourceError() {
  const error = new Error('Export project identity could not be confirmed. Reload before downloading project data.');
  error.project_context = true;
  return error;
}
