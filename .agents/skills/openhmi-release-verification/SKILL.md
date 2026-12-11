---
name: openhmi-release-verification
description: Prepare or verify an OpenHMI Windows release, including ZIP and standalone EXE identity, notices, packaged checks and public download integrity.
---

# OpenHMI release verification

Use the [release checklist](../../../docs/release-verification.md) and existing
[Windows package procedures](../../../docs/windows-package.md). This skill
does not authorize a release, replacement of an existing asset or PLC access.
When only reviewing artifacts, perform the applicable read-only checks.

Bind every result to the source commit and artifact SHA-256. Distribute reviewed
clean-source builds; do not re-label an older drill as proof for changed binaries.
Verify ZIP manifest/extracted/archive identity separately from the standalone
EXE container and its bundled notices. Do not imply the ZIP verifier validates
the single-file format. The current builder emits the ZIP and can also emit the
standalone EXE with `--standalone`; retain its generated spec and notice checks.

Use new owned local-only libraries, ports and process handles for bounded runtime
checks. Keep controller connections held, external handlers disabled and writes
inside the synthetic fixture. Preserve projects outside the application folder.
Do not start a soak or substitute build-PC checks for clean-station, Windows
domain, physical display or hardware acceptance.

Record public asset names, sizes and downloaded-byte hashes; API upload success
alone does not prove the public download works. Preserve checksums, notices,
limitations and the release record. Store private logs and recovery evidence in
ignored durable `.local`, not in published source or a disposable scratch-only path.
