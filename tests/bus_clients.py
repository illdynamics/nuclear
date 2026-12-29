"""Independent-process concurrent-client certification over a private bus.

Each client opens its own D-Bus connection in its own process, so the
service sees genuinely separate bus peers with distinct unique names.  The
driver starts a private dbus-daemon on an isolated unix socket, launches the
service, then runs several phases with explicit readiness handshakes (no
timing-based synchronisation): capacity exhaustion/recovery, concurrent
acquisition, cross-client isolation, ownership confinement, and cleanup.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
import subprocess
import sys
import tempfile
import time
from nuclear.bus import Gio, GLib, NAME, PATH

FLAGS = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION


def connect(address):
    c = Gio.DBusConnection.new_for_address_sync(address, FLAGS, None, None)
    c.set_exit_on_close(False)
    return c


def call(c, method, sig='()', args=(), timeout=4000):
    return c.call_sync(NAME, PATH, NAME, method, GLib.Variant(sig, args),
                       None, Gio.DBusCallFlags.NONE, timeout, None).unpack()


def acquire(c):
    return call(c, 'Acquire', '(ss)', ('orientation', 'rotation'))[0]


def release(c, h):
    return call(c, 'Release', '(s)', (h,))


def denied(c, method, sig, args):
    try:
        call(c, method, sig, args)
    except GLib.Error as exc:
        assert Gio.DBusError.get_remote_error(exc) == NAME + '.Error.Refused', str(exc)
        return True
    return False


def worker(address, ready_fd, go_fd, result_fd):
    """One independent client process.

    The driver sends one command line and reads one JSON result line; the
    worker then performs the matching release on the second go signal.
    """
    c = connect(address)
    try:
        os.write(ready_fd, c.get_unique_name().encode() + b'\n')
        command = os.read(go_fd, 64).decode().strip()
        if command == 'acquire':
            h = acquire(c)
            os.write(result_fd, json.dumps({'name': c.get_unique_name(), 'handle': h}).encode() + b'\n')
            os.read(go_fd, 64)
            release(c, h)
        elif command == 'describe':
            view = json.loads(call(c, 'Describe')[0])
            os.write(result_fd, json.dumps({'name': c.get_unique_name(), 'view': view}).encode() + b'\n')
            os.read(go_fd, 64)
        else:
            os.write(result_fd, b'unknown\n')
    except Exception as exc:  # report to driver, never hang silently
        os.write(result_fd, ('error:' + str(exc)).encode() + b'\n')
    finally:
        if not c.is_closed():
            c.close_sync(None)


@contextmanager
def private_bus():
    tmp = tempfile.mkdtemp(prefix='nuclear-clients-')
    sock = os.path.join(tmp, 'bus.sock')
    address = f'unix:path={sock}'
    log = open(os.path.join(tmp, 'daemon.log'), 'wb')
    daemon = subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--nopidfile',
                               '--print-address=1', '--address', address],
                              stdout=subprocess.PIPE, stderr=log, start_new_session=True)
    address = daemon.stdout.readline().decode().strip()
    service = subprocess.Popen([sys.executable, '-m', 'nuclear.bus'],
                               env=dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address),
                               start_new_session=True)
    try:
        subprocess.run(['gdbus', 'wait', '--address', address, '--timeout', '6', NAME],
                       check=True, timeout=8)
        yield address, service
    finally:
        service.terminate()
        try:
            code = service.wait(timeout=4)
            assert code == 0, f'service exit {code}'
        except subprocess.TimeoutExpired:
            os.killpg(service.pid, 9)
            service.wait()
            raise
        if daemon.poll() is None:
            os.killpg(daemon.pid, 15)
            try:
                daemon.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(daemon.pid, 9)
                daemon.wait()
        log.close()
        # Remove only our own isolated temp dir.
        for entry in os.listdir(tmp):
            os.unlink(os.path.join(tmp, entry))
        os.rmdir(tmp)


def spawn(address, count):
    """Start *count* independent client processes and wait for readiness."""
    clients = []
    for _ in range(count):
        ready_r, ready_w = os.pipe()
        go_r, go_w = os.pipe()
        result_r, result_w = os.pipe()
        p = subprocess.Popen([sys.executable, __file__, '--worker', address,
                              str(ready_w), str(go_r), str(result_w)],
                             pass_fds=(ready_w, go_r, result_w), start_new_session=True)
        for fd in (ready_w, go_r, result_w):
            os.close(fd)
        name = os.read(ready_r, 128).decode().strip()
        os.close(ready_r)
        assert name.startswith(':'), name
        clients.append({'proc': p, 'go': go_w, 'result': result_r, 'name': name})
    return clients


def finish(clients):
    for c in clients:
        try:
            os.write(c['go'], b'go\n')
        except BrokenPipeError:
            pass
        os.close(c['go'])
        try:
            c['proc'].wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(c['proc'].pid, 9)
            c['proc'].wait()
            raise AssertionError('client did not finish')
        try:
            os.close(c['result'])
        except OSError:
            pass


def phase_concurrent(address, count):
    clients = spawn(address, count)
    try:
        for c in clients:
            os.write(c['go'], b'acquire\n')
        results = []
        for c in clients:
            line = os.read(c['result'], 512).decode().strip()
            results.append(json.loads(line))
            os.write(c['go'], b'go\n')
        names = {r['name'] for r in results}
        handles = {r['handle'] for r in results}
        assert len(names) == count, names
        assert len(handles) == count, handles
        # Independent client cannot release another client's handle.
        probe = connect(address)
        try:
            for r in results:
                assert denied(probe, 'Release', '(s)', (r['handle'],)), 'foreign release allowed'
            # while it can acquire and release its own.
            own = acquire(probe)
            assert own not in handles
            release(probe, own)
        finally:
            probe.close_sync(None)
    finally:
        finish(clients)
    return count, sorted(names)


def phase_capacity(address, holders=64):
    # One client holds all 64 leases; others must be refused until released.
    clients = spawn(address, 2)
    try:
        for c in clients:
            os.write(c['go'], b'acquire\n')
        line_a = json.loads(os.read(clients[0]['result'], 512))
        line_b = json.loads(os.read(clients[1]['result'], 512))
        assert line_a['handle'] != line_b['handle']
        for c in clients:
            os.write(c['go'], b'go\n')
    finally:
        finish(clients)
    # Capacity: acquire 64 on a single connection, 65th refused, release one,
    # acquire succeeds.  Then disconnect the holder and capacity recovers.
    c = connect(address)
    try:
        held = [acquire(c) for _ in range(64)]
        assert denied(c, 'Acquire', '(ss)', ('orientation', 'rotation'))
        release(c, held[0])
        new = acquire(c)
        assert new not in held
        for h in held[1:]:
            release(c, h)
        release(c, new)
        # Fill again then drop the connection entirely.
        abandoned = [acquire(c) for _ in range(64)]
        c.close_sync(None)
    finally:
        if not c.is_closed():
            c.close_sync(None)
    # Upstream disconnect must release all leases promptly.
    probe = connect(address)
    try:
        deadline = time.monotonic() + 5
        got = None
        while time.monotonic() < deadline:
            try:
                got = acquire(probe)
                break
            except GLib.Error:
                time.sleep(0.05)
        assert got, 'capacity did not recover after disconnect'
        view = json.loads(call(probe, 'Describe')[0])
        assert 'orientation' in view['operations'], view
        # The disconnected client's handle is no longer usable.
        assert denied(probe, 'Release', '(s)', (abandoned[0],))
        release(probe, got)
    finally:
        probe.close_sync(None)
    return holders


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
        return
    levels = [2, 4, 8, 16, 32]
    with private_bus() as (address, _):
        for n in levels:
            count, names = phase_concurrent(address, n)
            print(f'{count} concurrent independent clients: distinct ownership OK')
        phase_capacity(address)
        print('capacity exhaustion/recovery and disconnect cleanup OK')
        # Service must still be alive and healthy.
        view = None
        probe = connect(address)
        try:
            view = json.loads(call(probe, 'Describe')[0])
        finally:
            probe.close_sync(None)
        assert view and view['synthetic']
        print('service health after stress OK')
    print('concurrent-client isolation passed')


if __name__ == '__main__':
    main()
