import { useEffect, useState } from 'react';
import { gridSnapshotCsv, downloadGridCsv } from './grid-csv.mjs';

// A deliberate local download, never a remote read or value-write retry.
export function useGridSnapshot({ id, matches, columns, reading, rowLabel, unit, heading, ui, live, membership, query, order, export_enabled }) {
  const [exportFeedback, setExportFeedback] = useState(null);
  useEffect(() => setExportFeedback(null), [membership, query, order.key, order.direction, export_enabled]);
  function exportCsv() {
    try {
      const csv = gridSnapshotCsv(matches, columns, { read: reading, label: rowLabel, unit, heading, ui,
        sampleTime: row => live.samples?.[row.tag]?.timestamp, exportedAt: new Date().toISOString() });
      downloadGridCsv(csv, id);
      setExportFeedback({ key: 'gridCsvPrepared', count: matches.length });
    } catch { setExportFeedback({ key: 'gridCsvFailed' }); }
  }
  return { exportFeedback, exportCsv };
}
