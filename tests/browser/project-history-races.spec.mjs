import { test, expect } from '@playwright/test';

for (const fault of ['success', 'error']) test(`history ignores an older ${fault} after a newer refresh`, async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  await page.addInitScript(() => {
    const fetch = window.fetch;
    window.__historySequence = 0;
    window.__delayNextHistory = '';
    window.fetch = async function (input, ...args) {
      const path = new URL(typeof input === 'string' ? input : input.url, location.href).pathname;
      const history = path === '/api/project/revisions';
      const sequence = history ? ++window.__historySequence : 0;
      const mode = history ? window.__delayNextHistory : '';
      if (history) window.__delayNextHistory = '';
      const response = await fetch.call(this, input, ...args);
      if (!history || !response.ok) return response;
      const json = response.json.bind(response);
      response.json = async () => {
        const data = await json();
        const marked = { ...data, items: data.items.map(item => ({ ...item, reason: `History response ${sequence}` })) };
        if (!mode) return marked;
        return new Promise((resolve, reject) => {
          window.__releaseHistory = () => mode === 'error' ? reject(new Error('Older history read failed')) : resolve(marked);
        });
      };
      return response;
    };
  });
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$|revisions\/\d+\/stage)|controls\/|commands)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  await page.goto('/revisions');
  const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
  await expect(panel).toContainText('History response 1');
  await panel.getByRole('button', { name: `Compare revision ${state.active_revision}`, exact: true }).click();
  const stage = panel.getByRole('button', { name: 'Stage revision as draft', exact: true });
  await expect(stage).toBeEnabled();
  await panel.getByLabel('Restore reason', { exact: true }).fill('Keep my restore reason');
  await page.evaluate(fault => { window.__delayNextHistory = fault; }, fault);
  const refresh = panel.getByRole('button', { name: 'Refresh project history', exact: true });
  await refresh.click();
  await expect.poll(() => page.evaluate(() => typeof window.__releaseHistory)).toBe('function');
  await refresh.click();
  await expect(panel).toContainText('History response 3');
  await expect(stage).toBeEnabled();
  await page.evaluate(async () => {
    window.__releaseHistory();
    await new Promise(resolve => setTimeout(resolve, 0));
    await new Promise(requestAnimationFrame);
  });
  await expect(panel).toContainText('History response 3');
  await expect(panel).not.toContainText('History response 2');
  await expect(panel.getByRole('alert')).toHaveCount(0);
  await expect(panel).not.toContainText('Older history read failed');
  await expect(stage).toBeEnabled();
  await expect(panel.getByLabel('Restore reason', { exact: true })).toHaveValue('Keep my restore reason');
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(errors).toEqual([]); expect(writes).toEqual([]);
});
