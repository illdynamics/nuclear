# NUCLEAR hardware roadmap

Nuxel v1.0.0 targets the two Samsung variants below. NUCLEAR v0.2.7 has zero qualified handsets. A Nuxel release and NUCLEAR qualification are separate milestones.

| Device | Model | Nuxel | NUCLEAR |
| --- | --- | --- | --- |
| Galaxy S10+ | SM-G975F (beyond2lte) | v1.0.0 | Research draft |
| Galaxy S10 | SM-G973F (beyond1lte) | v1.0.0 | Research draft |

Check the exact model and read the [Nuxel release notes](https://github.com/illdynamics/nuxel/releases/tag/v1.0.0) before installation. Never flash a NUCLEAR lab archive.

## Research priorities

| Candidate | Next question |
| --- | --- |
| OnePlus 6T | Can we reproduce a basic Linux boot on the available variant? |
| Moto G7 Power, Redmi Note 9 | Which board variants and kernel sources can testers verify? |
| Pixel 10 Pro XL, PinePhone | What hardware interfaces can we compare with the Samsung profiles? |
| iPhone X, 13 and SE | Which generations have a viable research path? Include the SE generation. |

These are candidates without release dates. A request records interest. Maintainers mark work planned when they identify a target variant and a test path. For qualification, link reproducible results for the exact handset and build, including failures and untested features. Synthetic tests alone cannot establish handset support.

[Search existing requests](https://github.com/illdynamics/nuclear/issues?q=is%3Aissue+label%3Adevice-request) before [requesting a device](https://github.com/illdynamics/nuclear/issues/new?template=device.yml). Add a 👍 to an existing match or [share test results](https://github.com/illdynamics/nuclear/issues/new?template=testing.yml).
