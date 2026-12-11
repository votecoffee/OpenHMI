import { readRecoveryImportFile, recoveryImportCandidate } from './recovery-import.mjs';

export function createRecoveryReviewLoader({ readProject, readRecovery, onCandidate, onError }) {
  let generation = 0;
  async function load(read) {
    const request = ++generation;
    const current = () => request === generation;
    try {
      const candidate = await read(current);
      if (current() && candidate) onCandidate(candidate);
    } catch (error) { if (current()) onError(error.message); }
  }
  return {
    invalidate() { generation++; },
    importFile(file) {
      return load(async current => {
        const copy = await readRecoveryImportFile(file);
        if (!current()) return;
        const project = await readProject();
        return recoveryImportCandidate(copy, project.project_id);
      });
    },
    serverCopy(id) {
      return load(async () => {
        const copy = await readRecovery(id);
        return { base: copy.base, local: copy.local, base_revision: copy.base_revision };
      });
    },
  };
}
