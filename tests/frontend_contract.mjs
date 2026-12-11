import { build } from 'esbuild';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const compiled = await build({
  entryPoints: [fileURLToPath(new URL('./frontend_contract_entry.jsx', import.meta.url))],
  bundle: true, platform: 'node', format: 'cjs', write: false, logLevel: 'silent',
  loader: { '.css': 'empty' },
});
// Evaluate only the locally built test entry, resolving packages from this repo.
const module = { exports: {} };
new Function('require', 'module', 'exports', compiled.outputFiles[0].text)(
  createRequire(import.meta.url), module, module.exports);
let input = '';
for await (const part of process.stdin) input += part;
const request = JSON.parse(input);
const result = await module.exports.contract(request);
const rendererEntries = { recipe_review: '../frontend/recipe-review.jsx', input_fields: '../frontend/input-fields.jsx', tag_manager: '../frontend/tag-manager.jsx', engineering_catalog: '../frontend/engineering-catalog.mjs', history_export: '../frontend/history-export.jsx', time_display: '../frontend/time-display.jsx', led_display: '../frontend/led-display.jsx', annotations: '../frontend/annotation-controls.jsx', progress: '../frontend/process-controls.jsx', canvas_surface: '../frontend/canvas-surface.jsx' };
if (Object.hasOwn(rendererEntries, request.operation)) {
  const bundle = await build({ entryPoints: [fileURLToPath(new URL(rendererEntries[request.operation], import.meta.url))],
    bundle: true, platform: 'browser', format: 'esm', write: false, metafile: true, logLevel: 'silent', loader: { '.css': 'empty' } });
  result.dependencies = Object.keys(bundle.metafile.inputs);
}
const groupedEntries = {
  engineering_panels: { commands: '../frontend/engineering-commands.jsx', screens: '../frontend/engineering-screens.jsx',
    connections: '../frontend/engineering-connections.jsx', faceplates: '../frontend/engineering-faceplates.jsx',
    history: '../frontend/engineering-history.jsx' },
  trend_modules: { fields: '../frontend/trend-fields.jsx', samples: '../frontend/trend-samples.mjs', plot: '../frontend/trend-plot.jsx' },
  machine_controls: { fields: '../frontend/machine-fields.jsx', readouts: '../frontend/machine-readouts.jsx', mode: '../frontend/mode-selector.jsx' },
  chart_runtime: { pie: '../frontend/pie-chart.jsx', xy: '../frontend/xy-chart.jsx', process: '../frontend/process-chart.jsx', values: '../frontend/chart-values.mjs' },
  image_controls: { fields: '../frontend/image-fields.jsx', runtime: '../frontend/image-controls.jsx' },
  project_metadata: { metadata: '../frontend/project-metadata.mjs', alarms: '../frontend/alarm-settings.jsx' },
  project_translations: { entries: '../frontend/project-translations.mjs', catalog: '../frontend/ui-text.mjs' },
  localization_core: { core: '../frontend/localization-core.jsx', selector: '../frontend/language-selector.jsx', readout: '../frontend/time-display.jsx' },
  security_modules: { access: '../frontend/security-access.mjs', controls: '../frontend/security-controls.jsx', mode: '../frontend/mode-selector.jsx' },
  merge_review: { review: '../frontend/merge-review.jsx', changes: '../frontend/project-changes.jsx', export: '../frontend/recovery-export.mjs' },
  recipe_authoring: { content: '../frontend/recipe-content-editor.jsx', policy: '../frontend/recipe-policy.jsx' },
};
if (Object.hasOwn(groupedEntries, request.operation)) {
  const entries = groupedEntries[request.operation];
  result.dependencies = Object.fromEntries(await Promise.all(Object.entries(entries).map(async ([tab, path]) => {
    const bundle = await build({ entryPoints: [fileURLToPath(new URL(path, import.meta.url))],
      bundle: true, platform: 'browser', format: 'esm', write: false, metafile: true, logLevel: 'silent', loader: { '.css': 'empty' } });
    return [tab, Object.keys(bundle.metafile.inputs)];
  })));
}
process.stdout.write(JSON.stringify(result));
