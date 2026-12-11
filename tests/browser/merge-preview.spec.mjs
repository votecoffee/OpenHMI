import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('malformed merge previews preserve local export and require a valid retry before saving', async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  const candidate = { format: 'OpenHMI-recovery', version: 1, project_id: state.project_id, base_revision: state.draft_revision,
    base: state.draft, local: { ...state.draft, title: 'Keep this local merge candidate' } };
  const key = `openhmi-recovery:${state.project_id}:simulation:simulation:preview-fixture`;
  await page.addInitScript(({ key, candidate }) => localStorage.setItem(key, JSON.stringify(candidate)), { key, candidate });
  const conflict = { path: '/title', base: { exists: false }, local: { exists: true, value: 'Local' }, current: { exists: true, value: 'Current' }, choice: null };
  let mode = 'valid';
  await page.route('**/api/project/merge-preview', async route => {
    const response = await route.fetch(), data = await response.json();
    if (mode === 'null-conflicts') data.conflicts = null;
    if (mode === 'missing-value') data.changes = [{ path: '/title', before: { exists: true }, after: { exists: false } }];
    if (mode === 'string-complete') data.complete = 'true';
    if (mode === 'unresolved-complete') { data.conflicts = [conflict]; data.complete = true; }
    if (mode === 'unsent-choice') { data.conflicts = [{ ...conflict, choice: 'local' }]; data.complete = true; }
    if (mode === 'duplicate-path') { data.conflicts = [conflict, conflict]; data.complete = false; }
    if (mode === 'bad-counter') data.draft_revision = true;
    if (mode === 'bad-project') data.project = null;
    await route.fulfill({ response, json: data });
  });
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$)|controls\/|commands)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  await page.goto('/revisions');
  await page.getByRole('button', { name: 'Review browser copy 1', exact: true }).click();
  const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
  const save = review.getByRole('button', { name: 'Save reviewed merged draft', exact: true });
  await expect(save).toBeEnabled();
  await review.getByLabel('Recovery reason', { exact: true }).fill('Keep the reviewed reason');
  const status = review.getByRole('status', { name: 'Recovery comparison status', exact: true });
  for (const invalid of ['null-conflicts', 'missing-value', 'string-complete', 'unresolved-complete', 'unsent-choice', 'duplicate-path', 'bad-counter', 'bad-project']) {
    mode = invalid;
    await review.getByRole('button', { name: 'Refresh comparison', exact: true }).click();
    await expect.poll(async () => errors[0] || ((await status.count()) ? await status.textContent() : '')).toContain('could not be confirmed');
    await expect(save).toHaveCount(0);
    await expect(review.getByRole('button', { name: 'Export local recovery JSON', exact: true })).toBeEnabled();
    mode = 'valid';
    await review.getByRole('button', { name: 'Refresh comparison', exact: true }).click();
    await expect(save).toBeEnabled();
    await expect(status).toHaveCount(0);
    await expect(review.getByLabel('Recovery reason', { exact: true })).toHaveValue('Keep the reviewed reason');
  }
  const download = page.waitForEvent('download');
  await review.getByRole('button', { name: 'Export local recovery JSON', exact: true }).click();
  const exported = JSON.parse(await readFile(await (await download).path(), 'utf8'));
  expect(exported.local).toEqual(candidate.local); expect(exported.base).toEqual(candidate.base);
  expect(await page.evaluate(key => JSON.parse(localStorage.getItem(key)), key)).toEqual(candidate);
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(errors).toEqual([]); expect(writes).toEqual([]);
});
