import React, { useContext } from 'react';
import { Live, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { gridRowReading } from './grid-reading.jsx';
import { GridQualitySummary } from './grid-quality.jsx';
import { useGridSnapshot } from './grid-snapshot.jsx';
import { useTagGridView } from './grid-view-state.jsx';
import { gridColumnNames } from './grid-columns.mjs';
import './tag-grid.css';

export function TagGrid({ id, label, rows = [], page_size = 10, search_enabled = false, sort_enabled = false, export_enabled = false, columns: configuredColumns }) {
  const live = useContext(Live), { text, ui, language } = useLocalization();
  const rowLabel = row => text(`control.${id}.row.${row.id}.label`, row.label);
  const { size, columns, membership, query, order, matches, pages, page, setPage, setQuery, sort } = useTagGridView({
    id, rows, page_size, search_enabled, sort_enabled, columns: configuredColumns, language: language.code, rowLabel,
  });
  const unitColumn = columns.some(column => column.key === 'unit');
  const reading = row => gridRowReading(live, row, language.code, ui);
  const heading = column => text(`control.${id}.column.${column.key}`, column.label === gridColumnNames[column.key]
    ? ui({ name: 'gridName', value: 'gridValue', quality: 'gridQuality', unit: 'gridUnits', tag: 'gridTag' }[column.key]) : column.label);
  const { exportFeedback, exportCsv } = useGridSnapshot({ id, matches, columns, reading, rowLabel, heading, ui, live,
    unit: row => text(`control.${id}.row.${row.id}.unit`, row.unit), membership, query, order, export_enabled });
  return <article className="hmi-control hmi-tag-grid" data-control="tag_grid">
    <GridQualitySummary id={id} label={label} rows={rows} />
    {search_enabled && <div className="tag-grid-search">
      <label>{ui('gridSearch')}<input type="search" value={query} maxLength={200}
        onChange={event => setQuery(event.target.value)} /></label>
      <button type="button" disabled={!query} onClick={() => setQuery('')}>{ui('gridClearSearch')}</button>
      <span role="status">{ui('gridMatches', { count: matches.length, total: rows.length })}</span>
    </div>}
    <div className="tag-grid-scroll"><table><caption className="hmi-label">{text(`control.${id}.label`, label)}</caption>
      <thead><tr>{columns.map(column => {
        const sortable = sort_enabled && ['name', 'tag'].includes(column.key);
        const direction = order.key === column.key ? order.direction : 'none';
        return <th key={column.key} scope="col" aria-sort={sortable ? direction : undefined}>{sortable
          ? <button type="button" className="tag-grid-sort" aria-label={ui('gridSortBy', { column: heading(column) })} onClick={() => sort(column.key)}>
            {heading(column)} <span aria-hidden="true">{direction === 'ascending' ? '▲' : direction === 'descending' ? '▼' : '↕'}</span></button>
          : heading(column)}</th>;
      })}</tr></thead>
      <tbody>{matches.length === 0 && <tr><td colSpan={columns.length}>{ui('gridNoMatches')}</td></tr>}{matches.slice(page * size, (page + 1) * size).map(row => {
        const { sample, clipped, value } = reading(row);
        return <tr key={row.id} data-row-id={row.id}>{columns.map(column => column.key === 'name'
          ? <th key={column.key} scope="row">{text(`control.${id}.row.${row.id}.label`, row.label)}</th>
          : <td key={column.key} data-column={column.key}>{column.key === 'value' ? <><span className="tag-grid-value">{value}</span> {sample.valid && !unitColumn && text(`control.${id}.row.${row.id}.unit`, row.unit)}{clipped && <small> ({ui('gridTruncated')})</small>}</>
            : column.key === 'quality' ? sample.valid ? ui('gridGood') : <Quality problem={sample.problem} tag={row.tag} />
              : column.key === 'unit' ? text(`control.${id}.row.${row.id}.unit`, row.unit) : row.tag}</td>)}</tr>;
      })}</tbody></table></div>
    <nav aria-label={text(`control.${id}.label`, label)}><button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>{ui('gridPrevious')}</button>
      <span>{ui('gridPage', { page: page + 1, count: pages })}</span>
      <button type="button" disabled={page === pages - 1} onClick={() => setPage(page + 1)}>{ui('gridNext')}</button></nav>
    {export_enabled && <div className="tag-grid-export"><button type="button" disabled={!matches.length} onClick={exportCsv}>{ui('gridExportCsv')}</button>
      {exportFeedback && <span role="status">{ui(exportFeedback.key, { count: exportFeedback.count })}</span>}</div>}
  </article>;
}

export { TagGridFields, GridSearchField, GridSortField, GridExportField } from './grid-fields.jsx';
