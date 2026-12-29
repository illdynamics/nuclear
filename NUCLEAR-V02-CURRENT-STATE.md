# Current state

Clean make check passed all 52 Python tests, C selector, bridge, verified adapter, protocol and ramdisk inspection. Review signature, demo and ASan/UBSan passed. See reports/STATUS.md for limitations. Source release only.

Next step — Rerun live D-Bus and LeakSanitizer on a host permitting sockets and tracing. Verify real identities independently.
