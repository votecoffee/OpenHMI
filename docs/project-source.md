# Offline configuration source

The initial [#20](https://github.com/votecoffee/OpenHMI/issues/20) increment exports
the saved draft from a local SQLite project into deterministic source files and
validates those files offline. It does not stage edits, merge Git changes, execute
Python, start an HMI or Apply a project. SQLite remains authoritative for runtime,
history, audit and security. Keep using complete backups for recovery.

From a source checkout with the Python environment installed:

```powershell
.\.venv\Scripts\python.exe -m openhmi.source_cli export C:\Projects\LineA.openhmi.sqlite3 C:\Projects\LineA-source
.\.venv\Scripts\python.exe -m openhmi.source_cli validate C:\Projects\LineA-source
```

Export requires a new destination directory and an existing current-format
OpenHMI database. It opens SQLite in read-only/query-only mode and reads one
transaction. It never constructs `ProjectStore`, migrates a database, configures
PLC transport or loads project handlers. An existing destination is refused;
there is no force-overwrite option. A disk-write failure may leave a partial new
directory; validation will reject incomplete source. It does not alter the
database or replace an existing source directory.

## Format v1

The directory contains `project.openhmi.json` and referenced canvas images under
`assets/<content-hash>.webp`. The JSON document has:

- `format: "openhmi.source"`, `version: 1`.
- The stable `project_id`, exported draft `base_revision` and normalized
  `base_hash`, reserved as an anchor for future reconciliation. Editing the source
  does not change that anchor; it is not a checksum of the edited candidate.
- `project`: the complete canonical saved configuration, including screen/control
  IDs, layouts, UDT definitions, tags, alarms, languages and extension requirements.
- `assets`: exact referenced image IDs mapped to relative paths, display names and
  media types. Bytes and IDs are preserved rather than re-encoding images.
- `security_groups`: names from the source security catalog, without permissions,
  memberships, users or passwords. `actions` lists referenced Python action names,
  without importing or exporting executable code.

JSON is UTF-8 without BOM, sorted object keys, two-space indentation and a final
LF. Array order is retained. Exporting unchanged saved state twice yields identical
bytes; no export timestamp or new IDs are introduced. Canonical model defaults
and legacy migrations apply. The format preserves model values, not the original
JSON's whitespace or numeric spelling. Ordinary Python and unrelated files are
never read, reformatted or overwritten.

This is configuration source, not a complete backup. Unreferenced images, recipe
records/images, accounts, audit/history tables, runtime values and executable
Python files are excluded. Connection routes and authored tag initial values
remain configuration and are included. A secret-reference convention and Python
source ownership/round-trip workflow remain to be designed; no resolved account
credentials are copied from security tables.

## Offline validation and results

Both commands print versioned JSON results. Exit codes are 0 for success, 1 for
validation/export failure, and 2 for command-line misuse. Validation reports
`scope: "offline-declared-context"` and diagnostics with stable codes, severity,
relative manifest file and message. Schema errors also carry Pydantic location
segments. Binding diagnostics currently report the first shared-rule failure,
not a complete per-control diagnostic inventory.

Validation uses the canonical strict Project model and the runtime's binding
validator against declared group/action names. It checks supported schemas and
extension versions, UDTs, tag types, configured writes, limits, navigation, alarms,
history, commands and identity configuration. It checks asset/reference equality,
relative paths, links escaping the source, SHA-256 identities, WebP decoding and
image budgets. JSON is limited to 16 MiB; duplicate keys, non-finite numbers and
unsupported properties/versions are rejected. Images are limited to 8 MiB each,
48 MiB total and a single frame no larger than 4096 pixels per side.

Declared action/group names are references, not proof that code is installed or
that an operator has permission. Validation executes no scripts, opens no network
connection and does not inspect a PLC. Destination authorization, current catalog
and revision checks must run again during future staging. No live preview is
updated by this command, even for valid source.

## Verification and remaining work

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_project_source -v
```

Tests use synthetic SQLite projects and real relative WebP assets. They check
byte-identical repeated exports, full canonical configuration/identity preservation,
unchanged database bytes, excluded private table sentinels, shared binding failures,
invalid schema/context/assets/JSON, CLI exit codes and exact preservation of an
unrelated Python file that would raise if executed. CLI fixtures prohibit runtime
startup and network sockets, including a configured enabled synthetic PLC route.

#20 remains open for source reconciliation into a revision-checked draft,
asset/history/audit ownership, last-valid-preview behavior, conflict preservation,
secret references and the two-clone Git/clean-checkout fixture. No new Windows
executable, controller or endurance acceptance is claimed.

## Design credit

Design inspiration: Sergio Gallegos's OpenWebHMI
[open projects and agent-assisted authoring plan](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/planning/agent-authoring.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: deterministic, versioned
source with stable IDs, relative assets and offline validation while keeping
publication/history authority separate. OpenHMI's source format and Python CLI
are independently written; no external code or planning text was copied. The
reference's Rust CLI and proposed MCP/AI integrations are not adopted.
