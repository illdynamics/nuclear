# From board description to service request

The NUCLEAR architecture plan and December 2026 technical design are the design inputs. This implementation uses JSON for a dependency-free first build. Treat the reviewed local checkout as trusted source. Never load these records as untrusted app requests.

## Package boundaries

| Area | Responsibility |
|---|---|
| `hardware/components/` | R1 component compatible and candidate driver |
| `hardware/families/` | R2 investigation leads for shared controllers and packages |
| `devices/<vendor>/` | R3 exact-board facts, unverified leads and allowed provider IDs |
| `hardware/providers/` | Reusable declarations for versioned operations and stage edges |
| `nuclear/profiles.py` | Resolve references, validate graph, produce content-bound review snapshot |
| `nuclear/broker.py` | Serialized selection and lease lifecycle |
| `examples/live.json` | Synthetic observations, independently replaceable from profiles |
| `nuclear/orientation.py` | Sensor contract and display orientation decision |
| `nuclear/bus.py` | Optional control-plane example |
| `doctor/` | Freestanding C policy and separate Linux diagnostics |

The Nuxel shell, native apps and PWAs should consume portal-authorized capabilities. They never supply their own identity, open hardware nodes through this interface or load provider manifests. The compatibility layer belongs inside the hardware service. Keep the compositor and applications free of model checks. Linux distributions and kernels are built separately.

## Classify each stage

E1 describes a mainline candidate, E2 bounded integration work and E3 a legacy or proprietary dependency. C1 is the onboard path, C2 an alternate use, C3 computation and C4 an external peripheral. R1, R2 and R3 identify ownership. These labels are proposals for the example paths. None is test evidence. A missing physical fact stays unresolved. E values need board-specific review before a real build.

The illustrative rear camera path links a RAW capture stage to software processing through an exact format token that includes dimensions, clock and buffer type. Both stages need valid observations, grants and resources. Processing additionally needs tuning, CPU or GPU, and thermal clearance. When that fails, an auxiliary view remains ineligible for a rear-only request. The code selects contracts and never creates camera frames.

Other examples cover internal, network and USB location, motion estimation, local inference, audio processing and video decoding. No credential, payment, fingerprint, radio or emergency-call provider can be selected. A motion estimate is distinct from a measured body rate. Voice and speaker routing require separate consent. No synthetic measurements are performance claims.

## Policy and lifecycle

A trusted service sets immutable grants and each request narrows the source set. Treat operation, purpose, duration and quality as caller constraints. Map quality and energy to measured, comparable units within that operation before production use. Synthetic quality uses 0–100 and lower energy is preferred. The order is explicit preference, energy, priority and stable name. Ten seconds is the lab heartbeat expiry. A restart invalidates observations and adds a two-second cooldown. Missing data denies use.

```python
from nuclear.broker import fixture, Grant, Request

b = fixture('lab/beta', mode='adaptive')
b.grant('portal:1', Grant(frozenset({'location','gnss','internet'}),
                          frozenset({'gnss','network'})))
req = Request('location', ('gnss','network'), 'navigation', minimum=70)
lease = b.acquire('portal:1', req)
assert b.access('portal:1', lease.handle) == 'gnss'
b.update(gnss=False)
assert lease.handle not in b.leases
assert b.acquire('portal:1', req).provider == 'network'
b.grant('portal:1', None)
```

Run changes on one event loop, call tick periodically and check access at each delivery. Release is idempotent and owner-scoped. The motion hub can retain independent subscribers. Other resources are exclusive. Adaptive reconsideration drops the prior lease first and may leave the caller without a replacement. Fresh handles are required after restart. Service code must cut producer output, revoke transport grants and drain queues before reporting successful teardown. This model holds no streams and cannot revoke data already delivered.

The optional org.nuxel.Hardware1 interface uses the bus sender, accepts no caller-supplied identity and restricts discovery to synthetic motion. A live implementation must add portal authorization, producer teardown, reliable change signals, persisted switches and per-mode permissions. Keep media on filtered PipeWire remotes or negotiated buffers. Keep raw navigation, audio and frames off D-Bus. Use one controlling service per modem and validate voice control, voice audio, data, SMS and wake independently.

## First port

1. Run inventory on an authorized Linux test system. The collector reads selected interface counts and matches known DT compatible strings only. Null is unreadable or absent. It does not probe buses or read user partitions. Review actual DTS, firmware mappings, kernel config, regulators, calibration provenance and partition metadata separately.
2. Compare candidate profiles with diff. It compares declarations, not live wiring. The six finding categories are triage hints. No inference of polarity, voltages or storage offsets is safe from similarity alone.
3. Copy a source profile into a new vendor directory. Use a unique vendor/name, exact compatible list, SKU and revision, family ID, component IDs and provider allowlist. Resolve all references. `exact_match` rejects partial and ambiguous evidence. Family metadata never grants a board a passing result.
4. Pin source commit, compiler, config, modules, DT, boot, recovery and permitted firmware. Preserve private calibration locally. The v0.2 snapshot resolves source references and hashes implementation and test files. It does not compile a kernel or accept physical profiles in the lab broker.
5. For S10+ and S10, verify the Exynos variants first. Capture exported samples independently and compare both landscape directions. SSP service exports must supply unit m/s2, monotonic t_ns, frame sensor or device, xyz and valid. For Linux IIO, `python3 -m nuclear iio /sys/devices/REPLACE_WITH_PHYSICAL_PATH/iio:device0` is an explicit single-sample read of the selected accelerometer with a shared scale. Confirm the node and axis semantics first. Reads are sequential. Use buffered capture for synchronized measurements.
6. Apply exactly one measured mounting transform. A signed axis permutation maps raw axes to device right, top and outward. Flat or unstable observations keep the last display result. A new pose must last at least 150 ms with gaps below the reset threshold. Verify lock, wake, input coordinates and the compositor on each board. Retire the downstream adapter only after every consumer has a tested replacement and restore path.

For the next family, compare the G7 Power peripheral-only source with the Fairphone 3 dual-role declaration. Neither demonstrates USB host power. Compare OnePlus 6, 6T and POCO F1 shared dependencies independently of panel and firmware. Treat Mustang as boot and recovery research first. Device IDs and notes are research labels from the design, not detection rules.

## Hardware1 lifecycle in v0.2.4

The private daemon assigns each sender a unique connection name. Endpoint grants
only synthetic motion on demand and retains grants only for active callers.
The serialized broker enforces a global 64-lease ceiling. The sensor hub can
multiplex compatible readers. A provider restart invalidates its observation,
and a fresh heartbeat after cooldown is required. A disconnected peer loses
its grants. Expiry emits a directed Revoked signal to the affected owner.
The service exits on name loss or bus closure. There is no client method for
grant mutation, provider control or raw sensor access. See [policy](SECURITY.md).
