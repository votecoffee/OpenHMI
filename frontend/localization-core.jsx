import React, { createContext, useContext, useEffect, useState } from 'react';
import { uiText } from './ui-text.mjs';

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

export function alarmMessage(alarm, language) { return alarm.messages?.[language.code] || alarm.message; }
