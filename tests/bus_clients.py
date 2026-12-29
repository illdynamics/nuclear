"""Independent-process concurrent-client certification over a private bus.

Each client opens its own D-Bus connection in its own process, so the
service sees genuinely separate bus peers with distinct unique names.  The
driver starts a private dbus-daemon on an isolated unix socket, launches the
service, then runs several phases with explicit readiness handshakes (no
timing-based synchronisation): capacity exhaustion/recovery, concurrent
acquisition, cross-client isolation, ownership confinement, and cleanup.
"""
import random
from private_bus import child, daemon, line
from contextlib import contextmanager, ExitStack
import json
import os
import subprocess
import sys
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


def worker(address):
    c = connect(address)
    try:
        print(c.get_unique_name(), flush=True)
        if input() != 'acquire':
            raise ValueError('bad acquire command')
        handle = acquire(c)
        print(handle, flush=True)
        if input() != 'release':
            raise ValueError('bad release command')
        release(c, handle)
        assert denied(c, 'Release', '(s)', (handle,))
        print('released', flush=True)
    finally:
        c.close_sync(None)


@contextmanager
def service(address):
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
    with child([sys.executable, '-m', 'nuclear.bus'], env=env) as proc:
        subprocess.run(['gdbus', 'wait', '--address', address, '--timeout', '6', NAME],
                       check=True, timeout=8)
        assert proc.poll() is None
        yield proc
    assert proc.returncode == 0, proc.returncode


def send(p, command):
    p.stdin.write(command.encode()+b'\n')
    p.stdin.flush()


def phase_concurrent(address, count, seed):
    history = []
    rng = random.Random(seed)
    try:
        with ExitStack() as stack:
            clients = [stack.enter_context(child(
                [sys.executable, __file__, '--worker', address],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE)) for _ in range(count)]
            deadline = time.monotonic()+30
            names = [line(p, deadline, 'ready') for p in clients]
            assert len(set(names)) == count and all(Gio.dbus_is_unique_name(n) for n in names)
            probe = connect(address)
            stack.callback(probe.close_sync, None)
            rng.shuffle(clients)
            start = time.monotonic()
            for p in clients:
                send(p, 'acquire')
                history.append(('acquire', p.pid))
            held = [(p, line(p, start+5, 'held')) for p in clients]
            handles = {h for _, h in held}
            assert len(handles) == count and all(len(h)==32 for h in handles)
            rng.shuffle(held)
            for p, h in held:
                history.append(('foreign', p.pid, h))
                assert denied(probe, 'Release', '(s)', (h,))
            # Prove every slot is still accounted for before allowing any release.
            extra = [acquire(probe) for _ in range(64-count)]
            assert len(handles.union(extra)) == 64
            assert denied(probe, 'Acquire', '(ss)', ('orientation','rotation'))
            assert time.monotonic()-start < 5
            for p, _ in held:
                send(p, 'release')
                history.append(('release', p.pid))
            for h in extra:
                release(probe, h)
            for p, _ in held:
                assert line(p, start+9, 'release') == 'released'
                assert p.wait(timeout=4) == 0
            own = acquire(probe)
            assert own not in handles
            release(probe, own)
            return count, sorted(names)
    except BaseException:
        print('seed', seed, 'count', count, 'history', history, file=sys.stderr)
        raise


def phase_capacity(address, holders=64):
    phase_concurrent(address, 2, 24)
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
        dropped = time.monotonic()
        abandoned = [acquire(c) for _ in range(64)]
        c.close_sync(None)
    finally:
        if not c.is_closed():
            c.close_sync(None)
    # Upstream disconnect must release all leases promptly.
    probe = connect(address)
    try:
        deadline = dropped + 5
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
        recovered = [got]+[acquire(probe) for _ in range(63)]
        assert len(set(recovered)) == 64 and time.monotonic()<deadline
        for h in recovered:
            release(probe, h)
    finally:
        probe.close_sync(None)
    return holders


def phase_stress(address, count, seed):
    """Bounded over-capacity contention: N > 64 peers race for 64 slots.

    The driver never assumes more than 64 leases exist. It verifies that
    exactly 64 acquire, the remainder are refused, ownership is exclusive and
    the service recovers full capacity afterwards.
    """
    history = []
    rng = random.Random(seed)
    try:
        with ExitStack() as stack:
            clients = [stack.enter_context(child(
                [sys.executable, __file__, '--worker-stress', address],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE)) for _ in range(count)]
            deadline = time.monotonic()+45
            names = [line(p, deadline, 'ready') for p in clients]
            assert len(set(names)) == count
            rng.shuffle(clients)
            start = time.monotonic()
            for p in clients:
                send(p, 'acquire')
            held, refused = [], 0
            for p in clients:
                out = line(p, start+8, 'result')
                if out == 'refused':
                    refused += 1
                else:
                    assert len(out) == 32, out
                    held.append((p, out))
            assert len(held) == 64, (len(held), refused)
            assert refused == count - 64
            handles = {h for _, h in held}
            assert len(handles) == 64
            probe = connect(address)
            stack.callback(probe.close_sync, None)
            for _, h in held[:8]:
                assert denied(probe, 'Release', '(s)', (h,))
            for p, _ in held:
                send(p, 'release')
            for p, _ in held:
                assert line(p, start+12, 'release') == 'released'
                assert p.wait(timeout=5) == 0
            # Capacity is fully recoverable after the contention.
            got = [acquire(probe) for _ in range(64)]
            assert len(set(got)) == 64
            assert denied(probe, 'Acquire', '(ss)', ('orientation', 'rotation'))
            for h in got:
                release(probe, h)
            return count
    except BaseException:
        print('stress seed', seed, 'count', count, 'history', history, file=sys.stderr)
        raise


