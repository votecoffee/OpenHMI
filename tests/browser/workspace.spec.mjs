import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import { fulfillProjectRead } from './project-reply.mjs';

test.use({ baseURL: 'http://127.0.0.1:8766' });
test('project library creates, opens, exports and imports a complete backup', async ({ page }, info) => {
  test.setTimeout(120000);
  async function login() {
    await page.getByRole('button', { name: 'Open HMI login', exact: true }).first().click();
    await page.getByLabel('HMI user', { exact: true }).fill('admin');
    await page.getByLabel('HMI password', { exact: true }).fill('SecurityTestOnly-2026!');
    await page.getByRole('button', { name: 'Sign in to HMI', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Sign out of HMI', exact: true })).toBeVisible();
  }
  await page.goto('/projects');
  await login();
  await page.getByLabel('New project ID', { exact: true }).fill('BrowserMachine');
  await page.getByLabel('New project title', { exact: true }).fill('Browser machine');
  await page.getByRole('button', { name: 'Create project', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open BrowserMachine.openhmi.sqlite3', exact: true })).toBeVisible();
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Export complete backup', exact: true }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe('project.openhmi.zip');
  const path = info.outputPath('synthetic-project.openhmi.zip');
  await download.saveAs(path);
  await page.getByLabel('Imported project ID', { exact: true }).fill('BrowserRestore');
  await page.getByLabel('OpenHMI backup ZIP', { exact: true }).setInputFiles({ name: 'synthetic-project.openhmi.zip', mimeType: 'application/zip', buffer: await readFile(path) });
  await page.getByRole('button', { name: 'Import complete backup', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open BrowserRestore.openhmi.sqlite3', exact: true })).toBeVisible();
  const observer = await page.context().newPage();
  await observer.goto('/runtime');
  await expect(observer.locator('.station-title h1')).toBeVisible();
  const reloaded = observer.waitForEvent('framenavigated', { predicate: frame => frame === observer.mainFrame() });
  await page.getByRole('button', { name: 'Open BrowserRestore.openhmi.sqlite3', exact: true }).click();
  await reloaded;
  await page.waitForURL('http://127.0.0.1:8766/');
  await expect(observer.getByText('PLC connections are held. Review the project and use Apply live to enable its configured connections.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Open HMI login', exact: true }).first()).toBeVisible();
  await expect(page.getByText('PLC connections are held. Review the project and use Apply live to enable its configured connections.')).toBeVisible();
  await login();
  await expect(page.getByRole('button', { name: 'Apply live', exact: true })).toBeVisible();
  await page.goto('/projects');
  await page.getByRole('button', { name: 'Open BrowserMachine.openhmi.sqlite3', exact: true }).click();
  await page.waitForURL('http://127.0.0.1:8766/');
  await login();
  await expect(page.locator('.station-title h1')).toContainText('Browser machine');
});


test('file inventory retains confirmed metadata on malformed replies, clears denial and recovers', async ({ page }) => {
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  const signedIn = await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  expect(signedIn.ok()).toBe(true);
  const first = { items: [{ file: 'Retained.openhmi.hold', project_file: 'Retained.openhmi.sqlite3', kind: 'connection_hold',
    entry_type: 'file', project_entry_type: 'missing', size_bytes: 24 }], next_after: 'Retained.openhmi.hold', scan_limited: false };
  let reply = { json: first }, rawSource = false;
  const requests = [];
  await page.route('**/api/workspace/artifacts*', route => {
    requests.push({ method: route.request().method(), url: route.request().url() });
    return rawSource ? route.fulfill(reply) : fulfillProjectRead(route, reply);
  });
  await page.goto('/projects');
  const panel = page.getByRole('region', { name: 'Project file inventory', exact: true });
  const rows = panel.locator('tbody');
  await expect(rows).toContainText('Retained.openhmi.hold');
  await expect(rows).toContainText('No database present');
  await page.getByLabel('New project ID', { exact: true }).fill('KeepMyDraft');
  for (const headers of [{ 'X-OpenHMI-Project': 'f'.repeat(32) }, {}]) {
    rawSource = true;
    reply = { headers, json: { items: [{ ...first.items[0], file: 'Foreign.openhmi.hold',
      project_file: 'Foreign.openhmi.sqlite3', size_bytes: 777 }], next_after: null, scan_limited: false } };
    await panel.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
    await expect(panel.getByRole('alert')).toContainText('last confirmed file inventory');
    await expect(rows).toContainText('Retained.openhmi.hold');
    await expect(rows).not.toContainText('Foreign.openhmi.hold');
    await expect(panel.getByRole('button', { name: 'Next files', exact: true })).toBeDisabled();
    rawSource = false; reply = { json: first };
    await panel.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
    await expect(panel.getByRole('alert')).toHaveCount(0);
    await expect(panel.getByRole('button', { name: 'Next files', exact: true })).toBeEnabled();
  }
  reply = { json: { items: [null], next_after: null, scan_limited: false } };
  await panel.getByRole('button', { name: 'Next files', exact: true }).click();
  await expect(panel.getByRole('alert')).toContainText('Showing the last confirmed file inventory');
  await expect(rows).toContainText('Retained.openhmi.hold');
  await expect(panel.getByRole('button', { name: 'Next files', exact: true })).toBeDisabled();
  expect(new URL(requests.at(-1).url).searchParams.get('after')).toBe(first.next_after);
  reply = { json: { ...first, scan_limited: true } };
  await panel.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
  await expect(panel.getByRole('alert')).toContainText('directory scan was limited');
  await expect(rows).toContainText('Retained.openhmi.hold');
  reply = { status: 403, json: { detail: 'Synthetic permission denial' } };
  await panel.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
  await expect(panel.getByRole('alert')).toContainText('File inventory unavailable');
  await expect(panel.locator('tbody')).toHaveCount(0);
  reply = { json: first };
  await panel.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
  await expect(rows).toContainText('Retained.openhmi.hold');
  await expect(panel.getByRole('alert')).toHaveCount(0);
  await expect(page.getByLabel('New project ID', { exact: true })).toHaveValue('KeepMyDraft');
  expect(requests.every(request => request.method === 'GET')).toBe(true);
  expect(errors).toEqual([]);
});


async function signedInLibrary(page) {
  const response = await page.request.post('/api/security/login', { data: { name: 'admin', password: 'SecurityTestOnly-2026!' } });
  expect(response.ok()).toBe(true);
  const current = await (await page.request.get('/api/workspace')).json();
  return { ...current, projects: [{ file: current.current, current: true }, { file: 'ReviewTarget.openhmi.sqlite3', current: false }] };
}

test('workspace initial source failures recover only through explicit matching reads', async ({ page }) => {
  const snapshot = await signedInLibrary(page);
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  const calls = [];
  page.on('request', request => {
    if (new URL(request.url()).pathname.startsWith('/api/workspace')) calls.push(request.method());
  });
  let libraryReady = false, inventoryReady = false;
  await page.route('**/api/workspace', route => libraryReady
    ? fulfillProjectRead(route, { json: snapshot })
    : route.fulfill({ json: snapshot })); // Deliberately missing identity.
  const pageData = { items: [], next_after: null, scan_limited: false };
  await page.route('**/api/workspace/artifacts*', route => inventoryReady
    ? fulfillProjectRead(route, { json: pageData })
    : route.fulfill({ headers: { 'X-OpenHMI-Project': 'f'.repeat(32) }, json: pageData }));
  await page.goto('/projects');
  const library = page.getByRole('region', { name: 'Project library', exact: true });
  await expect(library.getByRole('alert', { name: 'Project library availability' })).toContainText('Project library unavailable');
  await expect(page.getByLabel('New project ID', { exact: true })).toHaveCount(0);
  await expect(page.getByRole('region', { name: 'Project file inventory', exact: true })).toHaveCount(0);
  expect(calls).toEqual(['GET']);
  libraryReady = true;
  await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  const name = page.getByLabel('New project ID', { exact: true });
  await name.fill('KeepInitialDraft');
  const inventory = page.getByRole('region', { name: 'Project file inventory', exact: true });
  await expect(inventory.getByRole('alert')).toContainText('File inventory unavailable');
  await expect(inventory.locator('tbody')).toHaveCount(0);
  expect(calls).toEqual(['GET', 'GET', 'GET']);
  inventoryReady = true;
  await inventory.getByRole('button', { name: 'Refresh file inventory', exact: true }).click();
  await expect(inventory.getByRole('alert')).toHaveCount(0);
  await expect(inventory).toContainText('No matching files in this page');
  await expect(name).toHaveValue('KeepInitialDraft');
  expect(calls).toEqual(['GET', 'GET', 'GET', 'GET']);
  expect(errors).toEqual([]);
});

test('project listing faults retain draft fields, block operations, clear denial and recover', async ({ page }) => {
  test.setTimeout(60000);
  const snapshot = await signedInLibrary(page);
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  let reply = { json: snapshot }, rawSource = false;
  let mutations = 0;
  await page.route('**/api/workspace', route => rawSource ? route.fulfill(reply) : fulfillProjectRead(route, reply));
  await page.route('**/api/workspace/create', route => { mutations++; return route.fulfill({ status: 500 }); });
  await page.route('**/api/workspace/import?*', route => { mutations++; return route.fulfill({ status: 500 }); });
  await page.goto('/projects');
  const library = page.getByRole('region', { name: 'Project library', exact: true });
  const name = page.getByLabel('New project ID', { exact: true });
  const title = page.getByLabel('New project title', { exact: true });
  const imported = page.getByLabel('Imported project ID', { exact: true });
  await name.fill('KeepDraft'); await title.fill('Keep this title'); await imported.fill('KeepImport');
  await page.getByLabel('OpenHMI backup ZIP', { exact: true }).setInputFiles({ name: 'kept.zip', mimeType: 'application/zip', buffer: Buffer.from('synthetic selected backup') });
  expect(mutations).toBe(0);
  for (const headers of [{ 'X-OpenHMI-Project': 'f'.repeat(32) }, {}]) {
    rawSource = true;
    reply = { headers, json: { ...snapshot, current: 'Foreign.openhmi.sqlite3',
      projects: [{ file: 'Foreign.openhmi.sqlite3', current: true }] } };
    await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
    await expect(page.getByRole('alert', { name: 'Project library availability', exact: true })).toContainText('last confirmed project library');
    await expect(library).not.toContainText('Foreign.openhmi.sqlite3');
    await expect(name).toHaveValue('KeepDraft'); await expect(title).toHaveValue('Keep this title');
    await expect(imported).toHaveValue('KeepImport');
    await expect(page.getByText('Selected backup: kept.zip', { exact: true })).toBeVisible();
    for (const label of ['Create project', 'Import complete backup', 'Open ReviewTarget.openhmi.sqlite3', 'Export complete backup']) {
      await expect(library.getByRole('button', { name: label, exact: true })).toBeDisabled();
    }
    rawSource = false; reply = { json: snapshot };
    await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
    await expect(library.getByRole('button', { name: 'Create project', exact: true })).toBeEnabled();
    expect(mutations).toBe(0);
  }
  reply = { json: { ...snapshot, projects: [null] } };
  await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(page.getByRole('alert', { name: 'Project library availability', exact: true })).toContainText('last confirmed project library');
  await expect(name).toHaveValue('KeepDraft'); await expect(title).toHaveValue('Keep this title'); await expect(imported).toHaveValue('KeepImport');
  await expect(page.getByText('Selected backup: kept.zip', { exact: true })).toBeVisible();
  await expect(library.getByRole('button', { name: 'Create project', exact: true })).toBeDisabled();
  await expect(library.getByRole('button', { name: 'Import complete backup', exact: true })).toBeDisabled();
  await expect(library.getByRole('button', { name: 'Open ReviewTarget.openhmi.sqlite3', exact: true })).toBeDisabled();
  await expect(library.getByRole('button', { name: 'Export complete backup', exact: true })).toBeDisabled();
  reply = { json: snapshot };
  await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(library.getByRole('button', { name: 'Create project', exact: true })).toBeEnabled();
  reply = { status: 403, json: { detail: 'Synthetic denial' } };
  await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(page.getByRole('alert', { name: 'Project library availability', exact: true })).toContainText('Project library unavailable');
  await expect(library.getByRole('button', { name: 'Open ReviewTarget.openhmi.sqlite3', exact: true })).toHaveCount(0);
  reply = { json: snapshot };
  await library.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(name).toHaveValue('KeepDraft'); await expect(imported).toHaveValue('KeepImport');
  await expect(page.getByText('Selected backup: kept.zip', { exact: true })).toBeVisible();
  expect(mutations).toBe(0); expect(errors).toEqual([]);
});

test('ambiguous create and open acknowledgements preserve drafts and never replay or redirect', async ({ page }) => {
  test.setTimeout(60000);
  const snapshot = await signedInLibrary(page);
  await page.route('**/api/workspace', route => fulfillProjectRead(route, { json: snapshot }));
  let created = 0, opened = 0;
  let receipt = { file: 'Wrong.openhmi.sqlite3' };
  await page.route('**/api/workspace/create', route => { created++; return route.fulfill({ json: receipt }); });
  await page.route('**/api/workspace/open', route => { opened++; return route.fulfill({ json: { ok: true, current: 'Wrong.openhmi.sqlite3' } }); });
  await page.goto('/projects');
  const name = page.getByLabel('New project ID', { exact: true });
  const title = page.getByLabel('New project title', { exact: true });
  await name.fill('AckGuard'); await title.fill('Retained title');
  await page.getByRole('button', { name: 'Create project', exact: true }).click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('may have completed');
  await expect(name).toHaveValue('AckGuard'); await expect(title).toHaveValue('Retained title');
  await expect(page.getByRole('button', { name: 'Create project', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Create project', exact: true })).toBeEnabled();
  expect(created).toBe(1);
  receipt = { file: 'AckGuard.openhmi.sqlite3' };
  await page.getByRole('button', { name: 'Create project', exact: true }).click();
  await expect(name).toHaveValue(''); await expect(title).toHaveValue('');
  await expect(page.getByRole('status', { name: 'Project operation', exact: true })).toContainText('Created AckGuard.openhmi.sqlite3');
  expect(created).toBe(2);
  await page.getByRole('button', { name: 'Open ReviewTarget.openhmi.sqlite3', exact: true }).click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('Refresh the project library');
  expect(page.url()).toContain('/projects'); expect(opened).toBe(1);
  await page.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open ReviewTarget.openhmi.sqlite3', exact: true })).toBeEnabled();
  expect(opened).toBe(1);
});

test('import selection waits for explicit action and survives an ambiguous acknowledgement', async ({ page }) => {
  test.setTimeout(60000);
  const snapshot = await signedInLibrary(page);
  await page.route('**/api/workspace', route => fulfillProjectRead(route, { json: snapshot }));
  const payload = Buffer.from('synthetic retained backup');
  const uploads = [];
  let held = false;
  await page.route('**/api/workspace/import?*', route => {
    uploads.push(route.request().postDataBuffer());
    return route.fulfill({ json: { file: 'ImportGuard.openhmi.sqlite3', handlers_saved_for_review: false, plc_hold: held } });
  });
  await page.goto('/projects');
  await page.getByLabel('Imported project ID', { exact: true }).fill('ImportGuard');
  await page.getByLabel('OpenHMI backup ZIP', { exact: true }).setInputFiles({ name: 'retained.zip', mimeType: 'application/zip', buffer: payload });
  await expect(page.getByText('Selected backup: retained.zip', { exact: true })).toBeVisible();
  expect(uploads).toHaveLength(0);
  const button = page.getByRole('button', { name: 'Import complete backup', exact: true });
  await button.click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('may have completed');
  await expect(page.getByText('Selected backup: retained.zip', { exact: true })).toBeVisible();
  await expect(button).toBeDisabled();
  await page.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(button).toBeEnabled(); expect(uploads).toHaveLength(1);
  held = true;
  await button.click();
  await expect(page.getByRole('status', { name: 'Project operation', exact: true })).toContainText('Imported ImportGuard.openhmi.sqlite3');
  await expect(page.getByText('Selected backup: retained.zip', { exact: true })).toHaveCount(0);
  await expect(button).toBeDisabled();
  expect(uploads).toHaveLength(2);
  expect(uploads.every(bytes => bytes.equals(payload))).toBe(true);
});


test('backup download rejects bad replies and denial before saving, then recovers explicitly', async ({ page }, info) => {
  test.setTimeout(90000);
  await signedInLibrary(page);
  const real = await page.request.get('/api/workspace/backup');
  expect(real.ok()).toBe(true);
  const bytes = await real.body(), headers = real.headers();
  let reply = { status: 200, contentType: 'text/html', body: '<html>not a backup</html>' };
  let requests = 0;
  const downloads = [];
  page.on('download', download => downloads.push(download));
  await page.route('**/api/workspace/backup', route => { requests++; return route.fulfill(reply); });
  await page.goto('/projects');
  const name = page.getByLabel('New project ID', { exact: true });
  await name.fill('KeepBackupDraft');
  const button = page.getByRole('button', { name: 'Export complete backup', exact: true });
  await button.click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('Server did not return a complete backup file');
  expect(downloads).toHaveLength(0); expect(requests).toBe(1);
  await expect(name).toHaveValue('KeepBackupDraft');
  const partial = bytes.subarray(0, bytes.length - 12);
  reply = { status: 200, headers: { ...headers, 'content-length': String(partial.length) }, body: partial };
  await button.click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('not a supported complete backup');
  expect(downloads).toHaveLength(0); expect(requests).toBe(2);
  reply = { status: 403, json: { detail: 'Synthetic backup permission denial' } };
  await button.click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('Synthetic backup permission denial');
  await expect(button).toHaveCount(0);
  expect(downloads).toHaveLength(0); expect(requests).toBe(3);
  await page.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(name).toHaveValue('KeepBackupDraft');
  reply = { status: 200, headers, body: bytes };
  const saved = page.waitForEvent('download');
  await button.click();
  const download = await saved;
  const path = info.outputPath('verified-backup.openhmi.zip');
  await download.saveAs(path);
  expect(await readFile(path)).toEqual(bytes);
  await expect(page.getByRole('status', { name: 'Project operation', exact: true })).toContainText('prepared for download');
  expect(download.suggestedFilename()).toBe('project.openhmi.zip');
  expect(downloads).toHaveLength(1); expect(requests).toBe(4);
  await expect(name).toHaveValue('KeepBackupDraft');
});

test('import timeout and busy admission retain the selected backup for explicit retry', async ({ page }) => {
  await signedInLibrary(page);
  const payload = Buffer.from('synthetic retained upload');
  const uploads = [];
  let status = 408;
  await page.route('**/api/workspace/import?*', route => {
    uploads.push(route.request().postDataBuffer());
    return route.fulfill({ status, json: status === 200
      ? { file: 'UploadRetry.openhmi.sqlite3', handlers_saved_for_review: false, plc_hold: true }
      : { detail: status === 408 ? 'Backup upload timed out before completion; no project was imported.' : 'Another backup import is in progress. Wait before retrying explicitly.' } });
  });
  await page.goto('/projects');
  await page.getByLabel('Imported project ID', { exact: true }).fill('UploadRetry');
  await page.getByLabel('OpenHMI backup ZIP', { exact: true }).setInputFiles({ name: 'retry.zip', mimeType: 'application/zip', buffer: payload });
  const button = page.getByRole('button', { name: 'Import complete backup', exact: true });
  for (const [code, detail] of [[408, 'timed out'], [429, 'Another backup import']]) {
    status = code;
    await button.click();
    await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText(detail);
    await expect(page.getByText('Selected backup: retry.zip', { exact: true })).toBeVisible();
    await expect(page.getByLabel('Imported project ID', { exact: true })).toHaveValue('UploadRetry');
    await expect(button).toBeEnabled();
    expect(uploads).toHaveLength(code === 408 ? 1 : 2);
  }
  status = 200;
  await button.click();
  await expect(page.getByRole('status', { name: 'Project operation', exact: true })).toContainText('Imported UploadRetry.openhmi.sqlite3');
  await expect(page.getByText('Selected backup: retry.zip', { exact: true })).toHaveCount(0);
  expect(uploads).toHaveLength(3);
  expect(uploads.every(bytes => bytes.equals(payload))).toBe(true);
});

test('create/open ingress errors retain drafts and wait for an explicit retry', async ({ page }) => {
  await signedInLibrary(page);
  let creates = 0, opens = 0;
  await page.route('**/api/workspace/create', route => {
    creates++;
    if (creates > 2) return route.continue();
    return route.fulfill({ status: creates === 1 ? 408 : 429, json: { detail: creates === 1
      ? 'Project request timed out before completion; no operation was started.'
      : 'Too many project requests are pending. Wait before retrying explicitly.' } });
  });
  await page.route('**/api/workspace/open', route => {
    opens++;
    return opens > 1 ? route.continue() : route.fulfill({ status: 429, json: { detail: 'Too many project requests are pending. Wait before retrying explicitly.' } });
  });
  await page.goto('/projects');
  const name = page.getByLabel('New project ID', { exact: true });
  const title = page.getByLabel('New project title', { exact: true });
  const button = page.getByRole('button', { name: 'Create project', exact: true });
  await name.fill('IngressRetry'); await title.fill('Retained ingress title');
  for (const detail of ['timed out', 'Too many project requests']) {
    await button.click();
    await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText(detail);
    await expect(name).toHaveValue('IngressRetry'); await expect(title).toHaveValue('Retained ingress title');
    await expect(button).toBeEnabled();
    expect(creates).toBe(detail === 'timed out' ? 1 : 2);
  }
  await button.click();
  await expect(page.getByRole('status', { name: 'Project operation', exact: true })).toContainText('Created IngressRetry.openhmi.sqlite3');
  await expect(name).toHaveValue(''); await expect(title).toHaveValue('');
  expect(creates).toBe(3);
  const open = page.getByRole('button', { name: 'Open IngressRetry.openhmi.sqlite3', exact: true });
  await open.click();
  await expect(page.getByRole('alert', { name: 'Project operation', exact: true })).toContainText('Too many project requests');
  expect(page.url()).toContain('/projects'); expect(opens).toBe(1);
  await open.click();
  await expect(page).not.toHaveURL(/\/projects/);
  expect(opens).toBe(2);
});

test('project forms wait for initial identity before accepting draft edits', async ({ page }) => {
  await signedInLibrary(page);
  let release;
  const ready = new Promise(resolve => { release = resolve; });
  await page.route('**/api/security/session', async route => {
    await ready;
    return route.continue();
  });
  try {
    await page.goto('/projects');
    await expect(page.getByText('Confirming HMI identity before opening the project library.', { exact: true })).toBeVisible();
    await expect(page.getByLabel('New project ID', { exact: true })).toHaveCount(0);
  } finally { release(); }
  const name = page.getByLabel('New project ID', { exact: true });
  await name.fill('IdentityReady');
  await page.getByRole('button', { name: 'Refresh projects', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Create project', exact: true })).toBeEnabled();
  await expect(name).toHaveValue('IdentityReady');
});
