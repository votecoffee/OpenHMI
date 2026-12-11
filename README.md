# OpenHMI

<img src="docs/media/logo.svg" alt="OpenHMI logo" width="72" align="right" />

Build and change an HMI live, without web development skills. Customize it with Python.

**[Download Windows EXE](https://github.com/votecoffee/OpenHMI/releases/download/v0.1.0-alpha.2/OpenHMI-0.1.0a2-windows-x64.exe)** · [Portable ZIP](https://github.com/votecoffee/OpenHMI/releases/download/v0.1.0-alpha.2/OpenHMI-0.1.0a2-windows-x64.zip) · [Release notes](https://github.com/votecoffee/OpenHMI/releases/tag/v0.1.0-alpha.2)

<img src="docs/media/application.png" alt="OpenHMI running a local mixing-cell screen with a tank, gauge, live trend, bounded input and alarm controls" width="1440" />

Local showcase: enter a value → update the bound tank → record SQL history →
plot the trend. The 20-second capture below also raises the test alarm using the
real application. It uses local tags with no PLC connection.

![Working OpenHMI showcase](docs/media/showcase.gif)

## Table of Contents

- [Background](#background)
- [Install](#install)
- [Usage](#usage)
- [Architecture](#architecture)
- [Development plan](#development-plan)
- [Maintainers](#maintainers)
- [Contributing](#contributing)
- [License](#license)

## Background

OpenHMI is becoming a visual HMI development environment for the automation
community. Simple applications should need no code: drop controls, choose tags,
configure formatting and actions, and apply the screen. Python is the extension
language when an application needs custom behavior.

The prototype uses Puck with an HMI control catalog. The developer sees screen,
tag, units, decimal places and action properties rather than HTML, CSS or React.
The editor and runtime use the same controls and show live tag values.

Implemented: numeric displays, binary indicators, analog ranges, alarm indicators,
action buttons, tag/action dropdowns,
server-side draft autosave, validated screen data, explicit apply, revision
conflict detection and automatic updates in already-open runtime viewers. Applied
project revisions retain hashes, users/reasons and rollback provenance; engineers
can compare/stage older screens and recover/merge stale editor candidates.
Python modules can register custom named actions at startup. Project languages
support translated operator text and a keyboard-accessible flag selector. A project-wide Python alarm
service monitors tag triggers and retains occurrences, acknowledgement and history.
SQL recipes include a generic editor/viewer, product images, typed parameters,
revision history, recorded approvals and an independent loaded recipe copy.
No-code transfer profiles stage/verify a revision and its production BOOL, commit
through a dedicated PLC command and verify the PLC-owned running copy.
HMI security supports local accounts and Windows user/group assignments to local
application groups, with protected buttons and numeric/text edits, touch keypads,
login dialogs, colored group lock legends and optional PLC identity publication.
An operator journal records command/write/acknowledgement attempts and outcomes;
protected Activity and Diagnostics pages expose traceability and cached runtime state.
Configurable no-code PLC command buttons track requested, accepted and completed
sequences with durable outcomes, timeout uncertainty and no automatic replay.
The runtime includes a pycomm3 ControlLogix adapter, shared screen-rate polling,
multiple screens with keyboard-accessible popups and Overview fallback when a live
update removes the active screen,
UDT-bound faceplate definitions,
conditional bindings,
no-code tag/navigation actions and SQL history/trends. A project library supports
create/open and complete database backup export/import.

Initial controls follow [the HMI style guide](docs/hmi-style-guide.md), based on
the supplied high-performance HMI references and FactoryTalk View ME templates.
The default screen uses a gray header/body/sidebar/footer layout, compact Noto Sans SC
labels, subdued blue live values, flat navy commands and neutral normal states.
Alarm symbols combine priority number, shape and the ME template palette.

Current limits: best-effort polling,
no integrated Python editor/hot reload. Project revisions and recovery have
offline software checks; deployment and operator acceptance remain separate.
The ControlLogix adapter has offline protocol and browser checks; live PLC
commissioning and Windows/domain password logon still need validation with
configured hardware/accounts. HMI recipe selection and PLC recipe transfer are
separate operations. Command/recipe handshakes have offline checks; their PLC
logic, memory-copy behavior and hardware acceptance remain open.

## Install

### Portable Windows preview

The portable Windows x64 package includes Python, dependencies and browser assets.
For the [single-file executable](https://github.com/votecoffee/OpenHMI/releases/download/v0.1.0-alpha.2/OpenHMI-0.1.0a2-windows-x64.exe),
no extraction or installation is needed:

```powershell
.\OpenHMI-0.1.0a2-windows-x64.exe --open-browser
```

Or use the ZIP bundle:
[Download the portable app](https://github.com/votecoffee/OpenHMI/releases/download/v0.1.0-alpha.2/OpenHMI-0.1.0a2-windows-x64.zip),
extract the complete ZIP, open its `OpenHMI` folder, then run:

```powershell
.\OpenHMI.exe --self-check
.\OpenHMI.exe --open-browser
```

Or double-click `Start-OpenHMI.cmd` to launch the app and open the browser.

Projects default to `%LOCALAPPDATA%\OpenHMI\projects`, separately from application
files. Stop with Ctrl+C. Use `--create-admin admin` while stopped to create a local
administrator with a prompted password. No Python, Node or npm installation is
needed by the packaged HMI developer. This is an unsigned development preview;
clean-machine, Windows service and pilot acceptance remain open.

See [Windows package instructions](docs/windows-package.md) for building a preview,
project selection, logs, update/rollback and data preservation. Use `--preflight`
under the intended Windows account to check package, folder access and the local
port before starting. Use `--check-windows-mappings` to compare saved Windows
account and group SIDs with the target host. Use `--check-windows-login
<account>` to rehearse credential login and review the mapped HMI permissions.
The public download is a self-contained portable application; keep the executable
and `_internal` folder together. It does not install a Windows service.
The optional [local showcase backup](https://github.com/votecoffee/OpenHMI/releases/download/v0.1.0-alpha.1/OpenHMI-Showcase-backup.zip)
can be imported from **Projects → Import complete backup**. See the
[showcase guide](docs/showcase.md).

The bundled `package` commands provide verified side-by-side installation, version
selection and rollback while retaining project data. To stop a managed launch,
press Ctrl+C and wait for the command to return. See
[managed package installation](docs/package-management.md).

### Contributor installation

Prerequisites: Python 3.11+, Node.js 20+/npm for building browser assets, and a
browser. Windows/Python 3.14 is the locally checked environment. From the checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
npm.cmd ci
npm.cmd run build
```

Assets are bundled locally, with no CDN or cloud editor requirement. The running
server needs Python and a browser; Node is a build/contributor dependency.
Portable preview builds use [pinned Windows build/runtime dependencies](requirements/windows-build.lock).
Source installs retain the cross-version dependency ranges in `pyproject.toml`.

## Usage


### Freeform screens

Select **Enable freeform layout** on the screen you want to design. Set the
canvas size, upload a machine image, then drag and resize controls over it.
The designer supports layer ordering, snapping, grouping, alignment, equal spacing,
matching object sizes, pan and fit-to-view zoom,
object search, drag-box selection, copy and paste, keyboard nudging, undo and redo,
grid containers and scrollable stacks. Lock image and shape objects behind
interactive controls. On a live freeform screen, use **Fit width** to show the
full canvas width or **Actual size** for configured pixel sizes. Freeform
positions and backgrounds are included in project backups. See [screen layout](docs/screen-layout.md).

### Sample project

Build a self-contained simulation project with preloaded recipes, history and a
saved trend capture. Run these commands from the repository root after the
contributor installation steps.

```powershell
.\.venv\Scripts\python.exe -m examples.build_demo .local/OpenHMI-Demo
.\.venv\Scripts\openhmi.exe --project .local/OpenHMI-Demo/OpenHMI-Demo.openhmi.sqlite3 --open-browser
```

The generator also creates a complete backup ZIP. See the
[demo walkthrough](docs/demo-project.md) for the featured screens and the
optional live-only, read-only PLC demo with tag history and trend capture.

Start the local simulation builder:

```powershell
.\.venv\Scripts\openhmi.exe
```

Open <http://127.0.0.1:8000>. Keep [the live screen](http://127.0.0.1:8000/runtime)
open in another tab while editing.

1. Drag a numeric display, binary indicator, analog range, alarm indicator or action
   button from the toolbox.
2. Select a control. Choose a tag or action from its property dropdown; edit its
   label, units and formatting as appropriate. No code is needed for these steps.
3. Changes autosave to the Python server after a short pause. Wait for the saved
   status or click **Save draft** before closing the editor.
4. Click **Apply live**. The existing runtime tab updates without reloading the
   page or restarting Python. Draft edits do not change the active screen until applied.
5. In the runtime tab, **Toggle simulated motor** invokes a built-in Python action.
   The indicator changes in both tabs. Editor preview buttons do not execute actions.

Current source builds can start the runtime and editor on non-local HTTP browser
origins. Source-preview images require HTTPS or localhost for hash verification;
the page reports an unavailable capability without crashing. See
[browser capabilities](docs/runtime-and-projects.md#browser-origin-capabilities).

Current source launches also offer an explicit `--http-loop selector` option for
investigating Windows connection-close resets. The default is unchanged; selector
has Windows socket/pipe/subprocess limits. See the [option and bounded disconnect
probe](docs/runtime-and-projects.md#optional-http-selector-loop). Alpha 2 includes
this option; the release qualification uses the default `auto` mode.
The Python 3.14.11 candidate has passed targeted cleanup, bounded disconnect and
source regressions, plus [both frozen formats and managed-launch qualification](docs/patched-runtime-qualification.md).
[Alpha 2](docs/releases/v0.1.0-alpha.2.md) now bundles Python 3.14.11; existing
installed runtimes are not modified automatically.

Use **Theme** for saved Standard, Dense or Touch density, Standard gray or Light
gray surfaces, text scale and a station brand. **Apply live** publishes it across
project screens. Alarm, quality
and security colors remain fixed; freeform positions and sizes stay unchanged.
See [project presentation profiles](docs/project-themes.md).

**Workflow steps** shows the sequence position reported by an integer PLC tag.
Configure labeled step codes and orientation; unknown or stale data clears the
current highlight. It issues no commands and does not infer completion. See
[workflow steps](docs/workflow-steps.md).

**Tag data grid** pages typed tags with saved column labels/order, optional Units
and Tag columns, per-row formatting and mandatory quality. A bad tag leaves
healthy rows visible. It is read-only and
uses the shared screen subscription. See [live tag grids](docs/tag-grid.md).
Current source shows an all-row quality summary when unavailable rows are hidden
by paging or search, with a read-only live review of the affected row names.
Current source also offers **Allow row search** for local name/tag filtering,
and **Allow name/tag sorting** for stable translated-name or logical-tag order.
**Allow snapshot CSV export** adds a local download of matching rows across pages,
with displayed formatting, quality and sample/export times.
These options preserve acquisition/quality and are off by default;
the published Alpha 2 binaries predate these additions.

In freeform layout, **Pack into tabs** groups selected controls into named panels.
Hidden widgets unmount; unsent edits reset, while a grid's page survives panel
switches within the same container. All panel tags
keep the shared screen subscription. See [canvas tabs](docs/canvas-tabs.md).

For an analog range, select scale endpoints and a normal band. The band supplies
context and does not generate alarms. Alarm indicators require an explicit
Boolean alarm tag and a priority. These legacy graphics remain indicators.
Use **Alarm setup** to register project-wide tag monitoring separately from graphics.
The header summarizes active/unacknowledged monitored alarms across the project.
Communication loss or invalid values are displayed explicitly. Existing saved
screens are retained; the expanded five-control example appears in new projects.

### PLC command transactions

Use **Commands** to map a writable UDT to request/accepted/completed sequences,
a result code and an optional PLC permit. Choose **PLC command transaction** on
an action button and select the contract. Runtime feedback and the **Commands**
page distinguish dispatch, acceptance, completion, failure and uncertainty.
Command buttons link to the latest transaction for their contract.
Filter command history by command ID, state or all unresolved transactions.
Download a transaction and its event timeline as JSON from the detail view.
Malformed status or paging replies retain the last readable evidence with a warning;
command requests and older-page navigation stay blocked until valid replies return.
Timeout/restart never replay a command. See the [contract and offline example](docs/command-transactions.md).
Use **PLC recipes** for dedicated recipe transfer profiles and complete parameter
mapping, then **Transfer revision to PLC** in the recipe viewer/editor. Reselect
the transfer target after a live project revision change. The panel keeps the
transaction ID visible if the status refresh fails. Operators with runtime
operation permission can open that transaction directly. Use **Transfer details**
to download the captured recipe transfer and command evidence as JSON.
History remains available after a target is retired and can be filtered by
captured target ID or production approval. The verification card uses the applied
target contract. The PLC
keeps its running copy; test recipes carry production status false. See the
[recipe transfer contract and workflow](docs/recipe-transfers.md).

### Connections, screens and reusable controls

1. In **Connections**, add a ControlLogix/CompactLogix pycomm3 route, enable it and
   apply. Tags remain read-only until explicitly configured for writing.
2. In **Tags**, browse the connection and add logical HMI names for PLC addresses,
   or create local tags. A selected PLC tag shows its native type, access, array
   dimensions and known numeric range or STRING capacity. Set numeric scaling
   and write permission as needed.
3. In **Screens**, add screens/popups and set each tag update interval. The server
   merges requests across viewers, reads shared tags at the fastest needed rate
   and batches due addresses through pycomm3.
4. In **Faceplates**, declare a UDT/member contract, design controls with relative
   member tags and choose a live UDT for preview. Drop a **UDT faceplate** onto a
   screen and bind its definition and compatible root UDT.
5. Select an action button's **Action type** for set/toggle tag, navigation, popup
   or registered Python actions. Boolean tag properties control visibility,
   enabled state and value color. Server checks also enforce conditional enablement.
   The server rejects clicks from a screen revision superseded by a live apply.
6. In **History**, choose tags, sampling, deadband and retention. Set **Logging
   mode** to **On change** for steady tags. Use **Export
   recorded data** to download a CSV for selected tags using a preset or exact
   start and end times in local time or UTC. Select **Export all retained rows
   in this range** for a complete download. Use **Find recorded tags** to
   include tags removed from the logging configuration. Malformed tag-search
   replies show an error while the last readable choices remain available.
   Drop a **Trend**
   onto a screen and add up to 12 numeric or Boolean tags. Set each numeric tag's
   decimal places and choose fixed or observed Y-axis bounds. Boolean tags appear
   as separate step traces under the analog chart. **On change** tags hold their
   last recorded value across short gaps until quality drops or the heartbeat
   expires. The control shows current live values alongside time-range/end-time
   selection and CSV export.
   Set a 10-second, 1-minute or custom viewing window and move the cursor
   across the plot to read every tag at the same time. Tap or use the arrow keys
   to pin the cursor to a timestamp. Enable **Saved trend
   recording** for manual Run/Stop or optional Boolean triggers, independent
   rolling sample retention, saved capture review and full capture CSV export.
   Malformed history or recording replies retain readable data with a warning;
   invalid recording status blocks recording actions until valid status returns.
   Configure trend labels and capture controls in **Languages**.
7. In the **Live charts** palette section, drop in a **Tank level indicator**
   for a live fill and normal band, a **Radial gauge** for a dial with a normal
   band, a **Bar graph** to compare numeric tags on
   one scale, a **Radar chart** with independently scaled axes, or a **Pie chart**
   for shares of a total. Set tags,
   labels, units and precision in the designer. See the [control catalog](docs/hmi-style-guide.md#initial-catalog).

A **Pie chart** compares 2 to 8 distinct numeric tags in the same units. Each
slice shows its value and share. Missing, stale, or negative inputs suppress
the pie and its percentages. An all-zero set shows a separate empty state.
An **XY chart** plots the latest readings from 1 to 8 numeric tag pairs on
independent X and Y scales. Each point has a label and numeric readout. A point
is omitted when either tag is unavailable or either reading is out of scale.

Use **Multi-state indicator** to map an integer tag to named states with a symbol
and color. **Permissive / interlock list** shows which Boolean checks are ready,
blocked, or unavailable. Each row can require true or false.

A **Mode selector** uses a writable integer request tag and a separate
PLC-confirmed integer tag. Configure the allowed mode codes and choose a dropdown
or segmented buttons. Select a mode, then press **Request mode** to write the
request. The control shows both tags and waits for PLC confirmation when they
differ. Mode requests use the existing edit permissions, optional HMI groups,
audit trail and write verification. The PLC controls whether to accept a mode.

The **Inputs** palette includes **Dropdown** and **Radio group** for 2 to 32
named values on a writable, unscaled integer or text tag. Set the choice value
type to match the tag. **Checkbox** and **Toggle switch** bind to writable
Boolean tags. These controls write when the operator changes the selection and
display the latest good tag value. Use **Text area** for multiline notes with
fixed or tag-driven length limits and an optional touch keyboard with a
**New line** key. Inputs support HMI group restrictions and audited writes.
A **Slider** previews a proposed numeric setpoint until you select **Write
value**. It supports numeric tags, fixed or tag-driven limits, and the numeric
keypad. Unscaled integer tags use whole-number positions.
A **Numeric stepper** offers touch-sized plus/minus buttons with a configurable
increment. It changes a proposed value until **Write value** is pressed and also
supports the numeric keypad. Fixed or tag-driven limits, permissions, tag
quality and applied revision are checked before writing. Integer tags require
whole-number increments. The increment sets button behavior, while the keypad
can enter any value the tag and limits allow. A read-only **Progress bar**
shows the live value, configured scale, and out-of-scale or unavailable status.
A **Barcode scanner input** binds to a writable text tag. Focus the field and
scan with a keyboard-wedge scanner configured to append Enter, or enter a code
manually and select **Submit code**. The input preserves leading zeros and
spaces, applies the configured text limits, and clears after a verified write.
A **Date/time input** uses the browser's date and time picker and displays UTC.
Bind it to a writable, unscaled integer tag that stores whole Unix epoch
seconds. Configure the earliest and latest UTC times in the HMI or bind them
to numeric tags containing epoch seconds. The PLC tag type determines its
actual storage range.
The read-only **Date/time display** uses the same UTC epoch-seconds format.
A **Duration display** formats a numeric timer in seconds or milliseconds as
hours, minutes and seconds, with optional fractional seconds. Hours continue
past 24 for long-running counters.
A **Stack light** groups up to six Boolean signals in a vertical or horizontal
row. Set a label, active color, and active polarity for each lamp. The lamp
shows on, off, or its own unavailable-data status.
A **Numeric LED display** renders a tag in 2 to 12 seven-segment positions.
Set the decimal places and units in the designer. A minus sign uses one
position. If the rounded value overflows, the control shows the actual value
as text with an overflow indication.
A **Tag quality** control shows the selected tag's acquisition status and
optional sample age. Select the badge to inspect the source, timestamp and
any available error details. Authorized users can open the tag in Diagnostics.
A **PLC connection status** control shows the selected controller's state on
any screen. It distinguishes a healthy connection from acquisition hold,
recovery, overdue scans and unusable data. Authorized operators can open the
selected controller's affected tags in Diagnostics.
A **Bitfield display** shows the hexadecimal word and selected, named bits
0 to 31 from an unscaled integer tag. It accepts signed DINT and unsigned
32-bit values and marks the bits unavailable when the word cannot be read.
A **Setpoint comparison** shows a process value, setpoint and signed deviation
in the same units. Set a tolerance in the designer or bind it to a numeric tag.
The control reports whether the deviation is within tolerance when the
required readings are available.
Use **Image** for a static project image in a grid, freeform screen, or
faceplate. Set its fit, optional caption and alternative text. It needs no
PLC tag. Image controls can also **Choose from project** to reuse an image
already uploaded to the current project. In the freeform designer, choose
from the same images for the screen background or a movable image object.
Search the picker by filename or the prefix of an image ID. A failed page read
keeps the previous readable page with an error; invalid paging data is rejected.
Sign-in or permission loss clears the retained image list.
A **State image** switches between project-owned images when a Boolean tag
changes. In the designer, upload a PNG, JPEG or WebP for each state and choose
**Use uploaded image**. A state can be left blank for a transparent overlay
when label and state text are hidden. Bad or stale data shows its quality
instead of a state image. Project backups include the images.
Use **Multi-state image** to map 2 to 32 integer codes to named images. It uses
the same image upload and backup workflow and shows unmapped codes explicitly,
even with captions hidden.
A **Position image** moves an uploaded image or a default marker along a
horizontal or vertical path. Bind a numeric position tag and set its travel
range, direction and marker size. On freeform screens, place the control over
an image of the machine. Out-of-range or unavailable readings hide the marker.
A **Rotation image** uses a numeric tag to turn an uploaded image or a default
pointer around its center. Set the input range and the starting and ending
angles in degrees. Reverse the angles for counterclockwise motion.

In the **Display** palette, add a **Static label** for a heading or callout and
a **Symbol** for an arrow or annotation. Set label size, alignment and weight,
or choose a symbol shape, size and rotation. Both support translations and
optional Boolean visibility and color bindings. Place them over a machine image
in freeform layout for a compact diagram.
A **Sparkline** shows one numeric tag's recent recorded history alongside its
live value. Set a window from 5 seconds to 1 hour. The plot scales to the
recorded values and leaves gaps at bad-quality samples. Enable logging for the
tag under **History** to collect samples.

Update intervals are best-effort acquisition requests, not PLC cyclic I/O
subscriptions. Alarm/history demand continues without an open viewer. See
[runtime, UDT and history semantics](docs/runtime-and-projects.md) for quality,
write/readback behavior, supported types and current limits.

### Projects and backups

Start through `openhmi`, then open **Projects**. Create/open projects in the local
library beside the selected database, export a complete backup ZIP or import one
under a new project ID. To import, choose a ZIP and click **Import complete backup**;
selection alone does not upload it. The selected backup and form values remain
available if the result is uncertain. New projects inherit the current HMI security configuration.
Project administration and complete backups require security administration rights
when security is configured.
Click **Export complete backup** to prepare a download. Permission, stale-project,
network and incomplete-response errors appear in the project panel without starting
a save or retrying automatically. The browser checks response identity, size and
ZIP structure; import performs full checksum and database validation. A prepared
download does not confirm that the browser saved the file. Verify the saved archive
before relying on it.
Once the archive is prepared, a slow backup download no longer holds the workspace
lock: HMI reads, project switching and runtime shutdown can proceed. Preparation
still protects its source runtime, and the download retains that source snapshot.
Project library and file inventory reads verify project identity before accepting
metadata. Missing or foreign identity preserves confirmed listings and draft
fields while disabling dependent operations until an explicit matching refresh.

Backup uploads also receive outside the workspace lock, with one import in progress
per workspace, a 256 MiB limit and a 30-second receive deadline. Permission and
project identity are checked again before import. A switch, sign-out or shutdown
during upload prevents dispatch. Timeout/busy feedback keeps the selected file for
an explicit retry; the browser allows up to two minutes for the whole request.
Create/open request bodies also receive outside the runtime lock, capped at 4 KiB
and 30 seconds, with at most four pending requests. Authorization and source project
identity are rechecked before dispatch. Timeout/busy feedback retains draft fields;
requests are never replayed automatically. Completed acknowledgements can send
without blocking runtime shutdown. The project form waits for the first confirmed
HMI identity before accepting edits, avoiding draft loss during initial sign-in.
Prepared project-library and file-inventory snapshots also send outside the runtime
lock, so a slow reader cannot delay HMI requests, switching or runtime shutdown.
Their bytes and project identity stay fixed; replies are private/no-store.

Backups contain the database (screens, connections, tags, faceplates, recipes and
images, security, alarm and tag history), plus the configured startup Python entry
file and legacy recipe account file when present. Imports verify checksums and
preserve existing projects. PLC connections remain held until explicit **Apply live**;
imported Python is saved for review and never executed automatically.
The browser backup/import limit is 256 MiB; external Python dependencies and the
OpenHMI installation are separate. See [backup details](docs/runtime-and-projects.md).

### Activity and diagnostics

OpenHMI schedules scans independently per PLC route so a slow read on one
route does not hold up the others. When a route fails, its cached values become
unavailable to live controls and permits until fresh reads succeed. Open the
runtime header's PLC status to see each route. Affected controls label held,
disabled, waiting, stale and disconnected data.
Full and status-only tag snapshots are prepared through the normal API middleware,
then send outside the runtime lock. A slow viewer no longer blocks subscription
renewal, other HMI requests, project switching or runtime shutdown. Encoded values,
per-tag quality and source identity remain fixed; reads do not add PLC acquisition.
Applied-screen snapshots use the same boundary. Their revision, layout and project
identity remain paired even if a newer revision is applied while a reply is still
sending. Existing revision and project-instance checks continue to reject stale
control actions and writes.
Alarm snapshots also send outside the runtime lock. Slow viewers no longer delay
acknowledgements; prepared occurrence IDs, quality and recovery steps stay fixed.
Acknowledgements still use their existing permissions, audit receipts and project-
instance checks, including when occurrence IDs overlap between projects.
Main runtime polls now verify each response's project identity before displaying
values, alarms, recipe selection or login status. Missing, malformed or foreign
identities use the normal unavailable-data behavior. Applied-project responses must
pair their body/header identities; runtime viewers reload after a confirmed switch,
while editors retain their old layout and draft with reload guidance. Initial
catalogue loading is also checked against the opened project.
Alarm-console occurrences, event history, details, notes and shelving use the same
source checks. Missing or foreign identities retain the last confirmed page with
an unavailable warning and block actions that depend on that read. Matching reads
recover without losing filters or text drafts; access denial clears retained data.
Command history, transaction details and runtime command-button status also check
their source project. Source failures retain confirmed evidence with unavailable
feedback; command buttons stay blocked until matching status returns. A foreign
completion cannot unlock dispatch, even when its transaction ID matches.
Activity and diagnostics reads also verify their source before displaying journal
records, tag quality or worker health. Source failures retain confirmed data for
the current filter/page with a warning and block forward paging. Permission denial
clears that data; matching replies recover without losing unapplied filters.
Trend/sparkline history and saved recording status also check their source project.
Failed history reads retain only the same query's trace; failed recording-status
reads retain capture details while blocking Run, Stop and Delete. Matching replies
recover without replaying recording commands, and denied data is cleared.
Recipe workspace refreshes also verify the source of both the library (including
revisions, audit and policy) and recipe identity. A failed refresh retains the
selected revision and unsaved content, blocks dependent operations and requires a
matching-source refresh before editing or saving resumes.
PLC recipe-transfer status also checks its source before displaying history,
targets or verified records. Missing/foreign replies keep confirmed evidence marked
unavailable and block dispatch and forward paging. Matching reads recover without
replaying a transfer; permission denial clears the affected status.
Image-picker and recorded-tag searches also check their source project before
accepting results. Foreign or missing identities show a read error, retain the
previous confirmed results and selections, and allow an explicit matching-source
retry. Media and file downloads retain their existing behavior.
Project history, revision comparisons and recovery-copy reads also verify their
source project. A failed history refresh retains confirmed history, browser copies
and the restore reason, and blocks staging until a matching refresh succeeds.
Engineering connection diagnostics and PLC-tag browsing also check their source
project. Foreign or missing identities show an error without replacing tag choices
or metadata. Browsing and refresh remain explicit actions, with no added polling.
Security administration also validates its source and consumed snapshot fields.
Failed refreshes retain edit drafts and block saves until matching data returns;
access denial clears the displayed configuration and offers an explicit retry.

Use **Activity** to inspect operator identity, control/tag context, requested
values and confirmed/denied/uncertain outcomes. Filter and export the journal;
its operation IDs also appear in API response headers. **Diagnostics** shows
connection/scan counters, tag quality/age and errors without requesting new scan
tags or writing equipment. The runtime header and Diagnostics identify routes
waiting for the first usable sample of a requested PLC tag or UDT member.
They also flag an established route whose requested samples are all unusable,
even while its transport stays connected. Open a control's quality badge to see
its logical tag, configured PLC address and route, and the reported fault.
With diagnostics viewing permission, the badge can open a filtered Diagnostics
tab while the original screen continues scanning. In the runtime header, use
**Inspect tags** next to an affected PLC route to open its **Needs attention**
list in Diagnostics.
Per-route timing separates worker queue delay, route lock wait, adapter reads,
scan start lateness and recovery. While a PLC route has fresh requested data,
addresses returning only bad samples wait at least 30 seconds between automatic
retries. A shared UDT read keeps its requested rate when a requested member is
usable. Loss of all usable data bypasses the delay, and applying a project clears
it so corrected bindings can be tried immediately.

Filter diagnostic tags by name, sample quality, and PLC connection or local HMI
source. JSON exports use the same tag filters. Invalid activity or diagnostics
responses retain the last readable page with a warning and block forward paging;
access denial clears the retained page.
Diagnostics also shows background worker health and retry state. Grant `activity.view` / `diagnostics.view` through HMI
groups; security administrators can inspect both. See
[journal behavior, recovery and retention](docs/activity-and-diagnostics.md).

History and saved-capture CSV links retain their originating project identity;
a stale link is rejected before export work starts. Fetched history exports also
verify project identity and CSV attachment headers before preparing a download.
Failures retain tag/range selections for an explicit retry. Activity/alarm CSV,
diagnostics JSON and command/recipe-transfer JSON links also retain project
identity and reject stale links before export data is read. Existing permissions
and unscoped API calls remain compatible.

### Languages

Open **Languages** in the builder, enter a language code/name, choose a flag, and
click **Add language**. Fill translations for the screen, controls, alarm messages
and operator UI text. Apply the draft, then use the flag button in the live screen
to switch languages. The dropdown contains only other configured languages;
new projects start with English only. Missing translations use source text.

The supplied Noto Sans SC font and 4:3 flag-icons SVGs are bundled locally. HMI
font sizes are reduced by approximately 4.5% to match Arial's x-height. The font
covers the tested Latin/Chinese/Japanese samples, but does not cover every script;
browser/system fallback remains available. The engineering editor stays in English.

### Alarm tag monitoring

In **Alarm setup**, add a trigger tag, type (`value`, `bit`, `lsbit`), trigger
value/position, message, priority and acknowledgement policy. Apply the draft.
The service samples the active configuration every 250 ms with no browser required.
Bit positions are one-based: position 1 represents PLC bit 0 in a 32-bit word.

Open [Alarms](http://127.0.0.1:8000/alarms) for searchable, filtered alarm lists,
selected/individual/all acknowledgement, direct banner links to captured causes and recovery steps,
related-screen navigation, attributed operator notes and event CSV export.
Acknowledgement records the first user and never clears the source tag.
Returned but unacknowledged occurrences remain visible. The project database
retains alarm state/history across restarts; simulator tag values themselves reset.
The built-in **Toggle simulated process alarm** action can be assigned to a button
for testing. Timed shelving supports required reasons, automatic expiry and early
restoration through a separate group permission. Monitoring/history continue;
global totals still include shelved alarms and the runtime banner shows their count.
Polling can miss short pulses. Remote PLC handshakes and audible/silence behavior
remain open; production commissioning remains separate work.

See [operator alarm workflows](docs/alarm-workflows.md) for filters, permissions,
export and retention, and [language and alarm semantics](docs/languages-and-alarms.md) for trigger,
translation, persistence, quality and retention details and the FactoryTalk ME references.

The default project database is `.local/project.sqlite3`, relative to the working
directory. It retains draft and active screens across restarts. Simulated tag
values reset when Python restarts. To use a separate project database:

```powershell
.\.venv\Scripts\openhmi.exe --project .local/another-project.sqlite3
```

Concurrent editors use revision checks. A stale save/apply opens a three-way
recovery review with explicit choices for overlapping edits. Local candidates
survive reload in per-project/account/tab browser storage, and can be retained or
merged on the server. Unavailable browser recovery storage has a persistent
warning, local retry and JSON export; server draft saves remain independent.
When tab session storage is available, a separate recovery copy retained after a
storage fault reopens for review on reload, without automatically saving or applying.
Revisions distinguishes incomplete browser-copy reads from an empty list and
keeps readable copies available for review while reporting storage failures.
After a reviewed merge in the editor or Revisions, failed browser-copy cleanup
has a separate retry; copies changed since review are preserved rather than
removed. The editor gives subsequent edits a separate recovery key while an
older copy is preserved.
Recovery JSON imports check their envelope, revision and project identity before
review; Python remains responsible for validating the complete project.
New recovery selections supersede pending file/server-copy reads. Closing a
review prevents late results from reopening it.
History refreshes also ignore older replies and errors once a newer refresh starts.
Malformed or mismatched revision comparisons show a retryable error and keep
staging unavailable instead of reaching the renderer.
Merge previews validate conflict choices and completion before enabling save;
failed previews leave the local recovery JSON available for export.
Revisions supports comparison, screen-only/full-project
draft staging and rollback into a new applied revision. See
[project history, migration and recovery](docs/project-recovery.md). Previous browser-local GrapesJS prototype saves are
left in browser storage and are not automatically imported into this format.

### Login and security groups

Enable HMI login by creating the first local administrator (password is prompted):

```powershell
.\.venv\Scripts\openhmi-security.exe --project .local/project.sqlite3 --user admin
.\.venv\Scripts\openhmi.exe --project .local/project.sqlite3
```

Choose **Open HMI login** and open **Security** after signing in. Create HMI groups, choose
their permissions, and assign local users or Windows users/groups. Windows login
verifies credentials on the Windows server and maps authenticated SIDs to HMI groups.
It uses an explicit credential prompt; automatic browser SSO is not implemented.

Select an **Action button**, **Numeric input** or **Text input** in the designer,
choose its allowed HMI groups, and apply. Unauthorized users see colored lock
symbols; clicking a locked area opens the group/permission legend. Python
checks the same permissions and active binding on every action or value write.
Project editing, alarm acknowledgement and recipe operations also use HMI permissions.
New projects show **Unsecured simulation** until the first administrator exists.
Numeric/text edits support HMI limits or limit-tag bindings and touch entry.
A live apply requires fresh input for any edit already in progress.
Runtime keypad and login text can be translated in **Languages**. On-screen
keys edit at the cursor and replace selected text. Key rows wrap on narrow displays.
The **Current login user** control displays the signed-in user. **PLC login**
settings optionally publish a claimed station's user and mapped DINT privilege bits.
See [touch entry and PLC identity](docs/touch-entry-and-identity.md) and
[security setup, permissions and Windows behavior](docs/security.md).

Publication-status reads reject missing or foreign project identity. During an
uncertain renewal, the station retains last confirmed identity feedback and
blocks publication actions until matching status returns. Recovery keeps renewal
paused until the operator explicitly resumes; claim/release behavior is unchanged.

### Recipes

Use **Security** to assign recipe permissions to HMI groups and their users.
For example, assign Engineers and Approvers to an author who also approves changes.

Open **Recipes** and **Recipe editor** to create recipes, add parameters and a
PNG/JPEG product image, and record a reason for each change. Each save creates a
new content revision. Submit and approve it for production; the author may also
approve when their account has that role. Approval records the signed-in user.
The SQL history retains field changes, review decisions and load operations.

Both test and approved recipes may be loaded. Loading copies the recipe and its
`RecipeProductionApproved` Boolean to the simulator. Later library changes leave
that copy unchanged until explicitly loaded again. The PLC will own the decision
to run, reject parts or inhibit operation; there is no mandatory stopped-machine
gate. Actual PLC transfer is future adapter work.

Drop **Selected recipe** onto a screen to show the loaded product and its image.
An administrator can freeze editing, approval or loading separately and optionally
bind those operations to Boolean permit tags. See [recipe setup and semantics](docs/recipes.md)
for account roles, change policy, persistence and transfer boundaries.

### Python customization

Start with the included example:

```powershell
.\.venv\Scripts\openhmi.exe --handlers examples/custom_actions.py
```

Select an action button and choose **Half fill simulated tank** in its Action
property, then apply the screen. The example module contains:

```python
def half_fill(app):
    app.driver.write("TankLevel", [50.0])

def register(app):
    app.register_action("half_fill", "Half fill simulated tank", half_fill)
```

The selected local module runs as trusted Python at startup. Project data stores
only action names; the browser cannot upload/execute Python source. Handler edits
currently require restarting the server. An integrated Python editor and deliberate
module reload are planned. Screen-only changes already apply without a restart.
If a saved screen uses a custom action, start with that handler module again.

The [supervised computation-worker foundation](docs/python-workers.md) is now
available for explicitly selected trusted JSON functions, with deadlines,
cancellation, bounded restarts and fault reporting. Current-source and qualified Windows launchers accept
`--worker-handlers PATH --worker-timeout 5`, and source code can opt in through
`create_app(worker_handlers=...)`, to expose worker actions in the designer,
with parent-side permissions/audit and stale-result checks. Existing `--handlers`
callbacks remain in-process; worker results never cause implicit tag writes.
Actions may now declare read-only logical tag inputs with `read_tags=[...]`.
The parent supplies cached values with quality/timestamps; missing or unusable
tags have null values. These snapshots add no extra PLC traffic or direct worker writes.
An action may separately declare `commands=['cycle']` and explicitly return
`propose_command('cycle')`. The parent rechecks authority and submits through the
existing durable command service, retaining permits, channel ownership and no
replay. Ordinary JSON results never trigger a command. See the
[command proposal guide](docs/python-workers.md#explicit-command-proposals).
Worker backups use format version 2 and restore Python for review without
executing it. Project switches retire the worker; recovery launches suppress
startup Python. Windows ZIP/standalone worker qualification now passes on the
[recorded offline candidate](docs/python-workers.md#windows-candidate-qualification).
That record now includes snapshots, command proposals and both managed-launch formats.
The downloadable Alpha 1 predates workers; use a current source build for this feature.
Diagnostics now shows worker status and offers an audited restart to project
editors. Recovery checks source identity, budget and project context; it never
replays the previous action or silently loads edited Python.

The server binds to loopback. Without configured HMI security accounts it provides
unsecured simulation actions; after bootstrap, mutations require HMI permissions.
Real equipment access and commissioning remain separate work.
Stop it with Ctrl+C.

## Architecture

The designer's **Control packages** page now exports selected controls, canvas
groups and placed UDT faceplates to portable JSON. Import previews tag/group
mappings, includes required images/translations, and stages an atomic draft with
fresh instance IDs. Apply remains a separate step. See
[portable control packages](docs/control-packages.md) for format limits and usage.
The recorded Windows ZIP/standalone candidate now passes transfer, restart and
atomic-rejection checks; the public Alpha 1 download remains unchanged.

See [the live builder architecture](docs/architecture.md) for requirements and the
Anvil, Puck and Craft.js assessment. Puck is the current editor foundation; Anvil
informs the Python-focused development experience; Craft.js remains an alternative
for deeper editor customization. FUXA is a feature reference only and will not be adopted.
AdvancedHMI interface/project compatibility is no longer a project requirement.

The server validates a typed, versioned OpenHMI screen schema rather than storing
raw HTML/CSS or Puck internals. SQLite transactions protect draft/active updates.
Existing viewers poll for new active revisions; tag state remains owned by Python.

Next work: [packaged installation and lifecycle](https://github.com/votecoffee/OpenHMI/issues/9),
[Python IDE and reload (deferred)](https://github.com/votecoffee/OpenHMI/issues/2),
[PLC hardware acceptance](https://github.com/votecoffee/OpenHMI/issues/3),
and [equipment controls/operator validation](https://github.com/votecoffee/OpenHMI/issues/4).

## Development plan

The next work focuses on ControlLogix scan performance and recovery, visible
PLC data quality, and Windows runtime resilience. The no-code
[Web Browser / Camera View](docs/web-browser-camera.md) supports a fixed address
or PLC STRING selection and an optional PLC refresh trigger. See the
[runtime readiness roadmap](docs/runtime-readiness-roadmap.md) for the driver
assessment, product references, and acceptance gates. The
[offline restart drill](docs/runtime-soak.md#forced-process-restart-drill) checks
that pending commands reconcile without replay after a forced runtime process
exit. Endurance testing is deferred. Managed Windows [package launch](docs/package-management.md)
also provides a configurable Ctrl+C shutdown deadline and an opt-in exit
watchdog that starts recovery with PLC acquisition held.

See the [milestone-based development plan](docs/project-plan.md) and
[GitHub milestones](https://github.com/votecoffee/OpenHMI/milestones).
The verified software baseline and M1 operator activity/diagnostic workflows are
complete as software checkpoints. M3 now includes offline-verified command
contracts, no-code bindings and versioned recipe transfer/copy verification.
Equipment acceptance remains open. M4 project revision/diff/staging, stale-editor
merge recovery and migration/restore checks are also delivered offline. The next
checkpoint is a fixed Windows candidate and a repeatable no-code operator
workflow, followed by read-only bench and target-station acceptance. Use the
[offline scan baseline](docs/plc-bench-acceptance.md#run-the-offline-scan-baseline)
and [read-only PLC bench procedure](docs/plc-bench-acceptance.md) for M2 evidence.
Use the [Windows pilot acceptance matrix](docs/pilot-acceptance.md) for M6.
The integrated Python IDE remains deferred.

## Maintainers

[@votecoffee](https://github.com/votecoffee).

## Contributing

Controls, chart families, canvas rendering and engineering settings use focused
modules. Shared editors, cached readouts and protected operator actions have
separate owners. Runtime image controls use pure asset references; uploads and
library selection remain in their editor module. Existing imports and saved
projects remain compatible. Choice and UTC limit editors are independent of runtime
input handlers. Alarm setup has a focused panel; shared language-tab draft state
is retained. Project metadata, translation-key enumeration and UI message catalogs
have pure owners. Localization context and the flag selector are separate modules
with compatible legacy imports. Permission checks and security controls are also
separate from login and administration. See the
[module boundaries](docs/architecture.md#module-boundaries-and-compatibility-checks)
and [contract coverage](docs/contract-coverage.md) when extending the application.
The server composition root delegates API, browser-page and static-asset routes
while retaining lifecycle and resource ownership.

Thank you to [Sergio Gallegos](https://github.com/sergiogallegos) and
[OpenWebHMI](https://github.com/sergiogallegos/OpenWebHMI) for architectural and
engineering-workflow references, particularly portable widget exchange, isolated
Python scripting, and evidence-based change review. These ideas inform OpenHMI's
[roadmap](docs/project-plan.md#planned-extensions-from-the-openwebhmi-review);
implementation and validation are tracked separately. As each item is implemented,
we will add feature-specific credit here and in its documentation, identifying
the exact reference and any adapted material with the required license notices.

The [focused contributor/review workflow](docs/contributor-workflow.md) and its
three repository skills now apply those review ideas to OpenHMI control authoring,
change review and Windows release verification. This is independently written
guidance inspired by his [review skill](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/.agents/skills/openwebhmi-merge/SKILL.md)
and [review template](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/agents/review-template.md);
no external code or template text was copied.

The [Python worker host and parent adapters](docs/python-workers.md#design-credit) also use
design inspiration from Sergio's supervised scripting
[host](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/host.rs)
and [worker](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/crates/scripting/src/worker.rs).
It is independently implemented in Python; no external code was copied.

The [portable control-package workflow](docs/control-packages.md#design-credit)
also draws on Sergio's [widget export/import guide](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/widget-export-import.md):
human-readable versioned fragments and fresh imported identities. Its validation,
mapping and atomic draft/asset integration are independently implemented for OpenHMI.

The initial reviewed
[control-extension contract](docs/control-extension-contract.md) also credits
Sergio's [component types](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/types.ts)
and [registry](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/registry.ts)
for combining defaults, property definitions, bindings and rendering in explicit
registrations. Numeric Stepper and the read-only LED Display now use a shared
reviewed registry and public authoring boundary. This implementation is
independently written, with no external code copied. Both saved controls pin
their extension versions; unversioned controls migrate without
changing configured values. Unsupported requirements fail save/import, and the
runtime shows a local unavailable warning if incompatible data reaches it.
General plugin support remains planned.

The initial
[offline source export/validation CLI](docs/project-source.md) draws on Sergio's
[open-project authoring plan](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/planning/agent-authoring.md):
stable IDs, deterministic text and relative assets, with runtime/history authority
kept in SQLite. This Python implementation is independent; no external code or
text was copied. CLI-prepared source can be previewed and staged through protected,
revision/base-checked APIs with atomic image/recovery storage and audit receipts;
Apply remains separate. Local two-clone tests now cover independent edits,
preserved Git conflicts and clean Windows-style checkouts; unresolved markers
produce explicit diagnostics. Source v2 now retains a checked base snapshot for
ID-aware three-way previews, explicit conflict choices and atomic merged staging.
Invalid combined configurations cannot stage. **Source preview** now renders
read-only screen snapshots, retains the last valid screen on failed edits, and
lets you review/download explicit conflict choices. Cached values are shown only
for unchanged bindings; preview adds no acquisition or control actions. Staging
and Apply remain separate. Opt-in `export --secret-tag NAME` uses source v3 to
omit selected string-tag initial values and retain the destination values at
staging; preview stays redacted. This is source omission, not a credential vault.
Optional `--handlers`/`--worker-handlers` include authored Python without executing
or reformatting it; `extract-python` copies declared files into a new review folder
with SHA-256 receipts. Installing/loading reviewed code stays an explicit local
deployment step. Continuous live preview and an integrated Python IDE remain deferred.

The initial [project presentation profiles](docs/project-themes.md) draw on Sergio's
[project theme editor](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/docs/theme-editor.md),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: project-owned settings shared
by designer/runtime with CSS-variable fallbacks. This implementation is independent;
no external code/text copied. Editable status colors and browser-local mode are
not adopted; OpenHMI retains its HPHMI status semantics.

The [workflow indicator](docs/workflow-steps.md) draws on Sergio's
[multi-step indicator](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/Stepper.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: stable step identities and
orientation in a dedicated process indicator. Independently written; no external
code/text copied. OpenHMI adds explicit PLC codes and quality handling, with no
inferred completion or automatic first-step fallback.

The [tag grid](docs/tag-grid.md) draws on Sergio's
[DataGrid](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/DataGrid.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: typed read-only presentation
and page rendering. Independently written; no external code/text copied. OpenHMI's
initial dataset is scalar HMI tag rows with individual quality, without JSON/SQL
datasets or generic query access.

The [canvas tabs](docs/canvas-tabs.md) draw on Sergio's
[Tabs component](https://github.com/sergiogallegos/OpenWebHMI/blob/c6176c071ab0f769c5b9a446e861786363c6425e/packages/component-library/src/components/Tabs.tsx),
reviewed at `c6176c071ab0f769c5b9a446e861786363c6425e`: identified panels and a
selected child view. Independently written; no external code/text copied. OpenHMI
uses member partitions, manual keyboard activation and explicit widget lifetimes.

Keep end-user workflows free of web implementation details. Prefer declarative
bindings and common actions before requiring custom code. Keep drivers independent
of editor controls and preserve active tag state during screen updates.
See the [control-extension workflow](docs/extending-controls.md) and
[contract coverage and remaining gaps](docs/contract-coverage.md) before adding
controls, saved fields or API behavior.

The Python suite includes frontend/backend contract tests, so install Node 20+
and run `npm ci` before running it. These tests build the real palette configuration
in memory, compare its control kinds with Pydantic, and check complete control and
project serialization round trips, including optional fields and Unicode text.
They also compare UDT faceplate bindings with backend expansion and validate
real browser write, button, subscription, project save/apply and alarm
acknowledgement payloads against the router models. Trend capture commands,
identity station claims/renewals/releases and binary image uploads also exercise
the actual browser helpers, including project headers and encoded Unicode paths. Catalog rebuild checks cover
tag-option freshness and numeric versus text choices. Family/category coverage
checks reject missing or duplicated controls, and engineering integration tests
feed the real draft catalog through browser pickers and backend validation.
Command, activity and diagnostics consoles have focused view modules; the original
operations module retains compatible exports.
Identity-session validation and reads live in a focused module; SQL-backed
contracts cover local sessions, expiry, permission changes and mocked Windows mappings.
Selected-recipe validation has a focused module and real SQL lifecycle contracts
for typed values, image references, approval metadata and independent loaded copies.
Alarm snapshot validation is shared with SQL lifecycle contracts covering
acknowledgement, shelving, trigger quality, stale evaluation and retirement.
Applied-project validation shares the real palette fixture and SQL active-response
contracts for control families, secondary screens, faceplates and canvas metadata.
Tag-status normalization shares acquisition-response contracts for held/pending
state, partial faults, stale recovery and lightweight diagnostics polling.
Alarm-console query contracts bind actual filter, paging, detail, note and CSV
URLs through SQL-backed routes, including UTC conversion and exact cursor strings.
Detailed alarm-response contracts share DOM-free validators and reject incoherent
paging while preserving nullable and legacy metadata. Alarm note/shelve/restore
mutation contracts cover production request helpers, strict models, attribution,
permission denials, stale restore guards and audit receipt/error propagation.
Shelving-list contracts cover ordered pages, exact cursors, row compatibility
and the full 100-character alarm ID range for paging and restoration. Recipe
create/revise/transition/select helpers share tested content normalization and
strict request contracts, preserving review/selection versions and loaded copies.
Recipe policy and raw image-upload helpers also have version, permission, binary
payload, image normalization and failure-recovery contracts. Recipe session UI
and authentication helpers are separate, with contracts for local cookies, HMI
account delegation, expiry, strict login/logout models and sign-out recovery.
Recipe transfer history, exports and dispatch now have a focused HTTP registrar.
Standalone tests use an in-memory activity journal to check identity attribution,
authorization and journal failures before dispatch, alongside existing SQL,
simulator and browser transfer contracts. Complete OpenAPI output is unchanged.
Recipe library reads and protected revision/selection/policy adapters also have
an independent registrar module. Assembly retains service ownership and legacy
model imports; standalone HTTP tests protect typed payloads, identity forwarding,
validation and error boundaries without constructing a recipe service or driver.
Runtime and workspace requests share project-instance guards and response context
headers. Stale-project rejections and generated workspace HTTP errors include the
request project identity. Cross-language checks preserve operation receipts and
confirm that a new identity header cannot rebind a stale browser or replay writes.
Runtime lifecycle ownership is separate from application assembly and worker
scheduling. Partial assembly/startup failures close constructed resources, preserve
the original failure and continue past individual cleanup errors. Assembly and initial-sample
cleanup do not invoke identity publication; normal shutdown still drains
workers before stopping trends, clearing identity, closing acquisition and storage.
PLC shutdown logs client-close failures and isolates each route close attempt so
one route cannot skip the others. Active scans drain before cleanup; close failures
do not replay writes or automatically reconnect a route.
Partial worker startup drains every task already created. Repeated cancellation
waits for active callbacks, executor shutdown, initial alarm sampling and resource
cleanup before propagating cancellation; it does not abandon work using the
project database or PLC driver.
Project switching keeps the current runtime until the candidate starts. Startup
failures return a readable 503; cancellation drains candidate/previous cleanup
before releasing the workspace lock. Post-switch shutdown errors identify that
the new project is already open and require reload/review before further changes.
Workspace lifespan cancellation also closes its owned runtime.
Background project create/import/export operations retain the workspace lock
through cancellation until their thread finishes. Completed files are not undone
or automatically retried; review the project library after an interrupted request.
Failures while cancellation is pending are logged without hiding cancellation.
New projects and imports are staged before publication. Support files are ready
before the completed database becomes visible; existing files are never replaced.
Orphan support/SQLite recovery files block name reuse. Failed attempts roll back
only unchanged files they own; changed artifacts or companions beside a visible
database are retained for review, including imported PLC connection holds.
Projects now includes a read-only file inventory for known support and SQLite
recovery files. It shows database association and entry type without reading
contents or following links, with bounded paging and incomplete-scan indications.
Project-management permissions apply. The panel retains confirmed results on bad
replies, clears denied data, and supports manual refresh without changing files.
The main library listing and create/import/open acknowledgements are validated
before display, field reset or navigation. Unavailable listings and uncertain
operation results require a successful manual refresh before further operations;
requests are never automatically replayed. Confirmed success messages survive
listing refresh, and denied library data is cleared.
Complete-backup downloads use a focused binary helper with the shared pinned
project header, bounded reads and archive structure checks. Success and handled
failure replies are private/no-store; export failures give sanitized guidance.
SQL/HTTP/JavaScript and headless browser checks cover denial, malformed replies,
explicit recovery and byte-for-byte downloads without automatic replay.
Recipe transfer helpers cover history/status query separation, revision-guarded
dispatch, audit receipts and JSON export using simulator-only contracts.
Transfer response guards retain readable history on malformed replies, disable
actions while unavailable, and clear inaccessible data on authentication denial.
Dispatch receipts must match the requested target/revision and durable transaction;
ambiguous replies show verification guidance and refresh status without replay.
Recipe library validation retains readable history and unsaved edits on refresh
failure, blocks writes until recovery, and offers retry after initial-load failure.
Recipe session/sign-in/sign-out replies are validated before identity updates.
Recipe readouts and parameter editing now use focused component modules, with
legacy exports and palette bindings preserved. Recipe authentication handlers
have a focused HTTP registrar while retaining existing model imports and OpenAPI
references, cookies, origin checks and HMI delegation. Recipe image read/upload
handlers also have a focused registrar; streaming limits, permissions, normalization
ownership and public cache/security headers are preserved.
Chart series editors now live in `chart-fields.jsx`, independently of live chart
rendering and localization. Existing chart imports remain compatible; contract
checks exercise actual field edits through the Python models and serializers.
Tank/gauge graphics and styles also have a focused module, so process indicators
do not import the chart runtime. Quality and range decisions remain in the
process control, with rendering checks for stale/bad data and clamped geometry.
Earlier verification notes are retained in the [checkpoint history](docs/maintainability-checkpoints.md).
Activity/diagnostics query contracts send actual browser-generated URLs through
the registrar, covering filters, UTC dates, paging, export permissions and headers.
API regression checks also preserve validation precedence and the saved draft
when a candidate contains multiple invalid bindings. Driver regression checks
cover subscription expiry/release, shared demand, independent caches, snapshot
isolation and compatibility with existing sample/lease/deadline dictionary access.
Scheduling and receipt publication have focused components; regression checks
also cover changing requested UDT members during an in-flight scan, failed-write
isolation across aliases/routes, and polling-owned display updates after verified
writes. Logical write checks and readback comparison use shared pure rules.
Read-only diagnostics projection is separate from HTTP registration; regression
checks preserve a coherent catalog generation across snapshot release, route fault
precedence and value-free output.
Tag-catalog reconciliation and route-status projection have separate modules;
tests cover local edits across applies, route replacement, held acquisition,
legacy catalog access and independent diagnostic results. Project/control schemas
and defaults live in `openhmi.project_models`, separately from SQLite revision
persistence; legacy imports from `openhmi.projects` remain supported. Schema-only
validation is tested in a fresh process without loading the store or SQLite.
Control schemas have input, image, process/chart, machine/action and readout
families over shared bases. Compatibility tests cover family exports, the
canonical control union and legacy imports. Canvas layouts and PLC identity
configuration have standalone model modules; schema-only validation is checked
without importing their services, HTTP frameworks or Pillow.
No browser or PLC is needed for the contract tests.

Run local checks (browser checks require installed Google Chrome):

```powershell
npm.cmd run build
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npx.cmd playwright test
```

Browser checks manage in-memory simulation servers on ports 8765 and 8766,
using synthetic accounts for recipe and HMI security validation.
No automatic GitHub Actions workflows are configured. Keep machine/customer data
and credentials outside tracked source; `.local/` is ignored for local artifacts.

Start with the [offline candidate handoff](docs/offline-handoff.md) for verified
artifact identities, a launch/import procedure and the qualification/deferred-gate
matrix. The [fixed offline candidate rehearsal](docs/windows-package.md#fixed-offline-candidate-rehearsal)
checks a source-bound Windows package, reference backup and selected headless
workflows on the frozen executable. It uses new PLC-free fixture libraries;
controller, target-station and endurance acceptance remain separate. The initial
[build-PC candidate record](docs/pilot-acceptance.md#fixed-offline-candidate-record)
and [managed launch/stop record](docs/pilot-acceptance.md#managed-candidate-record)
are available. The [bounded watchdog recovery record](docs/pilot-acceptance.md#watchdog-candidate-record)
adds held-acquisition and uncertain-command checks. The
[watchdog failure record](docs/pilot-acceptance.md#watchdog-failure-record)
also verifies retry-budget exhaustion and refusal of an altered installed payload.

## License

[MIT](LICENSE), copyright 2026 votecoffee. Puck, React and other dependencies retain
their own licenses; the asset build includes dependency license texts and bundle
notices. No Anvil, Craft.js, FUXA or AdvancedHMI code or assets are vendored.
The supplied Noto Sans SC font is included under SIL OFL 1.1 and flag-icons SVGs
under MIT; their license files accompany the assets. See
[language asset details](docs/languages-and-alarms.md).
