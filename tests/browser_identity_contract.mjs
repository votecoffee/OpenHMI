import { randomUUID } from '../frontend/browser-identity.mjs';
import { editorIdentity, readCandidate, readCandidateState, readEditorRecovery, retainCandidate, scanBrowserRecoveries, removeReviewedRecovery } from '../frontend/recovery-cache.mjs';

function recoveryCleanupContract() {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  const candidate = { format: 'OpenHMI-recovery', version: 1, base_revision: 2, base: { controls: [] }, local: { controls: [], title: 'Reviewed' } };
  const reviewed = { ...candidate, browser_key: 'key' };
  let raw = JSON.stringify(Object.fromEntries(Object.entries(candidate).reverse())), readDenied = false, removeDenied = false, attempts = 0;
  try {
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
      getItem: () => { if (readDenied) throw new Error('Read denied'); return raw; },
      removeItem: () => { attempts++; if (removeDenied) throw new Error('Removal denied'); raw = null; },
    } });
    const removed = removeReviewedRecovery('key', reviewed), missing = removeReviewedRecovery('key', reviewed);
    raw = JSON.stringify({ ...candidate, local: { controls: [], title: 'Newer edits' } });
    const newer = raw, changed = removeReviewedRecovery('key', reviewed), preserved = raw === newer;
    raw = '{broken';
    const malformed = removeReviewedRecovery('key', reviewed), malformedPreserved = raw === '{broken';
    raw = JSON.stringify(candidate); readDenied = true;
    const unavailableRead = removeReviewedRecovery('key', reviewed);
    readDenied = false; removeDenied = true;
    const unavailableRemove = removeReviewedRecovery('key', reviewed), retained = raw === JSON.stringify(candidate);
    removeDenied = false;
    const retried = removeReviewedRecovery('key', reviewed);
    return { removed, missing, changed, preserved, malformed, malformedPreserved, unavailableRead, unavailableRemove, retained, retried, attempts };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'localStorage', descriptor); else delete globalThis.localStorage;
  }
}

function recoveryListingContract() {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  const prefix = 'openhmi-recovery:project:local:admin:';
  const valid = JSON.stringify({ format: 'OpenHMI-recovery', version: 1, base_revision: 1, base: { controls: [] }, local: { controls: [] } });
  const records = { [prefix + 'healthy']: valid, [prefix + 'blocked']: valid, [prefix + 'malformed']: '{broken',
    'openhmi-recovery:other:local:admin:foreign': valid };
  const reads = [];
  let denied = true;
  try {
    const storage = { ...records };
    Object.defineProperty(storage, 'getItem', { value: key => {
      reads.push(key);
      if (denied && key === prefix + 'blocked') throw new Error('Read denied');
      return records[key] ?? null;
    } });
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: storage });
    const partial = scanBrowserRecoveries(prefix);
    denied = false;
    const recovered = scanBrowserRecoveries(prefix), empty = scanBrowserRecoveries(prefix + 'absent:');
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: new Proxy({}, { ownKeys: () => { throw new Error('Enumeration denied'); } }) });
    const unavailable = scanBrowserRecoveries(prefix);
    return { partial, recovered, empty, unavailable, scopedReads: reads.every(key => key.startsWith(prefix)) };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'localStorage', descriptor); else delete globalThis.localStorage;
  }
}

