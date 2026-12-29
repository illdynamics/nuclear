# NUCLEAR v0.2.7 · mutation testing

## Campaign

`tools/mutate.py` applies 64 targeted single-point mutations to isolated
disposable copies of the `SOURCES` tree. Each mutation's dependent test command
must pass on clean sources (a control check); only an observed, relevant test
failure counts as `KILLED`. Compilation failures, import errors, missing
binaries, timeouts and infrastructure errors are classified `INVALID`, never
`KILLED`. `EQUIVALENT` is reserved for a documented redundant guard that no
input can distinguish.

## Result (commit `4c2a0be`, extended Linux run)

- **62 KILLED**
- **2 EQUIVALENT** — `doctor-rollback-protect` and `doctor-trial-not-preferred`
  both remove the redundant `trial == preferred+1` guard in `doctor/doctor.c`;
  the later verified/healthy candidate checks fail closed identically across the
  full 983,040-combination selector comparison.
- **0 SURVIVED**
- **0 INVALID**

Machine-readable: `mutation.json` (SHA-256
`07eae8dd6f066407b66e90271c34c7a4ce29dc2433dd790c78eaa0a252dc55c8`).

## Coverage by subsystem

- Authorization / caller identity (5), resource invariants (10), provider
  lifecycle (3), parser/validation (10), Doctor selector/gesture (8), Doctor
  agent/protocol (3), Doctor state/supervisor (5), certification/release
  integrity (7), plus the boot bridge and verified-adapter mutations.

No temporary mutated tree reaches `main` or release artifacts: each experiment
runs in its own `TemporaryDirectory` and is deleted on exit.
