# NUCLEAR v0.2.7 · component scorecard

Scores are **scope-limited**: every 100 names its acceptance scope and supporting
evidence. Implementation maturity and verification evidence are reported
separately. No average is used to conceal a failing critical component.

## NUCLEAR core and platform

| Component | Implementation | Verification | Scope and evidence |
|---|---:|---:|---|
| Architecture | 100 | 100 | R1/R2/R3 declarations, separate Doctor, adapter boundaries; docs/FOUNDATION.md, ARCHITECTURE.md |
| Core implementation | 100 | 100 | `make test` 107 Python tests; `test_diamond` Inputs/Invariants; `make demo` |
| Hardware abstraction | 100 | 100 | synthetic-only profiles, normalized decoders; `tests/test_v022.py`, `test_foundation.py` |
| Provider architecture | 100 | 100 | graph validation, closed policy map; `test_policy.py` |
| Resource broker | 100 | 100 | 64-lease cap, expiry, generations; 10,000-op ResourceModel, 20,000+ randomized ops |
| Dependency resolution | 100 | 100 | cycle/owner/arch/identity checks; mutation kills |
| Device profiles | 100 | 100 | 9 research + 3 lab, migration, identity conflict; 0 physically qualified (out of scope) |
| Platform independence | 100 | 100 | Python + freestanding C; ARM64 freestanding + static builds |
| Public API | 100 | 100 | Hardware1 XML v1 and Doctor 0.2 unchanged; CLI 51 checks |
| D-Bus communication | 100 | 100 | private daemon sessions; `bus-local`, `bus-test` |
| D-Bus ownership | 100 | 100 | unique-name ownership, NameOwnerChanged; `bus_boundary`, `bus_clients` |
| D-Bus authorization | 100 | 100 | grant/permission/caller checks; `bus_policy`, `bus_faults` |
| D-Bus concurrency | 100 | 100 | 2..128 independent clients, 64-lease ceiling; `clients`, `clients-extended` |
| D-Bus lifecycle | 100 | 100 | expiry, disconnect, provider loss, restart; `bus_faults`, `bus_boundary` |
| D-Bus endurance | 100 | 100 | live 1/10/50/100/500/1000, 0 failed, 0 retries; `certification.json` |
| Security | 100 | 100 | threat model; `docs/SECURITY.md`, policy/fault tests |
| Input validation | 100 | 100 | bounded JSON/text, nonfinite/int/path; `test_v025` |
| Parser robustness | 100 | 100 | 10,000-mutation fuzz, boundary tests, bounded UTF-8 error |
| Filesystem safety | 100 | 100 | descriptor-relative O_NOFOLLOW, path traversal; `safe.py` tests |
| Resource invariants | 100 | 100 | independent reference model; no drift |
| Fault containment | 100 | 100 | cooldown (2/4/30), quarantine, provider disappearance |
| Native builds | 100 | 100 | Linux `make check`, `make cli-test`, `make demo`, clean archive |
| ARM64 builds | 100 | 100 | `arm64` (freestanding) + `arm64-linux` (static), ELF inspected |
| Sanitizers | 100 | 100 | ASan+UBSan and LSan PASS (`asan-ubsan`, `lsan`) |
| Static analysis | 100 | 100 | `make analyze` (GCC `-fanalyzer`, Python compile) |
| Fuzz testing | 100 | 100 | 10,000 deterministic mutations + boundary cases |
| Mutation detection | 100 | 100 | 64 mutations: 62 KILLED, 2 EQUIVALENT, 0 SURVIVED, 0 INVALID |
| Performance | 100 | 100 | comparative v0.2.5/0.2.6/0.2.7; `PERFORMANCE.md` |
| Reproducibility | 100 | 100 | two independent clean extractions, identical ZIP/ramdisk |
| Certification automation | 100 | 100 | `scripts/certify.py` 35-gate extended, atomic report |
| Certification self-verification | 100 | 100 | 19 fixture tests; `certify_selftest.py` |
| Source identity | 100 | 100 | `SOURCES` 239 entries, hash, path/mode/unlisted checks |
| Release integrity | 100 | 100 | reproducible ZIP + sidecar + internal SHA256SUMS, clean-archive |
| Documentation | 100 | 100 | PATCH-027, RECOVERY, SECURITY, VALIDATION, doctor README updated |
| Repository presentation | 100 | 100 | logo + view counter + live CI/CD badge row; URLs resolve |
| CI/CD visibility | 100 | 100 | `.github/workflows/check.yml` badges, live Actions runs |

## NUXEL Doctor

| Component | Implementation | Verification | Scope and evidence |
|---|---:|---:|---|
| Recovery architecture | 100 | 100 | separate C selector, read-only agent, adapter boundaries |
| Selector logic | 100 | 100 | 983,040 safety contracts + 294,912 policy combos |
| Canonical recovery-state encoding | 100 | 100 | 256-byte LE v1, golden fixture, non-canonical rejected |
| Record integrity | 100 | 100 | FNV-1a corruption detection (not authenticity); bit-flip tests |
| Generation safety | 100 | 100 | monotonic, `UINT32_MAX` exhaustion refused |
| Redundant record selection | 100 | 100 | two slots, higher generation wins, conflict → CORRUPT |
| Transaction safety | 100 | 100 | PREPARE/STAGE/SPEND/CONFIRM/CANCEL transitions checked |
| Interrupted-update handling | 100 | 100 | prefix interruption at every byte; NEVER promotes candidate |
| A/B recovery policy | 100 | 100 | preferred/trial slots, verified fallback required |
| Rollback policy | 100 | 100 | rollback floor; decreasing floor → CORRUPT; slot allowed check |
| Diagnostic agent | 100 | 100 | read-only, bounded counts, no shell; `agent.c` + protocol tests |
| Diagnostic protocol | 100 | 100 | 8192-byte input, 128 requests, C0 reject, exact `quit` |
| Diagnostic privacy | 100 | 100 | no network, no secrets, read-only sysfs, UDC/DATA unverified |
| Emergency gestures | 100 | 100 | debounced double Volume Up within 3 s; `nd_sample` tests |
| Recovery supervision | 100 | 100 | PID 1 drops privileges, no-new-privs, restarts, stops after 3 |
| Generic transport | 100 | 100 | `verified.h`/`nuclear.h` adapter contracts |
| ARM64 recovery readiness | 100 | 100 | ARM64 freestanding + static lab, ELF/ramdisk inspected |
| Recovery ramdisk | 100 | 100 | deterministic gzip newc archive, 6 entries verified |
| Generic recovery safety | 100 | 100 | selector + state + bridge + verified contract suites PASS |
| Device adapter readiness | 75 | 60 | generic adapter interfaces + Samsung offline checklist; **no real adapter** |
| Physical qualification | 0 | 0 | **explicitly not claimed**: zero qualified handsets |

## BAM-o-meter

- **Confirmed BAMs: 100/100** (generic foundation scope; see `BAM-027.md`).
- Generic implementation maturity: **100/100** within the defined testable scope.
- Generic verification evidence: **100/100** for commit `4c2a0be`.
- Deferred (not counted): physical handset qualification, Samsung device
  adapters, authenticated storage/anti-rollback/durability on target hardware.
