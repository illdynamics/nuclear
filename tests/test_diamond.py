"""Reproducible hostile inputs and model checks for the generic service."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import random
import tempfile
import threading
import unittest

from nuclear import ROOT
from nuclear.broker import Grant, Request, Refused, fixture
from nuclear.safe import parse, blob, LIMIT
from nuclear.decode import decode

MOTION = Grant(frozenset(['motion']), frozenset(['accel']))
ROT = Request('orientation', ('accel',), 'rotate', seconds=5)


class Inputs(unittest.TestCase):
    def test_bad_json(self):
        for data in (b'', b'\xff', b'"\\udfff"', b'"\\u0000"', b'"\\u2028"',
                     b'{"a":1,"\\u0061":2}', b'1e999', b'NaN', b'['*2000+b']'*2000,
                     b'{"schema":"nuclear.board/v2","notes":["a\\u202eb"]}',
                     str(2**64).encode(), b'"'+b'x'*4097+b'"', b' '*LIMIT+b'1'):
            with self.subTest(data=data[:40]), self.assertRaises(ValueError):
                parse(data)
        self.assertEqual(parse(str(2**64-1).encode()), 2**64-1)

    def test_manifest(self):
        board = json.loads((ROOT/'devices/lab/alpha.json').read_bytes())
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'input'
            for v in [None, [], {}, dict(board,board=5), dict(board,family=[]),
                      dict(board,board='../x'), dict(board,match=True)]:
                p.write_text(json.dumps(v))
                with self.subTest(v=repr(v)[:40]), self.assertRaises(ValueError):
                    decode('manifest',p,'lab/alpha')
            with self.assertRaises(ValueError):
                blob(Path(d)/'..'/'outside')
            with self.assertRaises((ValueError,OSError)):
                blob(tempfile.gettempdir())
            self.assertEqual(list(Path(d).iterdir()),[p])

    def test_roundtrip_mutations(self):
        seed = 240471
        rng = random.Random(seed)
        for i in range(1500):
            v = {'id':rng.randrange(2**64),'a':[None,True,chr(rng.randrange(32,127))]}
            raw = bytearray(json.dumps(v).encode())
            self.assertEqual(parse(raw),v)
            for _ in range(rng.randrange(1,5)):
                raw[rng.randrange(len(raw))] = rng.randrange(256)
            with self.subTest(seed=seed,index=i,data=raw.hex()):
                try:
                    value = parse(raw)
                except ValueError:
                    continue
                self.assertEqual(parse(json.dumps(value,allow_nan=False).encode()),value)


class Invariants(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.b = fixture(clock=lambda:self.now)
        for key in 'abc':
            self.b.grant(key,MOTION)

    def test_invalid_observation(self):
        self.b.acquire('a',ROT)
        self.b.observe('iio',True,90,10**500)
        self.assertFalse(self.b.leases)
        self.assertFalse(self.b.observations['iio'].valid)

    def test_provider_lifecycle(self):
        b = self.b
        b.update(ready=b.ready-{'ssp'})  # isolate IIO from the valid fallback
        old = b.acquire('a',ROT)
        b.failure('iio')
        b.restart('iio')
        b.observe('iio',True,90,1)
        with self.assertRaises(Refused):
            b.acquire('a',ROT)
        self.assertFalse(b.leases)
        self.now = 2
        b.observe('iio',True,90,1)
        live = b.acquire('a',ROT)
        self.assertNotEqual(old.handle,live.handle)
        for operation in (b.access,b.reconsider):
            with self.assertRaises(Refused):
                operation('b',live.handle)
        with self.assertRaises(Refused):
            b.cancel('b',live.handle,live.generation)
        self.assertEqual(b.access('a',live.handle),'accel')
        b.grant('a',None)
        b.grant('a',None)
        self.assertFalse(b.leases)

    def test_saturated_expiry_race(self):
        b = self.b
        old = [b.acquire('a',ROT) for _ in range(64)]
        with self.assertRaisesRegex(Refused,'busy'):
            b.acquire('b',ROT)
        self.now = 5
        barrier = threading.Barrier(3,timeout=3)
        def race(fn,*args):
            barrier.wait()
            return fn(*args)
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(race,b.tick),pool.submit(race,b.release,'a',old[0].handle),
                    pool.submit(race,b.acquire,'c',ROT)]
            results = [job.result(timeout=5) for job in jobs]
        self.assertEqual(list(b.leases.values()),[results[-1]])

    def test_model(self):
        seed = 240481
        rng = random.Random(seed)
        b = self.b
        expected = {}
        history = []
        for i in range(1200):
            owner = rng.choice('abc')
            action = rng.choice(['take']*5+['drop','advance','disconnect','foreign'])
            history.append((action,owner))
            with self.subTest(seed=seed,step=i,history=history[-12:]):
                if action == 'advance':
                    self.now += 1
                    b.observe('iio',True,90,1)
                    expected = {k:v for k,v in expected.items() if v[1]>self.now}
                elif action == 'disconnect':
                    b.grant(owner,None)
                    b.grant(owner,MOTION)
                    expected = {k:v for k,v in expected.items() if v[0]!=owner}
                elif action == 'take':
                    if len(expected)==64:
                        with self.assertRaises(Refused):
                            b.acquire(owner,ROT)
                    else:
                        h = b.acquire(owner,ROT).handle
                        self.assertNotIn(h,expected)
                        expected[h] = (owner,self.now+5)
                elif expected:
                    key = rng.choice(list(expected))
                    user = expected[key][0]
                    if action == 'drop':
                        del expected[key]
                    else:
                        user += '-forged'
                        with self.assertRaises(Refused):
                            b.access(user,key)
                    b.release(user,key)
                    b.release(user,key)
                self.assertLessEqual(len(b.leases),64)
                self.assertEqual({k:(v.caller,v.expires) for k,v in b.leases.items()},expected)
