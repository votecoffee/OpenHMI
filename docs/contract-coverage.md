# Schema and API contract coverage

This audit covers the production palette/serializers and the request paths named
below. It is not a claim that every API response or every possible query is
formally modeled. Controller, Windows station and operator acceptance remain in
the [project plan](project-plan.md). No PLC access or soak is required here.

| Boundary | Automated evidence | Practical limit |
| --- | --- | --- |
| Alpha 2 release | Clean 46ac70e; 493-file ZIP, standalone notices, four direct/managed worker/transport cases, standalone edit/alarm/stop, packaged baseline, manager/lifecycle/SQL checks, six headless workflows and 42 tests; all four unauthenticated public asset byte hashes match | Separate artifacts from the earlier private candidate. Build-PC/default-auto qualification only; station/domain/display/PLC/load/soak remain open |
| Patched frozen runtime | `verify-packaged-worker.py --extensions --transport-check`: actual frozen parent/initial/recovered worker cleanup and version/source identity, both formats direct/managed, crash/no-replay and held watchdog; package baseline/manager/console checks pass; fixture/build-gate/spec/runner tests pass | Private clean-source 314a208 candidate; installed/public release unchanged. Four finite launch observations, not rare-event reproduction, target-station or soak proof. Default auto only |
| Patched Python cleanup candidate | `inspect-python-transport.py`: same installed private-method normal/reset diagnostic fails cleanup on 3.14.3 and passes on verified 3.14.11 x64; candidate default-loop native probe passes eight cases with zero tracked open sockets/protocols; 55 source/runtime/worker/schema regressions and self-check pass | Isolated official embed archive with existing dependency overlay, not a clean install or frozen/managed distribution. Original rare network trigger not reproduced; no PLC/soak/target-station acceptance |
| HTTP loop selection/close | `test_http_runtime.py`: auto forwarding, owned selector loop/cleanup/error propagation, launcher option and invalid-mode preflight; `verify-http-disconnects.py`: actual Windows auto/selector HTTP lifecycle, six resets/two graceful closes per mode, follow-up GET/revisions and tracked socket/protocol/loop cleanup | Source-only optional workaround. Rare original reset did not recur; controlled installed-code branch test is synthetic. Windows selector socket/pipe/subprocess limits apply; no load/soak, frozen or managed-mode acceptance |
| Merge-preview response | `test_merge_preview.py`: real SQL/HTTP unresolved/local/current previews through the production JS validator without mutation, rendered envelopes, safe counter, unique paths, requested choices and completion coherence; headless `merge-preview.spec.mjs`: eight malformed replies, no crash/merge, retry/reason retention and intact local export/copy/revisions | Consumed fields and choice coherence only; Python owns merge computation/full project validation. Browser safe counters, server int64 unchanged. No native/target-station proof |
| Revision comparison response | `test_revision_comparison.py`: actual SQL-backed HTTP replies for both scopes through the production JS validator, context/revision/change-shape rejection, absent and nullable JSON values; headless `revision-comparison.spec.mjs`: malformed/mismatched replies, no rendering error/stage action, retry and retained reason/revisions/no writes | Consumed comparison fields only, not a duplicate full JS project schema. Positive safe browser counters; server int64 range unchanged. No native/target-station proof |
| History refresh ownership | Headless `project-history-races.spec.mjs`: controlled older successful/failed JSON completions after a newer refresh, latest rows, retained restore reason, staging availability and unchanged revisions/no writes; existing history fault tests cover current-request failures and recovery | Read-result guard only; outstanding I/O may finish. No atomic cross-request snapshot, merge cancellation or target-account/station proof |
| Recovery selection ownership | `test_recovery_review_loader.py`: controlled file/project/server completion order, stale failures, invalidation and current error feedback through the production loader; headless `recovery-import-races.spec.mjs`: delayed older file cannot start a stale identity read, replace/export over newer selection or reopen closed browser-copy review | Read-result ownership only; issued reads may complete. No cancellation/replay of merge writes, transport abort guarantee or native station proof |
| Recovery JSON import | `test_recovery_import.py`: actual file decoder, size/read/JSON failures, envelope/revision/identity bounds, current/legacy request parity with Python RecoveryRequest/MergeRequest and Python rejection of invalid project content; headless `recovery-import.spec.mjs`: invalid envelopes never preview, valid imports stay review-only, retained bytes/revision counters unchanged | Browser revisions limited to positive safe integers; server retains its existing int64 limit. No duplicated full JS project schema, native disk or target-station acceptance |
| Reviewed browser-copy cleanup | `test_browser_identity.py`: equivalent snapshot, absent/changed/malformed record, denied read/remove and local retry; headless `recovery-cleanup.spec.mjs`: saved draft plus warning, retry without another merge/revision and preserved newer copy; `editor-recovery-cleanup.spec.mjs`: editor denial/change faults, protected older copy, separate subsequent edits and reload/export without save/Apply | Shared editor/Revisions status and guarded cleanup. Reread/compare/remove is best effort across tabs, not atomic browser-storage CAS. Fresh-key reload needs session storage. No physical disk or target-station proof |
| Browser origin identity | `test_browser_identity.py`: actual shared UUID bit/format, recovery identity persistence and storage-denial fallback; headless `http-origin.spec.mjs`: real non-secure origin with native UUID absent, runtime/editor/canvas/session/lease behavior and explicit image-digest capability error | Origin maps to loopback fixture only, no TLS deployment or remote station proof. Image hashing still needs SubtleCrypto; no weak random or hash bypass |
| Browser recovery listing | `test_browser_identity.py`: scoped scans, partial read and enumeration denial, retry, empty list and malformed-record compatibility; headless `recovery-list.spec.mjs`: partial/total read failure, readable-copy review, server-copy availability, explicit refresh recovery and unchanged revisions/no writes | Synthetic storage failures only. Malformed recovery records retain existing skip behavior; no corruption repair or physical disk acceptance |
| Browser recovery storage | `test_browser_identity.py`: candidate reads/write failure, scoped session reference, malformed/foreign reference rejection, repeated denial and session unavailability; headless `recovery-storage.spec.mjs`: denied read/write, quota exhaustion, persistent status, exact JSON export, preserved unread copy, local-only retry, reload into pending review, explicit merge and clean post-merge reload | Injected browser storage faults on authenticated loopback fixture; no physical disk failure, target-station or soak acceptance. Session reference requires available session storage. Recovery record format and malformed-record handling remain unchanged |
| Canvas tab containers | `test_canvas_tabs.py`: partition validation, legacy hash, scoped references, initial mount and translated fragment remapping; browser `canvas-tabs.spec.mjs`: authoring/duplicate/undo, keyboard focus, hidden history absence, discarded unsent edits, retained grid pages, structural invalidation, cross-screen/reload reset and no commands | Freeform stack panels. Hidden widgets unmount; all panel tags retain acquisition. Presentation-only grid pages persist within the container lifetime; other local edits reset. No reduced hidden-tag demand or physical-display acceptance |
| Recipe authoring panels | `test_recipe_authoring_contract.py`: real content/policy models through actual stateless field callbacks, dirty/code/image/permit values, disabled fields and module graphs; settings/mutation/library SQL/HTTP contracts plus strict simulator permit true/false/role/driver/no-replay checks; policy/library/image/approval/production-copy browser workflows | Parent state, approval/role/gate/busy guards and moved JSX retained; only simulator request construction becomes a focused API helper. No real PLC writes or release replacement |
| Merge review/history boundary | `test_merge_review_contract.py`: legacy review/download identity, initial review, absent/null/false/zero/empty/escaped/long change display, 500-row bound, exact candidate JSON, filename/MIME/click/revoke and graphs; SQL preview/comparison/import tests and recovery/conflict/export browser workflows | Moved and remaining listing bodies unchanged. Export preserves unvalidated local edits for review; request validation/authorization and explicit Apply remain with existing owners. Offline source only, Alpha 2 unchanged |
| Security module boundaries | `test_security_modules_contract.py`: real SQL-backed sessions through permission/group/inspection matrix, eight export identities, shared context, current-user/color/lock render parity and login event; session/backend authorization and machine contracts; security admin/login/lock/publication browser workflows | Moved rule/UI and 18 caller bodies unchanged apart from imports. Controls exclude administration/login/API dependencies; mode dispatch retains its own audited write owner. Synthetic accounts/FakeWindows only; Alpha 2 unchanged |
| Localization core/selector boundary | `test_localization_core_contract.py`: seven legacy/canonical exports, mixed provider/hook context identity, saved RTL language data, zero/false interpolation, empty/default/alarm fallbacks and core/readout graphs; translation/machine/image/chart/time regressions plus language/entry/alarm and RTL persistence/focus browser workflows | Core/selector and 36 caller bodies unchanged apart from imports. Context remains singular; no provider/menu policy or text/schema changes. Offline source only, Alpha 2 unchanged |
| Translation catalog/enumeration | `test_project_translations_contract.py`: real palette controls on overview/secondary screen, tab captions, alarm guidance and every UI key, unique ordering/empty values, translated strict saved round trip, no input mutation, legacy catalog identity and pure graphs; metadata/time contracts and language/alarm/localized-entry browser workflows | Catalog/helper expressions and remaining editor/provider/selector bodies unchanged. Source keys and text order preserved; no new translation coverage claimed beyond existing enumeration. Offline source only, Alpha 2 unchanged |
| Project metadata/alarm settings | `test_project_metadata_contract.py`: legacy pure helper identity, nondefault/default strict project round trips, alarm field/direct-wrapper equality, recovery text/bit32/false flags and module graphs; SQL alarm tests; language/flag and alarm authoring/runtime browser cases | Metadata/alarm/language bodies unchanged. Shared language-tab state is retained and browser checked. Metadata excludes React/UI; alarm editor excludes localization/API. Offline source only, Alpha 2 unchanged |
| Input authoring/runtime boundary | `test_input_fields_contract.py`: actual palette field callbacks/serializers against strict choice models, conversion and Unicode/empty/numeric-looking values, invalid numeric repair, capacity/remove guards, legacy identity, UTC endpoints/clear/unparseable value and independent graph; backend allowlist/date/rebound tests and secured entry browser workflow | Field and remaining runtime bodies unchanged; authoring imports pure UTC helpers only. JavaScript date normalization policy unchanged. No controller/station or Alpha 2 replacement |
| Image authoring/runtime boundary | `test_image_controls_contract.py`: seven legacy/canonical export identities, strict saved static/state/motion round trip, rendered field/readout parity, localized alt/state text, geometry, bad/stale/lost/unknown/range cases and direct graphs; image-library SQL/HTTP and canvas-surface contracts; image-control/upload/picker/background browser workflows | Authoring/render bodies unchanged; runtime uses existing pure image paths and excludes picker/upload/API modules. Keyed image failure handling retained by source proof. Offline source only, Alpha 2 unchanged |
| Runtime chart families | `test_chart_runtime_contract.py`: canonical/legacy renderer identity/output, strict saved bar/radar/pie/XY settings round trip, independent bundle graphs, mixed healthy/stale readings, bounds/negative bars, zero/negative/large finite pie totals and invalid XY/radar suppression; chart-editor/process-graphic contracts and chart drag/drop/Apply browser workflow | Moved render/calculation bodies and existing CSS unchanged; pure shared helpers have no imports. Charts consume cached values; no API/write/transport changes. Offline source only, Alpha 2 unchanged |
| Machine control boundaries | `test_machine_controls_contract.py`: nine canonical/legacy export identities, strict saved state/mode/bit/lamp/check round trip, editor/render equality, symbol enum parity, bit 31/range/unknown state, mixed quality/localization and module graphs; backend mode/security/binding tests and machine/secured-input browser cases | Moved bodies and palette defaults unchanged. Readouts/editors exclude write/security path; mode selection keeps explicit protected dispatch. Offline source only, Alpha 2 unchanged |
| Trend module boundaries | `test_trend_modules_contract.py`: legacy pen-editor identity, strict saved pens/recording round trip, SVG gap/Boolean/cursor output, pure quality/range/heartbeat/interpolation cases and direct bundle graphs; SQL history/capture contracts and five sparkline/trend/source/fit-width browser cases | Moved and remaining runtime bodies unchanged; CSS, polling/capture/query ownership retained. Pure sample graph has no imports; editor/plot exclude history/recording APIs. Offline source only, Alpha 2 unchanged |
| Engineering settings panels | `test_engineering_panels_contract.py`: five direct/dispatcher render comparisons for empty and nondefault strict projects, actual serializer round trip and per-panel bundle graphs; existing command/faceplate/history/browse workflows plus draft metadata/ID validation browser case | Moved panel and shared draft callback bodies unchanged; hook ownership follows existing keyed tab. API, transport, Apply and schema ownership retained. Offline source only; Alpha 2 unchanged |
| Tag manager/catalog boundary | `test_tag_manager_contract.py`: strict saved scalar/UDT/scaled settings round trip, catalog legacy identity and standalone dependency graphs; actual engineering/catalog and source-preview HTTP contracts; local tag authoring, delayed browse, faceplate/runtime and source-snapshot browser workflows | Catalog/member/initialization and tag JSX bodies retained; tag-only hooks move to keyed child and tag add specializes the prior shared callback. Offline source only; no PLC or Alpha 2 replacement |
| Historian export panel boundary | `test_history_export_contract.py`: real saved historian round trip, populated/empty initial panel and standalone bundle graph; history/engineering/CSV HTTP contracts and three history/search/export browser cases | Component and remaining engineering bodies unchanged. Preserves local/UTC bounds, retired-tag search and project-pinned bounded/complete CSV. Offline source only; Alpha 2 unchanged |
| Canvas surface/editor boundary | `test_canvas_surface_contract.py`: legacy/canonical surface/image helper identity, actual saved layout and rendered layer/member/locked background/Unicode/image contract, own-property lookup and direct bundle graph; canvas/source/frontend tests plus four geometry/tab browser workflows | Render/shared/editor bodies unchanged; explicit editor adapter retained. Direct surface excludes editor/image-picker/API helpers; configured widgets still own their runtime actions. Source/headless only |
| Web document/static registrar | `test_web_routes.py`: 13 page paths/bytes/headers/context/order, final static mount, 404 and OpenAPI exclusion; lifecycle/context/runtime tests plus designer/operator browser workflow. One-time baseline comparison retains identical OpenAPI, route fingerprint/index AST and GET/HEAD response bytes/headers | Server still owns assembly/lifespan/resources; asset-failure injection moved to canonical owner without weakening cleanup. No auth/cache policy or frozen/station acceptance change |
| Progress process-family boundary | `test_progress_contract.py`: canonical/legacy identity/output, strict saved round trip, zero/normalized/clamped scale, out-of-range/invalid range and localized bad/stale/lost data; process bundle graph and secured entry/progress browser workflow; security route tests reject progress writes | Unchanged body/defaults/styles. Process owner avoids display facade/editor/write imports. Source/headless software evidence only |
| Static annotation boundary | `test_annotation_contract.py`: canonical/legacy function/catalog identity, Python symbol enum parity, saved style/size/rotation/Unicode and escaped localized HTML, canonical bundle graph; maintained canvas workflow covers drag/save/Apply, font/alignment/rotation and conditional highlight | Unchanged renderer/catalog bodies. Parent conditions still consume cached bindings; canonical annotation module excludes live-tag/edit/write/security. Source/headless evidence only |
| LED readout module boundary | `test_led_display_contract.py`: canonical/legacy identity, canonical/SDK rendered equality, precision/negative-zero/digit/range/overflow/localized quality cases and direct bundle dependency graph; maintained canvas LED workflow covers persisted Apply, segment/dot placement, overflow/stale/recovery | Unchanged glyph/render bodies and SDK guards. Direct renderer excludes edit/write/security; combined SDK intentionally supports editable controls. Source/headless evidence only |
| Time readout module boundary | `test_time_display_contract.py`: canonical/legacy identity, Python UTC maximum parity, endpoint/invalid conversions, localized UTC/duration/quality rendering and standalone renderer dependency graph; secured input browser workflow covers actual UTC writes, limits, stale readout and duration rounding | Unchanged function bodies; source/build-PC only. No controller, target display/domain or frozen release acceptance implied |
| Typed live-tag grid | `test_tag_grid.py`: canonical/legacy authoring field identity after view/snapshot hook extraction, all-row quality/duplicate-alias/type/missing/pending/runtime-loss coverage, optional search/sort/export true/default-false hash parity, shared reading/CSV quoting/formula/Unicode/quality/time/clipping contracts, static translated-name/tag sorting, stable ties and locale fallback, Unicode/name/tag matching, unchanged demand, actual row/column callbacks and serializers, typed formatting, quality/type isolation, clipping/bounds, UDT refs, legacy hash and SQL/HTTP/source/write rejection; browser `tag-grid.spec.mjs`, `grid-sort.spec.mjs`, `grid-csv.spec.mjs`, `grid-quality.spec.mjs` and `source-preview.spec.mjs`: optional/reordered/renamed columns, no duplicated units, translated rows, local search/clear/no-match and paging/reset on tab/row/enable changes, stale/recovery, redaction and no commands or search-induced draft saves | 200 rows, 50 rendered/page, 3–5 built-in columns with Name/Value/Quality required. All pages retain acquisition. Generic JSON/SQL datasets, arbitrary column types, live-value sorting and historian/generic-dataset exports remain separate |
| Workflow-step indicator | `test_workflow.py`: actual model/palette/serializers/reorder renderer, quality/unknown codes, localization, UDT references, real SQL/HTTP binding and protected-route write rejection; browser `workflow.spec.mjs`: add/remove/reorder, translated labels, current/unknown/stale/recovery and no command requests | Read-only position, no inferred completion. Grid dataset and tab/hidden-panel contracts remain in #22; no controller or physical display acceptance |
| Project presentation profiles | `test_theme.py`: actual callbacks/serializers, strict defaults/ranges, SQLite/source and legacy plain/branded hashes; browser `theme.spec.mjs` and `source-preview.spec.mjs`: draft/Apply, scaling/touch targets, fixed canvas geometry, translated labels, neutral surfaces, partial/unknown fallback and unchanged quality/priority/security cues | Built-in Standard/Dense/Touch with Standard/Light surfaces and station text. Fallback fixtures mock initial read presentation only; no external CSS packs, arbitrary palettes or physical display/touch acceptance |
| Saved control schemas and palette | `test_frontend_contract.py`: real palette kinds, family/category uniqueness, defaults, select options and complete field-preserving round trips | Nondefault fixtures must be extended as behavior is added |
| Configuration source and staging | `test_project_source.py`, `test_source_reconciliation.py`, `test_source_merge.py`, `test_source_secrets.py`, `test_source_python.py`, `test_source_preview_contract.py`, browser `source-preview.spec.mjs`: export, v1 strict/v2 base/v3 references, CLI/SQL/HTTP, choices, atomic recovery/assets, authored Python byte-preserving offline validation/review copies, production-renderer snapshots, redaction/binding fencing and last-valid retention | Destination revalidates staging. Manual snapshots add no preview actions/demand. Initial references omit source values; Python transfer never installs/activates code. Reparse observation is mocked. Continuous live preview, integrated IDE and dependency packaging remain deferred |
| Git source workflow | `test_source_git.py`: local bare remote/two author clones, independent merge, conflicting index stages, preserved last request/Python, manual resolution and clean checkout with Windows autocrlf; explicit SQL/HTTP stage only after review | Git optional and never invoked by production source tools; no automatic rebase/merge, Python transfer or Apply |
| Reviewed extension registration | `test_control_extensions.py`, `test_extension_registry.py`: two actual factories, manifest/schema/default parity, requirements, legacy migration, strict rejection, SQL/HTTP/package transfer, quality and UDT demand; `stepper.spec.mjs` checks protected editing and independent incompatible-control isolation/recovery | Reviewed Stepper and LED Display registrations; arbitrary plugin discovery and numbered-revision migrations are separate |
| Tag catalog and binding rejection | `test_engineering_contract.py`, `test_binding_rules.py`: real draft catalog to JS pickers, tag-type filtering, validation order and unchanged rejected drafts | A valid binding does not prove a physical PLC address exists |
| UDT faceplates | Real browser resolver compared with backend expansion across eligible controls, secondary screens and nested tag fields | Adding a new tag-bearing property requires both resolvers and fixtures |
| Value/actions, leases, project lifecycle and alarms | Actual browser helpers validated against strict request models; methods, headers, revisions and payload fields checked | Fake-fetch contract checks do not authenticate a real user or dispatch a controller write |
| Trend recording, station ownership and image upload | Actual capture/claim/renew/release helpers plus binary File upload contract checks | Read-page query construction and response payloads are separate boundaries |
| Command history queries and transaction export | `test_command_contract.py`: production builders to the real FastAPI registrar through an in-process client; every UI state matches the server enum, Unicode filters, bounds, integer IDs and export headers | History data and the security hook are stubbed; domain/browser tests cover behavior and permissions |
| Command transaction/history responses | `test_command_responses.py`: real SQL detail, filtered/cursor pages, exports and restart reconciliation across all eight states through production JS validators; malformed sequence/page browser recovery | Seeded offline lifecycle states do not prove PLC execution; nullable results/errors and empty event histories remain compatible |
| Image listing queries and pages | `test_image_contract.py`: production queries to the real registrar, Unicode search, cursor/page bounds, real SQLite pages to the actual JS validator and malformed-page rejection | Listing fixtures do not test image decoding; JSON paging cursors must be safe positive JS integers |
| Historian/trend reads and exports | `test_history_contract.py`: production paths through both real registrars; live/fixed windows, context, recorded tags, bounded/complete CSV, capture reads/CSV, invalid ranges and stale project guards | Data services are stubbed for query binding; existing domain/browser tests cover actual acquisition and export behavior |
| History windows and recording status responses | `test_trend_responses.py`: actual SQL sampling/query/listing through real HTTP registrars into production JS validators; context, truncation, quality, rollover, stopped/restarted captures and malformed replies | Offline sample snapshots do not prove acquisition; history supports equal epochs and different ordering between tags; optional legacy pen metadata remains accepted |
| Recorded-tag catalog responses | Real SQLite historian pages through `isRecordedTagPage`, malformed-page fixtures and browser no-crash/recovery regression | This is a bounded catalog response contract, not complete history/capture response parity |
| Schema ownership/import compatibility | `test_project_models.py`: direct family/domain imports, no service/HTTP/Pillow/SQLite dependency, shared canonical/legacy classes and project round trips | Import isolation is not a runtime performance or packaging benchmark |
| Activity/diagnostics queries and exports | `test_operations_contract.py`: actual production read helpers/URLs through the registrar; Unicode filters, UTC conversion, precise cursors, limits/defaults, project headers, CSV quoting/formula escaping and export permissions | Journal is real SQLite; driver metadata/security hooks are controlled offline fixtures; no browser-local timezone or controller acceptance claim |
| Activity/diagnostics responses | `test_operations_responses.py`: real SQL journal outcomes/pages/restart and actual driver/worker projections through the registrar into production JS validators; malformed paging and scan-age checks | Security is stubbed in contract fixtures; browser tests cover denial/recovery; fake transport does not establish PLC or station acceptance |
| Read-only diagnostics projection | `test_diagnostics.py`: catalog replacement at snapshot release, common snapshot time, worker read outside the driver lock, route fault precedence, filter/paging and value omission | Controlled boundary regression, not a concurrency stress benchmark; HTTP and browser contracts remain separate checks |
| Identity-session snapshots | `test_security_session_contract.py`: real SQL security service/session route into the production guard; local/expired sessions, live permission changes, mocked Windows mappings/disable, public fields and malformed payloads; validated read-helper errors | Windows authentication is mocked, not OS/domain acceptance; UI retains generation fences and last-confirmed identity behavior |
| Selected-recipe snapshots | `test_recipe_selection_contract.py`: actual SQL create/load/approve/revise/withdraw/clear/reopen responses into the production guard; images, Unicode, typed/safe-integer boundaries and malformed payloads | Security principal and local publication callback are stubbed; display guard covers consumed fields, while request models enforce full recipe limits; no PLC transfer or controller acceptance |
| Live alarm snapshots | `test_alarm_snapshot_contract.py`: real SQL/HTTP monitor snapshots for priorities, acknowledgement, shelving, quality/staleness, retirement/reopen and legacy/malformed payloads; read endpoint does not acquire source data | Guard validates live-banner fields and legacy fallbacks, not complete occurrence/history DTOs; source values are synthetic and no controller acceptance is implied |
| Applied-project snapshots | `test_applied_project_contract.py`: real palette/Pydantic/SQLite save/apply and active HTTP responses through the production guard; all control kinds, screens, faceplates, freeform/flow layout metadata, legacy and malformed replies | Runtime callbacks are stubbed; schema/display compatibility does not prove PLC binding validity, asset availability or native station acceptance |
| Tag-status snapshots | `test_tag_snapshot_contract.py`: real acquisition/cache responses with FakePLC through the production normalizer; held/pending, partial bad-tag faults, stale recovery, disabled and status-only metadata; GET cannot poll/subscribe or copy samples in status-only mode | Top-level validation retains per-tag fault isolation; control-specific quality/type handling remains separate; FakePLC is not controller acceptance |
| Alarm-console queries and exports | `test_alarm_query_contract.py`: generated occurrence/event/detail/note/CSV URLs through real SQL-backed routes; UI enum parity, Unicode/UTC/cursors, limits, errors and CSV escaping | Read contracts do not validate detailed response DTO parity or exercise note-write authorization; source sampling is excluded and detail trigger values are omitted |
| Detailed alarm responses | `test_alarm_response_contract.py`: real SQL occurrence/event/note pages and cached details through DOM-free production validators; legacy null attribution/metadata, shelving, wrong identities and malformed paging | Validators cover fields consumed by each view, not strict HTTP response filtering; CSV bulk pages are a separate boundary |
| Alarm mutations | `test_alarm_mutation_contract.py`: actual browser note/shelve/restore payloads through strict models and secured SQL-backed routes; attribution, denials, stale restore guards and receipt/error propagation | No PLC source acquisition or writes; operating-system authentication and controller acceptance remain separate |
| Shelving-list queries/responses | `test_alarm_shelf_contract.py`: actual browser URLs and DOM-free guard through SQL-backed routes; ordered pages, encoded cursors, strict bounds, row compatibility and restoration of a 100-character alarm ID | Guard covers consumed fields; no strict response DTO filtering or PLC acceptance; browser regression covers retained-data recovery |
| Recipe write requests | `test_recipe_mutation_contract.py`: production create/revise/transition/select helpers and content normalization through strict models and SQL-backed lifecycle routes; same-user approval, stale conflicts, loaded-copy independence, denials and HTTP error propagation | Identity and publication hooks are stubbed; browser/domain tests cover local authentication and workflow; synthetic receipt headers do not add journal semantics to recipe routes |
| Recipe policy/image uploads | `test_recipe_settings_contract.py`: actual policy PUT and raw File POST through strict models and SQL-backed routes; version conflicts, Boolean permit fixtures, reason encoding, binary fidelity, PNG/JPEG normalization, denials and upload bounds | Identity hooks and permit values are mocked; HTTP streaming size limit is tested using generated URL/headers with a bounded synthetic payload; no PLC acceptance |
| Recipe authentication/session requests | `test_recipe_session_contract.py`: production read/login/logout helpers through real RecipeAuth and SQL-backed HMI Security; strict models, cookie rotation/expiry, origin rejection, account delegation and group permission changes | Windows identity provider is mocked; browser tests cover local form/logout errors and HMI UI delegation; no new session-response guard or OS/domain acceptance |
| Recipe transfer requests/queries | `test_recipe_transfer_contract.py`: actual browser helpers through SQL-backed routes with simulator-only staging; filter/status query separation, precise cursors, strict bounds/models, stale guards, receipts and JSON export | Transport factory is forbidden; domain/browser regressions cover completion and running-copy verification; no live controller acceptance or full response guard contract |
| Recipe transfer responses | `test_recipe_transfer_responses.py`: real SQL/HTTP history/detail/verified responses through production record/page guards; all eight modeled command states, verified records outside the page, retired targets, nullable metadata and malformed paging | States are seeded offline; browser guards validate consumed fields, while server checks enforce hashes/integrity; no controller acceptance or strict response DTO filtering |
| Transfer dispatch receipts | `test_recipe_transfer_receipts.py`: actual simulator-backed success/pending/uncertain HTTP outcomes through pure receipt correlation and error-formatting helpers; malformed identities and no confirmation/replay | A validated receipt confirms request dispatch, not PLC completion; server/domain checks retain hash and running-copy authority; optional legacy receipt headers remain supported |
| Recipe library responses | `test_recipe_library_contract.py`: SQL/HTTP lifecycle snapshots through the production guard; all six revision states, typed values, policy/gates, audit differences, legacy optional fields and unavailable permits | Guard covers workspace-consumed fields, not full write-schema validation or hash integrity; selection/live-copy status and recipe session replies are separate boundaries |
| Recipe session responses | `test_recipe_session_responses.py`: actual local/HMI auth/session replies through production guards; expiry/logout, mock-Windows mappings, empty roles, legacy metadata, malformed names/roles/confirmations and input preservation | Guards cover consumed fields and identity confirmation; role authority remains on the server; no OS/domain acceptance or automatic replay |
| Recipe component import compatibility | `test_frontend_contract.py`: legacy picture/loaded/selected exports and direct readout palette binding retain focused-module function identity; recipe browser workflow checks all four parameter types, preview/images and loaded values | Component bodies and saved schemas are unchanged; existing project/palette contracts cover persistence; no controller acceptance implied |
| Chart editor separation | `test_chart_fields_contract.py`: actual bar/radar/pie/XY palette callbacks through Pydantic and serializer round trips; series-count limits, numeric-only/retired bindings, Unicode, precision, radar units/ranges, XY pairs, immutable inputs, compatibility export identity and isolated editor bundle | Component bodies and saved schemas are unchanged; empty radar range remains an invalid draft; browser regression covers designer edits, live render and bad quality; no PLC acceptance |
| Process graphic separation | `test_process_graphics.py`: saved tank/gauge models rendered through actual quality/localization contexts; stale/bad/missing/disconnected samples suppress geometry, out-of-scale values retain actual readouts with clamped geometry, accessible labels and legacy exports; bundle isolation | Graphic bodies/CSS rules and saved schemas are unchanged; headless chart workflow checks CSS loading and operator rendering; no screenshot, physical display or controller acceptance |
| Recipe authentication registrar | `test_recipe_auth_routes.py`: standalone HTTPS cookie/origin/rate-limit/shared-authorizer behavior, HMI delegation, idempotent HMI logout, stable model/OpenAPI ownership and fresh-process import isolation | Auth/recipe/transfer service construction remains in the combined registrar; Windows identity is mocked and no OS/domain acceptance is claimed |
| Main project library and acknowledgements | `test_workspace_contract.py`: real SQL/HTTP listings and create/import/open replies through canonical Pydantic models and production JS helpers; current-row uniqueness, legacy/Unicode names, request serialization, matching filenames, import hold, malformed JSON/replies and HTTP error non-replay; workspace browser faults | Confirmation validates wire identity/semantics, not PLC or physical installation; ambiguous operations require review and do not imply rollback; existing wire fields/OpenAPI are unchanged |
| Project-library artifact inventory | `test_workspace_inventory.py`: actual protected workspace ASGI queries, canonical Pydantic pages through production JS guards, known publication companions, metadata-only access, Unicode cursors, scan bounds, link/unavailable cases, query/response rejection and HMI/legacy permissions; workspace browser faults | Top-level known filenames only, 10,000 scanned entries and 100 returned rows maximum; metadata is not integrity/repair evidence; no contents/link-target reads or file actions; existing FastAPI OpenAPI is unchanged |
| Project file publication | `test_workspace_publication.py`: staged create initialization/retry, import short write and mid-publication rollback/retry, all companion/journal collision guards, destination race, changed/unremovable artifact retention and uncertain completed database/hold preservation | Synthetic local SQL/ZIP fault injection on the host filesystem; no multi-file crash/power-loss or adversarial external-writer guarantee; no existing files are replaced; OpenAPI is unchanged |
| Workspace background jobs | `test_workspace_jobs.py`: repeated cancellation during real create/import/export, queued switch/shutdown ordering, complete SQL/ZIP results and imported hold, failure during cancellation, ordinary HTTP error identity, cancelled upload before dispatch and no replay | Synthetic local projects and held connections; completed files are retained after request cancellation; partial publication/filesystem failure recovery is separate; OpenAPI is unchanged |
| Workspace runtime handoff | `test_workspace_switch.py`: candidate construction/startup failure, cancellation before/after ownership switch, blocked competing reads, stale-write rejection, post-switch error guidance without replay, lifespan cancellation/startup notification failure and store closure | Synthetic local databases, held connections and forbidden PLC factories; generic create/import/export thread cancellation is separate; OpenAPI is unchanged |
| Worker startup and cancellation | `test_worker_startup.py`: failed first/later task creation, unscheduled coroutine disposal, original failure retention, real app cleanup after startup failure, repeated cancellation during callbacks/executor/resource cleanup and initial sampling, unexpected task failure collection | Bounded event-controlled callbacks and in-memory SQL; no network/PLC access, forced process termination or indefinitely blocked vendor call acceptance; OpenAPI is unchanged |
| PLC shutdown isolation | `test_transport_shutdown.py`: first/last client-close failures, route-wrapper exceptions, per-route logging, independent close attempts, state cleanup, repeated close, bounded active-read draining, no late samples/replacement scans and explicit reopen | Fake PLCs only with no writes; a vendor close exception cannot prove its physical socket was released; no automatic reconnect or close retry |
| Runtime lifecycle ownership | `test_runtime_lifecycle.py`, `test_runtime_workers.py`: partial assembly across driver/configuration/services/routes/assets, real handler failure, initial sample and worker entry/exit failures, original-error preservation, cleanup isolation/order and no pre-worker identity publication | In-memory SQLite and default simulator with forbidden PLC factory; worker scheduling/transport remain separate; complete OpenAPI is unchanged |
| HTTP project context and operation receipts | `test_http_context.py`: runtime/workspace stale guards before handlers, read/headerless compatibility, generated HTTP error headers, real SQL journal outcomes through the actual JS API, pinned browser identity and no automatic write replay | Simulator/default runtime and controlled journal callbacks only; generic unhandled server exceptions remain outside this response policy; OpenAPI is unchanged |
| Recipe library registrars | `test_recipe_library_routes.py`: public reads, six canonical typed mutation adapters, identity/identifier forwarding, invalid body/path rejection before authorization, denied identity and error propagation; focused import isolation | Adapter stubs do not duplicate service policy; existing real SQL/JS/browser contracts cover revisions, self-approval, loaded copies and policy behavior; complete OpenAPI and route order are preserved |
| Recipe transfer registrar | `test_recipe_transfer_routes.py`: standalone history/export bounds, role checks, binary-safe query forwarding, export headers, recipe-local/HMI journal identity, conditional group authorization and journal-before-dispatch guards | In-memory SQL journal and controlled transfer callback; existing transfer domain/HTTP/browser contracts cover actual service and simulator behavior; complete OpenAPI output is preserved |
| Recipe image registrar | `test_recipe_image_routes.py`: standalone read/upload HTTP adapter, public headers, byte/reason/identity forwarding, role/MIME/query guards, exact/overflow bounds and early stream termination; focused import isolation | Service normalization/storage/policy/audit ownership is unchanged; existing SQL/browser tests exercise actual PNG/JPEG handling; complete OpenAPI output is preserved |
| Runtime faults and status | Domain tests and selected browser fault-injection workflows for stale/bad data, malformed responses and recovery | Response DTO parity is not yet a complete cross-language schema contract |

