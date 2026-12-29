"""Serialized in-service policy engine for synthetic trials. No device handles."""
from dataclasses import dataclass
from math import isfinite
import time
from threading import RLock
from functools import wraps
from uuid import uuid4

from . import ROOT
from .profiles import read, require, resolve

# Closed allowlist. Authentication, keys, payment and radio are outside this model.
OPERATIONS = {
    'location': 'location', 'orientation': 'motion', 'motion.estimate': 'motion',
    'camera.preview': 'camera', 'audio.process': 'microphone',
    'video.decode': 'media', 'inference.local': 'inference',
}


class Refused(Exception):
    """Reason suitable for returning to a client."""


@dataclass(frozen=True)
class Grant:
    permissions: frozenset
    sources: frozenset


@dataclass(frozen=True)
class Request:
    operation: str
    sources: tuple
    purpose: str
    minimum: int = 0
    seconds: int = 30
    prefer: str = ''
    capability: str = ''
    output: str = ''
    max_energy: int | None = None


@dataclass(frozen=True)
class Lease:
    handle: str
    caller: str
    request: Request
    provider: str
    expires: float
    generation: int


@dataclass(frozen=True)
class Observation:
    valid: bool
    quality: int
    energy: float
    time: float


def serialized(method):
    @wraps(method)
    def locked(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)
    return locked


