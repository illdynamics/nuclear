"""Each attempt uses a new private daemon and a dedicated trial process group."""
import json
import os
import signal
import subprocess
import sys
import time
from private_bus import daemon


def attempt():
    with daemon() as (address, _):
        env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
        with subprocess.Popen([sys.executable, 'tests/bus_live.py'], env=env,
                              start_new_session=True) as proc:
            try:
                status = proc.wait(timeout=35)
                if status:
                    raise subprocess.CalledProcessError(status, proc.args)
                try:
                    os.killpg(proc.pid, 0)
                except ProcessLookupError:
                    return
                raise RuntimeError('trial left children behind')
            finally:
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(proc.pid, sig)
                    except ProcessLookupError:
                        break
                    time.sleep(.1)
                proc.wait(timeout=3)


def run(count):
    start = time.monotonic()
    passed = 0
    failure = None
    try:
        for i in range(count):
            attempt()
            passed += 1
            print(f'{passed}/{count} passed and cleaned up', flush=True)
    except Exception as exc:
        failure = type(exc).__name__ + ': ' + str(exc)
        raise
    finally:
        print(json.dumps(dict(requested=count, attempted=passed+int(bool(failure)),
                              passed=passed, failed=int(bool(failure)), consecutive=passed,
                              failure=failure, cleaned_sessions=passed, reaped_groups=passed,
                              seconds=time.monotonic()-start)), flush=True)


if __name__ == '__main__':
    run(int(sys.argv[1]))
