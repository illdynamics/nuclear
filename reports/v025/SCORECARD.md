# NUCLEAR v0.2.5 · solidness scorecard (this host)

> v0.2.6 review note. Historical v0.2.5 evidence only. The old runner counted command errors as detections and did not verify controls. The 55/2 classification supersedes the earlier 57 killed wording. See the [reconciliation](../v026/REVIEW.md).


Scores are scope-limited; every 100 names its acceptance scope.

## NUCLEAR core
- Architecture 95 · Core code quality 92 · Hardware abstraction 70 (no physical)
- Provider architecture 90 · Resource broker 92 · Dependency resolution 88
- Device profiles 75 · Kernel ABI compatibility 60 (no target) · Platform independence 85 · Public API stability 95

## D-Bus
- Private communication 95 · Service registration 95 · Caller identity 95
- Ownership isolation 95 · Authorization 95 · Concurrent handling 88 (64+stress)
- Resource accounting 95 · Expiration 95 · Disconnect handling 95
- Provider lifecycle 88 · Fault recovery 85 · Shutdown 90
- Endurance 70 (10/10 here; 500/1000 pending) · Test harness correctness 90

## Security
- Input validation 92 · Parser robustness 92 · Filesystem safety 92
- Ownership enforcement 95 · Fail-closed policy 92 · Trust boundaries 90
- Error handling 90 · Mutation detection 100 (scope: 57 targeted mutations)
- Resource invariants 95 (10,000-op model)

## Engineering infrastructure
- Native builds 95 · ARM64 builds 80 (core PASS, static Linux pending)
- Sanitizers 90 (ASan+UBSan PASS, LSan pending) · Static analysis 85
- Fuzz testing 90 (10,000) · Reproducibility 60 (Linux gate pending)
- Performance verification 70 (bounded) · Certification automation 85
- Certification self-testing 90 · Source inventory 92
- Release packaging 88 · Documentation 88

## NUXEL Doctor
- Recovery architecture 92 · Selector logic 95 · Recovery-state integrity 90
- Interruption tolerance 88 · A/B policy 90 · Rollback policy 90
- Diagnostic agent 85 · Diagnostic protocol 88 · Diagnostic privacy 90
- Emergency gesture logic 85 · Generic transport architecture 80
- Recovery supervision 80 · ARM64 recovery builds 75 · Recovery ramdisk 80
- Generic recovery safety 90 · Device adapter readiness 60 · Physical qualification 0

## Integration readiness
- Component intake 80 · Synthetic providers 90 · Hardware inventory 75
- Samsung offline planning 70 · Samsung adapter development readiness 60
