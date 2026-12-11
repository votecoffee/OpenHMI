import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { RecipeRevisionActions, RecipeChangeHistory } from '../frontend/recipe-review.jsx';

function nodes(node, result = []) {
  if (Array.isArray(node)) node.forEach(child => nodes(child, result));
  else if (node?.props) { result.push(node); nodes(node.props.children, result); }
  return result;
}
export function recipeReviewContract(request) {
  const before = JSON.stringify(request);
  const cases = request.cases.map(item => {
    const calls = [];
    const can = role => item.roles.includes(role) || item.roles.includes('administrator');
    const tree = RecipeRevisionActions({ ...item, can,
      save: () => calls.push('save'), transition: action => calls.push(action) });
    const buttons = nodes(tree).filter(node => node.type === 'button');
    for (const button of buttons) if (!button.props.disabled) button.props.onClick();
    return { buttons: buttons.map(button => ({ text: button.props.children, disabled: !!button.props.disabled })), calls };
  });
  return { cases, history: renderToStaticMarkup(<RecipeChangeHistory recipeAudit={request.audit} />),
    empty: renderToStaticMarkup(<RecipeChangeHistory recipeAudit={[]} />), unchanged: JSON.stringify(request) === before };
}
