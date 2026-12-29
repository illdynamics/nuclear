# NUCLEAR v0.2.2 · unqualified source prerelease

**11 of 18 mandatory offline gates passed (61.1%). Seven remain blocked.** This is the section 14 checklist supplied for v0.2.2. Its denominator and live requirements differ from v0.2.1. The result is not a percentage of hardware support. All nine devices remain physically unqualified. No deployment, release tag, remote modification or Samsung code import was performed.

| Gate | Result | Evidence |
|---|---|---|
| Native regression | PASS | 70 Python tests twice on clean native outputs, including all 63 previous tests |
| CLI verification | PASS | 51 cases, repeated from a spaced checkout path |
| 50 consecutive private sessions | BLOCKED | AF_UNIX creation denied before the first live session |
| Caller and resource isolation | BLOCKED | Local broker and endpoint tests passed. Live peer verification still required |
| D-Bus lifecycle and concurrency | BLOCKED | Local expiry and saturation passed. No live restart or notification proof |
| Freestanding ARM64 recovery | BLOCKED | Neither supported compiler driver installed |
| ARM64 Linux static build | BLOCKED | GNU cross compiler and target static libc unavailable |
| Target ELF and ramdisk inspection | BLOCKED | Native negative test passed. No target artifact |
| AddressSanitizer | PASS | Separate instrumented rerun, C suite and 70 host tests |
| UndefinedBehaviorSanitizer | PASS | Same rerun, no sanitizer recovery enabled |
| Default LeakSanitizer | BLOCKED | Standalone tracer exited 23. Default make sanitize exited 2 |
| Decoder robustness | PASS | All three historical failures plus control, encoding, ambiguity and size tests |
| Original Doctor suite | PASS | 294,912 selector combinations, gestures, trial, bridge, verified callback, protocol and archive |
| Independent source reproduction | PASS | Separate roots, reversed copy order, space-containing checkout, matching ZIP digests |
| Native ramdisk reproduction | PASS | Same-toolchain compressed images matched |
| Nine research profiles | PASS | Nine research records and five physical SoC families. All gates remain closed |
| Samsung intake fixture | PASS | Synthetic dependency, provider eligibility, reuse and denial exercised |
| Source-only integrity | PASS | Explicit source list, internal and companion checksums, independent extraction |

## Evidence

[Exact exit codes and durations](logs/matrix.txt) index the numbered logs. The matrix ran sequentially in a clean detached worktree at ca395a7. The delivered ZIP adds these reports and ledger updates. The ZIP digest in log 15 refers to the tested source snapshot before inclusion of these logs. Verify the final ZIP against its companion checksum. Captured command logs retain diagnostics with workspace prefixes normalized. See [host probes](logs/host.txt), [baseline reproduction](logs/base.txt), [D-Bus](DBUS.md), [target build](ARM64.md), [sanitizers](SANITIZERS.md), [input review](PARSERS.md), [reproduction](REPRODUCIBILITY.md) and [intake](../../SAMSUNG-SCAVENGAGEDDON-READINESS.md).

No host packages were installed. The native host was Debian 13 x86-64, Linux 6.18.64, GCC 14.2.0, GNU Make 4.4.1 and Python 3.12.16. GitHub main was 6c0711a when checked. The matching v0.2.1 local commit def7f14 was used as the requested baseline. Reproduce remaining gates on a suitable native host using [the quick start](../../docs/PATCH-022.md).