function editorRecoveryContract() {
  const descriptors = ['localStorage', 'sessionStorage'].map(name => [name, Object.getOwnPropertyDescriptor(globalThis, name)]);
  const local = new Map(), session = new Map();
  let denied = false;
  try {
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
      getItem: key => { if (denied) throw new Error('Storage denied'); return local.get(key) ?? null; },
      setItem: (key, value) => local.set(key, value), removeItem: key => local.delete(key),
    } });
    Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: {
      getItem: key => session.get(key) ?? null, setItem: (key, value) => session.set(key, value),
    } });
    const key = 'openhmi-recovery:project:local:admin:tab', selectionKey = 'openhmi-recovery-key:' + key;
    const normal = readEditorRecovery(key);
    const candidate = title => ({ format: 'OpenHMI-recovery', version: 1, base_revision: 3, base: { controls: [] }, local: { controls: [], title } });
    const older = JSON.stringify(candidate('Unread original'));
    local.set(key, older);
    denied = true;
    const first = readEditorRecovery(key);
    denied = false;
    const pending = candidate('Pending edits');
    retainCandidate(first.key, pending, true);
    const reloaded = readEditorRecovery(key);
    const isolated = ['openhmi-recovery:other:local:admin:tab', 'openhmi-recovery:project:local:operator:tab', 'openhmi-recovery:project:local:admin:other'].map(other => {
      const result = readEditorRecovery(other);
      return result.key === other && result.available && result.candidate === null;
    });
    const invalid = [first.key.replace(':project:', ':other:'), key + ':unread:invalid', first.key + ':unread:00000000-0000-4000-8000-000000000000'].map(value => {
      session.set(selectionKey, value);
      const result = readEditorRecovery(key);
      return result.key === key && result.candidate.local.title === 'Unread original';
    });
    session.set(selectionKey, first.key);
    denied = true;
    const second = readEditorRecovery(key);
    denied = false;
    const untouched = local.get(key) === older && JSON.parse(local.get(first.key)).local.title === 'Pending edits';
    const emptySelected = readEditorRecovery(key);
    sessionStorage.getItem = () => { throw new Error('Session denied'); };
    sessionStorage.setItem = () => { throw new Error('Session denied'); };
    denied = true;
    const sessionDenied = readEditorRecovery(key);
    return { key, normal, first, reloaded, isolated, invalid, second, untouched, emptySelected, sessionDenied };
  } finally {
    for (const [name, descriptor] of descriptors) {
      if (descriptor) Object.defineProperty(globalThis, name, descriptor); else delete globalThis[name];
    }
  }
}

function recoveryStorageContract() {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  let stored = null;
  try {
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
      getItem: () => stored, setItem: (_, value) => { stored = value; }, removeItem: () => { stored = null; },
    } });
    const empty = readCandidateState('key');
    const candidate = { base_revision: 3, base: { controls: [] }, local: { controls: [], title: 'Pending' } };
    retainCandidate('key', candidate, false);
    const valid = readCandidateState('key'), compatible = readCandidate('key');
    stored = '{broken';
    const malformed = readCandidateState('key');
    localStorage.getItem = () => { throw new Error('Storage denied'); };
    const denied = readCandidateState('key'), deniedCompatible = readCandidate('key');
    localStorage.setItem = () => { throw new Error('Storage full'); };
    let quota;
    try { retainCandidate('key', candidate, false); } catch (error) { quota = error.message; }
    return { empty, valid, compatible, malformed, denied, deniedCompatible, quota };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'localStorage', descriptor); else delete globalThis.localStorage;
  }
}

export function browserIdentityContract() {
  const fixed = [0, 255].map(value => randomUUID({ getRandomValues: bytes => bytes.fill(value) }));
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
  let stored = null, unavailable;
  try {
    Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: {
      getItem: () => stored, setItem: (_, value) => { stored = value; },
    } });
    const first = editorIdentity(), second = editorIdentity();
    stored = 'existing-editor-identity';
    const preserved = editorIdentity();
    globalThis.sessionStorage.getItem = () => { throw new Error('Storage denied'); };
    const denied = editorIdentity();
    try { randomUUID({}); } catch (error) { unavailable = error.message; }
    return { fixed, first, second, preserved, denied, unavailable, recovery: recoveryStorageContract(), editorRecovery: editorRecoveryContract(), listing: recoveryListingContract(), cleanup: recoveryCleanupContract() };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor); else delete globalThis.sessionStorage;
  }
}
