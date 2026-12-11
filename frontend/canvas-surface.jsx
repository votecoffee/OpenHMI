import React, { useLayoutEffect, useRef, useState } from 'react';
import { useLocalization } from './localization-core.jsx';
import { projectImagePath } from './project-image-ref.mjs';
import { lookup, decorationEntries, topObjects } from './canvas-objects.mjs';
import { CanvasTabs } from './canvas-tabs.jsx';
import './canvas.css';

const boxStyle = box => ({ left: box.x, top: box.y, width: box.width, height: box.height, zIndex: box.z + 1 });

function Decoration({ object }) {
  return object.kind === 'image'
    ? <img className="canvas-decoration-art" src={projectImagePath(object.image)} alt="" draggable={false} />
    : <span className={`canvas-decoration-art canvas-decoration-${object.kind}`} style={{ backgroundColor: object.fill }} aria-hidden="true" />;
}

function renderBlock(config, item, editing) {
  const component = config.components[item.type];
  const Component = component?.render;
  return Component ? <Component {...component.defaultProps} {...item.props} puck={{ isEditing: editing }} /> : null;
}

export function CanvasSurface({ data, config, editor }) {
  const { layout } = data.root.props;
  const content = new Map(data.content.map(item => [item.props.id, item]));
  const editing = !!editor;
  const { ui } = useLocalization();
  const runtimeViewport = useRef(null);
  const [fit, setFit] = useState(false);
  const [fitZoom, setFitZoom] = useState(1);
  useLayoutEffect(() => {
    if (editing || !fit) return;
    const viewport = runtimeViewport.current;
    function resize() {
      if (viewport.clientWidth > 0) setFitZoom(Math.min(1, viewport.clientWidth / layout.width));
    }
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(viewport);
    return () => observer.disconnect();
  }, [editing, fit, layout.width]);
  const zoom = editing ? editor.zoom : fit ? fitZoom : 1;
  return <>{!editing && <div className="canvas-view-controls" role="group" aria-label={ui('canvasDisplay')}>
    <button type="button" aria-pressed={!fit} onClick={() => setFit(false)}>{ui('canvasActualSize')}</button>
    <button type="button" aria-pressed={fit} onClick={() => setFit(true)}>{ui('canvasFitWidth')}</button>
    <span>{ui('canvasDisplayScale', { percent: Math.round(zoom * 100) })}</span>
  </div>}
  <div ref={editor?.viewport ?? runtimeViewport}
    className={`canvas-scroll${editor?.panMode ? ' canvas-pan-mode' : ''}${editor?.panning ? ' canvas-panning' : ''}`} dir="ltr"
    onPointerDownCapture={editor?.startPan}
    onPointerMove={editor?.movePan}
    onPointerUp={editor?.finishPan}
    onPointerCancel={editor?.finishPan}
    onLostPointerCapture={editor?.finishPan}
    onClickCapture={editor?.panMode ? event => { event.preventDefault(); event.stopPropagation(); } : undefined}>
    <div ref={editor?.surface} className={`hmi-canvas${editing && layout.snap ? ' canvas-grid' : ''}`} dir="ltr"
      aria-label={editing ? 'Freeform canvas' : 'Freeform screen'}
      style={{ width: layout.width, height: layout.height, '--canvas-grid': layout.grid + 'px', zoom }}
      onClick={event => {
        if (event.target === event.currentTarget && event.nativeEvent.pointerType === 'touch') editor?.clearSelection();
      }}
      onPointerDown={editor?.startMarquee}
      onPointerMove={editor?.moveMarquee}
      onPointerUp={editor?.finishMarquee}
      onPointerCancel={editor?.cancelMarquee}
      onLostPointerCapture={editor?.cancelMarquee}
      onDragOver={editing ? event => event.preventDefault() : undefined}
      onDrop={editor?.drop}>
      {layout.background && <img className="canvas-background" src={projectImagePath(layout.background)} alt="" draggable={false} />}
      <div className="canvas-background-objects" aria-hidden="true">
        {decorationEntries(layout).filter(([, object]) => object.locked).sort((a, b) => a[1].z - b[1].z)
          .map(([key, object]) => <div key={key} data-canvas-object={key} data-background-locked=""
            className="canvas-object" style={boxStyle(object)}><Decoration object={object} /></div>)}
      </div>
      {topObjects(layout).map(([key, box]) => {
        const container = lookup(layout.containers, key), item = content.get(key), decoration = lookup(layout.decorations, key);
        const selection = editor?.selected.includes(key);
        const label = decoration?.label || item?.props.label || (container?.mode === 'tabs' ? 'Tabs container' : container?.mode === 'grid' ? 'Grid container' : 'Scrollable stack');
        return <div key={key} data-canvas-object={key} className={`canvas-object${selection ? ' canvas-selected' : ''}${decoration && !editing ? ' canvas-decorative' : ''}`} style={boxStyle(box)}>
          <div className="canvas-object-body" inert={editing || undefined}>
            {decoration ? <Decoration object={decoration} /> : container?.mode === 'tabs' ? <CanvasTabs key={`${data.root.props.screen_id}:${key}`} id={data.root.props.screen_id === 'overview' ? key : `${data.root.props.screen_id}__${key}`}
              container={container} editing={editing} preview={editor?.tabPanels?.[key]} renderMember={member => content.has(member) && renderBlock(config, content.get(member), editing)} /> : container ? <div className={`canvas-container canvas-container-${container.mode}`}
              style={{ '--container-columns': container.columns }}>
              {container.members.map(member => content.has(member) && <div key={member} className="canvas-member">
                {renderBlock(config, content.get(member), editing)}
              </div>)}
            </div> : item && renderBlock(config, item, editing)}
          </div>
          {editing && <>
            <button type="button" aria-label={'Select and move ' + label} aria-pressed={selection}
              className="canvas-move" onPointerDown={event => editor.begin(event, key)}
              onClick={event => { if (event.detail === 0) editor.selectObject(key, event.shiftKey); }} />
            {selection && <button type="button" aria-label={'Resize ' + label} className="canvas-resize"
              onPointerDown={event => editor.begin(event, key, true)} />}
          </>}
        </div>;
      })}
      {editor?.marquee && <div className="canvas-marquee" aria-hidden="true"
        style={{ left: editor.marquee.x, top: editor.marquee.y, width: editor.marquee.width, height: editor.marquee.height }} />}
    </div>
  </div></>;
}
