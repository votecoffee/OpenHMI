// Match static row identity only: live values/quality never move a row mid-read.
export function filterGridRows(rows, query, label = row => row.label) {
  const normalize = value => String(value).normalize('NFKC').toLowerCase();
  const needle = normalize(query).trim();
  if (!needle) return rows;
  return rows.filter(row => [row.label, label(row), row.tag].some(value => normalize(value).includes(needle)));
}
