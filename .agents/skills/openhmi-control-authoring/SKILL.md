---
name: openhmi-control-authoring
description: Add or change OpenHMI controls, palette fields, saved properties and bindings while preserving Python/browser contracts and protected operator actions.
---

# OpenHMI control authoring

Use the [contributor workflow](../../../docs/contributor-workflow.md) for the
scoped brief and evidence record. Read [Extending controls](../../../docs/extending-controls.md)
before choosing files; it owns the detailed registration and serialization steps.

Trace the saved Pydantic model, actual palette callbacks, both serializer
directions, binding validation and renderer before editing. An inspector field
does not automatically persist. Preserve nondefault values, false, zero, empty
text, Unicode and numeric-looking strings. Keep canonical and legacy exports
identical where compatibility is promised.

For tag-bearing properties, check relative UDT expansion on both sides and
acquisition demand, including limit tags, secondary screens and nested fields.
Render bad/stale/missing quality per binding without suppressing healthy data.
Keep transport outside controls and demand aggregation in the driver scheduler.

Operator edits use existing audited routes, security/group checks, revision
guards, configured or tag-derived limits and touch entry. Resolve the actual
write target; never substitute a hardcoded fallback tag or retry an ambiguous
write. Preserve localization, Noto sizing and high-performance HMI status cues.

Select checks from [contract coverage](../../../docs/contract-coverage.md).
Exercise production callbacks/serializers against real models and relevant
SQL-backed routes rather than duplicating request builders in tests. Include a
nondefault saved round trip and a focused interaction check when behavior changes.
Use the brief's observable acceptance criteria to decide coverage; document
unproved hardware/display behavior separately. Do not start PLC or soak work.

For attribution, follow the [source policy](../../../docs/contributor-workflow.md#source-credit).
