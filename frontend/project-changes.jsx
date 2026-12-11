import React from 'react';

export function valueText(item) {
  if (!item.exists) return '(absent)';
  const text = JSON.stringify(item.value);
  return text.length > 800 ? text.slice(0, 800) + ' … (export the full candidate to inspect)' : text;
}

export function Changes({ items }) {
  return <><table className="project-changes"><thead><tr><th>Project field</th><th>Before</th><th>After</th></tr></thead><tbody>{items.slice(0, 500).map(item => <tr key={item.path}><td>{item.path}</td><td>{valueText(item.before)}</td><td>{valueText(item.after)}</td></tr>)}</tbody></table>{items.length > 500 && <p>Showing 500 of {items.length} changes. Export the revision/candidate for complete content.</p>}{!items.length && <p>No differences.</p>}</>;
}
