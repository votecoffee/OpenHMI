import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

for (const fault of ['denied', 'changed']) test(`editor preserves ${fault} recovery cleanup while retaining subsequent edits separately`, async ({ page }) => {
  const original = await (await page.request.get('/api/project')).json();
  const editor = '22222222-2222-4222-8222-222222222222';
  const key = `openhmi-recovery:${original.project_id}:simulation:simulation:${editor}`;
  const reviewed = { format: 'OpenHMI-recovery', version: 1, project_id: original.project_id, base_revision: original.draft_revision,
    base: original.draft, local: { ...original.draft, title: 'Reviewed editor recovery' } };
  const newer = { ...reviewed, local: { ...reviewed.local, title: 'Newer preserved browser edits' } };
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const response = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(response.ok(), await response.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await response.json()).draft_revision } })).ok()).toBe(true);
  }
  await page.addInitScript(({ editor, key, reviewed, fault }) => {
    sessionStorage.setItem('openhmi-editor-id', editor);
    if (!sessionStorage.getItem('fixture:' + key)) {
      localStorage.setItem(key, JSON.stringify(reviewed)); sessionStorage.setItem('fixture:' + key, 'ready');
    }
    window.__denyEditorCleanup = fault === 'denied';
    const remove = Storage.prototype.removeItem;
    Storage.prototype.removeItem = function (target) {
      if (this === localStorage && target === key && window.__denyEditorCleanup) throw new DOMException('Removal denied', 'SecurityError');
      return remove.call(this, target);
    };
  }, { editor, key, reviewed, fault });
  let merges = 0, saves = 0;
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (request.method() === 'POST' && new URL(request.url()).pathname === '/api/project/merge') merges++; });
  try {
    await page.goto('/');
    const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
    await expect(review).toContainText('Reviewed editor recovery');
    if (fault === 'changed') await page.evaluate(({ key, newer }) => localStorage.setItem(key, JSON.stringify(newer)), { key, newer });
    await review.getByRole('button', { name: 'Save reviewed merged draft', exact: true }).click();
    await expect(review).toHaveCount(0);
    const status = page.getByRole('status', { name: 'Browser recovery cleanup status', exact: true });
    await expect(status).toContainText(fault === 'denied' ? 'could not be removed' : 'changed since review');
    const saved = await (await page.request.get('/api/project')).json();
    expect(saved.draft.title).toBe('Reviewed editor recovery');
    expect(saved.active_revision).toBe(original.active_revision);
    await page.route('**/api/project/draft', async route => { saves++; await route.fulfill({ status: 503, json: { detail: 'Offline fixture' } }); });
    await page.getByRole('button', { name: 'Theme', exact: true }).click();
    await page.getByLabel('Station brand', { exact: true }).fill('Edits after recovered merge');
    await expect(page.getByRole('status', { name: 'Draft status', exact: true })).toContainText('Not saved');
    expect(await page.evaluate(key => JSON.parse(localStorage.getItem(key)), key)).toEqual(fault === 'denied' ? reviewed : newer);
    const retained = await page.evaluate(key => Object.keys(localStorage).filter(item => item.startsWith(key + ':unread:')).map(item => JSON.parse(localStorage.getItem(item))), key);
    expect(retained).toHaveLength(1);
    expect(retained[0].local.theme.station_name).toBe('Edits after recovered merge');
    const beforeRetry = saves;
    if (fault === 'denied') {
      await page.evaluate(() => { window.__denyEditorCleanup = false; });
      await page.getByRole('button', { name: 'Retry browser copy cleanup', exact: true }).click();
      await expect(status).toHaveCount(0);
      expect(await page.evaluate(key => localStorage.getItem(key), key)).toBeNull();
    } else await expect(page.getByRole('button', { name: 'Retry browser copy cleanup', exact: true })).toHaveCount(0);
    expect(merges).toBe(1); expect(saves).toBe(beforeRetry);
    await page.reload();
    await expect(review).toBeVisible();
    const downloadPromise = page.waitForEvent('download');
    await review.getByRole('button', { name: 'Export local recovery JSON', exact: true }).click();
    const exported = JSON.parse(await readFile(await (await downloadPromise).path(), 'utf8'));
    expect(exported.local.theme.station_name).toBe('Edits after recovered merge');
    const after = await (await page.request.get('/api/project')).json();
    expect(after.draft_revision).toBe(saved.draft_revision);
    expect(after.active_revision).toBe(saved.active_revision);
    expect(merges).toBe(1); expect(errors).toEqual([]);
  } finally {
    await page.unroute('**/api/project/draft');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
