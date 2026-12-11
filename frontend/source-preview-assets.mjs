import { projectRequestHeaders } from './api.mjs';
import { candidateImageIds } from './source-preview-model.mjs';

const MAX_IMAGE = 8 * 1024 * 1024;
async function boundedBytes(response) {
  const reader = response.body.getReader(), chunks = [];
  let length = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.length;
      if (length > MAX_IMAGE) throw new Error('Preview image exceeds 8 MiB');
      chunks.push(value);
    }
  } finally { await reader.cancel().catch(() => {}); reader.releaseLock(); }
  const result = new Uint8Array(length);
  let offset = 0;
  for (const chunk of chunks) { result.set(chunk, offset); offset += chunk.length; }
  return result;
}

export function releasePreviewImages(images) {
  Object.values(images ?? {}).forEach(url => URL.revokeObjectURL(url));
}

export async function loadPreviewImages(project, request, context, { signal } = {}) {
  const urls = {};
  let total = 0;
  try {
    for (const id of candidateImageIds(project)) {
      signal?.throwIfAborted();
      if (!/^[a-f0-9]{64}$/.test(id)) throw new Error('Invalid preview image identity');
      if (typeof globalThis.crypto?.subtle?.digest !== 'function') throw new Error('Image verification requires HTTPS or localhost. Open source preview through a trusted origin.');
      let bytes;
      if (Object.hasOwn(request.images ?? {}, id)) {
        const encoded = request.images[id];
        if (typeof encoded !== 'string' || encoded.length > (MAX_IMAGE + 2) / 3 * 4) throw new Error('Invalid preview image payload');
        const binary = atob(encoded);
        bytes = Uint8Array.from(binary, character => character.charCodeAt(0));
      } else {
        const response = await fetch(`/api/canvas-images/${id}`, { cache: 'no-store', headers: projectRequestHeaders(),
          signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(15000)]) : AbortSignal.timeout(15000) });
        if (!response.ok || response.headers.get('X-OpenHMI-Project') !== context.project_instance
            || !response.headers.get('Content-Type')?.startsWith('image/webp')) {
          const error = new Error('Preview image availability/identity could not be confirmed');
          const source = response.headers.get('X-OpenHMI-Project');
          error.project_changed = /^[a-f0-9]{32}$/.test(source) && source !== context.project_instance;
          await response.body?.cancel().catch(() => {});
          error.status = response.status; throw error;
        }
        bytes = await boundedBytes(response);
      }
      total += bytes.length;
      if (bytes.length > MAX_IMAGE || total > 48 * 1024 * 1024) throw new Error('Preview images exceed the storage budget');
      const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(value => value.toString(16).padStart(2, '0')).join('');
      signal?.throwIfAborted();
      if (hash !== id) throw new Error('Preview image hash differs');
      urls[id] = URL.createObjectURL(new Blob([bytes], { type: 'image/webp' }));
    }
    return urls;
  } catch (error) { releasePreviewImages(urls); throw error; }
}

export async function loadPreviewStyles({ signal } = {}) {
  const response = await fetch('/static/vendor/app.css', { cache: 'no-cache',
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(10000)]) : AbortSignal.timeout(10000) });
  if (!response.ok || !response.headers.get('Content-Type')?.includes('text/css')) {
    await response.body?.cancel().catch(() => {});
    throw new Error('Preview styles are unavailable');
  }
  const text = await response.text();
  if (new TextEncoder().encode(text).length > 2 * 1024 * 1024) throw new Error('Preview styles exceed 2 MiB');
  return text;
}
