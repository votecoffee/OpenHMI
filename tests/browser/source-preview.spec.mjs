import { test, expect } from '@playwright/test';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

test.use({ baseURL: 'http://127.0.0.1:8766' });
const python = fileURLToPath(new URL('../../.venv/Scripts/python.exe', import.meta.url));
const root = fileURLToPath(new URL('../../', import.meta.url));
function sourceRequest(state, project, image = false, secret_tags = []) {
  const result = spawnSync(python, ['-m', 'tests.source_preview_fixture'], { cwd: root,
    input: JSON.stringify({ state, project, image, secret_tags }), encoding: 'utf8', timeout: 30000 });
  expect(result.status, result.stderr).toBe(0);
  return JSON.parse(result.stdout);
}
async function save(page, project, apply = true) {
  const current = await (await page.request.get('/api/project')).json();
  const saved = await page.request.put('/api/project/draft', { data: { project, expected_revision: current.draft_revision } });
  expect(saved.ok(), await saved.text()).toBe(true);
  if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await saved.json()).draft_revision } })).ok()).toBe(true);
}

test('rendered source snapshot keeps last valid view and cannot start control work', async ({ page }) => {
  test.setTimeout(90000);
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  try {
    await save(page, { title: 'Applied baseline', tags: [{ name: 'Dose', type: 'number', writable: true, initial: 12.5 },
      { name: 'CameraToken', type: 'string', initial: 'SYNTHETIC_PRIVATE_PREVIEW_INITIAL' }],
      controls: [{ id: 'value', kind: 'numeric', label: 'Applied value', tag: 'Dose' }] });
    const state = await (await page.request.get('/api/project')).json();
    const candidate = structuredClone(state.draft);
    candidate.title = 'Authored preview';
    candidate.theme = { version: 1, density: 'touch', surface: 'light', text_scale: 1.1, station_name: 'Preview station' };
    candidate.controls = [
      { kind: 'stepper', id: 'entry', label: 'Preview dose', tag: 'Dose', decimals: 2 },
      { kind: 'button', id: 'action', label: 'Never invoke', action: 'toggle_motor' },
      { kind: 'trend', id: 'history', label: 'No history polling', tags: ['Dose'] },
      { kind: 'web_browser', id: 'camera', label: 'No camera navigation', hosts: '192.0.2.99', port: 443 },
      { kind: 'text', id: 'secret_readout', label: 'Destination reference', tag: 'CameraToken' },
      { kind: 'tag_grid', id: 'grid', label: 'Grid preview', rows: [
        { id: 'dose', label: 'Grid dose', tag: 'Dose', value_type: 'number', decimals: 2 },
        { id: 'private', label: 'Private withheld', tag: 'CameraToken', value_type: 'string' },
      ] },
    ];
    const body = sourceRequest(state, candidate, true, ['CameraToken']);
    expect(JSON.stringify(body)).not.toContain('SYNTHETIC_PRIVATE_PREVIEW_INITIAL');
    const errors = [], work = [], leases = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      const url = new URL(request.url());
      if (url.hostname === '192.0.2.99' || /\/api\/(?:controls\/|commands|history|trend-captures|project\/(?:apply|source\/stage))/.test(url.pathname)) work.push(url.pathname);
      if (url.pathname === '/api/subscriptions') leases.push(request.postDataJSON());
    });
    await page.goto('/source-preview');
    await expect(page.getByText(`Draft revision ${state.draft_revision}`, { exact: false })).toBeVisible();
    await page.getByLabel('Prepared source request').setInputFiles({ name: 'preview.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(body)) });
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Validated read-only preview');
    const frame = page.frameLocator('iframe[title="Read-only source screen preview"]');
    await expect(frame.getByText('Authored preview', { exact: true })).toBeVisible();
    await expect(frame.locator('.hmi-screen')).toHaveAttribute('data-hmi-surface', 'light');
    await expect(frame.locator('.hmi-screen')).toHaveCSS('background-color', 'rgb(232, 232, 232)');
    await expect(frame.locator('.station-identity strong')).toHaveText('Preview station');
    await expect(page.getByText('Destination-only initial values:', { exact: false })).toContainText('CameraToken');
    await expect(frame.locator('body')).not.toContainText('SYNTHETIC_PRIVATE_PREVIEW_INITIAL');
    await expect(frame.locator('[data-control="stepper"] .hmi-value')).toHaveText('12.50');
    await expect(frame.locator('[data-control="tag_grid"] [data-row-id="dose"] .tag-grid-value')).toHaveText('12.50');
    await expect(frame.locator('[data-control="tag_grid"] [data-row-id="private"] .tag-grid-value')).toHaveText('—');
    await expect(frame.locator('[data-control="image"] img')).toHaveAttribute('src', /^blob:/);
    await expect(frame.locator('[data-control="button"] button')).toBeDisabled();
    await expect(frame.locator('[data-control="stepper"] button').first()).toBeDisabled();
    expect(await frame.locator('script,iframe,object,embed').count()).toBe(0);
    expect(await page.locator('iframe').getAttribute('sandbox')).toBe('allow-same-origin');
    expect(work).toEqual([]);
    expect(leases.every(lease => lease.screens.length === 0 && !lease.preview_root)).toBe(true);
    const unchanged = await (await page.request.get('/api/project')).json();
    expect(unchanged.draft_revision).toBe(state.draft_revision);
    expect(unchanged.active_revision).toBe(state.active_revision);
    await page.getByLabel('Working request JSON').fill('{ invalid JSON');
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('alert')).toContainText('Showing the last valid preview');
    await expect(frame.getByText('Authored preview', { exact: true })).toBeVisible();
    await page.getByLabel('Working request JSON').fill(JSON.stringify(body));
    const invalidBinding = structuredClone(body); invalidBinding.source.project.tags[0].name = 'MissingDose';
    await page.getByLabel('Working request JSON').fill(JSON.stringify(invalidBinding));
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Showing the last valid rendered preview');
    await expect(frame.getByText('Authored preview', { exact: true })).toBeVisible();
    await page.getByLabel('Working request JSON').fill(JSON.stringify(body));
    await page.route('**/api/project/source/preview', route => route.fulfill({ status: 503, json: { detail: 'Synthetic preview unavailable' } }));
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Synthetic preview unavailable');
    await expect(frame.getByText('Authored preview', { exact: true })).toBeVisible();
    await page.unroute('**/api/project/source/preview');
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Validated read-only preview');
    await page.request.post('/api/security/logout');
    await expect(page.getByText('Sign in with project.edit permission to review source.')).toBeVisible();
    await expect(page.locator('iframe')).toHaveCount(0);
    expect(errors).toEqual([]);
    expect(work).toEqual([]);
  } finally {
    await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
    await save(page, original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(page, original.draft, false);
  }
});

