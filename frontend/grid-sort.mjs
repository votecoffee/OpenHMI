// Only static displayed names/tags are sortable; never inspect live values.
export function sortGridRows(rows, key, direction, language, label = row => row.label) {
  if (!['name', 'tag'].includes(key) || !['ascending', 'descending'].includes(direction)) return rows;
  const options = { numeric: true, sensitivity: 'base' };
  let compare;
  try { compare = new Intl.Collator(language, options).compare; }
  catch (error) {
    if (!(error instanceof RangeError)) throw error;
    compare = new Intl.Collator('en', options).compare;
  }
  const sign = direction === 'ascending' ? 1 : -1;
  return rows.map((row, index) => ({ row, index })).sort((a, b) =>
    sign * compare(key === 'name' ? label(a.row) : a.row.tag, key === 'name' ? label(b.row) : b.row.tag)
    || a.index - b.index).map(item => item.row);
}
