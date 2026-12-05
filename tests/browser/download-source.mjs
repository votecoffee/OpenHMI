import { expect } from '@playwright/test';

export async function expectProjectDownload(page, link) {
  const current = await page.request.get('/api/project');
  const source = current.headers()['x-openhmi-project'];
  expect(source).toMatch(/^[a-f0-9]{32}$/);
  const url = new URL(await link.getAttribute('href'), page.url());
  expect(url.searchParams.get('project_instance')).toBe(source);
  url.searchParams.set('project_instance', 'f'.repeat(32));
  const stale = await page.request.get(url.href);
  expect(stale.status()).toBe(409);
  expect(stale.headers()['content-disposition']).toBeUndefined();
}
