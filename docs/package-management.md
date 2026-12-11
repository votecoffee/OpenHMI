# Managed preview installation and rollback

The Windows preview includes an offline package manager. It installs each version
beside earlier versions, verifies integrity and selects the application used on
the next launch. It does not install a Windows service or restart an operating HMI.
Clean-machine deployment and pilot acceptance remain open.

## Install and select a version

Run these commands from an extracted preview containing `OpenHMI.exe`. Substitute
the exact archive filename you downloaded. Check its expected checksum against
trusted release information before using the sidecar; a checksum supplied beside
an unknown download does not authenticate its publisher.

```powershell
$package = '.\OpenHMI-0.1.0.dev0-windows-x64.zip'
$expected = (Get-Content ($package + '.sha256')).Split()[0]
.\OpenHMI.exe package install $package --sha256 $expected
.\OpenHMI.exe package activate $expected
.\OpenHMI.exe package list
.\OpenHMI.exe package launch --open-browser
```

The package manager's default Windows application root is
`%LOCALAPPDATA%\OpenHMI\application`. Projects remain in
`%LOCALAPPDATA%\OpenHMI\projects`. An installation stores:

* `releases/<first 24 checksum characters>/OpenHMI`: complete application files.
* `installation.json` beside each application: original archive and manifest hashes.
* `active.json` at the application root: selected full archive checksum and prior selection.

The full SHA-256 is always the release identifier. A shortened folder name reduces
path length; the full identity is checked before reusing an existing directory.
Installation does not activate the version automatically. Reinstalling an existing
archive verifies its installed copy and refuses to overwrite changed evidence.

Use a separate local application root when needed; put `--root` before the command:

```powershell
.\OpenHMI.exe package --root 'D:\OpenHMI\application' install $package --sha256 $expected
.\OpenHMI.exe package --root 'D:\OpenHMI\application' activate $expected
.\OpenHMI.exe package --root 'D:\OpenHMI\application' launch --project 'D:\OpenHMI\projects\Line1.openhmi.sqlite3' --port 8010
```