## Python computation-worker boundary

`test_script_protocol.py` checks strict version/kind/identity/context validation,
JSON type/structure/UTF-8 byte limits, duplicate-key rejection, framing, partial
reads, backpressure deadlines and pre-dispatch cancellation. `test_script_host.py`
uses real spawned processes for result correlation, registration/handler faults,
invalid results, crashes, hung startup/actions, overload, cancellation, shutdown,
restart budget/backoff and no replay. A controlled spawn-failure test verifies
unstarted resource cleanup; an independent local ASGI app remains usable after
a computation worker exits. Worker endpoint imports exclude driver/security/server
modules; spawn may import its launch entrypoint, but receives no live HMI services.

`test_script_runtime.py` adds source HMI integration through real security, SQL
activity and HTTP routes with spawned children. It covers authenticated context,
binding/group/condition/revision denial, journal-before-dispatch failure, overload,
crash uncertainty, results treated as data, Apply and logout while a worker waits,
stale-result discard, startup conflicts/holds and cleanup after lifespan failure.
Project-lock contention and a control rebind between dispatch selections are
rejected without executing the worker; the rebind rejection is journaled.
The parent's dispatch guard holds the Apply lock through send and releases it
before waiting for Python; a rejected guard leaves the worker ready.

This is source API evidence, not launcher/workspace, frozen-process, browser UI,
OS sandbox or hardware acceptance. Existing `--handlers` still execute in-process.
The default HTTP request schemas remain unchanged; actual browser-helper receipt
contracts continue to run in `test_http_context.py`. See
[scope and remaining integration](python-workers.md).

