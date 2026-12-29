# NUXEL DOCTOR 0.2  /  NUCLEAR emergency recovery

**Engineering preview · Read-only diagnostics · Zero qualified phone profiles**

Use this package to integrate a recovery decision into a boot manager you control and to build a Linux diagnostic ramdisk for a lab VM. It contains no handset kernel, signed firmware, partition map or installer. Never flash the lab archive. The reference screen in `concept.png` is design artwork. The working interface is text.

## What to do in an emergency on a future supported port

1. Open the device's documented boot menu. Choose **NUCLEAR → Nuxel Doctor**. Where the NUCLEAR welcome screen advertises it, release the keys and **tap Volume Up twice** within the first three seconds. No side key, cable, Bixby or third button is required by the gesture. Getting to that screen still depends on the device.
2. Wait for **Read only**. A key sequence requests diagnostics and grants no repair privileges. If the shortcut fails, use the normal menu. Avoid repeatedly forcing resets.
3. Check power, storage visibility and USB state. Record unknowns as unknowns. A charging icon says nothing definitive about data connectivity. If the local panel fails, use a previously qualified console. If USB fails, use the local controls.
4. Exit through the verified boot manager. If Doctor is unavailable, use the documented OEM recovery route for that exact board. Do not unlock, repartition or wipe to troubleshoot an unverified port.

These are product controls to implement. The lab console accepts `help`, `info`, `usb-status`, `storage-list`, `power-status` and `quit`. Quit ends a session. Lab init starts another after two seconds. Three consecutive launch or abnormal exit failures stop retries. See the [v0.2.6 state contract](../docs/RECOVERY.md) for the canonical record and transition API.

## Build and verification

On a Linux host with Make, a C11 compiler, Python 3, binutils and static libc development files, run from the extracted directory.

```sh
make test
printf 'info\nusb-status\nstorage-list\npower-status\nquit\n' | ./doctor-agent
make clean
make lab
```

The first command builds the freestanding policy object and a host agent, exercises 294,912 combinations of selector inputs without a persistence backend, and runs specific trial, timing and protocol cases. Normal and undefined-behavior sanitizer runs passed on x86-64 Linux. The lab build produced a gzip newc archive whose six entries and embedded binaries were checked. No VM boot, USB enumeration, real battery reading, physical menu, watchdog or phone recovery has been validated. The host exposed no usable sysfs readings. Tests do not prove all combinations of firmware, timing or power loss.

For an isolated VM, supply a matching x86-64 Linux bzImage with built-in initrd, gzip, ELF, sysfs, 8250 serial console and TTY support. Example invocation, unexecuted here:

```sh
qemu-system-x86_64 -m 256M -nodefaults -display none -serial stdio \
  -monitor none -nic none -no-reboot -kernel ./bzImage \
  -initrd ./lab.cpio.gz -append 'console=ttyS0 rdinit=/init panic=1'
```

Expect `DOCTOR/0.2 READ_ONLY`. Enter one command per line. Stop the VM from the host. No disk is required. The lab PID 1 opens the console, requests read-only sysfs, drops groups and identity in the child, sets no-new-privileges and supervises the agent. It has no shell or USB setup. Run `make clean` before switching compilers. For a different lab ISA, use e.g. `make lab CC=aarch64-linux-gnu-gcc` with that static toolchain and a matching virtual machine and kernel. Rebuild and sign separately for each board.

## The portability boundary

Treat NUCLEAR as the integration layer. Its actual API and source were not supplied. The contract below is a proposed adapter. A service that starts after the main Linux kernel cannot rescue a missing copy of that kernel. A boot manager that runs first can make a genuinely separate choice.

| Deployment path | Entry that can be offered | Dependencies to disclose |
|---|---|---|
| Locked phone with no approved custom target | Existing vendor recovery only | Doctor unavailable |
| NUCLEAR running inside the OS | Request next boot, if firmware already supports it | Working OS to request it and an accepted target |
| Approved recovery image or shared boot path | Existing recovery selection | Every shared boot, vendor, DT and recovery component |
| Controlled early selector | Menu, optional gesture, one-shot and bounded failure policy | Firmware before selector, its storage and verified Doctor bundle |
| UEFI, U-Boot or other controlled Linux boards | Native boot entry, keyboard or accessible local control | Firmware support, architecture, console, drivers and trust policy |
| Keyless or headless hardware | Native menu where present, authenticated one-shot or qualified failure policy | At least one proven way to observe and exit Doctor |

Do not infer support from brand, connector, CPU family, an unlocked OS slot, or an Android version. iPhones and other closed platforms have no assumed integration route. A Samsung Download endpoint, Qualcomm EDL, fastboot, fastbootd and recovery are distinct capabilities. Only advertise a route proven on that firmware. Keep vendor emergency selection ahead of Doctor. A Doctor partition alone cannot change any earlier stage.

## Integrating the portable core

Compile `doctor.c` with `doctor.h` into the authorized selector. It needs C11 integer and Boolean types, no operating system, allocation or I/O. It trusts its caller. Do not deserialize a struct from USB or disk into this API.

