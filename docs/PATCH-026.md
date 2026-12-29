# NUCLEAR v0.2.6 · CRYSTALLIZA

This is a native Linux source release. The Hardware1 XML and Doctor 0.2 command protocol remain compatible. The nine research profiles confer no device approval. Never flash the lab archive.

## Reproduce the checks

Verify the sidecar with `sha256sum -c NUCLEAR-v0.2.6.zip.sha256`, extract with a tool that preserves permissions and enter the directory. Run `sha256sum -c SHA256SUMS`. Use a clean Linux tree with GNU Make, GCC, Python 3.10+, Gio, PyGObject, dbus-daemon, gdbus, OpenSSL, binutils, static libc and AArch64 GNU cross tools with target static libc. The optional `--install-deps --check-deps` uses dnf or apt-get with explicit permission. On Fedora check the target sysroot separately. Set ARM_CC and BUS_PYTHON as needed.

```sh
scripts/certify-native.sh --check-deps
scripts/certify-native.sh --smoke
scripts/certify-native.sh --full --extended
python3 tools/validate_run.py out/certification
```

Smoke is for development. It never certifies. Full requires 33 gates including 1, 10, 50, 100 and 500 real private sessions. Extended adds a separate 1,000-trial series and 96/128 independent clients for 35 gates. The 64-lease ceiling remains in force. By default sessions run serially. Release CI uses BUS_WORKERS=8 for independent overlapping sessions. Each trial retains its own daemon, service, clients, five-second lease and cleanup check. A failed trial fails the stage, without replacement. The report counts every started trial. Use one worker to measure serial endurance.

## What changed

- Certification rejects nested execution, unlisted inputs, missing files, inconsistent executable modes, stale versions, dirty Git state and source changes between snapshots. The last JSON write is atomic. Each run has a distinct ID. A successful run must also pass evidence validation.
- Mutation experiments build Doctor before integration tests and check each control command against unmodified sources. Results go to the run directory. The [engineering review](../reports/v026/REVIEW.md) records the historical correction.
- Revocation reasons follow removal order. A long-lived lease can end after hundreds of short ones without immediately losing its reason.
- Doctor uses explicit little-endian encoding, checked state transitions and a bounded abnormal restart policy. See [the storage contract](RECOVERY.md).

## Publication

Ordinary pushes and pull requests run six checks. Release commits on main beginning with `release: NUCLEAR v0.2.6 CRYSTALLIZA` also run extended certification. Only the publish job can write. It checks the current main SHA, release version, source archive hash and exact run, stages five assets and compares each download before publication. A conflicting tag or release halts publication. Manual certification does not publish.

The GitHub release includes a ZIP and SHA-256 sidecar, JSON and Markdown summaries, and evidence.tar.gz containing the summaries, logs and mutation results together. Use the Markdown inside that bundle for working relative links. Source checksums cover reviewed inputs. Generated logs stay outside the reproducible source archive.
