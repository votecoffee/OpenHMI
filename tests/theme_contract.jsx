import { ThemeSettings } from '../frontend/theme-settings.jsx';
import { projectTheme, defaultTheme } from '../frontend/theme.mjs';
import { getSettings } from '../frontend/project-settings.jsx';
import { toEditor, toProject } from '../frontend/model.mjs';

export function themeContract(request) {
  let settings = getSettings(request.project);
  function walk(node) {
    if (!node || typeof node !== 'object') return;
    if (node.props?.children) for (const child of [node.props.children].flat(Infinity)) walk(child);
    if (node.type === 'label') {
      const children = [node.props.children].flat(Infinity), label = children.find(item => typeof item === 'string');
      const field = children.find(item => item?.props?.onChange);
      if (field && Object.hasOwn(request.edits ?? {}, label)) field.props.onChange({ target: { value: request.edits[label] } });
    }
  }
  // Re-render per callback as the designer does, to avoid stale closure state.
  for (const label of Object.keys(request.edits ?? {})) {
    const edits = request.edits; request.edits = { [label]: edits[label] };
    walk(ThemeSettings({ settings, onChange: next => { settings = next; } })); request.edits = edits;
  }
  return { defaults: defaultTheme, normalized: (request.themes ?? []).map(projectTheme),
    project: toProject(toEditor(request.project), settings) };
}
