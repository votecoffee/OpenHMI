import React, { useContext, useEffect, useState } from 'react';
import { Live, Quality } from './live-quality.jsx';
import { useLocalization } from './localization-core.jsx';
import { Popup } from './touch-entry.jsx';
import { gridRowProblems } from './grid-reading.jsx';

export function GridQualitySummary({ id, label, rows }) {
  const live = useContext(Live), { text, ui } = useLocalization();
  const signature = JSON.stringify([id, rows.map(row => row.id)]);
  const [review, setReview] = useState({ signature, opener: null, reviewed: false });
  useEffect(() => setReview(previous => previous.signature === signature ? previous : { signature, opener: null, reviewed: false }), [signature]);
  const view = review.signature === signature ? review : { opener: null, reviewed: false };
  const problems = gridRowProblems(rows, live);
  if (!problems.length && !view.reviewed) return null;
  const name = text(`control.${id}.label`, label);
  const summary = problems.length ? ui('gridUnavailableCount', { count: problems.length, total: rows.length }) : ui('gridAllAvailable');
  const title = ui('gridQualityTitle', { label: name });
  return <div className="tag-grid-quality">
    <button type="button" aria-label={`${name}: ${summary}`} aria-haspopup="dialog"
      onClick={event => setReview({ signature, opener: event.currentTarget, reviewed: true })}>
      {problems.length > 0 && <span aria-hidden="true">× </span>}<span role="status">{summary}</span>
    </button>
    {view.opener && <Popup title={title} opener={view.opener} close={() => setReview(previous => ({ ...previous, opener: null }))}>
      <p>{ui('gridQualityScope')}</p>
      {problems.length ? <ul className="tag-grid-problems">{problems.map(({ row, problem }) => <li key={row.id}>
        <strong>{text(`control.${id}.row.${row.id}.label`, row.label)}</strong> <Quality problem={problem} />
      </li>)}</ul> : <p role="status">{ui('gridAllAvailable')}</p>}
    </Popup>}
  </div>;
}
