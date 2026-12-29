"""Run Gio with a local transport double when session sockets are unavailable."""
from unittest.mock import patch, Mock
from nuclear import bus

conn = Mock()
loop = Mock()
with patch.object(bus.Gio, 'bus_get_sync', return_value=conn), \
        patch.object(bus.Gio, 'bus_own_name_on_connection'), \
        patch.object(bus.GLib, 'MainLoop', return_value=loop), \
        patch.object(bus.GLib, 'timeout_add') as timer:
    bus.serve()

path, info, dispatch, _, _ = conn.register_object.call_args.args
assert info.name == bus.NAME
def invoke(sender, name, args):
    invocation = Mock()
    dispatch(conn, sender, path, bus.NAME, name, args, invocation)
    return invocation

empty = bus.GLib.Variant('()', ())
assert 'orientation' in str(invoke(':1.1','Describe',empty).return_value.call_args)
a = invoke(':1.1','Acquire',bus.GLib.Variant('(ss)',('orientation','rotation')))
handle, = a.return_value.call_args.args[0].unpack()
assert handle
assert invoke(':1.2','Acquire',bus.GLib.Variant('(ss)',('location','maps'))).return_dbus_error.called
assert invoke(':1.1','Release',bus.GLib.Variant('(s)',(handle,))).return_value.called
assert timer.call_args.args[1]()
print('Gio in-process dispatch passed')
