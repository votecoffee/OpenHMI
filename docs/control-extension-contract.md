# Reviewed control-extension contract

The initial contract v1 registration is Numeric Stepper. Its existing palette
entry now comes from `frontend/extensions/numeric-stepper.jsx`, which imports only
`frontend/control-extension-sdk.jsx`. This is a build-time registration boundary
for reviewed source, with a public Python metadata/validation interface. General
third-party plugins and persisted extension migrations remain work in progress.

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

Saved projects still use the established `kind: "stepper"` schema, including
legacy controls that omit `step` and receive its default of 1. Registration
revision 1 is metadata, not a new saved-project version field. Opening a project
does not discover, download, install or import extension packages. Unknown saved
kinds and extra properties remain invalid under the canonical project schema.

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
The existing headless stepper scenario exercises designer edits, live apply,
bounded decimal entry, stale-limit feedback and signed-out write blocking with
synthetic data.

Issue [#19](https://github.com/votecoffee/OpenHMI/issues/19) remains open. Next:
define persisted extension-version requirements and explicit migrations, then
prove missing/incompatible saved components and a second registration. Broader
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
