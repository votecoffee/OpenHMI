import React, { useContext } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as legacy from '../frontend/security.jsx';
import { allowed, canInspect } from '../frontend/security-access.mjs';
import { SecurityContext, openLogin, CurrentUser, SecurityLock } from '../frontend/security-controls.jsx';
import { SecurityBar } from '../frontend/security-login.jsx';
import { SecurityAdmin } from '../frontend/security-admin.jsx';
import { Localization } from '../frontend/localization-core.jsx';

export function securityModulesContract(request) {
  const render = (session, Provider, User, Lock) => {
    let same;
    function Probe() {
      same = useContext(SecurityContext) === useContext(legacy.SecurityContext);
      return <><User label="Current operator" /><Lock label="Protected control" permission="runtime.write" groups={['Writers']} /></>;
    }
    const html = renderToStaticMarkup(<Localization project={{}}><Provider value={{ session }}><Probe /></Provider></Localization>);
    return { html, same };
  };
  const previous = globalThis.window, events = [];
  try {
    globalThis.window = { dispatchEvent: event => { events.push(event.type); return true; } };
    openLogin(); legacy.openLogin();
  } finally {
    if (previous === undefined) delete globalThis.window;
    else globalThis.window = previous;
  }
  return { compatible: Object.entries({ allowed, canInspect, SecurityContext, openLogin, CurrentUser,
      SecurityLock, SecurityBar, SecurityAdmin }).every(([name, value]) => value === legacy[name]), events,
    access: request.cases.map(item => ({ allowed: allowed(item.session, item.permission, item.groups),
      inspect: canInspect(item.session, item.permission) })),
    canonical: request.sessions.map(session => render(session, SecurityContext.Provider, CurrentUser, SecurityLock)),
    legacy: request.sessions.map(session => render(session, legacy.SecurityContext.Provider, legacy.CurrentUser, legacy.SecurityLock)) };
}
