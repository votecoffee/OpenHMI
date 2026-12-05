import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';

test.use({ baseURL: 'http://127.0.0.1:8766' });

test('security administration rejects foreign or malformed reads and keeps drafts without replaying changes', async ({ page }) => {
  const login = await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  expect(login.ok()).toBe(true);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  let mode = 'foreign', changes = 0;
  await page.route('**/api/security', async route => {
    if (route.request().method() !== 'GET') { changes += 1; return route.continue(); }
    if (mode === 'same') return route.continue();
    if (mode === 'denied') return route.fulfill({ status: 403, body: 'Forbidden', contentType: 'text/plain' });
    const response = await route.fetch();
    const data = await response.json();
    if (mode === 'malformed') return fulfillProjectRead(route, { json: { ...data, users: [null] } });
    return route.fulfill({ headers: mode === 'missing' ? {} : { 'X-OpenHMI-Project': 'f'.repeat(32) },
      json: { ...data, users: [...data.users, { name: 'FOREIGN USER', groups: [], enabled: true }] } });
  });
  await page.goto('/security');
  await expect(page.getByRole('alert')).toContainText('A different project is open');
  await expect(page.getByRole('button', { name: 'Save HMI group', exact: true })).toHaveCount(0);
  mode = 'same';
  await page.getByRole('button', { name: 'Retry security', exact: true }).click();
  const group = page.getByLabel('HMI group name', { exact: true });
  const user = page.getByLabel('Local user name', { exact: true });
  const reason = page.locator('.security-admin').getByRole('textbox', { name: /^Security change reason/ });
  const save = page.getByRole('button', { name: 'Save HMI group', exact: true });
  await group.fill('RetainedGroupDraft');
  await user.fill('RetainedUserDraft');
  await reason.fill('Retained security edit reason');
  for (const failure of ['foreign', 'missing', 'malformed']) {
    mode = failure;
    await page.getByRole('button', { name: 'Refresh security', exact: true }).click();
    await expect(page.getByRole('alert')).toContainText('Security administration unavailable');
    await expect(save).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Save local user', exact: true })).toBeDisabled();
    await expect(group).toHaveValue('RetainedGroupDraft');
    await expect(user).toHaveValue('RetainedUserDraft');
    await expect(reason).toHaveValue('Retained security edit reason');
    await expect(page.locator('body')).not.toContainText('FOREIGN USER');
    mode = 'same';
    await page.getByRole('button', { name: 'Refresh security', exact: true }).click();
    await expect(page.getByRole('alert')).toHaveCount(0);
    await expect(save).toBeEnabled();
  }
  mode = 'denied';
  await page.getByRole('button', { name: 'Refresh security', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('HTTP 403');
  await expect(save).toHaveCount(0);
  mode = 'same';
  await page.getByRole('button', { name: 'Retry security', exact: true }).click();
  await expect(group).toHaveValue('RetainedGroupDraft');
  await expect(user).toHaveValue('RetainedUserDraft');
  await expect(reason).toHaveValue('Retained security edit reason');
  await expect(save).toBeEnabled();
  expect(changes).toBe(0);
  expect(errors).toEqual([]);
});
test('malformed identity status preserves the last confirmed sign-in and recovers', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const signedOut = await (await page.request.get('/api/security/session')).json();
  let malformed = true;
  let status = {};
  let holdPoll = false;
  let confirmed;
  let markHeld, releaseHeld;
  const pollHeld = new Promise(resolve => { markHeld = resolve; });
  const heldReply = new Promise(resolve => { releaseHeld = resolve; });
  const sessionEndpoint = '**/api/security/session';
  await page.route(sessionEndpoint, async route => {
    if (holdPoll) {
      holdPoll = false;
      markHeld();
      await heldReply;
      return fulfillProjectRead(route, { json: confirmed });
    }
    return malformed ? fulfillProjectRead(route, { json: status }) : route.continue();
  });
  await page.goto('/runtime');
  const bar = page.locator('.security-bar');
  const action = page.getByRole('button', { name: 'Toggle simulated motor', exact: true });
  const warning = page.getByText('HMI identity status unavailable.', { exact: false });
  await expect(warning).toBeVisible();
  await expect(action).toBeDisabled();
  await expect(bar).toContainText('Login status unavailable');

  malformed = false;
  await expect(warning).toBeHidden();
  const response = await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  expect(response.ok()).toBe(true);
  await expect(bar).toContainText('Signed in: admin');
  await expect(action).toBeEnabled();
  confirmed = await (await page.request.get('/api/security/session')).json();
  status = { ...confirmed, user: { ...confirmed.user, permissions: {} } };
  malformed = true;
  await expect(warning).toBeVisible();
  await expect(bar).toContainText('Signed in: admin');
  const { values } = await (await page.request.get('/api/tags')).json();
  await expect(page.locator('[data-control="numeric"]')).toContainText(values.TankLevel.toFixed(1));

  holdPoll = true;
  try {
    await pollHeld;
    const refresh = page.waitForResponse(sessionEndpoint);
    await bar.getByRole('button', { name: 'Sign out of HMI' }).click();
    await refresh;
    await expect(bar).toContainText('Login status unavailable');
    await expect(action).toBeDisabled();
    expect((await (await page.request.get('/api/security/session')).json()).user).toBeNull();
    // Finish the pre-logout poll and wait for its successor before checking the UI.
    const nextPoll = page.waitForRequest(sessionEndpoint);
    releaseHeld();
    await nextPoll;
    await expect(bar).toContainText('Login status unavailable');
    await expect(action).toBeDisabled();
  } finally {
    releaseHeld();
  }
  status = signedOut;
  await expect(bar).toContainText('Signed out');
  await expect(warning).toBeHidden();
  await expect(action).toBeDisabled();
  expect(errors).toEqual([]);
});

test('HMI groups administer and enforce button and numeric input access', async ({ page }) => {
  test.setTimeout(90000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  async function login(name) {
    await page.getByRole('button', { name: 'Open HMI login', exact: true }).first().click();
    await page.getByLabel('HMI user', { exact: true }).fill(name);
    await page.getByLabel('HMI password', { exact: true }).fill('SecurityTestOnly-2026!');
    await page.getByRole('button', { name: 'Sign in to HMI', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Sign out of HMI', exact: true })).toBeVisible();
  }
  await page.goto('/runtime');
  await expect(page.getByRole('button', { name: 'Toggle simulated motor', exact: true })).toBeDisabled();
  await login('admin');
  await page.getByRole('link', { name: 'Security', exact: true }).click();
  await page.getByLabel('HMI group name', { exact: true }).fill('Maintenance');
  const permissions = page.getByRole('group', { name: 'Group permissions', exact: true });
  await permissions.getByLabel('runtime.operate', { exact: true }).check();
  await permissions.getByLabel('runtime.write', { exact: true }).check();
  await page.getByLabel('Security change reason', { exact: true }).fill('Create maintenance operations group');
  await page.getByRole('button', { name: 'Save HMI group', exact: true }).click();
  await expect(page.getByRole('status', { name: 'Security operation' })).toContainText('recorded');
  await page.getByLabel('Local user name', { exact: true }).fill('maint');
  await page.getByLabel('New password (leave blank to retain existing)', { exact: true }).fill('SecurityTestOnly-2026!');
  await page.getByRole('group', { name: 'User HMI groups', exact: true }).getByLabel('Maintenance', { exact: true }).check();
  await page.getByLabel('Security change reason', { exact: true }).fill('Assign local technician to Maintenance');
  await page.getByRole('button', { name: 'Save local user', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Edit local user', exact: true })).toHaveValue('maint');
  if (process.env.OPENHMI_SECURITY_ADMIN) await page.screenshot({ path: process.env.OPENHMI_SECURITY_ADMIN, fullPage: true });
  await page.goto('/');
  await page.locator('[data-control="button"]').click();
  await page.getByRole('group', { name: 'Allowed HMI groups (any selected)', exact: true }).getByLabel('Maintenance', { exact: true }).check();
  await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('saved');
  const inputBlock = page.getByRole('button', { name: 'Numeric input', exact: true });
  await inputBlock.scrollIntoViewIfNeeded();
  const source = await inputBlock.boundingBox();
  const target = await page.locator('.hmi-grid').boundingBox();
  await page.mouse.move(source.x + source.width / 2, source.y + source.height / 2);
  await page.mouse.down();
  await page.mouse.move(target.x + 100, target.y + 90, { steps: 10 });
  await page.mouse.move(target.x + 110, target.y + 100, { steps: 2 });
  await page.mouse.up();
  await expect(page.locator('[data-control="input"]')).toHaveCount(1);
  await page.locator('[data-control="input"]').click();
  await page.getByRole('group', { name: 'Allowed HMI groups (any selected)', exact: true }).getByLabel('Maintenance', { exact: true }).check();
  await page.getByRole('button', { name: 'Apply live', exact: true }).click();
  await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
  await page.goto('/runtime');
  await page.getByRole('button', { name: 'Sign out of HMI', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Toggle simulated motor', exact: true })).toBeDisabled();
  await expect(page.getByLabel('Tank setpoint new value', { exact: true })).toBeDisabled();
  expect((await page.request.put('/api/controls/bogus/value', { data: { value: 25 } })).status()).toBe(404);
  await login('maint');
  await expect(page.getByRole('button', { name: 'Toggle simulated motor', exact: true })).toBeEnabled();
  await page.getByRole('button', { name: 'Toggle simulated motor', exact: true }).click();
  await expect(page.locator('[data-control="indicator"]')).toContainText('OFF');
  await page.getByLabel('Tank setpoint new value', { exact: true }).fill('23.5');
  await page.waitForResponse(response => response.url().endsWith('/api/project/active'));
  await page.waitForResponse(response => response.url().endsWith('/api/project/active'));
  await expect(page.getByLabel('Tank setpoint new value', { exact: true })).toHaveValue('23.5');
  await page.getByRole('button', { name: 'Write value', exact: true }).click();
  await expect(page.locator('[data-control="input"]')).toContainText('23.5');
  if (process.env.OPENHMI_SECURITY_RUNTIME) await page.screenshot({ path: process.env.OPENHMI_SECURITY_RUNTIME, fullPage: true });
  await page.goto('/');
  await expect(page.getByText('Sign in with a group that has project.edit permission to edit this HMI.')).toBeVisible();
  expect(errors).toEqual([]);
});
