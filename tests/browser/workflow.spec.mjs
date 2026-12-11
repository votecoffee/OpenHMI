import { test, expect } from '@playwright/test';
import { fulfillProjectRead } from './project-reply.mjs';

test.use({ baseURL: 'http://127.0.0.1:8766', hasTouch: true });

test('workflow steps follow PLC position, retain stable labels and issue no commands', async ({ page }) => {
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
    await save({ title: 'Workflow fixture', tags: [{ name: 'Step', type: 'integer', initial: 0 }], controls: [
      { kind: 'workflow', id: 'sequence', label: 'Sequence', tag: 'Step', steps: [
        { id: 'load', value: 0, label: 'Load' }, { id: 'press', value: 20, label: 'Press' }, { id: 'unload', value: 30, label: 'Unload' },
      ] }], languages: [{ code: 'zh', flag: 'cn', name: 'Chinese', translations: { 'control.sequence.step.press': '压装步骤' } }], default_language: 'zh' });
    await page.goto('/');
    await expect(page.getByRole('button', { name: 'Workflow steps', exact: true })).toBeVisible();
    await page.locator('[data-control="workflow"] .hmi-label').click();
    await page.getByRole('button', { name: 'Add step', exact: true }).click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].steps.at(-1).id).toMatch(/^step_[a-f0-9]{32}$/);
    await page.getByRole('button', { name: 'Remove step', exact: true }).last().click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].steps.length).toBe(3);
    await page.getByRole('button', { name: 'Move step down', exact: true }).first().click();
    await expect.poll(async () => (await (await page.request.get('/api/project')).json()).draft.controls[0].steps[0].id).toBe('press');
    await page.getByRole('button', { name: 'Apply live', exact: true }).click();
    await expect(page.getByRole('status', { name: 'Draft status' })).toContainText('Applied live');
    const commands = [], errors = [];
    page.on('request', request => { if (/\/api\/(?:controls\/|commands|actions\/)/.test(new URL(request.url()).pathname)) commands.push(request.url()); });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('/runtime');
    const control = page.locator('[data-control="workflow"]');
    await expect(control.locator('[aria-current="step"]')).toHaveAttribute('data-step-id', 'load');
    await expect(control.getByText('压装步骤', { exact: true })).toBeVisible();
    await expect(control.locator('button')).toHaveCount(0);
    await control.getByText('压装步骤', { exact: true }).tap();
    let mode = 'unknown';
    await page.route('**/api/tags', async route => {
      const response = await route.fetch(), data = await response.json();
      data.values.Step = mode === 'unknown' ? 99 : 20;
      if (mode === 'stale') data.samples.Step = { ...data.samples.Step, quality: 'stale', quality_reason: 'stale' };
      await fulfillProjectRead(route, { response, json: data });
    });
    await expect(control).toContainText('Unknown step code: 99');
    await expect(control.locator('[aria-current="step"]')).toHaveCount(0);
    mode = 'stale';
    await expect(control.locator('.hmi-quality').first()).toContainText(/STALE/i);
    await expect(control.locator('[aria-current="step"]')).toHaveCount(0);
    await page.unroute('**/api/tags');
    await expect(control.locator('[aria-current="step"]')).toHaveAttribute('data-step-id', 'load');
    expect(commands).toEqual([]);
    expect(errors).toEqual([]);
  } finally {
    await page.unroute('**/api/tags');
    await save(original.active);
    if (JSON.stringify(original.draft) !== JSON.stringify(original.active)) await save(original.draft, false);
  }
});
