# NUCLEAR v0.2.3 mission ledger

- **Current phase:** Final certification (Phase 11).
- **Completed phases:** 00 host preflight, 01 import v0.2.2 (`f931a46`), 02 baseline,
  03 real D-Bus correction, 04 endurance (50/50 + 100/100), 05 sanitizer
  (ASan/UBSan PASS; LSan BLOCKED on Darwin), 06 ARM64 (both targets PASS),
  07 foundation hardening, 08 certification script, 09 reproducibility
  (Linux-only gate), 10 version bump (`b489dbe`).
- **Current commit:** b489dbe.
- **Last pushed:** b489dbe (origin/main).
- **Outstanding defects:** none known on this host; two native-Linux gates blocked.
- **Failed tests:** none.
- **Successful tests:** 70 native, 51 CLI, 294,912 selector, 50/50 + 100/100 D-Bus,
  2..32 concurrent clients, ASan+UBSan, ARM64 freestanding + static + ramdisk.
- **Remaining mandatory gates:** LeakSanitizer (needs Linux), `make reproducible`
  (needs Linux static libc / sys/prctl.h).
- **Exact next action:** run `scripts/certify-native.sh --bus-runs 50` on a native
  Linux host to close LSan + reproducibility.
- **Logs:** reports/v023/RESULTS.md, /tmp/nuclear-cert-run/.
