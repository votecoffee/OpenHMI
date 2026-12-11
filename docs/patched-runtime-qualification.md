# Patched Windows runtime candidate

The 2026-12-11 private candidate uses clean application source
`314a20813cad65f30fbda29423ad1bc61bced7c2`, standard CPython 3.14.11 x64,
PyInstaller 6.22.3 and the unchanged dependency versions in
`requirements/windows-build.lock`. This is build-PC software qualification;
the public Alpha 1 assets and installed runtimes were not replaced during that checkpoint.
A subsequent [Alpha 2 release](releases/v0.1.0-alpha.2.md) uses a new clean-source
build and its own verification; the private hashes below are not release hashes.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `OpenHMI-0.1.0a1-windows-x64.zip` | 33933310 | `b24aba43e0aa87ec71accd74b0c763493791abf48f53e48640ed97744d43f9ef` |
| `OpenHMI-0.1.0a1-windows-x64.exe` | 33385853 | `aa7ba1d93bc84bf3be0511c5563278afb87a82a57a8f6d842ca7e82d1f86a644` |

The manifest records Python 3.14.11, clean source and 493 payload files. Extracted
files and ZIP contents match it. The standalone reader independently matches all
nine bundled notice/help files. Artifacts are unsigned development previews.

## Frozen parent and worker checks

The verifier's opt-in `--transport-check` injects trusted diagnostic fixture code,
not runtime patches. The actual frozen parent, initial worker and recovered worker
must pass normal/injected-reset cleanup, report the manifest's Python version and
match the diagnostic source identity. A source-host result or incomplete cleanup
fails the check. This is private-method control-flow evidence; it does not recreate
the rare original browser/network event or measure a long-running leak.

| Launch case | Full HTTP readiness | Exit | Owned job after exit |
| --- | ---: | ---: | ---: |
| Folder runtime | 1.575 s | 0 | 0 |
| Standalone runtime | 3.646 s | 0 | 0 |
| Folder manager and installed runtime | 3.127 s | 0 | 0 |
| Standalone manager and installed runtime | 5.764 s | 0 | 0 |

These are single observations including startup/extraction/manager work, not
worker-only timings or performance guarantees. All workers passed the unchanged
five-second worker-start deadline. Each case also passed self-check/preflight,
authenticated callbacks, typed cached UDT/unknown-tag inputs, inert ordinary JSON,
parent-owned command submission, callback crash and explicit no-replay recovery.

Both managed cases additionally passed worker exit after parent loss, one held
watchdog restart with startup modules omitted, and preservation of the original
uncertain command/sequence without resubmission. No reset callback trace was found
in these four runtime logs. This is bounded evidence, not proof of all transport
conditions or a reason to remove target-station acceptance.

## Package and lifecycle checks

The folder packaged-process baseline passed security/edit denial, persisted local
edits, alarms/history, backup/restore, retained image/trend CSV and staged rollback.
Python/Node were absent from the child PATH. All projects were synthetic with no
PLC connections.

A separate new application root passed install/update/selection/rollback against
the retained older clean-source `004553d` package. Project and external-handler
bytes stayed unchanged; selected versions passed self-check and the new version
passed preflight. This is package selection, not a database downgrade claim.

Managed console checks passed normal stop (0.357 s), forced deadline stop
(2.224 s, expected exit 124), and reopen/normal stop (0.468 s). Runtime images and
console clients were verified, all jobs ended empty, operator stop did not trigger
a watchdog restart, and project state/integrity survived the forced stop.

## Reproduce within an owned offline fixture

Use the pinned build procedure in [Windows package](windows-package.md#contributor-build).
The preview builder now rejects unreviewed Python patch versions before checking
dependencies or creating output. Source runtime support is unchanged.

```powershell
python scripts/verify-packaged-worker.py --executable <folder-or-standalone-exe> --archive <matching-clean-source-zip> --extensions --transport-check --work <new-owned-folder>
```

Repeat for both formats, then repeat each with `--managed`. Angle-bracket arguments
are placeholders. Use an environment with the pinned build tools for standalone
archive inspection. The updated verifier is separate from the application's
clean build SHA above. Existing package/manager/console verification commands
remain in the [release checklist](release-verification.md).

The native [source cleanup/disconnect evidence](runtime-and-projects.md#patched-python-candidate)
and the frozen checks complement each other. Default `auto` was used here;
the optional selector mode was not qualified in this matrix.

Candidate artifacts, full Python input, pinned wheels, exact specs, fixture reports,
SQL/event evidence and restore instructions are retained outside disposable scratch.
Next perform deliberate release verification/promotion and the offline target-station
review. No real PLC, domain-account, physical-display, load or soak acceptance is
claimed. No existing release, live project library or installed application changed.
