export function exportCandidate(candidate) {
  const blob = new Blob([JSON.stringify({ format: 'OpenHMI-recovery', version: 1, ...candidate }, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob), link = document.createElement('a');
  link.href = url; link.download = 'openhmi-local-recovery.json'; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
