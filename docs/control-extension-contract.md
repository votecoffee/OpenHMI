# Reviewed control-extension contract

The initial contract v1 registration is Numeric Stepper. Its existing palette
entry now comes from `frontend/extensions/numeric-stepper.jsx`, which imports only
`frontend/control-extension-sdk.jsx`. This is a build-time registration boundary
for reviewed source, with a public Python metadata/validation interface. General
third-party plugins remain work in progress.

## Contract and ownership

`openhmi.control_extensions.numeric_stepper_contract()` returns independent
manifest data and the actual strict Pydantic saved-property JSON schema. The
manifest identifies contract version, registration revision, saved kind,
designer component, tag-bearing fields, write targets and required host services.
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

Saved Numeric Stepper controls now carry an explicit requirement:

```json
"extension": { "id": "openhmi.numeric-stepper", "contract_version": 1, "revision": 1 }
```

The only supported migration is unversioned legacy data to this requirement.
It preserves configured values; an omitted `step` retains its historical default
of 1. Repeated migration is idempotent. Explicit requirements are never replaced
or downgraded: unknown IDs, future versions/revisions, null, missing requirement
fields and extra fields fail canonical validation. No numbered-revision migration
exists yet. Canonical validation performs the data-only migration on every
control position, including secondary screens and faceplates. The browser's
public `migrateNumericStepper()` enforces the same requirement. Neither mutates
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
.\.venv\Scripts\python.exe -m unittest tests.test_control_extensions tests.test_frontend_contract -v
npm.cmd run build
npx.cmd playwright test tests/browser/stepper.spec.mjs
```

The fixture uses the actual palette, serializers and runtime renderer against
Python models and a reopened SQLite store. It covers default, edited and legacy
properties; Unicode and zero decimals; independent metadata; declared dependencies
and relative UDT expansion; invalid registrations; and saved/reopened values.
The headless stepper scenarios exercise designer edits, live apply,
bounded decimal entry, stale-limit feedback and signed-out write blocking with
synthetic data. A second scenario injects an incompatible requirement into a
same-project snapshot: healthy controls stay live, the warning recovers on a
supported requirement, and no control write or browser exception occurs. HTTP
tests verify save/export/import preservation and unchanged state on rejection;
a SQLite test verifies an incompatible source is not rewritten when opening fails.

Issue [#19](https://github.com/votecoffee/OpenHMI/issues/19) remains open. Next:
prove a second registration and generalize the reviewed registry. Broader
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
