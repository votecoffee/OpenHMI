import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';
test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('typed tag grid pages cached values and isolates a stale row without writes', async ({ page }) => {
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
    await save({ title: 'Grid fixture', tags: [{ name: 'Value', type: 'number', initial: 12.5 }, { name: 'Ready', type: 'boolean', initial: false }, { name: 'Code', type: 'string', initial: '0012' }],
      controls: [{ kind: 'tag_grid', id: 'grid', label: 'Live tags', page_size: 2, rows: [
        { id: 'value', label: 'Pressure', tag: 'Value', value_type: 'number', decimals: 2, unit: 'bar' },
        { id: 'ready', label: 'Ready', tag: 'Ready', value_type: 'boolean' },
        { id: 'code', label: 'Code', tag: 'Code', value_type: 'string' },
      ] }], languages: [{ code: 'zh', flag: 'cn', name: 'Chinese', translations: { 'control.grid.row.value.label': '压力' } }], default_language: 'zh' });
    await page.goto('/');
    await expect(page.getByRole('button', { name: 'Tag data grid', exact: true })).toBeVisible();
    await page.locator('[data-control="tag_grid"] caption').click();
    await page.getByRole('checkbox', { name: 'Allow row search', exact: true }).check();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].search_enabled).toBe(true);
    await page.getByRole('checkbox', { name: 'Show Units column', exact: true }).check();
    await page.getByRole('checkbox', { name: 'Show Tag column', exact: true }).check();
    await page.getByRole('button', { name: 'Move column down', exact: true }).first().click();
    await page.getByRole('textbox', { name: 'Column label', exact: true }).first().fill('Reading');
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].columns?.[0]?.label).toBe('Reading');
    await page.getByRole('button', { name: 'Add row', exact: true }).click();
    await page.getByRole('combobox', { name: 'Row tag', exact: true }).last().selectOption('Code');
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].rows.at(-1).value_type).toBe('string');
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    const commands = [], errors = [], saves = [], subscriptions = [];
    page.on('request', request => { if (/\/api\/(?:controls\/|actions\/|commands)/.test(new URL(request.url()).pathname)) commands.push(request.url()); });
    page.on('request', request => {
      const path = new URL(request.url()).pathname;
      if (path === '/api/subscriptions') subscriptions.push(request.postDataJSON());
      if (path === '/api/project/draft' && request.method() === 'PUT') saves.push(path);
    });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const grid = page.locator('[data-control="tag_grid"]');
    await expect(grid.locator('thead th')).toHaveText(['Reading', 'Name', 'Quality', 'Units', 'Tag']);
    await expect(grid.locator('tbody tr')).toHaveCount(2);
    await expect(grid.locator('[data-row-id="value"]')).toContainText('压力');
    await expect(grid.locator('[data-row-id="value"] .tag-grid-value')).toHaveText('12.50');
    await expect(grid.locator('[data-row-id="value"] [data-column="value"]')).not.toContainText('bar');
    await expect(grid.locator('[data-row-id="value"] [data-column="unit"]')).toHaveText('bar');
    await expect(grid.locator('[data-row-id="value"] [data-column="tag"]')).toHaveText('Value');
    await expect(grid.locator('[data-row-id="ready"] .tag-grid-value')).toHaveText('OFF');
    await expect.poll(() => subscriptions.length).toBeGreaterThan(0);
    await grid.getByRole('button', { name: 'Next page', exact: true }).tap();
    await expect(grid.locator('[data-row-id="code"] .tag-grid-value')).toHaveText('0012');
    const beforeSearch = await (await page.request.get('/api/project')).json();
    const search = grid.getByRole('searchbox', { name: 'Search rows', exact: true });
    await search.fill('压力');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(1);
    await expect(grid.locator('[data-row-id="value"] .tag-grid-value')).toHaveText('12.50');
    await expect(grid.getByRole('status')).toHaveText('1 of 4 rows');
    await expect(grid.getByRole('button', { name: 'Previous page', exact: true })).toBeDisabled();
    await search.fill('ＣＯＤＥ');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(2);
    await expect(grid.locator('[data-row-id="code"] .tag-grid-value')).toHaveText('0012');
    await search.fill('not configured');
    await expect(grid.locator('tbody')).toHaveText('No matching rows');
    await expect(grid.getByRole('button', { name: 'Next page', exact: true })).toBeDisabled();
    await grid.getByRole('button', { name: 'Clear search', exact: true }).tap();
    await expect(search).toHaveValue('');
    await expect(grid.locator('[data-row-id="value"]')).toBeVisible();
    const afterSearch = await (await page.request.get('/api/project')).json();
    expect(afterSearch.draft_revision).toBe(beforeSearch.draft_revision);
    expect(afterSearch.active_revision).toBe(beforeSearch.active_revision);
    await grid.getByRole('button', { name: 'Next page', exact: true }).tap();
    await grid.getByRole('button', { name: 'Previous page', exact: true }).tap();
    await page.route('**/api/tags', async route => {
      const response = await route.fetch(), data = await response.json();
      data.samples.Value = { ...data.samples.Value, quality: 'stale', quality_reason: 'stale' };
      await fulfillProjectRead(route, { response, json: data });
    });
    await expect(grid.locator('[data-row-id="value"] .tag-grid-value')).toHaveText('—');
    await expect(grid.locator('[data-row-id="value"] .hmi-quality').first()).toContainText(/STALE/i);
    await search.fill('pressure');
    await expect(grid.locator('[data-row-id="value"] .hmi-quality').first()).toContainText(/STALE/i);
    await grid.getByRole('button', { name: 'Clear search', exact: true }).tap();
    await expect(grid.locator('[data-row-id="ready"] .tag-grid-value')).toHaveText('OFF');
    await page.unroute('**/api/tags');
    await expect(grid.locator('[data-row-id="value"] .tag-grid-value')).toHaveText('12.50');
    await search.fill('Ready');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(1);
    const changed = (await (await page.request.get('/api/project')).json()).active;
    changed.controls[0].rows.reverse();
    await save(changed);
    await expect(search).toHaveValue('');
    await expect(grid.locator('tbody tr[data-row-id]')).toHaveCount(2);
    await search.fill('Code');
    changed.controls[0].search_enabled = false;
    await save(changed);
    await expect(search).toHaveCount(0);
    changed.controls[0].search_enabled = true;
    await save(changed);
    await expect(search).toHaveValue('');
    expect(commands).toEqual([]); expect(errors).toEqual([]); expect(saves).toEqual([]);
    expect(subscriptions.every(body => JSON.stringify(body.screens) === JSON.stringify(['overview']))).toBe(true);
  } finally {
    await page.unroute('**/api/tags');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
