# Release verification and BAM-o-meter

The baseline checkout came from the uploaded archive at 6c0711a plus the supplied brief and Doctor logo. The brief inside docs matched the separate text attachment. The design PDFs and integrated Doctor sources, manual and concept were available. Separate Doctor v0.1 and v0.2 design packages were not present in the two attachments. No network research, physical tests, VM boots, flashing or remote Git actions were performed.

| Check | Baseline | Release |
|---|---|---|
| make check | 18 Python tests passed | 52 passed including the unchanged 18 |
| Doctor selector | 294,912 combinations and targeted cases passed | Same cases passed |
| C integration | Bridge and protocol passed | Bridge, verified adapter and protocol passed |
| Static lab archive inspection | Passed | Passed, never booted |
| Device coverage | 8 research declarations and 2 lab | 9 research declarations and 2 lab, all deployment blocked |
| Sanitizers | Unmeasured | ASan and UBSan passed C tests, 34 new host tests rerun. LeakSanitizer cannot trace here |
| Python compile and GCC analyzer | Unmeasured | Completed with one intentional console lifetime warning |
| Gio and D-Bus | Local dispatch passed, socket denied | Local dispatch passed, socket denied |
| Demo and detached review | Unmeasured | Passed, wrong board rejected |
| Physical and production | No qualified devices | 0 of 9 qualified, release always blocked |

Full host logs are under logs/. Tests ran on Linux with CPython 3.12.16 and GCC 14.2.0. The fuzz smoke tests use deterministic seeds, 128 JSON mutations and 540 diagnostic command mutations. Other checks include 800 undersized strides, 12 provider permutations and a 40-request concurrent acquisition. This measures scenario coverage only. No line-coverage or hardware performance claims are made.

## Engineering assessment

Each row has four equally weighted checkpoints. Each item separated by a comma in the evidence and gap columns represents one checkpoint. Percentages describe the scope of this assessment only. They are not measured hardware support or a claim that every offline acceptance criterion passed.

| Area | Score | Evidence | Remaining gaps |
|---|---:|---|---|
| Architecture | 75% | Separate R1/R2/R3 declarations, runtime policy isolation, independent Doctor | A second real platform implementation |
| Portable core | 75% | Freestanding C build, host replay, dependency-free policy | Cross-compiled target validation |
| Component reuse | 75% | Registry, predicate tests, conflict graph | Verified real controllers |
| SoC-family reuse | 50% | Declared family defaults, override resolution | Working cross-vendor adapters, measured reuse |
| Board profiles | 75% | Nine profiles, migration, identity conflict tests | Verified variants and firmware |
| Provider contracts | 75% | Typed requirements, source safeguards, stage validation | Authenticated deployed services |
| Adaptive resolution | 75% | Deterministic ranking, cooldown, explicit reselection | Long-duration workload validation |
| Resource ownership | 75% | Atomic acquisition, stale denial, disconnect cleanup | Confirmed physical drain |
| Performance architecture | 50% | Layout checks, direct and copy negotiation | Real FD and fence exchange, hardware benchmarks |
| Doctor integration | 75% | Selector and bridge, trusted adapter contract, simulated UI | Hardware recovery proof |
| Security hardening | 75% | Bounded imports, denied repair, negative tests | Production trust chain |
| Offline regression | 75% | Original suite, expanded matrix, ASan and UBSan | Unrestricted session bus and leak checks |
| Porting automation | 75% | Draft generation, normalized import, per-board tasks | Raw topology decoders |
| Documentation | 75% | Developer guide, migration, physical checklist | Validated field instructions |
| Physical qualification | 0% | None | Boot, daily use, recovery, phone tests |
| Production readiness | 0% | None | Deployment authority, verified hardware, release gates, operational sign-off |

The next offline validation is make bus-test and make sanitize with normal leak tracing on an unrestricted Linux host. The next engineering work is verified variant inventory and a real platform adapter. No boot image is distributed.
