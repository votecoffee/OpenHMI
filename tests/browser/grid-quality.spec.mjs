import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';
test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('grid quality review includes rows hidden by search and pages and recovers without writes', async ({ page }) => {
  test.setTimeout(60000);
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const reply = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(reply.ok(), await reply.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await reply.json()).draft_revision } })).ok()).toBe(true);
  }
  try {
    await save({ title: 'Quality fixture', tags: [{ name: 'Value', type: 'number', initial: 0 }, { name: 'Ready', type: 'boolean', initial: false }, { name: 'Code', type: 'string', initial: '0012' }],
      controls: [{ kind: 'tag_grid', id: 'grid', label: 'Equipment', page_size: 1, search_enabled: true,
        rows: [{ id: 'a', label: 'Healthy', tag: 'Value', value_type: 'number' }, { id: 'b', label: 'Sensor', tag: 'Ready', value_type: 'boolean' },
          { id: 'c', label: 'Batch code', tag: 'Code', value_type: 'string' }] }],
      languages: [{ code: 'zh', flag: 'cn', name: 'Chinese', translations: { 'control.grid.row.b.label': '传感器' } }], default_language: 'zh' });
    const writes = [], extraQueries = [], errors = [];
    page.on('request', request => { const path = new URL(request.url()).pathname;
      if (/\/api\/(?:controls\/|actions\/|commands)/.test(path) || path === '/api/project/draft' && request.method() === 'PUT') writes.push(path);
      if (path.startsWith('/api/history') || path.startsWith('/api/diagnostics')) extraQueries.push(path); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const grid = page.locator('[data-control="tag_grid"]');
    await expect(grid.locator('.tag-grid-value')).toHaveText('0.0');
    await expect(grid.locator('.tag-grid-quality')).toHaveCount(0);
    const before = await (await page.request.get('/api/project')).json();
    let mode = 'rows';
    await page.route('**/api/tags', async route => {
      if (mode === 'loss') return route.fulfill({ status: 503, contentType: 'application/json', body: '{"detail":"Synthetic runtime loss"}' });
      const response = await route.fetch(), data = await response.json();
      if (mode === 'rows') {
        data.samples.Ready = { ...data.samples.Ready, quality: 'stale', quality_reason: 'stale' };
        data.values.Code = 17;
      }
      await fulfillProjectRead(route, { response, json: data });
    });
    const summary = grid.getByRole('button', { name: 'Equipment: 2 of 3 rows unavailable', exact: true });
    await expect(summary).toBeVisible();
    await grid.getByRole('searchbox', { name: 'Search rows', exact: true }).fill('Healthy');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(1);
    await expect(grid.locator('.tag-grid-value')).toHaveText('0.0');
    await expect(summary).toBeVisible();
    await summary.focus(); await summary.press('Enter');
    const dialog = page.getByRole('dialog', { name: 'Equipment: row quality', exact: true });
    await expect(dialog.locator('li')).toHaveCount(2);
    await expect(dialog.locator('li').first()).toContainText('传感器');
    await expect(dialog.locator('li').first()).toContainText(/stale/i);
    await expect(dialog.locator('li').last()).toContainText(/Batch code.*bad/i);
    await page.keyboard.press('Escape'); await expect(summary).toBeFocused();
    await summary.tap();
    mode = 'loss';
    await expect(dialog.locator('li')).toHaveCount(3);
    await expect(dialog).toContainText('Healthy');
    mode = 'good';
    await expect(dialog.locator('li')).toHaveCount(0);
    await expect(dialog.getByRole('status')).toHaveText('All grid rows available');
    await page.keyboard.press('Escape');
    await expect(grid.getByRole('button', { name: 'Equipment: All grid rows available', exact: true })).toBeFocused();
    await expect(grid.getByRole('searchbox', { name: 'Search rows', exact: true })).toHaveValue('Healthy');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(1);
    const after = await (await page.request.get('/api/project')).json();
    expect(after.draft_revision).toBe(before.draft_revision); expect(after.active_revision).toBe(before.active_revision);
    mode = 'rows'; await expect(summary).toBeVisible(); await summary.tap();
    await expect(dialog.locator('li')).toHaveCount(2);
    const changed = after.active; changed.controls[0].rows.reverse(); await save(changed);
    await expect(dialog).toHaveCount(0);
    await summary.tap();
    await expect(dialog.locator('li').first()).toContainText('Batch code');
    changed.controls = []; await save(changed);
    await expect(dialog).toHaveCount(0); await expect(grid).toHaveCount(0);
    expect(writes).toEqual([]); expect(extraQueries).toEqual([]); expect(errors).toEqual([]);
  } finally {
    await page.unroute('**/api/tags');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
