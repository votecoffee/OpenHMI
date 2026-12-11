import { test, expect } from '@playwright/test';

test('successful recovery reports cleanup failure, retries locally and preserves a concurrently changed copy', async ({ page }) => {
  const original = await (await page.request.get('/api/project')).json();
  const key = `openhmi-recovery:${original.project_id}:simulation:simulation:cleanup-fixture`;
  const copy = (state, title) => ({ format: 'OpenHMI-recovery', version: 1, project_id: state.project_id,
    base: state.draft, local: { ...state.draft, title }, base_revision: state.draft_revision });
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const response = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(response.ok(), await response.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await response.json()).draft_revision } })).ok()).toBe(true);
  }
  await page.addInitScript(({ key, candidate }) => {
    localStorage.setItem(key, JSON.stringify(candidate));
    window.__denyRecoveryCleanup = true;
    const remove = Storage.prototype.removeItem;
    Storage.prototype.removeItem = function (target) {
      if (this === localStorage && target === key && window.__denyRecoveryCleanup) throw new DOMException('Removal denied', 'SecurityError');
      return remove.call(this, target);
    };
  }, { key, candidate: copy(original, 'Recovered cleanup fixture') });
  let merges = 0;
  const errors = [], processWrites = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === '/api/project/merge') merges++;
    if (request.method() !== 'GET' && /\/api\/(controls\/|commands)/.test(new URL(request.url()).pathname)) processWrites.push(request.url());
  });
  try {
    await page.goto('/revisions');
    const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
    await panel.getByRole('button', { name: 'Review browser copy 1', exact: true }).click();
    const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
    await review.getByRole('button', { name: 'Save reviewed merged draft', exact: true }).click();
    await expect(review).toHaveCount(0);
    const status = panel.getByRole('status', { name: 'Browser recovery cleanup status', exact: true });
    await expect(status).toContainText('draft was saved');
    await expect(status).toContainText('could not be removed');
    const saved = await (await page.request.get('/api/project')).json();
    expect(saved.draft.title).toBe('Recovered cleanup fixture');
    expect(saved.active_revision).toBe(original.active_revision);
    expect(merges).toBe(1);
    expect(await page.evaluate(key => !!localStorage.getItem(key), key)).toBe(true);
    await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
    await expect(status).toBeVisible();
    await page.evaluate(() => { window.__denyRecoveryCleanup = false; });
    await panel.getByRole('button', { name: 'Retry browser copy cleanup', exact: true }).click();
    await expect(status).toHaveCount(0);
    expect(await page.evaluate(key => localStorage.getItem(key), key)).toBeNull();
    expect(merges).toBe(1);
    expect((await (await page.request.get('/api/project')).json()).draft_revision).toBe(saved.draft_revision);
    const reviewed = copy(saved, 'Another reviewed copy'), newer = copy(saved, 'Newer browser edits');
    await page.evaluate(({ key, candidate }) => localStorage.setItem(key, JSON.stringify(candidate)), { key, candidate: reviewed });
    await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
    await panel.getByRole('button', { name: 'Review browser copy 1', exact: true }).click();
    await expect(review).toContainText('Another reviewed copy');
    await page.evaluate(({ key, candidate }) => localStorage.setItem(key, JSON.stringify(candidate)), { key, candidate: newer });
    await review.getByRole('button', { name: 'Save reviewed merged draft', exact: true }).click();
    await expect(review).toHaveCount(0);
    await expect(status).toContainText('changed since review');
    await expect(panel).toContainText('Newer browser edits');
    expect(await page.evaluate(key => JSON.parse(localStorage.getItem(key)), key)).toEqual(newer);
    const after = await (await page.request.get('/api/project')).json();
    expect(after.draft.title).toBe('Another reviewed copy');
    expect(after.active_revision).toBe(original.active_revision);
    expect(merges).toBe(2);
    expect(errors).toEqual([]); expect(processWrites).toEqual([]);
  } finally {
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
