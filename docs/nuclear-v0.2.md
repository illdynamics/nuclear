# ☢️ NUCLEAR v0.2 — OPERATION FOUNDATIONAGEDDON

## CSI WoNQ Division — 2027 Device Compatibility Engineering

**MISSION TYPE:** Offline architecture hardening, implementation, integration and certification.

**EXECUTION MODE:** ACTION ONLY.

**PRIMARY OBJECTIVE:** Transform the existing NUCLEAR v0.1 implementation into an exceptionally robust, extensible, secure, testable and maintainable NUCLEAR v0.2 foundation, ready for systematic multi-device hardware enablement throughout 2027.

NUCLEAR stands for:

**Nuxel Unified Compatibility Layer for Extensible Adaptive Reuse.**

Native Linux. One shared userspace per supported architecture. Zero Android userspace dependencies. Secured by Penguins.

---

## 00 — AUTHORITATIVE INPUTS

Inspect all supplied materials:

- NUCLEAR v0.1 source archive.
- NUCLEAR Technical Design.
- NUCLEAR Architecture Plan.
- NUCLEAR branding assets.
- Nuxel Doctor v0.1 design.
- Nuxel Doctor v0.2 design.
- Nuxel Doctor v0.2 source archive.
- Nuxel Doctor visual concepts.

Treat the existing implementation as the starting point.

Do not unnecessarily rewrite working components. Preserve existing behavior and tests unless a demonstrated defect requires a change.

Establish a baseline by building and testing the original implementation before modifying anything.

Record baseline results and compare them against the final implementation.

---

## 01 — ABSOLUTE ARCHITECTURAL REQUIREMENTS

NUCLEAR must remain:

- Native Linux.
- Independent of Android userspace, Bionic, Halium and libhybris.
- Architecture-neutral wherever technically possible.
- Mainline-first, with isolated legacy Linux adapters.
- Compatible with multiple kernel generations.
- Independent of any single manufacturer or SoC family.
- Modular, deterministic and evidence-driven.
- Secure by default.
- Fail-closed when identity, permissions or hardware compatibility cannot be established.

Do not invent a universal kernel ABI.

Do not assume proprietary firmware can be replaced merely through abstraction.

Do not introduce a mandatory centralized media processing bottleneck.

Do not make normal Nuxel boot depend on the availability of Nuxel Doctor.

Do not weaken platform security to achieve compatibility.

---

## 02 — OFFICIAL 2027 DEVICE ROSTER

Update all relevant documentation, schemas, research profiles, roadmaps and compatibility matrices.

### Primary devices

1. Samsung Galaxy S10+ — beyond2lte — Exynos 9820.
2. Samsung Galaxy S10 — beyond1lte — Exynos 9820.
3. Motorola Moto G7 Power — ocean — Snapdragon 632.
4. Apple iPhone X — Apple A11 Bionic.
5. Google Pixel 10 Pro XL — mustang — Tensor G5.

### Strategic expansion devices

6. OnePlus 6 — enchilada — Snapdragon 845.
7. POCO F1 — beryllium — Snapdragon 845.
8. Fairphone 3 — fp3 — Snapdragon 632.
9. OnePlus 6T — fajita — Snapdragon 845.

Verify identifiers and distinguish regional, hardware and firmware variants.

Do not mark any device as supported merely because a research profile exists.

Apple A11 and Tensor G5 must remain independent experimental tracks until their prerequisites are demonstrated.

The iPhone X must not be forced into Android-specific boot, firmware, partition or recovery abstractions.

---

## 03 — UNIVERSAL HARDWARE PROFILE SYSTEM

Harden the existing board, SoC and component profile architecture.

Implement explicit separation between:

- Architecture.
- SoC family.
- SoC revision.
- Manufacturer.
- Board.
- Board revision.
- Regional variant.
- Fitted component.
- Firmware revision.
- Kernel compatibility.
- Calibration.
- Boot architecture.
- Recovery architecture.
- Runtime observations.
- Physical qualification evidence.