`test_worker_workspace.py` covers source-launcher options, early frozen/invalid
configuration rejection, recovery omission, project-switch ownership and reviewed
module startup while imported PLC acquisition stays held. Real SQL/HTTP backup
round trips preserve version-2 worker bytes without executing imports; production
browser helpers accept both the ZIP and worker review artifact. Corruption,
version mismatch, collisions, link refusal and staged publication failure retain
the no-replace contract. Version-1 backup and default launcher behavior retain
their existing regression checks. This does not qualify frozen workers or the
managed-package launcher.

`test_script_recovery.py` checks canonical status models and production browser
recovery payloads through real SQL/security/HTTP routes and spawned children.
It covers permission/project/revision/attempt guards, backoff/budget, journal
failure, concurrent recovery, source/catalog changes and stale completion, with
startup/action counters proving that recovery does not replay a callback.
`test_script_host.py` additionally checks source-digest rejection before execution
and verified-byte compilation despite a stale `.pyc`. The functional recovery
fixture uses a 15-second startup allowance; production defaults and dedicated
deadline/hang tests remain unchanged.

Headless `python-worker.spec.mjs` cases use injected status/recovery replies for
malformed-data retention, protected request serialization, persistent uncertain
receipts, explicit subsequent attempts, late-read suppression and denial clearing.
They are UI evidence, distinct from the real-process backend checks; neither
qualifies frozen startup, OS/domain identity or controller behavior.

