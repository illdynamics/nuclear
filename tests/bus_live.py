"""One real private-bus trial. Run only through make bus-test."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from nuclear.bus import Gio, GLib, NAME, PATH

ADDRESS = os.environ['DBUS_SESSION_BUS_ADDRESS']
FLAGS = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION


@contextmanager
def client():
    c = Gio.DBusConnection.new_for_address_sync(ADDRESS,FLAGS,None,None)
    c.set_exit_on_close(False)
    try:
        yield c
    finally:
        if not c.is_closed():
            c.close_sync(None)


@contextmanager
def running():
    process = subprocess.Popen([sys.executable,'-m','nuclear.bus'])
    try:
        subprocess.run(['gdbus','wait','--session','--timeout','5',NAME],check=True,timeout=7)
        assert process.poll() is None
        yield
    finally:
        process.terminate()
        try:
            assert process.wait(timeout=3)==0
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise


def call(c,method,signature='()',args=(),interface=NAME):
    return c.call_sync(NAME,PATH,interface,method,GLib.Variant(signature,args),
                       None,Gio.DBusCallFlags.NONE,2500,None).unpack()


def owner(c):
    return c.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus',
                       'org.freedesktop.DBus','GetNameOwner',GLib.Variant('(s)',(NAME,)),
                       None,Gio.DBusCallFlags.NONE,2000,None).unpack()[0]


def denied(c,method,signature,args):
    try:
        call(c,method,signature,args)
    except GLib.Error as exc:
        remote=Gio.DBusError.get_remote_error(exc)
        expected = NAME+'.Error.Refused'
        if method=='Missing':
            expected='org.freedesktop.DBus.Error.UnknownMethod'
        elif method=='Acquire' and signature!='(ss)':
            expected='org.freedesktop.DBus.Error.InvalidArgs'
        assert remote == expected, (expected,remote,str(exc))
    else:
        raise AssertionError('unexpected success '+method)


def acquire(c):
    return call(c,'Acquire','(ss)',('orientation','rotation'))[0]


def release(c,h):
    assert call(c,'Release','(s)',(h,))==()


def expiry(a,b):
    trusted=owner(a)
    loop=GLib.MainLoop()
    signals=[]
    lookalikes=[]
    def received(conn,sender,path,iface,member,params):
        signals.append((conn,sender,params.unpack()))
        loop.quit()
    def witness(conn,sender,path,iface,member,params):
        lookalikes.append(sender)
    subscriptions=[(c,c.signal_subscribe(trusted,NAME,'Revoked',PATH,None,
                    Gio.DBusSignalFlags.NONE,received)) for c in (a,b)]
    subscriptions.append((a,a.signal_subscribe(b.get_unique_name(),NAME,'Revoked',PATH,None,
                         Gio.DBusSignalFlags.NONE,witness)))
    try:
        handle=acquire(a)
        b.emit_signal(a.get_unique_name(),PATH,NAME,'Revoked',GLib.Variant('(ss)',(handle,'expired')))
        b.flush_sync(None)
        # Issue a real request just before the expiry boundary. Timer-driven
        # and call-driven removal are covered deterministically in bus_boundary.
        requests=[]
        def near_expiry():
            denied(b,"Release","(s)",(handle,))
            requests.append(call(b,'Describe'))
            return False
        GLib.timeout_add(4900,near_expiry)
        timeout=GLib.timeout_add(7500,lambda: (loop.quit(),False)[1])
        loop.run()
        if signals:
            GLib.source_remove(timeout)
        denied(a,'Release','(s)',(handle,))
        release(a,acquire(a))
        assert owner(a)==trusted
        ctx=GLib.MainContext.default()
        while ctx.pending():
            ctx.iteration(False)
        assert requests and lookalikes==[b.get_unique_name()]
        assert signals==[(a,trusted,(handle,'expired'))],signals
    finally:
        for c,sub in subscriptions:
            c.signal_unsubscribe(sub)


def capacity(a,b):
    start=time.monotonic()
    with client() as vanished:
        previous=vanished.get_unique_name()
        old=acquire(vanished)
        held=[acquire(a) for _ in range(63)]
        denied(b,'Acquire','(ss)',('orientation','rotation'))
    with client() as fresh:
        assert fresh.get_unique_name()!=previous
        new=acquire(fresh)
        assert time.monotonic()-start < 5, 'capacity could have returned by expiry'
        denied(fresh,'Release','(s)',(old,))
        release(fresh,new)
    for h in held:
        release(a,h)


def crashed_client(a):
    # Process exit without Close or Release. Capture the old connection name.
    result=subprocess.run([sys.executable,__file__,'--vanish'],text=True,
                          capture_output=True,timeout=4,check=True)
    identity,handle=result.stdout.strip().split()
    assert identity!=a.get_unique_name()
    denied(a,'Release','(s)',(handle,))


def trial():
    with client() as a,client() as b:
        assert a.get_unique_name()!=b.get_unique_name()
        with running():
            first_owner=owner(a)
            # A second DO_NOT_QUEUE service must lose its name request and exit.
            contender=subprocess.run([sys.executable,'-m','nuclear.bus'],timeout=4)
            assert contender.returncode==0 and owner(a)==first_owner
            xml,=call(a,'Introspect',interface='org.freedesktop.DBus.Introspectable')
            interface=ET.fromstring(xml).find(f"interface[@name='{NAME}']")
            assert {m.get('name') for m in interface.findall('method')}=={'Describe','Acquire','Release'}
            actual={m.get('name'):tuple((arg.get('direction','in'),arg.get('type'))
                    for arg in m.findall('arg')) for m in interface.findall('method')}
            assert actual=={'Describe':(('out','s'),),'Acquire':(('in','s'),('in','s'),('out','s')),
                            'Release':(('in','s'),)}
            assert [v.get('type') for v in interface.find("signal[@name='Revoked']").findall('arg')]==['s','s']
            view=json.loads(call(a,'Describe')[0])
            assert view['synthetic'] and view['operations']['orientation'][0]['source']=='accel'
            for method,sig,args in [
                ('Missing','()',()),('Acquire','(i)',(7,)),
                ('Acquire','(sss)',('orientation','rotation',b.get_unique_name())),
                ('Acquire','(ss)',('location','maps')),('Acquire','(ss)',('orientation',' ')),
                ('Acquire','(ss)',('orientation','x'*81)),('Release','(s)',('invalid',))]:
                denied(a,method,sig,args)
            with ThreadPoolExecutor(2) as pool:
                for _ in range(3):
                    x,y=pool.map(acquire,(a,b))
                    assert x!=y
                    denied(b,'Release','(s)',(x,))
                    assert list(pool.map(release,(a,b),(x,y))) == [None,None]
                    denied(a,'Release','(s)',(x,))
            crashed_client(a)
            capacity(a,b)
            expiry(a,b)
            stale=acquire(a)
        present,=a.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus',
                             'org.freedesktop.DBus','NameHasOwner',GLib.Variant('(s)',(NAME,)),
                             None,Gio.DBusCallFlags.NONE,2000,None).unpack()
        assert not present
        with running():
            assert owner(a)!=first_owner
            new=acquire(b)
            denied(a,'Release','(s)',(stale,))
            release(b,new)
    print('Private Gio trial passed including restart, disconnect, concurrency and unicast expiry')


if __name__=='__main__':
    if sys.argv[1:]==['--vanish']:
        with client() as peer:
            print(peer.get_unique_name(),acquire(peer),flush=True)
            os._exit(0)
    trial()
