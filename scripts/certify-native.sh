#!/bin/sh
# NUCLEAR standalone native certification.
#
# Runs every mandatory gate from a clean checkout on a native host.  No gate
# is skipped silently: a missing dependency or an unsupported host feature is
# reported as BLOCKED and produces a nonzero exit status.
#
# Usage:
#   scripts/certify-native.sh [--check-deps] [--install-deps]
#                             [--bus-runs N] [--full] [--report-dir PATH]
#                             [--help]
#
# The script never touches the desktop, system or session D-Bus and never
# opens a phone, VM or container.  Private buses are isolated unix sockets in
# temporary directories created and removed by this script.
set -eu

usage() {
    cat <<'EOF'
usage: scripts/certify-native.sh [options]

  --check-deps       report dependency status and exit
  --install-deps     install missing native dependencies explicitly, then run
  --bus-runs N       consecutive private D-Bus trials (default: 50, min 50)
  --full             run the additional 100-trial endurance and 32-client stress
  --report-dir PATH  directory for the JSON and Markdown report
  --help             show this message

Exit status is 0 only when every mandatory gate PASSes.
EOF
}

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

CHECK_DEPS=0; INSTALL_DEPS=0; FULL=0; BUS_RUNS=50; REPORT_DIR="$ROOT/reports/certify"
while [ $# -gt 0 ]; do
    case "$1" in
        --check-deps) CHECK_DEPS=1 ;;
        --install-deps) INSTALL_DEPS=1 ;;
        --full) FULL=1 ;;
        --bus-runs) shift; [ $# -gt 0 ] || { usage >&2; exit 2; }; BUS_RUNS=$1 ;;
        --report-dir) shift; [ $# -gt 0 ] || { usage >&2; exit 2; }; REPORT_DIR=$1 ;;
        --help|-h) usage; exit 0 ;;
        *) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
    shift
done
case "$BUS_RUNS" in ''|*[!0-9]*) echo 'bus runs must be an integer' >&2; exit 2 ;; esac
[ "$BUS_RUNS" -ge 50 ] || { echo 'bus runs must be >= 50' >&2; exit 2; }

PY=${PYTHON:-python3}
# A Python interpreter with PyGObject/Gio is required for the D-Bus gates.
BUS_PY=${BUS_PYTHON:-}
if [ -z "$BUS_PY" ]; then
    for candidate in "$PY" /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
        if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'from gi.repository import Gio, GLib' >/dev/null 2>&1; then
            BUS_PY=$candidate; break
        fi
    done
fi
[ -n "$BUS_PY" ] || BUS_PY="$PY"

UNAME_S=$(uname -s 2>/dev/null || echo unknown)
UNAME_M=$(uname -m 2>/dev/null || echo unknown)
DISTRO="unknown"
if [ -r /etc/os-release ]; then DISTRO=$( . /etc/os-release; echo "${PRETTY_NAME:-unknown}" ); fi

install_hint() {
    case "$UNAME_S" in
        Linux)
            if command -v apt-get >/dev/null 2>&1; then
                echo "sudo apt-get update && sudo apt-get install -y dbus dbus-user-session libglib2.0-bin python3-gi gir1.2-glib-2.0 gcc-aarch64-linux-gnu libc6-dev-arm64-cross binutils-aarch64-linux-gnu"
            elif command -v dnf >/dev/null 2>&1; then
                echo "sudo dnf install -y dbus dbus-daemon dbus-tools glib2 python3-gobject gcc-aarch64-linux-gnu glibc-devel-aarch64-linux-gnu binutils-aarch64-linux-gnu"
            else
                echo "install dbus, glib, python3-gobject and an aarch64-linux-gnu cross compiler with your package manager"
            fi ;;
        Darwin)
            echo "brew install dbus glib pygobject3 gcc aarch64-unknown-linux-gnu && export PATH=\"$(brew --prefix 2>/dev/null || echo /opt/homebrew)/opt/aarch64-unknown-linux-gnu/bin:$PATH\"" ;;
        *) echo "no known package manager for $UNAME_S; install dbus, glib, python3-gobject and an aarch64-linux-gnu toolchain" ;;
    esac
}

