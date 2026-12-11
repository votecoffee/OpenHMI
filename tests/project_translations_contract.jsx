import { uiText } from '../frontend/ui-text.mjs';
import { uiText as legacyText } from '../frontend/localization.jsx';
import { projectTranslationEntries } from '../frontend/project-translations.mjs';
import { toEditor, toProject } from '../frontend/model.mjs';

export function projectTranslationsContract(request) {
  const before = JSON.stringify(request.project);
  const entries = projectTranslationEntries({ title: request.project.title, layout: request.project.layout,
    controls: request.project.controls, settings: request.project });
  return { entries, uiKeys: Object.keys(uiText), compatible: uiText === legacyText,
    unchanged: JSON.stringify(request.project) === before,
    project: toProject(toEditor(request.project), request.project) };
}
