# NUCLEAR v0.2.1 · final offline verification

**80% of the requested 20 final checks passed.** The denominator is section 14 of the supplied patch brief, with equal weight per check. Checks 6 and 7 (live bus and repeats) and 11 and 12 (target compilation and ELF inspection) remain blocked. Check 10 covers ASan and UBSan only. The additional default leak check remains blocked. This score measures verification tasks, without estimating physical compatibility or code coverage.

GitHub main was 6c0711a0971afbe59f909572b55aefc9610f60fc during the read-only check. The clean local main baseline was b9be503f37b38904dae2d404bd016accd0621eb8 and matched the previous ZIP digest aae242bac316a9a418a43a54d14f65dd1a5e83afecdd44727da48b0369d2c7bc. NUCLEAR changed from 0.2 to 0.2.1. Doctor remains 0.2. Debian 13, CPython 3.12.16, GCC 14.2.0, GNU Make, binutils, OpenSSL and system Python GI 3.50.0 were present. No packages were installed. No tag or remote modification was made.

| BAM category | Previous | New status and evidence | Remaining limitation |
|---|---|---|---|
| Offline mission | 52 baseline tests | 16/20 PASS, 4 BLOCKED | No full certification |
| D-Bus integration | Socket denied | BLOCKED · 0/10 sessions reached registration | AF_UNIX EPERM, see DBUS.md |
| Authorization | Basic local dispatch | BLOCKED live · both local Gio programs pass | Real peer identity, signals and restart unverified |
| Ownership | Synthetic broker | PASS · atomic race, generation mismatch, 64 leases and disconnect exercised | Physical stream drain deferred |
| ARM64 | Unmeasured | BLOCKED · both cross targets lack driver. Native object correctly refused | No target build or execution |
| Reproducibility | Same-tree comparison | PASS · independent ZIP and native ramdisk comparisons | Same toolchain only |
| Parsers | Bounded JSON | PASS · 63 total Python tests including 11 additional cases, six decoders | Full DTB and module binary parsing deferred |
| Security | Source-only review | PASS for negative tests and ASan/UBSan · see SECURITY.md | Leak tracing blocked, production trust absent |
| Doctor | 294,912 selector combinations | PASS · repeated selector, timing, trial, bridge, verified adapter, protocol and ramdisk inspection | No live boot or hardware |
| Documentation | Manual examples | PASS · 48 CLI cases including expected refusal exits | Live hardware paths replaced by fixtures for tests |
| Samsung readiness | Candidate board records | PASS for intake checklist · all nine research profiles validated | No harvesting or driver acceptance |
| Physical qualification | 0/9 | DEFERRED · 0/9 | All boards require independent measurements |
| Production integration | Disabled | DEFERRED · gate returns 4 | Authenticated platform, portal and implementation work remain |

## Evidence index

- baseline.txt, baseline-bus.txt and baseline-lsan.txt capture the independent v0.2 runs.
- verification.txt covers make clean, check, demo, detached signature review, analyze, bus-local, ASAN_OPTIONS=detect_leaks=0 make sanitize and reports. Both 63-test passes use the same test inventory. The second runs against instrumented C binaries. The original C tests were preserved.
- default-sanitizer.txt shows the failing default LeakSanitizer run. Only the separate address and undefined-behavior checks are counted. The Makefile retains default checks.
- cli.txt, live.txt, native.txt, cross.txt and wrong-architecture.txt capture separate validation targets. Temporary paths are normalized. The source manifest and companion ZIP checksum are the final integrity records.
- REPRODUCIBILITY.md, DBUS.md, ARM64.md and SECURITY.md describe the exact boundaries. See the root Samsung checklist for the next mission. Historical v0.2 reports remain in their original locations.
