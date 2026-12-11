import { test, expect } from '@playwright/test';

test('malformed or mismatched revision comparisons stay outside rendering and staging', async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  let mode = 'valid';
  await page.route(/\/api\/project\/revisions\/\d+\/compare\?/, async route => {
    const response = await route.fetch(), data = await response.json();
    if (mode === 'revision-null') data.revision = null;
    if (mode === 'missing-value') data.changes = [{ path: '/title', before: { exists: true }, after: { exists: false } }];
    if (mode === 'changes-object') data.changes = {};
    if (mode === 'wrong-revision') data.revision.revision++;
    if (mode === 'wrong-scope') data.scope = 'project';
    if (mode === 'bad-counter') data.draft_revision = true;
    if (mode === 'bad-project') data.revision.project = [];
    if (mode === 'invalid-active-change') data.active_changes = [null];
    await route.fulfill({ response, json: data });
  });
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$|revisions\/\d+\/stage)|controls\/|commands)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  await page.goto('/revisions');
  const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
  await panel.getByRole('button', { name: `Compare revision ${state.active_revision}`, exact: true }).click();
  const stage = panel.getByRole('button', { name: 'Stage revision as draft', exact: true });
  await expect(stage).toBeEnabled();
  await panel.getByLabel('Restore reason', { exact: true }).fill('Keep my reviewed reason');
  const status = panel.getByRole('alert', { name: 'Revision comparison status', exact: true });
  for (const invalid of ['revision-null', 'missing-value', 'changes-object', 'wrong-revision', 'wrong-scope', 'bad-counter', 'bad-project', 'invalid-active-change']) {
    mode = invalid;
    await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
    await expect.poll(async () => errors[0] || ((await status.count()) ? await status.textContent() : '')).toContain('could not be confirmed');
    await expect(stage).toHaveCount(0);
    mode = 'valid';
    await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
    await expect(stage).toBeEnabled();
    await expect(status).toHaveCount(0);
    await expect(panel.getByLabel('Restore reason', { exact: true })).toHaveValue('Keep my reviewed reason');
  }
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(errors).toEqual([]); expect(writes).toEqual([]);
});
