# NUCLEAR v0.2.7 · BAMALIZER

The [release guide](docs/PATCH-027.md) defines the current gates. Consult the commit-specific Actions evidence and `reports/v027/` before assigning credit. The older checkpoints below are historical. Publication requires all six verification jobs and the extended release run.

# NUCLEAR v0.2.6 · CRYSTALLIZA

The [release guide](docs/PATCH-026.md) defines the current gates. Consult the commit-specific Actions evidence and [engineering review](reports/v026/REVIEW.md) before assigning credit. The older checkpoints below are historical. Publication requires all six verification jobs and the extended release run.

# NUCLEAR v0.2.4 · Mission ledger

Diamond work extends the 71 reported historical BAMs. See the accompanying commit-specific certification report for new awards. The following checkpoint predates Diamond.

# NUCLEAR v0.2.4 mission ledger

- **Current phase:** Final certification (Phase 11).
- **Completed phases:** 00 host preflight, 01 import v0.2.2 (`f931a46`), 02 baseline,
  03 real D-Bus correction, 04 endurance (50/50 + 100/100), 05 sanitizer
  (ASan/UBSan PASS; LSan BLOCKED on Darwin), 06 ARM64 (both targets PASS),
  07 foundation hardening, 08 certification script, 09 reproducibility
  (Linux-only gate), 10 version bump (`b489dbe`).
- **Current commit:** b79ff1b (v0.2.3) plus the v0.2.4 release candidate.
- **Last pushed:** to be recorded after the v0.2.4 push.
- **Outstanding defects:** none known on this host; two native-Linux gates blocked.
- **Failed tests:** none.
- **Successful tests:** 70 native, 51 CLI, 294,912 selector, 50/50 + 100/100 D-Bus,
  2..32 concurrent clients, ASan+UBSan, ARM64 freestanding + static + ramdisk.
- **Remaining mandatory gates:** none. LSan and reproducible PASS on Linux CI
  (run 52569747190); BLOCKED only on Darwin.
- **Exact next action:** run `scripts/certify-native.sh --bus-runs 50` on a native
  Linux host to close LSan + reproducibility.
- **Logs:** reports/v024/RESULTS.md, /tmp/nuclear-cert-run/.

## v0.2.4 verification checkpoint

- **Current commit:** 3dabeda.
- **Remote main:** 3dabeda (pushed).
- **CI run:** 52575842743 — all five Linux host matrix jobs PASS.
- **Native tests:** 71 PASS; CLI 51 checks PASS; `make sanitize` PASS.
- **Package:** `dist/NUCLEAR-v0.2.4.zip` built and checksum verified.
- **Exact next action:** create annotated `v0.2.4` tag, publish GitHub release assets, and verify remote state.
