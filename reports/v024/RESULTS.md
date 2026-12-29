# NUCLEAR v0.2.4 · native certification report

This report records the v0.2.4 source-inventory hardening release. The v0.2.4 packaging gate is `make package` from a clean checkout; it rejects any listed-but-missing source path before building the ZIP. Native D-Bus, sanitizer and ARM64 results below are the preserved v0.2.3 certification matrix, revalidated by the v0.2.4 native suite.

**Executed on: macOS 15.7.9 arm64 (Darwin 24.6.0), Apple clang 17.0.0,
Python 3.11.9, PyGObject under /opt/homebrew/bin/python3 (3.15),
dbus-daemon 1.16.6, aarch64-linux-gnu-gcc 15.2.0.**

v0.2.4 closes the v0.2.2 live D-Bus, concurrency, sanitizer (ASan/UBSan) and
ARM64 gates on this native host. LeakSanitizer and `make reproducible` (which builds the Linux-only `lab-init`
using `sys/prctl.h`) are native-Linux gates; both PASS on Linux CI
(run 52569747190: sanitizer with `detect_leaks=1`, and reproducible), and are
BLOCKED on Darwin where the runtime/toolchain cannot run them.

## Gate matrix

| Gate | Result | Command / evidence | Count |
|---|---|---|---|
| Native regression | PASS | `make test` | 71 Python tests |
| CLI verification | PASS | `make cli-test` | 51 checks |
| Doctor demo | PASS | `make demo` | 3 boards |
| Doctor review signature | PASS | `sh tools/review-test.sh` | 1 |
| Doctor analysis / compile | PASS | `make analyze` | C compile + Python compile |
| Doctor selector combinations | PASS | `make doctor test` | 294,912 |
| D-Bus local dispatch | PASS | `make bus-local` | Gio + boundary |
| Real private D-Bus 1 | PASS | `BUS_RUNS=1 make bus-test` | 1/1 |
| Real private D-Bus 10 | PASS | `BUS_RUNS=10 make bus-test` | 10/10 |
| Real private D-Bus 50 | PASS | `BUS_RUNS=50 make bus-test` | 50/50 |
| Consecutive endurance | PASS | `BUS_RUNS=100 make bus-test` | 100/100 |
| Concurrent clients | PASS | `make bus-clients` | 2,4,8,16,32 processes |
| Capacity exhaust/recovery | PASS | `tests/bus_clients.py` | 64-lease ceiling |
| Disconnect cleanup | PASS | `tests/bus_clients.py` | full |
| AddressSanitizer | PASS | `make sanitize` | C suite + 71 tests |
| UndefinedBehaviorSanitizer | PASS | `make sanitize` | C suite + 71 tests |
| LeakSanitizer | PASS (Linux CI) / BLOCKED (Darwin) | `ASAN_OPTIONS=detect_leaks=1 make sanitize` in CI run 52569747190 | 71 tests |
| Freestanding ARM64 | PASS | `make arm64` | ELF64 AArch64, no dyn |
| ARM64 Linux static | PASS | `make arm64-linux` | static, ramdisk inspected |
| Ramdisk inspection | PASS | `inspect_ramdisk.py` | embedded ELFs verified |
| Reproducibility | PASS (Linux CI) / BLOCKED (Darwin) | `make reproducible` in CI run 52569747190 | independent rebuild match |

## D-Bus certification detail

- Private bus: genuine `dbus-daemon` on an isolated `unix:path=` socket in a
  temporary directory; the desktop/session bus is never touched.
- Caller identity: bus-assigned unique names only; forged identifiers in
  request data are never trusted.
- Concurrency: 2, 4, 8, 16 and 32 independent client processes with their own
  connections; distinct ownership, cross-client release refusal, capacity
  exhaustion at 64 leases, capacity recovery after release and full cleanup
  after disconnect.
- Endurance: 50 consecutive mandatory trials (296.2s) plus 100 consecutive
  bonus trials (591.8s), zero failures, no leftover processes or sockets.

## Sanitizer detail

`make sanitize` builds the C suite and all 71 host tests in an isolated tree
with `-fsanitize=address,undefined -fno-sanitize-recover=all`. Leak detection
is enabled via `ASAN_OPTIONS=detect_leaks=1` on Linux in the certification
script; Darwin's runtime reports `detect_leaks is not supported on this
platform`, so the LSan gate is BLOCKED, not PASS.

## ARM64 detail

`make arm64` (freestanding) verifies AArch64 ELF64 objects, exact archive
members, the five exports and no dynamic linkage. `make arm64-linux` builds
static AArch64 `lab-init` and `doctor-agent`, then extracts and inspects the
embedded binaries from the actual newc ramdisk. No ARM64 execution or
physical-device qualification is claimed.

## BAM report

Previous 66. Newly earned: D-Bus (+1), Concurrency (+1), ARM64 (+1),
Sanitizer (+1, Linux CI LSan + ASan/UBSan), Foundation (+1, clean-tree CI
certification, reproducible, standalone script and verified release).
Cumulative: 71/71.
