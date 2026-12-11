import { test, expect } from '@playwright/test';

test('language selection applies configured RTL direction and persists after reload', async ({ page }) => {
  const original = await (await page.request.get('/api/project')).json();
  async function save(project, apply = true) {
    const current = await (await page.request.get('/api/project')).json();
    const saved = await page.request.put('/api/project/draft', { data: { project, expected_revision: current.draft_revision } });
    expect(saved.ok(), await saved.text()).toBe(true);
    if (apply) expect((await page.request.post('/api/project/apply', { data: {
      expected_revision: (await saved.json()).draft_revision,
    } })).ok()).toBe(true);
  }
  try {
    await save({ ...original.active, default_language: 'en', languages: [
      { code: 'en', name: 'English', flag: 'us', direction: 'ltr', translations: {} },
      { code: 'ar', name: 'العربية', flag: 'sa', direction: 'rtl', translations: { 'screen.title': 'المحطة' } },
    ] });
    await page.goto('/runtime');
    await page.getByRole('button', { name: 'Language: English', exact: true }).click();
    await expect(page.getByRole('menuitem')).toHaveCount(1);
    await page.getByRole('menuitem', { name: 'العربية', exact: true }).click();
    await expect(page.locator('html')).toHaveAttribute('lang', 'ar');
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
    await expect(page.locator('.station-title h1')).toHaveText('المحطة');
    await page.reload();
    const trigger = page.getByRole('button', { name: 'Language: العربية', exact: true });
    await expect(trigger).toBeVisible();
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
    await trigger.press('ArrowDown');
    const english = page.getByRole('menuitem', { name: 'English', exact: true });
    await expect(english).toBeFocused();
    await english.press('Escape');
    await expect(trigger).toBeFocused();
    await trigger.click();
    await page.getByRole('menuitem', { name: 'English', exact: true }).click();
    await expect(page.locator('html')).toHaveAttribute('dir', 'ltr');
  } finally {
    await save(original.active);
    await save(original.draft, false);
  }
});
