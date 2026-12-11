import { test, expect } from '@playwright/test';
test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('canvas tabs preserve identity, use manual keyboard activation and unmount hidden widgets', async ({ page }) => {
  test.setTimeout(90000);
  await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  const original = await (await page.request.get('/api/project')).json();
  async function save(project, apply = true) {
    const state = await (await page.request.get('/api/project')).json();
    const reply = await page.request.put('/api/project/draft', { data: { project, expected_revision: state.draft_revision } });
    expect(reply.ok(), await reply.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: { expected_revision: (await reply.json()).draft_revision } })).ok()).toBe(true);
  }
  try {
    await save({ title: 'Tab fixture', tags: [{ name: 'Dose', type: 'number', initial: 12.5, writable: true }, { name: 'Code', type: 'string', initial: '0012' }],
      controls: [{ kind: 'stepper', id: 'dose', label: 'Dose', tag: 'Dose', step: 0.1 },
        { kind: 'tag_grid', id: 'grid', label: 'Tag table', page_size: 1, search_enabled: true, sort_enabled: true, rows: [{ id: 'code', label: 'Code', tag: 'Code', value_type: 'string' }, { id: 'dose', label: 'Dose', tag: 'Dose', value_type: 'number' }] },
        { kind: 'trend', id: 'trend', label: 'History', tags: ['Dose'] }],
      layout: { width: 1024, height: 640, boxes: { dose: { x: 10, y: 10, width: 250, height: 200 }, grid: { x: 280, y: 10, width: 260, height: 220 }, trend: { x: 10, y: 250, width: 480, height: 300 } },
        containers: { tabs: { x: 10, y: 10, width: 650, height: 600, mode: 'tabs', members: ['dose', 'grid', 'trend'], panels: [
          { id: 'edit', label: 'Edit', members: ['dose'] }, { id: 'history', label: 'History', members: ['grid', 'trend'] },
        ] } } }, languages: [{ code: 'zh', name: 'Chinese', flag: 'cn', translations: { 'control.tabs.panel.history': '历史数据' } }], default_language: 'zh' });
    await page.goto('/');
    await page.getByRole('button', { name: 'Select and move Tabs container', exact: true }).click();
    await page.getByRole('button', { name: 'Add panel', exact: true }).click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.layout.containers.tabs.panels.length).toBe(3);
    await page.getByRole('button', { name: 'Remove panel', exact: true }).last().click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.layout.containers.tabs.panels.length).toBe(2);
    await page.getByRole('button', { name: 'Duplicate selection', exact: true }).click();
    await expect.poll(async () => Object.keys((await (await page.request.get('/api/project')).json()).draft.layout.containers).length).toBe(2);
    const duplicated = (await (await page.request.get('/api/project')).json()).draft.layout.containers;
    const copy = Object.entries(duplicated).find(([id]) => id !== 'tabs')[1];
    expect(copy.panels.flatMap(panel => panel.members).sort()).toEqual([...copy.members].sort());
    expect(copy.members.some(member => ['dose', 'grid', 'trend'].includes(member))).toBe(false);
    await page.getByRole('button', { name: 'Undo', exact: true }).click();
    await expect.poll(async () => Object.keys((await (await page.request.get('/api/project')).json()).draft.layout.containers).length).toBe(1);
    await page.getByRole('button', { name: 'Unpack container', exact: true }).click();
    await page.getByRole('button', { name: 'Select and move Dose', exact: true }).click();
    await page.getByRole('button', { name: 'Select and move Tag table', exact: true }).click({ modifiers: ['Shift'] });
    await page.getByRole('button', { name: 'Pack into tabs', exact: true }).click();
    await expect.poll(async () => Object.keys((await (await page.request.get('/api/project')).json()).draft.layout.containers).some(id => id !== 'tabs')).toBe(true);
    const packed = Object.values((await (await page.request.get('/api/project')).json()).draft.layout.containers)[0];
    expect([...packed.members].sort()).toEqual(['dose', 'grid']);
    expect(packed.panels[1].members).toEqual([]);
    await page.getByRole('button', { name: 'Undo', exact: true }).click();
    await page.getByRole('button', { name: 'Undo', exact: true }).click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.layout.containers.tabs?.members.length).toBe(3);
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    const requests = [], commands = [], errors = [];
    page.on('request', request => { const path = new URL(request.url()).pathname; if (path === '/api/history') requests.push(path); if (/\/api\/(?:controls\/|actions\/|commands)/.test(path)) commands.push(path); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const edit = page.getByRole('tab', { name: 'Edit', exact: true }), history = page.getByRole('tab', { name: '历史数据', exact: true });
    await expect(edit).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('[data-control="stepper"] .hmi-value')).toHaveText('12.5');
    await expect(page.locator('[data-control="tag_grid"]')).toHaveCount(0);
    expect(requests).toEqual([]);
    await page.getByRole('button', { name: 'Increase Dose', exact: true }).tap();
    await expect(page.getByRole('button', { name: 'Write value', exact: true })).toBeEnabled();
    await edit.focus(); await edit.press('ArrowRight');
    await expect(history).toBeFocused(); await expect(edit).toHaveAttribute('aria-selected', 'true');
    await history.press('Home'); await expect(edit).toBeFocused();
    await edit.press('End'); await expect(history).toBeFocused();
    await history.press('Enter');
    await expect(history).toHaveAttribute('aria-selected', 'true');
    await expect(page.getByRole('tabpanel')).toHaveCount(1);
    await expect(page.locator('[data-control="stepper"]')).toHaveCount(0);
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await expect.poll(() => requests.length).toBeGreaterThan(0);
    await page.getByRole('button', { name: 'Next page', exact: true }).tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('12.5');
    await edit.tap();
    await expect(page.getByRole('button', { name: 'Write value', exact: true })).toBeDisabled();
    await history.tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('12.5');
    await page.getByRole('searchbox', { name: 'Search rows', exact: true }).fill('Code');
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await edit.tap();
    await history.tap();
    await expect(page.getByRole('searchbox', { name: 'Search rows', exact: true })).toHaveValue('');
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await page.getByRole('button', { name: 'Sort by Name', exact: true }).tap();
    await page.getByRole('button', { name: 'Sort by Name', exact: true }).tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('12.5');
    await edit.tap();
    await history.tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await expect(page.locator('[data-control="tag_grid"] thead th').first()).toHaveAttribute('aria-sort', 'none');
    const changed = (await (await page.request.get('/api/project')).json()).draft;
    changed.controls.find(control => control.id === 'grid').page_size = 2;
    await save(changed);
    await expect(page.locator('.tag-grid-value')).toHaveCount(2);
    await expect(page.locator('[data-control="tag_grid"] nav')).toContainText('Page 1 of 1');
    changed.controls.find(control => control.id === 'grid').page_size = 1;
    await save(changed);
    await expect(page.locator('.tag-grid-value')).toHaveCount(1);
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await page.getByRole('button', { name: 'Next page', exact: true }).tap();
    changed.screens = [{ id: 'other', title: 'Other tab station', controls: structuredClone(changed.controls), layout: structuredClone(changed.layout) }];
    await save(changed);
    await expect(page.locator('.tag-grid-value')).toHaveText('12.5');
    await page.getByRole('navigation', { name: 'HMI screens' }).getByRole('button', { name: 'Other tab station', exact: true }).click();
    await expect(edit).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('[data-control="tag_grid"]')).toHaveCount(0);
    await page.getByRole('tab', { name: 'History', exact: true }).tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    await page.getByRole('navigation', { name: 'HMI screens' }).getByRole('button', { name: 'Tab fixture', exact: true }).click();
    await expect(edit).toHaveAttribute('aria-selected', 'true');
    await page.reload();
    await expect(edit).toHaveAttribute('aria-selected', 'true');
    await history.tap();
    await expect(page.locator('.tag-grid-value')).toHaveText('0012');
    expect((await (await page.request.get('/api/tags')).json()).values.Dose).toBe(12.5);
    expect(commands).toEqual([]); expect(errors).toEqual([]);
  } finally {
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
