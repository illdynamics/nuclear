# NUCLEAR 0.2 engineering guide

## Technical design

A port has three separate inputs. A trusted source checkout declares plausible hardware, an untrusted export describes observations, and a trusted service supplies current permissions and readiness. Only the three synthetic boards can instantiate Broker. The independent Doctor selector has no Python dependency. The archive includes the original design PDFs and the supplied brief in nuclear-v0.2.md as historical inputs. This guide and the code describe the release.

| Boundary | Version | Consumer |
|---|---|---|
| Board, family, component | v2 | profiles.resolve and port.registry |
| Provider declaration, normalized runtime contract | v1 | broker and review snapshot |
| Snapshot | v2 | detached review |
| Inventory export, import, kernel | separate v1 schemas | inventory.collect and port.port |
| Evidence | v2 | qualification.check_record and transition |
| org.nuxel.Hardware1 | 1 | optional synthetic session only |
| DOCTOR | 0.2 | read-only line protocol |

Keep one userspace build per architecture. Store kernel builds, DTBs, module bundles, device calibration and licensed firmware separately. Select by verified features and the exact module ABI. The kernel fixture checks declared ABI equality only. A deployment adapter must verify actual image digests, module signatures, symbol compatibility, DT and firmware provenance. No kernel major version implies feature availability. Retire a 4.14 adapter after mainline parity tests, upgrade and restore drills, and removal of the final consumer. Userland has no Android runtime or vendor library dependencies.

## Developer workflow

Use Linux with CPython 3.10 or later, GNU Make 4, GCC with C11 and binutils. The ordinary suite needs libc headers. Static libc and readelf are needed for make check. GCC 14 was used for make analyze. Optional tools include OpenSSL for source review, Gio for the bus smoke test and an HTML5 browser for preview. macOS lacks the Linux sysfs and initramfs test environment. Cross-build the standalone selector with a target compiler separately. No pip dependencies, Internet fetches or privileged steps are part of the core build.

Run make clean, make check, make demo, make analyze and make sanitize separately. The sanitizer target rebuilds the C binaries and cleans them on success. Use ASAN_OPTIONS=detect_leaks=0 only on hosts where the leak tracer cannot run. Run sh tools/review-test.sh and make bus-test separately. make reports regenerates the JSON and HTML. make reproducible also compares separate source copies and their native lab archives with the same toolchain. Each reviewed payload path must appear in SOURCES in sorted order, including SOURCES itself. Set aside private material outside the tree. Verify the extracted payload with sha256sum -c SHA256SUMS. The historical logs and code change counts describe this release and are not recalculated by make reports.

## Onboard a board

1. Check docs/ROADMAP.md for alias collisions. Generate a declaration with the draft command below. Supply a traceable source reference. Review it before placing it in devices/vendor/model.json. New families need their own v2 family record.
2. Start from examples/ports/alpha.json. Set the exact board, identity or null, kernel record or null, available source arrays and observed parts. Remove every synthetic detail. Use local, sanitized identifiers only. No raw device dumps, serial numbers, credentials or calibration bytes.
3. Run port with the board and --inventory. The command reads normalized JSON strings from DT, ACPI, sysfs, config, modules, USB, PCI, I2C, SPI, ALSA, V4L2, DRM, IIO, manifest, firmware and kernel exports. Each part must point to a compatible in its declared source. Transport and electrical constraints must be explicitly supplied. See PATCH-021.md for recorded decoders. Full binary table parsing and automatic topology extraction remain external. Empty means no imported facts. The separate inventory command returns a redacted local summary.
4. Compare the candidate against the exact compatible list, SKU and board revision. Region, SoC stepping, firmware and calibration remain separate review items. Conflicts stop matching. An exact declared match still needs authenticated live identification. Review matched components, missing interfaces, family leads, provider hints, unclassified identifiers, recovery graph, tasks and tests. An empty list of components does not prove a board has none.
5. Add only necessary declarations and tests. Update SOURCES. Run make check and make reports, then compare reports for unrelated boards before signing a fresh review snapshot. Carry out the physical checklist separately.

~~~sh
python3 -m nuclear draft vendor/model sdm845 'local schematic revision 4'
python3 -m nuclear port lab/beta --inventory examples/ports/beta.json
python3 -m nuclear diff oneplus/enchilada xiaomi/beryllium
python3 -m nuclear gate samsung/beyond2lte --level phone
~~~

Gate exit 4 is expected. Redirect only to a new file to avoid truncating an existing declaration.