## Delivered query contracts

Command buttons and the transaction console now use `command-api.mjs`. Existing
latest-status query ordering, console defaults, pagination filters and download
URLs are preserved. Tests use actual generated requests and the real registrar;
invalid limits, cursors, state values, names and transaction IDs must fail before
service calls. The query tests include string-form signed-64-bit limits without
converting them through a JavaScript Number.

The project image picker now uses `image-api.mjs`. Query contracts preserve the
unfiltered URL, before/search ordering, Unicode search and server defaults, and
exercise explicit page limits. Real SQLite listing pages pass the production
browser validator. Missing/malformed/unsafe cursors, empty pages with a cursor,
duplicate IDs and malformed image entries are rejected. Browser regressions cover
forward/back paging, retaining the prior page on malformed replies, retry recovery
and clearing rows on access denial. Closing/new requests retain the sequence guard.

This does not make large numeric JSON response IDs lossless. Existing command
status validators require safe JavaScript integers. A broader wire-format change
for IDs needs a separate compatibility decision; do not silently round an ID or
coerce it just to satisfy a test. Image paging similarly rejects unsafe numeric
response cursors rather than rounding them into a different query.

Historian/trend query paths now come from `history-api.mjs` and `trend-api.mjs`.
Contracts preserve live versus fixed end times, epoch zero, fractional seconds,
context flags and CSV links without context parameters. Tests bind recorded-tag
prefix/cursors, enforce window/tag/count limits, preserve complete-export project
fences, check CSV quoting/headers and verify release of the complete-export slot.
The bounded History-panel CSV path retains its response project-header check;
complete exports retain their query project-instance fence.

