import React from 'react';
import { useLocalization } from './localization-core.jsx';

export const annotationSymbols = {
  arrow: { label: 'Arrow', path: 'M4 12h15m-6-6 6 6-6 6' },
  info: { label: 'Information', path: 'M12 11v6m0-10v.2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z' },
  warning: { label: 'Warning', path: 'M12 3 22 21H2zm0 7v4m0 3v.2' },
  check: { label: 'Check mark', path: 'm4 12 5 5L20 6' },
  circle: { label: 'Circle', path: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z' },
  diamond: { label: 'Diamond', path: 'm12 2 10 10-10 10L2 12z' },
};

export function StaticLabel({ id, label, font_size, alignment, weight }) {
  const { text } = useLocalization();
  return <div className="hmi-annotation hmi-static-label" data-control="label"
    style={{ fontSize: font_size, textAlign: alignment, fontWeight: weight }}>
    {text(`control.${id}.label`, label)}
  </div>;
}

export function ScreenSymbol({ id, label, symbol, size, rotation }) {
  const { text } = useLocalization();
  return <div className="hmi-annotation hmi-symbol" data-control="symbol">
    <svg role="img" aria-label={text(`control.${id}.label`, label)} viewBox="0 0 24 24" width={size} height={size}
      fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d={annotationSymbols[symbol]?.path} transform={`rotate(${rotation} 12 12)`} />
    </svg>
  </div>;
}
