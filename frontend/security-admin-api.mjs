import { readRuntimeSnapshot } from './api.mjs';

export function requireSecurityAdminSnapshot(data) {
  const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const strings = value => Array.isArray(value) && value.every(item => typeof item === 'string');
  const optionalText = value => value == null || typeof value === 'string';
  if (!record(data) || !Number.isSafeInteger(data.version) || data.version < 1
    || typeof data.windows_enabled !== 'boolean' || typeof data.windows_available !== 'boolean'
    || !strings(data.permissions)
    || !Array.isArray(data.groups) || !data.groups.every(group => record(group)
      && typeof group.name === 'string' && typeof group.color === 'string' && strings(group.permissions))
    || !Array.isArray(data.users) || !data.users.every(user => record(user)
      && typeof user.name === 'string' && typeof user.enabled === 'boolean' && strings(user.groups))
    || !Array.isArray(data.bindings) || !data.bindings.every(binding => record(binding)
      && ['user', 'group'].includes(binding.kind)
      && ['sid', 'label', 'group'].every(field => typeof binding[field] === 'string'))
    || !Array.isArray(data.audit) || !data.audit.every(event => record(event)
      && typeof event.timestamp === 'string' && optionalText(event.actor) && typeof event.operation === 'string'
      && record(event.details) && ['name', 'account', 'reason'].every(field => optionalText(event.details[field])))) {
    throw new Error('Invalid security administration response');
  }
  return data;
}

export const readSecurityAdminSnapshot = async () => requireSecurityAdminSnapshot(await readRuntimeSnapshot('/api/security'));