Recorded-tag search pages are checked before entering React state. Real SQLite
pages pass the validator; missing items, invalid dates/cursors and duplicate tags
are rejected while readable prior choices remain usable with an error. Browser
checks require the editor to survive malformed success replies and recover.

Command response contracts now compare actual SQL-backed detail, export, filtered
and cursor pages, including restart reconciliation, with production validators.
Positive signed-DINT sequences, descending unique IDs, the 200-row bound and
last-row cursors are enforced. Malformed replies retain evidence with warnings;
buttons remain blocked and older-page navigation is disabled until recovery.
No strict HTTP response filtering or controller dispatch was added.

History/capture response validators are exported from `history-api.mjs` and
`trend-api.mjs`, shared by the production React controls and contract tests.
History must be chronological within each tag; equal epochs and interleaved tags
remain valid. Duplicate capture IDs and retained counts exceeding capacity are
rejected. Browser regressions retain readable traces/status through these faults
and restore normal controls after valid replies. Existing quality-gap handling,
nullable fields and source-time metadata are preserved.

Activity pages now validate positive safe IDs, descending unique rows, unique
operation IDs, the 1,000-row bound and last-row cursors. Diagnostics checks unique
tag names and coherent offset/count/cursor/truncation metadata, including empty
pages beyond the current result set. Nullable scan ages remain valid; objects
are rejected before numeric formatting. Browser regressions retain prior data,
disable forward paging, clear data on denial and recover on valid replies.

Activity/diagnostics list reads and export links now share focused API helpers.
Generated requests preserve existing filter order, local-date-to-ISO conversion,
string-form cursor precision and export scopes (without list paging parameters).
Contract tests bind those requests through the real registrar, verify explicit
limits and defaults, reject invalid bounds before reads, and require permission
checks before list/export service calls. Download formats remain unchanged.

The command/activity/diagnostics views now have focused modules. The app imports
them directly, with compatible component exports retained in `operations.jsx`.
View bodies and hook logic are preserved; existing browser regressions exercise
command feedback, stale actions, retained pages, access denial and recovery.
No saved-project schema, HTTP response shape or permission model changed.

Identity-session validation is now shared through `security-session.mjs` by
background polling, explicit login refresh and contract tests. The validated
read helper retains API timeouts and HTTP error status. The guard retains its
previous rules and returns the original object; contract tests reject malformed
identity/group/permission structures without coercion or mutation. Real service
responses exercise local and mock-Windows lifecycles without OS account changes.

Selected-recipe validation and its polling path now live in `recipe-selection.mjs`.
The app retains its prior failure/clear behavior, with guard rules unchanged. Real
SQL contracts preserve loaded copies across later approval, revision edits and
withdrawal, then validate clear/reopen results. Typed boundary fixtures include
zero/false values, Unicode text and exact integer limits; malformed shapes are
rejected without mutation. These fixtures use a stubbed local publication callback
and do not execute a PLC recipe transfer.

The live alarm snapshot guard and polling path are shared through `alarm-api.mjs`.
Guard rules remain unchanged, including fallback annunciation/count fields for
legacy snapshots. Real monitor responses preserve outstanding conditions while
shelving alters annunciation, bad quality does not invent a return, acknowledgement
does not clear the condition, and project retirement remains explicit. The contract
rejects malformed consumed shapes without mutation; detailed history/query payloads
remain a separate contract.

Applied-project snapshot validation and polling URL are shared through
`project-api.mjs`. Guard rules remain unchanged and use the canonical control-kind
map. The shared palette fixture supplies every control family for real saved/
applied-response checks. Draft-only changes leave the live response intact;
freeform/flow layouts, scoped screens, faceplates, containers, groups and locked
background metadata survive apply. Consumed malformed shapes are rejected without
mutation, preserving legacy defaults. Runtime bindings/assets stay separate checks.

Tag-status validation/default normalization and both polling URLs are shared
through `runtime-api.mjs`. Existing rules preserve legacy normal-response defaults
and require explicit connection/hold metadata for status-only replies. Per-tag
null/stale/bad samples do not invalidate an otherwise readable payload; malformed
top-level collections do. Contracts preserve zero/false/text/structured values
without mutation, with cache-only reads and lightweight diagnostic polling.
This completes extraction of the five live app snapshot validation boundaries.

Alarm-console query construction now shares `alarm-api.mjs` helpers and filter
lists. Contracts bind generated URLs through SQL-backed routes, preserving empty
filters, UTC dates, signed-64-bit string cursors, history state/export scope and
notes URL ordering. Invalid HTTP bounds fail before query/cache calls; domain
filter/date errors and missing IDs retain their existing status codes. CSV export
retains quoting, formula escaping, full matching scope and truncation headers.
Console polling, generation guards and read-error retention are unchanged.

Detailed alarm response validators now live in `alarm-responses.mjs`, with the
message helper re-exported from the existing read hook for compatibility. Real
query-service payloads validate across cursor pages, shelved/acknowledged alarms,
notes, cached/unavailable triggers and legacy null event attribution. Pages must
be strictly descending with unique safe IDs and last-row cursors, bounded at
200 occurrences/events or 100 notes. Malformed paging retains prior readable
results with warnings and disables older navigation; valid replies recover.
Row/detail nullable-field rules remain unchanged, without strict HTTP filtering.

Alarm note/shelve/restore helpers now share `alarm-api.mjs`. Contracts bind actual
browser POST paths and payloads through secured SQL-backed routes, preserving
Unicode/comments, numeric duration conversion and server-owned attribution.
Strict-model/path failures precede journal creation; anonymous/limited-user
denials and stale restore conflicts precede mutation dispatch. Receipts, pending
audit status and HTTP errors propagate without automatic replay. Tests use
synthetic sources and never acquire or write PLC data.

Shelving-list URL construction now shares `alarm-api.mjs`, preserving existing
query encoding/order. The response guard in `alarm-responses.mjs` requires at
most 200 ascending unique IDs and a cursor matching the final row. Existing
row/message/date rules and legacy fields remain compatible. Real SQL-backed
contracts cover defaults, bounds, encoded cursors and restoration. The API cursor
and restore path limits now match the 100-character project alarm IDs, fixing
paging/restoration for valid IDs above 60 characters. Browser regressions retain
the last readable page and disable restore/next-page actions on incoherent replies,
discard inaccessible data and recover when valid replies return.

