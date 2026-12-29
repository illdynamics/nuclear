"""Adapter ports. Never accept plugin or credential paths from callers."""
from typing import Protocol
from .safe import require


class Portal(Protocol):
    def authenticate_peer(self, transport) -> tuple:
        """Return peer and immutable Grant from OS credentials plus portal decision."""
        ...


class Owner(Protocol):
    def begin(self, resource, generation, deadline) -> bool: ...
    def cancel(self, resource, generation, deadline) -> bool:
        """True only after producers stop, queues drain and access is revoked."""
        ...


def contract(p):
    require(p['version'] == 1, 'provider version')
    return dict(schema='nuclear.runtime/v1', declaration=p, privacy='grant every source and upstream',
                power='thermal clearance for high load, request energy budget',
                performance='minimum quality on every stage', health='valid heartbeat under 10 seconds',
                failure='revoke downstream and quarantine', cancellation='logical only, await owner drain',
                sharing='owner multiplexed' if p['resource']=='hub' else 'exclusive')


class Session:
    """Trusted service constructs one per connection. Clients receive only scoped methods."""
    def __init__(self, portal: Portal, transport, broker):
        from .broker import Grant
        peer, grant = portal.authenticate_peer(transport)
        require(peer is not None and type(grant) is Grant, 'unauthenticated peer')
        self.peer = peer
        self._key = object()
        self._broker = broker
        broker.grant(self._key, grant)

    def acquire(self, request):
        lease = self._broker.acquire(self._key, request)
        return lease.handle, lease.generation

    def cancel(self, handle, generation):
        self._broker.cancel(self._key, handle, generation)

    def disconnect(self):
        self._broker.grant(self._key, None)
