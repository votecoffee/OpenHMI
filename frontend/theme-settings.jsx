import React from 'react';
import { projectTheme } from './theme.mjs';

export function ThemeSettings({ settings, onChange }) {
  const theme = projectTheme(settings.theme);
  const change = patch => onChange({ ...settings, theme: { ...theme, ...patch } });
  return <section className="project-settings" aria-label="Theme settings"><h2>Project presentation</h2>
    <label>Layout density<select value={theme.density} onChange={event => change({ density: event.target.value })}>
      <option value="standard">Standard</option><option value="dense">Dense</option><option value="touch">Touch</option>
    </select></label>
    <label>Neutral surfaces<select value={theme.surface} onChange={event => change({ surface: event.target.value })}>
      <option value="standard">Standard gray</option><option value="light">Light gray</option>
    </select></label>
    <label>Text scale<input type="number" min="0.9" max="1.5" step="0.05" value={theme.text_scale} onChange={event => {
      const value = Number(event.target.value);
      if (value >= .9 && value <= 1.5) change({ text_scale: value });
    }} /></label>
    <label>Station brand<input value={theme.station_name} maxLength={120} onChange={event => {
      const length = [...event.target.value].length;
      if (length >= 1 && length <= 60) change({ station_name: event.target.value });
    }} /></label>
    <p>Applies to the project's screens and popups. Alarm, quality and security colors remain fixed. Apply live to publish changes.</p>
    <p>Density changes flow spacing. Freeform positions and object sizes stay fixed; review text fit and touch targets at your intended display size.</p>
  </section>;
}