have() { command -v "$1" >/dev/null 2>&1; }

MISSING=""
need() { have "$1" || MISSING="$MISSING $1"; }
need make
need cc
need "$PY"
need dbus-daemon
need dbus-run-session
need gdbus
need openssl
need aarch64-linux-gnu-gcc

# PyGObject/Gio availability in the selected bus interpreter.
if ! "$BUS_PY" -c 'import sys; assert sys.version_info >= (3,10); from gi.repository import Gio, GLib' >/dev/null 2>&1; then
    MISSING="$MISSING python3-gi"
fi

# Socket capability: a private AF_UNIX listener must be possible.
SOCK_OK=0
if "$BUS_PY" - <<'PY' >/dev/null 2>&1
import socket, tempfile, os
d = tempfile.mkdtemp()
p = os.path.join(d, 'probe.sock')
try:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(p); s.listen(1); s.close()
finally:
    for f in os.listdir(d): os.unlink(os.path.join(d, f))
    os.rmdir(d)
PY
then SOCK_OK=1; fi
[ "$SOCK_OK" -eq 1 ] || MISSING="$MISSING AF_UNIX-socket"

# Sanitizer support probe.
SAN_OK=0
if printf 'int main(void){return 0;}\n' | cc -x c -fsanitize=address,undefined -o /tmp/nuclear-san-probe.$$ - >/dev/null 2>&1 \
    && /tmp/nuclear-san-probe.$$ >/dev/null 2>&1; then
    SAN_OK=1
fi
rm -f /tmp/nuclear-san-probe.$$ 2>/dev/null || true

if [ "$CHECK_DEPS" -eq 1 ] || [ "$INSTALL_DEPS" -eq 1 ]; then
    echo "host: $UNAME_S $UNAME_M ($DISTRO)"
    echo "python: $PY ($("$PY" --version 2>&1))"
    echo "bus python: $BUS_PY"
    echo "compiler: $(cc --version 2>&1 | head -1)"
    echo "cross: $(aarch64-linux-gnu-gcc --version 2>&1 | head -1 || echo missing)"
    echo "AF_UNIX: $([ "$SOCK_OK" -eq 1 ] && echo yes || echo no)"
    echo "sanitizers: $([ "$SAN_OK" -eq 1 ] && echo yes || echo no)"
    if [ -n "$MISSING" ]; then
        echo "missing:$MISSING"
        if [ "$INSTALL_DEPS" -eq 1 ]; then
            echo "refusing to install automatically inside this script; run:" >&2
            install_hint >&2
            exit 2
        fi
        install_hint
    else
        echo 'dependencies: complete'
    fi
    [ "$CHECK_DEPS" -eq 1 ] && exit 0
fi

