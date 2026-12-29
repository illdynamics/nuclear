#!/bin/sh
set -eu
export PYTHONPATH=.
py=${BUS_PYTHON:-/usr/bin/python3}
"$py" -c 'from gi.repository import Gio, GLib; import sys; assert sys.version_info >= (3,10) and __debug__'
command -v dbus-run-session >/dev/null
command -v gdbus >/dev/null
case "${BUS_RUNS:-10}" in ''|*[!0-9]*) exit 2;; esac
runs=${BUS_RUNS:-10}
[ "$runs" -ge 1 ] && [ "$runs" -le 100 ] || exit 2
"$py" - "$runs" <<'PY'
import os
import signal
import socket
import subprocess
import sys
import time
runs=int(sys.argv[1])
start=time.monotonic()
try:
    socket.socket(socket.AF_UNIX).close()
except OSError as exc:
    sys.exit(f'BLOCKED: {exc}, 0/{runs} live sessions started, elapsed {time.monotonic()-start:.4f}s')
for index in range(runs):
    t=time.monotonic()
    p=subprocess.Popen(['dbus-run-session','--',sys.executable,'tests/bus_live.py'],start_new_session=True)
    try:
        status=p.wait(timeout=35)
        if status:
            sys.exit(f'Failed trial {index+1}, exit {status}, {index}/{runs} passed')
        deadline=time.monotonic()+2
        while True:
            try:
                os.killpg(p.pid,0)
            except ProcessLookupError:
                break
            if time.monotonic()>deadline:
                sys.exit('Private session left processes behind')
            time.sleep(.02)
    finally:
        for sig in (signal.SIGTERM,signal.SIGKILL):
            try:
                os.killpg(p.pid,sig)
            except ProcessLookupError:
                break
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                continue
        p.wait()
    print(f'{index+1}/{runs} passed, trial {time.monotonic()-t:.3f}s, total {time.monotonic()-start:.3f}s',flush=True)
PY
