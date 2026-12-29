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
import tempfile
import time
runs=int(sys.argv[1])
start=time.monotonic()
try:
    socket.socket(socket.AF_UNIX).close()
except OSError as exc:
    sys.exit(f'BLOCKED: {exc}, 0/{runs} live sessions started, elapsed {time.monotonic()-start:.4f}s')

def spawn_private_bus(workdir):
    """Start a genuine isolated private dbus-daemon bound to a unix:path socket.

    dbus-run-session is preferred where it works (Linux); on hosts whose
    launcher requires a desktop session bus (macOS/launchd) the daemon is
    started explicitly with an isolated socket.  Either path is a real
    message bus; no desktop or system bus is ever touched.
    """
    sock = os.path.join(workdir, 'bus.sock')
    address = f'unix:path={sock}'
    log = open(os.path.join(workdir, 'daemon.log'), 'wb')
    p = subprocess.Popen(
        ['dbus-daemon','--session','--nofork','--nopidfile','--print-address=1',
         '--address', address],
        stdout=subprocess.PIPE, stderr=log, start_new_session=True)
    # Wait for the address line, which is emitted once the socket is ready.
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        line = p.stdout.readline()
        if line:
            return p, line.decode().strip(), log
        if p.poll() is not None:
            break
        time.sleep(0.01)
    p.kill(); p.wait(); log.close()
    sys.exit('private dbus-daemon did not start')

def use_run_session():
    if sys.platform.startswith('linux'):
        return subprocess.run(['dbus-run-session','--true']).returncode == 0
    return False

for index in range(runs):
    t=time.monotonic()
    if use_run_session():
        p=subprocess.Popen(['dbus-run-session','--',sys.executable,'tests/bus_live.py'],
                           start_new_session=True)
        proc, daemon, log = p, None, None
    else:
        with tempfile.TemporaryDirectory(prefix='nuclear-bus-') as busy:
            daemon, address, log = spawn_private_bus(busy)
            try:
                proc=subprocess.Popen([sys.executable,'tests/bus_live.py'],
                                      start_new_session=True,
                                      env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address))
                status=proc.wait(timeout=35)
            finally:
                for sig in (signal.SIGTERM,signal.SIGKILL):
                    if daemon.poll() is None:
                        os.killpg(daemon.pid, sig)
                        try:
                            daemon.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            continue
                    break
                log.close()
                # Independent daemon and client must both be gone; socket cleaned
                # by the context manager (temp dir) and daemon shutdown.
            if status:
                sys.exit(f'Failed trial {index+1}, exit {status}, {index}/{runs} passed')
            print(f'{index+1}/{runs} passed, trial {time.monotonic()-t:.3f}s, total {time.monotonic()-start:.3f}s',flush=True)
            continue
    try:
        status=proc.wait(timeout=35)
        if status:
            sys.exit(f'Failed trial {index+1}, exit {status}, {index}/{runs} passed')
        deadline=time.monotonic()+2
        while True:
            try:
                os.killpg(proc.pid,0)
            except ProcessLookupError:
                break
            if time.monotonic()>deadline:
                sys.exit('Private session left processes behind')
            time.sleep(.02)
    finally:
        for sig in (signal.SIGTERM,signal.SIGKILL):
            try:
                os.killpg(proc.pid,sig)
            except ProcessLookupError:
                break
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                continue
        proc.wait()
    print(f'{index+1}/{runs} passed, trial {time.monotonic()-t:.3f}s, total {time.monotonic()-start:.3f}s',flush=True)
PY
