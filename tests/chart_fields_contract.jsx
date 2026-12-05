// Exercise production Puck field callbacks without a DOM, live context or PLC.
import * as legacy from '../frontend/charts.jsx';
import { ChartFields, XYFields, chartSeries } from '../frontend/chart-fields.jsx';
import { createConfig } from '../frontend/controls.jsx';
import { toProject } from '../frontend/model.mjs';

function elements(node, result = []) {
  if (Array.isArray(node)) node.forEach(child => elements(child, result));
  else if (node && typeof node === 'object' && node.props) {
    if (typeof node.type === 'function') elements(node.type(node.props), result);
    else { result.push(node); elements(node.props.children, result); }
  }
  return result;
}

function text(node) {
  if (Array.isArray(node)) return node.map(text).join('');
  if (node && ['input', 'select'].includes(node.type)) return '';
  if (node && typeof node === 'object') return text(node.props?.children);
  return node == null ? '' : String(node);
}

export function chartFieldsContract(request) {
  const config = createConfig(request.catalog), component = config.components[request.component];
  let series = request.series ?? component.defaultProps.series;
  const original = JSON.stringify(series), states = [], inputs = series;
  const render = () => component.fields.series.render({ value: series, onChange: next => { series = next; } });
  const snapshot = () => {
    const tree = elements(render());
    const project = toProject({ root: { props: config.root.defaultProps }, content: [
      { type: request.component, props: { ...component.defaultProps, id: 'chart_contract', series } },
    ] });
    states.push({ control: project.controls[0], buttons: tree.filter(node => node.type === 'button')
      .map(node => ({ label: text(node), disabled: !!node.props.disabled })),
    selects: tree.filter(node => node.type === 'select').map(node => elements(node.props.children)
      .filter(option => option.type === 'option').map(option => option.props.value ?? text(option))) });
  };
  const fieldType = render().type;
  snapshot();
  for (const action of request.actions ?? []) {
    const previous = series, before = JSON.stringify(previous), tree = elements(render());
    if (action.button) {
      const button = tree.filter(node => node.type === 'button' && text(node) === action.button)[action.row ?? 0];
      if (!button || button.props.disabled) throw new Error('Unavailable chart button');
      button.props.onClick();
    } else {
      const label = tree.filter(node => node.type === 'label' && text(node) === action.field)[action.row ?? 0];
      const input = elements(label).find(node => ['select', 'input'].includes(node.type));
      if (!input) throw new Error('Unknown chart field');
      input.props.onChange({ target: { value: action.value,
        valueAsNumber: action.value === null ? NaN : Number(action.value) } });
    }
    if (JSON.stringify(previous) !== before) throw new Error('Chart field mutated the previous series');
    snapshot();
  }
  return { states, inputUnchanged: JSON.stringify(inputs) === original,
    compatibility: { fields: legacy.ChartFields === ChartFields, xy: legacy.XYFields === XYFields,
      defaults: legacy.chartSeries === chartSeries, palette: fieldType === (request.component === 'XYChart' ? XYFields : ChartFields) } };
}
