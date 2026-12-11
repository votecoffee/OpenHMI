import { useEffect, useState } from 'react';
import { useGridPage } from './grid-page-state.jsx';
import { gridColumns } from './grid-columns.mjs';
import { filterGridRows } from './grid-search.mjs';
import { sortGridRows } from './grid-sort.mjs';

// Presentation state only. Demand and cached tag values stay outside this hook.
export function useTagGridView({ id, rows, page_size, search_enabled, sort_enabled, columns: configuredColumns, language, rowLabel }) {
  const size = Number.isInteger(page_size) && page_size >= 1 && page_size <= 50 ? page_size : 10;
  const columns = gridColumns(configuredColumns);
  const membership = JSON.stringify([id, search_enabled, sort_enabled, rows.map(row => row.id), columns.map(column => column.key)]);
  const [search, setSearch] = useState({ membership, query: '' });
  useEffect(() => setSearch(previous => previous.membership === membership ? previous : { membership, query: '' }), [membership]);
  const query = search_enabled && search.membership === membership ? search.query : '';
  const [sorting, setSorting] = useState({ membership, key: '', direction: '' });
  useEffect(() => setSorting(previous => previous.membership === membership ? previous : { membership, key: '', direction: '' }), [membership]);
  const order = sort_enabled && sorting.membership === membership ? sorting : { key: '', direction: '' };
  const matches = sortGridRows(filterGridRows(rows, query, rowLabel), order.key, order.direction, language, rowLabel);
  const [selected, setPage] = useGridPage(id, JSON.stringify(query || order.key ? [size, rows.map(row => row.id), query, order.key, order.direction] : [size, rows.map(row => row.id)]));
  const pages = Math.max(1, Math.ceil(matches.length / size));
  const page = Math.min(selected, pages - 1);
  function setQuery(value) {
    setPage(0);
    setSearch({ membership, query: value });
  }
  function sort(key) {
    setPage(0);
    const direction = order.key !== key || !order.direction ? 'ascending' : order.direction === 'ascending' ? 'descending' : '';
    setSorting({ membership, key: direction ? key : '', direction });
  }
  return { size, columns, membership, query, order, matches, pages, page, setPage, setQuery, sort };
}
