// UTC seconds only; no browser, React, transport or edit dependencies.
export const MAX_UTC_EPOCH = 253402300799;
export const validUtcEpoch = epoch => Number.isSafeInteger(epoch) && epoch >= 0 && epoch <= MAX_UTC_EPOCH;
export const utcFieldValue = epoch => validUtcEpoch(epoch) ? new Date(epoch * 1000).toISOString().slice(0, 19) : '';
export function formatUtcEpoch(epoch) {
  const field = utcFieldValue(epoch);
  return field ? field.replace('T', ' ') + ' UTC' : '';
}

export function readUtcField(value) {
  if (!value) return null;
  const epoch = Date.parse(value + 'Z') / 1000;
  return validUtcEpoch(epoch) ? epoch : null;
}

