# M6 Windows pilot acceptance

The current pilot remains offline. Use the [fixed candidate handoff](offline-handoff.md)
for the supplied package/reference backup, launch/import steps and a consolidated
qualification matrix. The station/controller rows below remain future acceptance
work; they are not instructions to connect the offline review to a PLC.

Use a designated non-production Windows station and an approved project copy.
Record the runtime and operator accounts separately. Before connecting a PLC,
complete the relevant [M2 bench checks](plc-bench-acceptance.md) and agree the
[M3 command](command-transactions.md) and [recipe transfer](recipe-transfers.md)
contracts. Keep project backups, controller addresses, identity mappings and
site evidence private.

## Identify the trial

Record the pilot machine and acceptance owner, Windows edition/build, domain or
workgroup, runtime account, browser/version, display resolution and scale, input
devices, languages, PLC model/firmware, and the approved tag/write boundary.
Record the package source commit and ZIP SHA-256, project backup SHA-256, active
project revision and an identifier for any trusted external handler.

Agree which rows below apply, who will execute them, and what limits determine a
pass. For each row retain the expected result, observed result, time, evidence
file and a disposition of pass, fail, deferred or owner-approved out of scope.

## Acceptance matrix

| Check | Run on the designated station | Evidence to retain |
| --- | --- | --- |
| Install and preflight | Verify the archive hash. Extract or install under the intended account. Run `--self-check` and `--preflight` against the intended library, log directory and port. Start with the approved launch command. | Manifest and hash, Windows build, account role, preflight JSON, runtime startup log and observed URL. |
| Runtime ownership and restart | Stop with Ctrl+C and record shutdown time and exit code. If managed launch is in scope, rehearse its configured [shutdown deadline](package-management.md#managed-shutdown) on a disposable project. Restart on the same port and library. Try a second launch against the same test library on a different free port. | Shutdown and restart logs, return codes and second-launch rejection. Verify the existing runtime kept serving its project. |
| Accounts and permissions | Run the [Windows mapping check](security.md#review-saved-mappings-on-the-target-windows-host) and [credential rehearsal](security.md#rehearse-windows-credentials-and-hmi-grants) if Windows login is in scope. With approved test accounts, exercise local and intended Windows login in the HMI. Check direct and group mappings, allowed and denied edits/actions, session expiry, logout, revocation and domain-unavailable behavior where applicable. | Private SID and credential rehearsal reports, expected and observed HMI groups, visible lock legend, denied operations and activity IDs. Exclude passwords and tokens. |
| Normal, abnormal and disconnected display | Use the approved normal and fault scenarios. Check color-independent state cues, bad-quality indicators, touch entry, focus order, dense screens and translated text at the intended display scale. | Operator-reviewed screenshots and observed input/display behavior by language and state. |
| Runtime fault isolation and recovery | Complete the [focused fault and restart checks](runtime-readiness-roadmap.md#m6--resilience-and-pilot-gate). Interrupt one PLC route while another serves fresh data. Verify quality and age, bounded recovery, continued independent work and reconciliation without replay after runtime restart. | Route and worker status, quality transitions, downtime, resource usage, logs and operation IDs. |
| Camera view, when in scope | Verify the approved camera on the operator browser and network. Exercise PLC address quality, manual and PLC-triggered refresh, and blocked or unavailable camera behavior. | Camera model/firmware, browser version, private test evidence and supported viewing modes. |
| Alarms, trends and history | Exercise the approved trigger, cause/recovery text, acknowledgement, history and any authorized shelving. Run and stop a trend or use approved trigger tags. Export the agreed history window. | Alarm occurrence and journal IDs, recovery text, trend/CSV samples and quality/timestamp observations. |
| Commands and recipes | On approved M3 channels only, verify permits, acceptance/completion, timeout/recovery and readback of the PLC-owned recipe copy and production bit. | PLC and HMI trace for each sequence, result, staging/copy verification and observed recovery. |
| Controller communication | Use the representative screen, alarm and historian demand. Compare the HMI read-call and address counters with independent controller-load and acquisition measurements. Perform only the agreed communication-loss drill. | M2 diagnostics snapshots, comparison, controller-side load readings, timing limits and recovery observations. |
| Live editing and revision recovery | On the project copy, apply a visible edit, compare the prior revision, stage a screens-only rollback, review the staged draft and apply it. | Old, edited and rollback revision IDs, source revision, reason, retained recovery copy and operator-visible result. |
| Backup and restore | Export a complete backup. Import it under a new project ID and check acquisition hold before any apply. Inspect saved users/groups, recipe data/images, alarms, history and recovery records as applicable. | Archive hash, original and clone IDs, hold status and observed preserved records. Confirm no command replay. |
| Application update and rollback | Back up the project, stop the runtime, then install and select the new binary. After checking the copy, select the retained prior binary. Use the matching pre-update project backup if database compatibility requires it. | Both binary hashes, selected version and startup evidence, preserved external files and recovery results. |
| Deployment and handoff | Record the chosen foreground or separately validated startup model, access scope, release/signing decision, support contacts and response to a failed check. | Owner-approved deployment configuration, deferred items and final decision. |

## Rehearse recovery before the pilot

The [Windows package drill](windows-package.md#contributor-build) verifies an
extracted executable with synthetic local data. It imports a backup, checks
acquisition hold, and exercises a staged screens-only rollback on the restored
copy. The rollback creates a new applied revision and keeps the saved image and
trend CSV. The [package manager drill](package-management.md#contributor-check)
checks application selection and rollback separately.

For target recovery, preserve the original package, project, backup and logs.
Keep imported PLC connections held while reviewing the restore. Applying a
reviewed configuration can release hold, so use the PLC-free rehearsal copy
until controller acceptance permits an actual apply.

## Sign-off

Review all applicable results with the engineering and operator owners. Record
the owner, decision, date and any accepted limits or remaining actions. The local
software drills can supply rehearsal evidence. Clean-machine, credential,
controller and operator acceptance require observations from their designated
environments.

## Fixed offline candidate record

The 2026-12-05 build-PC candidate was built from clean source
`bd5324bd726f9b3d38cb57e5342b3341c3ed9b39` with the pinned Windows build environment.
Its retained archive is `OpenHMI-0.1.0.dev0-windows-x64.zip`:

- Archive SHA-256: `a46bf353a9718b43b0c7fc760b790e66d5af67cc2efc5259526b3de8a3454128`.
- Protected reference backup SHA-256: `cef8691a82fe8e694b7251864cd0f987f5559ead39c691373daf52f955537edb`.
- Local package: `.local/candidates/offline-20261205-01`.
- Retained reports, logs and fixture backups: `.local/evidence/offline-candidate-20261205`.

The matching archive and extracted files passed manifest verification. The
packaged-process drill verified alarm cause/recovery steps, bounded edits,
anonymous/group denial and authorized editing, identity publication to local
fixture tags, saved trends, forced restart, secured backup/import hold,
image/capture preservation and screens-only rollback. The reference backup has
zero PLC connections and synthetic accounts; it is a test fixture.

Six selected headless browser cases were exercised on owned frozen executables,
with Python/Node removed from their runtime PATH. Five passed initially; the
remaining stale-data case passed after its synthetic reply received the matching
project header. A separate setup-order correction moved protected-control
configuration after account creation. These were rehearsal fixture corrections;
the fixed package/runtime bytes were unchanged. Source unit checks cover archive
payload/inventory tampering, dirty source/extraction and rejection of unreviewed
or miscounted focused-case selections. The reviewed selector discovers exactly
six cases. No screenshots, trace/video capture, controller access or soak was used.

This records the initial offline candidate/process/browser rehearsal. Subsequent
managed launch/selection/rollback and bounded shutdown results follow below.
The forced-stop drills do not establish graceful console shutdown. Clean-machine,
Windows/domain, controller, physical-display and endurance acceptance remain open.

## Managed candidate record

The same fixed `bd5324b` candidate/archive identified above passed a bounded
build-PC managed launch/selection/shutdown drill on 2026-12-05. The retained prior
archive uses source `e091918d4da7451b9227fcd9f83e81f1998298f6` and SHA-256
`bce97a3c68985e5334408b0143d11b6a043087bc999578e4037797bc28da3caf`.
Both archives were installed and self-checked by the frozen manager in a new
application root. Install did not activate the update automatically; preflight and
selection rollback preserved fixture database/external-handler hashes.

The real-runtime drill then observed:

| Case | Result |
| --- | --- |
| Graceful managed console signal | Exit 0 in about 0.40 seconds; application shutdown completed. |
| Selection rollback while running | Original process/image and project instance stayed live; the next self-check used the older selection. |
| Deliberately stalled shutdown | Exit 124 in about 2.14 seconds with a two-second grace period; the original runtime handle confirmed exit. |
| Reopen after forced stop | Applied title and revision 2 were preserved before editing; normal stop returned 0 in about 0.45 seconds. |
| Cleanup and integrity | All three owned jobs were empty; fixture SQLite integrity checks passed. |

One watchdog retry was enabled, and none of the operator-requested stops triggered
recovery. Fifteen existing package-manager unit tests passed. The final real-runtime
recheck added the explicit pre-edit recovery-state assertion. Necessary reports,
logs and generated-job evidence are retained in ignored
`.local/evidence/managed-candidate-20261205`; installed scratch copies can be
recreated from the durable archives. Generated job paths are evidence, not reusable
launch configuration. No runtime/frontend/build-lock source or candidate bytes
changed for this qualification.

This qualifies the managed signal/deadline behavior on the build PC. It does not
qualify a database downgrade or physical keyboard/console operation on the target
station. The bounded unexpected-exit watchdog recovery record follows below.
Clean-machine, account/domain, controller, physical-display and
endurance acceptance remain deferred.

## Watchdog candidate record

On 2026-12-05 the same fixed `bd5324b` candidate passed one unexpected-exit
watchdog retry in a fresh two-version installation. Archive identity is unchanged
from the record above. The fixture has zero PLC connections.

- One local command awaited acknowledgement. The original verified runtime was
  ended with exit code 73 while the manager stayed running.
- One recovery took about 4.41 seconds, including the two-second backoff and
  frozen startup. Its image stayed pinned to the original candidate despite
  changing active selection to the older release.
- Acquisition was held and the startup handler/probe did not run again. Opening
  another project and returning to the original retained hold.
- The pending command remained uncertain. After an explicit local-only apply,
  fresh request sequence stayed zero, there was still one transaction/requested
  event and another request returned HTTP 409.
- Normal stop returned 0. The owned job was empty, SQLite integrity passed and
  the active selection was restored.

Seventeen selected manager/command tests passed. Three native managed-stop
regressions also passed after extracting the shared console controller and HTTP
helpers. Reports and fixtures are retained in ignored
`.local/evidence/watchdog-candidate-20261205`; reproduction uses durable archives
and fresh scratch paths. Candidate, runtime/frontend source and build lock are
unchanged. No PLC access, browser/desktop interaction, screenshots or soak was
used. This local retry is not a communication benchmark or controller acceptance.

The bounded negative cases follow below. Clean-machine, Windows/domain,
controller, physical console/display and endurance acceptance remain deferred.

## Watchdog failure record

On 2026-12-05 the same fixed `bd5324b` candidate passed two bounded negative cases
in a fresh two-version installation. The canonical ZIP SHA-256 was rechecked as
`a46bf353a9718b43b0c7fc760b790e66d5af67cc2efc5259526b3de8a3454128`.

| Case | Result |
| --- | --- |
| One-retry budget exhausted | Original exit 73 recovered once; ending the recovered runtime with 74 returned manager exit 74. Exactly two server starts and one recovery message; no second retry. |
| Altered installed payload | Only the disposable installation's README was altered. After original exit 73, recovery returned 1 with `Installed file hash mismatch: READ-ME.md`. Exactly one server start; no recovered server or additional command dispatch. |
| Pending command | Budget recovery retained one uncertain transaction/requested event and rejected another request after explicit local-only hold release. Integrity refusal left its sole transaction requested with sequence 1 and one requested event. |
| Cleanup and integrity | Both owned jobs were empty and fixture SQLite integrity passed. The altered installed copy and original/altered README evidence were preserved. |

Seventeen selected package-manager/command tests passed. An initial budget harness
run passed runtime checks but failed an assumed absolute job process count. The
final harness records process totals without interpreting launcher/helper counts
as runtime counts; it asserts server-start/recovery logs, exit codes, verified
runtime handles and empty owned jobs. The corrected budget case and integrity
case passed. This was a harness correction, with no candidate/application change.

Reports, logs, fixture handlers, reproduction configuration and README evidence
are retained in ignored `.local/evidence/watchdog-failures-20261205`. Generated
paths document this run; reproduce with durable archives and new work/application
roots. Neither archive nor the canonical extracted candidate was modified. There
were zero PLC connections, no desktop/browser interaction and no soak.

The [offline handoff](offline-handoff.md) consolidates this evidence, manual
launch/import steps and deferred gates.
These build-PC checks do not qualify a target station, account/domain integration,
controller writes/recovery, physical console/display or endurance.
