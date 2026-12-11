import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createConfig } from './controls.jsx';
import { engineeringCatalog } from './engineering-catalog.mjs';
import { ScreenControls, ScreenFrame } from './screen-frame.jsx';
import { CanvasSurface } from './canvas-surface.jsx';
import { toEditor, scopedScreen, controlTypes } from './model.mjs';
import { Live } from './live-quality.jsx';
import { SecurityContext } from './security-controls.jsx';
import { Localization } from './localization-core.jsx';
import { previewLiveSnapshot } from './source-preview-model.mjs';

function SnapshotScreen({ project, screenId, catalog }) {
  const config = createConfig(engineeringCatalog(catalog, project));
  for (const component of Object.values(config.components)) {
    const Original = component.render;
    component.render = props => <Original {...props} puck={{ isEditing: true }} />;
  }
  const screen = scopedScreen(project, screenId), data = toEditor(screen);
  return <ScreenControls.Provider value={screen.controls}><ScreenFrame {...data.root.props} puck={{ isEditing: true }}
    canvas={screen.layout ? <CanvasSurface data={data} config={config} /> : null}>
    {!screen.layout && screen.controls.map(control => {
      const Component = config.components[controlTypes[control.kind]]?.render;
      if (!Component) throw new Error('Candidate control renderer is unavailable');
      return <Component key={control.id} {...data.content.find(item => item.props.id === control.id).props} />;
    })}
  </ScreenFrame></ScreenControls.Provider>;
}

export function renderSourceSnapshot(project, screenId, catalog, live) {
  return renderToStaticMarkup(<Localization project={project}><SecurityContext.Provider value={{ session: null }}>
    <Live.Provider value={previewLiveSnapshot(live, project)}>
      <SnapshotScreen project={project} screenId={screenId} catalog={catalog} />
    </Live.Provider></SecurityContext.Provider></Localization>);
}

export function snapshotDocument(markup, css, images) {
  const template = document.createElement('template');
  template.innerHTML = markup;
  template.content.querySelectorAll('script,iframe,object,embed,link,base').forEach(node => node.remove());
  const imageUrl = value => images[/^\/api\/canvas-images\/([a-f0-9]{64})$/.exec(value ?? '')?.[1]]
    ?? (/^\/static\/assets\/flags\/[a-z-]+\.svg$/.test(value ?? '') ? value : '');
  template.content.querySelectorAll('img').forEach(node => {
    const url = imageUrl(node.getAttribute('src'));
    if (url) node.setAttribute('src', url); else node.removeAttribute('src');
    node.removeAttribute('srcset');
  });
  template.content.querySelectorAll('image').forEach(node => {
    const url = imageUrl(node.getAttribute('href') || node.getAttribute('xlink:href'));
    node.removeAttribute('xlink:href');
    if (url) node.setAttribute('href', url); else node.removeAttribute('href');
  });
  template.content.querySelectorAll('*').forEach(node => {
    for (const attr of [...node.attributes]) if (/^on/i.test(attr.name)) node.removeAttribute(attr.name);
    if (node.localName === 'a') node.removeAttribute('href');
    if (node.hasAttribute('style')) node.setAttribute('style', node.getAttribute('style').replace(
      /url\(["']?(\/api\/canvas-images\/[a-f0-9]{64})["']?\)/g, (_, path) => imageUrl(path) ? `url("${imageUrl(path)}")` : 'none'));
    if (['button', 'input', 'select', 'textarea', 'fieldset'].includes(node.localName)) node.setAttribute('disabled', '');
  });
  const html = template.innerHTML;
  if (new TextEncoder().encode(html).length > 16 * 1024 * 1024) throw new Error('Rendered preview exceeds 16 MiB');
  return `<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; connect-src 'none'; img-src blob: data: ${location.origin}/static/assets/flags/; style-src 'unsafe-inline'; font-src 'self'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"><style>${css.replace(/<\/style/gi, '<\\/style')}</style></head><body><main inert style="pointer-events:none">${html}</main></body></html>`;
}
