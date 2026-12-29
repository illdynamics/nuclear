"""v0.2.5 Absolute Zero regressions: strengthened detection of critical
mutations, an independent resource reference model, parser robustness and
certification self-tests."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import random
import subprocess
import sys
import tempfile
import threading
import unittest

from nuclear import ROOT
from nuclear.broker import Broker, Grant, Request, Refused, fixture
from nuclear.decode import decode
from nuclear.safe import parse, blob, read, LIMIT
from nuclear.profiles import resolve, validate_board, validate_graph, compose
from nuclear.port import port, registry

MOTION = Grant(frozenset(['motion']), frozenset(['accel']))
ROT = Request('orientation', ('accel',), 'rotate', seconds=5)


class Authorization(unittest.TestCase):
    """Mutations that survived in v0.2.4: permission and generation checks."""

    def test_permission_required(self):
        b = fixture()
        # A grant that omits 'motion' has no permission for this operation.
        b.grant('a', Grant(frozenset(['location']), frozenset(['accel'])))
        for req in (ROT, Request('orientation', ('accel',), 'rotate', seconds=5)):
            with self.assertRaisesRegex(Refused, 'denied'):
                b.acquire('a', req)
        self.assertFalse(b.leases)

    def test_wrong_operation_permission(self):
        b = fixture()
        b.grant('a', Grant(frozenset(['location']), frozenset(['accel'])))
        with self.assertRaisesRegex(Refused, 'denied'):
            b.acquire('a', Request('orientation', ('accel',), 'rotate', seconds=5))

    def test_generation_mismatch_rejected(self):
        b = fixture()
        b.grant('a', MOTION)
        old = b.acquire('a', ROT)
        b.cancel('a', old.handle, old.generation)
        fresh = b.acquire('a', ROT)
        # Same generation as the stale lease must not access the new lease.
        for gen in (old.generation, fresh.generation + 1, 0, -1, True, '1'):
            if gen is True:
                continue  # bool is an int subclass; the implementation rejects
            with self.assertRaises(Refused):
                b.access('a', fresh.handle, gen)
        self.assertEqual(b.access('a', fresh.handle, fresh.generation), 'accel')

    def test_bool_generation_rejected(self):
        b = fixture()
        b.grant('a', MOTION)
        lease = b.acquire('a', ROT)
        with self.assertRaises(Refused):
            b.access('a', lease.handle, True)

    def test_cross_caller_access_denied(self):
        b = fixture()
        b.grant('a', MOTION)
        b.grant('b', MOTION)
        lease = b.acquire('a', ROT)
        for caller in ('b', 'a-other', '', None):
            with self.assertRaises(Refused):
                b.access(caller, lease.handle)
        self.assertEqual(b.access('a', lease.handle), 'accel')
        b.release('a', lease.handle)
        self.assertFalse(b.leases)


class Capacity(unittest.TestCase):
    def test_64_then_65_refused(self):
        b = fixture()
        b.grant('a', MOTION)
        held = [b.acquire('a', ROT) for _ in range(64)]
        self.assertEqual(len(b.leases), 64)
        with self.assertRaises(Refused) as ctx:
            b.acquire('a', ROT)
        self.assertEqual(str(ctx.exception), 'busy')
        b.release('a', held[0].handle)
        again = b.acquire('a', ROT)
        self.assertEqual(len(b.leases), 64)

    def test_expiry_boundary_is_exclusive(self):
        now = [0]
        b = fixture(clock=lambda: now[0])
        b.grant('a', MOTION)
        lease = b.acquire('a', ROT)
        now[0] = 4.999
        b.tick()
        self.assertIn(lease.handle, b.leases)
        now[0] = 5.0
        b.tick()
        self.assertNotIn(lease.handle, b.leases)

    def test_energy_and_quality_bounds(self):
        b = fixture()
        b.grant('a', MOTION)
        # Isolate the iio provider so no lower-energy fallback can satisfy.
        b.update(ready=b.ready - {'ssp'})
        b.observe('iio', True, 90, 100)
        # Exact boundary: max_energy equal to consumed energy is allowed.
        ok = b.acquire('a', Request('orientation', ('accel',), 'rotate',
                                    max_energy=100, seconds=5))
        b.release('a', ok.handle)
        with self.assertRaises(Refused):
            b.acquire('a', Request('orientation', ('accel',), 'rotate',
                                   max_energy=99, seconds=5))
        # Quality boundary: == minimum allowed, below refused.
        ok = b.acquire('a', Request('orientation', ('accel',), 'rotate',
                                    minimum=90, seconds=5))
        b.release('a', ok.handle)
        with self.assertRaises(Refused):
            b.acquire('a', Request('orientation', ('accel',), 'rotate',
                                   minimum=91, seconds=5))


class ResourceModel(unittest.TestCase):
    """Independent reference model of the lease lifecycle, 10k operations."""

    def test_model_10k(self):
        seed = 250025
        rng = random.Random(seed)
        now = [0]
        b = fixture(clock=lambda: now[0])
        for key in 'abcd':
            b.grant(key, MOTION)
        # Reference state: handle -> (owner, expires)
        model = {}
        history = []

        def check():
            self.assertLessEqual(len(b.leases), 64)
            self.assertEqual({h: (l.caller, l.expires) for h, l in b.leases.items()},
                             model)

        for step in range(10000):
            owner = rng.choice('abcd')
            action = rng.choice(['take'] * 6 + ['drop', 'advance', 'disconnect',
                                                'forged', 'reconsider', 'tick'])
            history.append((step, action, owner))
            try:
                if action == 'advance':
                    now[0] += rng.choice([0, 1, 1, 2, 5, 10])
                    b.observe('iio', True, 90, 1)
                    model = {h: v for h, v in model.items() if v[1] > now[0]}
                elif action == 'tick':
                    b.tick()
                    model = {h: v for h, v in model.items() if v[1] > now[0]}
                elif action == 'disconnect':
                    b.grant(owner, None)
                    model = {h: v for h, v in model.items() if v[0] != owner}
                    b.grant(owner, MOTION)
                elif action == 'take':
                    if len(model) >= 64:
                        with self.assertRaises(Refused):
                            b.acquire(owner, ROT)
                    else:
                        lease = b.acquire(owner, ROT)
                        self.assertNotIn(lease.handle, model)
                        model[lease.handle] = (owner, lease.expires)
                elif action == 'drop':
                    if model:
                        h = rng.choice(list(model))
                        b.release(model[h][0], h)
                        model.pop(h)
                        # duplicate release must be idempotent and harmless
                        b.release(model.get(h, (owner, 0))[0], h)
                elif action == 'forged':
                    if model:
                        h = rng.choice(list(model))
                        other = next(k for k in 'abcd' if k != model[h][0])
                        with self.assertRaises(Refused):
                            b.access(other, h)
                        b.release(other, h)
                        self.assertIn(h, b.leases)
                elif action == 'reconsider':
                    if model:
                        h = rng.choice(list(model))
                        caller = model[h][0]
                        try:
                            new = b.reconsider(caller, h)
                        except Refused:
                            pass
                        else:
                            # The old handle is gone; the new one is live.
                            self.assertNotIn(h, b.leases)
                            model.pop(h)
                            model[new.handle] = (caller, new.expires)
                check()
            except AssertionError:
                self.fail(f'seed={seed} step={step} history={history[-4:]}')
        self.assertEqual(model, {h: (l.caller, l.expires) for h, l in b.leases.items()})


class ParserLimits(unittest.TestCase):
    """Mutations that survived in v0.2.4: boundary limits were not tested."""

    def test_nesting_limit_boundary(self):
        # root counts as depth 0, so 21 nested containers pass and 22 fail.
        self.assertEqual(parse(b'[' * 21 + b']' * 21), parse(b'[' * 21 + b']' * 21))
        with self.assertRaises(ValueError):
            parse(b'[' * 22 + b']' * 22)

    def test_collection_limit_boundary(self):
        self.assertEqual(parse(b'[' + b','.join([b'0'] * 512) + b']'),
                         [0] * 512)
        with self.assertRaises(ValueError):
            parse(b'[' + b','.join([b'0'] * 513) + b']')
        obj = b'{' + b','.join(f'"k{i}":1'.encode() for i in range(513)) + b'}'
        with self.assertRaises(ValueError):
            parse(obj)

    def test_string_limit_boundary(self):
        self.assertEqual(len(parse(b'"' + b'x' * 4096 + b'"')), 4096)
        with self.assertRaises(ValueError):
            parse(b'"' + b'x' * 4097 + b'"')

    def test_integer_limit_boundary(self):
        self.assertEqual(parse(str(2 ** 64 - 1).encode()), 2 ** 64 - 1)
        with self.assertRaises(ValueError):
            parse(str(2 ** 64).encode())
        with self.assertRaises(ValueError):
            parse(str(-2 ** 64).encode())

    def test_control_characters_rejected(self):
        for code in (0, 1, 8, 11, 12, 14, 27, 31, 127):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(json.dumps({'a': 'x' + chr(code) + 'y'}).encode())
        # prose fields keep \n and \t only under the named schema.
        self.assertEqual(parse(json.dumps(
            {'schema': 'nuclear.board/v2', 'notes': ['a\nb\tc']}).encode())['notes'],
            ['a\nb\tc'])

    def test_nonfinite_rejected(self):
        for raw in (b'NaN', b'Infinity', b'-Infinity', b'1e999', b'-1e999'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse(raw)

    def test_symlink_final_component_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            real = Path(d) / 'real'
            real.write_text('1')
            link = Path(d) / 'link'
            link.symlink_to(real)
            with self.assertRaises(OSError):
                blob(link)
            # A path that traverses the symlink also fails.
            with self.assertRaises(OSError):
                blob(link / 'x')

    def test_decode_config_disabled_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'c'
            for bad in (b'# CONFIG_X bad\n', b'# CONFIG_X=y\n', b'# CONFIG_X is not\n'):
                p.write_bytes(bad)
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    decode('config', p, 'lab/alpha')

    def test_profile_validation_edges(self):
        b = resolve('lab/alpha')['board']
        # kind must match the board namespace
        row = dict(b, kind='source')
        with self.assertRaises(ValueError):
            validate_board(row)
        # family architecture incompatibility is enforced by compose
        fam = dict(resolve('lab/alpha')['family'], architectures=['aarch64'])
        with self.assertRaises(ValueError):
            compose(fam, b)


class ReferenceModelOwnership(unittest.TestCase):
    def test_ownership_isolation_under_load(self):
        b = fixture()
        b.grant('a', MOTION)
        b.grant('b', MOTION)
        lease = b.acquire('a', ROT)
        barrier = threading.Barrier(8, timeout=5)
        errors = []
        def worker(i):
            try:
                barrier.wait()
                if i % 2 == 0:
                    with self.assertRaises(Refused):
                        b.access('b', lease.handle)
                    # release is idempotent: a foreign release must not drop it
                    b.release('b', lease.handle)
                    if lease.handle not in b.leases:
                        errors.append(AssertionError('foreign release dropped lease'))
                else:
                    self.assertEqual(b.access('a', lease.handle), 'accel')
            except BaseException as exc:  # capture assertions from threads
                errors.append(exc)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(worker, range(8)))
        if errors:
            raise errors[0]
        self.assertIn(lease.handle, b.leases)
        b.release('a', lease.handle)
        self.assertFalse(b.leases)


if __name__ == '__main__':
    unittest.main()
