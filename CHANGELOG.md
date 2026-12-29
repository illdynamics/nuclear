# NUCLEAR v0.2.2 · unqualified source prerelease

- Reject unexpected separators in recorded USB, config and module files. Protect escaped JSON identifiers and preserve valid Device Tree delimiters.
- Bind revocation observations to the service owner in the private-bus harness. Check expiry, disconnect recovery, impersonation, name changes and bounded cleanup. No change to public XML.
- Isolate instrumented builds. Check target archive members and the actual embedded diagnostic binaries. Verify ZIP sums and CLI use from a checkout path containing spaces.
- Add a synthetic component and board with an end-to-end intake rehearsal. No physical qualification, phone operations or Samsung code import.
- See [v0.2.2 verification](reports/v022/RESULTS.md) for missing live and target gates.

# NUCLEAR v0.2.1 · 2026-12-29

- Corrected expiry notification and grant cleanup during client requests. Foreign and stale D-Bus releases now return Refused. The public XML and internal idempotent release API are unchanged.
- Added real private-bus trials, cross-build inspection targets, recorded decoders, CLI regressions and independent archive and ramdisk comparisons.
- Added the [contributor guide](docs/PATCH-021.md) and Samsung readiness checklist. Doctor stays at 0.2. This is an offline source build with open validation gates.

# NUCLEAR v0.2 · 2026-12-29

Added a ninth research board, normalized inventory imports, dependency-aware matching, per-board reports, kernel fixtures, versioned evidence, constrained selection, session isolation, concurrency tests, buffer ownership and the optional verified Doctor adapter. Added a simulated responsive preview. Original host demos and Doctor routes remain.

## Migrate v0.1

1. Keep the original checkout and deployment evidence separate. Move to the complete v0.2 package so versioned family and component declarations travel together.
2. Run `python3 -m nuclear migrate old.json > candidate.json` on a v1 board. Use a new destination. Inspect unknown fields, provenance, track and fitted list. For a custom family add defaults, architectures and provenance to a nuclear.family/v2 declaration. For custom components follow hardware/components/accel.json and leave unproven match lists empty.
3. Add the board under its exact vendor/name. Include all reviewed paths in SOURCES. Provider v1 remains valid. Existing Request positional arguments are preserved. For new uses enforce generation on access and cancellation.
4. Use the actual physical path for opt-in IIO reads. The hardened reader rejects symlinks. Hotplug requires fresh heartbeats. Old review signatures and build digests do not apply. Legacy evidence remains readable but cannot remove blockers.
5. Rebuild and run make check, make reports and make reproducible. Compare siblings independently. Use docs/FOUNDATION.md for the trusted adapter changes and docs/ROADMAP.md for outstanding work.
