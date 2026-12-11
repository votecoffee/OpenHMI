import React, { useState } from 'react';
import { AlarmSettings } from './alarm-settings.jsx';
import { projectTranslationEntries } from './project-translations.mjs';

export { getSettings } from './project-metadata.mjs';

export function ProjectSettings({ tab, settings, controls, title, catalog, onChange, layout }) {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [flag, setFlag] = useState('cn');
  const [selected, setSelected] = useState(settings.default_language);
  const [error, setError] = useState('');
  const language = settings.languages.find(item => item.code === selected) || settings.languages[0];
  function updateLanguage(next) {
    onChange({ ...settings, languages: settings.languages.map(item => item.code === language.code ? next : item) });
  }
  function addLanguage(event) {
    event.preventDefault();
    if (!/^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$/.test(code) || !name.trim() || settings.languages.some(item => item.code.toLowerCase() === code.toLowerCase())) {
      setError('Enter a unique language code and a language name.'); return;
    }
    onChange({ ...settings, languages: [...settings.languages, { code, name: name.trim(), flag, direction: 'ltr', translations: {} }] });
    setSelected(code); setCode(''); setName(''); setError('');
  }
  const entries = projectTranslationEntries({ title, layout, controls, settings });
  if (tab === 'languages') return <section className="project-settings" aria-label="Language settings">
    <h2>Project languages</h2><p>Only added languages appear in the runtime flag selector. Empty translations use the source text.</p>
    <form className="settings-add" onSubmit={addLanguage}>
      <label>Language code<input aria-label="New language code" placeholder="zh-CN" value={code} onChange={event => setCode(event.target.value)} maxLength={35} /></label>
      <label>Language name<input aria-label="New language name" placeholder="简体中文" value={name} onChange={event => setName(event.target.value)} maxLength={60} /></label>
      <label>Flag<select aria-label="New language flag" value={flag} onChange={event => setFlag(event.target.value)}>{catalog.flags.map(value => <option key={value}>{value}</option>)}</select></label>
      <img className="flag-preview" src={`/static/assets/flags/${flag}.svg`} alt="Selected flag" /><button>Add language</button>
    </form>{error && <p role="alert">{error}</p>}
    <label>Default language<select value={settings.default_language} onChange={event => onChange({ ...settings, default_language: event.target.value })}>
      {settings.languages.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
    </select></label>
    <div className="language-list">{settings.languages.map(item => <div key={item.code}>
      <img src={`/static/assets/flags/${item.flag}.svg`} alt="" /><span>{item.name} ({item.code})</span>
      <button disabled={item.code === settings.default_language} onClick={() => onChange({ ...settings, languages: settings.languages.filter(language => language.code !== item.code) })}>Remove {item.name}</button>
    </div>)}</div>
    <h3>Translations</h3><label>Translation language<select value={language.code} onChange={event => setSelected(event.target.value)}>
      {settings.languages.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
    </select></label>
    <label>Text direction<select value={language.direction || 'ltr'} onChange={event => updateLanguage({ ...language, direction: event.target.value })}>
      <option value="ltr">Left to right</option><option value="rtl">Right to left</option></select></label>
    <table><thead><tr><th>Text key</th><th>Source</th><th>{language.name}</th></tr></thead><tbody>
      {entries.map(([key, source]) => <tr key={key}><td>{key}</td><td>{source}</td><td><input aria-label={`${key} translation`} value={language.translations?.[key] || ''} maxLength={2000}
        onChange={event => updateLanguage({ ...language, translations: { ...language.translations, [key]: event.target.value } })} /></td></tr>)}
    </tbody></table>
  </section>;
  return <AlarmSettings settings={settings} catalog={catalog} onChange={onChange} />;
}
