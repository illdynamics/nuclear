# NUCLEAR v0.2.7 · BAMALIZER

This is the final generic foundation release. It closes the remaining verification
gaps around the NUCLEAR core and Nuxel Doctor v0.2. Hardware1 XML and the Doctor
0.2 command protocol are unchanged. The nine research profiles confer no device
approval. Never flash the lab archive.

## Reproduce the checks

Verify the sidecar with `sha256sum -c NUCLEAR-v0.2.7.zip.sha256`, extract with a
tool that preserves permissions and enter the directory. Run
`sha256sum -c SHA256SUMS`. Use a clean Linux tree with GNU Make, GCC, Python 3.10+,
Gio, PyGObject, dbus-daemon, gdbus, OpenSSL, binutils, static libc and AArch64 GNU
cross tools with target static libc. The optional `--install-deps --check-deps`
uses dnf or apt-get with explicit permission. On Fedora install the matching
`sysroot-aarch64-*-glibc` package so the cross `-print-file-name=libc.a` resolves.
Set ARM_CC and BUS_PYTHON as needed.

```sh
scripts/certify-native.sh --check-deps
scripts/certify-native.sh --smoke
scripts/certify-native.sh --full --extended
python3 tools/validate_run.py out/certification
```

Smoke is for development. It never certifies. Full requires the complete gate
set including 1, 10, 50, 100 and 500 real private sessions. Extended adds a
separate 1,000-trial series and 96/128 independent clients. The 64-lease ceiling
remains in force. By default sessions run serially. Release CI uses `BUS_WORKERS=8`
for independent overlapping sessions. Each trial retains its own daemon, service,
clients, five-second lease and cleanup check. A failed trial fails the stage,
without replacement. The report counts every started trial. Use one worker to
measure serial endurance.

## What changed in BAMALIZER

- **`nuclear/decode.py`:** invalid UTF-8 in a recorded text export is rejected as a
  `ValueError` (`record is not valid UTF-8`) instead of leaking a raw decode exception;
  `tools/cli_check.py` and the CLI keep the same error contract.
- **Cycle-29.** `tools/certify_selftest.py`: expanded to 19 fixture tests covering a missing
  mandatory gate, blocked gate, skipped gate, missing/tampered/stale evidence, wrong
  version and commit, modified source during certification, duplicate inventory entry,
  unexpected source file, invalid mode, interrupted report and subprocess failure.
- **Cycle-37.** `README.md`: repository view counter and live CI/CD badge row beneath the
  logo; v0.2.7 references and BAMALIZER release note pointer.
- **Cycle-52.** Version bump to `0.2.7` across `VERSION`, `tools/release_check.py`,
  `tools/mutate.py`, `tools/certify_selftest.py`, workflow release gate and release notes.

## Publication

Ordinary pushes and pull requests run six checks. Release commits on `main`
beginning with `release: NUCLEAR v0.2.7 BAMALIZER` also run extended certification.
Only the publish job can write. It checks the current main SHA, release version,
source archive hash and exact run, stages five assets and compares each download
before publication. A conflicting tag or release halts publication. Manual
certification does not publish.

The GitHub release includes a ZIP and SHA-256 sidecar, JSON and Markdown summaries,
and `evidence.tar.gz` containing the summaries, logs and mutation results together.
Use the Markdown inside that bundle for working relative links. Source checksums
cover reviewed inputs. Generated logs stay outside the reproducible source archive.