Recipe create/revise/transition/select helpers and numeric content normalization
now share `recipe-api.mjs`. Actual browser payloads retain numeric/limit conversion,
blank-numeric errors before fetch, zero/false/text values, explicit null clear
fields and exact version guards. Strict models and SQL-backed routes exercise
all review actions, same-user approval, independent test/production loaded copies,
server-attributed audit records, stale conflicts and denied operations. Invalid
models fail before service calls. Mock identity/publication hooks keep these
contracts offline; existing browser/domain workflows cover local authentication.
HTTP errors and optional audit receipts propagate without automatic replay;
recipe-audit behavior is unchanged.

Recipe policy saves and image uploads now use shared request helpers. Contract
fixtures verify strict policy defaults/versions, Boolean permit values, Unicode
query-reason encoding, raw File bytes/MIME types, API timeout wiring and normalized
PNG/JPEG retrieval. Invalid models fail before service calls; role/gate checks,
HTTP upload bounds and malformed images preserve existing statuses. Synthetic
receipt/error propagation does not change recipe-audit behavior. Identity and
permit reads are stubbed; no live acquisition occurs. Browser tests cover stale
policy feedback, refresh recovery and the existing image-backed recipe workflow.

Recipe authentication helpers and the local session component now have focused
modules. Real authentication/security contracts preserve read/login/logout paths,
exact credential strings, strict Login/Empty models, cookie rotation/expiry and
origin checks. Once HMI security is configured, recipe-local cookies cannot grant
access; current HMI group permissions determine recipe roles. Contract fixtures
exercise local security with a mocked Windows adapter and no driver acquisition.
Browser checks cover bad credentials, retained identity on failed logout, cleared
password after successful sign-out, and HMI sign-in/out delegation. Component
state/callback ordering and existing server response behavior are unchanged.

Recipe transfer query/dispatch/export helpers now share `recipe-transfer-api.mjs`.
History identity excludes the verified target, while the status endpoint includes
it when selected. Tests bind actual browser requests through SQL-backed routes
using simulator-only staging and a forbidden transport factory. Contracts cover
empty/default/filter queries, Unicode encoding, signed-64-bit cursor strings,
query/model rejection before service calls, stale project/revision rejection
before staging, unauthenticated reads/dispatch, durable operation receipts and
JSON detail/export parity. Optional synthetic receipt/error propagation verifies
non-replay. Panel polling, selection/revision fences, permission checks and
retained history ownership remain unchanged.

Transfer record/page guards now share `recipe-transfer-responses.mjs` and reuse
the existing command-record validator. They validate consumed fields, matching
record/transaction IDs, safe integers, at most 100 descending unique rows and a
matching final-row cursor. Optional attribution/image metadata, null errors/results
and empty events remain compatible; unused parameter/envelope fields are not
newly constrained. SQL fixtures cover all eight modeled command states, verified
records outside the page, retained history after target rename/removal and cleared
verification when target signatures change. Invalid replies retain readable data
and disable dispatch/paging; 401/403 responses discard inaccessible data. Browser
faults cover malformed nested records and valid-reply recovery. Hash integrity
and actual PLC completion remain server/domain responsibilities.

Dispatch receipt validation now checks the requested target/revision, matching
transaction identity/state, envelope sequence and durable operation ID before
creating a confirmation link. Optional legacy headers and pending finalization
remain compatible; malformed replies preserve known operation hints and require
verification. The shared API reader preserves operation headers on invalid JSON
or receipt attachment failures. Transport/JSON failures and uncertain HTTP errors also receive
verification guidance. Any dispatch error refreshes status and clears stale
receipt links without sending another POST. Real simulator HTTP success, pending
audit finalization and commit-failure outcomes are tested; the browser corrupts
a real reply and confirms one request, no false acknowledgement, retained history
and subsequent valid receipt handling. Completion still requires PLC acknowledgement
and running-copy verification.

Recipe library validation and its read helper now share `recipe-library.mjs`.
The guard checks consumed revision/parameter/policy/gate/audit fields, safe
ordered identities and typed values. Optional historical attribution, description,
image and unit fields remain compatible. Independently selected-copy metadata and
raw permit samples are not used by this view guard; a bad permit disables its
gate without invalidating an otherwise readable library. SQL/HTTP tests cover
all six revision states, typed limits, audit differences and malformed shapes.
Failed refreshes retain readable library and unsaved content, block writes and
keep a manual recovery path. Initial failure offers retry. Browser regressions
confirm retained identity/draft fields, no recipe writes and valid-reply recovery.

Recipe session/sign-in/sign-out guards now share `recipe-auth.mjs`. Real local
authentication and SQL-backed HMI security replies pass across expiry, logout,
mock-Windows mappings and empty role grants. Legacy user fields, future string
roles and extra metadata remain compatible. Malformed replies do not replace
confirmed identity or imply successful logout. Session-read faults reuse the
workspace write gate; manual refresh reconciles the actual server session without
replaying auth requests. Confirmed identity updates clear stale form errors and
password state. Browser faults exercise real cookie-changing login/logout with
corrupted confirmations, malformed session reads and recovery without page errors.

Recipe readouts/value rendering and parameter editing now have focused component
modules. The workspace retains API, state and dirty-draft ownership. Public
picture/loaded/selected exports retain function identity through aliases; the
palette binds directly to the focused selected-recipe renderer. Saved schemas
and moved bodies are unchanged. Browser coverage includes add/remove parameter
rows, all four types, disabled nonnumeric limits, Unicode/leading-zero text and
typed values read back from the SQL-loaded copy, alongside image/approval/runtime
workflows.

Recipe authentication HTTP registration and shared recipe-user authorization now
have a focused module. Request-model ownership stays in the combined registrar
and is supplied explicitly so existing imports and qualified OpenAPI references
remain stable. A full before/after OpenAPI comparison is unchanged. Standalone
HTTPS tests verify cookies, same-origin checks, rate limits, legacy/HMI delegation
and the existing difference between anonymous legacy and idempotent HMI logout.
Fresh-process imports do not pull in recipe/transfer services or the server;
application service ownership remains unchanged. Existing model, session, recipe
and transfer regressions exercise the delegated authorization path.

Recipe image HTTP registration now has a focused module with the same service,
authorizer and error translator supplied by the combined registrar. Moved handler
bodies and complete OpenAPI output are unchanged. New adapter tests preserve
public read headers, raw byte/reason/identity forwarding, pre-dispatch role/MIME/
query rejection and exact 5 MiB acceptance versus overflow. A streamed overflow
reads only the first two chunks and never calls the service or consumes later
chunks. Focused import tests exclude Pillow and recipe/server services. Existing
SQL/domain and browser tests retain actual normalization, images and approvals.

Complete-backup contracts now exercise real SQL exports through the HTTP boundary
and production JavaScript binary helper. Tests compare bytes, ZIP integrity and
manifest checksums for successful exports; reject malformed headers, truncated or
unsupported ZIP structures, length/stream overflow, stale identity and permissions;
and preserve sanitized export failures. The browser helper validates bounded ZIP
structure only; full checksum/database checks remain with import. Headless browser
faults verify no download or replay on bad replies/denial, retained drafts and an
explicit successful retry with byte-for-byte saved output. All handled backup
responses are private/no-store, and final ZIP overhead is included in the size limit.

Backup-transfer ASGI checks now pause both headers and body while real SQL/ZIP
responses are ready. Reads, project switching and runtime shutdown finish before
the send resumes; downloaded bytes and project identity remain those prepared from
the source runtime. Other tests hold export preparation in a thread, proving queued
requests cannot close its source store early, and cover cancellation/disconnect
without replay plus detached error responses. Existing cancellation contracts
continue to own preparation cleanup. These are bounded offline event tests, not
network-throughput or server-process shutdown acceptance.

Import-upload contracts now cover bounded receive outside the runtime lock and
one active import slot. Real SQL/ZIP and event-gated HTTP tests prove reads/switches
continue during uploads, headerless and pinned uploads cannot cross a switch,
logout revokes admission before dispatch, and shutdown never accesses a closed
store. Denied/stale/busy requests do not read bodies; timeout, disconnect, overflow
and cancellation release the slot without dispatch or replay. Actual receive-error
HTTP replies feed production JS serializers and error handling. Browser faults
verify timeout/busy messages, retained names/files and explicit recovery. Existing
job cancellation tests retain lock ownership through import thread completion.

Create/open ingress now has real SQL/event-gated HTTP contracts for exact 4 KiB
Unicode requests, streaming overflow without later reads, malformed encoding/JSON
and excessive nesting, timeout/disconnect, four-request admission and cancellation
capacity recovery. Slow bodies allow reads and switches; captured identities and
permission rechecks prevent stale/headerless or signed-out requests from dispatching.
Shutdown during receipt rejects work before touching closed state; slow completed
acknowledgements allow runtime shutdown and preserve source identity. Actual error
replies feed production JS operation handling without retry. Browser faults retain
create fields on timeout/busy replies, require explicit retry, then exercise real
SQL create/open and successful field reset/navigation. A delayed initial-identity
test verifies no editable form appears before sign-in is confirmed; this closes a
race found by the ambiguous-acknowledgement browser test without weakening its
draft-retention assertions. Existing handoff/job
cancellation regressions retain thread, candidate and retirement ownership.

