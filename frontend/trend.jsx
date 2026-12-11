import React, { useContext, useEffect, useMemo, useState } from 'react';
import { sparklineHistoryPath, trendReadPaths, isTrendHistory, readTrendHistory } from './history-api.mjs';
import { Live, tagValue, Quality } from './live-quality.jsx';
import { formatLocalDateTime, useLocalization } from './localization-core.jsx';
import './trend.css';
import { CaptureTools, useTrendCaptures } from './trend-recording.jsx';
import { isFixed, scale, goodSample, holdChangeSamples, cursorValue } from './trend-samples.mjs';
import { Trace, TrendPlot } from './trend-plot.jsx';
export { TrendFields } from './trend-fields.jsx';

const colors = ['#002878', '#803e00', '#11615b', '#563684', '#39522b', '#8a3350'];
const dashes = [undefined, '9 4', '2 3', '12 3 2 3'];
function formatTime(seconds, ui) {
  if (seconds % 3600 === 0) return ui('trendHours', { count: seconds / 3600 });
  if (seconds % 60 === 0) return ui('trendMinutes', { count: seconds / 60 });
  return ui('trendSeconds', { count: seconds });
}

function useHistory(query, follow, interval = 1000) {
  const [response, setResponse] = useState(null);
  useEffect(() => {
    if (!query) return;
    let stopped = false, timer;
    async function refresh() {
      let retry = follow;
      try {
        const data = await readTrendHistory(query);
        if (!isTrendHistory(data)) throw new Error('Invalid trend history response');
        if (!stopped) setResponse({ query, data });
      } catch (problem) {
        const discard = [401, 403, 404].includes(problem.status);
        retry = true;
        if (!stopped) setResponse(previous => ({ query, error: true,
          data: !discard && previous?.query === query ? previous.data : null }));
      }
      if (!stopped && retry) timer = setTimeout(refresh, interval);
    }
    refresh();
    return () => { stopped = true; clearTimeout(timer); };
  }, [query, follow, interval]);
  return response?.query === query ? response : null;
}

function formatValue(value, decimals, locale) {
  const options = { minimumFractionDigits: decimals, maximumFractionDigits: decimals, useGrouping: false };
  try { return new Intl.NumberFormat(locale, options).format(value); }
  catch { return value.toFixed(decimals); }
}

export function Sparkline({ id, label, tag = '', unit = '', decimals = 1, seconds = 60 }) {
  const live = useContext(Live);
  const { text, ui, language } = useLocalization();
  const title = text(`control.${id}.label`, label);
  const source = tag.startsWith('$.') ? (live.previewRoot ? live.previewRoot + tag.slice(1) : '') : tag;
  const query = source && Number.isInteger(seconds) && seconds >= 5 && seconds <= 3600
    ? sparklineHistoryPath(source, seconds) : '';
  const response = useHistory(query, true, 5000);
  const history = response?.data;
  const trace = useMemo(() => {
    if (!history) return null;
    const rows = history.samples.filter(row => row.tag === source);
    const context = history.change_context?.[source];
    const samples = context ? holdChangeSamples(rows, context, history.start, history.end) : rows;
    const range = scale({}, samples);
    return range ? { tag: source, samples, range, digital: false, color: 'var(--hmi-live)' } : null;
  }, [history, source]);
  const current = tagValue(live, tag, 'number');
  return <article className="hmi-control hmi-sparkline" data-control="sparkline">
    <div className="sparkline-heading"><span className="hmi-label">{title}</span>
      {current.valid ? <strong className="hmi-value">{formatValue(current.value, decimals, language.code)}
        {' '}<small>{text(`control.${id}.unit`, unit)}</small></strong> : <Quality problem={current.problem} tag={tag} />}
    </div>
    {trace && <svg role="img" aria-label={ui('sparklinePlot', { label: title, count: seconds })}
      viewBox="-6 -6 612 172" preserveAspectRatio="none" dir="ltr">
      <Trace series={trace} start={history.start} seconds={history.end - history.start} />
    </svg>}
    {response?.error ? <small role="status">{ui('trendHistoryUnavailable')}{trace &&
      <> · {ui('trendLastHistory', { time: formatLocalDateTime(new Date(history.end * 1000), language.code) })}</>}</small>
      : !trace ? <small>{response ? ui('sparklineEmpty') : ui('trendWaiting')}</small>
      : <small>{ui(history.truncated ? 'trendLimited' : 'sparklineWindow', { count: seconds })}</small>}
  </article>;
}

