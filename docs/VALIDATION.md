# Validation and review

The host suite exercises all three broker plans, C1 through C4 selection, eight location cases, upstream stage gating, thermal and permission changes, exclusive use, shared sensor clients, malformed manifests, two mountings, wake and lock, IIO fixtures, selector routes and read-only console framing. Doctor separately exercises 294,912 selector combinations and targeted timing and trial cases.

For a reproducible local review, save the output of `python3 -m nuclear resolve lab/alpha` and have the reviewer sign the exact bytes with a separate approved OpenSSL signing workflow. Verify a detached SHA-256 digest signature using `sh tools/verify-review.sh lab/alpha reviewer-public.pem snapshot.sig`. Obtain the public key from a trusted source. The review test uses an ephemeral local identity. These signatures cover a source snapshot only. Protect the verification tool independently in a release pipeline.

The release gate always exits 4 in this version. It screens evidence against the selected board and build, shows missing items, and cannot authorize deployment. A JSON array supplied through --evidence may contain records such as this synthetic example:

```json
[
  {
    "board": "lab/alpha", "build": "example-only", "capability": "restore",
    "mode": "required", "result": "untested", "kind": "synthetic",
    "suite": "recovery-1", "timestamp": null, "evidence": null, "subset": ""
  }
]
```

Use pass, partial, fail, blocked, untested or not_applicable. Name the subset for a partial. All legacy rows remain untrusted. See the v0.2 evidence rules in FOUNDATION.md. The gate can also screen structured v2 rows and has no production verifier.

| Target | Minimum physical work still required |
|---|---|
| Bring-up | Three cold boots, failed trial, permitted restore, intact storage and user data |
| Handheld | Input, display, connectivity, ten suspend cycles, eight-hour idle trace, charging, thermals, privacy and verified updates |
| Phone | Inbound and outbound voice, two-way audio, SMS, data, expected bearer and wake |
| Additional claims | Camera scene detail and color per lens, fresh GNSS with uncertainty, USB removal, power budgets, biometric rejection and revocation tests |

Keep emergency calling separate and unverified outside approved carrier or lab procedures. Ordinary tests must never dial emergency services.

Track elapsed port hours by discovery, kernel, profile, service, recovery and testing. Record changed lines separately for app, provider and driver work. Count missing critical operations, unresolved regressions and time to retest dependent profiles after a shared change. Keep raw logs, firmware, secrets and personal identifiers outside the repository.

For v0.2.6 run `scripts/certify-native.sh --full` from the extracted release.
Keep per-run logs outside SOURCES. See [Crystalliza gates](PATCH-026.md) for mode
semantics, prior evidence and limits. The per-board release denial remains in
effect independently of generic host certification.