Project-library/inventory read-delivery contracts pause headers and bodies of real
SQL-backed responses while reads, switching and closure of both source/candidate
runtimes complete. Exact bytes, source identity, private headers and length remain
fixed, and actual replies pass canonical Pydantic and production JS guards. Send
cancellation/disconnect never repeats preparation or retires the runtime. A held
inventory scan with repeated cancellation keeps the lock until scanning finishes,
then permits a queued switch; denial and scan-error sends detach without exposing
private failure details. Existing query/paging/permission contracts are preserved.

Tag-delivery checks now run full/status-only snapshots through the real FastAPI
middleware and pause both headers/body while subscription renewal, reads, switching
and shutdown proceed. Exact bytes, mixed good/bad/pending/stale values, source
identity and private headers survive source closure; actual replies pass production
JS normalization. Held synchronous projection plus repeated cancellation drains
before a queued switch closes the runtime. Send cancellation/disconnect never
repeats projection. Query errors and injected projection failures preserve source
context and recover; fragmented finite ASGI framing retains duplicate headers and
rejects incomplete/unsupported responses. Existing real-cache tag contracts still
cover stale/recovery behavior and prohibit polling or leasing from GET.

Applied-screen delivery checks stage real SQL/FastAPI responses and pause headers
and bodies while saving/applying a newer local-only revision, switching projects
and closing both runtimes. Exact old bytes, revision/layout and body/header identity
remain paired and pass canonical Project validation plus the production frontend
guard. Existing revision and project-instance fences reject stale dispatch without
calling actions/apply. Repeated cancellation drains a held synchronous store snapshot
before a queued switch; send cancellation/disconnect never repeats projection or
retires an active runtime. Store failures are sanitized/recoverable and stopped
workspaces reject projection before accessing a closed store. Existing applied-
project palette/layout and legacy/malformed response contracts remain in the run.

Alarm-delivery contracts pause real SQL/FastAPI headers and bodies while an
acknowledgement completes, records its operation ID/comment and succeeded journal
status, then switches projects and closes both runtimes. Prepared bytes retain
old unacknowledged counts, bad quality, occurrence IDs, sampled metadata and
localized recovery steps; actual frames pass production JS guards. A second
project deliberately reuses an occurrence ID: the old source header rejects its
acknowledgement before monitor or journal dispatch. Held monitor projection drains
through repeated cancellation before source closure. Send cancellation/disconnect
never dispatches acknowledgements or journal operations; read failures are private,
sanitized and recoverable, with no closed-monitor reads after shutdown. Existing
alarm lifecycle, acknowledgement, shelf, recovery and legacy contracts remain.

Browser project-identity contracts now feed real same/replacement-app HTTP replies
through the production opt-in runtime reader. Matching reads pass; missing,
malformed and foreign identities cannot return data. Applied-project change replies
require coherent body/header identities, never repin the API and preserve stale-
write rejection without replay. Uninitialized/invalid guarded modes never dispatch;
internal read options do not leak into fetch and HTTP errors retain their status.
Headless cases cover foreign/missing values, alarm messages and user identity,
matching recovery, a real switch/reload with a freshly pinned replacement, editor
connection metadata/draft retention, and rejecting a foreign initial catalogue.
Existing same-project response fixtures retain explicit context headers so payload
shape fault/recovery coverage continues to reach the original validators.

Alarm-console source contracts cover actual occurrence, event-history, detail,
notes and shelving HTTP responses from two offline apps that reuse an occurrence
ID. Matching replies pass; foreign/missing sources cannot return data, matching
reads recover, and stale acknowledgement stays rejected without dispatch or source
sampling. A headless console case retains recovery steps, recorded notes, shelves,
filters and typed drafts through foreign/missing sources; blocks dependent actions;
keeps acknowledgement available during a history-only fault; clears denied data;
and dispatches one acknowledgement only after an explicit operator action. Existing
workflow coverage still exercises malformed bodies/cursors, isolated notes/history
outages, shelving, permission denial and restoration with realistic source headers.

Command source contracts feed real history/detail/latest HTTP responses from two
offline apps through the production guarded reader and latest-command helper.
Both projects reuse a transaction ID; foreign completed records and missing source
headers are rejected while matching uncertain records recover. Stale activation
remains rejected before journaling/writes, without automatic replay. A headless
scenario checks retained history/detail/link/filter state, unavailable runtime
buttons, permission clearing and real local completion during a foreign-source
outage. Only matching status unlocks the button and exactly one explicit request
sequence is sent. The fixture uses a separate local UDT channel so existing command
sequence/persistence coverage remains independent.

Activity/diagnostics source contracts feed actual paged HTTP responses from two
offline apps through the production API helpers. Overlapping journal IDs cannot
admit another project's records; foreign/missing success identities are rejected
and matching replies recover with original filters, cursors, offsets and project
headers. Reads do not append activity or contact PLC transport. Headless cases
verify retained journal/quality/worker data and unapplied filters, unavailable
paging, denied-data clearing, no previous-page substitution and successful retry
of failed older reads. Foreign fixtures intentionally bypass the same-project
header helper. Existing payload/cursor and protected export regressions remain.

Trend source contracts feed SQL historian/capture histories and recording listings
from two offline apps through the production read helpers. Reused capture IDs and
different sample values cannot admit foreign data; missing sources are rejected
and matching replies recover. Reads do not resample drivers, journal actions or
dispatch recording commands, and stale delete requests are rejected before recorder
access. Headless coverage retains traces/metadata through source failures, keeps
recording controls independent of history faults, hides old traces after a query
change, clears denied data and blocks an open delete confirmation during status
loss. Exactly one explicit Start, Stop and Delete is observed. Existing sparse
history, cursor, precision, Boolean lane and capture workflow regressions remain.

Recipe library/session source contracts feed real SQL-backed revisions/audit/policy
and identity HTTP replies through the production guarded helpers. Two offline
projects reuse recipe/revision IDs with different titles; missing/foreign sources
are rejected and matching data recovers without repinning. Stale revision writes
are rejected before service dispatch and leave recipe/audit state unchanged. A
headless case rejects a foreign initial library, then preserves an older selected
revision, unsaved title/description/reason, original audit and confirmed identity
through independent foreign/missing library and session replies. Failed/denied
refreshes block saves and retain the draft; matching refresh recovers without any
recipe write. Existing lifecycle, policy, identity and loaded-copy coverage remains.

Recipe-transfer source contracts feed real SQL-backed listings, filtered pages and
JSON details from two offline apps through the guarded production helper. Reused
transaction IDs and different captured titles cannot admit foreign evidence;
missing headers are rejected and matching replies recover. Stale dispatch is
rejected before transfer/journal access, preserving durable records. Completed
states are seeded offline evidence, not controller acceptance. The browser workflow
injects foreign completed records while a real simulated transfer is pending:
history, target, verified record, unapplied filter and confirmed receipt links stay
with their source; dispatch/forward paging stay blocked and no new dispatch occurs.
Matching reads recover but still respect unresolved status. Existing permission,
receipt uncertainty, remapped-target, history/export and PLC-copy checks remain.

Image/tag browser source contracts feed actual SQL image metadata and recorded-tag
pages from two offline apps through the production helpers. Matching image IDs
and tag names cannot admit foreign metadata; missing sources are rejected and
matching replies recover with the original project header/query instance, search
and cursor. Stale recorded-tag queries are rejected before historian scans. These
fixtures cover metadata, not image decoding or acquisition. Browser cases verify
retained image pages through foreign/missing replies, cursor retry/recovery and
permission clearing, plus retained explicit recorded-tag selection without foreign
choices. Existing asset selection/reuse and recorded-tag export checks remain.

Project-history source contracts feed real revision/history, comparison, recovery
list/detail and project HTTP responses from two offline apps through the focused
read helper. Reused revision/recovery IDs cannot admit foreign data; missing sources
are rejected, matching reads recover without repinning, and stale staging is
rejected before store dispatch without changing the draft. A headless case rejects
independent history/list/identity source failures while retaining browser copies,
server recovery rows and restore reason, blocks staging, recovers matching reads,
and rejects foreign recovery details without opening a merge candidate. No stage,
merge or preserve operation is replayed. Existing rollback, local conflict recovery,
merge/import and active-project preservation workflows remain.

Engineering source contracts pass actual cached connection-status/tag-browse
responses from two offline apps through the focused API helpers. Matching replies
pass; foreign/missing sources cannot return metadata, and matching reads recover
without repinning. An old-header GET still carries the current source identity and
is rejected by the browser; not-found browse remains an HTTP error. Cache owners
are constructed with a blocked transport
factory and no polling/lifespan, proving these reads do not connect to a PLC. The
browser regression preserves the delayed-response connection switch case, then
checks source failures/recovery without losing selected tags/STRING metadata and
rejects foreign diagnostic text. Request counts equal explicit button clicks.

Security-admin source contracts feed real authenticated SQL/HTTP snapshots from
two offline apps through the guarded, validating helper. Overlapping versions
and different groups/Windows assignments cannot admit foreign data; missing
headers are rejected, matching reads recover, denied HTTP status is preserved,
and stale PUT is rejected before security change dispatch. Consumed-shape cases
cover malformed permissions, groups, users, bindings, audit details, booleans and
unsafe versions while preserving nullable historical actors. The browser checks
foreign initial load, independent source/shape failures, retained account/group/
reason drafts, disabled saves, denial clearing and explicit retry with zero PUTs.
Existing group enforcement, login and session-recovery workflows remain.

