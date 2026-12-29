# v0.2.1 handover

63 Python tests passed twice, 48 CLI checks passed, 294912 selector cases passed, all 9 profiles blocked for production. See reports/v021 for full logs. Live bus 0/10, ARM64 compiler absent and LSan tracing blocked. No remote write or tag.

Next step — Run make bus-test, make arm64, make arm64-linux and make sanitize with normal tracing on an unrestricted Linux runner.
