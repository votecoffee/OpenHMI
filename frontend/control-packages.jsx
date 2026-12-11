import React, { useContext, useEffect, useState } from 'react';
import { api, readRuntimeSnapshot } from './api.mjs';
import { SecurityContext } from './security-controls.jsx';
import { allowed } from './security-access.mjs';
import { packageExportRequest, packageImportRequest, isControlPackage, exportControls, previewControls, importControls } from './control-package-api.mjs';

export function ControlPackages() {
  const { session }=useContext(SecurityContext) || {};
  const [state,setState]=useState(null),[catalog,setCatalog]=useState(null),[screen,setScreen]=useState('overview');
  const [selected,setSelected]=useState([]),[fragment,setFragment]=useState(null),[tags,setTags]=useState({}),[groups,setGroups]=useState({});
  const [preview,setPreview]=useState(null),[busy,setBusy]=useState(false),[message,setMessage]=useState('');
  const [connections,setConnections]=useState({});
  const canEdit=allowed(session,'project.edit');
  async function load() {
    const [next,choices]=await Promise.all([readRuntimeSnapshot('/api/project'),api('/api/catalog')]);
    setState(next);setCatalog(choices);setPreview(null);setSelected([]);
    setScreen(previous=>previous==='overview' || next.draft.screens.some(item=>item.id===previous) ? previous : 'overview');
  }
  useEffect(()=>{ if(canEdit) load().catch(error=>{setState(null);setMessage(error.message);}); else {setState(null);setCatalog(null);setFragment(null);setPreview(null);} },[canEdit]);
  const screens=state ? [{id:'overview',title:state.draft.title,controls:state.draft.controls,layout:state.draft.layout},...state.draft.screens] : [];
  const current=screens.find(item=>item.id===screen);
  const objects=current ? [...current.controls.map(item=>({id:item.id,label:item.label})),
    ...Object.entries(current.layout?.containers ?? {}).map(([id])=>({id,label:`Container ${id}`})),
    ...Object.entries(current.layout?.decorations ?? {}).map(([id,item])=>({id,label:item.label}))] : [];
  async function execute(callback) { setBusy(true);setMessage('');try { await callback(); } catch(error) {setMessage(error.message);setPreview(null);} finally {setBusy(false);} }
  function body() { return packageImportRequest(state,fragment,screen,tags,groups,0,0,connections); }
  function resolvedTag(name) {
    for(const [old,target] of Object.entries(tags).sort((a,b)=>b[0].length-a[0].length))
      if(name===old || name.startsWith(old+'.')) return target+name.slice(old.length);
    return name;
  }
  async function download() {
    const data=await exportControls(packageExportRequest(state,screen,selected));
    if(!isControlPackage(data)) throw new Error('Control package response could not be confirmed');
    const url=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download='openhmi-controls.json';link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);setMessage('Selected controls exported. Groups and container members are included together.');
  }
  async function choose(file) {
    setPreview(null);setFragment(null);setTags({});setGroups({});setConnections({});
    if(!file) return;
    if(file.size>16*1024*1024) throw new Error('Control package exceeds 16 MiB');
    const value=JSON.parse(await file.text());
    if(!isControlPackage(value)) throw new Error('Unsupported control package');
    setFragment(value);setMessage('Package loaded for review. Preview validates it against this draft.');
  }
  return <section className="engineering" aria-label="Portable control packages"><h1>Control packages</h1>
    <p>Move controls, canvas groups and UDT faceplates between projects. Imports change the saved draft; use the designer to review and Apply live separately.</p>
    {!canEdit ? <p>Sign in with project-edit permission.</p> : <>
      <button disabled={busy} onClick={()=>execute(load)}>Refresh saved draft</button>
      <p>Save any open designer changes before using this page.</p>
      <label>Screen <select value={screen} disabled={busy} onChange={event=>{setScreen(event.target.value);setSelected([]);setPreview(null);}}>
        {screens.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <fieldset disabled={busy || !state}><legend>Export selection</legend>
        {objects.map(item=><label key={item.id} style={{display:'block'}}><input type="checkbox" checked={selected.includes(item.id)}
          onChange={event=>setSelected(event.target.checked ? [...selected,item.id] : selected.filter(id=>id!==item.id))}/>{item.label}</label>)}
        <button disabled={!selected.length} onClick={()=>execute(download)}>Download selected controls</button>
      </fieldset>
      <fieldset disabled={busy || !state}><legend>Import package</legend>
        <label>Control package file <input type="file" accept=".json" onChange={event=>execute(()=>choose(event.target.files?.[0]))}/></label>
        {fragment && <><p>{fragment.controls.length} selected controls. Review destination bindings:</p>
          {Object.keys(fragment.tags).map(name=><label key={name} style={{display:'block'}}>{name}<select value={resolvedTag(name)}
            onChange={event=>{setTags({...tags,[name]:event.target.value});setPreview(null);}}>
            <option value={resolvedTag(name)}>{resolvedTag(name)} (current mapping)</option>{catalog?.tags.filter(item=>item.name!==resolvedTag(name)).map(item=><option key={item.name}>{item.name}</option>)}
          </select></label>)}
          {fragment.security_groups.map(name=><label key={name} style={{display:'block'}}>Security group {name}<select value={groups[name] ?? name}
            onChange={event=>{setGroups({...groups,[name]:event.target.value});setPreview(null);}}>
            <option value={name}>{name} (same name)</option>{catalog?.security_groups.filter(item=>item!==name).map(item=><option key={item}>{item}</option>)}
          </select></label>)}
          {(fragment.connections ?? []).map(name=><label key={name} style={{display:'block'}}>Connection {name}<select value={connections[name] ?? name}
            onChange={event=>{setConnections({...connections,[name]:event.target.value});setPreview(null);}}>
            <option value={name}>{name} (same ID)</option>{state.draft.connections.filter(item=>item.id!==name).map(item=><option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label>)}
          <button onClick={()=>execute(async()=>{const next=await previewControls(body());if(typeof next?.ready!=='boolean' || !Array.isArray(next.unresolved)) throw new Error('Import preview could not be confirmed');setPreview(next);})}>Preview import</button>
          {preview && <p role="status">{preview.ready ? `Ready: ${preview.control_count} controls, ${preview.image_count} images.` : `Resolve ${preview.unresolved.length} destination bindings before staging.`}</p>}
          <button disabled={!preview?.ready} onClick={()=>execute(async()=>{await importControls(body());await load();setFragment(null);setMessage('Package staged in the saved draft. Open the designer to review it; the live project is unchanged.');})}>Stage in draft</button>
        </>}
      </fieldset><a href="/">Open designer</a>
    </>}{message && <p role="status">{message}</p>}</section>;
}
