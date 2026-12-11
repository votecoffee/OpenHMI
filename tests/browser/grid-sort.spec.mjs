import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';
test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('grid sorts static translated names and tags with stable ties and no writes', async ({ page }) => {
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
    await save({ title: 'Sorted grid', tags: [{ name: 'Value', type: 'number', initial: 12.5 }, { name: 'Code', type: 'string', initial: '0012' }, { name: 'Ready', type: 'boolean', initial: false }],
      controls: [{ kind: 'tag_grid', id: 'grid', label: 'Equipment', page_size: 2, search_enabled: true,
        columns: ['name', 'value', 'quality', 'tag'].map(key => ({ key, label: { name: 'Name', value: 'Value', quality: 'Quality', tag: 'Tag' }[key] })),
        rows: [{ id: 'a', label: 'Pump10', tag: 'Value', value_type: 'number' }, { id: 'b', label: 'Pump2', tag: 'Code', value_type: 'string' },
          { id: 'c', label: 'Pump1', tag: 'Ready', value_type: 'boolean' }, { id: 'd', label: 'Pump1', tag: 'Value', value_type: 'number' }] }],
      languages: [{ code: 'zh', flag: 'cn', name: 'Chinese', translations: { 'control.grid.row.a.label': '设备10', 'control.grid.row.b.label': '设备2',
        'control.grid.row.c.label': '设备1', 'control.grid.row.d.label': '设备1' } }], default_language: 'zh' });
    await page.goto('/');
    await page.locator('[data-control="tag_grid"] caption').click();
    await page.getByRole('checkbox', { name: 'Allow name/tag sorting', exact: true }).check();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].sort_enabled).toBe(true);
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    const writes = [], errors = [];
    page.on('request', request => { const path = new URL(request.url()).pathname;
      if (/\/api\/(?:controls\/|actions\/|commands)/.test(path) || path === '/api/project/draft' && request.method() === 'PUT') writes.push(path); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const grid = page.locator('[data-control="tag_grid"]');
    const rows = grid.locator('tbody tr[data-row-id]');
    const ids = async expected => expect.poll(() => rows.evaluateAll(items => items.map(item => item.dataset.rowId))).toEqual(expected);
    const name = grid.getByRole('button', { name: 'Sort by Name', exact: true });
    const tag = grid.getByRole('button', { name: 'Sort by Tag', exact: true });
    await ids(['a', 'b']);
    expect(await grid.locator('thead button').count()).toBe(2);
    await name.focus(); await name.press('Space');
    await ids(['c', 'd']);
    await expect(grid.locator('thead th').first()).toHaveAttribute('aria-sort', 'ascending');
    await grid.getByRole('button', { name: 'Next page', exact: true }).tap(); await ids(['b', 'a']);
    await grid.getByRole('searchbox', { name: 'Search rows', exact: true }).fill('设备1'); await ids(['c', 'd']);
    await grid.getByRole('button', { name: 'Next page', exact: true }).tap(); await ids(['a']);
    await grid.getByRole('button', { name: 'Clear search', exact: true }).tap(); await ids(['c', 'd']);
    await name.tap(); await ids(['a', 'b']);
    await expect(grid.locator('thead th').first()).toHaveAttribute('aria-sort', 'descending');
    await name.tap(); await ids(['a', 'b']);
    await expect(grid.locator('thead th').first()).toHaveAttribute('aria-sort', 'none');
    await tag.tap(); await ids(['b', 'c']);
    await page.route('**/api/tags', async route => {
      const response = await route.fetch(), data = await response.json();
      data.samples.Code = { ...data.samples.Code, quality: 'stale', quality_reason: 'stale' };
      await fulfillProjectRead(route, { response, json: data });
    });
    await expect(grid.locator('[data-row-id="b"] .hmi-quality').first()).toContainText(/STALE/i); await ids(['b', 'c']);
    await page.unroute('**/api/tags');
    await expect(grid.locator('[data-row-id="b"] .tag-grid-value')).toHaveText('0012');
    await tag.tap(); await ids(['a', 'd']);
    const changed = (await (await page.request.get('/api/project')).json()).active;
    const columns = changed.controls[0].columns;
    changed.controls[0].columns = columns.filter(column => column.key !== 'tag');
    await save(changed); await ids(['a', 'b']);
    await expect(tag).toHaveCount(0);
    changed.controls[0].columns = columns; await save(changed);
    await expect(grid.locator('thead th').last()).toHaveAttribute('aria-sort', 'none');
    await tag.tap(); await ids(['b', 'c']);
    changed.controls[0].sort_enabled = false; await save(changed); await ids(['a', 'b']);
    await expect(grid.locator('thead button')).toHaveCount(0);
    changed.controls[0].sort_enabled = true; await save(changed);
    await expect(grid.locator('thead th').last()).toHaveAttribute('aria-sort', 'none');
    changed.controls[0].rows.reverse(); await save(changed); await ids(['d', 'c']);
    await expect(grid.locator('thead th').last()).toHaveAttribute('aria-sort', 'none');
    changed.languages.push({ code: 'en-12', flag: 'us', name: 'Browser-invalid locale' });
    changed.default_language = 'en-12'; await save(changed);
    await name.tap(); await ids(['d', 'c']);
    await expect(grid.locator('thead th').first()).toHaveAttribute('aria-sort', 'ascending');
    expect(writes).toEqual([]); expect(errors).toEqual([]);
  } finally {
    await page.unroute('**/api/tags');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
