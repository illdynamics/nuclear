# NUCLEAR v0.2.7 · remaining limitations

## Generic implementation scope (complete)

The generic foundation is verified for its defined, testable scope: native
Linux build/test/sanitizers, ARM64 freestanding and static builds, real private
D-Bus ownership/authorization/concurrency/endurance (64-lease ceiling, 128
clients tested), parser fuzzing, resource reference model, mutation detection,
certifier self-verification, reproducible packaging and Doctor generic safety
contracts.

## Not claimed (adapter / physical scope)

1. **Physical qualification.** Zero handsets are qualified. Nine research
   profiles remain drafts. No physical power-loss, watchdog, display, USB,
   charging, thermal, radio or camera testing was performed.
2. **Authenticity.** The Doctor record checksum detects corruption only. It is
   not cryptographic authentication or anti-rollback; that needs a separate
   trusted verifier and protected monotonic state.
3. **Storage durability.** Persistent storage and crash-consistency beyond the
   simulated byte-prefix interruption are platform adapter responsibilities.
4. **Deployment controls.** No OS identity provisioning, policy installation,
   service-manager confinement or real accounts are certified. The reviewed
   `packaging/org.nuxel.Hardware1.conf` is a template; the demo is synthetic.
5. **Cross-architecture execution.** ARM64 binaries are built and their ELF and
   ramdisk structure inspected, not executed on target hardware.
6. **Real hardware adapters.** No real camera/sensor/audio/modem driver,
   DMA-BUF exchange, metadata signing authority, watchdog driver or bootloader
   installer ships here.

These are intentional boundaries for Samsung Scavengageddon, not fabricated
passes.
