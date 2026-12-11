export const gridColumnNames = { name: 'Name', value: 'Value', quality: 'Quality', unit: 'Units', tag: 'Tag' };
export const defaultGridColumns = ['name', 'value', 'quality'].map(key => ({ key, label: gridColumnNames[key] }));

export function gridColumns(columns) {
  if (!Array.isArray(columns) || columns.length < 3 || columns.length > 5
      || columns.some(column => !column || !Object.hasOwn(gridColumnNames, column.key) || typeof column.label !== 'string' || [...column.label].length < 1 || [...column.label].length > 60)
      || new Set(columns.map(column => column.key)).size !== columns.length
      || !['name', 'value', 'quality'].every(key => columns.some(column => column.key === key))) return defaultGridColumns;
  return columns;
}
