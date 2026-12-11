# Windows release verification

Use this checklist when preparing or reviewing a release. It describes evidence
to collect, not permission to publish or to replace existing release assets.
The [Windows package guide](windows-package.md) owns build/runtime commands;
[Alpha 2](releases/v0.1.0-alpha.2.md) is a completed example, not proof for a new build.

## Source and build identity

- Confirm branch, upstream, remote and unrelated changes. Commit the reviewed
  source before the distributable build; record its exact SHA and clean status.
- Use the pinned Windows build environment and build the browser assets. Use new
  separate output/work folders; never overwrite a previous candidate or projects.
  Current previews require standard CPython 3.14.11 x64. Keep Python patch-level
  provenance with the lock; the builder rejects older or unreviewed versions.
- `scripts/build-windows.py` produces the one-folder ZIP and checksum; add
  `--standalone` for the single-file EXE and checksum. Retain the original and
  generated standalone specs, exact commands and tool versions.
- Check manifest source/version/dependencies, unsigned status, browser assets,
  font/flags and license inventory. Keep project libraries and external handlers
  outside binaries. Review changes to dependency notices and bundled licenses.

## Verify both formats

| Format | Required evidence | Boundary |
| --- | --- | --- |
| ZIP and extracted folder | Matching archive/manifest/file hashes; clean-source packaged-process drill; launcher, assets, ownership rejection, edits/security, restart and backup/restore results | The verifier checks this format; keep `_internal` beside the executable. |
| Standalone EXE | SHA-256, self-check/preflight, bounded local-only HTTP start, fixture edit/alarm, owned console stop and bundled license/help inventory | The single-file container is not covered by the ZIP manifest verifier. Record its own extraction/runtime evidence. |

Use the existing commands from the package guide, including:

```powershell
.\.venv\Scripts\python.exe scripts/verify-windows-package.py --package <extracted-folder> --archive <matching-zip> --require-clean-source --work <new-owned-folder>
```

Angle-bracket arguments are placeholders, not literal paths. For each executable,
run `--self-check` and `--preflight` with the intended disposable project path
before local-only runtime checks. Isolate ports, process handles and libraries;
keep PLC connections held and custom startup handlers absent. Use synthetic data
and remove Python/Node from child PATH when proving bundled operation. Record
termination results and preserve failure evidence without replaying uncertain
operations. A packaging change may also need relevant maintained browser or
managed-package checks; select them from the changed contract.

No soak is part of release verification at this stage. Build-PC tests do not
establish clean-station, Windows/domain, actual operator-display or controller
acceptance. List these limits in release notes instead of relabeling them passed.

For Python-runtime changes, add `--transport-check` to each existing packaged-worker
case (both formats, direct and managed). This checks actual frozen parent/worker
cleanup with source identity and manifest-version agreement; it does not replace
native disconnect or lifecycle checks. See the [patched runtime record](patched-runtime-qualification.md).

## Publish and confirm

- Produce named EXE/ZIP checksum sidecars. Record asset names, sizes and SHA-256
  in a release record tied to the clean source and exact verification reports.
- Include notices in each binary format. Keep optional showcase backups separate
  and PLC-free; exclude credentials, customer data and private evidence.
- When publication is authorized, upload the intended assets without silently
  replacing earlier binaries. Check release visibility and the README download
  links. Verify unauthenticated download of both formats and compare the received
  bytes with local hashes; upload API success alone is insufficient.
- Record the final tag/source, public URLs, sizes, hashes and checks actually run.
  Preserve useful private reports and reproduction commands in durable ignored
  `.local`; update the issue and release documentation with scope and limitations.

Use the [contributor review record](contributor-workflow.md#review-record) to
summarize acceptance. Source attribution follows its
[source-credit policy](contributor-workflow.md#source-credit).
