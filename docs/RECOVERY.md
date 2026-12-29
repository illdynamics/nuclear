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
