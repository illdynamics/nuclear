# NUCLEAR v0.2.3 · native D-Bus and foundation certification

This release closes the certification gaps reported for v0.2.2 and hardens the
native foundation. The public Hardware1 XML, profile schemas, evidence gates
and CLI contracts are unchanged. Doctor stays at 0.2.

## Mission objective

Take the authoritative v0.2.2 tree as the starting point, implement and
certify real D-Bus operation, eliminate reproducible concurrency, lifecycle,
isolation and resource-management defects, complete the outstanding native
certification gates (D-Bus, sanitizers, ARM64, reproducibility), harden the
foundation, and deliver a standalone certification script.

## Previous certification blockers and root causes

v0.2.2 reported 11 of 18 gates. The blockers were:

| Blocker | Root cause found |
|---|---|
| 50 private sessions | Host denied AF_UNIX; also `dbus-run-session` requires a desktop session bus on macOS |
| Caller and resource isolation | No independent-process client harness existed |
| D-Bus lifecycle and concurrency | Same, plus no concurrent client stress test |
| Freestanding ARM64 | `tools/arm64.sh` called unprefixed `readelf`, failing on cross toolchains that ship only target-prefixed binutils |
| ARM64 Linux static build | Same binutils resolution; `doctor/ramdisk.py` also assumed unprefixed `readelf` |
| Target ELF and ramdisk inspection | Same; no target artifact was produced |
| LeakSanitizer | Darwin ASan reports `detect_leaks is not supported on this platform` |

Additional portability defects found and fixed during native execution:

- `nuclear/safe.py` walked `/var` through macOS's `/var -> private/var`
  symlink and refused it (`NotADirectoryError`), failing 7 of 70 tests on
  hosts whose system temp root is a symlink alias. The fixed system prefix is
  now resolved once, while every component below it is still opened with
  `O_NOFOLLOW`.
- `doctor/Makefile` and `tools/sanitize.sh` passed `-no-pie` unconditionally;
  Darwin Clang rejects it. The flag is now applied only on Linux ELF hosts.
- The private D-Bus harness only used `dbus-run-session`; on hosts whose
  launcher requires a desktop session bus it now starts an isolated
  `dbus-daemon` on a private unix socket instead.

## D-Bus implementation corrections

- `nuclear/bus.py` handles `SIGINT` and `SIGTERM` with identical cleanup
  (remove sources, unsubscribe, unregister object, unown name, revoke grants).
- No change to interface names, object paths, method signatures, signal
  signatures, error names or introspection XML.
- Caller identity is always the bus-assigned unique name (`Gio.dbus_is_unique_name`);
  ownership material supplied in request data is never trusted.

## Concurrency and lifecycle certification

- `tests/bus_clients.py` runs 2, 4, 8, 16 and 32 independent client processes,
  each with its own D-Bus connection, over a genuine private bus.
- Verifies distinct ownership, cross-client release refusal, capacity
  exhaustion at 64 leases, capacity recovery after release, full cleanup after
  provider/client disconnect, and service health after stress.
- Uses explicit readiness handshakes (pipes) instead of sleeps.

## Security corrections

- Safe-path walker no longer trusts symlinked system prefixes on Linux either;
  it resolves only the fixed system prefix and never follows symlinks below it.
- `tests/test_patch.py::test_ancestor_symlink` continues to prove an untrusted
  ancestor symlink is refused.

## Sanitizer results

- ASan + UBSan (`-fno-sanitize-recover=all`) pass in an isolated tree on the
  C suite and all 70 host tests.
- LeakSanitizer runs and passes on Linux CI (`ASAN_OPTIONS=detect_leaks=1
  make sanitize`, run 52569747190); it cannot execute on macOS because
  Darwin's sanitizer runtime does not implement leak detection.

## ARM64 build results

- `make arm64` (freestanding): AArch64 ELF64 objects, expected archive members
  and exports; no dynamic linkage.
- `make arm64-linux`: static AArch64 Linux `lab-init` and `doctor-agent`,
  inspected from the actual newc ramdisk; embedded binaries match the
  standalone executables.
- No ARM64 execution or physical-device qualification is claimed.

## Reproducibility results

- `make package` produces a deterministic source ZIP with internal checksums.
- `make reproducible` requires `make lab`, which needs Linux static libc and
  `sys/prctl.h`; it passes on Linux CI (run 52569747190) and is BLOCKED on
  Darwin.

## Certification script

Run `scripts/certify-native.sh`:

```sh
scripts/certify-native.sh --check-deps
scripts/certify-native.sh --report-dir reports/certify
scripts/certify-native.sh --full
```

The script never touches the desktop or system D-Bus, never reboots, flashes
or repartitions, and returns nonzero when any mandatory gate fails or is
blocked. It writes `certification.json` and `certification.md` plus per-gate
logs under the report directory.

## Compatibility implications

None for the public Hardware1 XML, profile schemas, evidence gates or CLI. The
only behavior change is that the safe-path walker now tolerates hosts whose
system temp root is a symlink alias, while still refusing untrusted symlinks.

## Remaining limitations

- LeakSanitizer and `make reproducible` (via `make lab`) require a native
  Linux host; both PASS on Linux CI and are BLOCKED on Darwin/macOS.
- No Samsung component import and no physical-device qualification.

## Samsung scavenging readiness

The generic foundation, synthetic intake rehearsal and provider selection are
unchanged and verified. Android/Samsung hardware scavenging can begin.

See the [v0.2.3 verification report](../reports/v023/RESULTS.md).