export function Trend({ id, label, pens, tags = ['TankLevel'], series: settings, seconds = 300, recording, puck, live, catalog }) {
  const { text, ui, language } = useLocalization();
  label = text(`control.${id}.label`, label);
  const [windowSeconds, setWindowSeconds] = useState(seconds);
  const [windowInput, setWindowInput] = useState(String(seconds));
  const [endTime, setEndTime] = useState(null);
  const [cursor, setCursor] = useState(null);
  const captures = useTrendCaptures(id, puck?.isEditing, !!recording);
  const capture = captures.capture;
  useEffect(() => { setWindowSeconds(seconds); setWindowInput(String(seconds)); }, [seconds]);
  useEffect(() => { setEndTime(null); }, [capture?.id]);
  useEffect(() => { setCursor(null); }, [capture?.id, windowSeconds, endTime]);

  const root = pens?.root || live.previewRoot;
  const seriesTags = [...new Set(pens?.tags ?? tags)];
  const resolve = tag => tag.startsWith('$.') ? (root ? root + tag.slice(1) : '') : tag;
  const names = [...new Set(seriesTags.map(resolve).filter(Boolean))].join(',');
  const follow = endTime === null && (!capture || capture.stopped === null);
  const { query, csv } = trendReadPaths({ tags: names, seconds: windowSeconds, end: endTime, captureId: capture?.id ?? null });
  const response = useHistory(query, follow);
  const history = response?.data;
  const error = response?.error;
  const samplesByTag = useMemo(() => {
    const result = new Map();
    for (const row of history?.samples ?? []) {
      if (!result.has(row.tag)) result.set(row.tag, []);
      result.get(row.tag).push(row);
    }
    for (const [tag, context] of Object.entries(history?.change_context ?? {})) {
      result.set(tag, holdChangeSamples(result.get(tag) ?? [], context, history.start, history.end));
    }
    return result;
  }, [history]);
  const bindings = capture?.series ?? seriesTags.map(tag => ({ binding: tag, tag: resolve(tag) || tag,
    ...(pens?.series ?? settings)?.[tag] }));
  const plotted = bindings.map((config, index) => {
    const name = config.tag;
    const tag = config.binding ?? name;
    const state = tagValue(live, name);
    const current = state.valid ? state.value : undefined;
    const samples = samplesByTag.get(name) ?? [];
    const kind = config.type ?? catalog.tags.find(item => item.name === tag || item.name === name)?.type;
    const digital = kind === 'boolean' || !kind && (typeof current === 'boolean' ||
      typeof samples.findLast(row => row.quality === 'good')?.value === 'boolean');
    const range = digital ? null : scale(config, samples);
    return { binding: tag, tag: name || tag, digital, range, fixed: isFixed(config), samples, decimals: config.decimals ?? 1,
      color: colors[index % colors.length], dash: digital ? undefined : dashes[index % dashes.length] };
  });
  const analog = plotted.filter(item => !item.digital);
  const digital = plotted.filter(item => item.digital);
  const hasSamples = plotted.some(item => item.samples.some(row => goodSample(row, item.digital)));
  const span = history ? history.end - history.start : 0;
  const position = history && cursor?.epoch !== undefined ? (cursor.epoch - history.start) / span : cursor?.fraction;
  const cursorFraction = position >= 0 && position <= 1 ? position : null;
  const cursorEpoch = cursorFraction === null || !history ? null : cursor.epoch ?? history.start + cursorFraction * span;
  const cursorDate = cursorEpoch === null ? null : new Date(cursorEpoch * 1000);
  const cursorTime = cursorDate && formatLocalDateTime(cursorDate, language.code, {
    year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', fractionalSecondDigits: 3,
  });
  const shownEnd = endTime === null ? null : new Date(endTime * 1000);
  const localEnd = shownEnd ? new Date(shownEnd.getTime() - shownEnd.getTimezoneOffset() * 60000).toISOString().slice(0, 19) : '';
  function changeWindow(value) {
    setWindowSeconds(value);
    setWindowInput(String(value));
  }
  function applyWindow() {
    const value = Number(windowInput);
    if (Number.isInteger(value) && value >= 1 && value <= 604800) changeWindow(value);
    else setWindowInput(String(windowSeconds));
  }
  return <article className="hmi-control hmi-trend" data-control="trend">
    <span className="hmi-label">{label}</span>
    {!puck?.isEditing && <div className="trend-tools">
      <label>{ui('trendTimeRange')}<select aria-label={ui('trendTimeRangeLabel', { label })} value={windowSeconds}
        onChange={event => changeWindow(Number(event.target.value))}>
        {[...new Set([windowSeconds, seconds, 10, 30, 60, 300, 900, 3600, 86400])].sort((a, b) => a - b).map(value => <option key={value} value={value}>{formatTime(value, ui)}</option>)}
      </select></label>
      <label>{ui('trendWindowSeconds')}<input aria-label={ui('trendWindowLabel', { label })} type="number" min="1" max="604800"
        value={windowInput} onChange={event => setWindowInput(event.target.value)} onBlur={applyWindow}
        onKeyDown={event => { if (event.key === 'Enter') applyWindow(); }} /></label>
      <label>{ui('trendEndTime')}<input aria-label={ui('trendEndLabel', { label })} type="datetime-local" step="1" value={localEnd}
        onChange={event => {
          const epoch = Date.parse(event.target.value) / 1000;
          setEndTime(Number.isFinite(epoch) && epoch >= 0 && epoch <= 32503680000 ? epoch : null);
        }} /></label>
      <button type="button" onClick={() => setEndTime(null)}>{ui(capture?.stopped != null ? 'trendLatest' : 'trendLive')}</button>
    </div>}
    {!puck?.isEditing && <CaptureTools state={captures} recording={recording} endTime={endTime} setEndTime={setEndTime} />}
    {plotted.length > 0 && <TrendPlot analog={analog} digital={digital} start={history?.start ?? 0}
      seconds={history ? history.end - history.start : windowSeconds} historical={!follow || !!error} label={label}
      cursor={cursorFraction} pinned={cursorFraction !== null && cursor?.epoch !== undefined}
      setCursor={setCursor} hasHistory={!!history} />}
    {cursorDate && <div className="trend-cursor-readout"><span className="trend-cursor-time" data-trend-cursor-time="">
      {ui('trendCursor', { time: cursorTime })}
    </span>{cursor.epoch !== undefined && <button type="button" onClick={() => setCursor(null)}>{ui('clearTrendCursor')}</button>}</div>}
    {plotted.length > 0 && <table className="trend-legend"><thead><tr><th>{ui('trendTag')}</th><th>{ui('trendCurrent')}</th>
      <th>{ui('trendAtCursor')}</th><th>{ui('trendYAxisRange')}</th></tr></thead>
      <tbody>{plotted.map(item => {
        const atCursor = cursorEpoch == null ? undefined : cursorValue(item, cursorEpoch);
        const current = tagValue(live, item.tag, item.digital ? 'boolean' : 'number');
        return <tr key={item.binding} data-trend-value={item.tag}>
        <th scope="row"><svg width="24" height="10" aria-hidden="true"><path d="M0 5H24" stroke={item.color} strokeWidth="2" strokeDasharray={item.dash} /></svg>{item.tag}</th>
        <td>{!current.valid ? <Quality problem={current.problem} tag={item.tag} />
          : item.digital ? ui(current.value ? 'on' : 'off') : formatValue(current.value, item.decimals, language.code)}</td>
        <td data-trend-cursor-value="">{atCursor === undefined ? '—' : item.digital ? ui(atCursor ? 'on' : 'off') : formatValue(atCursor, item.decimals, language.code)}</td>
        <td>{item.digital ? '0 / 1'
          : item.range ? <>{ui('trendRange', { low: item.range[0], high: item.range[1] })} <small>{ui(item.fixed ? 'trendFixed' : 'trendObserved')}</small></>
            : ui(item.fixed ? 'trendInvalidRange' : 'trendWaiting')}</td>
      </tr>; })}</tbody>
    </table>}
    {error ? <p className="hmi-quality" role="status">{ui('trendHistoryUnavailable')}
      {history && <> · {ui('trendLastHistory', { time: formatLocalDateTime(new Date(history.end * 1000), language.code) })}</>}</p>
      : !plotted.length ? <p>{ui('trendSelectTags')}</p>
        : history && !hasSamples ? <p>{ui('trendNoSamples')}</p> : null}
    {history?.truncated && <p>{ui('trendLimited')}</p>}
    {Object.keys(history?.change_context ?? {}).length > 0 && <small>{ui('trendOnChangeHint')}</small>}
    {!puck?.isEditing && !capture && query && <a href={csv}>{ui('trendExportHistory')}</a>}
  </article>;
}

export function LiveTrend(props) {
  const live = useContext(Live);
  return <Trend {...props} live={live} />;
}
