import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('history CSV rejects unconfirmed sources and non-files without downloads or automatic retries', async ({ page }) => {
  const original = await (await page.request.get('/api/project')).json();
  async function install(project) {
    const state = await (await page.request.get('/api/project')).json();
    const saved = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(saved.ok()).toBe(true);
    expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await saved.json()).draft_revision } })).ok()).toBe(true);
  }
  const errors = [], downloads = [], calls = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('download', file => downloads.push(file));
  const headers = { 'X-OpenHMI-Project': original.project_instance, 'Content-Type': 'text/csv; charset=utf-8',
    'Content-Disposition': 'attachment; filename="tag-history.csv"' };
  const csv = 'tag,timestamp,value,quality,source_timestamp\r\nTankLevel,2026-01-01T00:00:00+00:00,12.5,good,\r\n';
  let reply;
  await page.route('**/api/history.csv?*', route => {
    calls.push({ url: route.request().url(), headers: route.request().headers() });
    return route.fulfill(reply);
  });
  try {
    const project = structuredClone(original.active);
    project.historian.tags = [{ tag: 'TankLevel', sample_ms: 100, deadband: 0 }];
    await install(project);
    await page.goto('/');
    await page.getByRole('button', { name: 'History', exact: true }).click();
    const panel = page.getByRole('group', { name: 'Export recorded data', exact: true });
    const tag = panel.getByLabel('Include TankLevel', { exact: true });
    const range = panel.getByRole('combobox', { name: 'Export time range', exact: true });
    const button = panel.getByRole('button', { name: 'Download history CSV', exact: true });
    await tag.check(); await range.selectOption('60');
    const { 'X-OpenHMI-Project': ignored, ...missing } = headers;
    const { 'Content-Disposition': ignoredDisposition, ...inline } = headers;
    const failures = [
      [{ headers: { ...headers, 'X-OpenHMI-Project': 'f'.repeat(32) }, body: csv }, 'project identity could not be confirmed'],
      [{ headers: missing, body: csv }, 'project identity could not be confirmed'],
      [{ headers: { ...headers, 'Content-Type': 'text/html' }, body: '<html>Login</html>' }, 'did not return a history CSV file'],
      [{ headers: inline, body: csv }, 'did not return a history CSV file'],
      [{ status: 403, body: 'Forbidden' }, 'HTTP 403'],
      [{ status: 500, body: 'Unavailable' }, 'HTTP 500'],
    ];
    for (const [failure, message] of failures) {
      reply = failure;
      await button.click();
      await expect(panel.getByRole('status')).toContainText(message);
      await expect(tag).toBeChecked(); await expect(range).toHaveValue('60');
      await expect(button).toBeEnabled();
      expect(downloads).toHaveLength(0);
    }
    expect(calls).toHaveLength(failures.length);
    reply = { headers: { ...headers, 'X-OpenHMI-Truncated': 'true' }, body: csv };
    const [file] = await Promise.all([page.waitForEvent('download'), button.click()]);
    expect(await readFile(await file.path(), 'utf8')).toBe(csv);
    expect(file.suggestedFilename()).toBe('tag-history.csv');
    await expect(panel.getByRole('status')).toContainText('newest 20,000 rows per tag');
    expect(calls).toHaveLength(failures.length + 1);
    for (const call of calls) {
      expect(new URL(call.url).searchParams.get('project_instance')).toBe(original.project_instance);
      expect(call.headers['x-openhmi-project']).toBe(original.project_instance);
    }
    expect(errors).toEqual([]);
  } finally {
    await install(original.active);
    const state = await (await page.request.get('/api/project')).json();
    await page.request.put('/api/project/draft', { data: { project: original.draft, expected_revision: state.draft_revision } });
  }
});
