# NUCLEAR v0.2.7 · release integrity

## Artifact binding

- Source inventory: `SOURCES` (239 entries, sorted, unique, Git-tracked equal to
  the list). Source inventory hash for the certified tree:
  `3f97810a2333b3ec2dbc2c0f50bb857564b7a97fc92f704ee66423b610b7a5b3`.
- Source archive: `dist/NUCLEAR-v0.2.7.zip`, SHA-256
  `b66a713e6bde141d9fe9a04d65495d152d7ac9a4cc721cbe0687f3feff02c02b`, sidecar
  `NUCLEAR-v0.2.7.zip.sha256`. Internal `SHA256SUMS` covers every declared path.
  Archive paths are canonical, permissions are 0644 except the executable
  `scripts/certify-native.sh` (0755), and it contains no secrets, credentials,
  mutation files, caches, stale binaries or generated logs.
- Certifier mode `extended`, `certified = true`, commit
  `4c2a0be695207496c66b1f4d30e5548512be5df5`, version `0.2.7`.

## Reproducibility

`make reproducible` builds from two independent clean source extractions (one
under a path with spaces, reversed order, different modes and timestamps) and
requires identical ZIP and lab-archive bytes, plus an incremental-ramdisk
drift check. It passed in the extended run and in CI (`verify (reproducible)`).

## Publication safeguards (`.github/workflows/check.yml`)

Only the `publish` job can write. It requires a push to `main` whose head commit
message begins `release: NUCLEAR v0.2.7 BAMALIZER`, and `needs: [verify,
certification]`. It verifies the current main SHA equals `GITHUB_SHA`, that
`certification.json` has `certified == true`, matching commit, version `0.2.7`
and `mode == extended`, that the ZIP matches its sidecar and the `archive_sha256`
in the certification, refuses an existing tag/release, creates the tag on the
exact commit, stages five assets, downloads each asset and compares it byte for
byte, then publishes non-draft. A conflicting tag or release halts publication.

## Release assets

`NUCLEAR-v0.2.7.zip`, `NUCLEAR-v0.2.7.zip.sha256`, `certification.json`,
`certification.md`, `evidence.tar.gz` (summaries, logs and mutation results).

## Published release verification

Filled after the tag and release are created and inspected (see the final
execution report): release exists, not draft, tag points to the qualified main
commit, all five assets downloadable and checksum-verified, source archive
contains v0.2.7, and certification evidence matches the released source.
