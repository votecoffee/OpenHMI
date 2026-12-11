import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';
test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('grid CSV exports matching cached rows with quality and recovers from preparation failure', async ({ page }) => {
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
    await save({ title: 'CSV fixture', tags: [{ name: 'Value', type: 'number', initial: 0 }, { name: 'Ready', type: 'boolean', initial: false },
      { name: 'SecretCode', type: 'string', initial: '0012' }, { name: 'Formula', type: 'string', initial: '=2+2' }],
      controls: [{ kind: 'tag_grid', id: 'grid', label: 'Equipment', page_size: 1, search_enabled: true, sort_enabled: true,
        columns: [{ key: 'value', label: 'Reading' }, { key: 'name', label: 'Name' }, { key: 'quality', label: 'Quality' }, { key: 'unit', label: 'Units' }],
        rows: [{ id: 'n', label: 'Pump 10', tag: 'Value', value_type: 'number', decimals: 2, unit: 'bar' },
          { id: 'f', label: 'Pump 2', tag: 'Ready', value_type: 'boolean' },
          { id: 't', label: 'Pump 1', tag: 'SecretCode', value_type: 'string' },
          { id: 'x', label: 'Pump 3', tag: 'Formula', value_type: 'string' },
          { id: 'q', label: 'Other', tag: 'Value', value_type: 'number' }] }] });
    await page.goto('/');
    await page.locator('[data-control="tag_grid"] caption').click();
    await page.getByRole('checkbox', { name: 'Allow snapshot CSV export', exact: true }).check();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].export_enabled).toBe(true);
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    const writes = [], remoteExports = [], errors = [];
    page.on('request', request => { const path = new URL(request.url()).pathname;
      if (/\/api\/(?:controls\/|actions\/|commands)/.test(path) || path === '/api/project/draft' && request.method() === 'PUT') writes.push(path);
      if (path.startsWith('/api/history') || path.endsWith('.csv')) remoteExports.push(path); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const grid = page.locator('[data-control="tag_grid"]');
    const button = grid.getByRole('button', { name: 'Export matching rows CSV', exact: true });
    const search = grid.getByRole('searchbox', { name: 'Search rows', exact: true });
    await expect(grid.locator('[data-row-id="n"] .tag-grid-value')).toHaveText('0.00');
    await search.fill('Pump');
    await grid.getByRole('button', { name: 'Sort by Name', exact: true }).tap();
    await expect(grid.locator('[data-row-id="t"] .tag-grid-value')).toHaveText('0012');
    await page.route('**/api/tags', async route => {
      const response = await route.fetch(), data = await response.json();
      data.samples.Value = { ...data.samples.Value, quality: 'stale', quality_reason: 'stale' };
      await fulfillProjectRead(route, { response, json: data });
    });
    // Move to the last page to observe stale quality before downloading ALL matches.
    for (let i = 0; i < 3; i++) await grid.getByRole('button', { name: 'Next page', exact: true }).tap();
    await expect(grid.locator('[data-row-id="n"] .hmi-quality').first()).toContainText(/STALE/i);
    async function downloadCsv() {
      const pending = page.waitForEvent('download'); await button.tap();
      const download = await pending; expect(download.suggestedFilename()).toBe('openhmi-grid-grid.csv');
      const stream = await download.createReadStream(); const chunks = [];
      for await (const chunk of stream) chunks.push(chunk);
      return Buffer.concat(chunks).toString('utf8').replace(/^\uFEFF/, '');
    }
    const csv = await downloadCsv(), lines = csv.trimEnd().split('\r\n');
    expect(lines).toHaveLength(5);
    expect(lines[0]).toBe('"Reading","Name","Quality","Units","Sample time (UTC)","Export time (UTC)","Value truncated"');
    expect(lines[1]).toContain('"0012","Pump 1","Good"');
    expect(lines[2]).toContain('"OFF","Pump 2","Good"');
    expect(lines[3]).toContain('"\'=2+2","Pump 3","Good"');
    expect(lines[4]).toContain('"","Pump 10","'); expect(lines[4]).toMatch(/stale/i);
    expect(csv).not.toContain('SecretCode'); expect(csv).not.toContain('Other');
    expect(lines[1]).toMatch(/"\d{4}-\d\d-\d\dT[^\"]+Z","\d{4}-\d\d-\d\dT[^\"]+Z","false"$/);
    await page.evaluate(() => { window.savedGridObjectUrl = URL.createObjectURL; URL.createObjectURL = () => { throw new Error('Synthetic CSV unavailable'); }; });
    await button.tap(); await expect(grid.getByText('CSV could not be prepared. Try again.', { exact: true })).toBeVisible();
    await page.evaluate(() => { URL.createObjectURL = window.savedGridObjectUrl; delete window.savedGridObjectUrl; });
    await page.unroute('**/api/tags');
    await expect(grid.locator('[data-row-id="n"] .tag-grid-value')).toHaveText('0.00');
    const recovered = await downloadCsv(); expect(recovered).toContain('"0.00","Pump 10","Good","bar"');
    await expect(grid.getByText('CSV prepared: 4 matching rows', { exact: true })).toBeVisible();
    await search.fill('nothing matches'); await expect(button).toBeDisabled();
    await expect(grid.getByText('CSV prepared: 4 matching rows', { exact: true })).toHaveCount(0);
    expect(writes).toEqual([]); expect(remoteExports).toEqual([]); expect(errors).toEqual([]);
  } finally {
    await page.unroute('**/api/tags');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
