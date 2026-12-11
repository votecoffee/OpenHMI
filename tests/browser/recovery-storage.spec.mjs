import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test.use({ baseURL: 'http://127.0.0.1:8766' });

test('storage denial and quota keep a persistent warning, export and local-only retry', async ({ page }) => {
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const response = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(response.ok(), await response.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await response.json()).draft_revision } })).ok()).toBe(true);
  }
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(commands|controls\/.*\/(?:value|activate)|actions|tags\/.*\/write)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  try {
    await save({ title: 'Recovery storage fixture', tags: [], controls: [] });
    const state = await (await page.request.get('/api/project')).json();
    const editor = '11111111-1111-4111-8111-111111111111';
    const unreadKey = `openhmi-recovery:${state.project_id}:local:admin:${editor}`;
    const unreadCopy = JSON.stringify({ format: 'OpenHMI-recovery', version: 1, base_revision: 1, base: { controls: [] }, local: { controls: [], title: 'Preserve this unread copy' } });
    await page.addInitScript(({ editor, unreadKey, unreadCopy }) => {
      sessionStorage.setItem('openhmi-editor-id', editor);
      localStorage.setItem(unreadKey, unreadCopy);
      window.__recoveryStorageFault = 'denied';
      for (const operation of ['getItem', 'setItem', 'removeItem']) {
        const original = Storage.prototype[operation];
        Storage.prototype[operation] = function (key, ...args) {
          if (this === localStorage && String(key).startsWith('openhmi-recovery:')) {
            if (window.__recoveryStorageFault === 'denied') throw new DOMException('Storage denied', 'SecurityError');
            if (window.__recoveryStorageFault === 'quota' && operation === 'setItem') throw new DOMException('Storage full', 'QuotaExceededError');
          }
          return original.call(this, key, ...args);
        };
      }
    }, { editor, unreadKey, unreadCopy });
    await page.goto('/');
    const warning = page.getByRole('status', { name: 'Browser recovery status', exact: true });
    await expect(warning).toContainText('Export your local recovery JSON');
    await page.getByRole('button', { name: 'Theme', exact: true }).click();
    await page.getByLabel('Station brand', { exact: true }).fill('Server saved despite storage denial');
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.theme?.station_name).toBe('Server saved despite storage denial');
    await expect(page.getByRole('status', { name: 'Draft status', exact: true })).toContainText('saved');
    await expect(warning).toBeVisible();
    await page.evaluate(() => { window.__recoveryStorageFault = 'quota'; });
    let saves = 0;
    await page.route('**/api/project/draft', async route => { saves++; await route.fulfill({ status: 503, json: { detail: 'Offline fixture' } }); });
    await page.getByLabel('Station brand', { exact: true }).fill('Unsaved recovery candidate');
    await expect(page.getByRole('status', { name: 'Draft status', exact: true })).toContainText('Not saved');
    await expect(warning).toBeVisible();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export local recovery JSON', exact: true }).click();
    const download = await downloadPromise;
    const exported = JSON.parse(await readFile(await download.path(), 'utf8'));
    expect(exported.local.theme.station_name).toBe('Unsaved recovery candidate');
    const beforeRetry = saves;
    await page.evaluate(() => { window.__recoveryStorageFault = false; });
    await page.getByRole('button', { name: 'Retry browser recovery', exact: true }).click();
    await expect(warning).toHaveCount(0);
    const stored = await page.evaluate(unreadKey => ({ unread: localStorage.getItem(unreadKey), copies: Object.keys(localStorage).filter(key => key.startsWith(unreadKey + ':unread:')).map(key => JSON.parse(localStorage.getItem(key))) }), unreadKey);
    expect(stored.unread).toBe(unreadCopy);
    expect(stored.copies).toHaveLength(1);
    expect(stored.copies[0].local.theme.station_name).toBe('Unsaved recovery candidate');
    expect(saves).toBe(beforeRetry);
    await expect(page.getByRole('status', { name: 'Draft status', exact: true })).toContainText('Not saved');
    await page.unroute('**/api/project/draft');
    await page.getByRole('button', { name: 'Save draft', exact: true }).click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.theme?.station_name).toBe('Unsaved recovery candidate');
    expect(errors).toEqual([]); expect(writes).toEqual([]);
  } finally {
    await page.unroute('**/api/project/draft');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
