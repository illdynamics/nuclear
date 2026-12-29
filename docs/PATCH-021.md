# NUCLEAR v0.2.1 contributor quick start

From the extracted directory use Linux, CPython 3.10+, GNU Make 4, GCC, GNU binutils, libc headers and static libc. Use an unprivileged user. The Python policy core needs no third-party packages. Doctor stays at 0.2.

~~~sh
make clean
make check
make cli-test
make demo
python3 -m nuclear decode lab/alpha dt examples/raw/compatible > observed.json
python3 -m nuclear port lab/alpha --inventory observed.json
make reproducible
~~~

Use a fresh destination for redirected output. No online repository is needed. The recorded import above is incomplete by design. For positive synthetic matching use examples/ports/alpha.json. All nine physical targets remain research profiles. Full Linux installation, live phone testing, Samsung imports and production authorization are outside this patch.

## Verification targets

| Target | Requirements and meaning |
|---|---|
| make bus-local | Python GI bindings and Gio. Local dispatch checks only |
| make bus-test | Above plus gdbus, dbus-run-session, dbus-daemon, GNU timeout and Unix sockets. Starts ten isolated sessions. Use BUS_PYTHON=/usr/bin/python3 to select the GI interpreter. BUS_RUNS=1 is a smoke test only |
| make arm64 | aarch64-linux-gnu-gcc or Clang targeting aarch64-none-elf and native binutils. Builds the freestanding core and checks ELF and symbols |
| make arm64-linux | AArch64 GNU/Linux cross GCC and static target libc. Also checks the static diagnostic agent and lab init and creates a temporary lab ramdisk. ARM_CC can override the compiler executable |
| make analyze | GCC analyzer and Python syntax validation |
| make sanitize | GCC ASan, UBSan and default leak checks. Use an unrestricted Linux host. The target fails on unavailable tracing |
| make reproducible | Two new source-only trees plus the local package. Checks ZIP contents, digests and native static lab payload |
| sh tools/review-test.sh | OpenSSL CLI. Ephemeral review identity only |

The included GitHub workflow separates five jobs. Its dependency installation applies only on the runner. No remote workflow was started. Run builds sequentially within a checkout because several targets share native outputs.

## Recorded formats

Use python3 -m nuclear decode BOARD FORMAT FILE. The command returns an untrusted nuclear.import/v1 draft with a SHA-256 source marker. It never grants a capability or infers revision, power or module compatibility. Keep raw records private. The port report includes imported source strings. Each input must fit 256 KiB and at most 511 distinct observations. Use reviewed subsets of large exports.

- config accepts selected CONFIG_* lines, quoted strings, decimal or hexadecimal values, y/m/n and canonical disabled comments. It records text only.
- dt accepts a NUL-terminated compatible property. Full DTB parsing is deferred.
- modules accepts one sanitized modinfo text subset with name, vermagic, license, depends, firmware and alias fields. No executable module loading.
- usb accepts one hexadecimal VID:PID per line.
- manifest accepts a matching v1 or v2 board declaration. Identity remains unverified.
- sysfs accepts a recorded nuclear.inventory/v1 JSON summary. Unknown counts stay unknown. The inventory command also supports --recorded DIR for a trusted local fixture tree.

The original inventory command without --recorded reads host sysfs. The iio example requires a known physical path or a fixture. CI exercises these against temporary recorded trees. Doctor diagnostics use their existing read-only host fallback. No raw bus probing is needed.

## Release notes and migration

The D-Bus XML is unchanged. Release now returns org.nuxel.Hardware1.Error.Refused for foreign, malformed or stale handles. Existing callers should discard revoked handles and request a new lease. The internal Broker.release API remains idempotent. Timer and request paths now share revocation handling. The session interface is restricted to synthetic motion. Production system-bus authorization and real provider authentication remain unimplemented.

Rebuild source review signatures after changing version or inputs. Older v0.2 run files, findings, original design documents and reports/logs are historical. See reports/v021 for current results. Preserve Doctor 0.2 and the existing schema versions. No migration of physical evidence is automatic.