Support deterministic profile composition.

Define explicit inheritance, override and conflict-resolution rules.

Reject ambiguous hardware identities, duplicate identifiers, incompatible overrides and unsupported schema versions.

Do not silently inherit physical qualification from a related device.

Separate immutable hardware facts from mutable runtime observations.

Implement schema versioning and migration tests.

Maintain provenance for every hardware fact.

Unknown information must remain unknown.

---

## 04 — COMPONENT REUSE ENGINE

Strengthen the R1/R2/R3 reuse architecture:

- R1: Reusable component implementation.
- R2: Reusable SoC-family integration.
- R3: Device-specific configuration and wiring.

Create a reusable component registry and dependency graph.

Each component should declare:

- Stable identifier.
- Supported hardware revisions.
- Supported firmware interfaces.
- Required kernel interfaces.
- Required dependencies.
- Optional dependencies.
- Known incompatibilities.
- Provider capabilities.
- Qualification evidence.
- Maintainer and provenance.
- Licensing and redistribution constraints.

Support component matching across different manufacturers and SoC families.

Matching a component name alone must never establish compatibility.

Implement compatibility predicates covering revision, transport, firmware, electrical integration and required interfaces.

Implement cycle detection, dependency conflict detection and deterministic resolution.

Generate a reuse report for each device showing what can be reused, what needs adaptation and what requires entirely new development.

---

## 05 — HARDWARE INVENTORY AND PORTING ASSISTANT

Implement a safe, read-only inventory framework capable of consuming available evidence from:

- Device Tree.
- ACPI where applicable.
- Linux sysfs.
- Kernel configuration.
- Kernel module metadata.
- USB identifiers.
- PCI identifiers where applicable.
- I2C and SPI descriptions.
- ALSA topology.
- V4L2 media topology.
- DRM/KMS information.
- IIO devices.
- Existing device manifests.
- Offline firmware and kernel metadata.

Support offline inventory fixtures without requiring a connected phone.

Do not actively probe unknown buses or write hardware registers.

Implement a porting assistant that produces:

1. Candidate board profile.
2. Matched reusable components.
3. Candidate SoC-family integrations.
4. Unresolved hardware.
5. Missing kernel interfaces.
6. Firmware requirements.
7. Recovery prerequisites.
8. Required physical qualification tests.
9. Estimated categories of new engineering work.
10. Explicit evidence and uncertainty for every conclusion.

Generated profiles must remain drafts until reviewed and qualified.

---

## 06 — E/C/R CAPABILITY MODEL HARDENING

Preserve and strengthen the independent classification axes.

Enablement:

- E1: Mainline.
- E2: Partial support.
- E3: Legacy or proprietary dependency.

Capability:

- C1: Native.
- C2: Repurposed.
- C3: Software.
- C4: External.

Reuse:

- R1: Component.
- R2: SoC family.
- R3: Board.

Never conflate these classifications with physical functionality.

Introduce separate capability lifecycle states, including:

- Unknown.
- Identified.
- Implemented.
- Offline validated.
- Hardware detected.
- Physically functional.
- Physically qualified.
- Degraded.
- Blocked.
- Unsupported.
- Regressed.

Define permitted transitions and required evidence.

Represent compound capabilities as dependency graphs.

For example, camera preview, autofocus, stabilization, recording, hardware ISP and application integration must be independently representable.

A successful preview must not automatically imply a fully qualified camera.

---

## 07 — PROVIDER CONTRACTS AND ADAPTIVE RESOLUTION

Implement versioned provider contracts with explicit:

- Required inputs.
- Output semantics.
- Supported operations.
- Resource requirements.
- Security requirements.
- Privacy requirements.
- Power constraints.
- Performance constraints.
- Health and readiness states.
- Failure semantics.
- Cancellation behavior.
- Compatibility requirements.

Implement deterministic provider selection.

