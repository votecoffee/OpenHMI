import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { ChoiceFields, DateTimeLimit } from '../frontend/input-fields.jsx';
import { ChoiceFields as legacyChoice } from '../frontend/discrete-input.jsx';
import { DateTimeLimit as legacyLimit } from '../frontend/edit-control.jsx';
import { createConfig } from '../frontend/controls.jsx';
import { toProject } from '../frontend/model.mjs';

function elements(node, result = []) {
  if (Array.isArray(node)) node.forEach(child => elements(child, result));
  else if (node?.props) { result.push(node); elements(node.props.children, result); }
  return result;
}
function text(node) {
  if (Array.isArray(node)) return node.map(text).join('');
  if (node?.type === 'input' || node?.type === 'select') return '';
  return node?.props ? text(node.props.children) : node == null ? '' : String(node);
}

export function inputFieldsContract(request) {
  const config = createConfig(request.catalog);
  const compatible = ChoiceFields === legacyChoice && DateTimeLimit === legacyLimit;
  if (request.mode === 'date') {
    const component = config.components.DateTimeInput;
    const node = component.fields.minimum.render({ value: request.value, onChange() {} });
    const changes = request.values.map(value => {
      let result;
      const field = node.type({ ...node.props, onChange: next => { result = next; } });
      elements(field).find(item => item.type === 'input').props.onChange({ target: { value } });
      return result;
    });
    return { compatible, palette: node.type === DateTimeLimit, changes,
      canonical: renderToStaticMarkup(<DateTimeLimit {...node.props} />),
      legacy: renderToStaticMarkup(React.createElement(legacyLimit, node.props)) };
  }
  const component = config.components[request.component ?? 'Dropdown'];
  let value = request.options;
  const original = JSON.stringify(value), inputs = value, states = [];
  const render = () => component.fields.options.render({ value, onChange: next => { value = next; } });
  const tree = () => { const node = render(); return elements(node.type(node.props)); };
  const snapshot = () => states.push({ control: toProject({ root: { props: config.root.defaultProps }, content: [
    { type: request.component ?? 'Dropdown', props: { ...component.defaultProps, id: 'choices', tag: request.tag, options: value } },
  ] }).controls[0], buttons: tree().filter(node => node.type === 'button').map(node => ({ label: text(node), disabled: !!node.props.disabled })) });
  snapshot();
  for (const action of request.actions ?? []) {
    const before = value, saved = JSON.stringify(value), nodes = tree();
    if (action.button) {
      const button = nodes.filter(node => node.type === 'button' && text(node) === action.button)[action.row ?? 0];
      if (!button || button.props.disabled) throw new Error('Unavailable choice button');
      button.props.onClick();
    } else {
      const label = nodes.filter(node => node.type === 'label' && text(node) === action.field)[action.row ?? 0];
      const input = elements(label).find(node => ['input', 'select'].includes(node.type));
      if (!input) throw new Error('Unknown input field');
      input.props.onChange({ target: { value: action.value,
        valueAsNumber: action.value === null ? NaN : Number(action.value) } });
    }
    if (JSON.stringify(before) !== saved) throw new Error('Choice editor mutated previous options');
    snapshot();
  }
  return { compatible, palette: render().type === ChoiceFields, states, inputUnchanged: JSON.stringify(inputs) === original };
}
