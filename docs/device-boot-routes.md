# Device boot routes

Use the [device request](https://github.com/illdynamics/nuclear/issues/new?template=device.yml) as the current record for one exact variant. Requesters can skip technical details. Maintainers can edit the boot section later and link a [testing report](https://github.com/illdynamics/nuclear/issues/new?template=testing.yml) for each build.

Record the normal boot path separately from temporary testing and recovery. Mark each path unknown, proposed, source-documented or observed on the exact unit. Include the build, date and source. An available unlock method does not establish the current lock state. A rescue menu alone does not demonstrate a successful restore.

These examples describe research status on 2 January 2027. They provide no flashing instructions or device qualification.

## Microsoft Lumia 550 · microsoft-saimaa

The [Lumia port](https://github.com/axy0n-qli/linux-microsoft-lumia-550/blob/25e8daf995b0d22cc25526e093db7cde3c88e063/README.md) reports two paths on hardware.

- **Persistent microSD boot.** Microsoft UEFI → BootShim on the EFI system partition → LK → boot.img on microSD partition 1 (ext2) → Linux 6.1.0-saimaa → root on partition 2 (ext4) → /sbin/init. The port offers multiple root filesystems. Record which one actually booted and which init ran.
- **Temporary test.** LK fastboot → RAM boot image → BusyBox /init → rcS. Reaching this shell does not demonstrate persistent root mounting or stock recovery.

Record the RM variant and verify independent restoration separately. The boot chain uses internal EFI files even when Linux runs from the card.

## Samsung Galaxy S10+ · beyond2lte · [request #10](https://github.com/illdynamics/nuclear/issues/10)

[Nuxel documents](https://github.com/illdynamics/nuxel/blob/1aa49bccc62c3be28eaab3af36e337c3222a34a7/README.md) Samsung S-Boot → ARM64 Linux 4.14 with embedded initramfs → Fedora 43 ext4 root → `switch_root` → systemd. Confirm the installed build and restore path on this SM-G975F before testing.

## Motorola Moto G7 Power · ocean · [request #11](https://github.com/illdynamics/nuclear/issues/11)

The [ocean configuration](https://github.com/illdynamics/nuxel/blob/1aa49bccc62c3be28eaab3af36e337c3222a34a7/boot/g7power/boot-config.txt) proposes stock ABOOT → lk2nd → mainline Linux → ext4 root on internal storage. Confirm the XT variant, kernel revision, actual storage layout and restore path. Linux 6.x is a target.

## Samsung Galaxy S22 Ultra · [request #12](https://github.com/illdynamics/nuclear/issues/12)

Route unknown. Confirm the SM-S908 suffix, region, SoC, bootloader restrictions and recovery options before choosing a kernel. Linux 6.x is a feasibility question. Do not inherit the S10+ boot route.
