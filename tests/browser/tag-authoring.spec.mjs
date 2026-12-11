import { test, expect } from '@playwright/test';

test('tag authoring preserves false zero Unicode and nested UDT values in the saved draft', async ({ page }) => {
  test.setTimeout(60000);
  page.setDefaultTimeout(5000);
  const original = await (await page.request.get('/api/project')).json();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.goto('/');
    await page.getByRole('button', { name: 'Tags', exact: true }).click();
    const panel = page.getByRole('region', { name: 'Tag manager', exact: true });
    const name = panel.getByLabel('Logical tag name', { exact: true });
    const type = panel.getByRole('combobox', { name: 'Tag type', exact: true });
    const add = panel.getByRole('button', { name: 'Add tag', exact: true });
    for (const [tag, kind, value] of [
      ['AuthorReady', 'boolean', false], ['AuthorCount', 'integer', '0'], ['AuthorCaption', 'string', '001设备'],
    ]) {
      await name.fill(tag);
      await type.selectOption(kind);
      const initial = panel.getByLabel('Initial value', { exact: true });
      if (kind === 'boolean') await initial.uncheck();
      else await initial.fill(value);
      await add.click();
      await expect(name).toHaveValue('');
      await expect(panel.getByLabel(`${tag} writable`, { exact: true })).not.toBeChecked();
    }
    await name.fill('AuthorUnit');
    await type.selectOption('struct');
    await panel.getByLabel('Tag UDT type', { exact: true }).fill('AuthorUnitType');
    for (const [member, kind] of [['Status.Ready', 'boolean'], ['Count', 'integer'], ['Recipe.Name', 'string'], ['Slots[0]', 'number']]) {
      await panel.getByLabel('Member path', { exact: true }).fill(member);
      await panel.getByRole('combobox', { name: 'Member type', exact: true }).selectOption(kind);
      await panel.getByRole('button', { name: 'Add member', exact: true }).click();
    }
    await panel.getByLabel('Recipe.Name initial value', { exact: true }).fill('001设备');
    await add.click();
    await expect(name).toHaveValue('');
    await name.fill('AuthorUnit');
    await add.click();
    await expect(panel.getByRole('status')).toHaveText('That ID/name already exists.');
    await page.getByRole('button', { name: 'Save draft', exact: true }).click();
    await expect.poll(async () => {
      const state = await (await page.request.get('/api/project')).json();
      return state.draft.tags.filter(tag => tag.name.startsWith('Author'));
    }).toEqual(expect.arrayContaining([
      expect.objectContaining({ name: 'AuthorReady', initial: false, writable: false }),
      expect.objectContaining({ name: 'AuthorCount', initial: 0, writable: false }),
      expect.objectContaining({ name: 'AuthorCaption', initial: '001设备', writable: false }),
      expect.objectContaining({ name: 'AuthorUnit', udt_type: 'AuthorUnitType', writable: false,
        initial: { Status: { Ready: false }, Count: 0, Recipe: { Name: '001设备' }, Slots: [0] } }),
    ]));
    const saved = await (await page.request.get('/api/project')).json();
    expect(saved.draft.tags.filter(tag => tag.name === 'AuthorUnit')).toHaveLength(1);
    expect(saved.active).toEqual(original.active);
    await page.reload();
    await page.getByRole('button', { name: 'Tags', exact: true }).click();
    await expect(panel.getByLabel('AuthorUnit writable', { exact: true })).not.toBeChecked();
    expect(errors).toEqual([]);
  } finally {
    // Leave the editor before restoring so its pending autosave cannot overwrite cleanup.
    await page.goto('/runtime');
    const state = await (await page.request.get('/api/project')).json();
    const restored = await page.request.put('/api/project/draft', {
      data: { project: original.draft, expected_revision: state.draft_revision },
    });
    expect(restored.ok(), await restored.text()).toBe(true);
  }
});
