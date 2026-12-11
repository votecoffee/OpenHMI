import React from 'react';
import { TagManager } from './tag-manager.jsx';
import { CommandSettings } from './engineering-commands.jsx';
import { ScreenSettings } from './engineering-screens.jsx';
import { ConnectionSettings } from './engineering-connections.jsx';
import { FaceplateSettings } from './engineering-faceplates.jsx';
import { HistorySettings } from './engineering-history.jsx';
export { engineeringCatalog } from './engineering-catalog.mjs';

export function EngineeringSettings(props) {
  if (props.tab === 'commands') return <CommandSettings {...props} />;
  if (props.tab === 'screens') return <ScreenSettings {...props} />;
  if (props.tab === 'connections') return <ConnectionSettings {...props} />;
  if (props.tab === 'faceplates') return <FaceplateSettings {...props} />;
  if (props.tab === 'history') return <HistorySettings {...props} />;
  return <TagManager settings={props.settings} onChange={props.onChange} />;
}
