import { test, expect } from '@playwright/test';

test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('theme settings retain default rendering, save without Apply, and preserve canvas geometry', async ({ page }) => {
  test.setTimeout(90000);
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const saved = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(saved.ok(), await saved.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await saved.json()).draft_revision } })).ok()).toBe(true);
  }
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  try {
    await save({ title: 'Theme station', languages: [{ code: 'zh', name: '简体中文', flag: 'cn', translations: { 'control.dose.label': '加长的剂量显示和状态说明' } }], default_language: 'zh',
      connections: [{ id: 'offline', name: 'Offline fixture', path: '192.0.2.1', enabled: false }],
      tags: [{ name: 'Dose', type: 'number', initial: 12.5 }, { name: 'BadSense', type: 'number', connection: 'offline', address: 'Missing' }], controls: [
      { kind: 'numeric', id: 'dose', label: 'Long translated 剂量 readout', tag: 'Dose' },
      { kind: 'button', id: 'action', label: 'Protected action', action: 'toggle_motor', security_groups: ['Administrators'] },
      { kind: 'numeric', id: 'bad', label: 'Unavailable binding', tag: 'BadSense' },
    ] });
    await page.goto('/runtime');
    const screen = page.locator('.hmi-screen');
    await expect(screen).toHaveAttribute('data-hmi-density', 'standard');
    await expect(screen).toHaveCSS('background-color', 'rgb(221, 221, 221)');
    await expect(screen.getByText('加长的剂量显示和状态说明', { exact: true })).toBeVisible();
    await expect(screen.locator('.hmi-value').first()).toHaveCSS('font-size', '24.83px');
    const semantic = await screen.locator('.hmi-action').evaluate(node => ({ color: getComputedStyle(node).color, background: getComputedStyle(node).backgroundColor }));
    const quality = screen.locator('[data-control="numeric"]').filter({ hasText: 'Unavailable binding' }).locator('.hmi-quality').first();
    await expect(quality).toBeVisible();
    const qualityBefore = await quality.evaluate(node => ({ color: getComputedStyle(node).color, background: getComputedStyle(node).backgroundColor, text: node.textContent }));
    const alarmColor = await screen.evaluate(node => getComputedStyle(node).getPropertyValue('--hmi-p1'));
    await page.goto('/');
    await page.getByRole('button', { name: 'Theme', exact: true }).click();
    await page.getByRole('combobox', { name: 'Layout density', exact: true }).selectOption('touch', { timeout: 5000 });
    await page.getByRole('combobox', { name: 'Neutral surfaces', exact: true }).selectOption('light');
    await page.getByLabel('Text scale', { exact: true }).fill('1.25');
    await page.getByLabel('Station brand', { exact: true }).fill('Line 剂量');
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.theme?.station_name).toBe('Line 剂量');
    const staged = await (await page.request.get('/api/project')).json();
    expect(staged.active.theme).toBeUndefined();
    expect(staged.draft.controls[0].tag).toBe('Dose');
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    await page.goto('/runtime');
    await expect(screen).toHaveAttribute('data-hmi-density', 'touch');
    await expect(screen).toHaveAttribute('data-hmi-surface', 'light');
    await expect(screen).toHaveCSS('background-color', 'rgb(232, 232, 232)');
    await expect(screen.locator('.station-identity strong')).toHaveText('Line 剂量');
    await expect(screen.locator('.hmi-action')).toHaveCSS('min-height', '56px');
    await expect(screen.locator('.hmi-value').first()).toHaveCSS('font-size', '31.0375px');
    expect(await screen.locator('.hmi-action').evaluate(node => ({ color: getComputedStyle(node).color, background: getComputedStyle(node).backgroundColor }))).toEqual(semantic);
    expect(await quality.evaluate(node => ({ color: getComputedStyle(node).color, background: getComputedStyle(node).backgroundColor, text: node.textContent }))).toEqual(qualityBefore);
    expect(await screen.evaluate(node => getComputedStyle(node).getPropertyValue('--hmi-p1'))).toBe(alarmColor);
    const project = (await (await page.request.get('/api/project')).json()).draft;
    project.theme.density = 'dense';
    project.layout = { width: 800, height: 450, boxes: { dose: { x: 80, y: 50, width: 180, height: 100, z: 1 }, action: { x: 80, y: 170, width: 180, height: 75, z: 2 }, bad: { x: 300, y: 50, width: 180, height: 100, z: 3 } } };
    await save(project);
    await page.reload();
    await expect(screen).toHaveAttribute('data-hmi-density', 'dense');
    await expect(page.locator('.hmi-canvas')).toHaveCSS('width', '800px');
    await expect(page.locator('.hmi-canvas')).toHaveCSS('background-color', 'rgb(232, 232, 232)');
    const object = page.locator('.canvas-object').filter({ has: page.locator('[data-control="numeric"]').filter({ hasText: '加长的剂量显示和状态说明' }) });
    await expect(object).toHaveCSS('left', '80px');
    await expect(object).toHaveCSS('width', '180px');
    await expect(object.locator('.hmi-value')).toHaveCSS('font-size', '23.75px');
    await page.request.post('/api/security/logout');
    await expect(screen.locator('.hmi-action')).toBeDisabled();
    await expect(screen.getByRole('button', { name: 'Locked: Protected action', exact: true })).toBeVisible();
    const stored = await (await page.request.get('/api/project')).json();
    let presentation = { version: 1, density: 'dense', surface: 'unknown', station_name: 'Fallback station' };
    await page.route(/\/api\/project$/, async route => {
      const response = await route.fetch(), data = await response.json();
      data.active.theme = presentation;
      await route.fulfill({ response, json: data });
    });
    await page.reload();
    await expect(screen).toHaveAttribute('data-hmi-density', 'dense');
    await expect(screen).toHaveAttribute('data-hmi-surface', 'standard');
    await expect(screen.locator('.station-identity strong')).toHaveText('Fallback station');
    await expect(screen.getByText('加长的剂量显示和状态说明', { exact: true })).toBeVisible();
    presentation = { version: 99, surface: 'light', station_name: 'Unsupported pack' };
    await page.reload();
    await expect(screen).toHaveAttribute('data-hmi-density', 'standard');
    await expect(screen).toHaveAttribute('data-hmi-surface', 'standard');
    await expect(screen.locator('.station-identity strong')).toHaveText('OpenHMI');
    await page.unroute(/\/api\/project$/);
    const afterFallback = await (await page.request.get('/api/project')).json();
    expect(afterFallback.draft_revision).toBe(stored.draft_revision);
    expect(afterFallback.active_revision).toBe(stored.active_revision);
    expect(afterFallback.active.theme).toEqual(stored.active.theme);
    expect(errors).toEqual([]);
  } finally {
    await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
