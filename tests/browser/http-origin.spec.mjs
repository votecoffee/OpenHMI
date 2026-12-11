import { test, expect } from '@playwright/test';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

test.use({ baseURL: 'http://openhmi.test:8765', launchOptions: { args: ['--host-resolver-rules=MAP openhmi.test 127.0.0.1', '--no-proxy-server'] } });
const api = 'http://127.0.0.1:8765';

test('non-local HTTP origin opens runtime and editor without secure-context UUID support', async ({ page }) => {
  const original = await (await page.request.get(api + '/api/project')).json();
  async function save(project, apply = true) {
    const state = await (await page.request.get(api + '/api/project')).json();
    const response = await page.request.put(api + '/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(response.ok(), await response.text()).toBe(true);
    if (apply) expect((await page.request.post(api + '/api/project/apply', { data: { expected_revision: (await response.json()).draft_revision } })).ok()).toBe(true);
  }
  const errors = [], leases = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (new URL(request.url()).pathname === '/api/subscriptions') leases.push(request.postDataJSON()); });
  try {
    await save({ title: 'HTTP origin fixture', tags: [{ name: 'Dose', type: 'number', initial: 12.5 }],
      controls: [{ kind: 'numeric', id: 'dose', label: 'Dose', tag: 'Dose' }] });
    await page.goto('/runtime');
    expect(await page.evaluate(() => ({ secure: isSecureContext, uuid: typeof crypto.randomUUID, random: typeof crypto.getRandomValues })))
      .toEqual({ secure: false, uuid: 'undefined', random: 'function' });
    await expect(page.locator('.hmi-screen')).toBeVisible();
    await expect(page.locator('.hmi-value')).toHaveText('12.5');
    await expect.poll(() => leases.length).toBeGreaterThan(0);
    const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
    expect(leases.every(lease => uuid.test(lease.client))).toBe(true);
    expect(new Set(leases.map(lease => lease.client)).size).toBe(1);
    await page.goto('/');
    await page.getByRole('button', { name: 'Enable freeform layout', exact: true }).click();
    await page.getByRole('button', { name: 'Add rectangle', exact: true }).click();
    await expect.poll(async () => Object.keys((await (await page.request.get(api + '/api/project')).json()).draft.layout?.decorations ?? {}).length).toBe(1);
    const identities = await page.evaluate(() => ({ editor: sessionStorage.getItem('openhmi-editor-id'), station: sessionStorage.getItem('openhmi.station') }));
    expect(identities.editor).toMatch(uuid); expect(identities.station).toMatch(uuid);
    await page.reload();
    await expect(page.getByRole('button', { name: 'Add rectangle', exact: true })).toBeVisible();
    expect(await page.evaluate(() => ({ editor: sessionStorage.getItem('openhmi-editor-id'), station: sessionStorage.getItem('openhmi.station') }))).toEqual(identities);
    const state = await (await page.request.get(api + '/api/project')).json();
    const project = { ...state.draft, layout: null };
    const prepared = spawnSync(fileURLToPath(new URL('../../.venv/Scripts/python.exe', import.meta.url)), ['-m', 'tests.source_preview_fixture'], {
      cwd: fileURLToPath(new URL('../../', import.meta.url)), encoding: 'utf8', timeout: 30000, input: JSON.stringify({ state, project, image: true }),
    });
    expect(prepared.status, prepared.stderr).toBe(0);
    await page.goto('/source-preview');
    await expect(page.getByRole('button', { name: 'Refresh project context', exact: true })).toBeEnabled();
    await page.getByLabel('Working request JSON').fill(prepared.stdout);
    await page.getByRole('button', { name: 'Validate and preview', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Source preview status' })).toContainText('Image verification requires HTTPS or localhost');
    await expect(page.locator('iframe')).toHaveCount(0);
    const after = await (await page.request.get(api + '/api/project')).json();
    expect(after.draft_revision).toBe(state.draft_revision); expect(after.active_revision).toBe(state.active_revision);
    expect(errors).toEqual([]);
  } finally {
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
