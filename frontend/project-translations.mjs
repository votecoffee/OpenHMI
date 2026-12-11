import { uiText } from './ui-text.mjs';
import { defaultGridColumns } from './grid-columns.mjs';

export function projectTranslationEntries({ title, layout, controls, settings }) {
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
  return [['screen.title', title], ...panelEntries(layout), ...controls.flatMap(control => controlEntries(control, control.id)),
    ...(settings.screens || []).flatMap(screen => [[`screen.${screen.id}.title`, screen.title],
      ...panelEntries(screen.layout, screen.id + '__'), ...screen.controls.flatMap(control => controlEntries(control, `${screen.id}__${control.id}`))]),
    ...settings.alarms.flatMap(alarm => [['message', alarm.message], ['cause', alarm.cause || ''], ['response', alarm.response || '']].map(([field, value]) => [`alarm.${alarm.id}.${field}`, value])), ...Object.entries(uiText).map(([key, value]) => [`ui.${key}`, value])];
}
