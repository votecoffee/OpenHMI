import { randomUUID } from '../frontend/browser-identity.mjs';
import { editorIdentity, readCandidate, readCandidateState, retainCandidate } from '../frontend/recovery-cache.mjs';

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
    return { fixed, first, second, preserved, denied, unavailable, recovery: recoveryStorageContract() };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor); else delete globalThis.sessionStorage;
  }
}
