import { recipeReviewContract } from './recipe_review_contract.jsx';
import { historyExportContract } from './history_export_contract.jsx';
import { tagManagerContract } from './tag_manager_contract.jsx';
import { engineeringPanelsContract } from './engineering_panels_contract.jsx';
import { trendModulesContract } from './trend_modules_contract.jsx';
import { machineControlsContract } from './machine_controls_contract.jsx';
import { chartRuntimeContract } from './chart_runtime_contract.jsx';
import { imageControlsContract } from './image_controls_contract.jsx';
import { inputFieldsContract } from './input_fields_contract.jsx';
import { projectMetadataContract } from './project_metadata_contract.jsx';
import { projectTranslationsContract } from './project_translations_contract.jsx';
import { localizationCoreContract } from './localization_core_contract.jsx';
import { securityModulesContract } from './security_modules_contract.jsx';
import { mergeReviewContract } from './merge_review_contract.jsx';
import { recipeAuthoringContract } from './recipe_authoring_contract.jsx';
import { projectDownloadPath } from '../frontend/project-download.mjs';
import { sourcePreviewContract } from './source_preview_contract.jsx';
import { themeContract } from './theme_contract.jsx';
import { workflowContract } from './workflow_contract.jsx';
import { tagGridContract } from './tag_grid_contract.jsx';
import { timeDisplayContract } from './time_display_contract.jsx';
import { ledDisplayContract } from './led_display_contract.jsx';
import { annotationContract } from './annotation_contract.jsx';
import { progressContract } from './progress_contract.jsx';
import { canvasTabsContract } from './canvas_tabs_contract.jsx';
import { canvasSurfaceContract } from './canvas_surface_contract.jsx';
import { browserIdentityContract } from './browser_identity_contract.mjs';
import { readRecoveryImportFile, recoveryImportCandidate } from '../frontend/recovery-import.mjs';
import { recoveryReviewLoaderContract } from './recovery_review_loader_contract.mjs';
import { isRevisionComparison, isMergePreview } from '../frontend/project-history-api.mjs';
import { controlExtensionContract } from './control_extension_contract.jsx';
import { packageExportRequest, packageImportRequest, isPackagePreview } from '../frontend/control-package-api.mjs';
import { fetchWorkspaceBackup, isCompleteBackupZip, MAX_BACKUP_BYTES } from '../frontend/workspace-backup.mjs';
import { isWorkspaceLibrary, isWorkspaceResult, readWorkspaceLibrary, createWorkspaceProject, openWorkspaceProject, importWorkspaceProject } from '../frontend/workspace-api.mjs';
import { workspaceArtifactPath, isWorkspaceArtifactPage, readWorkspaceArtifacts } from '../frontend/workspace-api.mjs';
import { isOccurrencePage, isEventPage, isNotePage, isAlarmDetail, isShelfPage } from '../frontend/alarm-responses.mjs';
import { isRecipeSelection, recipeSelectionPath } from '../frontend/recipe-selection.mjs';
import { readRecipeSession, signInRecipe, signOutRecipe, requireRecipeSession, requireRecipeSignIn, requireRecipeSignOut } from '../frontend/recipe-auth.mjs';
import { isRecipeLibrary, readRecipeLibrary } from '../frontend/recipe-library.mjs';
import { recipeTransferPaths, recipeTransferPath, readRecipeTransferStatus, dispatchRecipeTransfer } from '../frontend/recipe-transfer-api.mjs';
import { isRecipeTransferPage, isRecipeTransferRecord, requireRecipeTransferReceipt, recipeTransferFailureMessage } from '../frontend/recipe-transfer-responses.mjs';
import { validatedRecipeContent, createRecipe, saveRecipeRevision, transitionRecipeRevision, selectRecipeRevision, saveRecipePolicy, setRecipeSimulatorPermit, uploadRecipeImage } from '../frontend/recipe-api.mjs';
import { requireIdentitySnapshot, readSecuritySession } from '../frontend/security-session.mjs';
import { activityOutcomes, isActivityPage, readActivity, activityCsvPath } from '../frontend/activity-api.mjs';
import { isDiagnosticsSnapshot, readDiagnostics, diagnosticsExportPath } from '../frontend/diagnostics-api.mjs';
import { isPythonWorkerStatus, readPythonWorker, restartPythonWorker } from '../frontend/python-worker-api.mjs';
// Exercise production palette defaults and serializers without a DOM or PLC.
import { createConfig } from '../frontend/controls.jsx';
import * as legacyRecipes from '../frontend/recipes.jsx';
import { RecipePicture, LoadedRecipe, SelectedRecipe } from '../frontend/recipe-controls.jsx';
import { createReadoutsPalette } from '../frontend/palette-readouts.jsx';
import { controlTypes, toEditor, toProject, scopedScreen } from '../frontend/model.mjs';
import { resolveFaceplateControl } from '../frontend/faceplate-model.mjs';
import { api, uploadProjectImage, readRuntimeSnapshot } from '../frontend/api.mjs';
import { readProjectHistorySnapshot } from '../frontend/project-history-api.mjs';
import { readConnectionDiagnostics, browseConnectionTags } from '../frontend/engineering-api.mjs';
import { readSecurityAdminSnapshot, requireSecurityAdminSnapshot } from '../frontend/security-admin-api.mjs';
import { readLatestCommand, commandHistoryPath, commandTransactionPath } from '../frontend/command-api.mjs';
import { commandStates, isCommandRecord, isCommandPage, isCommandActivation } from '../frontend/command-status.mjs';
import { listProjectImages, isProjectImagePage } from '../frontend/image-api.mjs';
import { sparklineHistoryPath, trendReadPaths, readTrendHistory, recordedHistoryTags, historyExportPath, fetchHistoryCsv, isRecordedTagPage, isTrendHistory } from '../frontend/history-api.mjs';
import { isCaptureStatus, captureCsvPath, readCaptureStatus } from '../frontend/trend-api.mjs';
import { sendCaptureCommand } from '../frontend/trend-api.mjs';
import { publicationStatus, claimPublicationStation, releasePublicationStation } from '../frontend/identity-api.mjs';
import { writeControlValue, activateControl, renewSubscription, requireTagSnapshot, tagSnapshotPath } from '../frontend/runtime-api.mjs';
import { saveProjectDraft, applyLiveProject, isAppliedProjectSnapshot, appliedProjectPath } from '../frontend/project-api.mjs';
import { acknowledgeAlarms, isAlarmSnapshot, alarmSnapshotPath, alarmOccurrencesPath, alarmEventsPath, alarmDetailPath, alarmNotesPath, alarmEventsCsvPath, alarmStates, alarmShelvingFilters, alarmEvents, saveAlarmNote, shelveAlarm, restoreAlarm, alarmShelvesPath } from '../frontend/alarm-api.mjs';
import { engineeringCatalog } from '../frontend/engineering.jsx';
import { createPaletteFields } from '../frontend/palette-fields.jsx';
import { paletteFactories } from '../frontend/palette-components.jsx';
import { chartFieldsContract } from './chart_fields_contract.jsx';
import { processGraphicsContract } from './process_graphics_contract.jsx';

