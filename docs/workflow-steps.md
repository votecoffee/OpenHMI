# Workflow-step indicator

Drag **Workflow steps** onto a screen and select an unscaled integer PLC step
tag. Add 2–32 steps, each with a unique signed-DINT code and label. Choose a
horizontal or vertical layout. Step order controls presentation; moving a step
retains its identity and translation. The active code highlights exactly one row
with a border, arrow, Current text and `aria-current="step"`.

This control reports position only. It does not infer that earlier steps completed,
advance a sequence, write a tag or execute a command. Clicking a step has no
process effect. Machine sequencing and interlocks stay in the PLC. The numeric
stepper remains a separate protected edit control.

Unknown codes show an explicit message without choosing a default row. Missing,
wrong-type, fractional, stale or disconnected data removes the current highlight
and uses the existing quality indicator. Its quality-inspection popup is read-only.
One bad workflow binding does not hide healthy controls. Normal visibility and
condition bindings, screen-rate acquisition and UDT-relative tags apply.

Labels use the project localization service; translation keys are
`control.<control-id>.step.<stable-step-id>`. The designer's Languages tool lists
these labels. Saved settings and ordering travel through canonical project/source
serialization. Older runtimes without the new control kind reject it explicitly.
Review dense freeform fit and operator-display dimensions as usual.

Design inspiration: Sergio Gallegos's OpenWebHMI
[multi-step indicator](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/Stepper.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: a separate workflow
indicator with stable step identities and orientation. Independently implemented;
no code/text copied. OpenHMI uses explicit integer PLC codes, per-binding quality
and no inferred completion or first-step fallback.

`test_workflow.py` covers strict models, real palette/serializer/field callbacks,
rendered quality/localization, UDT acquisition references and SQL/HTTP binding and
write rejection. The headless browser fixture covers add/remove/reorder, translated
labels, unknown/stale/recovered samples and no control/action/command requests.
Fixtures are offline/synthetic; no controller or physical-display acceptance implied.
