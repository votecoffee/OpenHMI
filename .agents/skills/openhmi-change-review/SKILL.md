---
name: openhmi-change-review
description: Review an OpenHMI change against its scoped acceptance criteria, module ownership, regression evidence and compatibility limits.
---

# OpenHMI change review

Read the issue brief and candidate diff, then use the compact
[review record](../../../docs/contributor-workflow.md#review-record).
GitHub issues hold task status; do not create a second board or task-state file.
Review may be performed in the same chat; no separate model or agent is required.

Trace a reported symptom to its owning layer using
[module boundaries](../../../docs/architecture.md#module-boundaries-and-compatibility-checks).
Inspect production callers and the actual test boundary. A successful fake
transport test is not evidence that a driver speaks the vendor protocol; a
Pydantic payload check alone does not cover HTTP path/query parsing or SQL policy.
For controls, consult [contract coverage](../../../docs/contract-coverage.md)
and the [authoring guide](../../../docs/extending-controls.md).

Rerun relevant checks when feasible and distinguish checks you ran from supplied
logs or historical results. Record commands, source identity, result and limits.
Investigate failures; do not rerun until green without explaining the cause.
For ordinary docs-only work, check links, commands and scope without launching
application, controller or endurance tests.

Assess saved-project defaults/migrations, API and import compatibility, tag
quality, write targets, authorization and uncertain-operation ownership where
affected. Findings need a concrete trigger, consequence and file/symbol evidence.
Map each acceptance criterion to met, partial, unmet or explicitly deferred.
Keep a defect unresolved when the required contract is still broken; do not
close it merely because an unrelated follow-up was opened.

Use the existing authorized branch and publishing convention. Stage named paths,
preserve unrelated index/worktree changes, and do not add approval gates or
automatic CI triggers. A review skill does not grant new publishing authority.
Follow the [source-credit policy](../../../docs/contributor-workflow.md#source-credit).