def worker_stress(address):
    c = connect(address)
    try:
        print(c.get_unique_name(), flush=True)
        if input() != 'acquire':
            raise ValueError('bad acquire command')
        try:
            handle = acquire(c)
        except GLib.Error as exc:
            assert Gio.DBusError.get_remote_error(exc) == NAME + '.Error.Refused'
            print('refused', flush=True)
            return
        print(handle, flush=True)
        if input() != 'release':
            raise ValueError('bad release command')
        release(c, handle)
        assert denied(c, 'Release', '(s)', (handle,))
        print('released', flush=True)
    finally:
        c.close_sync(None)


def phase_mixed(address, seed):
    """Mix operations after the simultaneous 64-owner barrier.

    Independent peers all start with a lease. Make a deterministic subset
    disconnect, expire the others and measure full capacity twice.
    """
    rng = random.Random(seed)
    trace = []
    try:
        with ExitStack() as stack:
            peers = []
            for _ in range(64):
                c = connect(address)
                stack.callback(lambda c=c: None if c.is_closed() else c.close_sync(None))
                peers.append(c)
            rng.shuffle(peers)
            start = time.monotonic()
            handles = [acquire(c) for c in peers]
            assert len(set(handles)) == 64
            probe = peers[-1]
            for i, c in enumerate(peers[:-1]):
                action = rng.choice(('disconnect','replace','hold','conflict'))
                trace.append((i, action))
                assert denied(probe, 'Release', '(s)', (handles[i],))
                if action == 'disconnect':
                    c.close_sync(None)
                elif action == 'replace':
                    release(c,handles[i])
                    previous = handles[i]
                    handles[i] = acquire(c)
                    assert handles[i] != previous
                    assert denied(c,'Release','(s)',(previous,))
                elif action == 'conflict':
                    assert denied(c,'Acquire','(ss)',('location','maps'))
            vacancies = sum(c.is_closed() for c in peers)
            replacements = [acquire(probe) for _ in range(vacancies)]
            assert len(set(handles+replacements)) == 64+vacancies
            assert denied(probe,'Acquire','(ss)',('orientation','motion'))
            assert time.monotonic()-start < 5
            # Poll the service for returned capacity. No sleeps as proof of expiry.
            recovered = []
            while len(recovered)<64:
                if time.monotonic()-start >= 9:
                    raise TimeoutError('expiry recovery')
                try:
                    recovered.append(acquire(probe))
                except GLib.Error as exc:
                    assert Gio.DBusError.get_remote_error(exc) == NAME+'.Error.Refused'
                    time.sleep(.04)
            assert time.monotonic()-start >= 5
            assert len(set(recovered)) == 64 and not set(handles+replacements).intersection(recovered)
            for c,h in zip(peers,handles):
                if not c.is_closed():
                    assert denied(c,'Release','(s)',(h,))
            for h in recovered:
                release(probe,h)
    except BaseException:
        print('mixed seed',seed,'history',trace,file=sys.stderr)
        raise


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(sys.argv[2])
        return
    if len(sys.argv) > 1 and sys.argv[1] == '--worker-stress':
        worker_stress(sys.argv[2])
        return
    if not __debug__:
        raise RuntimeError('assertions required')
    levels = [2, 4, 8, 16, 32, 64]
    # Extended concurrency is opt-in: the 64-client target remains the
    # mandatory certification; 96/128 are bounded over-capacity stress runs.
    extended = os.getenv('BUS_EXTENDED', '0') == '1'
    with daemon() as (address, _), service(address):
        for n in levels:
            count, names = phase_concurrent(address, n, int(os.getenv('BUS_SEED','2404'))+n)
            print(f'{count} concurrent independent clients: distinct ownership OK')
        if extended:
            for n in (96, 128):
                phase_stress(address, n, int(os.getenv('BUS_SEED','2404'))+n)
                print(f'{n} concurrent independent clients: 64-lease capacity enforced OK')
        phase_mixed(address,int(os.getenv('BUS_SEED','2404')))
        print('64-peer mixed expiry and capacity recovery passed')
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
    print('concurrent-client isolation passed'
          + (' (extended)' if extended else ''))


if __name__ == '__main__':
    main()