1. Process hardware safety conditions and OEM requests first. Match immutable board identity, firmware range and boot state against a verified profile. On ambiguity, delegate to stock policy. Never derive trust from a user-controlled command line.
2. On the NUCLEAR welcome screen only, initialize `struct nd_gesture g = {0}`. Feed `nd_sample(&g, elapsed_ms, level)` a monotonic relative time and a debounced physical level. Start within 50 ms, then sample at most 50 ms apart, ideally every 10 ms. Report simultaneous keys or input faults as ND_OTHER. Discard auto-repeat. Disable this shortcut if Up already has a conflicting action. Do not delay ordinary boot to listen.
3. The first 80 ms must be released. Each press lasts 60–600 ms with an 80–500 ms released gap. The second release must occur by 3000 ms. A stuck key, extra key, clock reversal, excessive gap in sampling or invalid transition cancels recognition until the next menu. On true, submit ND_SHORTCUT once. Keep ND_MENU available independently via native navigation, touch, keyboard or a switch-access interface.
4. Resolve one request in priority order after vendor handling. Prefer explicit local selection, then a secure one-shot, then failure recovery. A one-shot must be authenticated, bound to this board and boot generation, fresh and durably consumed before setting once_consumed. A normal OS command alone is insufficient. If authorized storage is absent, disable the feature.
5. For automatic recovery, a suggested policy is three consecutive failed normal starts after native slot retries, excluding power loss, user cancellation, pending updates and ambiguous resets. Consume one durable rescue allowance before setting failure_budget_consumed. Re-arm only after verified normal health or authorized local intervention. A Doctor crash must never count as a normal failure. Rate-limit manual retries of a crashing slot and quarantine it through authenticated metadata. These counters belong to the adapter.
6. Verify Doctor metadata and each available candidate with the platform verifier. Populate nd_boot from these results. Call `nd_select(&state, reserve, context)`. ND_PASS delegates to existing boot policy. ND_FALLBACK enters the preserved safe menu or vendor path exactly once. ND_A and ND_B permit handoff only to the same verified bytes. Pin them in protected memory or reverify immediately before execution. If the load fails, do not recursively re-enter selection.
7. For a single image use preferred 0, no trial, and an unavailable B. Set healthy only for a provisioned known-good image. Do not synthesize metadata validity from a missing record. Factory provisioning is a separate trusted process.

### Required per-board record

Ship a signed, versioned record as part of the trusted boot configuration. Keep a second copy of this evidence outside the phone. Start with all optional capabilities off. Reject unknown schema versions and duplicate or ambiguous identities.

| Group | Evidence needed before enablement |
|---|---|
| Identity | Exact board, SKU, revision, SoC, ISA, firmware range, policy state and source of each value |
| Entry | Earliest authorized selector, accepted image format, trigger map, OEM priority, escape route, reset causes |
| Boot payload | Kernel ABI, DTB/ACPI, overlays, bootconfig, ramdisk, firmware, vendor modules and which are shared |
| Storage | Controller, logical unit, partition IDs and bounds, alignment, actual A/B or snapshot state, separate Doctor locations |
| Trust | Accepted signer, revocation rules, protected rollback floor, authenticated state backend, update authority |
| User access | Input driver and timing traces, local language, screen mode, text fallback, headless exit test |
| Power and USB | PMIC, thermal limits, watchdog, role switch, controller, PHY, authorized USB IDs and data-path test |
| Qualification | Build digest, test dates, tested units, failed cases, support level and maintainer |

### Image and failure isolation

Package the minimum kernel, hardware description, early firmware, drivers and initramfs in the format that the selected firmware actually verifies. Include storage, clocks, pins, regulators, watchdog and at least one usable console. Add DRM/KMS, USB device mode, Type-C, battery and persistent crash reporting only where qualified. Avoid module dependencies on the failed OS. Measure compressed size, peak unpacked RAM, scratch space and alignment before allocating anything. Never resize a retail partition from a generic estimate.

| Failure | Condition for survival |
|---|---|
| Rootfs or userdata lost | All startup inputs and policy remain outside both |
| Normal boot or TWRP lost | Independent selection and load path exists |
| vendor_boot, init_boot, DTBO or shared firmware lost | No required stage reads the failed dependency |
| Partition table unreadable | Earlier stages can locate, bound and verify the image independently |
| One Doctor slot damaged | Other verified, healthy slot and valid state remain readable |
| Both slots, metadata or selector lost | Preserved vendor path must be independently reachable |
| USB or display lost | A second usable input and output path survives |
| Dead storage, RAM, processor or power rails | On-device software cannot guarantee recovery. Escalate to hardware service |

Two copies on one flash chip share its failure modes. Separate recovery hardware on a new design can improve availability. It cannot be added by naming a partition.

### Doctor A/B and rollback

Doctor slots are independent of OS slots. Keep preferred as the last successful slot. Stage only into the inactive location, invalidate its healthy flag before changing content, verify after durable readback and publish the trial atomically with at most two attempts. The selector rejects malformed state and requires a verified healthy fallback for trials.

