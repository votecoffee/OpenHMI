function cell(value) {
  const text = String(value ?? '');
  const escaped = /^[\s\u0000-\u001f]*[=+\-@]/.test(text) || /^[\t\r\n]/.test(text) ? "'" + text : text;
  return '"' + escaped.replace(/"/g, '""') + '"';
}

export function gridSnapshotCsv(rows, columns, { read, label, unit, heading, ui, sampleTime, exportedAt }) {
  if (rows.length > 200) throw new Error('Grid snapshot row limit exceeded');
  const unitColumn = columns.some(column => column.key === 'unit');
  const lines = [[...columns.map(heading), ui('gridSampleTime'), ui('gridExportTime'), ui('gridValueClipped')]];
  for (const row of rows) {
    const { sample, clipped, value } = read(row);
    const units = unit(row);
    const values = { name: label(row), tag: row.tag, unit: units,
      value: sample.valid ? value + (!unitColumn && units ? ' ' + units : '') : '',
      quality: ui(sample.valid ? 'gridGood' : sample.problem) };
    const time = sampleTime(row);
    const parsed = typeof time === 'string' ? new Date(time) : null;
    lines.push([...columns.map(column => values[column.key]),
      parsed && Number.isFinite(parsed.getTime()) ? parsed.toISOString() : '', exportedAt, String(Boolean(clipped))]);
  }
  return '\uFEFF' + lines.map(line => line.map(cell).join(',')).join('\r\n') + '\r\n';
}

export function downloadGridCsv(csv, id) {
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  try {
    const link = document.createElement('a');
    link.href = url; link.download = `openhmi-grid-${id}.csv`; link.click();
  } finally { setTimeout(() => URL.revokeObjectURL(url), 1000); }
}
