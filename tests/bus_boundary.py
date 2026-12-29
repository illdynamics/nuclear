"""Gio variants plus a local dispatch recorder. This does not start a bus."""
from unittest.mock import Mock
from nuclear.bus import Endpoint, GLib, NAME, PATH
from nuclear.broker import fixture

clock = [0]
conn = Mock()
broker = fixture(clock=lambda:clock[0])
service = Endpoint(conn, broker)
a,b = ':1.200',':1.201'


def invoke(peer, method, signature='()', args=(), deny=False):
    reply = Mock()
    service.dispatch(conn,peer,PATH,NAME,method,GLib.Variant(signature,args),reply)
    assert reply.return_dbus_error.called == deny
    if not deny:
        return reply.return_value.call_args.args[0].unpack()


def acquire(peer):
    return invoke(peer,'Acquire','(ss)',('orientation','motion'))[0]


invoke('spoof','Describe',deny=True)
invoke(a,'Acquire','(ss)',('orientation','motion\u202e'),True)
invoke(a,'Acquire','(sss)',('orientation','motion',b),True)
invoke(a,'Other',deny=True)
key = acquire(a)
other = acquire(b)
invoke(b,'Release','(s)',(key,),True)
assert broker.access(a,key)=='accel'
gone=GLib.Variant('(sss)',(a,a,''))
service.disconnected(conn,'org.freedesktop.DBus',None,None,None,gone)
assert key not in broker.leases and a not in broker.grants
assert broker.access(b,other)=='accel'
clock[0]=5
invoke(a,'Describe')
assert conn.emit_signal.call_args.args[0] == b
assert conn.emit_signal.call_args.args[-1].unpack()==(other,'expired')
assert not broker.grants
service.refresh()
assert conn.emit_signal.call_count == 1
key=acquire(a)
prior=broker.leases.copy()
broker.restart('iio')
service.reconcile(prior)
assert conn.emit_signal.call_args.args[-1].unpack()==(key,'unavailable')
assert not broker.leases
print('Gio boundary checks passed, no transport claim')

# A timer removes the last peer exactly once even after a subsequent method.
clock[0]=8
service.refresh()
key=acquire(a)
clock[0]=12.999
invoke(b,'Describe')
assert key in broker.leases
clock[0]=13
before=conn.emit_signal.call_count
service.refresh()
invoke(a,'Release','(s)',(key,),True)
assert conn.emit_signal.call_count == before+1
assert not broker.leases and not broker.grants
# Verify disconnect immediately frees capacity at a fixed clock.
held=[acquire(a) for _ in range(63)]
last=acquire(b)
invoke(a,'Acquire','(ss)',('orientation','rotation'),True)
service.disconnected(conn,'org.freedesktop.DBus',None,None,None,GLib.Variant('(sss)',(b,b,'')))
fresh=acquire(':1.202')
assert len(broker.leases)==64 and last not in broker.leases
invoke(b,'Release','(s)',(fresh,),True)
invoke(':1.202','Release','(s)',(fresh,))
service.disconnected(conn,'org.freedesktop.DBus',None,None,None,gone)
assert not broker.grants and not broker.leases
print('Fixed-clock saturation, disconnect and timer expiry passed')
