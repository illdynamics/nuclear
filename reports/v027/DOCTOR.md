# NUCLEAR v0.2.7 · Nuxel Doctor evidence

Doctor stays on command protocol **0.2**. Generic, bounded, read-only.

## Selector and recovery policy

- `doctor/tests/selector.c`: independent safety-contract checker over 983,040
  combinations (2080 selections, 120,800 fallbacks); `make -C doctor test` also
  runs the 294,912-combination policy suite and targeted timing/trial cases.
- Vendor request passes through; menu > shortcut > authenticated one-shot >
  three-failed-starts; verified healthy fallback required for a trial; a trial
  never replaces known-good without verification and confirmation.

## Canonical recovery-state record

- `doctor/state.c/.h`: 256-byte little-endian v1 record; magic/version,
  generation, flags, preferred, trial, tries, rollback floor, 256-bit digest,
  reserved zero bytes, FNV-1a checksum over the first 252 bytes.
- Golden binary fixture matches `struct.pack` in `doctor/tests/state.c`.
- Corrupt, truncated, oversized, non-canonical and conflicting equal-generation
  records are rejected; a higher generation wins; a decreasing rollback floor
  is `ND_STATE_CORRUPT`; `ND_STATE_UPDATE_PENDING` forces the safe menu.
- Transitions (`ND_PREPARE`, `ND_STAGE`, `ND_SPEND`, `ND_CONFIRM`, `ND_CANCEL`)
  reject wrong generation, `UINT32_MAX` (generation exhaustion), unverified
  stage, confirm without a spent attempt, and confirm without a trusted
  acknowledgement. Interruption is simulated at every byte prefix of every
  transition: `nd_state_select` always returns a valid known-good record or a
  pending flag, never a silently promoted candidate.

## Diagnostics, privacy, supervision

- `doctor/agent.c`: read-only line protocol; 8192-byte input, 128-request cap,
  C0-control rejection, exact `quit`, bounded entry counts, `unknown`/`limit`
  replies; no shell or repair verb; no network.
- `doctor/lab-init.c` + `doctor/supervisor.h`: PID 1 drops privileges, sets
  no-new-privileges, restarts the console after two seconds and stops after
  three consecutive failures.
- `doctor/tests/protocol.py` and `protocol_v025.py` cover framing, control
  bytes, cap, allowlist, CRLF, NUL, invalid UTF-8 and exact `quit`.

## Transport and builds

- Generic transport is behind the `verified.h` / `nuclear.h` adapter
  boundaries (load, image_allowed, arm_watchdog, platform menu/exit). No
  signing authority, key reader, storage backend, USB gadget, watchdog driver,
  panel renderer or bootloader installer ships here.
- ARM64: freestanding `libnuclear-recovery.a` (no dynamic linkage, expected
  exports) and static Linux `lab-init`/`doctor-agent` with embedded ramdisk
  inspection (`arm64-core`, `arm64-static-and-embedded`).

## Honest limits

A checksum detects accidental corruption, **not** authenticity or anti-rollback.
Persistent storage durability, protected monotonic state, hardware watchdogs
and physical power-loss qualification require a platform adapter. No handset is
physically qualified. Host simulation is not physical recovery qualification.
