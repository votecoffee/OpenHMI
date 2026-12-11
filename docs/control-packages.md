# Portable control packages

Open **Control packages** from the designer toolbar, or visit
`http://127.0.0.1:8000/control-packages`. Sign in with `project.edit` permission
when HMI security is configured. Save any open designer changes first.

Choose a screen and check the controls or canvas objects to export. Download the
JSON file, open the destination project, and choose that file on its Control
packages page. Select the destination screen and review tag/security-group
mappings, including connection IDs for status controls. **Preview import** validates the fragment against the saved draft.
**Stage in draft** commits a successful import. Open the designer to inspect it
and use the normal **Apply live** workflow separately.

The transfer does not Apply, acquire tags, execute Python or submit commands.
It does not copy accounts, group permissions, PLC connection configurations/addresses, tag
initial values, histories, recipe data, receipts, project identity or Python
source. Action and command references remain names requiring compatible existing
destination configuration. Normal Apply checks remain authoritative.

## Version 1 boundary

The file has `format: "openhmi.controls"` and integer `version: 1`. It contains
strict existing control models, relative canvas positions, required faceplate
definitions, selected translation keys, logical tag/type requirements, required
security-group/connection IDs and content-addressed normalized WebP images. Unknown fields,
versions/types and inconsistent dependency sets are rejected.

Selecting a grouped object includes its group. Selecting a container or one of
its members includes the complete container and its members; dependency closure
continues until complete. Locked decorations remain locked. The screen-wide
background is excluded; explicitly select image/shape decorations when needed.
Canvas coordinates are normalized to the selection's bounds. Import generates
new control, template, container, decoration and group identities, remapping
membership and translation keys. Faceplate member-control IDs remain local to
their new instances; nested UDT member bindings retain their declared types.

Tags must exist in the destination with compatible logical types. A root-tag
mapping also remaps its member aliases. Faceplates require their declared UDT
contract; unrelated source UDT members and values are excluded. Required groups
map only to existing destination groups. No binding is silently dropped and no
security group is created. New languages include only selected control/instance
translations; existing destination language settings and unrelated translations
are preserved.

Canvas fragments require a canvas destination; grid fragments require a grid
destination. Change the destination layout in the designer first if necessary.
Imports preserve relative placement and may overlap existing objects; reposition
them in the designer after staging. The API also accepts an `x`/`y` offset.
Recipe selectors use the destination's recipe library without transferring recipes.
Named connection-status controls require an existing destination connection ID;
map that ID explicitly when names differ. No connection configuration is imported.
Navigation targets, registered Python actions and command definitions must already
exist with compatible configuration; unresolved external references are errors.
An unplaced faceplate definition is exported by placing a reviewed instance on a
screen and selecting it.

## Validation and persistence

Files are limited to 16 MiB, eight images and the existing control/layout/model
limits. Images must match their SHA-256 identity and decode as bounded static
WebP. Import checks the 48 MiB destination image budget. The streamed request
limit is 20 MiB, allowing the file plus bounded mappings. Invalid input does not
change the draft or leave imported images behind.

Preview does not write. Staging revalidates the package, project-instance identity,
expected draft revision, mappings, bindings and assets. New image rows and the
draft revision share one SQL transaction: a storage or validation failure rolls
both back. A stale draft/project returns conflict. Refresh before another attempt;
the browser never automatically retries a stage request whose result is uncertain.

The protected POST endpoints are:

| Path | Request |
| --- | --- |
| `/api/control-packages/export` | Current `project_instance`, `expected_revision`, source `screen`, `selected_ids` |
| `/api/control-packages/preview` | Current instance/revision, `package`, destination `screen`, optional `tags`, `security_groups`, `connections`, `x`, `y` |
| `/api/control-packages/import` | Same request as preview; atomically stages the fragment |

Maps associate source names with destination names. Models live in
`control_package_models.py`; actual browser serializers and preview validation
are checked against them. Source HTTP/SQL tests cover grid/canvas, grouped
containers, locked decorations, nested UDT members, images, translations,
mapping/type errors, stale identity/revision, permissions, corrupted/budgeted
images and a forced SQL failure after asset insertion. A headless browser case
covers download, preview, staging and unsupported-version refusal. This is source
software evidence, not Windows-package or controller acceptance.

## Windows qualification

The clean-source Windows x64 candidate from
`a3175b977f4ae31519d4e64b4b3a76931bb39736` (implementation `466c408`) passes
the native transfer drill in both folder and standalone formats:

| Artifact | SHA-256 |
| --- | --- |
| ZIP | `6fb18f970aa141d281bad85d692dc5ff44de5a6f783171bd96f51077eb7fca45` |
| Standalone EXE | `ec831ccad580e7d93cd523bd2a73be936743d23a73a43636a1ac42b994c8ed80` |

Both cases run self-check/preflight, export a grouped secondary-screen fragment,
review missing dependencies, map UDT/group/connection IDs and stage image and
translation data. They preserve locked backgrounds, fresh identities and
container membership. Invalid versions/formats, damaged images and stale requests
leave the saved project unchanged. A forced SQL failure after image insertion
returns a storage error and leaves no imported images or draft revision behind.
Restart retains the staged draft without applying it.

Each format launches source, destination, restarted destination and rejection
runtimes, all with acquisition held and no Python handler selection. Fixture
connection definitions are disabled, fictitious names used only to exercise ID
mapping; no enabled PLC connection exists. Applied-project snapshots, local tag
values and held acquisition status remain unchanged by import. These are the
native observations; source tests separately guard driver configuration calls.
All eight console exits are zero, both owned jobs finish empty, and all six
fixture SQLite integrity checks pass.

The ZIP/archive manifest verifies 482 payload files. The standalone container
independently matches nine embedded notice/help files. The generic folder-package
security/edit/alarm/persistence/backup/restore baseline also passes on this
candidate. The source browser workflow remains separate evidence for the UI;
native checks exercise the actual frozen API and bundled page/assets.

This is build-PC offline software qualification. It does not replace public
Alpha 1 or establish clean-station/domain, physical operator-display, controller
or endurance acceptance. No PLC access or soak was performed.

The maintained Windows drill is `scripts/verify-packaged-controls.py`. Give it
`--executable`, the matching `--archive` and a new `--work` folder. It prepares
synthetic source/destination/rejection libraries, keeps acquisition held, and
exercises native transfer, restart persistence and SQL rollback. Run each format
separately; candidate qualification records remain bound to exact artifact hashes.

## Design credit

Thanks to Sergio Gallegos / [OpenWebHMI](https://github.com/sergiogallegos/OpenWebHMI)
for the [widget export/import design reference](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/widget-export-import.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e` (document blob
`ffea50930e37c8180446412db3e852895b3551f3`). Human-readable fragments, explicit
schema versions and regenerated instance IDs informed this workflow. OpenHMI's
implementation is independently written against its strict models, SQL assets,
binding validation and draft/Apply boundary; no external source was copied.
