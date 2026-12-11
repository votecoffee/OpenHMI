import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('portable control download, preview and draft-only staging',async({page})=>{
  const original=(await (await page.request.get('/api/project')).json()).draft;
  const numeric=original.controls.find(control=>control.kind==='numeric');
  try {
    await page.goto('/control-packages');
    const panel=page.getByRole('region',{name:'Portable control packages'});
    await panel.getByLabel(numeric.label,{exact:true}).check();
    const downloading=page.waitForEvent('download');
    await panel.getByRole('button',{name:'Download selected controls'}).click();
    const download=await downloading;
    const data=JSON.parse(await readFile(await download.path(),'utf8'));
    expect(data.format).toBe('openhmi.controls');
    expect(data.controls).toHaveLength(1);
    const before=await (await page.request.get('/api/project')).json();
    await panel.getByLabel('Control package file').setInputFiles({name:'controls.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});
    await panel.getByRole('button',{name:'Preview import'}).click();
    await expect(panel.getByRole('status').filter({hasText:'Ready:'})).toBeVisible();
    expect((await (await page.request.get('/api/project')).json()).draft_revision).toBe(before.draft_revision);
    await panel.getByRole('button',{name:'Stage in draft'}).click();
    await expect(panel.getByRole('status')).toContainText('Package staged in the saved draft');
    const after=await (await page.request.get('/api/project')).json();
    expect(after.active).toEqual(before.active);
    expect(after.active_revision).toBe(before.active_revision);
    expect(after.draft.controls).toHaveLength(before.draft.controls.length+1);
    expect(after.draft.controls.at(-1).id).not.toBe(numeric.id);
    await panel.getByLabel('Control package file').setInputFiles({name:'unsupported.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({...data,version:2}))});
    await expect(panel.getByRole('status')).toContainText('Unsupported control package');
    expect((await (await page.request.get('/api/project')).json()).draft_revision).toBe(after.draft_revision);
  } finally {
    const latest=await (await page.request.get('/api/project')).json();
    const restored=await page.request.put('/api/project/draft',{data:{expected_revision:latest.draft_revision,project:original}});
    expect(restored.ok(),await restored.text()).toBe(true);
  }
});
