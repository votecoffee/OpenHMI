import { createRecoveryReviewLoader } from '../frontend/recovery-review-loader.mjs';

const deferred = () => {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
};
const copy = title => ({ format: 'OpenHMI-recovery', version: 1, project_id: 'project', base_revision: 2,
  base: { controls: [] }, local: { controls: [], title } });
const file = text => ({ size: 1024, text: () => Promise.resolve(text) });

export async function recoveryReviewLoaderContract(scenario) {
  const delayed = deferred(), started = deferred(), events = [];
  let projectReads = 0;
  const loader = createRecoveryReviewLoader({
    readProject: () => {
      projectReads++;
      if (scenario.includes('project') && projectReads === 1) { started.resolve(); return delayed.promise; }
      return Promise.resolve({ project_id: 'project' });
    },
    readRecovery: id => {
      if (scenario === 'server-error') return Promise.reject(new Error('Server copy unavailable'));
      return id === 'old' ? delayed.promise : Promise.resolve(copy('Latest server'));
    },
    onCandidate: candidate => events.push({ title: candidate.local.title, revision: candidate.base_revision }),
    onError: error => events.push({ error }),
  });
  if (scenario === 'file-reorder' || scenario === 'file-error' || scenario === 'file-vs-server' || scenario === 'invalidate-file') {
    const old = loader.importFile({ size: 1024, text: () => delayed.promise });
    if (scenario === 'invalidate-file') loader.invalidate();
    else if (scenario === 'file-vs-server') await loader.serverCopy('new');
    else await loader.importFile(file(JSON.stringify(copy('Latest file'))));
    if (scenario === 'file-error') delayed.reject(new Error('Old read failed'));
    else delayed.resolve(JSON.stringify(copy('Old file')));
    await old;
  } else if (scenario === 'project-reorder' || scenario === 'invalidate-project') {
    const old = loader.importFile(file(JSON.stringify(copy('Old file'))));
    await started.promise;
    if (scenario === 'invalidate-project') loader.invalidate();
    else await loader.importFile(file(JSON.stringify(copy('Latest file'))));
    delayed.resolve({ project_id: 'foreign' });
    await old;
  } else if (scenario === 'server-reorder' || scenario === 'invalidate-server') {
    const old = loader.serverCopy('old');
    if (scenario === 'invalidate-server') loader.invalidate();
    else await loader.serverCopy('new');
    delayed.resolve(copy('Old server'));
    await old;
  } else if (scenario === 'current-error') await loader.importFile(file('{broken'));
  else if (scenario === 'server-error') await loader.serverCopy('new');
  else throw new Error('Unknown loader scenario');
  return { events, projectReads };
}
