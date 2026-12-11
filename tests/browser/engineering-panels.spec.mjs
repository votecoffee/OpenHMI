import { test, expect } from '@playwright/test';

test('engineering panels preserve draft metadata and ID validation without applying', async ({ page }) => {
  test.setTimeout(60000);
  page.setDefaultTimeout(5000);
  const original = await (await page.request.get('/api/project')).json();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.goto('/');
    await page.getByRole('button', { name: 'Connections', exact: true }).click();
    const connections = page.getByRole('region', { name: 'Connection settings', exact: true });
    await connections.getByLabel('Connection ID', { exact: true }).fill('1invalid');
    await connections.getByRole('button', { name: 'Add connection', exact: true }).click();
    await expect(connections.getByRole('status')).toContainText('Use an ID starting with a letter');
    await connections.getByLabel('Connection ID', { exact: true }).fill('panel_plc');
    await connections.getByLabel('Connection name', { exact: true }).fill('设备 PLC');
    await connections.getByLabel('PLC route', { exact: true }).fill('offline-only/0');
    await connections.getByRole('button', { name: 'Add connection', exact: true }).click();
    const plc = connections.getByRole('group', { name: '设备 PLC (panel_plc)', exact: true });
    await expect(plc.getByLabel('Enabled', { exact: true })).not.toBeChecked();
    await plc.getByLabel('Timeout seconds', { exact: true }).fill('1.3');
    await plc.getByLabel('Discover program-scoped tags', { exact: true }).uncheck();
    await connections.getByLabel('Connection ID', { exact: true }).fill('panel_plc');
    await connections.getByRole('button', { name: 'Add connection', exact: true }).click();
    await expect(connections.getByRole('status')).toHaveText('That ID/name already exists.');

    await page.getByRole('button', { name: 'Screens', exact: true }).click();
    const screens = page.getByRole('region', { name: 'Screen settings', exact: true });
    await expect(screens.getByLabel('New screen ID', { exact: true })).toHaveValue('');
    await screens.getByLabel('Overview tag update rate (ms)', { exact: true }).fill('333');
    await screens.getByLabel('New screen ID', { exact: true }).fill('panel_popup');
    await screens.getByLabel('New screen title', { exact: true }).fill('设备 details');
    await screens.getByLabel('Popup screen', { exact: true }).check();
    await screens.getByRole('button', { name: 'Add screen', exact: true }).click();
    await screens.getByLabel('panel_popup update rate', { exact: true }).fill('750');

    await page.getByRole('button', { name: 'Faceplates', exact: true }).click();
    const faceplates = page.getByRole('region', { name: 'Faceplate definitions', exact: true });
    await faceplates.getByLabel('Faceplate ID', { exact: true }).fill('panel_unit');
    await faceplates.getByLabel('Faceplate name', { exact: true }).fill('Unit 设备');
    await faceplates.getByLabel('UDT type', { exact: true }).fill('PanelUnitType');
    await faceplates.getByLabel('Member path', { exact: true }).fill('Count');
    await faceplates.getByRole('combobox', { name: 'Member type', exact: true }).selectOption('integer');
    await faceplates.getByRole('button', { name: 'Add member', exact: true }).click();
    await faceplates.getByRole('button', { name: 'Add faceplate definition', exact: true }).click();

    await page.getByRole('button', { name: 'History', exact: true }).click();
    const history = page.getByRole('region', { name: 'Historian settings', exact: true });
    await history.getByLabel('Retention days', { exact: true }).fill('7');
    await history.getByLabel('Maximum history rows', { exact: true }).fill('1000');
    await history.getByLabel('History tag', { exact: true }).fill('TankLevel');
    await history.getByLabel('Sample interval (ms)', { exact: true }).fill('250');
    await history.getByLabel('Deadband', { exact: true }).fill('0');
    await history.getByRole('button', { name: 'Add history tag', exact: true }).click();
    await history.getByRole('combobox', { name: 'TankLevel logging mode', exact: true }).selectOption('change');
    await page.getByRole('button', { name: 'Save draft', exact: true }).click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.historian.tags)
      .toContainEqual(expect.objectContaining({ tag: 'TankLevel', sample_ms: 250, deadband: 0, mode: 'change' }));
    const state = await (await page.request.get('/api/project')).json();
    expect(state.draft.connections.find(item => item.id === 'panel_plc')).toMatchObject({
      name: '设备 PLC', enabled: false, timeout_seconds: 1.3, program_tags: false });
    expect(state.draft.connections.filter(item => item.id === 'panel_plc')).toHaveLength(1);
    expect(state.draft.screens.find(item => item.id === 'panel_popup')).toMatchObject({ title: '设备 details', popup: true, update_ms: 750 });
    expect(state.draft.faceplates.find(item => item.id === 'panel_unit')).toMatchObject({
      name: 'Unit 设备', udt_type: 'PanelUnitType', members: { Count: 'integer' } });
    expect(state.draft.update_ms).toBe(333);
    expect(state.draft.historian).toMatchObject({ retention_days: 7, max_rows: 1000 });
    expect(state.active).toEqual(original.active);
    expect(errors).toEqual([]);
  } finally {
    await page.goto('/runtime');
    const state = await (await page.request.get('/api/project')).json();
    const restored = await page.request.put('/api/project/draft', { data: {
      project: original.draft, expected_revision: state.draft_revision,
    } });
    expect(restored.ok(), await restored.text()).toBe(true);
  }
});
