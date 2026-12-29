"""Private session demo. Every decision is keyed by the bus-assigned unique name."""
import json
import signal
from gi.repository import Gio, GLib
from . import ROOT
from .broker import fixture, Request, Grant, Refused

NAME = 'org.nuxel.Hardware1'
PATH = '/org/nuxel/Hardware1'
GRANT = Grant(frozenset(['motion']), frozenset(['accel']))


class Endpoint:
    def __init__(self, connection, broker):
        self.bus = connection
        self.b = broker

    def reconcile(self, previous, silent=()):
        """Any call can run tick, including Describe and grant changes."""
        active = {lease.caller for lease in self.b.leases.values()}
        for peer in set(self.b.grants) - active:
            # A peer with no live lease may keep an explicit grant until the
            # next call, but a peer that disconnected entirely must be gone:
            # the NameOwnerChanged handler removes it, and the bus knows its
            # unique name is no longer reachable.
            self.b.grants.pop(peer, None)
        reasons = dict(self.b.events)
        reasons.update(self.b.reasons)
        for key in previous.keys() - self.b.leases.keys():
            lease = previous[key]
            if lease.caller in silent or reasons.get(lease.generation) == 'released':
                continue
            try:
                self.bus.emit_signal(lease.caller, PATH, NAME, 'Revoked',
                    GLib.Variant('(ss)', (key, reasons.get(lease.generation, 'revoked'))))
            except GLib.Error:
                # The transport may already be gone. Ownership was revoked first.
                continue

    def dispatch(self, conn, sender, path, interface, name, params, invocation):
        previous = self.b.leases.copy()
        try:
            if (conn != self.bus or not sender or not Gio.dbus_is_unique_name(sender)
                    or path != PATH or interface != NAME):
                raise Refused('denied')
            signatures = {'Describe':'()', 'Acquire':'(ss)', 'Release':'(s)'}
            if name not in signatures or params.get_type_string() != signatures[name]:
                raise Refused('invalid request')
            if sender not in self.b.grants:
                self.b.grant(sender, GRANT)
            self.b.tick()
            if name == 'Describe':
                view = {'synthetic': True, 'operations': self.b.describe(sender)}
                result = GLib.Variant('(s)', (json.dumps(view,sort_keys=True),))
            elif name == 'Acquire':
                op, purpose = params.unpack()
                if op != 'orientation' or len(purpose) > 80:
                    raise Refused('denied')
                lease = self.b.acquire(sender, Request(op, ('accel',), purpose, seconds=5))
                result = GLib.Variant('(s)', (lease.handle,))
            else:
                handle, = params.unpack()
                if len(handle) != 32:
                    raise Refused('invalid handle')
                self.b.access(sender, handle)
                self.b.release(sender, handle)
                result = GLib.Variant('()', ())
            invocation.return_value(result)
        except Refused as exc:
            invocation.return_dbus_error(NAME + '.Error.Refused', str(exc))
        finally:
            self.reconcile(previous)

    def disconnected(self, conn, sender, path, interface, signal_name, params):
        peer, old, new = params.unpack()
        if (sender == 'org.freedesktop.DBus' and Gio.dbus_is_unique_name(peer)
                and old == peer and not new and peer in self.b.grants):
            previous = self.b.leases.copy()
            self.b.grant(peer, None)
            self.reconcile(previous, (peer,))

    def refresh(self):
        previous = self.b.leases.copy()
        self.b.observe('iio', True, 90, 1)
        self.reconcile(previous)
        return True


def serve():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    bus.set_exit_on_close(False)
    endpoint = Endpoint(bus, fixture())
    loop = GLib.MainLoop()
    bus.connect('closed', lambda *_: loop.quit())
    xml = (ROOT / 'nuclear/hardware1.xml').read_text()
    info = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
    obj = bus.register_object(PATH, info, endpoint.dispatch, None, None)
    sub = bus.signal_subscribe('org.freedesktop.DBus', 'org.freedesktop.DBus', 'NameOwnerChanged',
                               '/org/freedesktop/DBus', None, Gio.DBusSignalFlags.NONE,
                               endpoint.disconnected)
    owner = Gio.bus_own_name_on_connection(bus, NAME, Gio.BusNameOwnerFlags.DO_NOT_QUEUE,
                                           None, lambda *_: loop.quit())
    timer = GLib.timeout_add(200, endpoint.refresh)
    stop = GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM,
                                lambda: (loop.quit(), True)[1])
    interrupt = GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT,
                                     lambda: (loop.quit(), True)[1])
    try:
        loop.run()
    finally:
        GLib.source_remove(stop)
        GLib.source_remove(interrupt)
        if isinstance(timer, int):
            GLib.source_remove(timer)
        bus.signal_unsubscribe(sub)
        bus.unregister_object(obj)
        if isinstance(owner, int):
            Gio.bus_unown_name(owner)
        for peer in list(endpoint.b.grants):
            endpoint.b.grant(peer, None)


if __name__ == '__main__':
    serve()