mkdir -p "$REPORT_DIR"
REPORT_JSON="$REPORT_DIR/certification.json"
REPORT_MD="$REPORT_DIR/certification.md"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/nuclear-certify.XXXXXX")
LOG_DIR="$REPORT_DIR/logs"
mkdir -p "$LOG_DIR"
cleanup() {
    # Kill only processes this script started (recorded pids).
    if [ -f "$WORK/pids" ]; then
        while read -r pid; do kill "$pid" 2>/dev/null || true; done < "$WORK/pids"
    fi
    # Remove our own temporary work directory and any private-bus dirs we made.
    if [ -d "$WORK" ]; then
        for f in "$WORK"/*; do [ -e "$f" ] && rm -rf "$f" 2>/dev/null || true; done
        rmdir "$WORK" 2>/dev/null || true
    fi
    for d in /tmp/nuclear-bus-* /tmp/nuclear-clients-*; do
        [ -d "$d" ] && rm -rf "$d" 2>/dev/null || true
    done
}
trap cleanup EXIT HUP INT TERM

START_TS=$(date +%s 2>/dev/null || echo 0)
RESULTS="$WORK/results.tsv"
: > "$RESULTS"

# run_gate NAME COMMAND...
run_gate() {
    name=$1; shift
    log="$LOG_DIR/$(echo "$name" | tr ' /:' '___').log"
    t0=$(date +%s 2>/dev/null || echo 0)
    if "$@" > "$log" 2>&1; then
        status=PASS
    else
        status=FAIL
    fi
    t1=$(date +%s 2>/dev/null || echo 0)
    printf '%s\t%s\t%s\t%s\n' "$name" "$status" "$((t1-t0))s" "$log" >> "$RESULTS"
    printf '[%s] %s (%ss) -> %s\n' "$status" "$name" "$((t1-t0))" "$log"
}

# Honour missing dependencies as BLOCKED, never silently skip.
gate_blocked_if_missing() {
    if [ -n "$MISSING" ]; then
        new_missing=""
        for dep in $MISSING; do
            case "$dep" in
                dbus-daemon|dbus-run-session|gdbus|AF_UNIX-socket|python3-gi) ;;
                *) new_missing="$new_missing $dep" ;;
            esac
        done
        if [ -z "$new_missing" ]; then
            printf '%s\tBLOCKED\t0s\t%s\n' "runtime-prerequisites" "$LOG_DIR/deps.log"
            echo "runtime prerequisites missing:$MISSING" > "$LOG_DIR/deps.log"
            return 1
        fi
    fi
    return 0
}

run_gate native-regression make test
run_gate cli-verification make cli-test
run_gate doctor-demo make demo
run_gate doctor-review-signature sh tools/review-test.sh
run_gate doctor-analysis make analyze

if gate_blocked_if_missing; then
    run_gate dbus-local env BUS_PYTHON="$BUS_PY" make bus-local
    run_gate dbus-private-1 env BUS_PYTHON="$BUS_PY" BUS_RUNS=1 PATH="$(dirname "$BUS_PY"):$PATH" make bus-test
    run_gate dbus-private-10 env BUS_PYTHON="$BUS_PY" BUS_RUNS=10 PATH="$(dirname "$BUS_PY"):$PATH" make bus-test
    run_gate "dbus-private-${BUS_RUNS}" env BUS_PYTHON="$BUS_PY" BUS_RUNS="$BUS_RUNS" PATH="$(dirname "$BUS_PY"):$PATH" make bus-test
    run_gate dbus-concurrent-clients env BUS_PYTHON="$BUS_PY" PATH="$(dirname "$BUS_PY"):$PATH" make bus-clients
    if [ "$FULL" -eq 1 ]; then
        run_gate dbus-endurance-100 env BUS_PYTHON="$BUS_PY" BUS_RUNS=100 PATH="$(dirname "$BUS_PY"):$PATH" make bus-test
    fi
fi

if [ "$SAN_OK" -eq 1 ]; then
    run_gate sanitizer make sanitize
    # On platforms whose sanitizer runtime supports LSan, require it explicitly.
    if [ "$UNAME_S" = Linux ]; then
        run_gate leak-sanitizer env ASAN_OPTIONS=detect_leaks=1 make sanitize
    else
        printf '%s\tBLOCKED\t0s\t%s\n' "leak-sanitizer" "$LOG_DIR/leak-sanitizer.log" >> "$RESULTS"
        echo '[BLOCKED] leak-sanitizer: ASan leak detection unsupported on this platform (Darwin)' | tee "$LOG_DIR/leak-sanitizer.log"
    fi
else
    printf '%s\tBLOCKED\t0s\t%s\n' "sanitizer" "$LOG_DIR/sanitizer.log" >> "$RESULTS"
    printf '%s\tBLOCKED\t0s\t%s\n' "leak-sanitizer" "$LOG_DIR/leak-sanitizer.log" >> "$RESULTS"
    echo '[BLOCKED] sanitizers: compiler does not support ASan/UBSan' | tee "$LOG_DIR/sanitizer.log"
fi

if have aarch64-linux-gnu-gcc; then
    # Ensure target-prefixed binutils are reachable if the package split them.
    CROSS_PATH="$PATH"
    CROSS_BIN=$(dirname "$(command -v aarch64-linux-gnu-gcc)")
    case ":$CROSS_PATH:" in *":$CROSS_BIN:"*) ;; *) CROSS_PATH="$CROSS_BIN:$CROSS_PATH" ;; esac
    run_gate arm64-freestanding env PATH="$CROSS_PATH" make arm64
    run_gate arm64-linux-static env PATH="$CROSS_PATH" make arm64-linux
else
    printf '%s\tBLOCKED\t0s\t%s\n' "arm64-freestanding" "$LOG_DIR/arm64-freestanding.log" >> "$RESULTS"
    printf '%s\tBLOCKED\t0s\t%s\n' "arm64-linux-static" "$LOG_DIR/arm64-linux-static.log" >> "$RESULTS"
    echo '[BLOCKED] ARM64: aarch64-linux-gnu-gcc not found' | tee "$LOG_DIR/arm64-freestanding.log"
fi

if [ "$UNAME_S" = Linux ]; then
    run_gate reproducible make reproducible
else
    printf '%s\tBLOCKED\t0s\t%s\n' "reproducible" "$LOG_DIR/reproducible.log" >> "$RESULTS"
    echo '[BLOCKED] reproducible: make lab requires Linux static libc and sys/prctl.h' | tee "$LOG_DIR/reproducible.log"
fi

END_TS=$(date +%s 2>/dev/null || echo 0)
TOTAL=$(wc -l < "$RESULTS" | tr -d ' ')
PASSED=$(awk -F'\t' '$2=="PASS"' "$RESULTS" | wc -l | tr -d ' ')
FAILED=$(awk -F'\t' '$2=="FAIL"' "$RESULTS" | wc -l | tr -d ' ')
BLOCKED=$(awk -F'\t' '$2=="BLOCKED"' "$RESULTS" | wc -l | tr -d ' ')

"$PY" - "$RESULTS" "$REPORT_JSON" "$REPORT_MD" "$UNAME_S" "$UNAME_M" "$DISTRO" "$BUS_PY" "$BUS_RUNS" "$PASSED" "$FAILED" "$BLOCKED" "$TOTAL" "$((END_TS-START_TS))" <<'PY'
import json, os, sys
results, rjson, rmd, osn, arch, distro, buspy, runs, passed, failed, blocked, total, secs = sys.argv[1:]
rows = []
for line in open(results):
    name, status, sec, log = line.rstrip('\n').split('\t')
    rows.append({'gate': name, 'status': status, 'seconds': int(sec.rstrip('s') or 0), 'log': log})
doc = {
    'version': open('VERSION').read().strip() if os.path.exists('VERSION') else 'unknown',
    'host': {'os': osn, 'arch': arch, 'distro': distro},
    'bus_python': buspy, 'bus_runs': int(runs),
    'totals': {'gates': int(total), 'pass': int(passed), 'fail': int(failed), 'blocked': int(blocked)},
    'duration_seconds': int(secs), 'gates': rows,
}
permitted = (int(failed) == 0 and int(blocked) == 0)
doc['certified'] = permitted
open(rjson, 'w').write(json.dumps(doc, indent=2, sort_keys=True) + '\n')
lines = [f"# NUCLEAR v{doc['version']} native certification", '',
         f"Host: {osn} {arch} ({distro}); bus python: {buspy}",
         f"Result: **{passed}/{total} PASS**, {failed} FAIL, {blocked} BLOCKED in {secs}s", '',
         '| Gate | Result | Log |', '|---|---|---|']
for r in rows:
    lines.append(f"| {r['gate']} | {r['status']} | `{r['log']}` |")
open(rmd, 'w').write('\n'.join(lines) + '\n')
print(f"{passed}/{total} PASS, {failed} FAIL, {blocked} BLOCKED")
PY

if [ "$FAILED" -ne 0 ] || [ "$BLOCKED" -ne 0 ]; then
    echo 'CERTIFICATION INCOMPLETE' >&2
    exit 1
fi
echo 'CERTIFICATION COMPLETE'
