import { readRuntimeSnapshot } from './api.mjs';

export const readConnectionDiagnostics = () => readRuntimeSnapshot('/api/connections');
export const browseConnectionTags = identifier => readRuntimeSnapshot(`/api/connections/${encodeURIComponent(identifier)}/browse`);
