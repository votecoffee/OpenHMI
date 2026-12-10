# Focused contributor and review workflow

Use one scoped brief and one evidence-based review for a cohesive change. The
GitHub issue is the canonical task-status record; this guide supplies reusable
prompts, not another task board. Small fixes may put the brief and review directly
in the issue or commit description. Existing user authorization, branch and
publishing instructions still apply.

Repository skills are available for
[control authoring](../.agents/skills/openhmi-control-authoring/SKILL.md),
[change review](../.agents/skills/openhmi-change-review/SKILL.md) and
[release verification](../.agents/skills/openhmi-release-verification/SKILL.md).
Tools that discover `.agents/skills` can select them by name; other tools and
human contributors can read the linked entrypoints directly. No global skill
installation, model assignment or parallel-agent workflow is required.

## Scoped brief

Record these points before substantial implementation, reusing an existing issue
where it already covers the work. Scale the detail to the change.

- **Outcome:** the operator/contributor problem and a concrete before/after case.
- **Boundary:** affected contracts and owning modules; explicit non-goals and
  compatibility promises. Preserve Python/pycomm3, no-code HMI authoring and the
  PLC's machine decisions unless the user changes that direction.
- **Acceptance:** observable criteria, each paired with the intended proof and
  layer. State whether data, transport or identity is mocked.
- **Decision:** source references and why the chosen layer resolves the cause;
  capture a material tradeoff without retaining abandoned research verbatim.
- **Limits:** relevant uncertainty, migration/recovery implications, and deferred
  station, domain, controller or operator-display acceptance.

For a control field, acceptance should cover actual nondefault serialization,
binding and UDT behavior, per-binding quality, edit limits, protected writes,
localization and runtime interaction where affected. Follow
[Extending controls](extending-controls.md) rather than duplicating its file list.
For other changes, use [module boundaries](architecture.md#module-boundaries-and-compatibility-checks)
and [contract coverage](contract-coverage.md) to select meaningful checks.

## Review record

Write a compact record with enough evidence for someone outside the chat:

```text
Candidate: source commit or exact diff; issue and intended outcome.
Cause and ownership: production symbols/callers; why this layer is appropriate.
Verification: commands actually run, results and relevant environment/fixtures.
Acceptance: each criterion -> met / partial / unmet / deferred, with evidence.
Findings: trigger, consequence, severity and source location; required correction.
Limits: what the checks do not establish and the relevant follow-up issue.
Disposition: ready within stated scope, needs correction, or evidence incomplete.
```

Distinguish personally rerun checks from supplied or historical evidence. Do not
claim independent review if the same author performed it. A same-chat review is
useful but does not create a second reviewer. No fixed section count or model
role is required when the information is already clear.

Inspect what tests actually exercise. A simulator that accepts a private JSON
protocol cannot establish EtherNet/IP compatibility. For edits, test the bound
target and denial/limit behavior rather than only the rendered control. A
serializer fixture should call the production helper; an HTTP contract should
reach actual path/query/model validation, and persistence claims need SQL-backed
evidence. Hardware gaps remain explicit even when offline tests pass.

Run relevant checks locally, then broaden only for a failure or unresolved risk.
Docs-only changes need link/command/scope checks, not a runtime test campaign.
Do not add automatic paid CI, PLC access or endurance tests to this workflow.
Use [release verification](release-verification.md) when publishing binaries.

Stage named paths and inspect the staged diff. Preserve unrelated work and
existing index entries; never clear the whole index to prepare a commit. In an
authorized publishing task, commit/push cohesive verified increments and confirm
remote identity and clean task state. Do not force-push shared history. Update
the canonical issue with the actual commit, proof and remaining limitations;
close only the scope whose acceptance criteria are satisfied.

Keep useful private evidence and reproduction/recovery notes in ignored `.local`.
Retain needed results outside disposable scratch and verify retained copies
before removing only positively owned completed material. Do not retry cleanup
that was blocked by policy or remove shared/uncertain files.

## Source credit

This workflow uses design ideas from Sergio Gallegos's
[OpenWebHMI review skill](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/.agents/skills/openwebhmi-merge/SKILL.md)
and [review template](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/agents/review-template.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: scoped acceptance,
source-backed review and explicit validation limits. The OpenHMI skills and
templates are independently written for this Python/web codebase; no external
code or template text was copied. OpenWebHMI's agent roles, Rust test matrix,
task-board state and push policy are not adopted.

For subsequent roadmap implementations, record the exact source/revision here or
in the feature's documentation and add specific credit in README Contributing.
Distinguish design inspiration from adapted code/text. Before adapting material,
review its source-specific license and preserve required notices; a general
README acknowledgment is not a substitute for those obligations.
