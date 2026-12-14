# OpenHMI development plan

## Product direction

Build and change industrial HMI applications live through a visual designer.
Simple applications require no code or web development skills; trusted Python
customization remains available. Use the supplied high-performance HMI guidance
and FactoryTalk View ME visual references. Puck supplies editor infrastructure.
FUXA is a feature reference only. AdvancedHMI compatibility is not a requirement.

ControlLogix/CompactLogix communication uses pycomm3 with shared, screen-rate
polling. Reusable faceplates bind to UDT contracts; specific equipment designs
will be chosen with the owner. The PLC owns machine interlocks, its running
recipe copy and run/reject/inhibit decisions. Recipe self-approval is allowed
and the actual approving user is recorded. Unapproved recipes remain usable
for testing with production status false.

The integrated Python IDE and deliberate Python hot reload are deferred.

## Milestone overview

| Milestone | Status | Outcome / exit gate | Tracking |
| --- | --- | --- | --- |
| M0 — Verified software baseline | Complete software checkpoint | Existing visual/runtime/project foundations verified at `8a2deb5`: 34 Python tests, 9 browser tests and package checks. No hardware/domain acceptance implied. | [M0](https://github.com/votecoffee/OpenHMI/milestone/1) |
| M1 — Operational traceability and diagnostics | Complete software checkpoint | Durable journal and readable diagnostics delivered; 44 Python tests and 10 browser tests passed. Hardware/domain acceptance remains separate. | [M1](https://github.com/votecoffee/OpenHMI/milestone/2), [#5](https://github.com/votecoffee/OpenHMI/issues/5), [#6](https://github.com/votecoffee/OpenHMI/issues/6) |
| M2 — ControlLogix driver readiness and bench acceptance | Offline baseline delivered; bench validation next | Grouped polling, route isolation and quality propagation are available. Measure supported tag types, scan/load and reconnect on an identified read-only bench. | [M2](https://github.com/votecoffee/OpenHMI/milestone/3), [#12](https://github.com/votecoffee/OpenHMI/issues/12), [#3](https://github.com/votecoffee/OpenHMI/issues/3) |
| M3 — PLC transactions and recipe deployment | Offline software delivered; hardware acceptance open | Guarded command handshakes, versioned recipe staging and PLC copy verification, durable lifecycle/history and evidence exports are available. Validate the named PLC contracts after M2. | [M3](https://github.com/votecoffee/OpenHMI/milestone/4), [#7](https://github.com/votecoffee/OpenHMI/issues/7), [#8](https://github.com/votecoffee/OpenHMI/issues/8) |
| M4 — Project revisions and recovery | Complete software checkpoint | Applied history, identity-aware diff/merge, staged rollback and browser/server recovery with validated migration/restore; 81 Python and 14 browser tests passed. | [M4](https://github.com/votecoffee/OpenHMI/milestone/5), [#1](https://github.com/votecoffee/OpenHMI/issues/1) |
| M5 — Operator workflows and equipment library | Operator baseline delivered; quality, camera and equipment acceptance open | Alarm review/recovery, trends, chart controls, localization, touch entry and generic UDT faceplates are available. Per-route and per-binding quality and the PLC-bound browser/camera control are available. Select equipment faceplates and review workflows on the target display. | [M5](https://github.com/votecoffee/OpenHMI/milestone/6), [#13](https://github.com/votecoffee/OpenHMI/issues/13), [#14](https://github.com/votecoffee/OpenHMI/issues/14), [#4](https://github.com/votecoffee/OpenHMI/issues/4) |
| M6 — Packaged pilot release | Portable Windows preview delivered; resilience and pilot acceptance open | Complete fault isolation and recovery checks, clean installation, identity and target-station acceptance. Endurance testing is deferred. | [M6](https://github.com/votecoffee/OpenHMI/milestone/7), [#15](https://github.com/votecoffee/OpenHMI/issues/15), [#9](https://github.com/votecoffee/OpenHMI/issues/9), [#10](https://github.com/votecoffee/OpenHMI/issues/10), [#11](https://github.com/votecoffee/OpenHMI/issues/11) |
| M7 — Python IDE and deliberate reload | Deferred by owner | Integrated Python editing, event templates, autocomplete, diagnostics and a defined reload lifecycle. | [M7](https://github.com/votecoffee/OpenHMI/milestone/8), [#2](https://github.com/votecoffee/OpenHMI/issues/2) |

M0 is a source/test checkpoint, not a production release. GitHub issues are the
task/status record; this document defines scope, sequencing and acceptance gates.
Milestone numbers are sequence labels, not promised release dates.

## Planned extensions from the OpenWebHMI review

The contributor/review workflow is delivered; the remaining items are planned,
not new acceptance conditions for the published alpha. GitHub issues hold the
detailed scope and exit criteria. Worker isolation, portable controls and the
reviewed versioned control-extension foundation are delivered. Use the shared contracts for later
extensions; deliver new controls individually rather than as one palette rewrite.

| Order | Planned increment | Exit gate | Tracking |
| --- | --- | --- | --- |
| 1 (delivered) | Focused contributor skills and acceptance-based review | [Workflow and repository skills](contributor-workflow.md) cover authoring contracts, evidence, compatibility and both Windows release formats; preserve existing publishing authority and named staging. | [#16](https://github.com/votecoffee/OpenHMI/issues/16), M6 |
| 2 (delivered) | Supervised Python customization workers | [JSON computation host](python-workers.md) has audited/fenced actions, reviewed backup restore, Diagnostics recovery, declared cached tag inputs and parent-owned command proposals. The recorded Windows ZIP/standalone and both managed-launch cases pass combined qualification. Process isolation is not a sandbox. | [#17](https://github.com/votecoffee/OpenHMI/issues/17), M6 |
| 3 (delivered) | Portable control/group/UDT faceplate packages | [Data-only fragments](control-packages.md) provide dependency review, fresh identities and atomic draft/image staging. Source/browser and recorded Windows ZIP/standalone checks cover typed UDT/group/connection mapping, images/translations, restart persistence and atomic rejection. No Apply or PLC writes on import. | [#18](https://github.com/votecoffee/OpenHMI/issues/18), M5 |
| 4 (delivered) | Versioned control-extension contract | Numeric Stepper and LED Display use reviewed descriptors, strict schemas, public factories, version requirements, legacy migration and Python/JavaScript conformance. Incompatible controls fail locally; opening/import never installs code. | [#19](https://github.com/votecoffee/OpenHMI/issues/19), M5 |
| 5 (delivered) | Git-friendly source export and offline authoring CLI | Deterministic text round trips preserve IDs/assets and unrelated Python; validation and conflict handling retain the last valid project. Existing SQLite, history and explicit Apply remain authoritative. | [#20](https://github.com/votecoffee/OpenHMI/issues/20), later backlog |
| 6 (delivered) | Project theme profiles | Versioned designer/runtime themes retain dense layouts, localization, touch use and high-performance alarm/quality/security semantics with non-color cues. | [#21](https://github.com/votecoffee/OpenHMI/issues/21), M5 |
| 7 (delivered) | Data grid, tab containers and guided workflows | Bounded typed data, stable panel/step identity, hidden-panel demand and protected actions pass shared contracts. Choose the dataset contract first. | [#22](https://github.com/votecoffee/OpenHMI/issues/22), M5 |
| Alongside driver work | Explicit workload/capacity profiles | Short offline profiles separate configured/scanned tags, value changes, viewer overlap, deliveries and history; report latency, quality and resource budgets without claiming PLC throughput. | [#12](https://github.com/votecoffee/OpenHMI/issues/12), M2 |

The pilot remains offline. No soak is scheduled. Hardware/station acceptance
remains separate, and M7's integrated IDE/hot reload stays deferred. Keep Python,
pycomm3, the visual no-code workflow, current schema compatibility tests and the
PLC's ownership of machine decisions. These additions do not require a runtime
rewrite or adoption of another repository's agent instructions.

Design reference and credit: [Sergio Gallegos / OpenWebHMI](https://github.com/sergiogallegos/OpenWebHMI),
reviewed at revision [c6176c0](https://github.com/sergiogallegos/OpenWebHMI/tree/c6176c071ab0f769c5b9a446e861786363c6425e).
The issue records link the specific reviewed documents or source. As each item is
implemented, add feature-specific credit in the README Contributing section and
its implementation documentation, identifying the source/revision and whether
it supplied a design idea or adapted material. Review the applicable license
before reusing code or text, preserve required notices, and distinguish that
reuse from independently written OpenHMI implementation. Planning credit does
not imply that external code has been incorporated.

## M0 baseline already available

* Shared designer/runtime controls, autosaved drafts, explicit live apply and
  optimistic revision checks.
* Multiple screens/popups, per-screen update rates, conditional visibility/
  enablement/color, no-code tag/navigation actions and UDT faceplate definitions.
* pycomm3 adapter, tag browsing/aliases/scaling, grouped acquisition, quality,
  timestamps, reconnect handling and write readback.
* SQL alarms, recipes/reviews/images, history/trends and CSV export.
* Local/Windows identity integration into HMI groups, with server-side permissions.
* Project create/open and checksummed complete database backups; imported PLC
  connections are held and imported Python is never executed automatically.

## M1 deliverables and acceptance

The operator journal must identify the server-authenticated user/provider, the
active control/action/tag and the request's operation ID. Record last cached
before value/quality/time and requested values without recording credentials.
Persist an attempt before dispatch and record dispatch before side effects.
Distinguish denied/rejected requests, confirmed outcomes and uncertain outcomes.
A crash or lost acknowledgement must never cause automatic command replay.

Journal storage failure before dispatch prevents the command. Failure to finalize
the journal after an executed command must not imply that the command was not
executed. Keep the durable pending/uncertain record and expose the operation ID.
Provide permission-protected filtering, pagination and export, documented retention,
and backup/restore coverage. Existing recipe/security histories remain intact.

Diagnostics must show connection state/error, effective scan groups, counters,
hold/disabled status, and tag source/type/quality/acquisition age. Export is bounded
and contains no credentials. Counters remain labeled as pycomm3 calls/requested
addresses, not wire-packet measurements. Diagnostic viewing performs no PLC writes.

Exit evidence: unit/API tests for permissions, interlocks/limits, success,
readback/callback failure, journal I/O failure, restart and retention; browser
checks for protected journal/diagnostic workflows; complete backup restore check.

## M2 and M3 acceptance boundaries

The [runtime readiness roadmap](runtime-readiness-roadmap.md) defines the
driver hardening, supported tag matrix, and scan/load measurements. Run
isolated software faults and multi-controller benchmarks before recording
the live bench results.

M2 starts with an identified non-production PLC, route and read-only tags. Record
controller/firmware, pycomm3/runtime versions, representative tag/UDT/indexed-array
coverage and requested-versus-observed acquisition behavior. Check communication
loss/recovery and measured controller load before controlled writes. M1 provides
traceability for write tests. Do not choose a live machine or test tags implicitly.
Use the [read-only bench procedure and diagnostics comparison](plc-bench-acceptance.md)
to prepare and record the M2 evidence.

M3 [command software contracts](command-transactions.md) are implemented against
a deterministic simulator while bench access is pending. Designer contracts,
no-code bindings, persistent lifecycle records and restart/timeout handling are
available. [Recipe staging/transfer and running-copy verification](recipe-transfers.md)
are also delivered offline; hardware acceptance remains open. The
configurable contract defines request/sequence/acknowledgement/result/timeout and
reset ownership; the selected PLC implementation must be agreed at commissioning.
Keep requested, accepted and completed states distinct; handle lost acknowledgements
and restart without replay. Hardware completion requires
the corresponding M2 evidence and agreed test tags.

For recipes, stage parameters and associate revision/hash/production BOOL with one
transfer. Verify the resulting PLC copy and report partial/uncertain transfers.
Library editing, approval and withdrawal do not mutate the PLC's running copy.
The PLC retains authority over testing, rejection, inhibit and production behavior.

## M4–M6 delivery and acceptance

M4 [project recovery](project-recovery.md) delivers persisted applied revisions,
visible comparison and deliberate rollback into a new revision. Preserve current tag/driver ownership and retain stale-editor
protection. Add migration checks and restore drills without overwriting originals
or replaying commands. Screen rollback does not roll back PLC memory.

M5 adds [operator data quality and the PLC-bound camera control](runtime-readiness-roadmap.md#m5--operator-quality-and-camera-control).
The browser/camera control is available. When a camera is in pilot scope,
validate the approved camera on the operator station.

M5 delivers [alarm operator workflows](alarm-workflows.md) with filtered review,
first-user acknowledgement, guidance, notes, event export and timed shelving. It still selects
equipment faceplates with the owner, then validates normal/abnormal/
disconnected presentation, permissive/interlock explanations and alarm workflows.
Review font coverage, translation expansion, keyboard focus and touch targets on
the actual operator display. Generic UDT capability is already available; no
motor/valve/pump layout is preselected by this plan.

M6 supplies a [portable Windows preview](windows-package.md) with bundled Python,
dependencies/assets, library ownership locking, rotating logs and a bundled
administrator setup command. The [package manager](package-management.md) verifies archive/file hashes, installs
versions side by side and changes the active selection without changing project
data. Update/removal preserve externally stored projects.
The local software drill covers startup, forced restart and backup/restore with
Python/Node absent from PATH. Clean-machine and service lifecycle acceptance remain
open. Verify a clean supported Windows installation, process/service lifecycle,
project restore and preservation of data/security. Test actual local/Windows
credentials and intended group membership in the target environment. Automatic
browser SSO is optional future scope, not a pilot prerequisite.

The [resilience gate](runtime-readiness-roadmap.md#m6--resilience-and-pilot-gate)
covers background worker isolation, bounded shutdown and restart, and focused
fault and recovery checks before the target-station trial. Revisit endurance
testing at a later maturity checkpoint.

The [pilot acceptance matrix](pilot-acceptance.md) covers operation, permissions, commands/recipes,
alarms/history, live engineering, language/display behavior and recovery. Record
results, limitations and owner acceptance. Passing software tests alone does not
close a bench, domain or pilot acceptance gate.

## Pilot execution order

The pilot should prove that an automation developer can build and change a
useful HMI live with drag-and-drop controls and no Python code for routine work.
Trusted Python remains available for custom behavior. The next checkpoint is
one repeatable operator workflow on a fixed Windows package and project backup.

1. **Prepare the candidate.** Record the source commit, Windows package hash
   and reference project backup hash. On a disposable copy, rehearse placing
   and binding controls, applying a change to an open viewer, restoring a
   backup and recovering from a focused runtime restart. The walkthrough
   should include an alarm with recovery steps, a trend and a protected edit.
2. **Run the M2 read-only bench.** Agree the controller, firmware, route,
   tag list and scan/load limits. Measure mixed screen rates and shared reads,
   one bad binding while healthy tags continue, and approved communication
   loss and recovery. Record source timestamps, controller load and the
   agreed limits. Use results to decide which driver changes are needed.
3. **Check the target station and PLC contracts.** Review the reference
   workflow with an operator on the intended display and accounts. Cover
   dense layout, touch entry, alarms, trends and language switching. On
   separately approved M3 test channels, verify command completion and
   recipe staging, production status and PLC-copy readback. Include the camera
   and selected equipment faceplates when they are part of the trial.
4. **Complete the M6 pilot.** Record the clean Windows install, approved
   identity mappings, backup/restore, restart, PLC recovery and unresolved
   operations in the pilot matrix. Close gates with recorded observations and
   owner sign-off.

Candidate packaging and local rehearsal can start while the owner identifies
the bench and target Windows station. Hardware fault drills and write tests
require an agreed boundary. Prioritize failed acceptance checks and
reproducible reliability defects until the pilot. Rank additional Diagnostics
features, equipment templates and driver tuning using pilot evidence. The
integrated Python IDE and endurance testing stay deferred.

No calendar dates, controller access or named human assignments are assumed.
Use small verified commits and frequent pushes to `main`; keep the README and
GitHub issues/milestones current. Run local checks proportionate to each change;
no automatically triggered GitHub Actions jobs are introduced.

## Incremental maintainability work

Keep this work alongside the offline pilot and palette effort. Refactoring does
not close hardware or operator acceptance gates.

1. Delivered the first display-family extraction, dedicated history router,
   separate pycomm3 transport, pure tag-value rules and timing statistics.
   Added automated Pydantic/browser palette and project-serialization contract
   tests to normal unittest discovery.
2. Delivered remaining renderer separation by family, including buttons,
   alarms, process graphics, motion images, screen composition and faceplates.
   `createConfig` now assembles imported renderers and uses a fresh shared
   palette-field factory. Input, image, process/chart, machine/action and readout
   definitions now have focused family factories with complete/unique coverage
   checks and stable designer order.
3. Delivered acquisition/subscription and operator write/action routers, with
   existing permission, revision, lock and journal behavior retained. Browser
   request helpers and UDT faceplate expansion now have compatibility checks.
   Project lifecycle and alarm acknowledgement routes are now extracted too,
   preserving project-instance guards, apply validation, lock order and durable
   activity ordering. Their browser helpers have payload compatibility checks.
   The engineering catalog now has its own router, and a shared validator
   factory serves draft/save/stage/merge/apply validation. Real catalog-to-picker
   integration tests cover tag-type filtering and rejected-draft preservation.
   Binding rules are now split into project-level, shared/edit, display/state
   and chart groups. The coordinator preserves project-first and per-control
   failure order, with API regression checks for rejected-draft preservation.
4. Delivered separate viewer-subscription/demand and sample-cache components,
   retaining the existing locks and live dictionary compatibility. Fake-PLC
   comparisons cover demand changes, reconnect, bad tags and write/readback.
5. Delivered separate physical scheduling and receipt-publication components.
   Shared reads, long per-tag retry and project-generation fences retain their
   original atomic lock boundaries. Regression checks cover legacy deadline-map
   access and changing requested UDT members during an in-flight scan.
6. Delivered pure logical write preflight, inverse-scaling and readback rules,
   with failed-write invalidation delegated to the scheduler/sample cache.
   Driver/transport lock boundaries and single-attempt write/readback ordering
   remain intact. Tests cover member/root aliases, sibling names, identical
   addresses on another route and polling-owned display updates after a write.
7. Delivered tag-catalog reconciliation and route-status projection modules.
   The driver retains project copying/identity, connection replacement and lock
   ownership. Local edits survive unchanged applies, changed routes invalidate
   their own samples, and retired connections close outside the state lock.
   Tests cover held acquisition, catalog compatibility and diagnostic isolation.
8. Delivered the remaining service-embedded command-history, trend-recording,
   canvas-image and identity-publication registrars in focused router modules.
   Shared request contracts and legacy registrar/model exports preserve callers.
   Production browser capture/station helpers and binary image uploads have
   Pydantic/transport compatibility coverage. Authorization, limits, error mapping
   and service transactions retain their existing boundaries.

9. Delivered canonical project/control schemas and defaults in `project_models.py`,
   separate from the SQLite revision store. Model-only consumers import schemas
   directly, while explicit legacy exports preserve model identity. Migration,
   save/apply/stage/merge, integrity checks and transaction boundaries stay in
   `projects.py`. Tests cover persistence-free schema import/validation and
   canonical requests passing through the existing revision store.

10. Delivered backend control-schema families for inputs, images, process/charts,
    machine/actions and readouts, with shared strict/state/numeric/range bases.
    The canonical union, class definitions, validators and legacy exports retain
    their original contracts. Tests cover independent family imports, ownership
    and canonical/legacy class identity, alongside the full palette contract.

11. Delivered independent canvas-layout and identity-publication configuration
    models, retaining legacy service exports and unchanged class definitions.
    Schema validation no longer imports either service, their HTTP registrars,
    FastAPI/Starlette or Pillow. Expanded checks cover domain model identity and
    complete project round trips with containers, locked backgrounds and
    privilege-bit mappings.

12. Delivered a [control-extension workflow](extending-controls.md) and bounded
    [contract audit](contract-coverage.md). Command buttons and transaction console
    share production query builders. New browser-to-router checks cover all UI
    history states, Unicode filters, pagination bounds, precise string-form IDs,
    JSON export and invalid requests rejected before service calls.

13. Delivered image-library search/pagination query contracts and response checks.
    The production helper is checked against the real registrar; actual SQLite
    pages are checked by the browser validator. Invalid paging metadata retains
    the last readable page with an error; access denial clears it. Browser
    regressions cover paging, malformed response, retry and denial/recovery.

14. Delivered historian/trend query contracts for sparklines, live/captured windows,
    recorded tags and bounded/complete CSV. Tests cover epoch zero/fractional ends,
    tag/window bounds, project fences, CSV quoting and complete-export slot cleanup.
    Recorded-tag replies are validated before entering the editor, with real SQL
    page and malformed-response recovery coverage.

15. Delivered command transaction/history response parity with real SQL detail,
    filtered/cursor pages, JSON exports and restart reconciliation across all eight
    states. Browser validators reject invalid sequences and incoherent paging
    metadata while preserving nullable results/errors and empty event histories.
    Browser regressions cover blocked requests/navigation and valid-reply recovery.
    These are offline fixtures and do not establish controller execution.

16. Delivered shared history/capture response validators in focused API modules
    and SQL-to-browser contracts for history quality/context/truncation and capture
    lifecycle/rollover/restart. Out-of-order per-tag samples, duplicate capture IDs
    and impossible retention counts are rejected with readable-data retention and
    browser recovery coverage. Equal epochs and optional legacy fields remain
    compatible. Acquisition/PLC acceptance stays separate.

17. Delivered focused activity/diagnostics response validators and real SQL/runtime
    response parity, covering journal outcomes, restart reconciliation, filtered
    pages, route holds, worker health and value-free diagnostics exports. Invalid
    IDs/order/cursors, duplicate rows and malformed scan ages are rejected before
    replacing readable data. Browser regressions verify paging lockout, denial
    clearing and valid-reply recovery. Controller/station acceptance stays open.

18. Delivered activity/diagnostics query builders and read helpers in focused API
    modules. Actual generated requests bind through the registrar with Unicode
    filters, UTC dates, precise string-form cursors, bounds/defaults and project
    headers. Export checks preserve scope, CSV quoting/formula escaping, value-free
    diagnostics and authorization before reads. UI polling and recovery stay intact.

19. Delivered read-only diagnostics snapshot/filter/projection in `diagnostics.py`,
    independent of HTTP registration. Permissions, query bounds and download
    metadata stay in the router. Snapshot lock/time ownership and worker snapshot
    ordering remain intact. Tests cover catalog replacement at lock release, route
    fault precedence, paging/filtering and value-free metadata.

20. Delivered focused command/activity/diagnostics console modules. The app uses
    direct imports; `operations.jsx` retains the same component exports and
    identities. View bodies, hooks, permissions, query helpers and retained-data
    recovery remain unchanged. Existing command and operations browser workflows
    validate the moved components without changing saved schemas or API contracts.

21. Delivered focused identity-session validation, URL and validated read helper.
    Real SQL service/session responses pass the production browser guard across
    local sign-in/out, expiry, permission changes and mock-Windows mappings/disable.
    Contracts cover public fields, malformed payloads and HTTP errors. App generation
    fences and last-confirmed identity handling remain intact; Windows/domain
    acceptance is separate.

22. Delivered selected-recipe validation and polling path in a focused module.
    Real SQL/HTTP contracts cover typed values, safe integer boundaries, images,
    approval metadata, independent loaded copies, later source changes and clear/
    reopen results. Guard rules and app failure handling remain unchanged.
    Publication is stubbed; PLC recipe transfer acceptance stays separate.

23. Delivered shared live alarm snapshot validation and polling URL in the alarm
    API module, preserving legacy defaults and display-field rules. Real SQL/HTTP
    contracts cover priorities, acknowledgement, shelving/restoration, bad trigger
    quality, stale evaluation, retirement/reopen and malformed consumed fields.
    Snapshot reads do not acquire source data. Detailed history and controller
    acceptance remain separate.
    A single-file EXE is also published and passes self-check/preflight, HTTP
    write/alarm and clean console-signal shutdown with an empty owned job.

24. Delivered shared applied-project validation and polling URL in the project
    API module, preserving guard rules and canonical control-kind ownership.
    A shared real-palette fixture drives Pydantic/SQLite/HTTP compatibility checks
    across all control kinds, screens, faceplates, containers, groups and locked
    backgrounds. Unapplied drafts preserve the active response. Legacy defaults
    and malformed consumed fields are covered; runtime bindings/assets and
    controller/station acceptance stay separate.

25. Delivered tag-status validation/default normalization and polling URLs in the
    runtime API module. Real acquisition/FakePLC cache contracts cover held/pending
    states, partial tag faults, stale recovery, disabled routes and status-only
    metadata. GET cannot poll/subscribe; status-only reads cannot copy samples.
    Per-tag quality handling, legacy defaults and app polling ownership remain
    intact. All five live app snapshot validation boundaries now have focused
    modules; controller acceptance remains separate.

26. Delivered alarm-console read-query builders, CSV links and shared UI filter
    lists in the alarm API module. Generated URLs bind through SQL-backed routes
    with Unicode/UTC/cursor/default/bound checks, metadata-only detail reads and
    CSV quoting/formula escaping. History/export scope, note POST paths and UI
    polling/recovery remain unchanged. Detailed response DTO parity is next.

27. Delivered DOM-free detailed alarm response validators with a compatible
    message-helper export. Real SQL/HTTP contracts cover occurrence/event/note
    pages, shelved/acknowledged alarms, cached trigger details and legacy nullable
    metadata. Paging rejects duplicate/reversed IDs, wrong cursors and oversized
    pages. Browser regressions preserve readable results, disable older navigation
    and recover on valid replies; row/detail rules remain compatible.

28. Delivered shared alarm note/shelve/restore request helpers. Secured SQL-backed
    contracts bind actual browser payloads through strict models, authorization,
    server attribution and journal dispatch guards. Invalid/denied requests do not
    mutate state; stale restore conflicts preserve the current shelf. Duration
    conversion, receipt/error propagation, UI feedback and non-replay behavior
    remain intact. Fixtures are offline; no controller acceptance is claimed.

29. Delivered shelving-list URL and DOM-free response validation boundaries.
    SQL-backed contracts cover encoding, bounds, ascending unique pages, cursors
    and legacy row metadata. Cursor/restore routes now accept the project model's
    full 100-character alarm IDs, fixing a 60-character mismatch. Browser faults
    retain readable data, block restore/paging and recover on valid replies;
    authorization failures still clear inaccessible data. No PLC access required.

30. Delivered recipe create/revise/transition/select helpers and content
    normalization in a focused API module. Actual browser requests pass strict
    models and SQL-backed lifecycle checks, covering all review actions, same-user
    approval, independent loaded copies, stale versions and denials. Numeric
    conversion, blank-value errors, explicit clear fields, UI workflow ownership
    and existing audit behavior remain intact. Identity/publication hooks are
    stubbed in contracts; local authentication is covered by domain/browser tests.

31. Delivered shared recipe policy and raw image-upload helpers. Strict models
    and SQL-backed contracts cover versions/defaults, Boolean permit fixtures,
    reason encoding, raw bytes/MIME type, PNG/JPEG normalization, upload bounds
    and permission/gate denials. Browser coverage includes stale policy feedback
    and refresh recovery. Workspace state/input/feedback ownership and existing
    audit semantics remain intact; fixture permit reads are synthetic.

32. Delivered a focused recipe-local session component and authentication
    request helpers. Real auth/SQL security contracts cover strict requests,
    cookie rotation/expiry/sign-out, origin rejection, HMI-account delegation and
    live group permission changes. Browser tests cover bad credentials, logout
    failure/recovery and HMI permission delegation. Form state, password clearing,
    callbacks and workspace refresh ownership remain intact. Windows/domain
    acceptance and stricter session response filtering remain separate.

33. Delivered recipe transfer query/dispatch/export helpers. SQL-backed
    simulator-only contracts cover separate history/status queries, encoding,
    precise cursors, bounds, strict request models, stale guards before staging,
    unauthenticated requests, durable receipts and JSON export parity. Panel
    polling, selection/project revision fences, permissions, retained-history
    identity and non-replay behavior remain intact. Transport creation is
    forbidden in the contract fixture; controller acceptance remains separate.

34. Delivered DOM-free recipe transfer record/page guards and SQL response
    contracts. Consumed fields, safe/matching IDs, command records and bounded
    descending paging are checked; optional history metadata remains compatible.
    Fixtures model all eight states and retained history after target retirement,
    while renamed signatures clear current verification. Malformed replies retain
    readable data and block dispatch/paging; authentication denial clears rows.
    Browser regressions cover failure/recovery. No controller outcome is inferred
    from seeded states; hash/integrity checks remain server-owned.

35. Delivered correlated transfer dispatch receipt validation and error
    feedback. Target/revision, transaction/sequence/envelope and operation IDs
    must agree before confirmation. Optional legacy headers and pending audit
    finalization remain compatible. Invalid/ambiguous replies retain operation
    hints, clear stale receipt links and refresh status without replay. Operation
    headers survive API success-body parse/attachment failures. Simulator
    HTTP success/pending/uncertain tests and a corrupted-reply browser regression
    preserve the distinction between dispatch and verified PLC completion.

36. Delivered focused recipe library validation/read ownership. SQL/HTTP
    contracts cover six revision states, typed parameters, policy/gates, audit
    changes, legacy optional metadata and unavailable permits. Failed refreshes
    retain readable state and unsaved edits while blocking writes; initial load
    can be retried. Recovery preserves dirty content and restores actions. Browser
    faults verify no write or page error. Live selected-copy and raw permit
    metadata remain independent; hash/write rules stay server-owned.

37. Delivered recipe session/sign-in/sign-out response validation. Local and
    HMI identity shapes, expiry/logout, mock-Windows mappings, empty/future roles
    and legacy metadata are covered. Malformed replies retain confirmed identity;
    refresh reconciles actual cookie state without replay. Read faults block
    workspace writes, while confirmed updates clear stale errors/passwords. Browser
    regressions cover corrupted auth confirmations and session recovery. Earlier
    checkpoint notes are preserved in [history](maintainability-checkpoints.md)
    so the GitHub issue can retain its acceptance criteria within the body limit.

38. Delivered focused recipe display and parameter-editor components. The
    workspace retains orchestration; legacy picture/loaded/selected exports alias
    the same functions, and the palette imports the selected renderer directly.
    Moved bodies and saved schemas remain unchanged. Export identity, palette/
    project contracts and expanded browser coverage preserve typed parameters,
    image previews, loaded copies and runtime behavior.

39. Delivered a focused recipe authentication HTTP registrar and shared
    user authorizer. The combined registrar retains service ownership and public
    request models, preserving qualified OpenAPI references and imports. Complete
    OpenAPI parity, standalone HTTPS cookies/origin/rate-limit behavior, HMI
    delegation, logout semantics and focused import isolation are verified.
    Recipe/domain/driver responsibilities and existing permissions remain intact.

40. Delivered a focused recipe image HTTP registrar. The combined registrar
    retains its service, authorizer and error translator; normalization/storage/
    policy/audit behavior remains unchanged. Handler and complete OpenAPI parity,
    standalone header/byte/reason/identity checks, role/MIME/query guards, exact
    upload limits and early stream termination are verified. Focused imports do
    not load Pillow, recipe services or the server.

41. Delivered a focused recipe transfer HTTP registrar for history, detail/export
    and dispatch. The combined registrar retains service ownership; canonical
    request models, handler bodies, route order and complete OpenAPI are unchanged.
    Standalone HTTP tests use an in-memory journal to verify query/role/export
    boundaries, recipe-local/HMI attribution, conditional security checks and
    journal-before-dispatch ordering. Invalid requests, denied identity and an
    unavailable journal do not dispatch. Existing domain, SQL and browser contracts
    continue to protect transfer behavior without controller access.

42. Delivered focused recipe library HTTP adapters for public snapshots and
    protected revision, selection, policy and simulator-permit changes. Assembly
    retains service construction, shared authorization/error translation and
    legacy model imports. Read and mutation registrars preserve route order;
    canonical models and complete OpenAPI are unchanged. Standalone HTTP checks
    cover all six typed mutations, identity/identifier forwarding, validation
    before authorization, denied identity and error propagation. SQL policy,
    self-approval, loaded-copy and transfer semantics remain in their services.

43. Delivered shared project-instance guards and HTTP response context for the
    runtime and workspace. Stale mutation rejections and caught workspace HTTP
    errors now include the request project identity. Existing guard precedence,
    read/headerless compatibility and workspace switch identity remain intact.
    SQL-backed journal outcomes pass through the actual JavaScript API with their
    receipt metadata; browser identity stays pinned and writes are not replayed.
    Complete OpenAPI is unchanged. This scope does not add a generic unhandled
    exception response policy or change lifecycle ownership.

44. Delivered focused runtime lifecycle ownership across assembly, startup and
    shutdown. Constructed resources close after configuration, handler, service,
    route or asset setup failures. Initial-sample and worker-entry/exit failures
    also run cleanup; cleanup errors are logged independently and do not replace
    the original failure. Assembly/initial-sample cleanup skips identity publication.
    Normal shutdown retains worker-drain then trends/identity/acquisition/store
    order. Worker scheduling and transport remain separate; public factory,
    models, route order and complete OpenAPI are preserved.

45. Delivered PLC shutdown fault isolation. Client-close errors are logged with
    route identity while transport detaches the client; a route-close exception
    does not skip later route attempts. Scan draining still precedes every route
    close, new scans/late sample publication remain blocked during shutdown, and
    scan/cache/schedule state is cleared. Bounded fake-PLC tests cover multiple
    failures, repeated close, lock ownership, active-read draining and explicit
    reopen, with no writes. No automatic reconnect or close retry was added;
    physical socket release after a vendor exception remains unproven.

46. Delivered partial worker startup and cancellation cleanup. Task creation is
    inside the drain scope; rejected coroutines close and already-created tasks
    finish before owned resources close. Unexpected task failures are collected
    and logged while peers drain. Executor joining runs off the event loop, even
    if a scheduler is cancelled while its synchronous callback remains active.
    Repeated caller cancellation cannot detach initial sampling, worker draining
    or resource cleanup; cancellation propagates afterward. Bounded event/SQL
    checks preserve ordering, startup errors and pre-worker identity behavior.
    Public models, routes and complete OpenAPI remain unchanged.

47. Delivered workspace handoff failure and cancellation handling. Candidate
    startup failures return sanitized 503 guidance and keep the current runtime.
    Cancellation before commit drains the candidate; cancellation after commit
    drains the old runtime and retains ownership of the new one. Post-switch
    retirement errors explicitly report that the new project is already open,
    without rollback/replay. The request lock remains held through cleanup;
    original project headers and stale-write guards are preserved. Workspace
    lifespan finally closes its current runtime after cancellation or failed
    startup notification. Synthetic SQL/event tests cover competing reads and
    store closure with held PLC routes. Complete OpenAPI is unchanged.

48. Delivered workspace background-job cancellation safety. Create/import/export
    threads finish before a cancelled request releases the workspace lock; queued
    switches and shutdown cannot close their source runtime early. Repeated
    cancellation is propagated after completion. Job failures during cancellation
    are logged without hiding cancellation; ordinary HTTP errors retain their
    status/detail and project identity. Incomplete upload cancellation never
    starts import. SQL/ZIP/event tests verify completed files, imported hold,
    export source consistency, store-close ordering and no replay. Completed
    files are not rolled back by cancellation. Complete OpenAPI is unchanged.

49. Delivered focused project file publication. Create initializes a closed,
    staged database; import stages all companions and publishes its completed
    database last, without replacing existing files. Orphan support and SQLite
    recovery files block name reuse. Failed attempts roll back only unchanged
    artifacts they own; changed/unremovable files and companions beside any
    visible database remain for review, preserving imported holds and uncertain
    completed records. Filesystem errors return sanitized 503 guidance. Synthetic
    SQL/ZIP fault checks cover initialization, short writes, publication/rollback
    failure, destination races and uncertain completion. Complete OpenAPI is
    unchanged; process-crash/power-loss durability is not claimed.

50. Delivered protected read-only project file inventory and an engineering panel.
    Known support/recovery files show their associated database, entry type and
    nullable size from metadata only; contents and link targets are not read.
    Query/page Pydantic models and production JS guards share real HTTP metadata
    contracts, including Unicode ordering and bounded cursors. Directory scans
    stop at 10,000 entries, pages at 100, and incomplete scans are explicit.
    The panel preserves confirmed results on bad replies, clears denied data and
    recovers by refresh without file actions or operation replay. Normal SQLite
    recovery files are not labeled corrupt. Existing FastAPI OpenAPI is unchanged;
    the manual workspace route is covered directly by schema/HTTP/browser checks.

51. Delivered main project-library response contracts. Canonical Pydantic and
    production JS guards validate unique/current listings and request-correlated
    create/import/open acknowledgements, preserving legacy/Unicode active names.
    Bad listings retain confirmed data/drafts and disable operations; denied data
    clears. Ambiguous operation replies require refresh and never replay. Field
    reset/open navigation require confirmation, and success messages survive
    listing refresh. Import now uses an explicit button and keeps the selected
    backup until confirmation. SQL/HTTP/JS and browser faults cover these paths;
    existing wire fields and FastAPI OpenAPI remain unchanged.

52. Delivered complete-backup download contracts and failure feedback. A focused
    binary helper shares pinned project identity, bounds response reads and checks
    headers/ZIP structure before starting a save. Stale supplied identities are
    rejected before export; permission/export errors are private and sanitized.
    Final ZIP bytes also respect the size limit. Drafts survive failures, denial
    clears protected data, and recovery requires explicit action with no replay.
    SQL/HTTP/JS tests verify real manifests/bytes and bad-response/overflow paths;
    headless browser faults verify no save on failure and exact bytes on recovery.
    Browser checks do not replace full import checksum/SQL validation or confirm
    that a prepared download was saved. FastAPI OpenAPI remains unchanged.

53. Delivered backup-transfer lock ownership. Fully prepared backup GET responses,
    including handled errors, send outside the workspace lock with frozen bytes
    and source identity. Slow headers/body no longer block reads, project switches
    or runtime shutdown. Archive preparation and cancellation cleanup retain the
    lock until source work finishes. Real SQL/ZIP and event-gated ASGI tests verify
    reads/switch/shutdown during sends, source closure ordering, exact bytes and
    identity after switching, and cancellation/disconnect without export replay.
    Existing API/OpenAPI contracts remain unchanged. Web-server process exit timing
    and network throughput remain outside this offline verification.

54. Delivered bounded import-upload orchestration in a focused module. Upload
    receipt leaves the runtime lock, with one active import slot, a 256 MiB cap
    and a 30-second receive deadline. Admission and dispatch check permission;
    captured identity prevents even headerless uploads from crossing a switch.
    Shutdown rejects dispatch before accessing a closed store. Timeout, disconnect,
    overflow, denial and cancellation never start import and release the slot;
    dispatched threads retain lock/slot ownership through cancellation cleanup.
    Private replies send outside the lock. Browser imports have a two-minute
    overall deadline and retain selected files on timeout/busy feedback for an
    explicit retry. SQL/HTTP/JS and browser contracts cover these paths. Existing
    payload/OpenAPI fields, immutable publication and imported PLC holds remain.

55. Delivered create/open ingress in a focused mutation module. Bodies receive
    outside the runtime lock with a streaming 4 KiB cap, 30-second deadline and
    four pending admission slots. Denied/stale/busy requests do not read bodies.
    Dispatch rechecks shutdown, captured identity and permission; malformed JSON,
    excessive nesting, overflow, timeout, disconnect and cancellation never start
    an operation. Create thread cleanup and open handoff stay serialized. Completed
    private acknowledgements send outside the lock with source identity. SQL/HTTP/
    JS and browser tests cover exact limits, retained drafts, explicit recovery,
    slot reuse, switch/session/shutdown rejection and slow response delivery.
    Initial identity gating also prevents early draft edits from being erased by
    sign-in hydration; a delayed-identity browser test covers it. Model re-exports,
    payload/OpenAPI fields and mutation non-replay remain intact.

56. Delivered immutable project-library and file-inventory response delivery
    outside the workspace lock. Preparation, permission checks, serialization and
    source identity stay protected; success/handled errors are private/no-store.
    Slow headers/body allow reads, switching and runtime shutdown without changing
    prepared bytes or context. Scan cancellation drains owned work before a queued
    switch can close its source; send cancellation/disconnect never repeats work or
    retires a runtime. SQL/HTTP/Pydantic/JS contracts verify these boundaries plus
    denial/error privacy. Existing query/paging, payload and OpenAPI fields remain.

57. Delivered prepared tag/quality readout delivery. Full/status-only `/api/tags`
    responses pass through their existing route, FastAPI serializer and middleware
    under the workspace lock, then send immutable bytes/headers outside it. Slow
    viewers allow subscription renewal, reads, switching and runtime shutdown.
    Cancelled preparation drains synchronous projection and middleware before
    source closure; send failures never replay it. Mixed per-tag qualities, source
    identity, status-only omission and query errors remain intact. Unexpected
    preparation failures return sanitized private 503 feedback and can recover.
    Real SQL/HTTP/ASGI and production JS contracts cover these boundaries. No PLC
    polling/subscription is added, and payload/OpenAPI fields remain unchanged.

58. Delivered prepared applied-screen snapshot delivery. `/api/project/active`
    finishes its normal store projection, serializer and middleware under the
    workspace lock, then sends immutable data outside it. Revision/layout and
    body/header project identity stay paired through newer local apply, switching
    and shutdown. Existing revision/instance guards reject stale dispatch. Cancelled
    SQL preparation drains before source closure; send failures never repeat work.
    Unexpected projection failures are sanitized/recoverable, and stopped workspaces
    reject closed-store access. SQL/HTTP/ASGI, canonical Project and production JS
    contracts cover these paths; payload/OpenAPI fields remain unchanged.

59. Delivered prepared alarm snapshot delivery through the explicit finite-read
    allowlist. Monitor projection, serializer and middleware stay protected; finished
    responses send outside the runtime lock, permitting acknowledgements, reads,
    switching and shutdown. Occurrence identity, quality/staleness and recovery
    information stay frozen. Existing acknowledgement permission/audit/instance
    boundaries remain; overlapping IDs cannot dispatch into a different project.
    Cancelled projection drains before source closure; failed sends never repeat
    it or create journal operations. Sanitized read failures recover and stopped
    runtimes reject monitor access. SQL/HTTP/ASGI and production JS contracts verify
    these paths; payload/OpenAPI fields remain unchanged.

60. Delivered opt-in browser project-identity checks for main runtime polls,
    identity refresh and initial catalogue loading. Matching source headers are
    required before data adoption; missing/malformed/foreign replies use existing
    unavailable states without repinning or replay. Applied-project change replies
    require paired header/body identities, preserving runtime reload. Editors keep
    their old active metadata/layout and draft when a different project is detected.
    Real HTTP-to-production-JS and headless cases cover rejection/recovery, source
    pairing, initialization, real switch/reload and stale-write pinning. Existing
    same-project synthetic fixtures now provide realistic identity headers. Default
    API mutation/receipt behavior and server payload/OpenAPI fields remain intact.

61. Delivered source-identity checks for independent alarm-console occurrence,
    event-history, detail, note and shelving reads through the shared polling hook.
    Missing/foreign sources cannot replace confirmed data. Existing unavailable
    warnings, dependent-action blocking, endpoint/generation isolation and permission
    clearing remain intact; matching reads recover with filters/drafts retained.
    History-only faults leave a healthy occurrence page usable. Real HTTP/JS tests
    reuse occurrence IDs across two offline projects and preserve stale-write
    rejection; headless coverage verifies retention, denial, recovery and a single
    explicit acknowledgement without replay. Mutation helpers, payloads and server
    OpenAPI remain unchanged; CSV links are outside this JSON-read boundary.

62. Delivered source-identity checks for command history/detail and runtime latest
    command status. Missing/foreign success replies cannot install another project's
    transaction or unlock dispatch, even with the same numeric transaction ID.
    Existing correlation, latest-record ordering, unavailable/retention handling,
    permission clearing and unresolved-request blocking remain intact. Matching
    reads recover without repinning or replay. Real HTTP/JS tests and headless
    workflow cases cover foreign completion, missing identities, retained filters
    and evidence, denial and real local completion while status is unavailable.
    A separate local fixture channel preserves existing sequence-allocation tests.
    Mutation helpers, server payloads/OpenAPI and download links remain unchanged.

63. Delivered source-identity checks in activity and diagnostics API readers before
    payload validation/adoption. Foreign/missing success replies retain confirmed
    records, tag quality and worker health only for the same query/page, with
    unavailable feedback and blocked forward paging. Permission denial still clears
    data; matching replies recover without clearing unapplied filters or creating
    operator actions. Failed older pages stay empty and retry without substituting
    the previous page. Real HTTP/JS and headless cases cover these boundaries;
    payload/OpenAPI and export links remain unchanged. Checkpoints 51–60 are
    preserved verbatim in the existing history document to keep issue 15 usable.

64. Delivered guarded API helpers for trend/sparkline history, saved-capture history
    and recording status. Foreign/missing replies retain only the same query's trace
    or URL's capture metadata, with existing unavailable feedback. Query changes
    hide prior traces; recording-status failures block Run/Stop/Delete and open
    delete confirmations. History-only faults leave healthy recording controls
    usable. Denied data clears, matching reads recover and commands never replay.
    Real SQL/HTTP/JS and headless cases cover reused capture IDs, source rejection,
    independent failures, query changes and explicit recording actions. Server
    payload/OpenAPI, mutation helpers, CSV links and recorded-tag browsing remain
    unchanged.

65. Delivered source-identity checks for recipe library and session read helpers.
    The paired workspace refresh adopts revisions/audit/policy and identity only
    after both guarded reads succeed. Foreign/missing replies use existing initial
    retry or retained-library feedback and block dependent operations. Matching
    refresh keeps dirty title/description/reason and the selected older revision.
    Real SQL/HTTP/JS tests reuse recipe/revision IDs across projects; headless cases
    verify independent source failures, recovery and no recipe writes. Existing
    denied-refresh retention, sign-in/out and mutation receipts remain intact.
    Server payloads and OpenAPI remain unchanged.

66. Delivered a guarded recipe-transfer status helper for listing and JSON-detail
    callers. The panel validates source identity before page adoption, preserving
    filtered history, target selection, verified records and confirmed receipts
    through recoverable failures. Foreign/missing replies mark retained evidence
    unavailable and block dispatch/forward paging. Matching reads recover while
    unresolved requests still block new dispatch; permission denial still clears
    status. SQL/HTTP/JS and browser cases cover reused transaction IDs, foreign
    completed records during a pending transfer and no replay. Dispatch helpers,
    receipt checks, download links and server payload/OpenAPI remain unchanged.

67. Delivered source-identity checks for image-picker and recorded-tag-browser
    read helpers. Foreign/missing headers are rejected before existing page guards,
    preserving confirmed results, search/cursor handling and explicit selections
    through recoverable failures. Matching retries recover; image permission denial
    still clears results. Recorded-tag request-instance fencing remains intact.
    SQL/HTTP/JS contracts reuse image IDs/tag names across projects, and browser
    cases verify source rejection/recovery, cursor handling, retained selection
    and existing asset/export workflows. Media/file responses, server payloads and
    OpenAPI remain unchanged.

68. Delivered a focused project-history GET helper with source checks for revision
    listings/details/comparison, recovery lists/details and project identity. The
    history page adopts its two listings and browser-copy project context together
    only after all reads succeed. Source failures retain confirmed lists, browser
    copies and restore text, show unavailable feedback and block staging/paging.
    Matching refresh recovers; foreign details cannot open restore candidates.
    SQL/HTTP/JS and browser cases cover reused IDs, partial refresh failure, retained
    local copies and stale-stage rejection. Dirty drafts, local storage, permission
    gates, stage/merge/preserve/preview POSTs and server payload/OpenAPI are unchanged.

69. Delivered a focused engineering API module for cached connection diagnostics
    and tag-browser GETs. Source checks precede metadata adoption, while the panel
    retains explicit actions and its existing latest-request counter. Foreign or
    missing headers show errors without replacing tag choices/selection/metadata;
    matching clicks recover. SQL/HTTP/JS and browser checks cover overlapping
    connection IDs, old-header response rejection, not-found errors, delayed replies,
    STRING metadata and explicit request counts. Cache-only fixtures prove no
    connection attempt is added. Permissions, server payloads/OpenAPI, polling and
    acquisition behavior remain unchanged.

70. Delivered a guarded security-administration read module and consumed-field
    validator for version, permissions, groups/users, Windows bindings and audit.
    Missing/foreign/malformed reads retain confirmed configuration and draft fields
    while blocking saves until matching refresh. Denial clears displayed data;
    initial/denied failures offer explicit retry without erasing local form state.
    SQL/HTTP/JS and browser cases cover overlapping versions, stale PUT rejection,
    malformed shapes, nullable historical actors and recovery with zero writes.
    Permission gates, Windows authentication, PUT receipts and server OpenAPI are
    unchanged.

71. Guarded identity-publication status GETs with project-source validation before
    adopting station ownership or identity feedback. Offline HTTP/JavaScript tests
    reject foreign/missing identity and recover on matching reads without requests
    to claim, renew or release. The browser verifies those failures after uncertain
    renewal retain last confirmed feedback and disable actions; matching recovery
    leaves automatic renewal paused until an explicit operator action. Lease POSTs,
    PLC transport and server contracts are unchanged.

72. Guarded workspace library and artifact GETs before their existing shape and
    pagination validators. Foreign/missing source identity retains confirmed
    listings, draft IDs/titles and selected backups; library operations and
    artifact pagination stay blocked until explicit matching refresh. Offline
    HTTP/JavaScript and browser cases cover overlapping names, initial failure,
    recovery, malformed payloads, access denial and stale-create non-dispatch.
    Classified remaining direct reads: startup bootstrap establishes the pin,
    the legacy session helper has no production caller, and binary exports use
    separate contracts. Project switching, filesystem/transport ownership and
    mutation acknowledgement handling are unchanged.

73. Separated CSV export path/admission logic into a focused browser module,
    preserving the history helper exports. Bounded-history and saved-capture
    routes now reject stale optional project IDs before reading or staging data;
    generated history/capture links always carry the originating project ID.
    Fetched exports require matching source identity and CSV attachment headers,
    cancel rejected bodies, preserve HTTP failures and never retry automatically.
    SQL/HTTP/JavaScript and browser coverage includes colliding tag/capture IDs,
    source/file errors, explicit recovery, retained selections, truncation,
    exact bounds, complete export ownership and capture restore. OpenAPI changes
    only add two optional source query parameters; unscoped API calls remain
    compatible. Checkpoints 61–72 are preserved in the repository history.

74. Added shared source-pinned navigation download URLs for activity/alarm CSV,
    diagnostics JSON and command/recipe-transfer JSON. Five routes accept an
    optional project ID and reject a stale source before journal/history/cache
    reads or record lookup. Existing protected-export permissions precede source
    checks; alarm review keeps its existing public-read behavior. Legacy unscoped
    API calls, filters, attachment formats and read-only transport behavior remain
    compatible. SQL/HTTP/JavaScript and browser checks cover colliding command and
    transfer IDs, missing/conflicting client pins, encoded filters, denial and
    successful same-source downloads. History CSV reuses the common URL helper.
    Media review identifies content-hash canvas/recipe images separately and
    preserves their existing cache/access policy.

75. Built a clean-source Windows candidate and retained source/archive/manifest
    identities plus a protected reference-backup hash. The frozen-process drill
    passed alarm recovery text, edit limits, anonymous/group denial and authorized
    editing, saved trends, forced restart, authenticated backup/import hold,
    image/capture preservation and screens-only revision rollback. Six maintained
    headless cases passed against frozen executables across the initial run and
    one focused fixture recheck: drag/drop/binding, apply to an open viewer, alarm
    workflows, trend review and protected touch entry. Five candidate/selection
    unit checks pass. Harness corrections were isolated from the fixed runtime;
    no application/driver changes or PLC connections were needed. See the
    [candidate record](pilot-acceptance.md#fixed-offline-candidate-record).

76. Qualified managed install/selection/rollback and real console-signal shutdown
    on the fixed candidate. Two verified archives install side by side without
    changing fixture database/external-handler bytes. Selection rollback leaves
    the running instance pinned. Normal stops return 0; a deliberately stalled
    shutdown returns 124 at its two-second deadline. The same project reopens with
    its applied title/revision intact; SQLite integrity and empty owned jobs are
    verified. Fifteen package-manager unit tests pass. Hidden isolated consoles
    and gated job ownership keep signals and failure cleanup within the drill's
    process tree. No application changes, controller access or soak were needed.
    See the [managed record](pilot-acceptance.md#managed-candidate-record).

77. Qualified one frozen unexpected-exit retry on the fixed candidate. Recovery
    stays pinned despite another active selection, holds acquisition across
    project switches and omits startup handlers. A pending local command remains
    uncertain; explicit local-only hold release does not reissue its request, and
    another request is rejected. Normal recovery stop, empty owned job and
    database integrity pass. Seventeen selected tests and three native stop
    regressions pass. Shared console/HTTP helpers avoid duplicated orchestration.
    No application changes, controller access or soak were needed. See the
    [watchdog record](pilot-acceptance.md#watchdog-candidate-record).

78. Qualified bounded watchdog failure cases on the same fixed candidate. A
    recovered runtime ended with code 74 exhausts the one-retry budget without a
    third server start. Altering only a disposable installed README blocks
    recovery with code 1 and a file-hash diagnostic; the pending local command
    remains unchanged. Both owned jobs empty and SQLite integrity passes.
    Seventeen selected tests pass. The canonical archive and application source
    are unchanged. See the [failure record](pilot-acceptance.md#watchdog-failure-record).

79. Consolidated the [offline candidate handoff](offline-handoff.md): fixed ZIP
    and reference-backup identities, one isolated held launch/import/reopen
    procedure, a qualification matrix and deferred station/controller gates.
    Manual password/browser/operator observations are explicitly separate from
    recorded headless/API results. Earlier records now point to subsequent
    qualifications instead of presenting completed drills as future work.

80. Separated chart series fields/defaults from runtime chart rendering into
    `chart-fields.jsx`. Palette callers use it directly while legacy chart
    exports retain function identity. Actual field callback contracts cover
    cardinality, precision, labels/units, numeric/retired tag choices, invalid
    ranges, XY pairs, input immutability and saved-model/serializer compatibility.
    A bundle dependency check excludes live/runtime modules from the editor.
    Eighteen contract/regression tests, the asset build and the headless chart
    workflow pass. Saved schemas and component bodies are unchanged.

81. Separated tank/gauge graphics and styles into `process-graphics.jsx` and its
    stylesheet. Process indicators no longer import chart runtime/editor code;
    legacy chart exports and stylesheet entry remain compatible. Real-context
    render checks cover stale/bad/missing/disconnected values, clamped geometry,
    actual out-of-scale readouts and accessible labels. Saved schemas, graphic
    bodies and CSS declarations are unchanged. Twenty-one contract/regression
    tests, the asset build and the headless chart workflow pass, including
    computed-style checks for the extracted stylesheet.

82. Published the first public Windows alpha download with an application icon,
    double-click launcher and optional local-only showcase backup. Added a large
    README screenshot, a 19.8-second actual-app GIF, editable logo/social artwork
    and reproducible capture tools. The showcase exercises bounded writes, tank
    binding, SQL history/trends and an alarm without a PLC connection. Repository
    topics and description now reflect the Python/web designer direction.
    The clean-source bundle verifies 482 files; 31 package/launcher tests and the
    packaged-process write/alarm/history/recovery checks pass. See the
    [alpha release record](releases/v0.1.0-alpha.1.md). Production and target-station
    acceptance remain separate.

83. Recorded the OpenWebHMI-inspired roadmap and source-specific attribution
    policy. Seven planned issues cover focused contributor/review workflows,
    Python worker isolation, portable packages, extension contracts, text-based
    authoring, themes and additional controls; existing driver tracking now
    includes workload/capacity profiles. This checkpoint delivers planning and
    acknowledgment only; no runtime functionality or new acceptance result.

84. Delivered three repository-scoped skills for control authoring, change review
    and Windows release verification, with a shared scoped brief/review record.
    Guides reuse maintained model/router/driver contracts, separate mocked and
    hardware evidence, and cover ZIP/standalone identity, notices and public
    download verification. Added implementation-specific OpenWebHMI credit.
    This is contributor tooling/documentation; application behavior is unchanged.

85. Added the source-level supervised Python computation-worker foundation:
    strict bounded/versioned JSON, request correlation, context snapshots,
    single-flight overload rejection, deadlines/cancellation, owned process
    shutdown and explicit budgeted restarts with backoff. Real spawned-process
    faults exercise crashes, hung startup/actions, malformed replies and unknown
    outcomes without replay. Existing HMI handlers remain unchanged in-process;
    runtime opt-in/action authority, diagnostics and frozen qualification remain
    open in #17. Added source-specific OpenWebHMI design credit.

86. Integrated computation workers through explicit source `create_app` options,
    the runtime lifespan and a protected status endpoint. Worker actions use
    existing HMI bindings, permissions/groups, enable conditions and SQL audit.
    A parent-only dispatch guard keeps authorization/journal/send together and
    releases the Apply lock before waiting. Completion rechecks revision and
    identity; changed context discards the result. JSON results never execute tag
    writes. Legacy handlers and default HTTP request schemas are unchanged.
    Launcher/workspace, visible recovery and frozen qualification remain in #17.

87. Added source-launcher worker path/deadline options and startup-project-only
    workspace ownership. Switching retires Python; recovery suppresses both
    interfaces across subsequent opens. Version-2 backups preserve worker source
    as a separate review companion, with version-1 compatibility for other
    backups. Import/open never select Python. Explicitly selecting reviewed code
    on a new source launch can register actions while imported PLCs remain held,
    allowing validated Apply without manually deleting the hold. Browser ZIP and
    artifact contracts cover the new member. Frozen opt-in remains gated pending
    qualification; no new binary release or PLC acceptance is claimed.

88. Added cached Python-worker status and project-editor recovery in Diagnostics.
    Strict Python/browser contracts fence project/revision/attempt identity;
    journaled spawn releases the Apply lock before initialization and never
    replays an action. Recovery verifies the initial source digest, compiles those
    bytes in the child and rejects a changed catalog. UI failure receipts persist
    through subsequent health polls; malformed/denied/late status cannot authorize
    recovery. Source backend tests use real spawned workers; browser fault cases
    use injected replies. Frozen cold-start and managed-launch qualification
    remain open; no new packaged release, PLC access or soak.

89. Qualified computation workers in a clean-source Windows ZIP and standalone
    EXE, including unchanged startup deadlines, authenticated context, actual
    callback exit, explicit recovery, uncertain audit preservation and no replay.
    Both formats stop with empty owned jobs. Managed launch forwards opt-in only
    to capable packages; a real watchdog retry holds acquisition, omits Python
    and observes the old worker exiting after parent loss. Added a maintained
    standalone builder and bounded packaged-worker verifier. The existing public
    Alpha 1 is unchanged; parent-owned tag/command RPC remains open in #17.
    No PLC access, target-station acceptance or soak.

90. Added declared read-only worker tag snapshots through the existing authorized
    action path. Cached scalar/UDT inputs preserve types and quality metadata;
    missing, bad, pending and stale inputs have null values. Capture adds no scan
    demand or direct reads. Bounded inputs reject before dispatch; completion
    still fences project/operator identity. Recovery pins tag declarations and
    Python/browser descriptor checks agree. Existing no-input callbacks retain
    their payloads. Parent-owned commands/writes remain open in #17. Source-only
    snapshot proof; no new binary release, PLC access or soak.

91. Added explicit typed command proposals to worker actions with bounded pinned
    declarations. Ordinary JSON remains inert. Parent completion reauthorizes the
    original operator/revision/button, then checks command groups and submits
    through the existing durable permit/quality/channel/sequence/journal service.
    One Activity operation correlates worker and command receipts; success means
    request dispatch, not equipment completion. Offline source tests prove denial,
    stale-context refusal, journal-before-write, crash containment and no ambiguous
    write replay across restart. Raw tag writes are not introduced. Combined
    frozen snapshot/command qualification remains in #17; no PLC access or soak.

92. Qualified combined worker snapshots and command proposals on one clean-source
    Windows candidate: folder/standalone launch and both managed-launch formats.
    Typed local UDT inputs, unknown quality, inert JSON, one parent-owned command,
    callback crash/recovery and no replay pass with unchanged startup deadlines.
    Managed retries preserve the command as uncertain, hold acquisition and omit
    Python; workers exit after parent loss. Every owned job empties. Checks are
    bound to exact source/ZIP/EXE identities, with independent standalone notices.
    #17's scoped software gate is delivered. Public Alpha 1, target-station/domain,
    controller and endurance acceptance remain separate; no PLC access or soak.

93. Added version-1 portable control packages with a designer transfer page,
    bounded JSON/assets, logical dependency review and fresh instance/template/
    container/group identities. Relative layouts, locked decorations, selected
    translations, normalized images and nested UDT member contracts are preserved.
    Unused UDT metadata and all values/runtime/account records are excluded.
    Preview is read-only; image rows and validated draft stage together under
    one SQL rollback/CAS boundary. No Apply, Python execution, PLC configuration
    or writes occur. Recipe views inherit destination data, while connection-status
    IDs map explicitly. Source/API/browser checks pass; frozen-package acceptance
    remains in #18.

94. Qualified portable controls in clean-source Windows folder and standalone
    executables. Native export/mapping/staging preserves UDT contracts, groups,
    images, translations, locked backgrounds and container membership. Invalid
    packages and a forced SQL failure leave draft/assets unchanged. Staging
    survives restart while applied state and held acquisition status remain
    unchanged. Eight runtime exits are clean, both jobs empty and six fixture
    integrity checks pass. ZIP identity, standalone notices and the existing
    package baseline pass. #18's software gate is delivered; public Alpha 1,
    target-station/controller/endurance acceptance remain separate.

95. Started the reviewed control-extension contract with Numeric Stepper as the
    first registration. Its factory imports a public authoring boundary;
    metadata declares contract/revision, saved kind, component, bindings, write
    target and host services. Canonical Python schema/defaults and browser
    metadata are checked together, including nondefault SQL reopen, UDT binding
    expansion and runtime rendering. Existing protected editing services remain
    host-owned. #19 remains open for persisted version requirements, explicit
    migrations, missing saved-component handling and a second registration.

96. Persisted Numeric Stepper's extension identity, contract version and revision.
    Unversioned legacy controls migrate idempotently while preserving values;
    unsupported explicit requirements are never downgraded. Save/package import
    reject them without changing project state, and incompatible SQLite sources
    are refused without rewriting. Runtime warning is local to the affected
    control, preserving healthy readouts and blocking edit actions. #19 remains
    open for a second registration and a generalized reviewed registry.

97. Generalized reviewed descriptor lookup, compatibility checks, legacy
    normalization and runtime warning handling across Numeric Stepper and LED
    Display. Public factories use host services; LED declares no write target.
    Conformance covers metadata/default/schema parity, nondefault SQLite reopen,
    UDT acquisition references, quality and real HTTP package staging/rejection.
    Both controls retain existing palette labels/order and rendering behavior.
    The #19 reviewed-registry foundation is delivered; installation/discovery and
    future numbered-revision migrations remain separate.

98. Started #20 with deterministic read-only draft export and offline source
    validation. Versioned JSON preserves canonical IDs/configuration and base
    identity/revision; referenced images retain names, hashes and relative paths.
    Shared binding rules run against declared group/action names without runtime
    startup, script execution or network access. Repeated export is byte-stable;
    existing outputs/Python are not overwritten. Source staging, conflict/preview
    handling, secret references and Git fixtures remain open.

99. Added CLI request preparation and protected source preview/staging endpoints.
    Project instance, stable ID, draft revision and base hash must match; conflicts
    preserve both versions. Destination permissions/actions/groups and identity
    management are rechecked. Missing assets, candidate draft and both recovery
    copies commit atomically with existing activity receipts and source provenance.
    Active configuration/history, transport and acquisition hold remain unchanged.
    #20 remains open for richer merge/preview, secret references and Git fixtures.

100. Proved #20's two-clone Git workflow with a local bare remote: independent
     edits merge, overlapping JSON preserves all Git index versions and the last
     request, manual resolution validates, and a clean Windows-style checkout
     reproduces source/assets/IDs without SQLite. New exports include narrow LF/
     binary attribute rules; validation identifies unresolved Git markers without
     touching source. Only explicit source staging changes the draft; Git leaves
     active state/transport unchanged. Richer preview, secret references and
     Python-source ownership/transfer remain open.

101. Added source v2 with a hash-checked, independent base snapshot and explicit
     three-way reconciliation over existing ID-aware merge rules. Independent
     changes combine; every overlap needs a local/current choice. Invalid merged
     schemas/bindings return non-staging diagnostics. Destination permissions apply
     to the resolved candidate; base/local/server/merged recovery and image storage
     remain atomic. V1 strict reconciliation remains supported. Rendered/live
     preview, secret references and Python-source transfer remain open in #20.

102. Added a read-only rendered source-preview page with production flow/canvas/
     UDT renderers and verified image assets. Explicit conflict choices can be
     downloaded; failed edits retain the last valid screen. Cached values require
     unchanged tag/connection definitions; changed alarms suppress old summaries.
     Sandboxed snapshots run no effects/actions, history or camera requests and
     add no screen acquisition demand. Permission/project changes clear private
     state. Staging and Apply remain separate. Secret references and Python-source
     ownership/transfer remain open in #20; continuous live preview is deferred.

103. Added opt-in source-v3 destination-only string-tag initial references.
     Export masks both snapshots and their base hash; validation/preparation and
     previews never resolve omitted values. Staging resolves from the current
     destination under the existing revision/transaction fence, with private
     recoveries and reference provenance. Missing/incompatible targets reject.
     V1/v2 wire compatibility remains; runtime credential storage and general
     secret providers are outside this scope. Python-source ownership/transfer
     remains open under #20.

104. Added explicit authored Python inventories for ordinary and worker handlers.
     Export/validation compile without imports or execution and preserve exact
     source bytes. A separate extract-python command creates a new review folder
     with module hashes and configuration provenance; it never replaces installed
     code or activates handlers. Configuration staging carries no Python payload.
     The scoped #20 authoring/preview/review-copy workflow is delivered; integrated
     IDE/live reload, dependency packaging and continuous live preview stay deferred.

105. Started #21 with version-1 project presentation settings: Standard/Dense/
     Touch flow density, bounded text scaling and station brand. Designer/runtime/
     source snapshots share the same context. Default canonical output remains
     unchanged to preserve old project appearance/source hashes; nondefault
     themes persist through full project/source saves. Status colors remain
     host-owned; freeform geometry stays fixed. Neutral surface packs and broader
     branding/fallback coverage remain open.

106. Added bounded Standard/Light neutral surfaces to #21 and verified real
     translated labels, source snapshots, and partial/unknown presentation
     fallbacks. Standard surfaces are omitted from canonical output even in
     existing nondefault themes, preserving earlier base hashes. Status colors,
     lock cues and authored canvas geometry/images remain unchanged. The built-in
     profile contract is delivered; external CSS packs and arbitrary branding/
     font/palette edits are outside this scope.

107. Started #22 with a read-only workflow-step indicator bound to an unscaled
     integer PLC tag. Bounded, unique codes and stable step IDs survive reorder
     and localization; UDT-relative binding uses existing acquisition rules.
     Unknown/bad/stale data clears the current highlight. No inferred completion,
     process command or tag write is introduced. Tabs/hidden-panel demand and a
     bounded grid data-source contract remain open; no grid SQL access added.

108. Added #22's first grid dataset: 1–200 typed scalar HMI tag rows with stable
     identities, 1–50 rows per page, per-row formatting/quality and localization.
     All configured rows share screen-rate acquisition; paging bounds rendering
     without new polls or writes. UDT expansion, source serialization/redaction
     and protected-route rejection are covered. Fixed Name/Value/Quality columns
     avoid unrestricted SQL/JSON query access. Tabs and broader dataset/column
     contracts remain open; existing live transport is unchanged.

109. Added canvas tab containers with stable panel partitions, designer preview,
     label/member editing, copy/duplicate/package remapping and localization.
     Manual keyboard activation preserves focus; inactive widgets unmount and
     unsent local edits reset. All panel tags retain shared screen acquisition.
     Canvas controls now render inside separate React component boundaries so
     stateful widgets can switch safely. Legacy container hashes remain stable.
     #22 remains open for broader grid contracts and further tab-state acceptance.

110. Added presentation-only page retention for grids inside tab containers.
     Hidden widgets still unmount and unsent value edits reset; only page numbers
     survive panel switches. Cache scope is screen/container/control, clears on
     structural changes/reload, and has a fixed entry bound. Same-named containers
     on different screens reset independently. No schema, acquisition or process
     action state is persisted. Broader widget-state/grid contracts remain in #22.

111. Completed #22's scoped built-in grid/tab/workflow contract with saved grid
     column labels/order and optional Units/Tag columns. Name/Value/Quality remain
     mandatory; unknown or missing-core definitions reject, with safe renderer
     fallback. Default column omission preserves existing source hashes. Typed
     scalar-tag datasets remain bounded and read-only; generic JSON/SQL providers,
     arbitrary types/sorting and retained unsent edits are separate future work.

112. Reproduced and fixed non-local HTTP startup failure from secure-context-only
     randomUUID calls. Viewer/editor/canvas/station identities now use a shared
     cryptographic v4 helper with stable formats and lazy viewer initialization.
     A real non-secure browser-origin fixture verifies startup/editing/session
     persistence; image previews report their remaining secure digest requirement
     without bypassing verification or changing the project. #15 station/native
     acceptance remains separate; pilot stays offline.

113. Separated browser recovery availability from server draft-save feedback so
     storage denial/fullness warnings remain visible. Added local-only retry and
     preserved unread startup copies under separate keys. Authenticated headless
     faults verify server saves, failed saves, exact JSON export and successful
     retention without HTTP retry or process writes; shared-helper contracts
     preserve existing record compatibility. #15 stays open for remaining
     runtime/station qualification; no PLC or endurance test was performed.

114. Reproduced the fresh recovery key's reload gap after a browser storage fault.
     Added a scoped tab-session reference so pending retained edits reopen in
     review, without automatic draft save or live Apply. Completed merge clears
     the selected copy without reopening or deleting the older unread original.
     Contracts reject foreign/malformed references and cover repeated denial and
     unavailable session storage; authenticated browser coverage proves reload,
     unchanged draft/active counters before review and explicit merge behavior.
     Copies remain discoverable in Revisions when session storage is unavailable.
     #15 remains open; pilot stays offline with no PLC or soak testing.

115. Reproduced silent omission of unreadable browser recovery copies in Revisions.
     Shared scanning now reports incomplete enumeration/reads, retains readable
     copies for review and distinguishes storage failure from an empty list.
     Browser feedback stays separate from server history and clears after explicit
     refresh. Contract/browser tests cover partial/total failure, scope, healthy
     copy review, unchanged revisions and independent server copies. Existing
     reload/merge/history workflows remain compatible; #15 stays open and pilot
     remains offline. Corrupt-record repair and station acceptance are deferred.

116. Reproduced silent browser-copy cleanup failure after a successful Revisions
     merge. Added separate saved-draft/cleanup feedback and explicit local retry
     without replaying merge or Apply. Cleanup compares the current record with
     the reviewed snapshot, preserving changed/malformed copies. Unit/browser
     coverage verifies read/remove denial, persistent feedback, no repeated merge,
     unchanged live revision and preservation of edits made during review. The
     browser comparison is best effort across tabs; #15 remains open, pilot
     offline, with no PLC or endurance testing.

117. Applied guarded cleanup to the main editor and extracted shared recovery
     cleanup feedback for editor/Revisions. Reproduced the editor's missing
     cleanup-specific warning after merge. When an older copy must be preserved,
     subsequent edits use a separate key and tab-session reference rather than
     overwriting it. Browser tests verify removal denial and changed-copy
     preservation, pending edits after merge, local-only retry, reload/export,
     one merge and unchanged live revision. Existing recovery contracts remain
     compatible. #15 stays open; pilot offline, no PLC or soak testing.

118. Reproduced recovery import accepting invalid revision/envelope data into
     review. Extracted bounded file/envelope decoding from the history component,
     with distinct size/read/JSON feedback, positive safe-integer revisions and
     current-project identity checks. Legacy ID-less exports remain supported;
     extra metadata does not enter strict Python recovery/merge requests. Schema
     parity and browser tests verify invalid imports never preview, valid imports
     remain review-only, and existing copies/revisions stay unchanged. Python owns
     full project validation; #15 stays open and pilot remains offline.

119. Reproduced overlapping recovery imports continuing after a newer selection.
     Extracted a shared file/server-copy review loader with latest-request ownership
     and ignored stale results/errors. Browser selection, close, accepted merge,
     account/permission change and unmount invalidate pending results. File input
     resets immediately without an older handler clearing a newer selection.
     Deterministic completion-order tests and a delayed-file browser regression
     verify latest selection/export, closed-review behavior and unchanged revisions.
     This governs read results, not merge cancellation; #15 stays open, pilot offline.

120. Reproduced older history refresh success/error replacing or blocking a newer
     healthy view. Added request ownership for the combined history/recovery/project
     read; stale success and failure cannot update lists, comparison generation or
     availability feedback. Context changes/unmount invalidate pending results.
     Browser regressions preserve newest rows, restore reason, staging availability
     and revision counters without writes; current failures still retain data and
     block staging. #15 remains open and pilot offline; no PLC or soak testing.

121. Reproduced a renderer crash from a malformed revision comparison. Added a
     focused comparison reader/validator for revision/scope, safe draft counters,
     export project envelope and rendered change values. Unconfirmed comparisons
     show independent retry feedback and expose no staging/export actions; valid
     retries retain the restore reason. Actual SQL/HTTP-to-JavaScript and browser
     regressions cover both scopes, malformed rows, mismatches, nullable values
     and unchanged revisions without writes. Python owns full project validation;
     #15 remains open, pilot offline, no PLC or soak testing.

122. Reproduced a merge-review renderer crash from malformed conflict data. Added
     a shared API preview reader/validator for consumed project/change/conflict
     fields, safe counters, unique paths, submitted choices and completion coherence.
     Invalid previews expose no merge action while retaining export and local
     recovery options; valid refresh retains the reason. SQL/HTTP-to-JavaScript
     and browser tests cover unresolved/resolved choices, malformed replies and
     unchanged revisions. Python recomputes merges; #15 open, pilot offline,
     no PLC or soak testing.
     Next bounded runtime follow-up: investigate the Windows socket-reset callback
     logged during browser connection close. The next workflow completed, but
     transport cleanup acceptance is not established by this run.

123. Investigated the Windows close callback with bounded offline evidence. A
     controlled installed-code reference confirms shutdown reset can skip cleanup;
     both native default/selector loops passed six reset/two graceful cases with
     follow-up HTTP and no tracked sockets/protocols left open. The rare original
     network trigger did not recur and remains unresolved. Added explicit source
     `--http-loop selector` using a supported owned runner, keeping auto default
     unchanged and documenting Windows limits. Runner/launcher/worker regressions
     pass. Frozen/managed option qualification and default-loop remediation remain
     open in #15; no PLC, load or soak testing.
     Official CPython 3.14.11 source has the targeted cleanup guard. Next qualify
     a patched runtime against the finite probe before any package/runtime update;
     no installed interpreter was replaced in this increment.

124. Qualified an isolated official Python 3.14.11 x64 candidate by published
     archive hash and PSF signatures, without replacing installed Python/.venv.
     Added a retained-report transport diagnostic: baseline 3.14.3 fails injected
     reset cleanup, candidate passes. Candidate default Proactor loop passes the
     eight-case native probe with follow-up HTTP and zero tracked open resources;
     55 focused source/runtime/worker/schema tests and source self-check pass.
     Archive, reports and verified restore instructions survive scratch deletion.
     Next qualify a patched frozen/managed OpenHMI build, then target station;
     original rare trigger not reproduced, #15 open, no PLC or soak testing.

125. Built clean-source 314a208 with full official Python 3.14.11 and unchanged
     pinned dependency versions. Both frozen formats pass actual parent/worker
     reset cleanup, direct/managed extended worker workflows and empty-job exit;
     packaged baseline, private install/update/rollback and managed graceful/
     forced/reopen integrity checks pass. Added opt-in verifier transport identity
     and early builder patch-level gate. Retained artifacts/inputs/evidence survive
     scratch deletion. Candidate record separates source/build/tooling identities;
     public release and installed runtimes unchanged. Next release verification/
     promotion and offline station review; #15 open, no PLC or soak testing.

126. Published separate Alpha 2 from clean 46ac70e with Python 3.14.11. Rebuilt
     browser/ZIP/standalone, then reran all four worker/transport launch cases,
     package baseline, standalone edit/alarm/console stop, manager install/update/
     rollback and managed lifecycle/SQL integrity. Six headless operator/designer
     workflows, 42 focused tests and the native disconnect probe pass. All four
     public asset downloads match local hashes; Alpha 1 remains available. Retained
     108-entry evidence archive/specs/inputs; README links updated. Next offline
     target-station review when available; #15 stays open, no PLC or soak acceptance.

127. Added #23's optional local grid search over configured/translated row names
     and logical tags, with match counts, no-match feedback and first-page reset.
     All tags retain screen demand; values/quality never change match membership.
     False/default settings preserve legacy hashes; true survives actual palette,
     SQL/source and UDT contracts. Browser checks cover stale quality, Unicode,
     paging/tab return and live row/enable changes without writes or draft saves.
     Corrected baseline model compatibility gaps: ThemeProfile legacy export and
     missing grid/workflow family test coverage. 36 focused tests, two browser
     workflows plus the extended grid case and asset/repo checks pass. Source
     feature only; Alpha 2 assets unchanged. Pilot stays offline, no PLC or soak.

128. Added #24's optional grid Name/Tag sorting: numeric-aware translated labels,
     stable configured-order ties, ascending/descending/original cycle and visible/
     accessible direction cues. Search/paging compose locally, quality and screen
     demand remain unchanged, and hidden columns/options/tab return reset the sort.
     Browser-rejected locale codes fall back to English without a renderer crash.
     Strict saved true/default-false hash contracts, actual checkbox/SQL/source/UDT
     round trips and 37 focused tests pass; three headless workflows plus extended
     column/option/locale checks pass. README/guide updated; Alpha 2 unchanged.
     General data/value sorting remains separate; pilot offline, no PLC or soak.

129. Added #25's optional local grid snapshot CSV: all matching rows across pages
     retain current sort/visible columns, translated formatting, explicit quality,
     UTC sample/export times and clipping status. Stale/unavailable values are
     blank; CSV quotes/Unicode and spreadsheet-formula escaping are covered.
     Extracted shared grid reading/CSV modules; no server query or new acquisition.
     Strict true/default-false hash and actual palette/SQL/source/UDT contracts,
     38 focused tests and four headless workflows pass, including real downloads
     and preparation-error recovery without writes/saves. README/guide updated;
     Alpha 2 unchanged. Cached snapshot only, pilot offline, no PLC or soak.

130. Added #26's all-configured-row quality summary so paging/search cannot hide
     unavailable rows. A separate read-only component lists translated row names
     and quality categories from cached data, counts aliases as rows and updates
     through wrong-type/stale/runtime-loss/recovery states. Review retains healthy
     focus return and closes on row-identity changes or grid removal. Saved schemas,
     demand, values and project revisions stay unchanged. 39 focused tests and five
     headless workflows pass, plus live-edit/dialog teardown checks. README/guide
     updated; source only, Alpha 2 unchanged, no PLC or soak acceptance.

131. Continued #27's frontend separation: grid row/option editors now have a
     canonical module with identical compatibility exports, while focused hooks
     own search/sort/page and local CSV-feedback lifetimes. Renderer composes these
     without saved/API/default changes. Field bodies compare unchanged; 39 focused
     contracts and five headless grid workflows pass, plus explicit stale CSV-
     feedback clearing after search changes. README/architecture/authoring guide
     updated. Alpha 2 unchanged; pilot offline, no PLC or soak qualification.

132. Continued #28's readout separation: time/duration rendering now has its own
     module and pure UTC conversion is shared directly with edit controls. Legacy
     exports retain identity; moved bodies, saved/API/default contracts unchanged.
     New UTC/quality/duration contracts agree with Python's maximum and prove the
     read-only bundle excludes edit/write/security modules. 23 focused tests and
     the secured UTC-entry/time-readout browser workflow pass. README/architecture/
     authoring guide updated; Alpha 2 unchanged, no PLC or soak acceptance.

133. Continued #29's readout separation: LED glyphs/rendering now have a focused
     canonical module, imported directly by the extension SDK, with identical
     legacy exports. Bodies/styles/extension schemas/defaults unchanged. New
     contracts compare canonical/SDK output and cover precision, negative zero,
     range/overflow/quality/localization plus a read-only bundle boundary. 35
     focused tests and the maintained LED canvas/Apply workflow pass. Docs updated;
     Alpha 2 unchanged, source/offline evidence only, no PLC or soak acceptance.

134. Continued #30's annotation separation: static label/symbol rendering and
     catalog now have a canonical module with identical legacy exports. Bodies,
     styles, defaults and schemas unchanged; shared conditional bindings retain
     ownership. New contracts cover catalog/Python enum parity, style/rotation/
     Unicode round trips, escaping and no live/edit/write bundle dependency. 36
     focused tests and the canvas drag/save/Apply/highlight workflow pass. Docs
     updated; Alpha 2 unchanged, no PLC or soak/native-display acceptance.

135. Completed #31's readout-family boundary: unchanged progress rendering now
     belongs to existing process-controls, with canonical palette import and
     identical legacy export. Small cached scalar/quality readouts remain together.
     New contracts cover schema/serializer identity, normalized/clamped scale,
     out-of-range/invalid-range/quality/localization and no editor/write back-edge.
     34 focused tests and the secured entry/progress workflow pass. Docs updated;
     Alpha 2 unchanged, source/offline only, no PLC or soak/native acceptance.

136. Completed #32's remaining server route delegation: browser document/static
     registration now has a focused owner, preserving server lifecycle/resource
     composition. Baseline comparison confirms identical OpenAPI, 81 route entries,
     index AST and 19 representative GET/HEAD responses. All thirteen page paths,
     static/404/context/schema and canonical asset-failure cleanup checks pass;
     19 focused tests plus designer/operator browser workflow pass. Docs updated;
     Alpha 2 unchanged, source/offline only, no PLC or soak/native acceptance.

137. Delivered #33's canvas boundary: surface rendering is separate from editor
     selection/drag/history/upload, with explicit adapter and compatible exports.
     Shared object/image helpers have pure owners. Moved surface/helpers and
     remaining editor/initial-layout bodies compare unchanged. 23 focused contracts
     and four browser workflows pass: background/overlap/containers, runtime fit/
     trend cursor, zoom marquee and tab state. Direct surface excludes editor/image
     picker/API dependencies; docs updated. Alpha 2 unchanged, no PLC or soak.

138. Delivered [#34](https://github.com/votecoffee/OpenHMI/issues/34)'s historian
     export panel separation from PLC engineering settings. Component and remaining
     engineering bodies compare unchanged; independent bundle excludes engineering
     and canvas modules. Ten focused contracts and three browser workflows pass
     for recorded/retired tags, UTC bounds, malformed search and project-pinned
     bounded/complete CSV. README/ownership/coverage updated. Alpha 2 unchanged;
     no PLC or soak.

139. Delivered [#35](https://github.com/votecoffee/OpenHMI/issues/35)'s tag manager
     and pure catalog separation. Browsing/filtering, selection guards, local
     scalar/UDT creation and tag rows have a focused owner; faceplates share the
     member editor. Runtime/source snapshots import the pure catalog directly,
     with legacy export identity retained. Eight focused contracts and four
     browser workflows pass, including saved false/zero/Unicode/nested UDT values,
     delayed browse, faceplate/runtime and source snapshots. Docs updated; source
     only, Alpha 2 unchanged, no PLC or soak.

140. Delivered [#36](https://github.com/votecoffee/OpenHMI/issues/36)'s remaining
     engineering settings separation: commands, screens, connections, faceplates
     and history have focused panels with a shared draft edit hook. The shell is
     a stateless dispatcher; moved JSX/callback bodies match the baseline. Eight
     contracts pass, including direct/dispatcher rendering, strict metadata round
     trips and per-panel graphs. Five browser workflows pass for no-code commands,
     draft ID/duplicate checks, metadata, faceplates, history and delayed browse.
     Docs updated; Alpha 2 unchanged, offline source only, no PLC or soak.

141. Delivered [#37](https://github.com/votecoffee/OpenHMI/issues/37)'s trend
     separation: pen editing, pure sample calculations and SVG trace/timeline
     rendering have focused modules. Legacy editor identity, moved bodies and
     remaining polling/capture/runtime bodies are preserved. Twelve focused tests
     pass, including saved trend/recording fields, quality gaps, heartbeat expiry,
     extreme scaling, interpolation, Boolean steps and shared harness regression.
     Five browser workflows pass for editing/scales/lanes, sparkline quality,
     heartbeat gaps, source recovery/no replay and fit-width cursor alignment.
     Docs updated; Alpha 2 unchanged, offline source only, no PLC or soak.

142. Delivered [#38](https://github.com/votecoffee/OpenHMI/issues/38)'s machine
     control separation: field editors and read-only state/bitfield/stack/
     permissive rendering no longer depend on protected mode writes. A compatible
     facade preserves all nine exports; palette imports use canonical owners.
     Moved bodies match baseline. Eleven focused contracts and two browser
     workflows pass for saved fields, localization/quality/ranges, mode security,
     revisions and feedback. Corrected an older synthetic tag response to include
     required project identity. Docs updated; Alpha 2 unchanged, no PLC or soak.

143. Delivered [#39](https://github.com/votecoffee/OpenHMI/issues/39)'s chart
     runtime separation: pie, XY and bar/radar have focused modules with pure
     shared formatting/range/color helpers. Legacy renderer/editor/graphic exports
     and stylesheet behavior remain supported; moved bodies match baseline. Nine
     focused contracts and the complete chart drag/drop/save/Apply/bad-data browser
     workflow pass. Cases include saved axes/precision, mixed quality, negative
     bars, invalid ranges and zero/negative/large pie totals. Docs updated; source
     only, Alpha 2 unchanged, no PLC or soak.

144. Delivered [#40](https://github.com/votecoffee/OpenHMI/issues/40)'s image
     authoring/runtime separation. Upload/state editors and static/state/motion
     renderers have separate owners; runtime imports pure image references,
     excluding picker/upload/API dependencies. All seven legacy exports and moved
     bodies remain compatible. Five focused contracts and two browser workflows
     pass for saved image metadata, localized text, geometry, quality, upload and
     reuse across controls/backgrounds. Docs updated; source only, Alpha 2
     unchanged, no PLC or soak.

145. Delivered [#41](https://github.com/votecoffee/OpenHMI/issues/41)'s input
     authoring separation: choices and UTC limit fields share a pure authoring
     module, with compatible old exports and canonical palette imports. Moved
     field and remaining protected runtime bodies match baseline. Seven focused
     tests and the secured input browser workflow pass, including actual field
     callbacks, strict typed choices/repair/capacity, Unicode/empty values, UTC
     endpoints and backend allowlist/date/rebound checks. Existing date parsing
     policy retained. Docs updated; source only, Alpha 2 unchanged, no PLC or soak.

146. Delivered [#42](https://github.com/votecoffee/OpenHMI/issues/42)'s alarm
     settings and pure project metadata separation. The legacy metadata helper
     export remains identical; app imports its canonical owner. Alarm fields have
     a focused panel while the wrapper retains language state/translation work
     across tab visits. Moved and remaining language bodies match baseline. Eight
     focused tests and both language/alarm browser workflows pass, including
     unfinished-language retention, configured flags, guidance and acknowledgement.
     Docs updated; source only, Alpha 2 unchanged, no PLC or soak.

147. Delivered [#43](https://github.com/votecoffee/OpenHMI/issues/43)'s translation
     separation: UI messages and project text-key enumeration have pure owners.
     Legacy catalog identity, exact text/order and editor/provider/selector bodies
     are retained. Five focused tests pass across production palette controls on
     overview/secondary screens, tab captions, alarm guidance, all UI keys and
     translated saved-project round trips. Three browser workflows pass for flags,
     shared tab state, localized login/keypad/Unicode entry and alarm guidance.
     Docs updated; source only, Alpha 2 unchanged, no PLC or soak.

148. Delivered [#44](https://github.com/votecoffee/OpenHMI/issues/44)'s localization
     core/selector separation. Canonical consumers share one provider context;
     facade preserves all seven exports. Core/selector bodies and 36 production
     callers match baseline apart from imports. Seven focused contracts and four
     browser workflows pass, including mixed legacy/canonical context, fallbacks/
     interpolation, flags/focus/persistence, localized entry, alarm guidance and
     RTL direction across reload. Core/readout graph excludes the menu. Docs
     updated; source only, Alpha 2 unchanged, no PLC or soak.

149. Delivered [#45](https://github.com/votecoffee/OpenHMI/issues/45)'s security
     separation: pure access rules, shared context/current-user/locks, login and
     administration have focused owners. Eight legacy exports, rule/UI bodies and
     18 caller bodies remain compatible. Seven distinct focused tests and four
     browser workflows pass for actual sessions, groups/inspection, context/
     events, admin reads, revocation/recovery, login/lock legends and synthetic PLC
     identity station behavior. Fixed duplicate test collection. Docs updated;
     source only, Alpha 2 unchanged, no PLC or soak.

150. Delivered [#46](https://github.com/votecoffee/OpenHMI/issues/46)'s recovery
     review separation: merge dialog, cached change presentation and local JSON
     download have focused owners with compatible old exports. Moved bodies,
     remaining history listing and app caller match baseline. Nine focused tests
     and four browser workflows pass for values/table limits/export cleanup, SQL
     preview/comparison/imports, malformed previews, conflict recovery after reload,
     review-only imports and staged rollback/Apply. Docs updated; source only,
     Alpha 2 unchanged, no PLC or soak.

151. Delivered [#47](https://github.com/votecoffee/OpenHMI/issues/47)'s recipe
     authoring separation: content/parameter composition and policy fields have
     focused stateless panels. Workspace retains draft/reason/approval/load/busy
     ownership; moved JSX and remaining workspace match baseline. Simulator permit
     request construction uses the API owner with existing role/type/simulator
     restrictions. Thirteen focused tests, an expanded error/no-replay check and
     four browser workflows pass for policy conflicts, retained edits, image,
     same-person approval and independent production copy. Docs updated; source
     only, Alpha 2 unchanged, no PLC or soak.

152. Delivered [#48](https://github.com/votecoffee/OpenHMI/issues/48)'s recipe
     review presentation separation: revision actions and change-history table
     have stateless owners, with workspace role/state/API ownership preserved.
     Moved JSX and remaining workspace match baseline. Nine focused tests pass,
     including 2,240 action/gate combinations from SQL-backed revision workflows
     and actual audit rendering. Browser security delegation, dirty-library
     recovery and same-person approval/image/production-copy checks pass. Docs
     updated; source only, Alpha 2 unchanged, no PLC or soak.

153. Published [Alpha 3](releases/v0.1.0-alpha.3.md) from clean source
     `698bf37`. The Windows EXE and portable ZIP include the live-grid additions
     and refactors through checkpoint 152. The browser build, 40 targeted tests
     and three packaged checks passed. All four public assets matched local
     checksums. Target-station and controller commissioning remain open.

The current control/router/driver/schema-store and live-snapshot separation baseline is delivered.
Recipe HTTP separation, current JSON/download checks and fixed offline candidate,
process/browser, managed-stop and bounded watchdog qualifications are delivered.
The offline candidate acceptance handoff is delivered. The pilot remains offline.
The focused contributor/review workflow in [#16](https://github.com/votecoffee/OpenHMI/issues/16) is delivered.
The scoped Python worker increment [#17](https://github.com/votecoffee/OpenHMI/issues/17) is delivered.
Portable controls/faceplates [#18](https://github.com/votecoffee/OpenHMI/issues/18) are delivered.
The reviewed control-extension registry, two references and conformance fixture
are delivered under [#19](https://github.com/votecoffee/OpenHMI/issues/19).
Future registrations must use these contracts and retain strict saved schemas.
The initial [configuration source CLI](project-source.md) is delivered under
[#20](https://github.com/votecoffee/OpenHMI/issues/20), with revision/base-checked
draft staging and preserved Apply/authorization/audit ownership. The two-clone
Git/clean-checkout workflow is proven locally, with explicit source-v2 three-way
data previews and choices plus last-valid rendered snapshots and scoped
destination-only initial references. Authored Python inventories and explicit
review-copy transfer are delivered. Continuous live source preview, integrated
IDE/live reload and multi-file dependency packaging remain deferred; the snapshot
page intentionally does not operate controls.
Follow the planned-extension sequence above for the remaining contract and palette work.
Prioritize reproducible rehearsal failures over additional drills without a
concrete gap. Preserve fixed archive identities,
uncertain-operation evidence and resource/transport ownership. Controller,
target-account/station, physical console/display and endurance acceptance remain
deferred.

Each increment must pass relevant regression tests and contract checks before
publication. See [module boundaries](architecture.md#module-boundaries-and-compatibility-checks).
