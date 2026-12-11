import { test, expect } from '@playwright/test';

test('invalid recovery imports stay outside review and valid legacy imports remain review-only', async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  const candidate = { format: 'OpenHMI-recovery', version: 1, project_id: state.project_id,
    base: state.draft, local: { ...state.draft, title: 'Imported pending candidate' }, base_revision: state.draft_revision };
  const key = `openhmi-recovery:${state.project_id}:simulation:simulation:import-preserved`;
  await page.addInitScript(({ key, candidate }) => localStorage.setItem(key, JSON.stringify(candidate)), { key, candidate });
  let previews = 0;
  const writes = [], errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    const path = new URL(request.url()).pathname;
    if (path === '/api/project/merge-preview') previews++;
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$|revisions\/\d+\/stage)|controls\/|commands)/.test(path)) writes.push(request.url());
  });
  await page.goto('/revisions');
  const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
  const input = panel.getByLabel('Import local recovery JSON', { exact: true });
  const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
  const invalid = [
    ...[true, '1', -1, 0, 1.5, 9007199254740992].map(base_revision => ({ ...candidate, base_revision })),
    { ...candidate, base: [] }, { ...candidate, local: [] }, { ...candidate, local: { title: 'No controls' } },
    { ...candidate, project_id: 42 }, { ...candidate, project_id: '' }, null, { ...candidate, version: 2 },
  ];
  for (const copy of invalid) {
    await input.setInputFiles({ name: 'invalid.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(copy)) });
    await expect(panel.getByText('Choose an OpenHMI local recovery JSON export', { exact: true })).toBeVisible();
    await expect(review).toHaveCount(0);
    await expect(input).toHaveValue('');
  }
  await input.setInputFiles({ name: 'broken.json', mimeType: 'application/json', buffer: Buffer.from('{broken') });
  await expect(panel.getByText('Recovery file is not valid JSON', { exact: true })).toBeVisible();
  await input.setInputFiles({ name: 'foreign.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify({ ...candidate, project_id: 'foreign-project' })) });
  await expect(panel).toContainText('Recovery belongs to a different project');
  expect(previews).toBe(0);
  const legacy = { ...candidate }; delete legacy.project_id;
  await input.setInputFiles({ name: 'legacy.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(legacy)) });
  await expect(review).toContainText('Imported pending candidate');
  await review.getByRole('button', { name: 'Keep editing locally', exact: true }).click();
  await expect(panel).not.toContainText('Recovery belongs to a different project');
  await input.setInputFiles({ name: 'current.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(candidate)) });
  await expect(review).toContainText('Imported pending candidate');
  expect(previews).toBe(2);
  expect(await page.evaluate(key => JSON.parse(localStorage.getItem(key)), key)).toEqual(candidate);
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(writes).toEqual([]); expect(errors).toEqual([]);
});
