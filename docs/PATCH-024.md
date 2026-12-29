# NUCLEAR v0.2.4 · Diamond Foundation

## Verify this checkout

Use a native Linux host, GNU Make, Python 3.10+, GCC, static libc, binutils,
OpenSSL, PyGObject, Gio, gdbus and dbus-daemon. The two AArch64 gates also
need cross binutils, GCC and a target sysroot with glibc headers and libc.a.
On Fedora, use the distribution packages with the optional explicit
`scripts/certify-native.sh --install-deps --check-deps`. A bare cross compiler
can build freestanding objects but may lack target libc. Set ARM_CC to an
installed Linux cross GCC with the correct sysroot in that case. No test
installs bus policy, opens a phone or executes a target binary.

```sh
scripts/certify-native.sh --check-deps
scripts/certify-native.sh --smoke
scripts/certify-native.sh --full
```

The default is full. Smoke runs one private trial and marks extended work
NOT RUN. Only full mode can set certified=true. A failed or blocked attempted
gate returns nonzero. Read out/certification/certification.md and the JSON
and logs alongside it. Use --report-dir for separate runs. Keep the checkout
stable throughout. Full mode takes roughly an hour because every trial waits
for a real five-second lease. GitHub's Linux host workflow has a separate
full job for manual dispatch and diamond-final/ branches. Normal push jobs
exercise stages through 50, isolation, policy, faults, native and cross builds,
sanitizers and independent packaging. A green short workflow alone is insufficient.

## Comparison and scope

The supplied attachment was a brief. GitHub b79ff1ba supplied the v0.2.3
baseline (199 files). Main 78929344 already identified as v0.2.4 and added a
source inventory guard. Both were materialized by Git blob and kept separate.
See the [earlier inventory checkpoint](../reports/v024/INVENTORY-CHECKPOINT.md)
and [historical native report](../reports/v024/RESULTS.md). Those describe
previous code. The current run's external report identifies its tested tree.
Doctor retains its independent 0.2 protocol. Hardware1 XML is unchanged.

| Check | v0.2.3 | Inventory checkpoint | Diamond candidate |
|---|---|---|---|
| Host regression | 70 | 71 | 81 |
| CLI and selector | 51 and 294,912 | same | same |
| Private bus | historical 1+10+50+100 | previous scope | 1+10+50+100+500 required |
| Independent clients | up to 32 | up to 32 | 64 plus a separate mixed workload |
| Release | 199 paths | missing-file check | exact Git inventory, modes and extracted tests |

## Corrections and regression evidence

- The driver used a blocking read inside a timeout loop, let workers go
  before probing foreign handles, ignored failed exits and could skip daemon
  cleanup on an exception. Pipe frames now have monotonic deadlines, explicit
  barriers and bounded lengths. The parent measures saturation before
  releasing anyone. Every owner must release successfully and reject a replay.
  Harness tests cover silent and partial writers, EOF and parent failure.
- Real trials use one explicit private address, one daemon and one supervised
  trial group. Progress includes attempted, failed, consecutive, reaped and
  cleaned counts. The first failure ends that stage without retries. Set
  BUS_SEED to replay client order and mixed actions. A disconnect must restore
  all 64 slots before natural expiry. Mixed clients also exercise replacement,
  conflict, disconnect and expiry. Grant withdrawal and provider restart run
  against the broker and local Gio boundary because neither is exported.
- Fault tests stop only a private child service, kill a caller after flush,
  abandon held resources, exercise failed daemon initialization and terminate
  the test daemon. The service now cleans up on connection closure. A missing
  listen element in the first restricted bus fixture caused a real CI failure.
  The corrected fixture passes both allowed and denied calls.
- Invalid manifest shapes previously reached indexing, regex and string
  operations unchecked. Disallowed Unicode formatting in notes, control text
  in purpose fields, an empty relative path at the temp root and integer
  overflow during energy validation have regression coverage. Only fixed
  Darwin aliases are recognized. TMPDIR no longer defines trusted ancestors.
  Provider failure removes affected leases. Test seeds 240471 and 240481 cover
  1,500 mutations and 1,200 modeled operations respectively.
- The old certifier could omit blocked rows and certify an incomplete run.
  Current gates record exact commands, return codes, bounded log excerpts
  and independent dependency failures. ASan and UBSan run together. LSan
  separately requires leak detection. ARM64 checks include entry point,
  little-endian ELF64, static linkage and the actual newc executables.
- ZIP mode normalization formerly disabled the standalone script. Packaging
  preserves its executable bit, validates the sidecar and internal manifest
  and checks extracted binaries and tests. Independent trees vary path,
  timestamp, modes, insertion order and Python hash seed. An incremental
  rebuild must also reproduce the lab archive.

## Verification checkpoint and limitations

Local Debian passed 18 of 29 command groups on the engineering snapshot.
AF_UNIX returned EPERM, LSan reported a fatal runtime tracing error and
AArch64 GCC and Clang were absent. All 11 affected groups remain explicitly
blocked there. On Linux CI [run 52579036411](https://github.com/illdynamics/nuclear/actions/runs/52579036411)
the 64-client mixed stress, policy and fault job, both ARM builds, sanitizer,
native and reproducibility jobs passed at 940b147b. Earlier Linux
[run 52569747190](https://github.com/illdynamics/nuclear/actions/runs/52569747190)
verified the historic sanitizer and reproducibility jobs at d41a25f8.
Use the separate final report for the exact release commit, trial counts,
BAM decisions and final verdict. A missing full report means HOLD.

No device or production identity has been qualified. Continue only offline
planning pending a complete matching full run. Any subsequent scavenging
requires separate authorization and device-specific evidence.
