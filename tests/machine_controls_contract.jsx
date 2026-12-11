import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import * as legacy from '../frontend/machine-state.jsx';
import { Bitfield, MultiState, StackLight, PermissiveList } from '../frontend/machine-readouts.jsx';
import { StateFields, BitfieldFields, StackLightFields, PermissiveFields } from '../frontend/machine-fields.jsx';
import { ModeSelector } from '../frontend/mode-selector.jsx';
import { symbols } from '../frontend/machine-symbols.mjs';
import { Live } from '../frontend/live-quality.jsx';
import { SecurityContext } from '../frontend/security.jsx';
import { Localization } from '../frontend/localization.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function machineControlsContract(request) {
  const controls = { bitfield: Bitfield, multi_state: MultiState, stack_light: StackLight,
    permissives: PermissiveList, mode_selector: ModeSelector };
  const fields = { StateFields, BitfieldFields, StackLightFields, PermissiveFields };
  const names = { bitfield: 'Bitfield', multi_state: 'MultiState', stack_light: 'StackLight',
    permissives: 'PermissiveList', mode_selector: 'ModeSelector' };
  const render = (item, old) => {
    const control = request.project.controls[item.index];
    const Control = old ? legacy[names[control.kind]] : controls[control.kind];
    return renderToStaticMarkup(<Localization project={request.project}>
      <SecurityContext.Provider value={{ session: item.session ?? null }}><Live.Provider value={item.live}>
        <Control {...control} />
      </Live.Provider></SecurityContext.Provider>
    </Localization>);
  };
  const editors = Object.entries(fields).map(([name, Field]) => {
    const props = { value: request.fields[name], catalog: request.catalog, onChange() {} };
    return { name, canonical: renderToStaticMarkup(<Field {...props} />),
      legacy: renderToStaticMarkup(React.createElement(legacy[name], props)) };
  });
  return { compatible: Object.entries(names).every(([kind, name]) => controls[kind] === legacy[name])
      && Object.entries(fields).every(([name, Field]) => legacy[name] === Field),
    project: toProject(toEditor(request.project), request.project), symbolKeys: Object.keys(symbols), editors,
    canonical: request.cases.map(item => render(item, false)), legacy: request.cases.map(item => render(item, true)) };
}
