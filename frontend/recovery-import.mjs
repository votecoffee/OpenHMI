export const MAX_RECOVERY_IMPORT_BYTES = 32 * 1024 * 1024;

const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);

export async function readRecoveryImportFile(file) {
  if (file.size > MAX_RECOVERY_IMPORT_BYTES) throw new Error('Recovery JSON exceeds 32 MiB');
  let text;
  try { text = await file.text(); }
  catch { throw new Error('Recovery file could not be read. Choose it again.'); }
  let copy;
  try { copy = JSON.parse(text); }
  catch { throw new Error('Recovery file is not valid JSON'); }
  if (!record(copy) || copy.format !== 'OpenHMI-recovery' || copy.version !== 1
    || !record(copy.base) || !Array.isArray(copy.base.controls)
    || !record(copy.local) || !Array.isArray(copy.local.controls)
    || !Number.isSafeInteger(copy.base_revision) || copy.base_revision < 1
    || (Object.hasOwn(copy, 'project_id') && (typeof copy.project_id !== 'string' || !copy.project_id))) {
    throw new Error('Choose an OpenHMI local recovery JSON export');
  }
  return copy;
}

export function recoveryImportCandidate(copy, projectId) {
  if (copy.project_id && copy.project_id !== projectId) throw new Error('Recovery belongs to a different project. Open the original project before importing it.');
  return { base: copy.base, local: copy.local, base_revision: copy.base_revision };
}
