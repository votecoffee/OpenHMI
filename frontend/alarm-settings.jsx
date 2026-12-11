import React from 'react';

export function AlarmSettings({ settings, catalog, onChange }) {
  function updateAlarm(index, change) { onChange({ ...settings, alarms: settings.alarms.map((alarm, i) => i === index ? { ...alarm, ...change } : alarm) }); }
  return <section className="project-settings" aria-label="Alarm setup">
    <h2>Alarm tag monitoring</h2><p>These project-wide triggers run on the Python server. Changes take effect with Apply live. Bit positions are 1–32 (position 1 is bit 0).</p>
    <label>Completed history limit<input type="number" min="50" max="10000" value={settings.alarm_history_limit} onChange={event => onChange({ ...settings, alarm_history_limit: Number(event.target.value) })} /></label>
    <button onClick={() => {
      let index = settings.alarms.length + 1;
      while (settings.alarms.some(alarm => alarm.id === `alarm_${index}`)) ++index;
      onChange({ ...settings, alarms: [...settings.alarms, { id: `alarm_${index}`, tag: 'ProcessAlarm', trigger_type: 'value', trigger_value: 1, message: 'New alarm', priority: 2, ack_required: true, enabled: true }] });
    }}>Add alarm</button>
    {settings.alarms.map((alarm, index) => <fieldset key={index}><legend>{alarm.id}</legend><div className="alarm-fields">
      <label>Alarm ID<input value={alarm.id} maxLength={100} onChange={event => updateAlarm(index, { id: event.target.value })} /></label>
      <label>Trigger tag<select value={alarm.tag} onChange={event => updateAlarm(index, { tag: event.target.value })}>{catalog.tags.map(tag => <option key={tag.name}>{tag.name}</option>)}</select></label>
      <label>Trigger type<select value={alarm.trigger_type} onChange={event => updateAlarm(index, { trigger_type: event.target.value })}>{['value', 'bit', 'lsbit'].map(value => <option key={value}>{value}</option>)}</select></label>
      <label>Trigger value / bit position<input type="number" value={alarm.trigger_value} onChange={event => updateAlarm(index, { trigger_value: Number(event.target.value) })} /></label>
      <label>Alarm message<input value={alarm.message} maxLength={500} onChange={event => updateAlarm(index, { message: event.target.value })} /></label>
      <label>Possible cause<textarea aria-label={`${alarm.id} cause`} value={alarm.cause || ''} maxLength={2000} onChange={event => updateAlarm(index, { cause: event.target.value })} /></label>
      <label>Recovery steps<textarea aria-label={`${alarm.id} recovery steps`} rows={4} placeholder="Enter one recovery step per line." value={alarm.response || ''} maxLength={2000} onChange={event => updateAlarm(index, { response: event.target.value })} /></label>
      <label>Related screen<select aria-label={`${alarm.id} related screen`} value={alarm.related_screen || ''} onChange={event => updateAlarm(index, { related_screen: event.target.value })}><option value="">No related screen</option>{catalog.screens.filter(screen => !screen.popup).map(screen => <option key={screen.id} value={screen.id}>{screen.title}</option>)}</select></label>
      <label>Priority<select value={alarm.priority} onChange={event => updateAlarm(index, { priority: Number(event.target.value) })}>{[1, 2, 3, 4].map(value => <option key={value}>{value}</option>)}</select></label>
      <label><input type="checkbox" checked={alarm.ack_required} onChange={event => updateAlarm(index, { ack_required: event.target.checked })} />Acknowledgement required</label>
      <label><input type="checkbox" checked={alarm.enabled} onChange={event => updateAlarm(index, { enabled: event.target.checked })} />Enabled</label>
      <button onClick={() => onChange({ ...settings, alarms: settings.alarms.filter((_, i) => i !== index) })}>Remove alarm {alarm.id}</button>
    </div></fieldset>)}
  </section>;
}
