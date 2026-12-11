import { test, expect } from '@playwright/test';

test('browser recovery listing distinguishes partial and total read faults from an empty list', async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  const prefix = `openhmi-recovery:${state.project_id}:simulation:simulation:`;
  const candidate = title => ({ format: 'OpenHMI-recovery', version: 1, project_id: state.project_id,
    base: state.draft, local: { ...state.draft, title }, base_revision: state.draft_revision });
  const healthyKey = prefix + 'healthy', badKey = prefix + 'blocked';
  const server = await page.request.post('/api/project/recoveries', { data: {
    base: state.draft, local: state.draft, base_revision: state.draft_revision, reason: 'Server copy remains available',
  } });
  expect(server.ok()).toBe(true);
  await page.addInitScript(({ healthyKey, badKey, healthy, bad }) => {
    localStorage.setItem(healthyKey, JSON.stringify(healthy));
    localStorage.setItem(badKey, JSON.stringify(bad));
    const original = Storage.prototype.getItem;
    window.__browserCopyFault = 'partial';
    Storage.prototype.getItem = function (key) {
      if (this === localStorage && (window.__browserCopyFault === 'all' && String(key).startsWith('openhmi-recovery:')
        || window.__browserCopyFault === 'partial' && key === badKey)) throw new DOMException('Storage denied', 'SecurityError');
      return original.call(this, key);
    };
  }, { healthyKey, badKey, healthy: candidate('Readable browser draft'), bad: candidate('Unread browser draft') });
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$|revisions\/\d+\/stage)|controls\/|commands)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  await page.goto('/revisions');
  const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
  const status = panel.getByRole('status', { name: 'Browser recovery list status', exact: true });
  await expect(status).toContainText('could not be fully read');
  await expect(panel).toContainText('Readable browser draft');
  await expect(panel).not.toContainText('Unread browser draft');
  await expect(panel).toContainText('Server copy remains available');
  await expect(panel.getByText('No retained browser candidates for this project and account.', { exact: true })).toHaveCount(0);
  await panel.getByRole('button', { name: 'Review browser copy 1', exact: true }).click();
  const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
  await expect(review).toContainText('Readable browser draft');
  await review.getByRole('button', { name: 'Keep editing locally', exact: true }).click();
  await expect(review).toHaveCount(0);
  await expect(status).toBeVisible();
  await page.evaluate(() => { window.__browserCopyFault = 'all'; });
  await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
  await expect(panel).not.toContainText('Readable browser draft');
  await expect(status).toBeVisible();
  await expect(panel.getByText('No retained browser candidates for this project and account.', { exact: true })).toHaveCount(0);
  await expect(panel).toContainText('Server copy remains available');
  await page.evaluate(() => { window.__browserCopyFault = false; });
  await panel.getByRole('button', { name: 'Refresh project history', exact: true }).click();
  await expect(status).toHaveCount(0);
  await expect(panel).toContainText('Readable browser draft');
  await expect(panel).toContainText('Unread browser draft');
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(errors).toEqual([]); expect(writes).toEqual([]);
});
