import { readRuntimeSnapshot } from './api.mjs';

export const readProjectHistorySnapshot = path => readRuntimeSnapshot(path);

const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const revisionNumber = value => Number.isSafeInteger(value) && value >= 1;
const shownValue = value => record(value) && typeof value.exists === 'boolean'
  && (!value.exists || (Object.hasOwn(value, 'value') && value.value !== undefined));
const changes = value => Array.isArray(value) && value.every(item => record(item)
  && typeof item.path === 'string' && shownValue(item.before) && shownValue(item.after));

export function isRevisionComparison(value, revision, scope) {
  return revisionNumber(revision) && ['screens', 'project'].includes(scope)
    && record(value) && value.scope === scope && revisionNumber(value.draft_revision)
    && record(value.revision) && value.revision.revision === revision
    && record(value.revision.project) && Array.isArray(value.revision.project.controls)
    && changes(value.changes) && changes(value.active_changes);
}

export async function readRevisionComparison(revision, scope) {
  const failure = () => new Error('Project revision comparison could not be confirmed. Refresh project history to retry.');
  if (!revisionNumber(revision) || !['screens', 'project'].includes(scope)) throw failure();
  const value = await readProjectHistorySnapshot(`/api/project/revisions/${revision}/compare?scope=${scope}`);
  if (!isRevisionComparison(value, revision, scope)) throw failure();
  return value;
}
