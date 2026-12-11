# Offline configuration source

The initial [#20](https://github.com/votecoffee/OpenHMI/issues/20) increment exports
the saved draft from a local SQLite project into deterministic source files and
validates those files offline. A prepared request can now be reviewed and staged
through protected HMI APIs. The CLI never contacts a server or stages edits by
itself. Optional authored Python modules can be included and extracted into a new
review directory. Neither path merges Git text, executes Python or Applies a project.
SQLite remains authoritative for runtime,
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

## Formats v1, v2 and v3

The directory contains `project.openhmi.json`, `.gitattributes` and referenced
canvas images under `assets/<content-hash>.webp`. The JSON document has:

- `format: "openhmi.source"`, `version: 2` for ordinary new exports, or version 3
  when explicitly exporting destination-only references. Version 1 remains
  readable for conservative reconciliation; it cannot request a three-way merge.
- The stable `project_id`, exported draft `base_revision` and normalized
  `base_hash`, used as the reconciliation anchor. Editing the source
  does not change that anchor; it is not a checksum of the edited candidate.
- `project`: the complete canonical saved configuration, including screen/control
  IDs, layouts, UDT definitions, tags, alarms, languages and extension requirements.
- `base_project`: v2's independent snapshot of the exported draft, normalized
  through the canonical model and checked against `base_hash`. Edit `project`,
  not this snapshot. Missing/mismatched v2 bases are rejected. V1 has no base
  snapshot; the tool never invents one from the edited candidate. The hash checks
  content integrity, not authorship or authorization.
- `assets`: exact referenced image IDs mapped to relative paths, display names and
  media types. Bytes and IDs are preserved rather than re-encoding images.
- `security_groups`: names from the source security catalog, without permissions,
  memberships, users or passwords. `actions` lists referenced Python action names,
  without importing or exporting executable code.

JSON is UTF-8 without BOM, sorted object keys, two-space indentation and a final
LF. Array order is retained. Exporting unchanged saved state twice yields identical
bytes; no export timestamp or new IDs are introduced. Canonical model defaults
and legacy migrations apply. The format preserves model values, not the original
JSON's whitespace or numeric spelling. Unrelated files are never read, reformatted
or overwritten. Python is included only through the explicit inventory below.

New exports include narrow `.gitattributes` rules: the manifest and attribute file
use LF, and canvas WebP files are binary. They do not set Python formatting rules
or install Git hooks. Existing source directories without this file still validate;
review/add equivalent rules manually if needed rather than overwriting an author's
attributes. Export continues to refuse existing directories.

This is configuration source, not a complete backup. Unreferenced images, recipe
records/images, accounts, audit/history tables and runtime values are excluded.
Python files are excluded by default. Connection routes and authored tag initial values
remain configuration and are included unless explicitly referenced as below.
No resolved account credentials are copied from security tables.

## Authored Python ownership and review transfer

Python is optional and author-owned. Export only explicitly selected local modules:

```powershell
.\.venv\Scripts\python.exe -m openhmi.source_cli export C:\Projects\LineA.openhmi.sqlite3 C:\Projects\LineA-source --handlers C:\Projects\actions.py --worker-handlers C:\Projects\workers.py
.\.venv\Scripts\python.exe -m openhmi.source_cli validate C:\Projects\LineA-source
.\.venv\Scripts\python.exe -m openhmi.source_cli extract-python C:\Projects\LineA-source C:\Projects\LineA-python-review
```

Either module flag can be omitted. Export copies exact bytes into
`python/handlers.py` and/or `python/worker-handlers.py`. A separate version-1
`python.openhmi.json` inventory declares their roles and stable project ID. It
accepts only these fixed paths; traversal, unknown roles and foreign project IDs
reject. An inventory is optional for source v1/v2/v3 and does not change the
configuration manifest's wire shape. Older CLIs do not check this inventory;
use the current CLI to validate Python-bearing sources.

Validation compiles declared modules without executing them or importing their
dependencies. Limits are 1 MiB per module (at most two) and 8 KiB for the inventory.
Syntax diagnostics identify a relative file and line/column when available.
Compilation uses the current interpreter: it does not establish dependency,
entrypoint, target-version, security or runtime correctness. Links/reparse points
in module/inventory paths or their ancestors are refused. Unlisted Python files
remain untouched and unchecked.

Edit the declared `.py` files normally and validate again. There is no formatter,
hash-refresh requirement or automatic merge. Encoding declarations, BOM, Unicode,
CRLF/LF and comments are copied unchanged. Git's Python filters/line-ending policy
belongs to the author; OpenHMI adds only an LF rule for the inventory JSON. Commit
the inventory and declared files together, and resolve Python conflicts explicitly.

`extract-python` requires a new destination directory. It copies modules to
`handlers.py`/`worker-handlers.py` there and writes `review.openhmi.json` with role,
byte count, SHA-256, project ID, base revision and configuration-source hash. Each
module has its own hash; the configuration hash alone does not identify Python
bytes. Existing review folders and installed code are never replaced. A disk
failure can leave partial new output: check the receipt and file hashes before
using it. Source modules and the database remain unchanged.

Review and install the extracted code through your existing local deployment
process, then select it explicitly with the launcher's `--handlers PATH` or
`--worker-handlers PATH`. That launcher step loads trusted code and is separate
from extraction and configuration Apply. Source validation, preparation,
preview and staging never import, execute, install or activate Python, and the
configuration transfer request contains no Python payload. The browser cannot
upload code through these endpoints. Dependencies and multi-file Python packages
are not collected automatically. Keep complete backups and original authored
files; this is a review-copy workflow, not an integrated IDE or live code reload.

## Destination-only initial-value references

To omit selected string-tag initial values from configuration source, repeat
`--secret-tag NAME` on export:

```powershell
.\.venv\Scripts\python.exe -m openhmi.source_cli export C:\Projects\LineA.openhmi.sqlite3 C:\Projects\LineA-source --secret-tag CameraToken
```

This opt-in export uses source v3. `secret_references` maps the exact logical tag
name to `"destination-tag-initial"`; both `project` and `base_project` contain an
empty-string placeholder for that initial value. The base hash covers this masked
configuration, so it contains no hash of the omitted value. References require
existing string tags with string initial values. Unknown/duplicate names,
non-string tags, nonempty source placeholders and unsupported reference types
reject. Referenced tags must remain present as string tags in both source
snapshots and the destination. Rename/removal requires an explicit new source
workflow; there is no automatic fallback to an empty value.

Preparation and offline validation never resolve these references. Preview
projects, differences, conflicts and candidate hashes remain masked. The rendered
page lists destination-only names and withholds cached values whose initial
definition differs. At explicit staging, the existing revision-fenced transaction
uses the destination draft's current initial value. Three-way merge also keeps a
newer destination value without placing it into merge conflicts. The stage receipt
hash identifies the masked candidate, matching preview; ordinary unreferenced
projects retain their existing hash behavior.

Recovery stays destination-owned: server, source and merged recovery projects can
contain the resolved destination value. Source recovery uses the value at staging
for both its base and local snapshots, not an omitted historical secret. Audit
metadata records the source version and reference declarations, without resolved
values. Existing private project/history/recovery access and complete backups
still apply. No Apply, active state or transport change occurs during staging.

This protects only explicitly selected initial values in source/preview. It is
not encrypted runtime storage or a general credential vault. Other configuration,
tag names, images and repeated copies of a value are not automatically scanned or
redacted. Existing runtime readers and backups can still access saved initial
values. No environment variable, filesystem, network or account-password provider
is supported. Ordinary exports remain v2 with the same wire shape; v1/v2 import
compatibility is retained. Older tools reject v3 explicitly. Preserve the database
and backups: a referenced export alone cannot recover omitted values.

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

## Prepare, preview and stage

After editing and validating source, obtain the current project instance from
`GET /api/project` on the running destination HMI. For configured security, use
an authenticated session with `project.edit`; keep cookie jars outside source.
These examples use the default local port and an existing `cookies.txt` jar:

```powershell
$project = curl.exe --silent --show-error --cookie cookies.txt http://127.0.0.1:8000/api/project | ConvertFrom-Json
.\.venv\Scripts\python.exe -m openhmi.source_cli prepare C:\Projects\LineA-source --project-instance $project.project_instance --reason "Reviewed screen edits" --output C:\Projects\LineA-request.json
curl.exe --cookie cookies.txt --header "Content-Type: application/json" --data-binary "@C:\Projects\LineA-request.json" http://127.0.0.1:8000/api/project/source/preview
```

Review the returned changes, image count, candidate hash and draft revision.
Preview is read-only. After review, explicitly stage the same request:

```powershell
curl.exe --cookie cookies.txt --header "Content-Type: application/json" --data-binary "@C:\Projects\LineA-request.json" http://127.0.0.1:8000/api/project/source/stage
```

`prepare` validates and bundles the exact source/asset bytes into a new request
file. It refuses to overwrite an existing file. By default the expected revision comes from
the exported source base. The transfer is bounded to 97 MiB, including base64
image data; it does not install Python or accept server filesystem paths.

The destination requires the same project ID, current project instance, draft
revision and normalized base hash. An intervening edit or a valid source anchor
that differs from the destination returns
409, leaving both source and server draft intact. This remains the default
`strict` mode for both source formats. There is no force-rebase option: use an
explicit v2 merge review below, or export a fresh base and reconcile manually.
Editing base metadata to evade a conflict defeats this review check.

Destination binding validation uses actual registered actions and security groups,
not the source's declared names. Changes to identity-publication settings also
require `security.manage`. Existing origin/permission checks apply. Referenced
images are revalidated; missing images are inserted without replacing existing
content or destination image names, within the project storage budget.

Staging stores the candidate, missing images, server-draft recovery copy and
source-candidate recovery copy in one SQLite transaction. Any storage/validation
failure rolls them back together. It replaces obsolete restore provenance with
the supplied source-change reason for eventual Apply history. The response
contains `preserved_recoveries`, candidate hash and draft/active revisions. The
draft revision advances once even for unchanged configuration, so the same
request cannot be staged again after success. The
existing activity journal records operator/reason and supplies operation/audit
receipt headers. Responses are private/no-store. If storage or receipt finalization
leaves an uncertain outcome, inspect draft/recoveries/activity before retrying;
neither CLI nor endpoint automatically replays an operation.

The active configuration, active revision, applied history and acquisition hold
remain unchanged. Inspect the staged draft in the designer; Apply remains the
existing separate authorized operation. Invalid candidates leave the last valid
server draft and runtime untouched. The source-preview page below provides a
read-only rendered snapshot; continuous live source preview remains separate.

## Three-way source reconciliation

Source v2/v3 can compare the saved base, authored `project` and current destination
draft using the same ID-aware rules as project-history merges. It combines
independent changes and reports overlapping values as conflicts; it does not run
Git or rewrite either source snapshot. Obtain a fresh destination response and
prepare a separate request with its current draft revision:

```powershell
$project = curl.exe --silent --show-error --cookie cookies.txt http://127.0.0.1:8000/api/project | ConvertFrom-Json
.\.venv\Scripts\python.exe -m openhmi.source_cli prepare C:\Projects\LineA-source --merge --expected-revision $project.draft_revision --project-instance $project.project_instance --reason "Review three-way source changes" --output C:\Projects\LineA-merge.json
curl.exe --cookie cookies.txt --header "Content-Type: application/json" --data-binary "@C:\Projects\LineA-merge.json" http://127.0.0.1:8000/api/project/source/preview
```

Preview returns `ready`, `conflicts`, `diagnostics`, `changes`, `candidate_hash`
and the validated `candidate_project`. Unresolved or invalid candidates have
`ready: false` and null candidate/hash fields; they cannot become a valid preview.
Conflicts identify a path and base/local/current values. Make an explicit `local`
or `current` choice for every reported conflict in a UTF-8 JSON object, for example:

```json
{ "/title": "local", "/controls/@order": "current" }
```

Use only paths from the actual preview. Stable control IDs appear as `@id`;
`@order` selects a collection order without silently dropping retained additions
from the other side. Extra paths and unknown choice values are rejected. Prepare
a new request with `--choices C:\Projects\LineA-choices.json`, the same reviewed
`--expected-revision`, and a new output filename; preview it again before explicitly
posting that request to `/stage`. If the server draft changes, the old expected
revision fails: fetch/review again rather than silently updating a counter.

Individually valid edits can combine into an invalid range or write binding.
Preview reports `source.merge.schema` or `source.merge.binding` diagnostics on
the merged candidate; such a result cannot stage. Destination permissions apply
to the resolved candidate, including identity-publication management. Failed
previews/staging leave the previous valid draft and active configuration intact.

Successful merge staging atomically preserves the pre-merge server draft, original
source base/local pair and exact merged result in three recovery records. It also
retains all valid source image payloads for the source recovery, even when a
conflict choice retains a different server image. Storage/validation failure rolls
back the draft, inserted images and all recovery records together; the existing
audit may conservatively retain an uncertain dispatch receipt. Active configuration,
transport and Apply ownership remain unchanged. The page below uses this API
for rendered snapshots and explicit conflict choices.

Ordinary new exports require tools/runtime with source-v2 support; reference
exports require v3 support. Older readers reject
the new format explicitly; keep existing source copies for older deployments.
The 16 MiB source-JSON budget includes both snapshots. No in-place source upgrade
or automatic rewrite of a v1 project is performed.

## Rendered source preview

Open **Source preview** from the designer or runtime toolbar (`/source-preview`).
Sign in with `project.edit`, load a CLI-prepared request, then select **Validate
and preview**. The working JSON is editable without rewriting your source files.
For merge requests, inspect base/local/current values, select each conflict side,
and validate again. **Download working request** saves your explicit choices;
it also allows saving unfinished edits. Refreshing project context does not
silently change the request's expected revision.

Only a validated candidate replaces the rendered screen. Syntax, binding,
conflict, server or rendering failures retain the last valid snapshot with an
unconfirmed banner. Logging out, losing permission or detecting a foreign project
clears the private working request and preview. Download needed work before
leaving the page; edits are not persisted in browser storage.

Select a screen or **Refresh cached values** to render it again. Cached tag values
are shown only where their definitions and connection settings still match the
applied project, including UDT members. Changed bindings wait for data instead of
showing values from an old address. Changed alarm definitions suppress cached
alarm summaries. This page adds no screen acquisition demand.

The snapshot reuses the production renderers without running their effects. Its
sandbox blocks scripts, connections and embedded frames; controls are inert.
Camera frames, history polling and operator actions do not run. Local fonts,
flags and hash-verified project images remain available. Image verification needs
SubtleCrypto (HTTPS or localhost/loopback); otherwise the page reports that
requirement and retains the previous valid snapshot without bypassing the hash.
This is a manual cached
snapshot, not continuous live preview or a way to test control actions. The page
does not stage or Apply. Submit a reviewed downloaded request through the existing
protected source staging API, then review and Apply separately.

## Local Git workflow

Git is optional for authoring; source export/validation/preparation never invokes
Git. Commit the manifest, attributes and referenced assets together. Keep SQLite,
cookie jars and prepared transfer requests outside the source repository. Git
commits/pulls/merges do not stage, Apply or write PLC tags.

Independent edits can merge using ordinary Git. After merging, run offline
validation and review the diff, then prepare/preview/stage explicitly if desired.
A clean source checkout validates without a copied database. Destination staging
still needs the same stable project ID and matching exported base/revision; Git's
commit identity is not a runtime revision or an authorization credential.

An overlapping JSON edit may leave conflict markers. Validation reports
`source.conflict` with a line/column, and preparation fails without changing the file, Git index or
an existing request file. Marker-looking text inside a valid JSON string remains
ordinary data. Before resolving, preserve the Git index versions (available as
`:1:project.openhmi.json` for the base, `:2:` for local and `:3:` for incoming),
then review and explicitly resolve the configuration. Git preserves these index
stages until resolution; OpenHMI does not choose one side, run a merge driver or
rewrite the source. Keep copies outside the checkout if they must survive a later
commit or merge abort. Validate the resolved source before committing or preparing
another request. A failed validation never replaces the current server draft or
active runtime.

Declared Python can travel with source and be extracted for review as above;
installation remains separate. An unrelated `.py` file may be versioned by its
author, but OpenHMI never reads, reformats, imports or stages it. Git line-ending/
filter policy belongs to that author.

## Verification and remaining work

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_project_source tests.test_source_reconciliation tests.test_source_merge tests.test_source_git tests.test_source_secrets tests.test_source_preview_contract tests.test_source_python -v
```

Tests use synthetic SQLite projects and real relative WebP assets. They check
byte-identical repeated exports, full canonical configuration/identity preservation,
unchanged database bytes, excluded private table sentinels, shared binding failures,
invalid schema/context/assets/JSON, CLI exit codes and exact preservation of an
unrelated Python file that would raise if executed. CLI fixtures prohibit runtime
startup and network sockets, including a configured enabled synthetic PLC route.

Reconciliation tests feed a real CLI-prepared request through SQL/HTTP preview and
stage. They cover current destination permissions and bindings, foreign/stale/base
conflicts, asset integrity, forced SQL rollback, audit/recovery receipts, preserved
active/transport state and restart persistence. A repeated stage fails its stale
revision check. CLI request files and source files remain unchanged by staging.

The Git fixture requires Git on PATH. It uses only a local bare remote and two
local author clones, with inherited Git configuration/redirecting environment
isolated and hooks disabled. It proves independent merges, conflicting index
versions, preserved requests/Python bytes, explicit resolution and clean-checkout
validation with Windows-style automatic line endings. Images/IDs reproduce and
no SQLite file is present in the clone. Git and validation leave the HMI unchanged;
only an explicit source-stage request changes its draft, never its active project
or transport.

Three-way fixtures verify independent edits, complete choices and retained
additions, strict v1 compatibility/v2 base integrity, invalid combined schemas and
bindings, resolved-candidate permissions, CLI choice files, discarded local-image
recovery and forced rollback of the merged recovery record.

Reference fixtures exercise real CLI export/preparation, deterministic masked
snapshots, strict stage/merge with a rotated destination value, redacted HTTP and
rendered previews, invalid/missing targets, audit provenance and rollback after
two recovery inserts. V1/v2 compatibility remains covered by the same suite.

`test_source_preview_contract.py` and the headless browser fixture
`tests/browser/source-preview.spec.mjs` cover actual API response compatibility,
cached-value fencing, flow/canvas/UDT rendering, last-valid retention, conflict
choices, private-state clearing and absence of preview writes/acquisition/history
or camera requests. They use synthetic projects, without desktop capture.

Python fixtures cover real offline CLI export/validation/preparation/review
extraction, exact declared encodings/CRLF/Unicode, explicit authored edits,
receipts, syntax/size/ownership failures and no execution. Reparse detection is
tested with a mocked filesystem attribute, not a privileged native junction test.

#20's scoped source, preview and review-copy workflow is delivered. Destination-only
initial-value references are delivered; broader secret providers are deferred.
Rendered snapshots and the two-clone Git/clean-checkout fixture are delivered;
continuous live preview is not included. No new Windows
executable, controller or endurance acceptance is claimed.

## Design credit

Design inspiration: Sergio Gallegos's OpenWebHMI
[open projects and agent-assisted authoring plan](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/planning/agent-authoring.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: deterministic, versioned
source with stable IDs, relative assets and offline validation while keeping
publication/history authority separate. OpenHMI's source format and Python CLI
are independently written; no external code or planning text was copied. The
reference's Rust CLI and proposed MCP/AI integrations are not adopted.