Apply security, privacy, hardware compatibility and mandatory capability requirements before preferences or performance scoring.

Never silently substitute a weaker capability when the application requires stronger guarantees.

Examples:

- Network location must not masquerade as satellite GNSS.
- Software image processing must not masquerade as hardware ISP.
- Alternative biometric methods must not masquerade as fingerprint authentication.
- Speaker playback must not masquerade as earpiece functionality.
- A virtual sensor must not claim to be a physically measured sensor.

Support bounded retries, failure quarantine, cooldown and recovery.

Prevent provider-selection oscillation.

Add safe lifecycle handling for hotplug, service restarts and provider disappearance.

Do not implement speculative adaptive complexity without a demonstrated use case.

---

## 08 — RESOURCE OWNERSHIP AND CONCURRENCY

Harden the existing resource lease system.

Implement and test:

- Exclusive resource ownership.
- Explicitly permitted shared ownership.
- Lease expiry.
- Lease revocation.
- Generation-based stale lease rejection.
- Client disappearance.
- Provider disappearance.
- Cancellation.
- Atomic acquisition of multiple resources.
- Deadlock prevention.
- Concurrent acquisition.
- Bounded cleanup.
- Resource dependency tracking.

Ensure stopping one feature cannot accidentally reset hardware still required by another feature.

Distinguish logical lease revocation from confirmed physical stream termination.

Never claim physical termination when only an in-memory policy decision has occurred.

Design adapter contracts for actual camera, sensor, audio, GNSS and modem ownership.

---

## 09 — PERFORMANCE AND ZERO-COPY ARCHITECTURE

Preserve standard Linux fast paths.

NUCLEAR should manage capability selection and resource ownership, not unnecessarily process every byte of application data.

Define interfaces for:

- DMA-BUF.
- memfd.
- Shared memory.
- PipeWire streams.
- V4L2 buffers.
- DRM/KMS.
- GPU-backed processing.
- Explicit buffer ownership and lifetime.
- Synchronization fences where supported.

Avoid routing raw camera frames, PCM audio, video streams or high-rate sensor data through a central D-Bus broker.

Define capability negotiation for zero-copy and copy-based fallback paths.

Never assume DMA-BUF compatibility between unrelated drivers.

Implement offline tests for buffer metadata validation, ownership, lifecycle and fallback policy.

Do not claim measured GPU or media performance without physical measurements.

---

## 10 — LEGACY AND MAINLINE KERNEL COEXISTENCE

Preserve support for the Samsung Linux 4.14 foundation while preparing for Linux 6.x and later kernels.

Implement explicit kernel compatibility records.

Keep legacy adapters isolated behind stable userspace contracts.

Represent kernel features through verified capabilities rather than version-number assumptions alone.

Define adapter removal criteria.

Support multiple kernel builds, DTBs, module sets and firmware bundles without duplicating the entire Nuxel userspace.

Ensure kernel modules are matched to the actual kernel ABI.

Provide offline contract tests for both legacy-style and mainline-style provider fixtures.

Do not attempt to upgrade the live Samsung kernel during this mission.

---

## 11 — NUXEL DOCTOR INTEGRATION HARDENING

Preserve the actual integrated Nuxel Doctor v0.2 implementation.

Do not replace it with a mock.

Audit the NUCLEAR-to-Doctor integration boundary.

Strengthen:

- Recovery capability declarations.
- Boot-path independence records.
- Board-specific entry mechanisms.
- OEM recovery priority.
- Optional double Volume Up gesture.
- Keyless alternatives.
- Verified recovery selection.
- Bounded boot attempts.
- A/B recovery policy.
- Authenticated metadata adapter contracts.
- Rollback policy.
- Failure isolation.
- Read-only diagnostics.
- Diagnostic protocol validation.
- USB capability state reporting.
- Watchdog adapter contracts.
- Recovery exit handling.

Represent multiple recovery architectures without assuming all devices use Android boot images or Samsung Download Mode.

