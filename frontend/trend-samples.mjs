export const isFixed = settings => settings.minimum != null || settings.maximum != null;
export const isAnalog = value => typeof value === 'number' && Number.isFinite(value);

export function scale(settings, samples) {
  if (isFixed(settings)) {
    const { minimum, maximum } = settings;
    return Number.isFinite(minimum) && Number.isFinite(maximum) && Number.isFinite(maximum - minimum) && maximum > minimum
      ? [minimum, maximum] : null;
  }
  let minimum = Infinity, maximum = -Infinity;
  for (const row of samples) {
    if (!goodSample(row, false)) continue;
    minimum = Math.min(minimum, row.value);
    maximum = Math.max(maximum, row.value);
  }
  return minimum === Infinity ? null : [minimum, maximum];
}

export function yPosition(value, [minimum, maximum]) {
  if (minimum === maximum) return 80;
  const span = maximum - minimum;
  const fraction = Number.isFinite(span) ? (value - minimum) / span
    : (value / 2 - minimum / 2) / (maximum / 2 - minimum / 2);
  // Keep far-off-scale vertices within the SVG renderer's coordinate limits.
  return 160 * (1 - Math.max(-100000, Math.min(100000, fraction)));
}

export function goodSample(row, digital) {
  return row?.quality === 'good' && (digital ? typeof row.value === 'boolean' : isAnalog(row.value));
}

export function holdChangeSamples(samples, context, start, end) {
  const rows = context.previous && samples[0]?.epoch !== start ? [context.previous, ...samples] : samples;
  const points = [];
  rows.forEach((row, index) => {
    if (row.epoch >= start) points.push(row);
    if (row.quality !== 'good') return;
    const from = Math.max(start, row.epoch);
    const next = rows[index + 1]?.epoch ?? end;
    const until = Math.min(next, row.epoch + context.hold_seconds);
    if (until < from) return;
    if (row.epoch < start) points.push({ ...row, epoch: from });
    if (until > from) points.push({ ...row, epoch: until });
    if (until < next) points.push({ epoch: until, quality: 'stale' });
  });
  return points;
}

export function cursorValue({ samples, digital }, epoch) {
  let first = 0, last = samples.length;
  while (first < last) {
    const middle = Math.floor((first + last) / 2);
    if (samples[middle].epoch <= epoch) first = middle + 1;
    else last = middle;
  }
  const before = samples[first - 1], after = samples[first];
  if (!goodSample(before, digital)) return undefined;
  if (before.epoch === epoch) return before.value;
  if (!goodSample(after, digital)) return undefined;
  if (digital) return before.value;
  const fraction = (epoch - before.epoch) / (after.epoch - before.epoch);
  return before.value * (1 - fraction) + after.value * fraction;
}
