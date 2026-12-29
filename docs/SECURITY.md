# Security review · offline scope

| Threat | Control in the tree | Outstanding responsibility |
|---|---|---|
| Malformed profiles or dependency confusion | Duplicate rejection, strict fields, bounded JSON, ID and reference checks, graph validation | Protect checkout ownership and review every new declaration |
| Traversal, symlink substitution and command injection | Descriptor-relative no-follow import, no parent segments, regular files only, fixed executable and route choices, no shell interpolation of diagnostics | Use a trusted, read-only installation. Build scripts, source roots and system sysfs must be trusted. No hostile writable mount or hardlink protection is promised |
| Provider impersonation or false observations | Synthetic-only broker, scoped peer adapter, denied sensitive operations, heartbeat expiration | Authenticate services and OS credentials externally. Never expose grant, update or observe to a client |
| Forged evidence | Legacy rows no longer reduce missing tests. v2 transitions bind revisions and require a production verifier for physical states | No production CA, trusted timestamp, attestation database or key rotation ships |
| Stale or contested ownership | Serialized acquisitions, expiry, generation checks, bounded event history and 64 leases | Stop producers, drain transports and enforce client quotas outside the model |
| Firmware substitution and rollback | ABI mismatch rejection, verified image callback and atomic trial contract | Verify actual images, protected monotonic state and boot epochs on each platform |
| Metadata corruption and loss of recovery | OEM priority, invalid-state fallback, watchdog contract and failure graph | Test power loss, safe exit and platform-specific fault survival |
| Denial of service or disclosure | Console limits 8192 bytes and 128 commands, bounded counts, strict reply grammar, no shell or repair verb | Supervisor must enforce timeouts and authorize physical access. Sanitize offline inventory before sharing reports |

The JSON reader caps input at 256 KiB, 512 entries per collection, 20 nesting levels and 4096 bytes per string. General file imports are operator-selected. The live inventory command reads current host sysfs. It is separate from offline fixture replay. The source package uses an explicit allowlist. SHA-256 manifests detect changes but cannot establish author identity. The optional OpenSSL fixture signs only a review snapshot with a disposable test identity.

Review findings included a self-asserted legacy pass that could previously shorten the checklist, stale hotplug observations, weak diagnostic response validation and possible concurrent acquisition races. Regression tests exercise the replacements. The C lab init intentionally retains console descriptors 0 through 2 for PID 1 and children. GCC reports an FD lifetime warning for dup2. No repeated allocation occurs inside the child restart loop. The warning remains visible. This review is not security certification.

## Isolated bus and deployment boundary

Hardware1 is an opt-in synthetic session example. Every peer on a normal
session bus can request synthetic orientation. The tests launch fresh daemons
at private socket addresses. A caller must bind Revoked to the current unique
service owner and discard old handles after an owner change.

The reviewed template in packaging/org.nuxel.Hardware1.conf reserves ownership
for the nuclear service account and permits the three XML methods only to
nuclear-motion at the fixed path. Default rules deny service calls, ownership
and interface signals. Tests load these rules on private daemons, substituting
the test user's identity and toggling the group rule. This checks method policy
on one UID. It cannot certify OS group provisioning, activation or isolation
between real accounts. No system activation file ships. Do not install the
session demo as a privileged service. Before deployment qualify the dedicated
unprivileged identity, root-owned non-writable policy and executable, group
membership, service manager confinement, interactions with other bus rules,
signal recipients, quotas and provider provenance. Never expose a grant setter.

## v0.2.7 evidence boundaries

Run certification from a clean checkout. The verifier checks the declared input set, executable bits, content hashes, revision, completed gates, logs and ZIP. Keep generated output in out/ and dist/. Release jobs have read-only access during compilation and testing. A separate main-only publish job checks the validated artifacts before creating a tag. Use the trusted GitHub run as the provenance anchor. Local hashes alone cannot authenticate a report supplied by another party. See [Doctor storage assumptions](RECOVERY.md).
