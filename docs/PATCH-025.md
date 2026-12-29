# NUCLEAR v0.2.5 · Absolute Zero

The final generic foundation release before Samsung Scavengageddon. This
release challenges the v0.2.4 Diamond tests rather than trusting them: it
introduces mutation testing, an independent resource reference model, an
extended parser campaign, generic Doctor recovery-state integrity with
power-loss simulation, and certification self-tests.

## Starting baseline

The supplied v0.2.4 checkout (commit 79d693a) passed on this host:

- 81 native regression tests (Python).
- 51 CLI verification checks.
- 294,912 Doctor selector combinations.
- One live private D-Bus trial (1/1) before any change.

## Defects and blind spots discovered

Mutation testing across 57 targeted defects found 44 killed by the v0.2.4
suite and 13 survivors. Those survivors were real test blind spots (the
implementation was correct, but nothing would have noticed if it were not):

| Subsystem | Surviving mutation | Why it survived |
|---|---|---|
| broker permission | drop the `g.permissions` check | no test grants an incomplete permission set |
| broker generation | ignore `generation != l.generation` | only stale-handle, never same-handle wrong-generation |
| parser limits | relax nesting/collection/string/integer limits | tests used one out-of-range value, not boundaries |
| safe paths | follow the final symlink | tests only covered an ancestor symlink |
| decode | accept malformed `# CONFIG_...` lines | none tested malformed disabled options |
| Doctor | trial replaces known-good; unverified known-good; trial naming preferred; ignored rollback floor | selector test did not cross these fields independently |
| Doctor agent | accept control chars; unbounded request count; help removed | protocol test did not test C0 bytes, the 128 cap, or `help` |
| package | accept backslash in archive name | not tested |

After the corrective regressions the final run is **55 killed, 2 equivalent,
0 survived** across the 57 targeted mutations. The two equivalent mutations
both delete the redundant `trial == preferred+1` guard in `doctor.c`; a
full 983,040-combination comparison against the unmutated selector shows
**zero differing routes**, because the later verified/healthy candidate
check still fails closed.

The critical ones (authorization, capacity, expiry, ownership) were already
killed — the 44 kills include every security and resource-invariant mutation.

## Fixes

- `nuclear/broker.py`: reject non-finite/oversized `max_energy` (it accepted
  `10**500`, a real boundary hole; `bool` was already refused).
- `nuclear/broker.py`: bounded `reasons` map (256 entries) so a D-Bus
  `Revoked` signal can always be explained after the 128-entry event ring
  wraps.
- `doctor/state.c` + `doctor/state.h`: new generic recovery-state record with
  explicit versioning, bounded field validation, FNV-1a integrity (a checksum,
  **not** authenticity), generation selection and redundant two-slot choice.
- `doctor/tests/state.c`: power-loss interruption simulation — torn writes,
  truncated records, corrupt records, conflicting generations, pending-update
  flags, empty slots.
- `doctor/tests/selector.c`: independent safety-contract checker over
  983,040 selector combinations (2080 selections, 120,800 fallbacks).
- `doctor/tests/protocol_v025.py`: protocol regressions for control bytes, the
  128-request cap, the 8192-byte input cap, CRLF, NUL, invalid UTF-8, and the
  exact `quit` word.
- `tests/test_v025.py`: 19 new regressions closing every Python blind spot; a
  10,000-operation independent resource reference model; parser boundary
  tests.
- `tools/fuzz.py`: 10,000 reproducible parser mutations, all bounded.
- `tools/mutate.py`: mutation harness over isolated disposable copies; 55
  killed + 2 equivalent, 0 survived of 57.
- `tools/certify_selftest.py`: certifier failure paths (failing toolchain,
  smoke mode, missing tools) never report certified.
- `scripts/certify.py`: new Absolute Zero gates (`parser-fuzz`, `mutation`,
  `certify-selftest`), source-inventory hash in the report, optional
  `--extended` gates (1,000-trial endurance, 96/128-client stress).

## D-Bus

The public Hardware1 contract is unchanged. New behavior:

- revocation reasons survive a wrapped event ring;
- `BUS_EXTENDED=1` enables 96/128-client stress (stress only, not a
  production capacity claim);
- `BUS_RUNS=1000` with `BUS_EXTENDED=1` enables the extended endurance mode.

## Certification

`scripts/certify-native.sh` keeps `--check-deps`, `--smoke`, `--full`
(default), and adds `--extended`. Smoke never sets `certified=true`; a failed
or blocked gate exits non-zero.

## Remaining environmental limits

- Native Linux gates (LeakSanitizer, `make reproducible`, static `lab-init`
  with `sys/prctl.h`, ARM64 Linux) remain blocked on this Darwin host; the
  CI workflow exercises them on Ubuntu.
- Physical handset qualification is out of scope and unclaimed.

## Version

NUCLEAR 0.2.5. Doctor stays at protocol 0.2. Hardware1 XML unchanged.
