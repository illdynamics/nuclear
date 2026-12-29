# NUCLEAR v0.2.7 · BAMALIZER

- Close the generic foundation: 500-trial and 1,000-trial private D-Bus endurance, complete
  native Linux certification, comparative performance evidence, certifier self-verification
  (19 fixture tests) and published release integrity.
- Reject invalid UTF-8 in recorded text exports as a bounded `ValueError` (`nuclear/decode.py`).
- README: repository view counter and live CI/CD workflow badge beneath the logo.
- See [the release guide](docs/PATCH-027.md) and `reports/v027/`.

# NUCLEAR v0.2.6 · CRYSTALLIZA

- Bind certification to the source revision, gate set, log and archive digests. Prevent recursive self-tests.
- Require successful mutation controls, check the missing Doctor build prerequisite and use the selected Gio interpreter.
- Retain revocation reasons by removal order and test provider readiness after restart.
- Encode Doctor state explicitly, validate transitions and cap consecutive agent failures.
- Gate publication on the complete native Linux and extended private-session run. See [the release guide](docs/PATCH-026.md).

# NUCLEAR v0.2.5 · Absolute Zero

- Add mutation testing (`tools/mutate.py`): 55 killed + 2 equivalent, 0
  survived of 57 targeted defects, closing 13 test blind spots (permission/generation, parser boundaries,
  symlink, Doctor selector and protocol).
- Add a 10,000-operation independent resource reference model and parser
  boundary regressions (`tests/test_v025.py`).
- Add 10,000-input reproducible parser fuzzing (`tools/fuzz.py`).
- Add generic Doctor recovery-state records (`doctor/state.c/.h`) with
  explicit versioning, bounded validation, checksum integrity, generation
  selection and redundant two-slot choice, plus power-loss interruption
  simulation (`doctor/tests/state.c`).
- Add an independent selector safety-contract checker over 983,040
  combinations (`doctor/tests/selector.c`) and protocol regressions
  (`doctor/tests/protocol_v025.py`).
- Add certifier self-tests (`tools/certify_selftest.py`) and source-inventory
  hash binding; add `--extended` mode with 1,000-trial endurance and 96/128
  client stress.
- Reject oversized/non-finite `max_energy`; keep revocation reasons bounded.
- Retain Hardware1 XML and Doctor 0.2. See [verification](docs/PATCH-025.md).

# NUCLEAR v0.2.4 · Diamond Foundation

- Bound private bus supervision, enforce the active ownership barrier, stress 64 clients and add isolated policy and fault tests.
- Reject invalid manifests, unsafe Unicode, excessive energy values and untrusted temporary path aliases.
- Verify the executable source archive after extraction. Require 500 consecutive sessions in the full native suite.
- Retain the Hardware1 schema and Doctor 0.2. See [verification](docs/PATCH-024.md).

# NUCLEAR v0.2.4 · source inventory hardening

- `tools/package.py` now fails before ZIP construction when a listed source path is missing, with the missing paths in the error message.
- Add a native regression that validates every `SOURCES` entry, preventing a stale source manifest from reaching packaging or release again.
- `make package` and `make reproducible` now fail deterministically for an incomplete source inventory.
- No public contract, Hardware1 XML, profile schema, evidence gate or CLI change.

# NUCLEAR v0.2.3 · native D-Bus and foundation certification

- Certify real private D-Bus operation: 1/1, 10/10 and 50/50 consecutive live trials passed, plus a 100/100 bonus endurance run, all on an isolated private `dbus-daemon`.
- Add independent-process concurrent-client certification (`tests/bus_clients.py`): 2, 4, 8, 16 and 32 clients, capacity exhaustion/recovery, cross-client release refusal and disconnect cleanup.
- Fix `nuclear/safe.py` to resolve the fixed system temp prefix once so safe directory walking works where `/var`/`/tmp` are symlink aliases, while still refusing untrusted symlinks.
- Fix build portability: `-no-pie` only on Linux ELF (`doctor/Makefile`, `tools/sanitize.sh`); target-prefixed binutils resolution (`tools/arm64.sh`, `doctor/ramdisk.py`); isolated private `dbus-daemon` fallback in `tools/bus-test.sh`.
- Add standalone `scripts/certify-native.sh` with JSON and Markdown reporting.
- ARM64 freestanding and static Linux builds, and actual ramdisk inspection, now pass natively.
- No change to public Hardware1 XML, profile schemas, evidence gates or CLI contracts.


# NUCLEAR v0.2.2 · unqualified source prerelease

- Reject unexpected separators in recorded USB, config and module files. Protect escaped JSON identifiers and preserve valid Device Tree delimiters.
- Bind revocation observations to the service owner in the private-bus harness. Check expiry, disconnect recovery, impersonation, name changes and bounded cleanup. No change to public XML.
- Isolate instrumented builds. Check target archive members and the actual embedded diagnostic binaries. Verify ZIP sums and CLI use from a checkout path containing spaces.
- Add a synthetic component and board with an end-to-end intake rehearsal. No physical qualification, phone operations or Samsung code import.
- See [v0.2.2 verification](reports/v022/RESULTS.md) for missing live and target gates.

# NUCLEAR v0.2.1 · 2026-12-29

- Corrected expiry notification and grant cleanup during client requests. Foreign and stale D-Bus releases now return Refused. The public XML and internal idempotent release API are unchanged.
- Added real private-bus trials, cross-build inspection targets, recorded decoders, CLI regressions and independent archive and ramdisk comparisons.
- Added the [contributor guide](docs/PATCH-021.md) and Samsung readiness checklist. Doctor stays at 0.2. This is an offline source build with open validation gates.

# NUCLEAR v0.2 · 2026-12-29

Added a ninth research board, normalized inventory imports, dependency-aware matching, per-board reports, kernel fixtures, versioned evidence, constrained selection, session isolation, concurrency tests, buffer ownership and the optional verified Doctor adapter. Added a simulated responsive preview. Original host demos and Doctor routes remain.

## Migrate v0.1

1. Keep the original checkout and deployment evidence separate. Move to the complete v0.2 package so versioned family and component declarations travel together.
2. Run `python3 -m nuclear migrate old.json > candidate.json` on a v1 board. Use a new destination. Inspect unknown fields, provenance, track and fitted list. For a custom family add defaults, architectures and provenance to a nuclear.family/v2 declaration. For custom components follow hardware/components/accel.json and leave unproven match lists empty.
3. Add the board under its exact vendor/name. Include all reviewed paths in SOURCES. Provider v1 remains valid. Existing Request positional arguments are preserved. For new uses enforce generation on access and cancellation.
4. Use the actual physical path for opt-in IIO reads. The hardened reader rejects symlinks. Hotplug requires fresh heartbeats. Old review signatures and build digests do not apply. Legacy evidence remains readable but cannot remove blockers.
5. Rebuild and run make check, make reports and make reproducible. Compare siblings independently. Use docs/FOUNDATION.md for the trusted adapter changes and docs/ROADMAP.md for outstanding work.