export async function contract(request) {
  if (request.operation === 'recipe_review') return recipeReviewContract(request);
  if (request.operation === 'recipe_authoring') return recipeAuthoringContract(request);
  if (request.operation === 'merge_review') return mergeReviewContract(request);
  if (request.operation === 'security_modules') return securityModulesContract(request);
  if (request.operation === 'localization_core') return localizationCoreContract(request);
  if (request.operation === 'project_translations') return projectTranslationsContract(request);
  if (request.operation === 'project_metadata') return projectMetadataContract(request);
  if (request.operation === 'input_fields') return inputFieldsContract(request);
  if (request.operation === 'image_controls') return imageControlsContract(request);
  if (request.operation === 'chart_runtime') return chartRuntimeContract(request);
  if (request.operation === 'machine_controls') return machineControlsContract(request);
  if (request.operation === 'trend_modules' || request.operation === 'trend_samples') return trendModulesContract(request);
  if (request.operation === 'engineering_panels') return engineeringPanelsContract(request);
  if (request.operation === 'tag_manager' || request.operation === 'engineering_catalog') return tagManagerContract(request);
  if (request.operation === 'history_export') return historyExportContract(request);
  if (request.operation === 'canvas_surface') return canvasSurfaceContract(request);
  if (request.operation === 'progress') return progressContract(request);
  if (request.operation === 'annotations') return annotationContract(request);
  if (request.operation === 'led_display') return ledDisplayContract(request);
  if (request.operation === 'time_display') return timeDisplayContract(request);
  if (request.operation === 'source_preview') return sourcePreviewContract(request);
  if (request.operation === 'theme') return themeContract(request);
  if (request.operation === 'workflow') return workflowContract(request);
  if (request.operation === 'tag_grid') return tagGridContract(request);
  if (request.operation === 'canvas_tabs') return canvasTabsContract(request);
  if (request.operation === 'browser_identity') return browserIdentityContract();
  if (request.operation === 'recovery_review_loader') return recoveryReviewLoaderContract(request.scenario);
  if (request.operation === 'revision_comparison') return request.payloads.map(value => isRevisionComparison(value, request.revision, request.scope));
  if (request.operation === 'merge_previews') return request.payloads.map(value => isMergePreview(value, request.choices));
  if (request.operation === 'recovery_import') {
    let read = false;
    const file = { size: request.size ?? Buffer.byteLength(request.text, 'utf8'), text: async () => { read = true; if (request.read_error) throw new Error('Read failed'); return request.text; } };
    try { return { candidate: recoveryImportCandidate(await readRecoveryImportFile(file), request.project_id), read }; }
    catch (error) { return { error: error.message, read }; }
  }
  if (request.operation === 'control_extension') return controlExtensionContract(request);
  if (request.operation === 'control_packages') return {
    export:packageExportRequest(request.snapshot,'overview',['level']),
    import:packageImportRequest(request.snapshot,request.package,'overview'),
    previews:(request.previews ?? []).map(data=>isPackagePreview(data,{project_instance:request.snapshot.project_instance,expected_revision:request.snapshot.draft_revision})),
  };
  if (request.operation === 'command_activations') return request.replies.map(item =>
    isCommandActivation(item.data, item.expectedCommand));
  if (request.operation === 'python_worker') {
    const valid = (request.snapshots ?? []).map(isPythonWorkerStatus), calls = [], results = [];
    const instance = request.projectInstance ?? 'a'.repeat(32);
    let index = 0;
    globalThis.fetch = async (path, options) => {
      if (path === '/api/project') return new Response(JSON.stringify({ project_instance: instance }));
      calls.push({ path, method: options.method ?? 'GET', body: options.body ? JSON.parse(options.body) : null, headers: options.headers });
      const reply = request.replies?.[index++];
      if (!reply) throw new Error('Unexpected automatic worker request');
      if (reply.networkError) throw new Error(reply.networkError);
      return new Response(JSON.stringify(reply.data ?? {}), { status: reply.status ?? 200,
        headers: { 'X-OpenHMI-Project': instance, ...reply.headers } });
    };
    if (request.readCount || request.recoveries?.length) await api('/api/project');
    const capture = async operation => {
      try { results.push({ data: await operation() }); }
      catch (error) { results.push({ error: error.message, status: error.status,
        operation_id: error.operation_id, audit_status: error.audit_status }); }
    };
    for (let i = 0; i < (request.readCount ?? 0); i++) await capture(readPythonWorker);
    for (const item of request.recoveries ?? []) await capture(() => restartPythonWorker(item.snapshot, item.reason));
    return { valid, calls, results };
  }
  if (request.operation === 'chart_fields') return chartFieldsContract(request);
  if (request.operation === 'process_graphics') return processGraphicsContract(request);
  if (request.operation === 'workspace_backup') {
    const valid = await Promise.all((request.zips ?? []).map(bytes => isCompleteBackupZip(new Blob([new Uint8Array(bytes)]))));
    const calls = [], results = [];
    let index = 0;
    globalThis.fetch = async (path, options) => {
      if (path === '/api/project') return new Response(JSON.stringify({ project_instance: request.projectInstance ?? 'a'.repeat(32) }));
      calls.push({ path, method: options.method, headers: options.headers, cache: options.cache, timed: options.signal instanceof AbortSignal });
      const reply = request.replies[index++];
      if (!reply) throw new Error('Unexpected automatic backup request');
      if (reply.networkError) throw new Error(reply.networkError);
      const body = reply.data !== undefined ? JSON.stringify(reply.data) : new Uint8Array(reply.bytes ?? []);
      if (reply.overflow) {
        let count = 0;
        return { ok: true, status: 200, headers: new Headers(reply.headers), body: {
          getReader: () => ({ read: async () => ({ done: false, value: { byteLength: ++count === 1 ? MAX_BACKUP_BYTES : 1 } }),
            cancel: async () => {}, releaseLock: () => {} }), cancel: async () => {} } };
      }
      return new Response(body, { status: reply.status ?? 200, headers: reply.headers });
    };
    if (request.replies?.length) await api('/api/project');
    for (const reply of request.replies ?? []) {
      try { const result = await fetchWorkspaceBackup(); results.push({ filename: result.filename, bytes: Array.from(new Uint8Array(await result.blob.arrayBuffer())) }); }
      catch (error) { results.push({ error: error.message, status: error.status, requiresReview: error.requiresReview === true }); }
    }
    return { valid, maximum: MAX_BACKUP_BYTES, calls, results };
  }
  if (request.operation === 'workspace_library') {
    return { libraries: (request.libraries ?? []).map(isWorkspaceLibrary),
      results: (request.results ?? []).map(item => isWorkspaceResult(item.data, item.kind, item.expected)) };
  }
  if (request.operation === 'workspace_operations') {
    const calls = [], results = [];
    let index = 0;
    globalThis.fetch = async (path, options) => {
      const reply = request.replies[index++];
      if (!reply) throw new Error('Unexpected automatic request');
      calls.push({ path, method: options.method, headers: options.headers, timed: options.signal instanceof AbortSignal,
        body: options.body instanceof Blob ? null : JSON.parse(options.body),
        bytes: options.body instanceof Blob ? Array.from(new Uint8Array(await options.body.arrayBuffer())) : null });
      return new Response(reply.raw ?? JSON.stringify(reply.data), { status: reply.status ?? 200, headers: reply.headers });
    };
    for (const item of request.requests) {
      try {
        const data = item.kind === 'create' ? await createWorkspaceProject(item.name, item.title)
          : item.kind === 'open' ? await openWorkspaceProject(item.file)
          : await importWorkspaceProject(item.name, new Blob([new Uint8Array(item.bytes)], { type: 'application/zip' }));
        results.push({ data });
      } catch (error) { results.push({ error: error.message, status: error.status, requiresReview: error.requiresReview === true }); }
    }
    return { calls, results };
  }
  if (request.operation === 'workspace_artifacts') {
    return { paths: (request.queries ?? []).map(workspaceArtifactPath),
      valid: (request.pages ?? []).map(item => isWorkspaceArtifactPage(item.data, item.after ?? '')) };
  }
  if (request.operation === 'operator_download_paths') {
    const calls = [], paths = [], errors = [];
    globalThis.fetch = async (path, options) => {
      calls.push({ path, method: options.method ?? 'GET' });
      return new Response(request.initial.body, { status: request.initial.status, headers: request.initial.headers });
    };
    if (request.initialize !== false) await api('/api/project');
    const builders = [() => activityCsvPath(request.filters ?? {}), () => alarmEventsCsvPath({ priority: '0', search: '', ...request.filters }, request.event ?? ''),
      () => diagnosticsExportPath(request.criteria ?? {}), () => commandTransactionPath(request.id ?? 1, true),
      () => recipeTransferPath(request.id ?? 1, { download: true }), ...(request.direct ?? []).map(path => () => projectDownloadPath(path))];
    for (const build of builders) {
      try { paths.push(build()); errors.push(null); }
      catch (error) { paths.push(null); errors.push({ message: error.message, project_context: !!error.project_context }); }
    }
    return { calls, paths, errors };
  }
  if (request.operation === 'csv_exports') {
    const calls = [], results = [], cancelled = [];
    let index = 0;
    globalThis.fetch = async (path, options) => {
      const reply = request.replies[index++];
      if (!reply) throw new Error('Unexpected automatic CSV request');
      calls.push({ path, method: options.method ?? 'GET', headers: options.headers,
        cache: options.cache, timed: options.signal instanceof AbortSignal });
      if (reply.networkError) throw new Error(reply.networkError);
      const response = new Response(reply.body, { status: reply.status, headers: reply.headers });
      const cancel = response.body.cancel.bind(response.body), position = index - 1;
      response.body.cancel = async (...args) => { cancelled.push(position); return cancel(...args); };
      return response;
    };
    if (request.initialize !== false) await api('/api/project');
    for (const path of request.paths) {
      try {
        const response = await fetchHistoryCsv(path);
        results.push({ body: await response.text(), truncated: response.headers.get('X-OpenHMI-Truncated') });
      } catch (error) { results.push({ error: error.message, status: error.status,
        ...(error.project_context ? { project_context: true } : {}) }); }
    }
    return { calls, results, cancelled };
  }
  if (request.operation === 'http_context') {
    const calls = [], results = [];
    let index = 0;
    globalThis.fetch = async (path, options) => {
      const reply = request.replies[index++];
      if (!reply) throw new Error('Unexpected automatic request');
        calls.push({ path, method: options.method ?? 'GET', headers: options.headers,
          ...(options.projectRead !== undefined ? { unexpected_project_read_option: true } : {}) });
      return new Response(reply.body, { status: reply.status, headers: reply.headers });
    };
    for (const item of request.requests) {
        try { results.push({ data: await (item.latestCommand ? readLatestCommand(item.latestCommand)
          : item.activity ? readActivity(item.activity.filters, item.activity.before, item.activity.options)
          : item.diagnostics ? readDiagnostics(item.diagnostics.criteria, item.diagnostics.offset, item.diagnostics.options)
          : item.trendHistory ? readTrendHistory(item.trendHistory)
          : item.captureStatus ? readCaptureStatus(item.captureStatus)
          : item.recipeLibrary ? readRecipeLibrary()
          : item.recipeSession ? readRecipeSession()
          : item.recipeTransfer ? readRecipeTransferStatus(item.recipeTransfer)
          : item.projectImages ? listProjectImages(item.projectImages)
          : item.recordedTags ? recordedHistoryTags(item.recordedTags)
          : item.projectHistory ? readProjectHistorySnapshot(item.projectHistory)
          : item.connections ? readConnectionDiagnostics()
          : item.browseConnection ? browseConnectionTags(item.browseConnection)
          : item.workspaceLibrary ? readWorkspaceLibrary()
          : item.workspaceArtifacts ? readWorkspaceArtifacts(item.workspaceArtifacts)
          : item.publication ? publicationStatus()
          : item.securityAdmin ? readSecurityAdminSnapshot()
          : item.runtime ? readRuntimeSnapshot(item.path) : api(item.path, item.options)) }); }
      catch (error) { results.push({ error: error.message, status: error.status,
          conflict: error.conflict, operation_id: error.operation_id, audit_status: error.audit_status,
          ...(error.project_context ? { project_context: true, project_changed: error.project_changed } : {}) }); }
    }
    return { calls, results };
  }
  if (request.operation === 'security_admin_snapshots') {
    return request.snapshots.map(data => {
      try { return { valid: true, same: requireSecurityAdminSnapshot(data) === data }; }
      catch (error) { return { valid: false, error: error.message }; }
    });
  }
  if (request.operation === 'recipe_component_exports') {
    const palette = createReadoutsPalette(request.catalog, createPaletteFields(request.catalog));
    return { picture: legacyRecipes.RecipePicture === RecipePicture, loaded: legacyRecipes.LoadedRecipe === LoadedRecipe,
      selected: legacyRecipes.SelectedRecipe === SelectedRecipe, palette: palette.SelectedRecipe.render === SelectedRecipe };
  }
  if (request.operation === 'recipe_session_responses') {
    const before = JSON.stringify(request.entries);
    const results = request.entries.map(item => {
      try {
        const value = item.kind === 'session' ? requireRecipeSession(item.data)
          : item.kind === 'login' ? requireRecipeSignIn(item.data) : requireRecipeSignOut(item.data);
        return { valid: true, same: value === item.data };
      } catch (error) { return { valid: false, error: error.message }; }
    });
    if (JSON.stringify(request.entries) !== before) throw new Error('Session validation mutated input');
    return results;
  }
  if (request.operation === 'recipe_libraries') {
    const before = JSON.stringify(request.libraries);
    const valid = request.libraries.map(isRecipeLibrary);
    if (JSON.stringify(request.libraries) !== before) throw new Error('Recipe library validation mutated input');
    return valid;
  }
  if (request.operation === 'recipe_transfer_receipts') {
    const before = JSON.stringify(request);
    const entries = request.entries.map(item => {
      try { return { valid: true, same: requireRecipeTransferReceipt(item.data, item.expected) === item.data }; }
      catch (error) { return { valid: false, message: recipeTransferFailureMessage(error), operation_id: error.operation_id }; }
    });
    const messages = request.errors.map(recipeTransferFailureMessage);
    if (JSON.stringify(request) !== before) throw new Error('Receipt validation mutated input');
    return { entries, messages };
  }
  if (request.operation === 'recipe_transfer_responses') {
    const before = JSON.stringify(request);
    const result = { pages: request.pages.map(isRecipeTransferPage), records: request.records.map(isRecipeTransferRecord) };
    if (JSON.stringify(request) !== before) throw new Error('Transfer validation mutated input');
    return result;
  }
  if (request.operation === 'alarm_shelves') {
    const before = JSON.stringify(request);
    const result = { paths: request.queries.map(item => alarmShelvesPath(item.after, item.options)),
      valid: request.pages.map(isShelfPage) };
    if (JSON.stringify(request) !== before) throw new Error('Shelving contracts mutated input');
    return result;
  }
  if (request.operation === 'alarm_responses') {
    const before = JSON.stringify(request);
    const result = { occurrences: request.occurrences.map(isOccurrencePage), events: request.events.map(isEventPage),
      notes: request.notes.map(isNotePage), details: request.details.map(item => isAlarmDetail(item.data, item.identifier)) };
    if (JSON.stringify(request) !== before) throw new Error('Alarm response validation mutated input');
    return result;
  }

  if (request.operation === 'alarm_queries') {
    globalThis.fetch = async () => new Response(JSON.stringify({ project_instance: request.projectInstance ?? 'a'.repeat(32) }));
    await api('/api/project');
    return {
    states: alarmStates, shelving: alarmShelvingFilters, events: alarmEvents,
    occurrences: request.occurrences.map(item => alarmOccurrencesPath(item.filters, item.before, item.options)),
    history: request.history.map(item => alarmEventsPath(item.filters, item.before, item.event, item.options)),
    csv: request.history.map(item => alarmEventsCsvPath(item.filters, item.event)),
    details: request.details.map(alarmDetailPath),
    notes: request.notes.map(item => alarmNotesPath(item.identifier, item.before, item.options)),
    };
  }

  if (request.operation === 'tag_snapshots') {
    const before = JSON.stringify(request.snapshots);
    const results = request.snapshots.map(({ data, statusOnly = false }) => {
      try { return { valid: true, normalized: requireTagSnapshot(data, statusOnly) }; }
      catch (error) { return { valid: false, error: error.message }; }
    });
    if (JSON.stringify(request.snapshots) !== before) throw new Error('Tag validation mutated input');
    return { paths: [tagSnapshotPath(), tagSnapshotPath(true)], results };
  }

  if (request.operation === 'applied_projects') {
    const before = JSON.stringify(request.snapshots);
    const valid = request.snapshots.map(isAppliedProjectSnapshot);
    if (JSON.stringify(request.snapshots) !== before) throw new Error('Project validation mutated input');
    return { path: appliedProjectPath, valid };
  }

  if (request.operation === 'alarm_snapshots') {
    const before = JSON.stringify(request.snapshots);
    const valid = request.snapshots.map(isAlarmSnapshot);
    if (JSON.stringify(request.snapshots) !== before) throw new Error('Alarm validation mutated input');
    return { path: alarmSnapshotPath, valid };
  }

  if (request.operation === 'recipe_selections') {
    const before = JSON.stringify(request.selections);
    const valid = request.selections.map(isRecipeSelection);
    if (JSON.stringify(request.selections) !== before) throw new Error('Recipe validation mutated input');
    return { path: recipeSelectionPath, valid };
  }

  if (request.operation === 'security_sessions') {
    const before = JSON.stringify(request.sessions);
    const valid = request.sessions.map(value => {
      try { return requireIdentitySnapshot(value) === value; } catch { return false; }
    });
    if (JSON.stringify(request.sessions) !== before) throw new Error('Session validation mutated input');
    return valid;
  }
  if (request.operation === 'security_session_read') {
    const requests = [];
    globalThis.fetch = async (path, options) => {
      requests.push({ path, headers: options.headers, timed: options.signal instanceof AbortSignal, method: options.method ?? 'GET' });
      return new Response(JSON.stringify(request.response), { status: request.status ?? 200,
        headers: { 'Content-Type': 'application/json' } });
    };
    try { return { requests, identity: await readSecuritySession() }; }
    catch (error) { return { requests, error: error.message, status: error.status ?? null }; }
  }

  if (request.operation === 'operations_responses') return { outcomes: activityOutcomes, pages: request.pages.map(isActivityPage), snapshots: request.snapshots.map(item => isDiagnosticsSnapshot(item.data, item.offset)) };
  if (request.operation === 'trend_responses') return { histories: request.histories.map(isTrendHistory), statuses: request.statuses.map(isCaptureStatus) };
  if (request.operation === 'command_responses') return { states: commandStates, records: request.records.map(isCommandRecord), pages: request.pages.map(isCommandPage) };
  if (request.operation === 'recorded_pages') return request.pages.map(isRecordedTagPage);
  if (request.operation === 'image_pages') return request.pages.map(isProjectImagePage);
  if (request.operation === 'engineering') {
    const catalog = engineeringCatalog(request.catalog, request.project, request.template ?? null);
    const config = createConfig(catalog);
    return { catalog, modeTags: config.components.ModeSelector.fields.tag.options,
      sliderTags: config.components.Slider.fields.tag.options,
      components: Object.keys(config.components) };
  }
  if (request.operation === 'catalogs') {
    const first = createConfig(request.catalogs[0]);
    first.components.NumericInput.fields.tag.options.push({ label: 'Poison', value: 'Poison' });
    first.components.MultiState.defaultProps.states[0].label = 'Mutated';
    return request.catalogs.map(catalog => {
      const config = createConfig(catalog);
      return {
        dropdown: config.components.Dropdown.defaultProps,
        slider: config.components.Slider.defaultProps,
        numericTags: config.components.NumericInput.fields.tag.options,
        sliderTags: config.components.Slider.fields.tag.options,
        modeTags: config.components.ModeSelector.fields.tag.options,
        states: config.components.MultiState.defaultProps.states,
      };
    });
  }
  if (request.operation === 'defaults') {
    const config = createConfig(request.catalog);
    const content = Object.entries(config.components).map(([type, component]) => ({
      type, props: { ...component.defaultProps, ...request.bindings?.[type], id: 'contract_' + type },
    }));
    const editor = { root: { props: config.root.defaultProps }, content };
    const selections = content.flatMap(item => Object.entries(config.components[item.type].fields)
      .filter(([, field]) => field.type === 'select')
      .flatMap(([name, field]) => field.options.filter(option => option.value !== '').map(option => ({
        component: item.type, field: name, value: option.value,
        control: toProject({ ...editor, content: [{ ...item, props: { ...item.props, [name]: option.value } }] }).controls[0],
      }))));
    const fields = createPaletteFields(request.catalog);
    const families = paletteFactories.map(factory => Object.keys(factory(request.catalog, fields, () => config)));
    return { types: controlTypes, components: Object.keys(config.components), inputTypes: config.categories.inputs.components,
      families, categories: Object.values(config.categories).map(category => category.components),
      project: toProject(editor), selections };
  }
  if (request.operation === 'roundtrip') {
    return request.projects.map(project => toProject(toEditor(project), project));
  }
  if (request.operation === 'faceplates') {
    const original = JSON.stringify(request.project);
    const screen = scopedScreen(request.project, request.screen);
    const controls = screen.controls.flatMap(instance => {
      const template = request.project.faceplates.find(item => item.id === instance.template);
      return template.controls.map(control => resolveFaceplateControl(control, instance));
    });
    if (JSON.stringify(request.project) !== original) throw new Error('Faceplate resolution mutated the project');
    return controls;
  }
  if (request.operation === 'requests' || request.operation === 'lifecycle_requests' || request.operation === 'service_requests' || request.operation === 'command_queries' || request.operation === 'image_queries' || request.operation === 'history_queries' || request.operation === 'operations_queries' || request.operation === 'alarm_mutations' || request.operation === 'recipe_mutations' || request.operation === 'recipe_sessions' || request.operation === 'recipe_transfers') {
    const requests = [];
    globalThis.fetch = async (path, options) => {
      const upload = options.body instanceof Blob;
      requests.push({ path, method: options.method, headers: options.headers,
        keepalive: options.keepalive, timed: options.signal instanceof AbortSignal, body: upload ? null : options.body && JSON.parse(options.body),
        ...(upload ? { upload: { name: options.body.name, type: options.body.type, bytes: Array.from(new Uint8Array(await options.body.arrayBuffer())) },
          timeout: options.signal instanceof AbortSignal } : {}) });
      const mutation = ['alarm_mutations', 'recipe_mutations', 'recipe_sessions', 'recipe_transfers'].includes(request.operation) && path !== '/api/project';
      const status = mutation ? request.status ?? 200 : 200;
      const csv = request.operation === 'history_queries' && path.startsWith('/api/history.csv?');
      const body = csv ? 'tag,timestamp,value,quality,source_timestamp\r\n' : mutation && request.malformedResponse ? (request.malformedResponse === 'null' ? 'null' : 'invalid JSON')
        : JSON.stringify(status >= 400 ? { detail: 'Synthetic denial' } : { ok: true, project_instance: request.projectInstance ?? 'a'.repeat(32) });
      return new Response(body, {
        status, headers: { 'Content-Type': csv ? 'text/csv' : 'application/json',
          ...(csv ? { 'Content-Disposition': 'attachment; filename="tag-history.csv"' } : {}),
          ...(['service_requests', 'command_queries', 'operations_queries', 'recipe_sessions', 'recipe_transfers', 'image_queries', 'history_queries'].includes(request.operation) ? { 'X-OpenHMI-Project': request.projectInstance ?? 'a'.repeat(32) } : {}), ...(mutation ? {
          'X-OpenHMI-Operation-ID': 'b'.repeat(32), 'X-OpenHMI-Audit-Status': status >= 400 ? 'denied' : 'pending' } : {}) },
      });
    };
    await api('/api/project');
    if (request.operation === 'recipe_transfers') {
      const histories = [], results = [];
      for (const item of request.queries ?? []) {
        const paths = recipeTransferPaths(item.filters, item.before, item.verified, item.options);
        histories.push(paths.historyQuery);
        await readRecipeTransferStatus(paths.endpoint);
      }
      for (const item of request.details ?? []) {
        const path = recipeTransferPath(item.id, item.options);
        await (item.options?.download ? api(path) : readRecipeTransferStatus(path));
      }
      for (const item of request.dispatches ?? []) {
        try { results.push(await dispatchRecipeTransfer(item.profile, item.revision, item.version, item.project, item.reason)); }
        catch (error) { results.push({ error: error.message, status: error.status, operation_id: error.operation_id, audit_status: error.audit_status }); }
      }
      return { requests: requests.slice(1), histories, results };
    }
    if (request.operation === 'recipe_sessions') {
      const results = [];
      for (const item of request.actions) {
        try {
          results.push(item.action === 'read' ? await readRecipeSession()
            : item.action === 'login' ? await signInRecipe(item.name, item.password) : await signOutRecipe());
        } catch (error) { results.push({ error: error.message, status: error.status, operation_id: error.operation_id, audit_status: error.audit_status }); }
      }
      return { requests: requests.slice(1), results };
    }
    if (request.operation === 'recipe_mutations') {
      const before = JSON.stringify(request);
      const results = [];
      for (const item of request.mutations) {
        try {
          results.push(item.action === 'policy' ? await saveRecipePolicy(item.policy, item.version, item.reason)
            : item.action === 'permit' ? await setRecipeSimulatorPermit(item.allowed, item.reason)
            : item.action === 'image' ? await uploadRecipeImage(new File([Uint8Array.from(item.bytes)], item.name, { type: item.type }), item.reason)
            : item.action === 'create' ? await createRecipe(item.code, validatedRecipeContent(item.content), item.reason)
            : item.action === 'revise' ? await saveRecipeRevision(item.recipe, item.latest, item.parent, validatedRecipeContent(item.content), item.reason)
            : item.action === 'transition' ? await transitionRecipeRevision(item.id, item.transition, item.version, item.reason)
            : await selectRecipeRevision(item.id, item.version, item.selection, item.reason));
        } catch (error) { results.push({ error: error.message, status: error.status, operation_id: error.operation_id, audit_status: error.audit_status }); }
      }
      if (JSON.stringify(request) !== before) throw new Error('Recipe serialization mutated input');
      return { requests: requests.slice(1), results };
    }
    if (request.operation === 'alarm_mutations') {
      const results = [];
      for (const item of request.mutations) {
        try {
          results.push(item.action === 'note' ? await saveAlarmNote(item.id, item.comment)
            : item.action === 'shelve' ? await shelveAlarm(item.id, item.duration, item.reason)
            : await restoreAlarm(item.id, item.expected, item.reason));
        } catch (error) { results.push({ error: error.message, status: error.status, operation_id: error.operation_id, audit_status: error.audit_status }); }
      }
      return { requests: requests.slice(1), results };
    }
    if (request.operation === 'operations_queries') {
      for (const item of request.activity) await readActivity(item.filters, item.before, item.options);
      for (const item of request.diagnostics) await readDiagnostics(item.criteria, item.offset, item.options);
      return { requests: requests.slice(1), csv: request.activity.map(item => activityCsvPath(item.filters)),
        exports: request.diagnostics.map(item => diagnosticsExportPath(item.criteria)), outcomes: activityOutcomes };
    }
    if (request.operation === 'history_queries') {
      const tags = '设备 A,Motor.Speed,设备 A';
      await api(sparklineHistoryPath('设备 A', 10));
      await api(trendReadPaths({ tags, seconds: 60 }).query);
      const fixed = trendReadPaths({ tags: 'Motor.Speed', seconds: 30, end: 1700000000.125 });
      await api(fixed.query);
      await api(trendReadPaths({ tags: 'Motor.Speed', seconds: 10, end: 0 }).query);
      await api(trendReadPaths({ tags: 'ignored', seconds: 10, end: 1700000000.125, captureId: '9223372036854775807' }).query);
      await fetchHistoryCsv(fixed.csv);
      await fetchHistoryCsv(historyExportPath({ tags, seconds: 3600, end: 1700000000.125 }));
      await api(historyExportPath({ tags, start: 0, end: 31536000, complete: true, projectInstance: 'a'.repeat(32) }));
      await recordedHistoryTags({ prefix: '设备 ', after: '设备 A', limit: 100, projectInstance: 'a'.repeat(32) });
      await recordedHistoryTags({ projectInstance: 'a'.repeat(32) });
      await api(captureCsvPath(123));
      return { requests: requests.slice(1), empty: trendReadPaths({ tags: '', seconds: 10 }) };
    }
    if (request.operation === 'image_queries') {
      await listProjectImages();
      await listProjectImages({ before: 42 });
      await listProjectImages({ search: '设备 / %.png?#' });
      await listProjectImages({ before: '9223372036854775807', search: '设备 / %.png?#', limit: 32 });
      await listProjectImages({ limit: 1 });
      await listProjectImages({ search: 'x'.repeat(100) });
      return requests.slice(1);
    }
    if (request.operation === 'command_queries') {
      await readLatestCommand('设备 / Cycle?#');
      await api(commandHistoryPath());
      await api(commandHistoryPath({ limit: 200, command: '设备 / Cycle?#', state: 'unresolved', before: '9223372036854775807' }));
      for (const state of ['unresolved', ...commandStates]) await api(commandHistoryPath({ state }));
      await api(commandTransactionPath(123));
      await api(commandTransactionPath('9223372036854775807', true));
      return { requests: requests.slice(1), states: ['', 'unresolved', ...commandStates] };
    }
    if (request.operation === 'service_requests') {
      for (const [action, captureId] of [['start', 0], ['stop', 123], ['delete', 123]]) {
        await sendCaptureCommand('设备 / trend?#', action, captureId);
      }
      await publicationStatus();
      await claimPublicationStation('station 设备');
      await claimPublicationStation('station 设备', true);
      await releasePublicationStation('station 设备');
      await uploadProjectImage(new File([new Uint8Array([137, 80, 78, 71])], '机器 pic #.png', { type: 'image/png' }));
      return requests.slice(1);
    }
    if (request.operation === 'lifecycle_requests') {
      await saveProjectDraft(request.project, 123);
      await applyLiveProject(123, '  更改画面  ');
      await applyLiveProject(124, '  ');
      await acknowledgeAlarms(1, '已检查');
      await acknowledgeAlarms(null, 'All inspected');
      await acknowledgeAlarms(null, 'Selected inspected', [2, 3]);
      return requests.slice(1);
    }
    for (const value of [0, 0.25, false, true, '001 设备', '']) {
      await writeControlValue('details__motor__speed', value, 123);
    }
    await activateControl('details__motor__start', 123);
    await renewSubscription('contract-viewer', ['overview', 'details'], 'MotorA', 42);
    await renewSubscription('contract-viewer', [], '', 43, true);
    return requests.slice(1);
  }
  throw new Error('Unknown frontend contract operation');
}