The Doctor gesture is optional and available only at a compatible, authorized boot selector.

Implement a recovery dependency graph identifying which failures each proposed Doctor deployment can survive.

Explicitly distinguish:

- Independent of normal userspace.
- Independent of normal OS kernel.
- Independent of ordinary recovery.
- Independent of shared boot components.
- Independent of partition metadata.
- Dependent on vendor boot firmware.
- Dependent on physical storage and hardware.

Never promise independence without evidence.

Keep repair operations locked.

Do not implement arbitrary partition writes, bootloader modifications, unrestricted shells or destructive repair commands.

Preserve the standalone Doctor core as a reusable subsystem.

---

## 12 — DOCTOR GRAPHICAL INTERFACE FOUNDATION

Use the supplied Doctor v0.2 artwork as the visual target.

Implement a lightweight, hardware-neutral UI model and renderer interface.

Support:

- System overview.
- Hardware checks.
- USB diagnostics.
- Repair locked.
- Exit options.
- Dynamic capability-driven menu entries.
- Explicit unknown and unavailable states.
- Read-only indicators.
- Text fallback.
- Resolution-independent layout.
- Keyboard and button navigation.
- Accessible focus indication.
- Optional mascot rendering.

Separate static artwork from live diagnostic information.

Provide a host-side preview using simulated data that is unmistakably labeled as simulated.

Do not require GTK, Wayland or the normal Nuxel desktop to render the emergency interface.

Do not claim actual framebuffer or DRM hardware integration unless demonstrated.

---

## 13 — SECURITY HARDENING

Perform a structured threat-model review.

Consider:

- Malformed profiles.
- Untrusted manifests.
- Provider impersonation.
- Forged capability observations.
- Forged qualification evidence.
- Unauthorized resource acquisition.
- Stale leases.
- Path traversal.
- Symlink attacks.
- Command injection.
- Unsafe subprocess execution.
- Dependency confusion.
- Firmware substitution.
- Rollback attacks.
- Metadata corruption.
- Denial of service.
- Diagnostic information leakage.

Separate trusted configuration, untrusted inventory and runtime observations.

Define cryptographic verification boundaries.

Where production trust infrastructure is unavailable, implement explicit verifier interfaces and test fixtures rather than fake production security.

Synthetic signatures or test keys must be clearly identified and prohibited in production qualification.

Ensure permissions are tied to authenticated caller identity in production adapter contracts.

Do not treat user-supplied identity strings as authenticated identities.

Apply bounded parsing, input validation, least privilege and safe error handling.

---

## 14 — EVIDENCE AND QUALIFICATION FRAMEWORK

Every capability claim must be traceable to evidence.

Implement structured evidence records containing:

- Device identity.
- Board revision.
- Firmware revision.
- Kernel build.
- Provider version.
- Build digest.
- Test identifier.
- Test environment.
- Timestamp.
- Observed result.
- Relevant limitations.
- Artifact reference.

Separate synthetic, host-side, replay and physical evidence.

Never allow synthetic evidence to satisfy physical qualification gates.

Implement evidence invalidation when relevant dependencies change.

Define qualification levels for individual features and complete devices.

A device must not be marked production-ready merely because it boots.

Critical daily-driver features require separate qualification, including emergency calling where applicable, telephony reliability, charging, thermal safety and recovery.

---

## 15 — CROSS-DEVICE REGRESSION PREVENTION

Implement a comprehensive offline regression matrix covering:

- All nine research device profiles.
- Multiple synthetic boards.
- Legacy and mainline kernel contracts.
- Multiple CPU architecture assumptions.
- Different boot architectures.
- Missing hardware.
- Incompatible firmware.
- Ambiguous identity.
- Provider failure.
- Resource conflicts.
- Permission denial.
- Hotplug.
- Invalid evidence.
- Recovery selection failure.

Add deterministic replay fixtures.