class Broker:
    """Use one event loop. Portal identity, grants and monitor data are trusted inputs."""
    def __init__(self, board='lab/alpha', mode='selective', clock=time.monotonic):
        profile = resolve(board)
        require(profile['board']['kind'] == 'lab', 'only synthetic profiles may run')
        require(mode in ('lean', 'selective', 'adaptive'), 'bad plan')
        self.ps = profile['providers']
        self.clock, self.mode = clock, mode
        self.grants, self.leases, self.observations = {}, {}, {}
        self.ready = frozenset()
        self.offline = True
        self.gnss = self.location = self.thermal = False
        self.generation, self.events = 0, []
        self.reasons = {}
        self.lock = RLock()
        self.cooldown, self.failures, self.switch_after = {}, {}, {}
        self.chains = {n: tuple(self._chain(n)) for n in self.ps}

    @serialized
    def grant(self, caller, grant):
        if grant is None:
            self.grants.pop(caller, None)
        else:
            require(type(grant) is Grant and type(grant.permissions) is frozenset and
                    type(grant.sources) is frozenset, 'immutable grant required')
            self.grants[caller] = grant
        self.tick()

    @serialized
    def update(self, *, ready=None, offline=None, gnss=None, location=None, thermal=None):
        changes = dict(offline=offline, gnss=gnss, location=location, thermal=thermal)
        require(all(v is None or type(v) is bool for v in changes.values()), 'invalid toggle')
        if ready is not None:
            new = frozenset(ready)
            removed = self.ready - new
            for name,p in self.ps.items():
                if (removed.intersection(p['requires']) or
                        (p['any_of'] and new.isdisjoint(p['any_of'])) or
                        ('usb_host' in removed and p['axes'][1] == 'C4')):
                    self.observations.pop(name, None)
            self.ready = new
        for k, v in changes.items():
            if v is not None:
                setattr(self, k, v)
        self.tick()

    @serialized
    def observe(self, name, valid, quality, energy):
        require(name in self.ps, 'unknown provider')
        self.tick()  # A late heartbeat cannot revive an expired session.
        ok = (valid is True and type(quality) is int and 0 <= quality <= 100 and
              ((type(energy) is int and energy.bit_length() <= 64) or
               (type(energy) is float and isfinite(energy))) and energy >= 0)
        if not ok:
            self.failure(name)
        elif self.clock() >= self.cooldown.get(name, 0):
            self.failures.pop(name, None)
        else:
            return
        self.observations[name] = Observation(ok, quality if ok else 0,
                                              energy if ok else 0, self.clock())
        self.tick()

    def _chain(self, name, seen=None):
        if seen is None:
            seen = set()
        if name not in seen:
            seen.add(name)
            yield name
            for link in self.ps[name]['inputs']:
                yield from self._chain(link['provider'], seen)

    def _check(self, caller, req, name, ignore=None):
        p = self.ps[name]
        g = self.grants.get(caller)
        if (not g or req.operation not in OPERATIONS or OPERATIONS[req.operation] not in g.permissions
                or p['source'] not in req.sources or p['source'] not in g.sources):
            return 'denied'
        if (req.capability and p['axes'][1] != req.capability) or (req.output and p['output'] != req.output):
            return 'unavailable'
        now = self.clock()
        energy = 0
        for stage in self.chains[name]:
            s = self.ps[stage]
            if not g.permissions.issuperset(s['permissions']) or s['source'] not in g.sources:
                return 'denied'
            if s['network'] and (self.offline or 'internet' not in g.permissions):
                return 'denied'
            if s['operation'] == 'location' and (not self.location or
                    (s['source'] in ('gnss', 'usb') and not self.gnss)):
                return 'denied'
            if s['axes'][1] == 'C4' and ('usb_host' not in self.ready or 'usb' not in g.permissions):
                return 'unavailable'
            if (s['high_load'] or s['operation'] in ('camera.preview','video.decode',
                    'audio.process','inference.local')) and not self.thermal:
                return 'unavailable'
            if (not self.ready.issuperset(s['requires']) or
                    (s['any_of'] and self.ready.isdisjoint(s['any_of']))):
                return 'unavailable'
            o = self.observations.get(stage)
            if not o or not o.valid or not 0 <= now - o.time < 10:
                return 'unavailable'
            energy += o.energy
            if req.max_energy is not None and energy > req.max_energy:
                return 'unavailable'
            if o.quality < req.minimum:
                return 'insufficient_quality'
            if now < self.cooldown.get(stage, 0):
                return 'unavailable'
            for lease in self.leases.values():
                if lease.handle == ignore:
                    continue
                for other in self.chains[lease.provider]:
                    if s['resource'] != self.ps[other]['resource']:
                        continue
                    # Only the single hub owner may multiplex logical subscribers.
                    if s['resource'] != 'hub' or (s['operation'] == self.ps[other]['operation']
                                                   and stage != other):
                        return 'busy'
        return None

    def _choices(self, caller, req):
        if (type(req) is not Request or type(req.operation) is not str or
                type(req.purpose) is not str or len(req.purpose) > 256 or not req.purpose.isprintable() or
                type(req.sources) is not tuple or len(req.sources) > 32 or
                any(type(x) is not str or len(x) > 128 for x in (*req.sources,req.output,req.capability,req.prefer)) or
                (req.max_energy is not None and (type(req.max_energy) is not int or
                                                 req.max_energy < 0 or req.max_energy.bit_length() > 64)) or
                req.operation not in OPERATIONS or not req.purpose.strip() or
                not req.sources or
                type(req.minimum) is not int or not 0 <= req.minimum <= 100 or
                type(req.seconds) is not int or not 1 <= req.seconds <= 300):
            raise Refused('denied')
        pool = sorted((n for n, p in self.ps.items() if p['operation'] == req.operation),
                      key=lambda n: (self.ps[n]['priority'], n))
        if self.mode == 'lean':
            pool = pool[:1]
        errors = {n: self._check(caller, req, n) for n in pool}
        eligible = [n for n in pool if not errors[n]]
        if not eligible:
            for reason in ('busy', 'insufficient_quality', 'unavailable', 'denied'):
                if reason in errors.values():
                    raise Refused(reason)
            raise Refused('unavailable')
        return sorted(eligible, key=lambda n: (
            self.ps[n]['source'] != req.prefer,
            sum(self.observations[i].energy for i in self._chain(n)),
            self.ps[n]['priority'], n))

    @serialized
    def describe(self, caller):
        self.tick()
        result = {}
        for op in OPERATIONS:
            grant = self.grants.get(caller)
            if not grant:
                continue
            try:
                names = self._choices(caller, Request(op, tuple(grant.sources), 'discovery'))
                result[op] = [dict(source=self.ps[n]['source'],
                                   capability=self.ps[n]['axes'][1],
                                   quality=self.observations[n].quality) for n in names]
            except Refused:
                continue
        return result

    @serialized
    def acquire(self, caller, req):
        self.tick()
        if len(self.leases) >= 64:
            raise Refused('busy')
        name = self._choices(caller, req)[0]
        self.generation += 1
        lease = Lease(uuid4().hex, caller, req, name, self.clock()+req.seconds, self.generation)
        self.leases[lease.handle] = lease
        reason = self._check(caller, req, name, lease.handle)
        if reason:
            self._drop(lease, reason)
            raise Refused(reason)
        return lease

    def _drop(self, lease, reason):
        self.leases.pop(lease.handle)
        self.switch_after.pop(lease.handle, None)
        self.events.append((lease.generation, reason))
        del self.events[:-128]
        # Bounded map from generation to revocation reason, used by the D-Bus
        # endpoint to explain a signal even when the ring buffer has wrapped.
        self.reasons[lease.generation] = reason
        # Evict in revocation order. An old generation may have just expired.
        if len(self.reasons) > 256:
            del self.reasons[next(iter(self.reasons))]

    @serialized
    def tick(self):
        for lease in list(self.leases.values()):
            reason = 'expired' if self.clock() >= lease.expires else self._check(
                lease.caller, lease.request, lease.provider, lease.handle)
            if reason:
                self._drop(lease, reason)

    @serialized
    def access(self, caller, handle, generation=None):
        self.tick()
        l = self.leases.get(handle)
        if not l or l.caller != caller or (generation is not None and (type(generation) is not int or generation != l.generation)):
            raise Refused('revoked')
        return self.ps[l.provider]['source']

    @serialized
    def release(self, caller, handle):
        l = self.leases.get(handle)
        if l and l.caller == caller:
            self._drop(l, 'released')

    @serialized
    def cancel(self, caller, handle, generation):
        require(type(generation) is int, 'generation required')
        self.access(caller, handle, generation)
        self.release(caller, handle)

    @serialized
    def failure(self, name):
        require(name in self.ps, 'unknown provider')
        count = self.failures[name] = min(3, self.failures.get(name, 0)+1)
        self.observations.pop(name, None)
        self.cooldown[name] = self.clock() + (2, 4, 30)[count-1]
        self.tick()

    @serialized
    def restart(self, name):
        require(name in self.ps, 'unknown provider')
        self.observations.pop(name, None)
        self.cooldown[name] = max(self.cooldown.get(name, 0), self.clock() + 2)
        self.tick()

    @serialized
    def reconsider(self, caller, handle):
        """Explicit adaptive refresh. Old handle dies before any replacement is returned."""
        self.access(caller, handle)
        l = self.leases[handle]
        if self.mode != 'adaptive' or l.request.operation not in ('location','video.decode'):
            raise Refused('denied')
        if self.clock() < self.switch_after.get(handle, 0):
            raise Refused('cooldown')
        from dataclasses import replace
        left = int(l.expires - self.clock())
        if left < 1:
            raise Refused('expired')
        self.release(caller, handle)
        new = self.acquire(caller, replace(l.request, seconds=left))
        new = replace(new, expires=min(l.expires, new.expires))
        self.leases[new.handle] = new
        self.switch_after[new.handle] = self.clock()+2
        return new


def fixture(board='lab/alpha', mode='selective', clock=time.monotonic):
    broker = Broker(board, mode, clock)
    live = read(ROOT / 'examples/live.json')
    require(live['kind'] == 'synthetic' and live['schema'] == 'nuclear.observations/v1',
            'invalid lab observations')
    broker.update(ready=live['ready'], offline=False, location=True, gnss=True, thermal=True)
    # A lab board can opt into a subset of the shared replay providers.
    for name in sorted(broker.ps):
        if name in live['observations']:
            broker.observe(name, **live['observations'][name])
    return broker