## Reuse and provider development

R1 records describe a component implementation. Specify each allowed revision, transport, electrical contract, firmware interface and required kernel feature. Empty hardware allowlists match nothing. Required edges must resolve. Optional edges participate when present. Duplicate slots, ambiguous candidates, cycles and active conflicts fail. An unresolved dependency clears the assembly. At present only synthetic accelerometer replay has complete predicates. Both touch controllers remain leads.

R2 defaults are suggestions. The R3 provider allowlist explicitly keeps, suppresses or adds IDs. The snapshot reports each difference. Family architecture restrictions apply when known. A board cannot redefine a provider, relax a component constraint, import a sibling's qualification or replace a missing identity with its family. Field provenance is inherited from the source record. Keep distinct citations in notes for facts from different sources. The registry does not import executable modules.

For a new provider, copy the nearest hardware/providers record, assign one owner per resource and name a versioned output. Every input must reference a provider with identical format semantics. Declare permissions, network use, thermal cost, required and alternative features and all three axes. Add a public operation to the closed policy map only after privacy review. Add the ID to each eligible board and include grant denial, stale input, conflicting owner and removal tests. Keep service authentication outside the request body.

Request.sources, capability and output are hard constraints. A preference cannot relax them. Check maximum aggregate energy and per-stage quality before ranking. Sessions have a 300-second limit, 10-second heartbeat age and 64 active leases per broker. One reentrant lock serializes validation and acquisition across the full provider chain. No partial reservation waits for another lock. Only the hub supports sharing. Cancellation checks the generation. Disconnect revokes grants. A lost input invalidates subscribers. Failures trigger 2, 4 and 30 second cooldowns. There is no autonomous retry. A fresh valid heartbeat after cooldown clears failure history. Adaptive refresh requires explicit client action and has a two-second hold after replacement.

| Owner adapter | Required behavior before confirming termination |
|---|---|
| Camera | Stop capture, drain downstream queues and wait for outstanding fences |
| Sensor hub | Release one subscription and retain all other clients |
| Audio | Revoke stream grants and drain PipeWire endpoints |
| GNSS | Stop delivery to the caller, preserve shared sensor clients |
| Modem | Serialize control and confirm call state independently of voice routing |

These are integration obligations for contracts.Owner. Broker revocation is logical only. No physical cancellation acknowledgement is produced. Session binds an opaque per-connection key to a trusted portal result. The demo bus grants synthetic motion only.

## Media path

media.Layout covers a single linear plane with explicit size, stride, format and modifier. negotiate requires an endpoint-pair-specific tested set for direct DMA-BUF, V4L2, DRM or GPU paths. Memfd, shared memory and PipeWire are modeled conservatively as copy fallbacks requiring explicit consent. Match both endpoint layouts and have the trusted adapter verify actual FD size, mapping, modifier and synchronization support. Transfer increments the generation, waits for an adapter fence assertion when required and closes ownership on a null target. The model assumes a serialized owner. It does not import descriptors, wait on real fences or measure performance. Keep the payload between producers and consumers.

## Evidence and qualification

Lifecycle order is unknown, identified, implemented, offline_validated, hardware_detected, physically_functional and physically_qualified. Each forward step requires a passing record named capability.target. Detection and both physical steps also require the production verifier. A limited result cannot qualify. Failure evidence can move to degraded, blocked, unsupported or regressed. Restart review at identified. A consumer must persist trusted state and revalidate the evidence chain on dependency changes. CAMERA illustrates independent feature states. qualified_graph consumes already verified states and cannot authenticate arbitrary claims.

Use examples/evidence.json for the field layout. Include timezone, artifact reference and limitations. The binding contains board, board_revision, firmware, kernel, provider_version, build and dependencies. Derive these from independent trusted measurements. The last two are SHA-256 hex strings. Changing any binding invalidates the record. The production verifier must authenticate canonical JSON, test authority, artifacts and freshness using external trust anchors. It must reject test issuers. The CLI has no trust root and counts zero physical passes, including for self-labeled physical rows.

## Architecture decisions

- ADR 01. Preserve a small C selector and the independent agent so an unavailable Doctor cannot prevent normal boot.
- ADR 02. Use declarative family suggestions with explicit board allowlists. This limits the effect of changes to sibling boards.
- ADR 03. Serialize short policy operations and keep transport outside the broker. Producer adapters must handle real teardown asynchronously.
- ADR 04. Separate imported hints, host replay and authenticated measurements. Unknown data can reduce reuse estimates without granting access.
