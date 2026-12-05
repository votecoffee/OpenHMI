# Fixed candidate offline handoff

This is the entry point for reviewing the qualified Windows preview without a
PLC. It consolidates the build-PC evidence and a manual launch/import procedure.
The procedure below has been checked against the frozen command interface and
maintained project UI; it is not a claim of a completed target-station trial.

## Candidate and supplied files

Use the complete ZIP and protected reference backup supplied with this review.
They are retained privately rather than committed to Git. This fixture contains
synthetic local tags/accounts and **zero PLC connections**; it is separate from
the live demo. Do not substitute a customer backup or the live demo library.

| Artifact | Identity |
| --- | --- |
| Source | `bd5324bd726f9b3d38cb57e5342b3341c3ed9b39`, clean when built |
| Windows x64 ZIP | `OpenHMI-0.1.0.dev0-windows-x64.zip` |
| ZIP SHA-256 | `a46bf353a9718b43b0c7fc760b790e66d5af67cc2efc5259526b3de8a3454128` |
| Reference backup | `reference-backup.zip` |
| Backup SHA-256 | `cef8691a82fe8e694b7251864cd0f987f5559ead39c691373daf52f955537edb` |

The preview includes its Python runtime and web assets. Running it requires
Windows x64 and a browser; the contributor Python/Node tools are not required.
It is unsigned and binds to loopback only. Later qualification/documentation
commits do not change this fixed candidate's source identity.

## Launch and import a review copy

1. In PowerShell, set the two supplied file paths and verify both hashes. The
   review root is unique and separate from normal application/project folders.

   ```powershell
   $package = (Resolve-Path '.\OpenHMI-0.1.0.dev0-windows-x64.zip').Path
   $backup = (Resolve-Path '.\reference-backup.zip').Path
   if ((Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash -ne 'a46bf353a9718b43b0c7fc760b790e66d5af67cc2efc5259526b3de8a3454128') { throw 'Package hash mismatch' }
   if ((Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash -ne 'cef8691a82fe8e694b7251864cd0f987f5559ead39c691373daf52f955537edb') { throw 'Backup hash mismatch' }
   $reviewRoot = Join-Path $env:LOCALAPPDATA ('OpenHMI\offline-review-' + [guid]::NewGuid().ToString('N'))
   $application = Join-Path $reviewRoot 'application'
   $library = Join-Path $reviewRoot 'projects'
   New-Item -ItemType Directory -Path $application, $library, (Join-Path $library 'logs') -ErrorAction Stop | Out-Null
   Expand-Archive -LiteralPath $package -DestinationPath $application -ErrorAction Stop
   $exe = Join-Path $application 'OpenHMI\OpenHMI.exe'
   $bootstrap = Join-Path $library 'ReviewStart.openhmi.sqlite3'
   $review = Join-Path $library 'OfflineReview.openhmi.sqlite3'
   $reviewPort = 8010
   & $exe --self-check
   if ($LASTEXITCODE -ne 0) { throw 'Self-check failed' }
   & $exe --preflight --project $bootstrap --port $reviewPort
   if ($LASTEXITCODE -ne 0) { throw 'Preflight failed' }
   ```

   Expect `frozen: true`, assets present and preflight `ok: true`. If the port is
   occupied or reserved/restricted by Windows, choose another available port and
   repeat preflight. Preserve any failure
   output before changing the setup.

2. Start the temporary project with acquisition held and startup handlers omitted:

   ```powershell
   & $exe --project $bootstrap --port $reviewPort --hold-connections --open-browser
   ```

   In the browser, open **Projects**, enter `OfflineReview` in **Imported project
   ID**, select the supplied file under **OpenHMI backup ZIP**, then choose
   **Import complete backup**. Expect the imported filename and the message that
   PLC connections are held until Apply live. Import creates a new project; it
   does not replace the source backup. Leave the bootstrap project running until
   the import completes.

3. Press **Ctrl+C** in this runtime's console and wait for shutdown. In the same
   PowerShell session, create a review administrator on the imported copy. The
   password is prompted, not passed on the command line. The synthetic fixture
   accounts are not production credentials.

   ```powershell
   if (-not (Test-Path -LiteralPath $review -PathType Leaf)) { throw 'Import did not create the expected project' }
   & $exe --project $review --create-admin offline_reviewer
   if ($LASTEXITCODE -ne 0) { throw 'Administrator setup failed' }
   & $exe --preflight --project $review --port $reviewPort
   if ($LASTEXITCODE -ne 0) { throw 'Imported-project preflight failed' }
   & $exe --project $review --port $reviewPort --hold-connections --open-browser
   ```