test('canvas UDT preview fences changed bindings and reviews conflicts without replacing the last valid frame', async ({ page }) => {
  test.setTimeout(90000);
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  try {
    await save(page, { title: 'Canvas baseline', tags: [
      { name: 'Dose', type: 'number', writable: true, initial: 12.5 },
      { name: 'Machine', type: 'struct', initial: { Reading: 3.5 }, members: { Reading: 'number' } },
    ], faceplates: [{ id: 'sensor', name: 'Sensor', members: { Reading: 'number' }, controls: [
      { kind: 'numeric', id: 'reading', label: 'UDT reading', tag: '$.Reading' },
    ] }], controls: [{ id: 'value', kind: 'numeric', label: 'Dose', tag: 'Dose' },
      { kind: 'faceplate', id: 'sensor1', label: 'Sensor instance', template: 'sensor', root_tag: 'Machine' }],
      layout: { width: 800, height: 450, boxes: {
        value: { x: 20, y: 20, width: 180, height: 100 }, sensor1: { x: 220, y: 20, width: 250, height: 160 },
      } } });
    const state = await (await page.request.get('/api/project')).json();
    const candidate = structuredClone(state.draft);
    candidate.title = 'Canvas source candidate';
    candidate.tags[0].initial = 99;
    let body = sourceRequest(state, candidate);
    await page.goto('/source-preview');
    await expect(page.getByText(`Draft revision ${state.draft_revision}`, { exact: false })).toBeVisible();
    await page.getByLabel('Working request JSON').fill(JSON.stringify(body));
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Validated read-only preview');
    const frame = page.frameLocator('iframe[title="Read-only source screen preview"]');
    await expect(frame.locator('.hmi-canvas')).toHaveCSS('width', '800px');
    await expect(frame.locator('[data-control="numeric"]').filter({ hasText: 'Dose' })).toContainText('WAITING FOR DATA');
    await expect(frame.locator('[data-control="faceplate"] .hmi-value')).toHaveText('3.5');
    const current = structuredClone(state.draft); current.title = 'Server changed title';
    await save(page, current, false);
    const latest = await (await page.request.get('/api/project')).json();
    body.reconciliation = 'merge'; body.choices = {}; body.expected_revision = latest.draft_revision;
    await page.getByRole('button', { name: 'Refresh project context', exact: true }).click();
    await expect(page.getByText(`Draft revision ${latest.draft_revision}`, { exact: false })).toBeVisible();
    await page.getByLabel('Working request JSON').fill(JSON.stringify(body));
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Source has conflicts');
    await expect(frame.getByText('Canvas source candidate', { exact: true })).toBeVisible();
    await page.getByLabel('Choice /title', { exact: true }).selectOption('local');
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Validated read-only preview');
    const reviewed = await page.getByLabel('Working request JSON').inputValue();
    expect(JSON.parse(reviewed).choices['/title']).toBe('local');
    const download = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download working request', exact: true }).click();
    expect((await download).suggestedFilename()).toBe('openhmi-source-working-request.json');
    await page.route('**/api/project/source/preview', async route => {
      const response = await route.fetch();
      return route.fulfill({ response, headers: { ...response.headers(), 'x-openhmi-project': 'f'.repeat(32) } });
    });
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('identity could not be confirmed');
    await expect(page.locator('iframe')).toHaveCount(0);
    await page.unroute('**/api/project/source/preview');
    const after = await (await page.request.get('/api/project')).json();
    expect(after.draft_revision).toBe(latest.draft_revision);
    expect(after.active_revision).toBe(state.active_revision);
  } finally {
    await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
    await save(page, original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(page, original.draft, false);
  }
});
