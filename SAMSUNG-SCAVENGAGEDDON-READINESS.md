# Samsung integration handoff · v0.3

**Ready for offline intake planning.** No driver, firmware, device dump or code was harvested. No automatic import, deployment authority or physical clearance is present. Check the [Crystalliza gates](docs/PATCH-026.md) and require a passing full run for this revision before scavenging. Historic platform restrictions apply only to the hosts that reported them.

## Intake contract

1. Preserve an immutable inventory export per exact SKU and revision outside source control. Redact personal identifiers and secrets. Record acquisition method, origin, rights, timestamp and SHA-256. Decode sanitized records with the CLI. Keep unknown fields null. A matching name is a lead.
2. Follow examples/ports/alpha.json for nuclear.import/v1. Remove synthetic facts. Record source, compatible, unique slot, revision, transport, electrical contract and firmware interface per part. Every compatible needs a source observation. The kernel record must pin build, ABI, architecture, DTB, module ABI map, firmware and verified interfaces. Check actual hashes and ABI externally. Never infer features from 4.14 alone.
3. Put R1 declarations in hardware/components/<id>.json using nuclear.component/v2. Include maintainer, provenance, licensing, redistribution policy, allowed hardware and firmware revisions, interfaces, dependency/conflict graph, providers and evidence references. Review payload licenses separately. Keep proprietary firmware external and calibration private.
4. Put only common R2 leads, architecture constraints and provider suggestions in hardware/families/exynos9820.json. Record R3 wiring and explicit provider allowlists independently in devices/samsung/beyond2lte.json and devices/samsung/beyond1lte.json. Verify SKU, DT, panel, power rails, mounting, firmware and OEM entry independently. Do not copy qualification, images or calibration between siblings.
5. Declare nuclear.provider/v1 in hardware/providers. Assign operation, source, resource owner, E/C/R, inputs, exact output, required features, permissions, thermal and network policy. A new public operation needs a separate policy review. Treat legacy exports as unverified. For nuclear.evidence/v2 create new board, firmware, kernel, dependency and provider bindings and independently signed physical tests.
6. Reuse Broker policy, contracts.Session, Owner protocols, media.Layout and Buffer as integration points. Authenticate both peer and provider outside imported data. Enforce lease generation on each delivery. Require producer acknowledgement after cancellation, buffer drain and fence completion. Keep DMA-BUF, V4L2, PipeWire and GPU data off the control bus. Test each exporter/importer pair before permitting direct transfer.
7. Update SOURCES and compare both port reports and unrelated boards. Run make check, cli-test, bus-test, sanitize, arm64, arm64-linux and reproducible as separate targets. Include grant denial, stale lease, disconnect, concurrent ownership, provider loss, malformed observation, restore and wrong-board cases.

## Ordered integration checklist

These are proposed investigations. Each requires a separate physical sign-off.

| Order | Subsystem | First boundary to establish | Evidence to collect later |
|---|---|---|---|
| 01 | Display and graphics | DRM/KMS ownership and formats | Scanout, fences, resume |
| 02 | Touchscreen | Exact controller, orientation and calibration | Corners, multitouch and wake |
| 03 | Sensors and rotation | IIO or normalized legacy export | Six poses on each board |
| 04 | Audio | Route ownership and ALSA topology | Capture, playback and privacy |
| 05 | Bluetooth | Controller firmware and transport | Reconnect and profile changes |
| 06 | Wi-Fi | Firmware and regional policy | Suspend, resume and network loss |
| 07 | Cellular data | Single modem owner and bearer lifecycle | Reconnect, data and wake |
| 08 | Telephony | Separate voice control and audio routing | Calls, SMS, audio, approved emergency test facility |
| 09 | Camera | Per-lens capture, processing and cancellation | Real scenes, focus, recording and drain |
| 10 | GNSS | Measured source, time and uncertainty | Independent outdoor fixes |
| 11 | NFC | Controller identity and power management | Physical RF and application exchange |
| 12 | Fingerprint | Trusted authorization adapter | Authorized enrollment, rejection and revocation |
| 13 | USB-C | Role, current and removal | Hot unplug, audio and host power |
| 14 | Charging and power | Policy authority and measurements | Charging, suspend and battery safety |
| 15 | Thermal | Kernel limits and fail-safe behavior | Controlled load and cutoff validation |
| 16 | Recovery | OEM priority and authenticated selector | Independent restore and rollback drill |

The order is for source review. Prove safe power, thermal protection and recovery before any future physical experiments. Production bus authorization, real drivers, DMA-BUF exchange, secure metadata, physical teardown and boot integration remain adapter work. No sensitive operation becomes callable merely by adding a declaration.

## v0.2.2 intake rehearsal

Run these commands from the project root on Linux. The gate intentionally returns 4.

~~~sh
python3 -m nuclear decode lab/intake dt examples/raw/intake-compatible
python3 -m nuclear port lab/intake --inventory examples/ports/intake.json
python3 -m nuclear diff lab/alpha lab/intake
python3 -m nuclear gate lab/intake --level phone
~~~

Follow the ten steps in tests/test_v022.py, class Intake. The R1 record hardware/components/lab-motion.json depends on accel. R2 hardware/families/lab.json suggests iio. R3 devices/lab/intake.json retains iio and adds motion. Both parts, an explicit synthetic kernel ABI and a matching board identity appear in examples/ports/intake.json. The test substitutes the decoder's recorded compatible list, checks the exact assembly order and provider candidates, compares reuse against lab/alpha and tests the independent grant and observation path. The estimate is explicitly synthetic. Removing the base part blocks assembly. A firmware mismatch excludes the affected provider. The checklist and release denial survive a successful request. Inspect reports/intake.json for the complete comparison.

For future Exynos implementations keep downstream Linux 4.14 adapters and mainline equivalents in separate reviewed provider records. Use the same versioned semantics only after verifying units, timestamp domain, calibration and output compatibility. Keep private calibration and firmware bytes out of the source tree. No synthetic evidence or authorization migrates into either Samsung board. Repeat qualification for each exact device and build. Use the current full certification report for generic readiness. The v0.2.2 reports are historical.
