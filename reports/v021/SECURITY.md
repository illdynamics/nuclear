# Patch security review

- Caller scope and lifecycle findings are described in DBUS.md. A private bus cannot stand in for production system authorization. No new public method, privileged grant or provider control was added.
- Decoders reuse bounded descriptor-relative input and reject invalid encoding, duplicate fields and unexpected structures. Incoming metadata is advisory. Digests identify content only. Sanitize files before import because reports retain source strings. Treat source checkouts and recorded directory fixtures as trusted local directories.
- Archive checks reject unsafe paths, common credential and build files, duplicate names and unexpected ZIP members. An explicit source list still requires human review. Keep private data outside the checkout.
- Untrusted evidence remains unable to qualify physical features. Cross-generation cancellation, malformed diagnostics, stale build data, conflicting ownership and excessive JSON sizes have regression coverage. C selector and repair behavior are unchanged.
- GCC identifies the existing lab PID 1 console descriptor lifetime. Standard streams intentionally survive the child restart loop. The warning remains visible. Default LeakSanitizer cannot trace in this environment. No claim of leak freedom or external security certification is made.
