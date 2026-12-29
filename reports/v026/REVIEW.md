# NUCLEAR v0.2.6 engineering review

The comparison baseline is upstream 7dd49ca. The current commit's Actions report is authoritative for release results. These observations describe engineering runs before publication.

## Test integrity

The v0.2.5 certifier called a self-test which invoked the certifier again. Smoke did not break that cycle. The replacement uses isolated source and report fixtures and tests nested rejection with a help-only subprocess. The old mutation runner omitted SOURCES, built no Doctor binaries for Python integration and used a fixed Homebrew path for Gio. It interpreted unrelated failures and timeouts as detections. Historical 55 killed plus two equivalent labels do not establish coverage.

After restoring the missing prerequisites and fixing the invalid tick mutation, five changes initially escaped their tests. New cases cover operation permission independent of provider permissions, observation removal on restart, malformed disabled kernel options amid valid options, and board name and namespace checks. The fixed path test isolates the parent traversal check. Seven further experiments exercise recursion, omitted inputs, record encoding, generation wrap, metadata conflict, unconfirmed promotion and restart budget. The two equivalent selector cases exercise the same redundant guard. Check mutation.json for individual outcomes.

## Measured host work

Debian x86-64 medians in milliseconds, same commands on both trees. Three samples per Python workload, five batches of ten selector runs and fifteen agent launches. This shared host also ran other checks during the candidate measurements.

| Workload | v0.2.5 | v0.2.6 |
|---|---:|---:|
| make test | 2869.8 | 2869.0 |
| Parser campaign, 10,000 mutations | 432.9 | 503.4 |
| ResourceModel, 10,000 operations | 548.8 | 601.6 |
| Ten safety selector runs | 308.9 | 312.0 |
| Doctor info and quit including process startup | 1.77 | 1.98 |
| Native lab archive, bytes | 664262 | 664247 |

Parser and model times rose in this sample. The comparison cannot isolate load variation. No claim of equivalent latency, throughput, memory use or idle CPU on live D-Bus follows. Local AF_UNIX creation was denied. GCC reports the retained PID 1 console descriptors at dup2. Console descriptors remain open by design for the supervisor lifetime.

## Acceptance and BAM accounting

The historical 95/100 was provisional. Reopen performance #97 and certifier #99. Count #99 only after fixture and complete source-bound verification. Credit #79–81, #86 and #100 only once a successful extended run and matching published assets are available. Keep #97 pending until comparable live service latency and resource data exist. The present release cannot retroactively qualify earlier commits. Retain the 100-point ceiling.

| Component | Evidence required for full credit | Scope limit |
|---|---|---|
| Core, providers, permissions and resource model | Native regressions, CLI and mutation controls | Synthetic providers |
| D-Bus communication, isolation, expiry, service loss and cleanup | All private sessions, policy, faults, mixed and extended clients | No deployment identity or system policy approval |
| Input handling, filesystem and broker | Parser campaign, invariant and regression tests | Bounded inputs and seeds |
| Doctor selector, gestures, A/B and rollback | Both selector suites, bridge and verification callbacks | Adapter supplies trust and durability |
| Doctor state, interrupted writes and supervision | Golden bytes, conflicts, prefix interruption, attempt and restart bounds | Simulated storage and supervisor policy |
| Doctor console, protocol, privacy and transport | Agent and protocol suites | Local read-only text. No physical USB or display |
| Native, ARM64, sanitizers and packaging | All native and cross gates and independent ZIP reproduction | Build and artifact inspection only |
| Certification and release integrity | Validated logs, clean revision and downloaded asset comparison | Trust GitHub run provenance |
| Samsung inventory and adapters | Offline planning and separate board review | Zero physically qualified devices |

A passing row covers its named checks. It is not a probability of flawless operation. The release grants no permission to deploy to hardware.