The reserve callback receives context, zero-based candidate and remaining attempts. Compare the authenticated generation against the snapshot, commit the decrement durably, read back and return true only on success. Use a platform atomic store or redundant authenticated records with protected freshness. Torn, stale or conflicting state cannot authorize a trial. A failed reservation keeps the known-good path. A null callback skips trials. Do not trust a CRC for authenticity.

Mark success only after verified startup, watchdog handoff, safe storage policy and a working user channel. Bind acknowledgment to the attempted image and boot nonce. Publish new preference and clear trial together. Never raise a rollback floor until another recoverable image also satisfies it. A revoked image never becomes eligible simply because it is older. If secure state cannot be maintained, omit unattended trials.

## Diagnostics and UI

The five screen rows are System overview, Hardware checks, USB diagnostics, Repair locked and Exit options. Render labels from capabilities. Use text plus color, scalable fonts, visible focus, safe insets and no touch-only confirmation. On small panels drop the mascot first. Never burn live values into the splash. Check mode, pitch, allocation bounds and pixel format before rendering. Display startup and USB startup must have independent deadlines. A supervisor must interrupt a stuck worker or invoke the board's bounded fallback.

The agent intentionally reports only aggregate counts, battery percentages where exposed, and unknown trust. Block entries can include partitions, virtual disks and loop devices. Zero entries is not a diagnosis of dead flash. No path, serial number, user data or raw kernel log is returned. Responses end with a dot line except BYE. Input is printable ASCII with LF or CRLF, 63 bytes per command, 128 requests and 8192 input bytes per session. A malformed line is discarded through LF. Unknown commands are denied. Provide external idle timeouts and rate limits on real transports.

For USB ports, confirm peripheral role, PHY and a profile-selected UDC. Configure one ACM function with assigned identifiers via configfs, then bind only the approved controller. Do not take the first UDC blindly. Track unavailable, peripheral ready, bound, host configured and agent responding separately. Only the last proves the protocol works. Drop the session on disconnect. The agent counts UDC entries only. It does not configure or authenticate USB. Before exposing any external session require local consent or established device policy and a supervised unprivileged process. No shell, ADB, mass storage or networking by default.

Typical endpoints are /dev/ttyGS0 on the gadget, /dev/ttyACM* on Linux, /dev/cu.usbmodem* on macOS and an assigned COM port on Windows. Match the actual device. A terminal's 115200 value is advisory for virtual ACM. Physical UART has separate electrical and speed requirements. Do not infer a UART from USB-C.

## Repair boundary for a future release

The supplied agent has no repair command. Do not add a writable shell. Keep normal storage unmounted, including encrypted userdata. Even a nominally read-only filesystem mount may replay a journal. Keep logs bounded in RAM and require consent before exporting redacted logs. Preserve platform encryption and boot verification.

A separate reviewed maintenance service would require owner authentication, fresh local confirmation of exact target and image, a signed device-specific manifest, verified battery and thermal margins, exclusive access, sufficient space and a proven independent restore path. Deny unknown layouts, overlapping aliases, mounted or active targets, snapshot merges, both Doctor slots, trust storage, partition tables, calibration and boot-critical firmware. Never accept arbitrary device paths.

Stage only to a validated inactive OS destination. Verify the complete compatible image set and rollback policy before changing anything. Record intent durably, write, flush, reopen, compare full readback, verify the boot chain, then atomically schedule a bounded trial. Keep the prior selection until all checks pass. On interruption, distrust partial output and resume only from authenticated state. Single-slot in-place repair stays disabled without an independently tested restoration mechanism. Backup and wipe require distinct policies and are outside this build.

## Release gate

- [ ] Boot the lab VM and verify session restart, missing sysfs, malformed input and console loss.
- [ ] On spare matching hardware, prove the vendor escape route before and after each change. Exercise cold, warm, charger-only and watchdog starts.
- [ ] Verify menu-only use, conflicting OEM keys, button held at reset, bounce, keyless access and accessible exit.
- [ ] Test absent panel, absent USB, host disconnect, wrong role, slow enumeration and full loss of both channels. No infinite retries.
- [ ] Fault-inject every claimed independent dependency using disposable images. Record the observed survival matrix for each SKU.
- [ ] Test wrong board, corrupted payload, revoked signer, rollback denial, stale counters, metadata tears and power loss at each trial boundary.
- [ ] Confirm no userdata mounts, no unexpected block writes and no secrets in output. Distinguish authorized boot metadata changes from agent activity.
- [ ] Prove successful recovery and return to normal boot on multiple units. Publish only tested capabilities. Requalify after firmware changes.

## Platform references

- [AOSP bootloader responsibilities](https://source.android.com/docs/core/architecture/bootloader) and [generic boot partition layouts](https://source.android.com/docs/core/architecture/partitions/generic-boot)
- [Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot/avb) and [A/B update behavior](https://source.android.com/docs/core/ota/ab)
- [Linux USB gadget configuration](https://docs.kernel.org/usb/gadget_configfs.html) and [gadget serial](https://docs.kernel.org/usb/gadget_serial.html)

These describe platform primitives. The gesture, retry budgets, interface and integration contract are Nuxel proposals.
