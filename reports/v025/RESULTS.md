# NUCLEAR v0.2.5 · native results (this host)

> v0.2.6 review note. Historical v0.2.5 evidence only. The old runner counted command errors as detections and did not verify controls. The 55/2 classification supersedes the earlier 57 killed wording. See the [reconciliation](../v026/REVIEW.md).


Host: macOS 15.7.9 arm64 (Darwin 24.6.0), Apple clang 17.0.0, Python 3.11.9
(3.14.4 for Gio/D-Bus), dbus-daemon 1.16.6, aarch64-linux-gnu-gcc 15.2.0.

| Gate | Result | Command | Evidence |
|---|---|---|---|
| Native regression | PASS | `make test` | 100 Python tests (81 v0.2.4 + 19 v0.2.5) |
| Doctor selector | PASS | `make -C doctor test` | 294,912 policy + 983,040 safety-contract combinations |
| Doctor state | PASS | `./doctor/test-state` | integrity, selection, interruption simulation |
| Doctor protocol | PASS | `python3 doctor/tests/protocol_v025.py` | control bytes, cap, allowlist |
| CLI | PASS | `make cli-test` | 51 checks |
| Demo | PASS | `make demo` | 3 boards |
| Analysis | PASS | `make analyze` | C compile + Python compile |
| D-Bus local | PASS | `make bus-local` | Gio + boundary |
| D-Bus live | PASS | `BUS_RUNS=10 make bus-test` | 10/10 trials |
| D-Bus clients | PASS | `make bus-clients` | 2,4,8,16,32,64 processes |
| D-Bus extended stress | PASS | `BUS_EXTENDED=1 make bus-clients` | 96 and 128 clients, 64-lease ceiling |
| D-Bus policy | PASS | `make bus-policy` | restricted policy, AccessDenied |
| D-Bus faults | PASS | `make bus-faults` | crash/SIGSTOP/daemon loss |
| Parser fuzz | PASS | `python3 tools/fuzz.py 10000` | 10,000 mutations bounded |
| Mutation testing | PASS | `python3 tools/mutate.py` | 55 classified killed, 2 equivalent |
| Certifier self-test | PASS | `python3 tools/certify_selftest.py` | 0 failures |
| ASan+UBSan | PASS | `sh tools/sanitize.sh` | C suite + 100 tests |
| ARM64 freestanding | PASS | `sh tools/arm64.sh core` | ELF64 AArch64, no dyn, no libc imports |
| LeakSanitizer | BLOCKED | Darwin | Linux CI gate |
| ARM64 Linux static | BLOCKED | Darwin | Linux CD gate (needs static libc) |
| make reproducible | BLOCKED | Darwin | Linux gate (`sys/prctl.h`) |
| Physical handset | NOT RUN | — | out of scope |

Note: `make bus-policy` and `make bus-faults` parse the restricted policy
config and exercise fault paths on this host; both exited 0.
