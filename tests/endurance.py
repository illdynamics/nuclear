"""Each attempt uses a new private daemon and a dedicated trial process group."""
from concurrent.futures import ThreadPoolExecutor, as_completed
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
    workers = int(os.environ.get('BUS_WORKERS', '1'))
    if not 1 <= workers <= 8:
        raise ValueError('BUS_WORKERS must be 1..8')
    passed = failed = attempted = streak = 0
    failure = None
    try:
        # Bounded batches. Drain every started session, never replace a failed one.
        with ThreadPoolExecutor(workers) as pool:
            while attempted < count and not failure:
                tasks = [pool.submit(attempt) for _ in range(min(count-attempted,workers))]
                attempted += len(tasks)
                for task in as_completed(tasks):
                    try:
                        task.result()
                        passed += 1
                        streak += 1
                    except Exception as exc:
                        failed += 1
                        streak = 0
                        failure = failure or exc
                        print('trial failure:',repr(exc),file=sys.stderr,flush=True)
                print(f'{passed}/{count} passed and cleaned up', flush=True)
        if failure:
            raise failure
    finally:
        print(json.dumps(dict(requested=count, attempted=attempted,
                              passed=passed, failed=failed, consecutive=streak,
                              failure=repr(failure) if failure else None,
                              cleaned_sessions=passed, reaped_groups=passed,
                              workers=workers,seconds=time.monotonic()-start)),flush=True)


if __name__ == '__main__':
    run(int(sys.argv[1]))
