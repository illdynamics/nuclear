"""Bounded subprocess and pipe operations for isolated integration trials."""
from contextlib import contextmanager
import os
from pathlib import Path
import select
import subprocess
import tempfile
import time


def line(proc, deadline, phase):
    data = bytearray()
    while len(data) < 4096:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([proc.stdout], [], [], remaining)[0]:
            raise TimeoutError(f'{phase} pid={proc.pid} partial={data!r}')
        byte = os.read(proc.stdout.fileno(), 1)
        if not byte:
            raise RuntimeError(f'{phase} EOF pid={proc.pid} status={proc.poll()} partial={data!r}')
        if byte == b'\n':
            return data.decode()
        data.extend(byte)
    raise ValueError(f'{phase} oversized reply pid={proc.pid}')


@contextmanager
def child(args, **kwargs):
    with subprocess.Popen(args, **kwargs) as p:
        try:
            yield p
        finally:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=3)
                    raise


@contextmanager
def daemon(config=None):
    with tempfile.TemporaryDirectory(prefix='nc-') as tmp:
        sock = Path(tmp).resolve() / 'bus'
        address = 'unix:path=' + str(sock)
        option = '--session'
        if config:
            path = Path(tmp) / 'bus.conf'
            path.write_text(config)
            option = '--config-file=' + str(path.resolve())
        with child(['dbus-daemon', option, '--nofork', '--nopidfile',
                    '--print-address=1', '--address', address], stdout=subprocess.PIPE) as p:
            actual = line(p, time.monotonic()+6, 'daemon startup')
            if not sock.is_socket() or actual.split(',')[0] != address:
                raise RuntimeError('unexpected private address')
            yield actual, p
        if p.returncode:
            raise RuntimeError(f'daemon exit {p.returncode}')
    assert not sock.parent.exists()
