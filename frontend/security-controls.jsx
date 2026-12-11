import React, { createContext, useContext, useState } from 'react';
import { Popup } from './touch-entry.jsx';
import { useUi } from './localization-core.jsx';

export const SecurityContext = createContext(null);
export function openLogin() { window.dispatchEvent(new Event('openhmi-login')); }
export function CurrentUser({ label = 'Current user' }) {
  const { session } = useContext(SecurityContext) || {};
  const ui = useUi();
  return <article className="hmi-control hmi-current-user" data-control="current_user"><span>{label}</span><strong>{session ? (session.user?.name || (session.configured ? ui('hmiSignedOut') : 'Unsecured simulation')) : ui('loginStatusUnavailable')}</strong><button onClick={openLogin}>{ui('openHmiLogin')}</button></article>;
}

export function SecurityLock({ label, permission, groups = [], additionalGroups = [] }) {
  const { session } = useContext(SecurityContext) || {};
  const ui = useUi();
  const [show, setShow] = useState(false);
  const required = [...new Set([...groups, ...additionalGroups])];
  const legend = (session?.groups || []).filter(group => required.length ? required.includes(group.name) : group.permissions.includes(permission));
  return <><div role="button" tabIndex={0} onKeyDown={event => { if (['Enter', ' '].includes(event.key)) { event.preventDefault(); setShow(true); } }} className="security-lock-cover" style={{ '--security-color': legend[0]?.color }} aria-label={`Locked: ${label}`} onClick={() => setShow(true)}>{legend.length ? legend.map(group => <span key={group.name} title={group.name} style={{ background: group.color }}>🔒</span>) : <span>🔒</span>}</div>
    {show && <Popup title="Security group legend" close={() => setShow(false)}><p>{label} requires permission <strong>{permission}</strong>.</p>
      {!!groups.length && <p>Button/edit groups (any): {groups.join(', ')}</p>}{!!additionalGroups.length && <p>Command groups (any, also required): {additionalGroups.join(', ')}</p>}<p>Security administrators may override group membership; the operation permission is still required.</p>
      <ul>{legend.map(group => <li key={group.name}><i className="security-swatch" style={{ background: group.color }} />{group.name}</li>)}</ul><p>Color and group names identify the required access. PLC enable conditions are checked separately.</p><button onClick={() => { setShow(false); openLogin(); }}>{ui('openHmiLogin')}</button></Popup>}</>;
}
