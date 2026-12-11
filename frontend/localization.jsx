import React, { createContext, useContext, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';

import { uiText } from './ui-text.mjs';
export { uiText } from './ui-text.mjs';

const Context = createContext(null);
const english = { code: 'en', name: 'English', flag: 'us', direction: 'ltr', translations: {} };
const format = (value, params = {}) => value.replace(/\{(\w+)\}/g, (match, name) =>
  Object.hasOwn(params, name) ? String(params[name]) : match);
const defaultUi = (key, params) => format(uiText[key] ?? key, params);

export function Localization({ project, children }) {
  const languages = project.languages?.length ? project.languages : [english];
  const [code, setCode] = useState(() => {
    try { return localStorage.getItem('openhmi.language') || project.default_language || 'en'; }
    catch { return project.default_language || 'en'; }
  });
  const language = languages.find(item => item.code === code)
    || languages.find(item => item.code === project.default_language) || languages[0];
  useEffect(() => {
    document.documentElement.lang = language.code;
    document.documentElement.dir = language.direction || 'ltr';
  }, [language.code, language.direction]);
  function choose(next) {
    setCode(next);
    try { localStorage.setItem('openhmi.language', next); } catch { /* Selection still works without storage. */ }
  }
  function text(key, fallback, params = {}) {
    const value = language.translations?.[key] || (fallback ?? key);
    return format(value, params);
  }
  return <Context.Provider value={{ language, languages, choose, text, ui: (key, params) => text(`ui.${key}`, uiText[key], params) }}>{children}</Context.Provider>;
}

export function useLocalization() { return useContext(Context); }
export function useUi() { return useContext(Context)?.ui ?? defaultUi; }

export function formatLocalDateTime(date, code, options) {
  try { return date.toLocaleString(code, options); }
  catch { return date.toLocaleString(undefined, options); }
}

export function LanguageSelector() {
  const { language, languages, choose, ui } = useLocalization();
  const [index, setIndex] = useState(null);
  const selector = useRef(null);
  const trigger = useRef(null);
  const menu = useRef(null);
  const menuId = useId();
  const others = languages.filter(item => item.code !== language.code);
  const last = others.length - 1;
  const active = index === null || last < 0 ? null : Math.min(index, last);
  const activeCode = active === null ? null : others[active].code;
  const open = active !== null;
  useLayoutEffect(() => {
    if (active !== null) menu.current.children[active]?.focus();
    else if (index !== null) setIndex(null);
  }, [active, activeCode, index]);
  useEffect(() => {
    if (!open) return;
    function dismiss(event) {
      if (!selector.current?.contains(event.target)) setIndex(null);
    }
    document.addEventListener('pointerdown', dismiss, true);
    return () => document.removeEventListener('pointerdown', dismiss, true);
  }, [open]);
  function close() {
    setIndex(null);
    trigger.current.focus();
  }
  function key(event) {
    if (open && event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (open && event.key === 'Tab') {
      close();
      return;
    }
    let next;
    switch (event.key) {
      case 'ArrowDown': next = active === null || active === last ? 0 : active + 1; break;
      case 'ArrowUp': next = active === null || active === 0 ? last : active - 1; break;
      case 'Home': if (open) next = 0; break;
      case 'End': if (open) next = last; break;
      default: break;
    }
    if (next === undefined || last < 0) return;
    event.preventDefault();
    setIndex(next);
  }
  return <div ref={selector} className="language-selector" onKeyDown={key} onBlur={event => {
    if (open && !event.currentTarget.contains(event.relatedTarget)) setIndex(null);
  }}>
    <button ref={trigger} type="button" className="language-button" aria-label={ui('languageSelector', { name: language.name })}
      aria-expanded={open} aria-haspopup="menu" aria-controls={open ? menuId : undefined}
      disabled={last < 0} onClick={() => open ? close() : setIndex(0)}>
      <img src={`/static/assets/flags/${language.flag}.svg`} alt={language.name} /><span aria-hidden="true">▾</span>
    </button>
    {open && <div ref={menu} id={menuId} className="language-menu" role="menu" aria-label={ui('configuredLanguages')}>
      {others.map(item => <button key={item.code} type="button" role="menuitem" tabIndex={-1} lang={item.code}
        onClick={() => { choose(item.code); close(); }}>
        <img src={`/static/assets/flags/${item.flag}.svg`} alt="" /><span>{item.name}</span>
      </button>)}
    </div>}
  </div>;
}

export function alarmMessage(alarm, language) { return alarm.messages?.[language.code] || alarm.message; }