Add negative tests and property-based tests where useful.

Add fuzz testing for parsers and protocol boundaries where supported by available tools.

Run sanitizers against the C recovery implementation where available.

Verify existing Doctor selector tests remain intact.

Test profile composition and provider selection across device families.

Ensure a change benefiting one board cannot silently change unrelated board behavior.

---

## 16 — AUTOMATED PORTING WORKFLOW

Provide a repeatable workflow for onboarding future devices:

1. Create research profile.
2. Import offline inventory.
3. Resolve hardware identity.
4. Match existing components.
5. Match SoC-family integrations.
6. Identify missing dependencies.
7. Generate candidate provider configuration.
8. Generate recovery feasibility report.
9. Generate required implementation tasks.
10. Generate physical qualification checklist.
11. Execute offline validation.
12. Produce compatibility and reuse report.

Create a documented CLI or equivalent automation interface for these operations.

Avoid requiring manual modifications throughout unrelated parts of the source tree for each new phone.

The ideal future port should require a new board package plus only genuinely missing component and family implementations.

---

## 17 — MEASURABLE REUSE METRICS

Implement reporting for:

- Shared components.
- Shared SoC integrations.
- Shared providers.
- Board-specific overrides.
- Newly required components.
- Unresolved dependencies.
- Changed lines by architectural layer.
- Qualification coverage.
- Regression coverage.
- Recorded engineering hours where available.

Distinguish estimated reuse from demonstrated reuse.

Create comparative reports for:

- Galaxy S10+ versus Galaxy S10.
- Moto G7 Power versus Fairphone 3.
- OnePlus 6 versus OnePlus 6T.
- OnePlus 6 versus POCO F1.
- Exynos versus Snapdragon.
- Existing platforms versus Apple A11.
- Existing platforms versus Tensor G5.

Do not invent percentages where source data is insufficient.

The purpose is to demonstrate whether adding devices actually reduces duplicated engineering.

---

## 18 — BUILD, PACKAGING AND MAINTAINABILITY

Harden the build system.

Provide:

- Clear build prerequisites.
- Deterministic generated artifacts.
- Dependency version constraints.
- Explicit optional dependencies.
- Clean build targets.
- Test targets.
- Static analysis targets where available.
- Source packaging.
- Artifact checksums.
- Version information.
- Dependency inventory or SBOM where practical.
- Licensing records.
- Reproducibility checks.

Avoid unnecessary heavyweight frameworks.

Keep the portable recovery selector freestanding.

Keep host development straightforward on Linux and document other host limitations.

Version public contracts separately from internal implementation details.

Do not break existing interfaces without migration documentation.

---

## 19 — DOCUMENTATION AND BRANDING

Update documentation to NUCLEAR v0.2.

Produce:

- Updated technical design.
- Updated architecture overview.
- Developer guide.
- Device onboarding guide.
- Provider development guide.
- Component reuse guide.
- Security model.
- Doctor integration guide.
- Evidence and qualification guide.
- Testing guide.
- 2027 device roadmap.
- Migration guide from v0.1.
- Known limitations.
- CHANGELOG.

Preserve the NUCLEAR and Nuxel Doctor visual identity.

Provide simplified branding assets only where practical and useful.

Documentation must accurately describe implemented functionality, proposed interfaces and remaining work.

Do not present architectural illustrations as screenshots of functioning hardware.

---

## 20 — STRICT OFFLINE AND ANTI-SCOPE-CREEP RULES

This is a foundation-hardening mission.

- NO flashing.
- NO connected-phone modifications.
- NO phone reboots.
- NO TWRP operations.
- NO Download Mode operations.
- NO partition writes.
- NO bootloader changes.
- NO live kernel modifications.
- NO VM creation or VM boot.
- NO unnecessary internet research.
- NO MacBook beeps or audible notifications.
- NO unrelated Nuxel feature development.
- NO destructive Git operations.
- NO fabricated hardware results.
- NO fabricated test results.
- NO unnecessary rewrites.
- NO endless architecture discussion.
- NO stopping after producing only a plan.

