import React, { useState } from 'react';
import { uiText } from './localization.jsx';
import { AlarmSettings } from './alarm-settings.jsx';
import { defaultGridColumns } from './grid-columns.mjs';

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
  function controlEntries(control, id) {
    const key = `control.${id}`;
    return [
      [key + '.label', control.label],
      ...['unit', 'x_unit', 'y_unit', 'alt_text'].filter(field => field in control).map(field => [key + '.' + field, control[field]]),
      ...(['indicator', 'state_image'].includes(control.kind) ? [[key + '.on_text', control.on_text || 'ON'], [key + '.off_text', control.off_text || 'OFF']] : []),
      ...(control.states || []).map(state => [`${key}.state.${state.value}`, state.label]),
      ...(control.steps || []).map(step => [`${key}.step.${step.id}`, step.label]),
      ...(control.rows || []).flatMap(row => [[`${key}.row.${row.id}.label`, row.label], [`${key}.row.${row.id}.unit`, row.unit]]),
      ...(control.kind === 'tag_grid' ? control.columns ?? defaultGridColumns : []).map(column => [`${key}.column.${column.key}`, column.label]),
      ...(control.options || []).map((option, index) => [`${key}.choice.${index}`, option.label]),
      ...(control.bits || []).map(bit => [`${key}.bit.${bit.bit}`, bit.label]),
      ...(control.lamps || []).map((lamp, index) => [`${key}.lamp.${index}`, lamp.label]),
      ...(control.checks || []).map((check, index) => [`${key}.check.${index}`, check.label]),
      ...(Array.isArray(control.series) ? control.series.flatMap((series, index) => [
        [`${key}.series.${index}.label`, series.label || series.tag || `${series.x_tag} / ${series.y_tag}`],
        ...('unit' in series ? [[`${key}.series.${index}.unit`, series.unit]] : []),
      ]) : []),
    ];
  }
  const panelEntries = (layout, prefix = '') => Object.entries(layout?.containers ?? {}).flatMap(([id, container]) =>
    (container.panels ?? []).map(panel => [`control.${prefix}${id}.panel.${panel.id}`, panel.label]));
  const entries = [['screen.title', title], ...panelEntries(layout), ...controls.flatMap(control => controlEntries(control, control.id)),
    ...(settings.screens || []).flatMap(screen => [[`screen.${screen.id}.title`, screen.title],
      ...panelEntries(screen.layout, screen.id + '__'), ...screen.controls.flatMap(control => controlEntries(control, `${screen.id}__${control.id}`))]),
    ...settings.alarms.flatMap(alarm => [['message', alarm.message], ['cause', alarm.cause || ''], ['response', alarm.response || '']].map(([field, value]) => [`alarm.${alarm.id}.${field}`, value])), ...Object.entries(uiText).map(([key, value]) => [`ui.${key}`, value])];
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
