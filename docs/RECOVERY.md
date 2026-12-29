# Boot and recovery boundary

The normal broker runs after Linux starts. It cannot select a rescue kernel before its own kernel loads. Integrate the C policy into the earliest authorized boot manager on each target. Keep the Doctor payload separate from the OS even though its source is maintained here.

1. Preserve platform safety handling and OEM entry before processing NUCLEAR events. With no trusted profile return to native policy.
2. Include `doctor/nuclear.h` and link the target build of `libnuclear-recovery.a`. Build with the target CC and AR after cleaning. Inspect target ABI and any compiler runtime dependencies. Never link the host simulator into firmware.
3. Populate nd_boot only from verified image, board, rollback and health state. Feed nd_sample debounced key levels and monotonic milliseconds during the NUCLEAR welcome screen. Set shortcut only for a recognized gesture. Keep a menu alternative for missing or conflicting keys.
4. Call nc_recovery once with nc_event, a consume callback, a reserve callback and trusted context. Local menu takes priority over a permitted shortcut, then a one-shot and finally three failed normal starts after native retries. Consume must atomically validate freshness, purpose and reboot generation and persist consumption. Reserve must persist a trial decrement before handoff. A null callback denies the dependent action. Do not count manual resets, power loss or Doctor failures as normal OS failures.
5. ND_PASS resumes OEM policy. ND_FALLBACK enters a safe recovery menu once. ND_A or ND_B requires loading the same verified bytes and preserving a working alternate. Never turn a selector result into an unchecked jump or a flash command.

Doctor A/B is distinct from OS A/B. The simulation changes in-memory facts only. No signing authority, physical key reader, permanent storage backend, USB gadget, watchdog, panel renderer or bootloader installer ships here. See the [component manual](../doctor/README.md) for timing, failover, USB and repair boundaries.

## Lab builds

Run `make check` on x86-64 Linux. With a matching Linux bzImage supporting initrd, gzip, serial console and sysfs, run from the project root:

```sh
qemu-system-x86_64 -m 256M -nodefaults -display none -serial stdio \
  -monitor none -nic none -no-reboot -kernel ./bzImage \
  -initrd doctor/lab.cpio.gz -append 'console=ttyS0 rdinit=/init panic=1'
```

For ARM64, use a matching cross compiler with static libc and a Linux Image with virt and PL011 support:

```sh
make clean
make lab CC=aarch64-linux-gnu-gcc
python3 tests/ramdisk.py
qemu-system-aarch64 -machine virt -cpu cortex-a57 -m 512M -nographic \
  -monitor none -nic none -no-reboot -kernel ./Image \
  -initrd doctor/lab.cpio.gz -append 'console=ttyAMA0 rdinit=/init panic=1'
make clean
```

These recipes need separately provided kernels and QEMU. The VM boots straight into the agent, bypassing simulated selection. The host harness exercises the entry policy. Lab PID 1 drops the console child's privileges. Quit restarts the console after two seconds. Stop the VM from the host. There is no disk requirement or write service.

## Deployment plans

Choose one method per qualified board. The plan command prints a rehearsal only. Existing recovery needs a rehearsed operator restore. A/B needs authoritative slot status, bounded attempts and rollback compatibility. RAUC requires a bootloader integration and explicit good-boot marking. systemd-sysupdate requires reviewed transfer sets and a separate boot decision. Test power loss, stale state, interrupted staging and a late service failure. Never treat a transfer success as boot success.

## v0.2 trusted adapter and preview

For new integrations include verified.h and call nc_verified with an authenticated platform adapter. An OEM request or absent event passes through before any platform call. An authenticated one-shot offers a keyless route. Require board-bound metadata, independent rollback checks for both slots, atomic attempt reservation, and watchdog arming before handoff. The reference requests a 30-second watchdog. A rejected arm falls back and may already have consumed the trial. A real port must define watchdog servicing, success and expiry behavior. nc_exit requests a verified menu through the adapter. A missing callback cannot confirm exit. These functions are contracts tested with host callbacks. The original host simulator still uses nc_recovery.

Each port report models a proposed local image. Hardware, vendor firmware and storage remain dependencies. Normal userspace, kernel, ordinary recovery, shared boot components and partition metadata stay unknown until isolated failure tests demonstrate survival. A device without a compatible selector must keep the original entry mechanism. A/B applies only to a compatible Doctor deployment. The Apple track has no inferred slot or partition layout.

Open ../reports/doctor.html for the simulated preview or use python3 -m nuclear preview for text. ui.Screen supplies focus, unavailable states and optional shortcut visibility. Buttons only inspect simulated data. The agent reports UDC counts, which cannot verify USB cable, enumeration, host role or data transfer. The browser preview is separate from the C process. No framebuffer, native key driver or DRM integration is claimed.

## Doctor state records in NUCLEAR v0.2.6

Use `nd_state_write` and `nd_state_decode` for storage. Each v1 record contains 256 bytes. Offsets 0–31 hold eight little-endian 32-bit words for magic, version, generation, flags, preferred, trial, remaining attempts and rollback floor. The next 32 bytes hold eight little-endian image-set digest words. Bytes 64–251 must be zero. Offset 252 holds the little-endian FNV-1a checksum over the first 252 bytes. The golden fixture in the state test matches the existing little-endian format. Reject noncanonical records. Reprovision from a trusted source if an older record used a different layout. Never cast persistent bytes to a C struct.

Start with an authenticated known-good image set, no pending update and no trial. The platform supplies an authenticated snapshot and binds the candidate set, slot, rollback policy, boot nonce and health acknowledgement. `nd_state_step` computes a next record in memory. Persist it to the inactive record, flush, read back and authenticate it, and compare the expected generation inside the platform transaction before honoring the result. A checksum detects accidental damage. Only a separate trusted verifier and protected freshness state can prevent forged records or replay.

1. PREPARE records an intent. A pending selection requires the safe menu.
2. STAGE requires a verified candidate. It starts two trials of the alternate image while retaining the preferred slot.
3. SPEND reserves one attempt before handoff. The adapter must commit this decrement durably in the selector's reserve callback.
4. CONFIRM requires a spent attempt, renewed verification and a trusted success acknowledgement. CANCEL keeps the last known good slot.
5. Equal generations must have identical canonical bytes. A decreasing rollback floor across valid records triggers fallback. At UINT32_MAX stop updates and require trusted reprovisioning. Do not advance the floor through this helper.

The host simulator interrupts each tested transition at every byte boundary. Device power loss, authenticated storage, hardware watchdogs and independent boot paths require separate qualification.
