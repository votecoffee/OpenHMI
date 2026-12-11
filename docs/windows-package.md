# OpenHMI portable Windows preview

Download the self-contained [Windows x64 alpha](https://github.com/votecoffee/OpenHMI/releases/tag/v0.1.0-alpha.2).
Extract the complete ZIP and double-click `OpenHMI/Start-OpenHMI.cmd`, or use
the commands below. The [local showcase](showcase.md) is a separate optional
backup download and contains no PLC connection.

The same release also includes `OpenHMI-0.1.0a2-windows-x64.exe`, a single-file
application. Run it with `--open-browser`; no `_internal` folder or extraction is
needed. Both formats keep projects in the normal external project library. The
single-file app extracts its bundled runtime to a temporary directory at startup;
keep the ZIP format for side-by-side managed package installation.

This package is an unsigned development preview. It contains the Python runtime,
Python dependencies, browser designer/runtime, Noto font and configured flag
assets. The HMI developer needs Windows x64 and a browser; no Python, Node, npm
or internet connection is needed to run the extracted package.

The public [Alpha 2](releases/v0.1.0-alpha.2.md) bundles CPython 3.14.11 and has
its own clean-source package, runtime and public-download checks. The earlier
[private qualification](patched-runtime-qualification.md) retains its separate
artifact identities. A clean Windows machine, target account/domain, controller
and operator display still require acceptance. No Windows service is installed by this preview.

## Start and stop

Extract the complete ZIP into a new application folder. Keep `OpenHMI.exe` and
its `_internal` folder together. Open PowerShell in that folder:

```powershell
.\OpenHMI.exe --self-check
.\OpenHMI.exe --open-browser
```

Open <http://127.0.0.1:8000> if the browser does not open. The program runs in the
console. Stop it with **Ctrl+C** and wait for application shutdown to complete.
Use [managed package launch](package-management.md#managed-shutdown)
for a configurable deadline after Ctrl+C and an opt-in
[exit watchdog](package-management.md#exit-watchdog).
Closing the browser leaves the runtime running. Restart by running the same
command. OpenHMI reserves its local port before opening the project or running
custom Python handlers. If the port is occupied, select a free one with `--port`.
The runtime begins serving HTTP after the workspace finishes startup. If
workspace initialization fails, the executable exits with an error recorded in
the runtime log.
This preview binds only to the local computer, using one server process.
It does not configure remote HTTP/HTTPS access or automatic startup.

By default, projects are stored in `%LOCALAPPDATA%\OpenHMI\projects`, independently
of the application folder and current working directory. The initial database is
`Default.openhmi.sqlite3`. Use **Projects** in the browser to create/open projects
and export/import complete backups. To use a different library or port:

```powershell
.\OpenHMI.exe --project 'D:\HMI Data\projects\Line1.openhmi.sqlite3' --port 8010 --open-browser
```

One launcher process owns a project-library folder at a time, including project
switching and administrator setup. A second launcher exits with an ownership
message. A stopped or crashed process releases its OS lock automatically; the
remaining `.openhmi-runtime.lock` file does not indicate a running process. This
guard covers this launcher; direct Python API access and old launches cannot be
made safe by a lock they do not use. Keep databases on local storage and do not
run another runtime or security utility against the same library.

## Check the target account before first start

Sign in as the Windows account that will run OpenHMI. Create the intended project
library and log folders if needed, then run the preflight from the extracted folder:

```powershell
$library = 'D:\HMI Data\projects'
New-Item -ItemType Directory -Force -Path $library, (Join-Path $library 'logs')
.\OpenHMI.exe --preflight --project (Join-Path $library 'Line1.openhmi.sqlite3') --port 8010
```

Preflight reports package dependencies and assets, temporary file creation and
cleanup in both folders, write access to any existing project database and active
log file, and whether OpenHMI can bind the selected loopback port at check time.
Use `--log-dir` if you plan to store logs elsewhere. Each check appears in the
JSON output. An unsuccessful check returns exit code 1. Preflight leaves the
project contents intact and starts no HMI server or PLC connection. Target
credentials, HMI group assignments and runtime behavior are verified separately.

## Create a local administrator

Stop the runtime first. The bundled command prompts for the password and its
confirmation; passwords are not supplied as command-line arguments:

```powershell
.\OpenHMI.exe --create-admin admin
```

Use the same `--project` path when running a custom project. Sign in to the HMI
and use **Security** to manage users, local application groups and Windows
account/group mappings. Administrator setup rejects an existing account. The
packaged runtime does not create a default password or bypass existing security.
For Windows login deployments, run the [saved mapping check](https://github.com/votecoffee/OpenHMI/blob/main/docs/security.md#review-saved-mappings-on-the-target-windows-host)
on the target host before testing credentials.

## Logs, diagnostics and Python customization

The console and `<project library>\logs\runtime.log` receive runtime logs, with
three rotated backups of up to 5 MiB each. `--log-dir` selects another folder.
Logs can contain local file paths, request paths and error details; handle them
with the same care as the project. The protected **Diagnostics** and **Activity**
pages provide the existing cached diagnostics/CSV and operator journal exports.

Trusted Python customization remains available with `--handlers <path>`. Standard
library and bundled dependency imports are available. Arbitrary third-party
Python packages are not installed into a frozen application; use the documented
source/venv installation or build a reviewed package containing those dependencies.
Custom handlers load at startup; integrated Python editing/hot reload is deferred.

## Update, rollback and removal

Use the bundled [package manager](package-management.md) for hash-verified
side-by-side installation, activation and launch. Manual extraction remains
available; neither approach changes existing project data automatically.

1. Stop OpenHMI, retain the old application folder, and export complete backups
   from **Projects** before updating. Back up trusted external handler files too.
2. Extract the new ZIP into a separate folder. Run `--self-check`, then run it
   with the same `--project` path. Replacing binaries does not replace project data.
3. Verify users/groups, images/recipes, alarms/history and project recovery before
   accepting the update. Schema migrations are recorded in the project database.
4. For rollback, restore a pre-update backup into a separate project/library and
   use the retained matching application version. An older executable is not a
   promise of backward database compatibility after a migration.

To remove the preview, stop it and remove only its extracted application folder.
Projects, logs, backups and external handlers are retained outside that folder.
No installer/uninstaller changes the registry, services or startup configuration.

`manifest.json` records build/source identity, dependency versions and SHA-256
file hashes. The ZIP has a `.sha256` sidecar. Hashes check integrity, not publisher
authenticity; code signing remains future acceptance work. Public alpha downloads
and their checksums are available on the linked GitHub release.
Python, font, flag, browser and Python dependency notices accompany the package.

Use the [release-verification checklist](release-verification.md) when preparing
or reviewing distributables in both Windows formats.

## Contributor build

Use standard CPython 3.14.11 x64 on Windows and a new dedicated environment.
Verify that `python` selects that exact interpreter; the builder rejects other
patch versions before touching output. Build assets once with Node 20+/npm,
then build the package with the pinned dependency set:

```powershell
python --version
python -m venv .local/windows-build-31411
.\.local\windows-build-31411\Scripts\python.exe -m pip install -r requirements/windows-build.lock
npm.cmd ci
npm.cmd run build
.\.local\windows-build-31411\Scripts\python.exe scripts/build-windows.py --output .local/windows-preview
```

The output directory must not already exist; the builder never replaces an old
package. Build work remains in a unique `.local/windows-build-*` directory.
Use `--work <new-folder>` to retain build files elsewhere and `--standalone` to
also produce the single-file EXE and its SHA-256 receipt. Both formats use the
same analysis and dependency set; the standalone EXE embeds the package notices.
Worker-capable candidate builds advertise `python-workers-v1` in their manifest.
Run `scripts/verify-packaged-worker.py --help` for the bounded offline worker
qualification drill; enabling a build capability alone is not runtime evidence.
Add `--extensions` to that verifier for declared tag snapshots and parent command
proposals, using a candidate advertising both extension capabilities. Run both
executable formats and repeat with `--managed` in separate new fixture folders.
Run the packaged-process drill against the extracted folder:

```powershell
.\.venv\Scripts\python.exe scripts/verify-windows-package.py --package .local/windows-preview/OpenHMI --work '.local/packaged process drill'
```

The drill requires a new work folder and retains its report, logs and synthetic
backup. It verifies manifest hashes, HTTP assets, second-runtime rejection, forced
restart and backup/restore while removing Python/Node from the child process PATH.
The backup drill checks that a locked canvas image and a saved trend CSV survive
restoration. It then stages a screens-only rollback on the PLC-free restored
copy and verifies the new revision, source revision, and retained recovery copy.
It kills only the exact subprocess handles it starts. This checks a packaged
process on the build machine, not a clean machine. Test Ctrl+C shutdown separately
in a console, along with the target identity/controller/operator environment.

The lock pins the tested build/runtime versions, not a cross-platform or
byte-identical reproducible-build guarantee. Review/update the lock deliberately.
The release's single-file variant uses the same generated PyInstaller `Analysis`
and `PYZ`. Its `EXE` receives `a.binaries` and `a.datas` directly with
`exclude_binaries=False`, adds the bundle's license/help files under `notices/`,
and omits `COLLECT`. Keep the existing icon/console options and use a new output
folder. Sharing the original build's work cache avoids repeating dependency
analysis. Verify the resulting EXE with self-check/preflight and a disposable
local-only runtime before distributing it. The ZIP's manifest and managed
installation checks apply to the ZIP format, not to the single-file container.
The build records whether source differs from its commit; distribute only a
reviewed, clean-source build. Build tooling follows the
[PyInstaller one-folder workflow](https://pyinstaller.org/en/stable/usage.html).

## Fixed offline candidate rehearsal

For the supplied fixed candidate, use the [offline handoff](offline-handoff.md)
for one launch/import procedure, artifact identities and the qualification matrix.
The contributor commands below reproduce specific checks rather than the manual
operator review.

For a fixed candidate, commit source first and pass `--work` to the builder to
keep transient build files in a uniquely owned scratch directory. The output
folder and build-work folder must be separate and new. Omitting `--work` keeps
the existing retained `.local/windows-build-*` behavior.

The package drill accepts `--archive <matching ZIP> --require-clean-source`.
It verifies extracted files and archive contents against the same manifest,
records the source commit and package/manifest hashes, and retains a
`reference-backup.zip` with its hash and project/revision identity. This reference
contains synthetic accounts, an alarm with recovery steps, a saved trend and a
group-protected numeric edit. The drill tests anonymous/unauthorized edit denial,
authorized editing, restart, import hold and recovery on PLC-free copies.

Contributors can then exercise the frozen designer/operator UI headlessly:

```powershell
.\.venv\Scripts\python.exe scripts/verify-packaged-browser.py --package <extracted OpenHMI folder> --archive <matching ZIP> --work <new owned scratch folder>
```

This bounded check requires the contributor Node/Playwright dependencies and
installed Chrome. It owns loopback ports 8765/8766 and refuses occupied ports.
It starts only frozen executables with Python/Node removed from their PATH,
initial connection hold and new PLC-free libraries. Selected maintained browser
cases cover drag/drop and binding, applying to an open viewer, alarms, trends,
login and protected touch entry. Screenshots, video and tracing are disabled.
JSON results, logs and fixture backups are retained in the work directory; copy
needed evidence to ignored durable storage before cleaning owned scratch.

The reference and browser backups are synthetic test fixtures, not customer
projects. The build-PC process/browser checks do not establish clean-machine,
operator-display, Windows/domain or controller acceptance. A separate
[managed runtime drill](package-management.md#fixed-candidate-managed-runtime-drill)
qualifies console-signal/deadline behavior on the build PC.
No soak or endurance run is part of either command.

Use `--grep <reviewed-case fragment> --expected-tests <count>` only for a focused
recheck. The runner restricts selection to its six reviewed PLC-free cases and
rejects unreviewed or miscounted choices before package/library access. The
[fixed candidate record](pilot-acceptance.md#fixed-offline-candidate-record)
distinguishes package source identity from later rehearsal-only corrections.
