import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as core from '../frontend/localization-core.jsx';
import { LanguageSelector } from '../frontend/language-selector.jsx';
import { uiText } from '../frontend/ui-text.mjs';
import * as legacy from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function localizationCoreContract(request) {
  const render = (project, Provider) => {
    let snapshot;
    function Probe() {
      const current = core.useLocalization(), previous = legacy.useLocalization();
      snapshot = { sharedContext: current === previous, sharedUi: core.useUi() === legacy.useUi(),
        language: current.language.code, direction: current.language.direction,
        text: current.text('probe.label', 'Fallback {count} {enabled} {unknown}', { count: 0, enabled: false }),
        ui: current.ui('on'), alarm: core.alarmMessage(request.alarm, current.language) };
      return <div>{snapshot.text}<LanguageSelector /></div>;
    }
    const html = renderToStaticMarkup(<Provider project={project}><Probe /></Provider>);
    return { html, snapshot };
  };
  let fallback;
  function Outside() { fallback = { same: core.useUi() === legacy.useUi(), text: core.useUi()('on') }; return null; }
  renderToStaticMarkup(<Outside />);
  return { compatible: Object.keys(core).every(name => core[name] === legacy[name])
      && LanguageSelector === legacy.LanguageSelector && uiText === legacy.uiText,
    canonical: request.cases.map(project => render(project, core.Localization)),
    legacy: request.cases.map(project => render(project, legacy.Localization)), fallback,
    project: toProject(toEditor(request.project), request.project) };
}
