# NUCLEAR v0.2.7 · BAMALIZER results

Exact tested source identity: commit `4c2a0be695207496c66b1f4d30e5548512be5df5`
on branch `bamalizer/v0.2.7`. The extended certification ran on native Linux
(Fedora Linux 43 Cloud Edition, aarch64, GCC 15.2.1, Python 3.14.0,
dbus-daemon 1.16.2, `BUS_WORKERS=8`). Machine evidence is in
`reports/v027/certification.json`, `performance.json` and `mutation.json`.

## Certification matrix (extended, 35/35 PASS)

| Gate | Result | Seconds | Command |
|---|---|---:|---|
| toolchain | PASS | 0.0 | `env cc --version` |
| native | PASS | 3.0 | `make test` (107 Python tests) |
| selector | PASS | 0.1 | `make -C doctor test` (983,040 safety contracts) |
| cli | PASS | 3.1 | `make cli-test` |
| demo | PASS | 0.2 | `make demo` |
| review | PASS | 0.2 | `sh tools/review-test.sh` |
| analysis | PASS | 0.4 | `make analyze` |
| host-ramdisk | PASS | 0.6 | `make lab` |
| host-inspection | PASS | 0.1 | `python3 tests/ramdisk.py` |
| inputs | PASS | 0.1 | `test_diamond.Inputs` |
| invariants | PASS | 0.2 | `test_diamond.Invariants` |
| harness | PASS | 0.5 | `test_harness.py` |
| parser-fuzz | PASS | 0.4 | `python3 tools/fuzz.py 10000` |
| mutation | PASS | 93.1 | `python3 tools/mutate.py` |
| certify-selftest | PASS | 0.2 | `python3 tools/certify_selftest.py` |
| local | PASS | 0.3 | `make bus-local` |
| live-1 | PASS | 6.3 | `BUS_RUNS=1 make bus-test` |
| live-10 | PASS | 13.1 | `BUS_RUNS=10 make bus-test` |
| live-50 | PASS | 44.9 | `BUS_RUNS=50 make bus-test` |
| live-100 | PASS | 83.8 | `BUS_RUNS=100 make bus-test` |
| live-500 | PASS | 410.7 | `BUS_RUNS=500 make bus-test` |
| live-1000 | PASS | 812.7 | `BUS_EXTENDED=1 BUS_RUNS=1000 make bus-test` |
| clients | PASS | 11.5 | `make bus-clients` |
| faults | PASS | 1.1 | `make bus-faults` |
| policy | PASS | 0.4 | `make bus-policy` |
| clients-extended | PASS | 22.0 | `BUS_EXTENDED=1 make bus-clients` (96/128 clients) |
| asan-ubsan | PASS | 3.4 | `ASAN_OPTIONS=detect_leaks=0 make sanitize` |
| lsan | PASS | 3.5 | `ASAN_OPTIONS=detect_leaks=1 make sanitize` |
| arm64-core | PASS | 0.4 | `make arm64` |
| arm64-static-and-embedded | PASS | 0.9 | `make arm64-linux` |
| version-and-inventory | PASS | 0.1 | `python3 tools/release_check.py` |
| package | PASS | 0.6 | `make package` |
| clean-archive | PASS | 6.5 | `python3 tools/verify_zip.py` |
| reproducible | PASS | 7.6 | `make reproducible` |
| identity | PASS | — | `compare-source` (clean, unchanged during run) |

Total: 35 PASS, 0 FAIL, 0 BLOCKED, 0 NOT RUN. `certified = true`, mode `extended`,
duration 1531.8 s.

## D-Bus endurance

| Campaign | Requested | Attempted | Passed | Failed | Consecutive | Workers | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| live-1 | 1 | 1 | 1 | 0 | 1 | 8 | 5.9 |
| live-10 | 10 | 10 | 10 | 0 | 10 | 8 | 12.8 |
| live-50 | 50 | 50 | 50 | 0 | 50 | 8 | 44.5 |
| live-100 | 100 | 100 | 100 | 0 | 100 | 8 | 83.4 |
| live-500 | 500 | 500 | 500 | 0 | 500 | 8 | 410.3 |
| live-1000 | 1000 | 1000 | 1000 | 0 | 1000 | 8 | 812.3 |

Every trial: fresh private `dbus-daemon`, own service, clients, five-second
lease, ownership isolation, authorization, expiry, event-ring saturation,
revocation-reason retention, disconnect cleanup and process-group reaping
(`cleaned_sessions == reaped_groups == passed`). Zero retries; a failed trial
would fail the stage without replacement.

Maximum tested concurrency: **128 independent clients** (`clients-extended`:
2, 4, 8, 16, 32, 64, 96, 128; 64-lease ceiling enforced; mixed expiry and
capacity recovery; post-stress service health). See `clients-extended.log`.

## Doctor

- Selector: 983,040 safety-contract combinations (2080 selections, 120,800
  fallbacks), 294,912 policy combinations, targeted timing/trial cases.
- State: 256-byte canonical little-endian records, golden fixture, FNV-1a
  checksum (corruption detection, **not** authenticity), generation selection,
  equal-generation conflict rejection, rollback-floor check, and interruption at
  every byte prefix of every transition.
- Protocol: 0.2 read-only, 8192-byte input, 128-request cap, C0-control rejection,
  exact `quit`, bounded counts and `unknown`/`limit` replies.
- ARM64: freestanding `libnuclear-recovery.a` and static Linux lab binaries with
  actual ELF/ramdisk inspection (`arm64-core`, `arm64-static-and-embedded`).

## Explicit limits

- Checksum ≠ cryptographic authenticity. Anti-rollback, durable storage and
  physical power-loss qualification require an authenticated platform adapter.
- Host simulation is not physical recovery qualification.
- Zero physically qualified handsets. Nine research profiles remain drafts.
- This release does not flash, unlock, repartition or install a phone OS.
