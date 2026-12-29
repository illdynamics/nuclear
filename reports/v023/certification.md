# NUCLEAR v0.2.3 native certification

Host: Darwin arm64 (unknown); bus python: /opt/homebrew/bin/python3
Result: **13/15 PASS**, 0 FAIL, 2 BLOCKED in 385s

| Gate | Result | Log |
|---|---|---|
| native-regression | PASS | `reports/v023/logs/native-regression.log` |
| cli-verification | PASS | `reports/v023/logs/cli-verification.log` |
| doctor-demo | PASS | `reports/v023/logs/doctor-demo.log` |
| doctor-review-signature | PASS | `reports/v023/logs/doctor-review-signature.log` |
| doctor-analysis | PASS | `reports/v023/logs/doctor-analysis.log` |
| dbus-local | PASS | `reports/v023/logs/dbus-local.log` |
| dbus-private-1 | PASS | `reports/v023/logs/dbus-private-1.log` |
| dbus-private-10 | PASS | `reports/v023/logs/dbus-private-10.log` |
| dbus-private-50 | PASS | `reports/v023/logs/dbus-private-50.log` |
| dbus-concurrent-clients | PASS | `reports/v023/logs/dbus-concurrent-clients.log` |
| sanitizer | PASS | `reports/v023/logs/sanitizer.log` |
| leak-sanitizer | BLOCKED | `reports/v023/logs/leak-sanitizer.log` |
| arm64-freestanding | PASS | `reports/v023/logs/arm64-freestanding.log` |
| arm64-linux-static | PASS | `reports/v023/logs/arm64-linux-static.log` |
| reproducible | BLOCKED | `reports/v023/logs/reproducible.log` |
