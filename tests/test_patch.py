from pathlib import Path
import tempfile
import unittest
from nuclear import ROOT
from nuclear.decode import decode
from nuclear.safe import parse, read
from nuclear.port import port
from nuclear.profiles import resolve
from nuclear.broker import fixture, Request, Grant, Refused
from nuclear.media import Buffer, Layout
from nuclear.doctor import parse as parse_reply


class Patch(unittest.TestCase):
    def test_six_formats(self):
        for kind,name in zip(('config','dt','modules','usb','sysfs','manifest'),
                              ('kernel.config','compatible','module.txt','usb.txt','sysfs.json',None)):
            with self.subTest(kind=kind):
                path=ROOT/'examples/raw'/name if name else ROOT/'devices/lab/alpha.json'
                inv=decode(kind,path,'lab/alpha')
                result=port('lab/alpha',inv)
                self.assertIn('sha256:',result['source_records'][kind][-1])
                self.assertFalse(result['providers'])
                self.assertIsNone(inv['identity'])
                self.assertEqual(result['release'],'blocked')

    def test_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data'
            for kind,data in [('dt',b'no-null'),('dt',b'a\0\0'),('usb',b'zzzz:0001'),
                              ('modules',b'name: a\nname: b'),('modules',b'vermagic: x'),
                              ('config',b'CONFIG_X=y\nCONFIG_X=m'),('config',b'CONFIG_X=bad'),
                              ('config',b'# CONFIG_X bad'),('sysfs',b'{}'),('manifest',b'{}')]:
                p.write_bytes(data)
                with self.assertRaises((ValueError,KeyError)):
                    decode(kind,p,'lab/alpha')

    def test_normalized_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data'
            p.write_text(''.join(f'CONFIG_A{i}="'+('é'*1800)+'"\n' for i in range(40)))
            with self.assertRaisesRegex(ValueError,'normalized output'):
                decode('config',p,'lab/alpha')

    def test_json_limits(self):
        for raw in [b'["\\ud800"]', b'0'*262145, b'1e9999', b'{"a":0,"a":1}',
                    b'['*22+b']'*22, b'"'+b'x'*4097+b'"',b'18446744073709551616',
                    b'[0'+b',0'*512+b']',b'\xff']:
            with self.assertRaises(ValueError):
                parse(raw)

    def test_ancestor_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            link=Path(d)/'link'
            link.symlink_to(ROOT/'devices')
            with self.assertRaises(OSError):
                read(link/'lab/alpha.json')
            with self.assertRaises(ValueError):
                read(link/'../VERSION')

    def test_import_shape(self):
        inv=read(ROOT/'examples/ports/alpha.json')
        for change in (dict(extra=True),dict(schema='new'),dict(parts=[None]),dict(sources=[])):
            with self.assertRaises(ValueError):
                port('lab/alpha',inv|change)

    def test_stale_owner(self):
        b=fixture()
        b.grant('a',Grant(frozenset(['motion']),frozenset(['accel'])))
        r=Request('orientation',('accel',),'rotate')
        old=b.acquire('a',r)
        b.cancel('a',old.handle,old.generation)
        fresh=b.acquire('a',r)
        with self.assertRaises(Refused):
            b.cancel('a',fresh.handle,old.generation)
        b.release('a',old.handle)
        self.assertEqual(b.access('a',fresh.handle,fresh.generation),'accel')

    def test_limits_and_cleanup(self):
        b=fixture()
        b.grant('peer',Grant(frozenset(['motion']),frozenset(['accel'])))
        r=Request('orientation',('accel',),'rotate')
        for _ in range(64):
            b.acquire('peer',r)
        with self.assertRaises(Refused):
            b.acquire('peer',r)
        b.grant('peer',None)
        self.assertFalse(b.leases)

    def test_layout(self):
        for width in (0,-1,True,16385):
            with self.assertRaises(ValueError):
                Layout('GRAY8',width,1,1,1).validate()
        b=Buffer(Layout('GRAY8',1,1,1,1),'a')
        with self.assertRaises(ValueError):
            b.transfer('b',1,'a',True)

    def test_diagnostics(self):
        reply=('DOCTOR/0.2 READ_ONLY\nversion=0.2 mode=read-only trust=unknown\n.\n'
               'udc_entries=1\n.\nbattery_pct=100\n.\nblock_entries=1\n.\nBYE\n')
        parse_reply(reply)
        for replacement in ('101','-1','1\n.','NaN','0\0'):
            with self.assertRaises(ValueError):
                parse_reply(reply.replace('100',replacement))

    def test_roster(self):
        expected={'exynos9820':['samsung/beyond1lte','samsung/beyond2lte'],
                  'sdm632':['motorola/ocean','fairphone/fp3'],
                  'sdm845':['oneplus/enchilada','oneplus/fajita','xiaomi/beryllium'],
                  'a11':['apple/iphone-x'],'tensor-g5':['google/mustang']}
        for family,boards in expected.items():
            for n in boards:
                p=resolve(n)
                b=p['board']
                self.assertEqual((b['manufacturer'],b['family']),(n.split('/')[0],family))
                self.assertTrue(all(b[k] is None for k in ('architecture','region','boot','recovery')))
                self.assertEqual(p['release'],'blocked')