`launch` also accepts `--log-dir`, `--handlers`, `--open-browser`, `--self-check`
and `--preflight`. It also forwards `--check-windows-mappings` and
`--check-windows-login <account>` for Windows login deployments. Preflight checks the selected executable and the target
storage and port without starting the HMI. See [target account checks](windows-package.md#check-the-target-account-before-first-start).
Current-source managers also accept `--worker-handlers <reviewed-file>` and
`--worker-timeout <seconds>` when the selected package manifest advertises
`python-workers-v1`. Keep worker source outside the application installation.
The initial launch forwards these options; watchdog recovery omits both Python
interfaces and holds acquisition. The published Alpha 1 predates worker support.
See the [frozen worker qualification](python-workers.md#windows-candidate-qualification).
The selected package is verified before execution. Projects and logs explicitly
placed inside the application installation are rejected. The runtime's existing
library lock prevents simultaneous launchers from owning the same project library.

## Managed shutdown

When running in a console, press **Ctrl+C** and wait for the managed launch
command to return. The runtime receives the console stop signal and gets a
30-second grace period by default. Set **--shutdown-timeout SECONDS** to a
value from 1 to 600 for a different grace period. The manager returns the
runtime's exit code if it stops during that period.

At the deadline the manager checks and terminates only the child it launched.
It allows up to five seconds to confirm termination and returns exit code
124 on a confirmed forced stop. Review the runtime log and reconcile pending
operations before starting OpenHMI again. The manager reports an error if
it cannot confirm termination. The deadline applies to **package launch**
after Ctrl+C. Direct launches follow the foreground runtime's shutdown.

## Exit watchdog

Enable bounded recovery explicitly for a named project:

    OpenHMI.exe package launch --project D:\OpenHMI\projects\Line1.openhmi.sqlite3 --watchdog-restarts 2

The default is zero retries. The count is a per-launch budget from 0 to 5.
After a nonzero runtime exit, the manager waits 2 seconds before the first
retry and doubles the delay for each further retry. It verifies and reuses
the original package and the project path supplied on the command line.
A normal exit or Ctrl+C ends supervision. Ctrl+C during the delay cancels
the retry. A shutdown forced by the managed Ctrl+C deadline also ends the
session.

A recovery launch holds PLC acquisition, including when another project is
opened in that recovery session. The runtime omits startup Python handlers
and the manager skips automatic browser opening. Review diagnostics and
uncertain operations before using **Apply live** to release the hold on
the open project. Projects that require startup handlers can be restarted
deliberately with the approved handler file. Watchdog events are printed
to the manager's stderr. Runtime diagnostics remain in the runtime log.

This watchdog responds to process exits. Use the managed shutdown procedure
for a stalled running process. Windows service registration and station
startup configuration are separate deployment work.

## Update and rollback

1. Export complete backups from **Projects**, retain external handlers and stop
   the runtime with Ctrl+C. Keep the existing application version.
2. Install the new archive using its expected SHA-256. Verify it with
   `package verify <full-checksum>`, then activate and launch it.
3. Check the project, users/groups, recipes/images, alarms/history and required PLC
   behavior before accepting the update. Installed binaries and project data live
   separately; activation changes only the application selection file.
4. To select an older application, use `package list`, then
   `package activate <older-full-checksum>` and launch again. Older versions are
   retained. Re-selecting an application does not reverse database migrations or
   PLC state: restore a compatible pre-update project backup into a separate
   library when rolling back across a schema change.

An already-running application continues using its original version. Selection
changes do not kill it, replay commands, clear project data or silently restart it.
There is no automatic package deletion/uninstall. Stop the runtime before removing
an installation folder deliberately; preserve the separate project/backup folders.

## Verification and failure behavior

The manager requires the expected archive SHA-256, a clean-source package manifest
and an exact file inventory with per-file hashes. It verifies installed metadata,
file inventory and hashes before activation or launch. Corruption, extra payloads,
encrypted entries, archive links, Windows path collisions, traversal and reserved
device names are rejected. Windows path handling follows the
[Microsoft filename rules](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file).
Symbolic links/junctions in installed application paths are rejected too.

Archives are limited to 256 MiB, 5,000 payload files and 1 GiB expanded size.
Installation validates and hashes the captured archive before publishing a new
version directory. Activation writes a flushed temporary selection and atomically
replaces `active.json`. Failed installs and selection failures before the atomic replacement leave the
prior selection intact; a committed selection stays selected. New failed staging/selection files are retained for inspection;
the manager does not recursively delete uncertain paths or overwrite unknown
selection formats. Concurrent package mutations use an OS lock.

Hashes detect integrity changes, not publisher authenticity or malicious packages
whose hashes are already trusted. Filesystem access controls, code signing and the
target installation account remain deployment acceptance work. This is an unsigned
preview, not a signed Windows installer or service deployment.

## Contributor check

The same manager can be exercised without changing the user's application root:

```powershell
.\.venv\Scripts\python.exe -m openhmi.package_manager --root .local/package-drill install $package --sha256 $expected
.\.venv\Scripts\python.exe -m openhmi.package_manager --root .local/package-drill activate $expected
.\.venv\Scripts\python.exe -m openhmi.package_manager --root .local/package-drill launch --self-check
```

Local fixtures cover tampering, path/case collisions, invalid metadata, interrupted
activation, retained previous versions, launch argument boundaries and unchanged
synthetic project bytes. These are software checks; perform the clean-machine,
service, identity, controller and operator-display acceptance gates separately.

## Fixed-candidate managed runtime drill

After `scripts/verify-package-manager.py` installs two reviewed archives into a
new drill root, exercise actual managed runtimes with:

```powershell
.\.venv\Scripts\python.exe scripts/verify-managed-runtime.py --manager <fixed OpenHMI.exe> --applications <drill applications folder> --release <candidate SHA-256> --rollback <prior SHA-256> --work <new owned drill folder>
```

This Windows-only contributor drill creates PLC-free project copies outside the
application root. It checks a selection change while the original runtime remains
running, the retained older binary's self-check, normal managed shutdown, a
reviewed shutdown-stall fixture and reopening its exact applied title/revision.
Watchdog recovery is enabled with one retry; an operator-requested normal or forced
stop must end the session without retrying. Each report records exit codes,
shutdown time, project state and zero remaining processes in its owned job.

Each controller gets a new hidden console and waits for assignment to an owned
kill-on-close job before launching the manager. The drill verifies the console's
client PID set and the runtime image handle before sending a console stop signal.
[Windows Ctrl+C rules](https://learn.microsoft.com/en-us/windows/console/generateconsolectrlevent)
make console isolation essential because Ctrl+C cannot be limited to one process
group. The [owned job](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)
contains failure cleanup. It does not send desktop keyboard input or signal an
existing console. No screenshot, browser launch, controller access or soak is used.

For the fixed `bd5324b` candidate, the build-PC record verifies normal exit 0,
forced deadline exit 124, empty jobs and database integrity after reopening.
The older release is used only for binary selection/self-check, not database
downgrade. Physical-console operation, Windows/domain, clean-machine, controller
and operator-display acceptance remain separate. See the
[managed candidate record](pilot-acceptance.md#managed-candidate-record).

## Fixed-candidate watchdog drill

`scripts/verify-watchdog-runtime.py` uses the same disposable two-version
installation as the managed stop drill:

```powershell
.\.venv\Scripts\python.exe scripts/verify-watchdog-runtime.py --manager <fixed OpenHMI.exe> --applications <drill applications folder> --release <candidate SHA-256> --other <prior SHA-256> --work <new owned drill folder>
```

The reviewed fixture contains a local-only command UDT and no PLC connections.
It dispatches one request, changes active package selection and ends only the
verified original runtime using its process handle. It confirms exit before
observing the single retry, following the
[Windows process contract](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess).
Recovery must use the original installed executable, hold acquisition, omit the
startup handler and retain hold across project switches.

The pending command must remain uncertain. The drill explicitly releases hold
only on the PLC-free fixture and checks fresh local protocol state: request
sequence zero, one transaction/requested event and conflict on another request.
This observes local behavior; it is not a physical PLC write trace. The recovered
runtime stops normally and its owned job must be empty. Loopback requests and
console/job ownership are shared with the managed stop drill. No browser,
desktop input, screenshots or soak are used.

The [watchdog record](pilot-acceptance.md#watchdog-candidate-record) covers this
bounded success path. Add `--scenario budget` in a new work folder to end the
recovered runtime with code 74; the manager must return that code without another
retry or server start. Add `--scenario integrity` to alter only the disposable
installation's `READ-ME.md` before ending the original runtime. Recovery must
return 1 with a hash-mismatch diagnostic and no second server start; the local
command remains pending without another dispatch. Both cases verify empty owned
jobs and SQLite integrity. Job process totals are recorded, not assumed to equal
the number of runtimes.

Run integrity last in a **fresh disposable installation**: it intentionally
preserves the altered installed file, original/altered evidence and prior active
selection. Do not point it at a normal installation or the canonical extracted
candidate. Reproduce subsequent cases by installing the retained ZIPs into another
new root, rather than repairing or deleting the altered evidence. The
[failure record](pilot-acceptance.md#watchdog-failure-record) covers both cases.
