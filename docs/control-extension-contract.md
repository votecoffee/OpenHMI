# Reviewed control-extension contract

Contract v1 has two reviewed registrations: Numeric Stepper and LED Display.
Their palette factories in `frontend/extensions/` import only the public
`frontend/control-extension-sdk.jsx`. This is a build-time registration boundary
with public Python metadata/validation APIs. Saved projects contain requirements
and properties; installation and third-party discovery are separate future policy.

## Contract and ownership

`openhmi.control_extensions.control_extension_contracts()` lists independent
manifest data and the actual strict Pydantic saved-property JSON schemas.
`control_extension_contract(kind)`, `validate_control_extension(kind, properties)`
and `control_extension_dependencies(kind, properties)` provide focused lookup,
normalization and ordered tag dependencies. Existing Numeric Stepper helper names
remain supported. The
manifest identifies contract version, registration revision, saved kind,
designer component, tag-bearing fields, write targets, required host services,
control-specific inspector fields and stable defaults. The latter are verified
against the actual palette callbacks and canonical schema.
`validate_numeric_stepper()` applies canonical defaults and rejects unknown
properties. `numeric_stepper_dependencies()` lists nonempty tag references,
deduplicated in declaration order; it creates no subscriptions or tag reads.

The browser SDK validates the reviewed manifest before accepting the factory's
fields, defaults and renderer. Unknown identities, contract versions, revisions,
components or altered dependencies stop registration with an explicit error.
The reference factory receives host-provided field builders and catalog data.
Its runtime adapter delegates to existing numeric editing: quality, security
groups, localization, touch entry, tag-derived limits and protected writes retain
their existing owners. UDT expansion and subscription demand remain host-owned.

| Registration | Saved kind / identity | Custom field | Write target |
| --- | --- | --- | --- |
| Numeric Stepper | `stepper` / `openhmi.numeric-stepper` | `step`, default 1 | `tag`, through protected value writes |
| LED Display | `led_display` / `openhmi.led-display` | `digits`, default 5 | None; read-only |

Descriptors are explicitly registered in `control_extension_registry.py` and
`control-extension-registry.mjs`. Python/browser parity tests detect drift.
The browser registry is deeply frozen; Python callers receive independent data.
Runtime compatibility checks and legacy normalization use shared lookup for both
controls. Factories still register through explicit palette imports; a descriptor
alone cannot install a control. New kinds require a reviewed canonical model,
union/serializer registration and conformance coverage. The registry never reads
an import path or executable factory from project data.

Saved controls carry an explicit requirement, for example:

```json
"extension": { "id": "openhmi.numeric-stepper", "contract_version": 1, "revision": 1 }
```

Both registrations support only unversioned legacy data to their own revision 1.
This preserves configured values; omitted `step` or `digits` retain historical
defaults of 1 and 5 respectively. Repeated migration is idempotent. Explicit requirements are never replaced
or downgraded: unknown IDs, future versions/revisions, null, missing requirement
fields and extra fields fail canonical validation. No numbered-revision migration
exists yet. Canonical validation performs the data-only migration on every
control position, including secondary screens and faceplates. The browser's
public `migrateControlExtension(kind, properties)` enforces the same requirement;
`migrateNumericStepper()` remains supported. Neither mutates
the supplied control.

Save and package import persist the requirement. An old SQLite project can be
opened without rewriting its source just to add metadata; the requirement is
normalized on validation and browser conversion, then persisted on the next
save. An incompatible database is refused before project migration. Existing
older OpenHMI builds that do not recognize this field cannot read new pinned
controls; retain a pre-upgrade backup for rollback to those builds.

An incompatible requirement that reaches the renderer shows a local unavailable
warning with no edit actions. Other valid controls continue rendering. Browser
conversion preserves explicit incompatible data for the warning and server
rejection, rather than silently downgrading it. Opening/importing never discovers,
downloads, installs or imports extension packages. Unknown saved kinds and extra
properties remain invalid under the canonical project schema.

## Conformance and remaining work

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_extension_registry tests.test_control_extensions tests.test_frontend_contract -v
npm.cmd run build
npx.cmd playwright test tests/browser/stepper.spec.mjs
```

The fixture uses the actual palette, serializers and runtime renderer against
Python models and a reopened SQLite store. It covers default, edited and legacy
properties; Unicode and zero decimals; independent metadata; declared dependencies
and relative UDT expansion; invalid registrations; and saved/reopened values.
The headless stepper scenarios exercise designer edits, live apply,
bounded decimal entry, stale-limit feedback and signed-out write blocking with
synthetic data. A second scenario independently injects an unsupported Stepper
revision and a missing LED identity into same-project snapshots: healthy controls
stay live, each warning recovers on a
supported requirement, and no control write or browser exception occurs. HTTP
tests verify save/export/import preservation and unchanged state on rejection;
a SQLite test verifies an incompatible source is not rewritten when opening fails.

The reviewed-registry foundation in
[#19](https://github.com/votecoffee/OpenHMI/issues/19) is delivered for these two
controls. Broader
property editors and arbitrary new control kinds still require reviewed changes
to the canonical model union and serializer. Installation/discovery policy is
separate. These source checks do not qualify a Windows executable or live PLC.

## Design credit

Inspired by Sergio Gallegos's OpenWebHMI
[component types](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/types.ts)
and [explicit registry](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/registry.ts),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: describe defaults,
properties, bindings and rendering together, and register reviewed controls
explicitly. OpenHMI's schema, SDK and fixture are independently written;
no external source was copied.
