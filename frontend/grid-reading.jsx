import { tagValue } from './live-quality.jsx';
import { formatNumeric } from './control-common.jsx';

export function gridRowProblems(rows, live) {
  return rows.flatMap(row => {
    const sample = tagValue(live, row.tag, row.value_type);
    return sample.valid ? [] : [{ row, problem: sample.problem }];
  });
}

// The displayed cell and snapshot export share type, quality and clipping rules.
export function gridRowReading(live, row, locale, ui) {
  const sample = tagValue(live, row.tag, row.value_type);
  const clipped = sample.valid && row.value_type === 'string' && sample.value.length > 2000;
  const value = !sample.valid ? '—' : row.value_type === 'number' ? formatNumeric(sample.value, row.decimals, locale)
    : row.value_type === 'boolean' ? ui(sample.value ? 'on' : 'off')
      : sample.value.slice(0, 2000).replace(/[\uD800-\uDBFF]$/, '') + (clipped ? '…' : '');
  return { sample, clipped, value };
}
