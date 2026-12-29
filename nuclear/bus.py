"""Optional session-bus demo. Only synthetic motion is granted, never a device FD."""
import json
from gi.repository import Gio, GLib
from . import ROOT
from .broker import fixture, Request, Grant, Refused

NAME = 'org.nuxel.Hardware1'
PATH = '/org/nuxel/Hardware1'


def serve():
    b = fixture()
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    loop = GLib.MainLoop()
    xml = (ROOT / 'nuclear/hardware1.xml').read_text()
    info = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]

    def method(conn, sender, path, interface, name, params, invocation):
        try:
            if name == 'Describe':
                view = {'synthetic': True, 'operations': b.describe(sender)}
                result = GLib.Variant('(s)', (json.dumps(view),))
            elif name == 'Acquire':
                op, purpose = params.unpack()
                if op != 'orientation' or len(purpose) > 80 or len(b.leases) >= 64:
                    raise Refused('denied')
                lease = b.acquire(sender, Request(op, ('accel',), purpose, seconds=5))
                result = GLib.Variant('(s)', (lease.handle,))
            else:
                b.release(sender, params.unpack()[0])
                result = GLib.Variant('()', ())
            invocation.return_value(result)
        except Refused as exc:
            invocation.return_dbus_error(NAME + '.Error.Refused', str(exc))
        finally:
            if not any(l.caller == sender for l in b.leases.values()):
                b.grants.pop(sender, None)

    def dispatch(conn, sender, *args):
        if sender not in b.grants:
            b.grant(sender, Grant(frozenset(['motion']), frozenset(['accel'])))
        method(conn, sender, *args)

    def disconnected(conn, sender, path, interface, signal, params):
        peer, _, new = params.unpack()
        if not new and peer in b.grants:
            b.grant(peer, None)

    def refresh():
        previous = b.leases.copy()
        b.observe('iio', True, 90, 1)
        for key in previous.keys() - b.leases.keys():
            caller = previous[key].caller
            bus.emit_signal(caller, PATH, NAME, 'Revoked',
                            GLib.Variant('(ss)', (key, 'expired')))
            if not any(l.caller == caller for l in b.leases.values()):
                b.grants.pop(caller, None)
        return True

    bus.register_object(PATH, info, dispatch, None, None)
    bus.signal_subscribe('org.freedesktop.DBus', 'org.freedesktop.DBus', 'NameOwnerChanged',
                         '/org/freedesktop/DBus', None, Gio.DBusSignalFlags.NONE, disconnected)
    Gio.bus_own_name_on_connection(bus, NAME, Gio.BusNameOwnerFlags.DO_NOT_QUEUE,
                                   None, lambda *_: loop.quit())
    GLib.timeout_add(200, refresh)
    loop.run()


if __name__ == '__main__':
    serve()
