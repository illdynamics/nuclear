# NUCLEAR v0.2.3 native certification

Host: Darwin arm64 (unknown); bus python: /opt/homebrew/bin/python3
Result: **13/15 PASS**, 1 FAIL, 1 BLOCKED in 381s

| Gate | Result | Log |
|---|---|---|
| native-regression | PASS | `reports/certify/logs/native-regression.log` |
| cli-verification | PASS | `reports/certify/logs/cli-verification.log` |
| doctor-demo | PASS | `reports/certify/logs/doctor-demo.log` |
| doctor-review-signature | PASS | `reports/certify/logs/doctor-review-signature.log` |
| doctor-analysis | PASS | `reports/certify/logs/doctor-analysis.log` |
| dbus-local | PASS | `reports/certify/logs/dbus-local.log` |
| dbus-private-1 | PASS | `reports/certify/logs/dbus-private-1.log` |
| dbus-private-10 | PASS | `reports/certify/logs/dbus-private-10.log` |
| dbus-private-50 | PASS | `reports/certify/logs/dbus-private-50.log` |
| dbus-concurrent-clients | PASS | `reports/certify/logs/dbus-concurrent-clients.log` |
| sanitizer | PASS | `reports/certify/logs/sanitizer.log` |
| leak-sanitizer | BLOCKED | `reports/certify/logs/leak-sanitizer.log` |
| arm64-freestanding | PASS | `reports/certify/logs/arm64-freestanding.log` |
| arm64-linux-static | PASS | `reports/certify/logs/arm64-linux-static.log` |
| reproducible | FAIL | `reports/certify/logs/reproducible.log` |
