import { randomUUID } from './browser-identity.mjs';

function ordered(value) {
  if (Array.isArray(value)) return value.map(ordered);
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort().map(key => [key, ordered(value[key])]));
  return value;
}

export function retainCandidate(key, candidate, blocked) {
  if (!blocked && JSON.stringify(ordered(candidate.base)) === JSON.stringify(ordered(candidate.local))) localStorage.removeItem(key);
  else localStorage.setItem(key, JSON.stringify({ format: 'OpenHMI-recovery', version: 1, ...candidate }));
}

export function readCandidateState(key) {
  let raw;
  try { raw = localStorage.getItem(key); }
  catch { return { candidate: null, available: false }; }
  try {
    const item = JSON.parse(raw || 'null');
    const candidate = item?.format === 'OpenHMI-recovery' && item.version === 1 && Array.isArray(item.local?.controls) && Array.isArray(item.base?.controls) && item.base_revision >= 1 ? item : null;
    return { candidate, available: true };
  } catch { return { candidate: null, available: true }; }
}

export function readCandidate(key) { return readCandidateState(key).candidate; }

export function removeReviewedRecovery(key, candidate) {
  try {
    const raw = localStorage.getItem(key);
    if (raw === null) return 'missing';
    let current;
    try { current = JSON.parse(raw); } catch { return 'changed'; }
    const expected = { ...candidate };
    delete expected.browser_key;
    if (JSON.stringify(ordered(current)) !== JSON.stringify(ordered(expected))) return 'changed';
    localStorage.removeItem(key);
    return 'removed';
  } catch { return 'unavailable'; }
}

export function scanBrowserRecoveries(prefix) {
  let keys;
  try { keys = Object.keys(localStorage).filter(key => key.startsWith(prefix)); }
  catch { return { copies: [], available: false }; }
  const copies = [];
  let available = true;
  for (const key of keys) {
    const state = readCandidateState(key);
    if (!state.available) available = false;
    if (state.candidate) copies.push({ key, candidate: state.candidate });
  }
  return { copies, available };
}

export function reserveEditorRecoveryKey(key) {
  const selected = key + ':unread:' + randomUUID();
  try { sessionStorage.setItem('openhmi-recovery-key:' + key, selected); } catch { /* Export and Revisions remain available. */ }
  return selected;
}

export function readEditorRecovery(key) {
  const selectionKey = 'openhmi-recovery-key:' + key;
  const unreadPrefix = key + ':unread:';
  let selected = key;
  try {
    const remembered = sessionStorage.getItem(selectionKey);
    if (remembered?.startsWith(unreadPrefix)
      && /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(remembered.slice(unreadPrefix.length))) selected = remembered;
  } catch { /* Without session storage, copies remain discoverable in Revisions. */ }
  const state = readCandidateState(selected);
  if (!state.available) {
    // Never replace a copy we could not inspect, including a previous fallback.
    selected = reserveEditorRecoveryKey(key);
  }
  return { ...state, key: selected };
}

export function editorIdentity() {
  try {
    let id = sessionStorage.getItem('openhmi-editor-id');
    if (!id) { id = randomUUID(); sessionStorage.setItem('openhmi-editor-id', id); }
    return id;
  } catch { return randomUUID(); }
}

export function recoveryPrefix(projectId, user) {
  return `openhmi-recovery:${projectId}:${user?.provider || 'simulation'}:${user?.name || 'simulation'}:`;
}
