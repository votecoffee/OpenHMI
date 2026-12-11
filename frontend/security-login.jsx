import React, { useEffect, useState } from 'react';
import { api, json } from './api.mjs';
import { PublicationStation } from './publication-station.jsx';
import { Popup, TouchEntry } from './touch-entry.jsx';
import { useUi } from './localization-core.jsx';

export function SecurityBar({ session, refresh, plcConfigured }) {
  const ui = useUi();
  const [loginOpen, setLoginOpen] = useState(false), [keyboard, setKeyboard] = useState('');
  useEffect(() => { const open = () => setLoginOpen(true); window.addEventListener('openhmi-login', open); return () => window.removeEventListener('openhmi-login', open); }, []);
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [provider, setProvider] = useState('local');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  async function login(event) {
    event.preventDefault(); setBusy(true); setMessage('');
    try { await api('/api/security/login', json('POST', { name, password, provider })); await refresh(); setLoginOpen(false); }
    catch (error) { setMessage(error.message); }
    finally { setPassword(''); setBusy(false); }
  }
  return <section className="security-bar" aria-label={ui('hmiLogin')}>
    {!session ? <span>{ui('loginStatusUnavailable')}</span> : session.user ? <>
      <span>{ui('hmiSignedIn')} <strong>{session.user.name}</strong> ({session.user.provider}) · {session.user.groups.join(', ')}</span>
      <button disabled={busy} onClick={async () => { setBusy(true); try { await api('/api/security/logout', json('POST', {})); await refresh(); } catch (error) { setMessage(error.message); } finally { setBusy(false); } }}>{ui('signOutHmi')}</button>
    </> : session.configured ? <span>{ui('hmiSignedOut')}</span> : <span>{plcConfigured ? 'Unsecured HMI' : 'Unsecured simulation'} — create an administrator with openhmi-security to enable HMI login.</span>}
    {session?.configured && <button onClick={() => setLoginOpen(true)}>{ui('openHmiLogin')}</button>}
    {loginOpen && <Popup title={ui('hmiLogin')} close={() => { setLoginOpen(false); setPassword(''); }}><form onSubmit={login}>
      <label>{ui('loginAccountType')}<select value={provider} onChange={event => setProvider(event.target.value)}><option value="local">{ui('localHmiAccount')}</option>{session?.windows_enabled && session?.windows_available && <option value="windows">{ui('windowsAccount')}</option>}</select></label>
      <label>{ui('hmiUser')}<input autoComplete="username" value={name} onChange={event => setName(event.target.value)} required /></label>
      <label>{ui('hmiPassword')}<input type="password" autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} required /></label>
      <button type="button" onClick={() => setKeyboard('name')}>{ui('userKeyboard')}</button><button type="button" onClick={() => setKeyboard('password')}>{ui('passwordKeyboard')}</button>
      <button disabled={busy}>{ui('signInHmi')}</button>
      {message && <p role="alert">{message}</p>}</form></Popup>}
    {keyboard && <TouchEntry title={ui(keyboard === 'name' ? 'userKeyboard' : 'passwordKeyboard')} initial={keyboard === 'name' ? name : password} secret={keyboard === 'password'} close={() => setKeyboard('')} accept={value => keyboard === 'name' ? setName(value) : setPassword(value)} />}
    <PublicationStation session={session} /><a href="/security">Security</a>{message && <span role="alert">{message}</span>}
  </section>;
}
