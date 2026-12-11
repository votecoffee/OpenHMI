import { randomUUID } from '../frontend/browser-identity.mjs';
import { editorIdentity } from '../frontend/recovery-cache.mjs';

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
    return { fixed, first, second, preserved, denied, unavailable };
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor); else delete globalThis.sessionStorage;
  }
}
