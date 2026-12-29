"""Private, explicitly addressed buses only. Never install policy."""
import grp
import os
from pathlib import Path
import pwd
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
import xml.etree.ElementTree as ET
from bus_clients import (connect, daemon, child, line, service, call, acquire,
                         release, denied, send, Gio, GLib, NAME, PATH)


@contextmanager
def peer(address):
    c = connect(address)
    try:
        yield c
    finally:
        if not c.is_closed():
            c.close_sync(None)


def restricted(member):
    root = ET.fromstring(Path('packaging/org.nuxel.Hardware1.conf').read_bytes())
    # Supply only the private transport defaults. Use the actual policy rules.
    defaults = ET.fromstring("""<policy context="default">
      <allow user="*"/><allow send_destination="*"/><allow receive_sender="*"/>
      </policy>""")
    root.insert(0, defaults)
    root.insert(0, ET.fromstring('<auth>EXTERNAL</auth>'))
    root.insert(0, ET.fromstring('<type>session</type>'))
    root.insert(0, ET.fromstring('<listen>unix:tmpdir=/tmp</listen>'))  # overridden by --address
    root.find('policy[@user]').set('user', pwd.getpwuid(os.getuid()).pw_name)
    group = root.find('policy[@group]')
    if member:
        group.set('group', grp.getgrgid(os.getgid()).gr_name)
    else:
        root.remove(group)
    return ET.tostring(root, encoding='unicode')


def policy():
    for member in (False, True):
        with daemon(restricted(member)) as (address, _), service(address), peer(address) as c:
            if member:
                call(c, 'Describe')
                release(c, acquire(c))
            forbidden = [('Grant','()',()), ('Observe','()',()), ('Restart','()',())]
            if not member:
                forbidden += [('Describe','()',()), ('Acquire','(ss)',('orientation','motion')),
                              ('Release','(s)',('0'*32,))]
            for args in forbidden:
                try:
                    call(c, *args)
                except GLib.Error as exc:
                    assert Gio.DBusError.get_remote_error(exc) == 'org.freedesktop.DBus.Error.AccessDenied', exc
                else:
                    raise AssertionError(args)


def pending(address):
    with peer(address) as c:
        msg = Gio.DBusMessage.new_method_call(NAME, PATH, NAME, 'Acquire')
        msg.set_body(GLib.Variant('(ss)', ('orientation','motion')))
        c.send_message(msg, Gio.DBusSendMessageFlags.NONE)
        c.flush_sync(None)
        print('sent', flush=True)
        input()


def faults():
    try:
        with daemon('<busconfig><invalid/></busconfig>'):
            raise AssertionError('bad config accepted')
    except RuntimeError as exc:
        assert 'EOF' in str(exc)
    with daemon() as (address, _), peer(address) as probe:
        for _ in range(2):
            with service(address) as proc:
                with child([sys.executable,'tests/bus_clients.py','--worker',address],
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
                    assert line(w,time.monotonic()+5,'ready').startswith(':')
                    send(w,'acquire')
                    start = time.monotonic()
                    stale = line(w,start+3,'held')
                    w.kill()
                    assert w.wait(timeout=2) == -signal.SIGKILL
                assert denied(probe,'Release','(s)',(stale,))
                proc.send_signal(signal.SIGSTOP)
                try:
                    while not os.waitpid(proc.pid, os.WUNTRACED | os.WNOHANG)[0]:
                        if time.monotonic()-start > 2:
                            raise TimeoutError('service stop')
                        time.sleep(.01)
                    with child([sys.executable,__file__,'--pending',address],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
                        assert line(w,start+4,'in-flight') == 'sent'
                        w.kill()
                        w.wait(timeout=2)
                finally:
                    proc.send_signal(signal.SIGCONT)
                handles = [acquire(probe) for _ in range(64)]
                assert time.monotonic()-start < 5
                assert denied(probe,'Acquire','(ss)',('orientation','motion'))
                for h in handles:
                    release(probe,h)
                acquire(probe)  # shutdown with a lease
    with daemon() as (address, bus), service(address) as proc, peer(address) as c:
        acquire(c)
        bus.terminate()
        assert bus.wait(timeout=4)==0
        assert proc.wait(timeout=5) == 0
        deadline = time.monotonic()+2
        while not c.is_closed():
            if time.monotonic() > deadline:
                raise TimeoutError("client did not observe daemon exit")
            time.sleep(.01)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    if sys.argv[1:2] == ['--pending']:
        pending(sys.argv[2])
    elif sys.argv[1:] == ['policy']:
        policy()
    else:
        faults()
