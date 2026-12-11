import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('superseded file reads cannot replace or reopen a newer recovery review', async ({ page }) => {
  const state = await (await page.request.get('/api/project')).json();
  const candidate = title => ({ format: 'OpenHMI-recovery', version: 1, project_id: state.project_id,
    base: state.draft, local: { ...state.draft, title }, base_revision: state.draft_revision });
  const key = `openhmi-recovery:${state.project_id}:simulation:simulation:race-fixture`;
  await page.addInitScript(({ key, candidate }) => {
    localStorage.setItem(key, JSON.stringify(candidate));
    const text = File.prototype.text, fetch = window.fetch;
    window.__pendingRecoveryReads = {};
    window.__recoveryProjectReads = 0;
    File.prototype.text = async function () {
      const value = await text.call(this);
      if (!this.name.startsWith('slow-')) return value;
      return new Promise(resolve => { window.__pendingRecoveryReads[this.name] = () => resolve(value); });
    };
    window.fetch = function (input, ...args) {
      if (new URL(typeof input === 'string' ? input : input.url, location.href).pathname === '/api/project') window.__recoveryProjectReads++;
      return fetch.call(this, input, ...args);
    };
  }, { key, candidate: candidate('Existing browser candidate') });
  const errors = [], writes = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() !== 'GET' && /\/api\/(?:project\/(?:draft|apply|merge$|recoveries$)|controls\/|commands)/.test(new URL(request.url()).pathname)) writes.push(request.url());
  });
  await page.goto('/revisions');
  const panel = page.getByRole('region', { name: 'Project revisions', exact: true });
  await expect(panel).toContainText('Existing browser candidate');
  const input = panel.getByLabel('Import local recovery JSON', { exact: true });
  const review = page.getByRole('dialog', { name: 'Recover editor changes', exact: true });
  async function choose(name, title) {
    await input.setInputFiles({ name, mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(candidate(title))) });
  }
  async function release(name) {
    const before = await page.evaluate(() => window.__recoveryProjectReads);
    await page.evaluate(async name => {
      window.__pendingRecoveryReads[name]();
      // Drain file-read promise continuations before checking for a stale fetch.
      await new Promise(resolve => setTimeout(resolve, 0));
    }, name);
    expect(await page.evaluate(() => window.__recoveryProjectReads)).toBe(before);
  }
  await choose('slow-old.json', 'Older delayed candidate');
  await expect.poll(() => page.evaluate(() => Object.keys(window.__pendingRecoveryReads))).toContain('slow-old.json');
  await choose('latest.json', 'Latest selected candidate');
  await expect(review).toContainText('Latest selected candidate');
  await release('slow-old.json');
  const download = page.waitForEvent('download');
  await review.getByRole('button', { name: 'Export local recovery JSON', exact: true }).click();
  const exported = JSON.parse(await readFile(await (await download).path(), 'utf8'));
  expect(exported.local.title).toBe('Latest selected candidate');
  await review.getByRole('button', { name: 'Keep editing locally', exact: true }).click();
  await choose('slow-cancelled.json', 'Cancelled delayed candidate');
  await expect.poll(() => page.evaluate(() => Object.keys(window.__pendingRecoveryReads))).toContain('slow-cancelled.json');
  await panel.getByRole('button', { name: 'Review browser copy 1', exact: true }).click();
  await expect(review).toContainText('Existing browser candidate');
  await review.getByRole('button', { name: 'Keep editing locally', exact: true }).click();
  await release('slow-cancelled.json');
  await expect(review).toHaveCount(0);
  const after = await (await page.request.get('/api/project')).json();
  expect(after.draft_revision).toBe(state.draft_revision);
  expect(after.active_revision).toBe(state.active_revision);
  expect(writes).toEqual([]); expect(errors).toEqual([]);
});