Use supplied materials, existing source, local tooling, host-native tests and offline fixtures.

If a required dependency is unavailable, document the blocker and continue with independent work.

Do not install or download large toolchains without authorization.

Do not access or modify unrelated repositories.

---

## 21 — EXECUTION AND CONTEXT MANAGEMENT

Work in bounded implementation phases.

Maintain:

- NUCLEAR-V02-IMPLEMENTATION-PLAN.md
- NUCLEAR-V02-RUN-LEDGER.md
- NUCLEAR-V02-CURRENT-STATE.md

Update these after each meaningful phase.

Record completed work, exact test results, unresolved blockers and the next executable task.

Avoid repeatedly reading entire large documents when targeted inspection is sufficient.

Avoid dumping enormous logs into the model context.

Use concise test summaries with full logs saved to files.

If interrupted, the next agent must be able to resume without repeating completed work.

Prioritize actual implementation and verification over commentary.

---

## 22 — SHERLONQ WOLMES CERTIFICATION

Before declaring completion:

1. Review the complete diff.
2. Inspect every changed security-sensitive boundary.
3. Rebuild from a clean source tree.
4. Execute the complete regression suite.
5. Re-run all original v0.1 tests.
6. Re-run all original Doctor tests.
7. Execute new v0.2 tests.
8. Verify all nine research profiles.
9. Verify synthetic profiles remain non-production.
10. Verify unknown hardware fails safely.
11. Verify no unauthorized repair functionality exists.
12. Verify deterministic provider selection.
13. Verify resource cleanup and revocation semantics.
14. Verify qualification evidence cannot be forged through ordinary untrusted inputs.
15. Verify documentation matches actual implementation.
16. Verify packaging and checksums.
17. Verify the zero Android userspace dependency requirement.

Fix discovered defects and repeat affected tests.

Do not equate passing tests with comprehensive security certification.

---

## 23 — FINAL DELIVERABLES

Return:

- Complete updated NUCLEAR v0.2 source tree.
- NUCLEAR-v0.2.zip.
- SHA-256 checksum.
- Updated documentation.
- Updated device profiles.
- Updated integrated Doctor implementation.
- Offline test fixtures.
- Complete test summary.
- Security review findings.
- Architecture decision records.
- Reuse comparison reports.
- Remaining physical qualification checklist.
- Migration guide.
- CHANGELOG.
- Final implementation ledger.

If operating inside an authorized Git worktree, commit completed changes locally with meaningful commit messages.

Do not push or merge unless separately authorized.

---

## 24 — FINAL BAM-O-METER

Report independently:

- Architecture completeness.
- Portable core completeness.
- Component reuse infrastructure.
- SoC-family reuse infrastructure.
- Board profile infrastructure.
- Provider contracts.
- Adaptive resolution.
- Resource ownership.
- Performance architecture.
- Doctor integration.
- Security hardening.
- Offline regression coverage.
- Porting automation.
- Documentation.
- Physical qualification.
- Production readiness.

For every score, provide supporting evidence and remaining gaps.

Do not inflate scores.

100% offline completion means every applicable offline acceptance criterion has been satisfied.

It does NOT mean 100% physical functionality, production readiness or universal phone compatibility.

If an acceptance criterion remains unmet, report the actual percentage and precise blocker.

## MISSION SUCCESS

NUCLEAR v0.2 must make the next device easier to support without making the existing devices less reliable.

Every future device should contribute reusable knowledge, implementations, tests and evidence to the ecosystem.

Build the foundation once.

Reuse intelligently.

Qualify independently.

Never fabricate.

**NUCLEAR v0.2 — FOUNDATIONAGEDDON.**

**2027 DEVICE COMPATIBILITY PWNAGE INITIATED.**

**SECURED BY PENGUINS.**

BEGIN EXECUTION.

