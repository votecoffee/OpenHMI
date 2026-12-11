import React, { useState } from 'react';
import { recordedHistoryTags, historyExportPath, fetchHistoryCsv, isRecordedTagPage } from './history-api.mjs';

function exportEpoch(value, zone, label) {
  const stamp = value.length === 16 ? value + ':00' : value;
  const instant = new Date(zone === 'utc' ? stamp + 'Z' : stamp);
  const epoch = instant.getTime() / 1000;
  if (!Number.isFinite(epoch) || epoch < 0 || epoch > 32503680000) {
    throw new Error(`Choose a valid ${label} time.`);
  }
  const offset = zone === 'utc' ? 0 : instant.getTimezoneOffset() * 60000;
  if (new Date(instant.getTime() - offset).toISOString().slice(0, 19) !== stamp) {
    throw new Error(`The ${label} time does not exist in this time zone. Choose a different time or use UTC.`);
  }
  return epoch;
}

export function HistoryExport({ tags, projectInstance }) {
  const [selected, setSelected] = useState([]);
  const [range, setRange] = useState('3600');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [zone, setZone] = useState('local');
  const [complete, setComplete] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [prefix, setPrefix] = useState('');
  const [recorded, setRecorded] = useState(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState('');
  const configured = new Set(tags.map(item => item.tag));
  const latest = new Map(recorded?.items.map(item => [item.tag, item.latest]) ?? []);
  const choices = [...new Set([...configured, ...latest.keys(), ...selected])];

  async function findRecorded(after = null) {
    setSearching(true);
    setSearchError('');
    const search = prefix.trim();
    try {
      const data = await recordedHistoryTags({ prefix: search, projectInstance, after });
      if (!isRecordedTagPage(data)) throw new Error('Invalid recorded tag search response');
      setRecorded({ ...data, prefix: search });
    } catch (error) {
      setSearchError(error.message);
    } finally {
      setSearching(false);
    }
  }

  async function exportHistory(event) {
    event.preventDefault();
    setBusy(true);
    setMessage('');
    try {
      const finish = end ? exportEpoch(end, zone, 'end') : null;
      let begin = null;
      if (range === 'custom') {
        begin = exportEpoch(start, zone, 'start');
        const stop = finish ?? Date.now() / 1000;
        if (begin >= stop) throw new Error('Start time must be before the end time.');
        if (stop - begin > 31536000) throw new Error('Choose a range of 365 days or less.');
      }
      const exportPath = historyExportPath({ tags: selected.join(','), seconds: range, start: begin, end: finish, complete, projectInstance });
      if (complete) {
        const link = document.createElement('a');
        link.href = exportPath;
        link.target = '_blank';
        link.rel = 'noopener';
        link.click();
        setMessage('Complete CSV requested. The browser will show the download or report an error in a new tab.');
        return;
      }
      const response = await fetchHistoryCsv(exportPath);
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = 'tag-history.csv';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMessage(response.headers.get('X-OpenHMI-Truncated') === 'true'
        ? 'CSV contains only the newest 20,000 rows per tag. Set an earlier end time to export older rows.'
        : 'CSV download started.');
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return <form onSubmit={exportHistory}>
    <fieldset disabled={busy}><legend>Export recorded data</legend>
      <p>Choose up to 12 tags. The CSV includes values, quality, and timestamps from the project database.</p>
      {!tags.length && <p>Add history tags and apply the draft to begin recording new samples.</p>}
      <div>
        <label>Recorded tag prefix<input value={prefix} maxLength={200} onChange={event => setPrefix(event.target.value)}
          onKeyDown={event => {
            if (event.key === 'Enter') {
              event.preventDefault();
              if (!searching) findRecorded();
            }
          }} /></label>
        <button type="button" disabled={searching} onClick={() => findRecorded()}>Find recorded tags</button>
        {recorded?.next_after != null && recorded.prefix === prefix.trim() &&
          <button type="button" disabled={searching} onClick={() => findRecorded(recorded.next_after)}>Next recorded tags</button>}
        {(searching || searchError || recorded) && <p role="status" aria-label="Recorded tag search status">
          {searching ? 'Searching…' : searchError || (recorded.items.length
            ? `${recorded.items.length} recorded tags on this page.` : 'No recorded tags found.')}
        </p>}
      </div>
      {choices.map(tag => <label key={tag} title={latest.has(tag) ? `Latest record: ${new Date(latest.get(tag)).toLocaleString()}` : undefined}>
        <input type="checkbox" checked={selected.includes(tag)} disabled={selected.length >= 12 && !selected.includes(tag)}
          onChange={event => setSelected(event.target.checked ? [...selected, tag] : selected.filter(name => name !== tag))} />
        Include {tag}{!configured.has(tag) && <small> · Not in draft</small>}</label>)}
      <div>
        <label>Export time range<select value={range} onChange={event => setRange(event.target.value)}>
          <option value="60">1 minute</option><option value="3600">1 hour</option>
          <option value="86400">24 hours</option><option value="604800">7 days</option>
          <option value="custom">Custom start and end</option>
        </select></label>
        <label>Export time zone<select value={zone} onChange={event => setZone(event.target.value)}>
          <option value="local">Local time</option><option value="utc">UTC</option>
        </select></label>
        {range === 'custom' && <label>Export start time<input type="datetime-local" step="1" required value={start}
          onChange={event => setStart(event.target.value)} /></label>}
        <label>Export end time<input type="datetime-local" step="1" value={end}
          onChange={event => setEnd(event.target.value)} /></label>
      </div>
      <p>Leave the end time blank to export through now.</p>
      <label><input type="checkbox" checked={complete} onChange={event => setComplete(event.target.checked)} />
        Export all retained rows in this range</label>
      <button type="submit" disabled={!selected.length}>{busy ? 'Exporting…' : 'Download history CSV'}</button>
      <p role="status" aria-label="History export status">{message}</p>
    </fieldset>
  </form>;
}
