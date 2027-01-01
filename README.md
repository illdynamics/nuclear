<p align="center"><img src="nuclear-logo.png" width="245" alt="NUCLEAR logo"></p>
<p align="center"><img src="https://komarev.com/ghpvc/?username=illdynamics-nuclear&label=Repo+Views&color=blue" alt="Repo Views"> <a href="https://github.com/illdynamics/nuclear/actions/workflows/check.yml"><img src="https://github.com/illdynamics/nuclear/actions/workflows/check.yml/badge.svg?branch=main" alt="CI/CD status"></a></p>

# NUCLEAR v0.2.7

[Device compatibility](COMPATIBILITY.md) · [Request a device](https://github.com/illdynamics/nuclear/issues/new?template=device.yml) · **[📱 Donate a smartphone](HARDWARE-DONATIONS.md)** · [Discussions](https://github.com/illdynamics/nuclear/discussions)

## Donate a smartphone

<a href="HARDWARE-DONATIONS.md"><img src="https://raw.githubusercontent.com/illdynamics/nuxel/main/assets/campaign/nuclear-campaign-social.jpg" width="144" alt="Turn e-waste into freedom — Donate a Smartphone"></a>

**[Watch the campaign video (MP4, 10 seconds)](https://raw.githubusercontent.com/illdynamics/nuxel/main/assets/campaign/nuclear-campaign-social.mp4)** · [How to donate safely](HARDWARE-DONATIONS.md)

---

**Nuxel Unified Compatibility Layer for Extensible Adaptive Reuse**

One native Linux service layer, reusable hardware profiles, and an integrated **Nuxel Doctor v0.2** recovery component. No Android userspace, submodules, downloaded firmware or third-party Python packages are needed for the core demo.

**Status · Unqualified source prerelease.** Three lab boards exercise the synthetic policy. Nine real phone profiles are research drafts. There are zero qualified handsets. This repository does not flash, unlock, repartition or install a phone OS. Never flash the lab archive.

## Start here

For BAMALIZER certification run `scripts/certify-native.sh --full` on native
Linux. For development use `scripts/certify-native.sh --smoke`. Check the
commit and mode in the accompanying evidence before relying on any result.
Release automation also requires `--extended` for 1,000 private sessions and 96/128 clients. Generated reports go under `out/certification/`. Doctor stays at v0.2.

- [v0.2.7 quick start and verification commands](docs/PATCH-027.md)
- [Earlier inventory release report](reports/v024/RESULTS.md)
- [Samsung integration checklist](SAMSUNG-SCAVENGAGEDDON-READINESS.md)

- Read the [v0.2 engineering guide](docs/FOUNDATION.md) and [migration notes](CHANGELOG.md).
- Open [Nuxel Doctor](reports/doctor.html) in a browser for a simulated keyboard preview.
- Inspect [2027 targets](docs/ROADMAP.md), [port reports](reports/ports.json) and [reuse comparisons](reports/reuse.json).
- Review [BAMALIZER verification](docs/PATCH-027.md) and [security findings](docs/SECURITY.md) before extending the system.

```sh
python3 -m nuclear port samsung/beyond2lte
python3 -m nuclear port lab/alpha --inventory examples/ports/alpha.json
python3 -m nuclear preview
```

## First run

From the extracted `NUCLEAR-v0.2.7/` directory on Linux, use Python 3.10+, GNU Make, a C11 compiler, libc development files and binutils. The lab archive also needs static libc. No root privileges are needed.

```sh
make test
make demo
python3 -m nuclear demo --board lab/beta
python3 -m nuclear doctor shortcut
```

At the Doctor prompt type `help`, `info`, `power-status`, then `quit`, each on its own line. The selector simulates two Volume Up taps and opens the actual read-only C agent on your terminal. It reports the **current Linux host**. Unknown means the relevant sysfs value was unavailable.

The demo starts with a synthetic GNSS fix, revokes it, and requests a new fix from an allowed network provider while rotation keeps its sensor lease. Both boards should print the same six poses despite different input frames. No location service or network is contacted.

## Start a separate Git repository

The source ZIP has one project root and no Git history. Remove the generated SHA256SUMS after checking it if you intend to change the tree. From that root, after reviewing the files:

```sh
git init -b main
git add .
git status --short
git commit -m "NUCLEAR v0.2.7 with integrated Nuxel Doctor v0.2"
```

Keep device dumps, enrollment data, keys and calibration outside the repository. Review the staged paths before publishing. The Doctor concept artwork is included locally; the view counter and CI badge are live URLs. No remote is configured.

## What runs

| Task | Command |
|---|---|
| Show profile gaps | `python3 -m nuclear boards` |
| Read an allowlisted Linux inventory | `python3 -m nuclear inventory` |
| Compare sibling profiles | `python3 -m nuclear diff samsung/beyond2lte samsung/beyond1lte` |
| Compare USB and touch assumptions | `python3 -m nuclear diff motorola/ocean fairphone/fp3` |
| Resolve the local review snapshot | `python3 -m nuclear resolve lab/alpha` |
| Try a single-provider policy | `python3 -m nuclear demo --mode lean` |
| Exercise adaptive policy | `python3 -m nuclear demo --mode adaptive` |
| Rehearse a method without writes | `python3 -m nuclear plan motorola/ocean existing-recovery` |
| Show release blockers, expected exit 4 | `python3 -m nuclear gate google/mustang --level phone` |
| Collect read-only diagnostics | `python3 -m nuclear doctor report` |
| Simulate slot A failure | `python3 -m nuclear doctor bad-a` |
| Simulate two bad slots, expected exit 3 | `python3 -m nuclear doctor bad-both` |
| Run tests, build and inspect the lab initramfs | `make check` |
| Exercise detached review signatures with OpenSSL | `sh tools/review-test.sh` |
| Run optional Gio and live D-Bus smoke tests | `make bus-test` |
| Remove compiled artifacts | `make clean` |

For the optional session bus, install the distribution's Python 3 GI bindings, Gio, gdbus and dbus-daemon. The test uses /usr/bin/python3. Run only the in-process check with `PYTHONPATH=. /usr/bin/python3 tests/bus_local.py`. The session service exposes synthetic motion only.

## Architecture

| Approach from the plan | Included in v0.2.7 | Work for a device port |
|---|---|---|
| Mainline Linux | Standard IIO sample reader, inventory, device-independent contracts | Pin kernel, DT, ABI, modules and firmware together |
| Component and SoC reuse | R1 component records, R2 family leads and R3 board profiles | Confirm each revision, panel, bus and mount |
| Legacy adapters | SSP/BBD normalized export reader and E3 candidate records | Connect the actual Samsung 4.14 service and validate parity |
| Adaptive broker | Grants, competing resources, leases, revocation, source selection, explicit reselection | Connect trusted portals, policy persistence and real producers |
| Linux middleware | Session D-Bus example, scoped ownership and typed stage contracts | Integrate PipeWire, ALSA, libcamera and modem services separately |
| Virtualization | Host replay and fault tests, VM ramdisk builder and recipes | Boot with a matching kernel, then verify every physical claim on hardware |

The three runtime plans share a policy implementation. Lean considers one configured provider. Selective, the default, ranks eligible alternatives on a new request. Adaptive also supports explicit reconsideration of live location and video leases. Sensitive sessions never silently switch. A general runtime scheduler is future work.

### Integrated Doctor

`make doctor` builds the portable C selector and the NUCLEAR firmware entry point into `doctor/libnuclear-recovery.a`. It also links both with the read-only agent in `doctor/nuclear-rescue`. The Python CLI calls that binary. The same agent is packaged as a separate process in the VM ramdisk so recovery need not depend on Python or the running OS.

The lab harness accepts `menu`, `shortcut`, `once`, `failures`, `bad-a`, `bad-both` and `vendor`. Vendor priority passes through without opening Doctor. A real port must provide an authorized boot hook, verified image bytes, persistent attempt state and an OEM escape route. The double tap is scoped to the NUCLEAR welcome screen. No Bixby key is required.

- [Architecture and porting guide](docs/ARCHITECTURE.md)
- [Architecture plan (PDF)](docs/architecture-plan.pdf)
- [Technical design (PDF)](docs/technical-design.pdf)
- [Recovery integration and virtual machines](docs/RECOVERY.md)
- [Doctor component manual](doctor/README.md)
- [Evidence and testing](docs/VALIDATION.md)

## License

[MIT](LICENSE) · Copyright 2026 Nuxel contributors. No third-party drivers, vendor firmware or signing keys are distributed.
