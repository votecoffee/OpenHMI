import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';

test.use({ baseURL: 'http://127.0.0.1:8766' });

async function fixture(page) {
  const login = await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  expect(login.ok()).toBe(true);
  const active = await (await page.request.get('/api/project/active')).json();
  return { project_instance: active.project_instance, active_revision: active.revision,
    phase: 'fault', actions: [], catalog: [{ name: 'fixture_action', label: 'Fixture action' }],
    attempts: 1, restart_limit: 2, remaining_attempts: 2, retry_at: 0, retry_after_seconds: 0,
    can_restart: true, source_sha256: 'a'.repeat(64), request_id: null,
    error: 'transport_failed', startup_error: null, recovery_error: null };
}

test('Python worker panel blocks malformed status and preserves uncertain receipts without retry', async ({ page }) => {
  const initial = await fixture(page);
  let reply = initial, posts = 0;
  const bodies = [];
  await page.route('**/api/python-worker', route => fulfillProjectRead(route, { json: reply }));
  await page.route('**/api/python-worker/restart', route => {
    bodies.push(route.request().postDataJSON()); posts++;
    if (posts === 1) {
      reply = { ...initial, attempts: 2, remaining_attempts: 1 };
      return route.fulfill({ status: 503, json: { detail: 'Recovery acknowledgement unavailable' },
        headers: { 'X-OpenHMI-Operation-ID': 'b'.repeat(32), 'X-OpenHMI-Audit-Status': 'uncertain' } });
    }
    reply = { ...initial, phase: 'ready', attempts: 3, remaining_attempts: 0, can_restart: false, error: null };
    return route.fulfill({ json: reply, headers: { 'X-OpenHMI-Operation-ID': 'c'.repeat(32), 'X-OpenHMI-Audit-Status': 'succeeded' } });
  });
  await page.goto('/diagnostics');
  const panel = page.getByRole('region', { name: 'Python computation worker', exact: true });
  const button = panel.getByRole('button', { name: 'Restart Python worker', exact: true });
  await expect(button).toBeEnabled();
  reply = {};
  await expect(panel.getByRole('alert')).toContainText('status could not be confirmed');
  await expect(panel.getByText('Faulted', { exact: true })).toBeVisible();
  await expect(button).toBeDisabled();
  expect(posts).toBe(0);
  reply = initial;
  await expect(button).toBeEnabled();
  await panel.getByLabel('Recovery note (optional)', { exact: true }).fill('Reviewed transient failure');
  await button.click();
  await expect(panel.getByRole('alert')).toContainText('b'.repeat(32));
  await expect(button).toBeEnabled(); // a new, validated attempt snapshot arrived
  await expect(panel.getByRole('alert')).toContainText('b'.repeat(32)); // health polling does not resolve an uncertain operation
  expect(posts).toBe(1); // polling never retries a mutation
  await button.click();
  await expect(panel.getByText('Ready', { exact: true })).toBeVisible();
  await expect(button).toBeDisabled();
  expect(posts).toBe(2);
  expect(bodies[0]).toEqual({ project_instance: initial.project_instance, expected_revision: initial.active_revision,
    expected_attempts: 1, reason: 'Reviewed transient failure' });
  expect(bodies[1].expected_attempts).toBe(2);
});

test('late status cannot replace a successful recovery and denied reads clear the worker', async ({ page }) => {
  const initial = await fixture(page);
  const ready = { ...initial, phase: 'ready', attempts: 2, remaining_attempts: 1, can_restart: false, error: null };
  let mode = 'normal', held, reply = initial;
  await page.route('**/api/python-worker', route => {
    if (mode === 'hold') { held = route; return; }
    if (mode === 'denied') return fulfillProjectRead(route, { status: 403, json: { detail: 'Synthetic worker viewing denial' } });
    return fulfillProjectRead(route, { json: reply });
  });
  await page.route('**/api/python-worker/restart', route => { reply = ready; return route.fulfill({ json: ready }); });
  await page.goto('/diagnostics');
  const panel = page.getByRole('region', { name: 'Python computation worker', exact: true });
  const button = panel.getByRole('button', { name: 'Restart Python worker', exact: true });
  await expect(button).toBeEnabled();
  mode = 'hold';
  await expect.poll(() => !!held).toBe(true);
  await button.click();
  await expect(panel.getByText('Ready', { exact: true })).toBeVisible();
  mode = 'normal';
  await fulfillProjectRead(held, { json: initial });
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await expect(panel.getByText('Ready', { exact: true })).toBeVisible();
  await expect(button).toBeDisabled();
  mode = 'denied';
  await expect(panel.getByRole('alert')).toContainText('Synthetic worker viewing denial');
  await expect(panel.getByText('Fixture action', { exact: false })).toHaveCount(0);
  await expect(button).toHaveCount(0);
});