4. Sign in as `offline_reviewer`. Review the imported alarm cause/recovery steps,
   saved trend/capture and CSV, protected numeric edit, locked image/background
   and project history. Confirm acquisition hold before editing. For a live
   local-tag review, first inspect the active and draft connection configuration:
   both must remain empty. **Apply live** can release hold. Only apply this
   verified PLC-free review copy; applying is unnecessary for inspecting saved
   captures/history. Imported Python is retained for review, not run automatically.

5. Export a new complete backup from **Projects** to retain your review changes.
   Stop with Ctrl+C and wait for shutdown. Reopen the same `$review` path with the
   final launch command above; do not import over it. Keep `$reviewRoot`, logs,
   archive hashes and exported backup together. Closing the browser alone does
   not stop the runtime. A new PowerShell session needs the retained absolute
   executable/project paths; the variables above do not persist across sessions.

Manual password prompting, browser input and operator display review still need
observations from the person executing this procedure. The recorded headless
tests and seeded test-account login do not establish those manual results.

## Qualification matrix

All passed results below apply to the fixed candidate on the build PC. They are
bounded software checks, not a declaration that M2–M6 are fully accepted.

| Area | Observed qualification | Record |
| --- | --- | --- |
| Package/startup | ZIP and 481 manifest files verified; frozen dependency/assets check, preflight, occupied port and library ownership checks | [Candidate](pilot-acceptance.md#fixed-offline-candidate-record) |
| Operator features | Alarm recovery text, edit bounds/security, saved trends/CSV, local identity publication, image preservation; six selected headless browser cases passed | [Candidate](pilot-acceptance.md#fixed-offline-candidate-record) |
| Project recovery | Secured backup/import hold, preserved captures/images and staged screens-only rollback on a PLC-free copy | [Candidate](pilot-acceptance.md#fixed-offline-candidate-record) |
| Managed lifecycle | Two-version install/selection/rollback; graceful exit 0, forced deadline 124, exact applied state after reopening; empty owned jobs and database integrity | [Managed lifecycle](pilot-acceptance.md#managed-candidate-record) |
| Watchdog recovery | Pinned executable, acquisition hold across switches, omitted startup handlers and uncertain command retained without reissue | [Recovery](pilot-acceptance.md#watchdog-candidate-record) |
| Watchdog failures | One-retry budget exhausted with exit 74; altered installed README rejected with exit 1 before a second server starts; empty jobs and database integrity | [Failures](pilot-acceptance.md#watchdog-failure-record) |

Package selection rollback verifies retained binaries. It does not prove that an
older binary can open a newer database; preserve the matching pre-update backup.
Failure-drill installations are disposable evidence and must not be used as this
review installation. The integrity drill deliberately leaves one installed copy
altered.

## Deferred acceptance and next work

| Gate | Status and next action |
| --- | --- |
| Clean station and runtime account | Deferred while the pilot stays offline. Later run install/preflight and manual launch/import under the intended account. |
| Windows/domain security | Deferred. Later use approved accounts for mapping, login, expiry/revocation and unavailable-domain checks. |
| PLC transport, load and reconnect | Offline baseline delivered; physical evidence open. Use the [M2 bench contract](plc-bench-acceptance.md) on an identified read-only bench when authorized. |
| Commands and recipe transfers | Offline lifecycle delivered; PLC handshake/copy/write acceptance open. Review named channels and write boundaries before testing. |
| Operator screen/touch/camera | Deferred to the intended display, browser, input device and camera/network. |
| Endurance | Deferred by owner; no soak is part of this handoff. |

Next development should address a reproducible offline rehearsal failure or a
named product/contract gap. Further refactoring needs a concrete boundary to
improve; repeating passing drills does not close the deferred gates. Track the
open resilience/pilot work in [issue #15](https://github.com/votecoffee/OpenHMI/issues/15)
and the [milestone plan](project-plan.md#milestone-overview).
