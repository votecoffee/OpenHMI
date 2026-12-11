import { api, json } from './api.mjs';

export function packageExportRequest(snapshot,screen,selected) {
  return {project_instance:snapshot.project_instance,expected_revision:snapshot.draft_revision,screen,selected_ids:selected};
}
export function packageImportRequest(snapshot,fragment,screen,tags={},groups={},x=0,y=0,connections={}) {
  return {project_instance:snapshot.project_instance,expected_revision:snapshot.draft_revision,package:fragment,screen,tags,security_groups:groups,connections,x,y};
}
export function isControlPackage(value) {
  return value?.format==='openhmi.controls' && value.version===1 && Array.isArray(value.controls)
    && value.controls.length<=100 && value.tags!==null && typeof value.tags==='object' && !Array.isArray(value.tags)
    && Array.isArray(value.security_groups) && value.security_groups.every(group=>typeof group==='string')
    && (value.connections===undefined || (Array.isArray(value.connections) && value.connections.every(item=>typeof item==='string')));
}
export function exportControls(body) { return api('/api/control-packages/export',json('POST',body)); }
export function isPackagePreview(data,body) {
  return data?.project_instance===body.project_instance && data.draft_revision===body.expected_revision
    && typeof data.ready==='boolean' && Array.isArray(data.unresolved) && data.unresolved.length<=5164
    && data.ready===(data.unresolved.length===0)
    && Number.isSafeInteger(data.control_count) && data.control_count>=0 && data.control_count<=100
    && Number.isSafeInteger(data.image_count) && data.image_count>=0 && data.image_count<=8
    && data.unresolved.every(item=>['tag','security_group','connection'].includes(item?.kind)
      && typeof item.source==='string' && [...item.source].length>0 && [...item.source].length<=361
      && typeof item.target==='string' && [...item.target].length>0 && [...item.target].length<=361
      && (item.expected_type===undefined || item.expected_type===null || ['boolean','integer','number','string','struct'].includes(item.expected_type)));
}
export async function previewControls(body) {
  const data=await api('/api/control-packages/preview',json('POST',body));
  if(!isPackagePreview(data,body)) throw new Error('Import preview could not be confirmed. Refresh the saved draft.');
  return data;
}
export async function importControls(body) {
  const data=await api('/api/control-packages/import',json('POST',body));
  if(data?.project_instance!==body.project_instance || data.draft_revision!==body.expected_revision+1)
    throw new Error('Import result could not be confirmed. Refresh the saved draft before trying again.');
  return data;
}
