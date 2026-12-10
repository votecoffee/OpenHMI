// Capture the actual local HMI, never a customer project or controller session.
import { chromium } from '@playwright/test';
import { spawn } from 'node:child_process';
import { mkdir, readFile, writeFile, open } from 'node:fs/promises';
import path from 'node:path';
import net from 'node:net';
import { fileURLToPath } from 'node:url';

const root = path.resolve(fileURLToPath(new URL('..', import.meta.url)));
const [projectArg, workArg] = process.argv.slice(2);
if (!projectArg || !workArg) throw new Error('Supply the generated showcase database and a new capture work folder');
const project = path.resolve(projectArg), work = path.resolve(workArg), media = path.join(root, 'docs/media');
await mkdir(work, { recursive: false });
const frames = path.join(work, 'frames'); await mkdir(frames);
const reservation = net.createServer();
await new Promise(resolve => reservation.listen(0, '127.0.0.1', resolve));
const port = reservation.address().port; await new Promise(resolve => reservation.close(resolve));
const output = await open(path.join(work, 'runtime.log'), 'w');
const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.toUpperCase().startsWith('OPENHMI')));
const child = spawn(path.join(root, '.venv/Scripts/python.exe'), ['-m', 'openhmi.launcher', '--project', project, '--port', String(port)],
  { cwd: root, env: { ...env, PYTHONUTF8: '1' }, windowsHide: true, stdio: ['ignore', output.fd, output.fd] });
const browser = await chromium.launch({ channel: 'chrome', headless: true });
try {
  const base = `http://127.0.0.1:${port}`;
  for (let attempt = 0; ; attempt++) {
    try { const response = await fetch(base + '/api/project', { signal: AbortSignal.timeout(3000) }); if (response.ok) break; } catch {}
    if (child.exitCode !== null || attempt > 150) throw new Error('Showcase runtime did not start');
    await new Promise(resolve => setTimeout(resolve, 200));
  }
  const state = await (await fetch(base + '/api/project')).json();
  if (state.active.connections.length || state.active.title !== 'OpenHMI · Mixing cell') throw new Error('Refuse non-showcase project');
  const page = await browser.newPage({ viewport: { width: 1440, height: 1120 }, deviceScaleFactor: 1 });
  await page.goto(base + '/runtime'); await page.locator('[data-control="tank"] .tank-fill').waitFor();
  await page.evaluate(() => document.fonts.ready);
  const input = page.locator('[data-control="input"]');
  const setLevel = async value => {
    await input.locator('input[type="number"]').fill(String(value));
    await input.getByRole('button', { name: 'Write value', exact: true }).click();
    await page.locator('[data-control="tank"]').getByText(`${value.toFixed(1)}`, { exact: false }).first().waitFor();
  };
  const pause = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
  const actions = (async () => {
    await pause(3000); await setLevel(68);
    await pause(4000); await setLevel(92);
    await pause(4000); await page.locator('[data-control="toggle_switch"]').getByRole('switch').click();
    await pause(4000); await setLevel(55);
  })();
  const started = Date.now(), count = 60, duration = 333;
  for (let index = 0; index < count; index++) {
    await pause(Math.max(0, started + index * duration - Date.now()));
    await page.screenshot({ path: path.join(frames, `${String(index).padStart(3,'0')}.png`) });
  }
  await actions;
  const alarms = await (await fetch(base + '/api/alarms')).json();
  if (!alarms.states.showcase_fault) throw new Error('Alarm did not activate');
  const historyResponse = await fetch(base + '/api/history?tags=ShowcaseLevel&seconds=60');
  if (!historyResponse.ok) throw new Error('History query failed');
  const history = await historyResponse.json();
  await setLevel(68); await pause(800);
  await page.screenshot({ path: path.join(media, 'application.png') });
  await page.goto(base + '/'); await page.locator('.canvas-editor').waitFor();
  await page.screenshot({ path: path.join(media, 'designer.png') });
  await writeFile(path.join(work, 'capture.json'), JSON.stringify({ frames: count, duration_ms: duration,
    gif_seconds: count * duration / 1000, plc_connections: 0, alarm_activated: true,
    project_id: state.project_id, history_available: !!history, source: 'actual local HMI browser session' }, null, 2));
  const art = await browser.newPage();
  for (const [name,width,height] of [['logo',512,512],['social-preview',1280,640]]) {
    const svg = await readFile(path.join(media, name + '.svg'), 'utf8');
    await art.setViewportSize({ width, height });
    await art.setContent(`<style>html,body{margin:0;background:transparent}img{display:block;width:100%;height:100%}</style><img src="data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}">`);
    await art.locator('img').evaluate(image => image.decode());
    await art.screenshot({ path: path.join(media, name + '.png'), omitBackground: true });
  }
} finally {
  await browser.close();
  if (child.exitCode === null) { child.kill(); await new Promise(resolve => child.once('exit', resolve)); }
  await output.close();
}