Publication-status GETs also use the guarded reader. Real offline HTTP replies
exercise matching, foreign and missing identity with no lease mutation requests.
The browser injects source failures after an uncertain renewal, verifies retained
identity feedback and disabled actions, then confirms matching recovery does not
restart renewal. Existing explicit claim/release behavior remains covered.

Workspace library and artifact reads now check project identity before existing
shape/pagination validators. Real offline workspaces with overlapping current and
artifact names exercise foreign/missing headers, matching recovery, malformed
shapes, denial and stale-create rejection before dispatch. Browser checks retain
typed IDs/titles and selected ZIP files, block operations/pagination after source
failure, and recover explicitly without mutation replay. Initial failures never
install foreign metadata. Existing create/open/import/export workflows remain.

The current production JSON read source pass is complete. Startup bootstrap,
the test-only legacy session reader and separate ZIP/CSV downloads are classified
in [architecture](architecture.md#module-boundaries-and-compatibility-checks).

History CSV source/admission contracts now cover generated links and fetched
exports. Two offline SQL-backed applications reuse the same tag/capture ID yet
cannot serve a stale pinned download: rejection precedes history query, complete
staging or capture export. Production JavaScript rejects missing/foreign source,
non-CSV/non-attachment responses and denied HTTP status; rejected bodies are
cancelled, matching reads recover, and request counts prove no automatic retry.
Missing pins/conflicting URL IDs fail before dispatch. Browser checks preserve
selections, prevent rejected downloads and retain truncation feedback; existing
numeric/text CSV cells, exact bounds, complete-export ownership and capture
restore regressions remain covered. OpenAPI changes only add optional source
queries to bounded-history and saved-capture CSV routes.

The remaining current operator navigation exports now use a shared pinned URL
helper. Two offline SQL projects reuse command/transfer IDs; stale activity/alarm
CSV, diagnostics JSON and command/transfer JSON links return 409 before data reads
or record lookup. Matching links and existing unscoped calls download normally.
Permission denial is preserved before source checking on protected routes. Pure
builder tests cover encoding, missing/conflicting pins and external-path rejection
without export requests. Browser tests check stale-link rejection followed by the
existing successful downloads. Only five optional OpenAPI source parameters are
added; payloads, CSV formatting and attachment names remain unchanged. History CSV
continues through the shared URL helper. Canvas/recipe media were classified by
their content-hash IDs; cache/access behavior is unchanged.

Fixed Windows candidate qualification now combines archive/extraction/source
admission, a packaged-process drill and six selected maintained headless browser
workflows. The candidate bytes remained fixed across two harness-only corrections.
Reports retain package and reference-backup hashes; restored data and group-protected
editing are exercised on PLC-free copies. Focused selection is limited to reviewed
cases before package/library access. See the [candidate record](pilot-acceptance.md#fixed-offline-candidate-record)
for evidence scope and remaining acceptance gates.

The fixed candidate now also passes the managed install/selection/rollback and
three real console-stop/reopen cases. Original process handles, verified console
membership and owned-job accounting constrain signals/cleanup. The forced-stop
reopen checks the exact applied title/revision before another edit, plus SQLite
integrity. Fifteen package-manager unit tests remain green. This is build-PC
signal/deadline qualification; older binaries were self-checked without opening
newer project data. See the [managed record](pilot-acceptance.md#managed-candidate-record).

The fixed candidate watchdog-success drill observes an actual unexpected exit,
pinned-release recovery despite a selection change, acquisition hold across
project switches, omitted handlers and retained uncertain-command ownership.
Fresh local protocol state after explicit hold release shows no repeated request;
a subsequent request is rejected. Seventeen selected tests and three native stop
regressions pass with the shared console/HTTP helpers. Hardware writes remain
outside this PLC-free check. See the [watchdog record](pilot-acceptance.md#watchdog-candidate-record).

The same candidate also passes bounded retry-budget exhaustion (manager exit 74,
one retry and exactly two server starts) and altered installed README refusal
(exit 1, one server start and unchanged pending command). Both owned jobs empty
and SQLite integrity passes. Seventeen selected tests pass; canonical package and
application source are unchanged. Job totals are observational evidence rather
than an assumed runtime count. See the [failure record](pilot-acceptance.md#watchdog-failure-record).

## Next bounded work

### Portable control packages

Actual browser serializers produce strict export/import requests. Typed preview
responses have Python/browser identity, revision, count and readiness checks.
Real HTTP/SQL tests cover relative grouped/container placement, fresh IDs,
locked decorations, secondary screens, nested UDT roots/members, selected
translations, exact image bytes and explicit group/tag mapping. Unrelated UDT
metadata, source image names and unused translations are excluded. Invalid
types/versions/dependencies, stale requests, denied access, image corruption/budget
and a forced SQL failure preserve draft/live state; inserted image rows roll back
with the failed draft write. A headless download/preview/stage workflow proves
that active state remains unchanged. Controller proof remains separate.

The [recorded Windows candidate](control-packages.md#windows-qualification) now
also passes export/mapping/staging/restart/rejection in folder and standalone
formats. These native API cases preserve applied snapshots, local values and
acquisition hold, reject malformed/stale packages and roll image rows back after
a forced SQL failure. All eight runtimes exit zero, both owned jobs empty and
six fixture databases pass integrity checks. Manifest/archive, independent
standalone notices and the generic package baseline pass. Source browser results
remain separate from native API/assets evidence.

### Worker command proposals

Source HTTP/SQL/spawn checks exercise a distinct typed command reply with bounded,
pinned declarations. Ordinary JSON stays inert. The parent reuses the existing
command service, retaining command groups, permits, freshness, transaction/sequence
ownership and no replay. Tests cover Apply/logout/disabled state during computation,
worker crash, undeclared/missing commands, second journal failure before physical
write and ambiguous write/restart exclusion. A synthetic endpoint attempting an
undeclared typed reply is also refused by the host. Command/status descriptors and
transaction receipts pass production browser helpers; Python-button replies use
the same transaction validation as normal command buttons. No frozen-command or
controller proof is inferred from local UDT and injected-fault evidence.

### Declared worker tag snapshots

Source HTTP/SQL/spawn checks cover declared local scalar/UDT values, alias
filtering, unknown and injected unusable samples, request-time isolation,
permission denial, rejected oversized input and Apply during computation.
Recovery rejects changed read declarations with unchanged action names. Actual
browser validators and `WorkerStatus` agree on valid/invalid bounded declarations.
Existing callbacks retain their payloads, and nested host status metadata cannot
mutate the accepted catalog. The source HMI example exercises a quality-aware
cached tank action. No direct reads, writes or scan demand are added; snapshots
do not establish frozen/hardware acceptance for this extension.

### Packaged computation-worker boundary

The combined snapshot/command candidate from `9c21dc4` additionally passes four
actual frozen cases: folder/standalone execution and each format as a managed
launcher. Each passes self-check/preflight, typed cached UDT/unknown-tag input,
inert JSON, parent command submission, callback crash and explicit recovery.
Both managed retries preserve the original command as uncertain without another
sequence/write, hold acquisition and suppress Python initialization. Workers exit
after parent loss; all jobs end empty. ZIP/file identity, standalone notices and
the existing package baseline pass. See the
[combined record](python-workers.md#combined-snapshots-and-commands); this is
build-PC offline software evidence, distinct from the earlier candidate below.

The [recorded worker candidate](python-workers.md#windows-candidate-qualification)
passes actual frozen ZIP/standalone crash, explicit recovery, authenticated context,
no replay and empty-job shutdown checks. Managed installation additionally proves
worker exit on parent loss and a held watchdog retry without Python initialization.
Twenty-nine focused unit tests cover spec generation, manifest capabilities,
managed forwarding/recovery omission and launcher/workspace behavior. The existing
packaged-process baseline and both executable self-check/preflight checks pass.
Standalone notices are inspected separately from ZIP identity. No tag/write RPC,
public release replacement, PLC, target-station or soak acceptance is inferred.

The [offline handoff](offline-handoff.md) now consolidates launch/import steps,
qualified behavior and deferred gates. Manual target-station observations remain
distinct from the recorded headless/API evidence.

1. Prioritize reproducible rehearsal failures and concrete schema/ownership gaps;
   review nullable/history data before adding stricter response filtering.

Recipe authentication, images, transfers and library HTTP separation is delivered.
Project-instance and operation receipt context now has a shared implementation
and real HTTP-to-JavaScript coverage.

Keep further refactoring tied to a boundary or contract gap in this list rather
than file size alone. See [extending controls](extending-controls.md) for the
contributor workflow and [architecture](architecture.md) for retained lock,
transaction, transport and quality ownership.

`test_recipe_review_contract.py` drives actual stateless revision-action callbacks
through 2,240 role/status/gate combinations, using revisions from real SQL/HTTP
create/review/revise flows. It renders actual audit records with Unicode, zero,
false and null changes, checks empty history and request immutability, and
excludes workspace/API/transfer owners from the presentation dependency graph.
Browser recipe security delegation, library-failure recovery and image/same-user
approval/independent-copy workflows cover the integrated workspace.
