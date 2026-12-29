# NUCLEAR v0.2.2 · unqualified source prerelease

Start with the [acceptance matrix](../reports/v022/RESULTS.md). A native Linux checkout with Python 3.10+, GNU Make, GCC, libc headers and static libc, GNU binutils and OpenSSL runs the core checks. Use Python GI with Gio, dbus-daemon, dbus-run-session and gdbus for the private session suite. BUS_PYTHON defaults to /usr/bin/python3. Use a host that permits Unix sockets and leak tracing. The GNU/Linux ARM64 target needs an AArch64 GNU cross compiler and target static glibc. A Clang driver with AArch64 support can independently build the freestanding core. Nothing in these commands boots a target.

~~~sh
sha256sum -c SHA256SUMS
make clean
make check
make cli-test
make demo
make analyze
make bus-local
BUS_RUNS=1 make bus-test
BUS_RUNS=10 make bus-test
BUS_RUNS=50 make bus-test
make arm64
make arm64-linux
make sanitize
make clean
make check
make reproducible
sh tools/review-test.sh
~~~

Run sequentially. The checksum command applies to an extracted archive. Start with one private bus trial, then ten, then fifty. The runner stops at the first missing prerequisite or failed trial. Expect just over five seconds per successful trial plus process and concurrency overhead. Local dispatch tests cannot replace the private session tests. A passing default sanitizer run requires leak tracing. Instrumentation uses a temporary checkout. No compiler outputs are reused in native builds.

## Compatibility

Doctor stays at 0.2. Hardware1 XML, profile schemas and evidence gates are unchanged. Recorded USB, configuration and module records accept LF or CRLF and an optional final newline. Other separators now fail. Keep NUL termination for Device Tree compatible properties. JSON fields now reject control characters in identifiers and file references even if escaped. Re-export affected files from their original source. Regenerate review signatures for changed inputs. Normalization is advisory and never qualifies hardware.

See the [recorded formats](PATCH-021.md#recorded-formats), [synthetic intake exercise](../SAMSUNG-SCAVENGAGEDDON-READINESS.md) and [implementation ledger](../NUCLEAR-V022-RUN-LEDGER.md). Earlier release reports are historical. The core demo offers alpha and beta. The third profile is for the porting and policy rehearsal.
