# 2027 device matrix and physical checklist

All nine targets are research-only. The supplied roster and original checkout establish labels. Offline review cannot confirm regional variants, board identifiers, fitted modules, firmware or boot authority. The Apple name is a local alias. The three lab profiles are synthetic.

| Order | Board | Family | First independent investigation |
|---|---|---|---|
| Primary 1 · Galaxy S10+ | samsung/beyond2lte | Exynos 9820 | Bind exact Exynos SKU, 4.14 ABI, SSP and per-lens calibration |
| Primary 2 · Galaxy S10 | samsung/beyond1lte | Exynos 9820 | Check regional suffix, DT and mounts separately from S10+ |
| Primary 3 · Moto G7 Power | motorola/ocean | Snapdragon 632 | Audit 6.x interfaces, touch inversion and USB role |
| Experimental · iPhone X | apple/iphone-x | Apple A11 Bionic | Establish board identity, authorized boot and original restore independently |
| Experimental · Pixel 10 Pro XL | google/mustang | Tensor G5 | Verify codename, boot acceptance, rollback and recovery prerequisites |
| Expansion · OnePlus 6 | oneplus/enchilada | Snapdragon 845 | Identify display variants and modem firmware |
| Expansion · POCO F1 | xiaomi/beryllium | Snapdragon 845 | Compare controller reuse and power domains with OnePlus |
| Expansion · Fairphone 3 | fairphone/fp3 | Snapdragon 632 | Confirm fitted touch and host power negotiation independently |
| Expansion · OnePlus 6T | oneplus/fajita | Snapdragon 845 | Check display, input and recovery differences |

## Physical qualification remains open for each device

- [ ] Record model, regional SKU, board revision, SoC stepping, architecture, panel, module variants and firmware. Bind kernel image, config, DTB, ABI, modules, calibration and rollback floor.
- [ ] Validate an authorized restore route, three cold boots, bounded failed trials and intact storage. Record failure injection for each proposed Doctor dependency separately.
- [ ] Measure charging, thermal cutoff behavior, suspend cycles, wake, idle power, display, input, connectivity and privacy revocation in an appropriate lab.
- [ ] Test inbound and outbound calling, voice routes, reliability, SMS, data and wake. Use approved carrier emergency-call test facilities only. Never place a real emergency call as a test.
- [ ] Validate each camera feature per lens, actual sensor semantics, location provenance, USB removal, audio privacy and physical stream shutdown. Repeat under simultaneous load.
- [ ] Capture independently signed measurements and limitations. Rerun affected checks after any bound dependency changes. No shipping decision is implemented.

Reuse comparisons in reports/reuse.json count declared overlaps only. A shared SoC or provider ID does not establish a working integration. Missing time records, new component counts and demonstrated reuse remain null.
