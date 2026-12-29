import unittest
from nuclear.broker import Broker, Grant, Refused, Request, fixture

ALL = Grant(frozenset('location gnss internet motion usb camera media microphone inference'.split()),
            frozenset('gnss network usb accel rear aux uvc local private'.split()))
LOC = Request('location', ('gnss','network','usb'), 'maps')
ROT = Request('orientation', ('accel',), 'rotate')


class Policy(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.b = fixture(clock=lambda: self.now)
        self.b.grant('a', ALL)
        self.b.grant('b', ALL)

    def test_eight_location_cases(self):
        for sources, fix, offline, host, master, expected in [
            ('gnss', True, False, False, False, None),
            ('gnss', False, False, False, True, None),
            ('gnss network', False, False, False, True, 'network'),
            ('network', True, True, False, True, None),
            ('gnss network', True, True, False, True, 'gnss'),
            ('usb', True, False, False, True, None),
            ('usb', True, False, True, True, 'usb'),
            ('gnss network', True, False, False, True, 'gnss'),
        ]:
            with self.subTest(sources=sources, expected=expected):
                b = fixture()
                b.grant('a', Grant(ALL.permissions, frozenset(sources.split())))
                b.update(location=master, offline=offline, ready=b.ready | ({'usb_host'} if host else set()))
                b.observe('onboard',fix,90,1)
                if expected is None:
                    with self.assertRaises(Refused):
                        b.acquire('a',LOC)
                else:
                    l = b.acquire('a',LOC)
                    self.assertEqual(b.access('a',l.handle),expected)

    def test_revoke_hub(self):
        b = self.b
        x, y = b.acquire('a',LOC), b.acquire('b',ROT)
        b.update(location=False)
        with self.assertRaises(Refused):
            b.access('a',x.handle)
        self.assertEqual(b.access('b',y.handle),'accel')
        b.grant('b',None)
        self.assertFalse(b.leases)

    def test_expire_without_resurrection(self):
        l = self.b.acquire('a',ROT)
        self.now = 10
        self.b.observe('iio',True,90,1)
        self.assertNotIn(l.handle,self.b.leases)
        l = self.b.acquire('a',Request('orientation',('accel',),'rotate',seconds=1))
        self.now = 11
        with self.assertRaises(Refused):
            self.b.access('a',l.handle)

    def test_exclusive_and_ownership(self):
        b = self.b
        req = Request('camera.preview',('rear',),'preview')
        l = b.acquire('a',req)
        b.release('b',l.handle)
        with self.assertRaisesRegex(Refused,'busy'):
            b.acquire('b',req)
        with self.assertRaises(Refused):
            b.access('b',l.handle)
        b.update(thermal=False)
        self.assertFalse(b.leases)
        with self.assertRaises(Refused):
            b.acquire('a',req)

    def test_raw_dependencies_and_aux(self):
        b = self.b
        req = Request('camera.preview',('rear',),'preview')
        self.assertEqual(b.acquire('a',req).provider,'softisp')
        b.update(ready=b.ready-{'tuning'})
        self.assertFalse(b.leases)
        with self.assertRaises(Refused):
            b.acquire('a',req)
        self.assertEqual(b.acquire('a',Request('camera.preview',('aux',),'preview')).provider,'aux')

    def test_removed_usb(self):
        b = self.b
        b.update(ready=b.ready|{'usb_host'})
        l=b.acquire('a',Request('location',('usb',),'maps'))
        b.update(ready=b.ready-{'usb_host'})
        self.assertNotIn(l.handle,b.leases)

    def test_quality_and_stale(self):
        b = self.b
        with self.assertRaisesRegex(Refused,'insufficient_quality'):
            b.acquire('a',Request('orientation',('accel',),'rotate',91))
        b.observe('iio',True,float('nan'),1)
        self.assertEqual(b.acquire('a',ROT).provider,'ssp')
        self.now = 10
        self.assertEqual(b.describe('a'),{})

    def test_lean_and_adaptive(self):
        b = fixture(mode='lean')
        b.grant('a',ALL)
        b.update(gnss=False)
        with self.assertRaises(Refused):
            b.acquire('a',LOC)
        b = fixture(mode='adaptive')
        b.grant('a',ALL)
        l=b.acquire('a',LOC)
        b.observe('network',True,95,0)
        new=b.reconsider('a',l.handle)
        self.assertNotIn(l.handle,b.leases)
        self.assertEqual(new.provider,'network')
        self.assertGreater(new.generation,l.generation)
        self.assertLessEqual(new.expires,l.expires)

    def test_restart(self):
        b = self.b
        l=b.acquire('a',ROT)
        b.restart('iio')
        b.observe('iio',True,90,1)
        self.assertNotIn(l.handle,b.leases)
        self.assertEqual(b.acquire('a',ROT).provider,'ssp')

    def test_closed(self):
        self.assertEqual(self.b.describe('untrusted'),{})
        for op in ('fingerprint','radio','payment','camera.raw'):
            with self.assertRaises(Refused):
                self.b.acquire('a',Request(op,('rear',),'test'))
        with self.assertRaises(ValueError):
            Broker('samsung/beyond2lte')

    def test_other_classes(self):
        b = self.b
        b.update(ready=b.ready-{'codec','dsp'})
        for op, source, selected in [('video.decode','local','ffmpeg'),
                                      ('audio.process','private','software-audio'),
                                      ('motion.estimate','estimated','motion'),
                                      ('inference.local','local','inference')]:
            b.grant('a',Grant(ALL.permissions, ALL.sources|{'estimated'}))
            l=b.acquire('a',Request(op,(source,),'trial'))
            self.assertEqual(l.provider,selected)
            b.release('a',l.handle)
            b.release('a',l.handle)
