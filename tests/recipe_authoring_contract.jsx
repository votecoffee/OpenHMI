import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { RecipeContentEditor } from '../frontend/recipe-content-editor.jsx';
import { RecipePolicyEditor } from '../frontend/recipe-policy.jsx';
import { Localization } from '../frontend/localization-core.jsx';

function nodes(node, result = []) {
  if (Array.isArray(node)) node.forEach(child => nodes(child, result));
  else if (node?.props) { result.push(node); nodes(node.props.children, result); }
  return result;
}
export function recipeAuthoringContract(request) {
  const edits = [], code = [], dirty = [], policies = [];
  const props = { content: request.content, code: 'R001', source: null, editable: true, busy: false,
    setCode: value => code.push(value), setDirty: value => dirty.push(value), update: value => edits.push(value), upload() {} };
  const before = JSON.stringify(request);
  const tree = nodes(RecipeContentEditor(props));
  const inputs = tree.filter(node => node.type === 'input');
  inputs[0].props.onChange({ target: { value: 'R002' } });
  inputs[1].props.onChange({ target: { value: 'Updated 设备' } });
  tree.find(node => node.type === 'button').props.onClick();
  const state = { change_policy: { version: 3 }, audit: [] };
  const policyProps = { policy: request.policy, setPolicy: value => policies.push(value), catalog: request.catalog,
    blocked: false, perform() {}, state, reason: 'Offline fixture' };
  const policyTree = nodes(RecipePolicyEditor(policyProps));
  policyTree.find(node => node.type === 'input').props.onChange({ target: { checked: false } });
  policyTree.find(node => node.type === 'select').props.onChange({ target: { value: '' } });
  const render = element => renderToStaticMarkup(<Localization project={{}}>{element}</Localization>);
  return { content: render(<RecipeContentEditor {...props} />), locked: render(<RecipeContentEditor {...props} editable={false} source={{ id: 1 }} />),
    policy: render(<RecipePolicyEditor {...policyProps} />), blocked: render(<RecipePolicyEditor {...policyProps} blocked />),
    edits, code, dirty, policies, unchanged: JSON.stringify(request) === before };
}
