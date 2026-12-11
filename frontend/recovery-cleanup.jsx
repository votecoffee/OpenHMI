import React from 'react';

export function BrowserRecoveryCleanup({ cleanup, onRetry }) {
  if (!cleanup) return null;
  return <p role="status" aria-label="Browser recovery cleanup status">The recovered draft was saved. {cleanup.status === 'changed'
    ? 'The browser copy changed since review and was preserved. Review the current copy in Revisions before merging it.'
    : 'The browser copy could not be removed. Retrying cleanup does not save or apply the project again.'}
    {cleanup.status === 'unavailable' && <button onClick={onRetry}>Retry browser copy cleanup</button>}
  </p>;
}
