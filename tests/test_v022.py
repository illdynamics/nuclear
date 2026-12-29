"""Reproduce the v0.2.1 parser findings and rehearse a synthetic board port."""
import json
from pathlib import Path
import tempfile
import unittest
from nuclear import ROOT
from nuclear.broker import Broker, Request, Grant
from nuclear.decode import decode
from nuclear.safe import read, parse, blob
from nuclear.port import port, comparison
from nuclear.profiles import resolve
from nuclear.qualification import assess


class RecordedInput(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'input'

    def records(self,mode,raw):
        self.path.write_bytes(raw)
        return decode(mode,self.path,'lab/intake')['sources'][mode][:-1]

    def test_strict_separators(self):
        formats={'usb':(b'1234:abcd',b'abcd:1234'),
                 'config':(b'CONFIG_A=y',b'CONFIG_B=m'),
                 'modules':(b'name: fixture',b'vermagic: simulated')}
        invalid=[bytes([x]) for x in range(32) if x!=10]
        invalid += [b'\x7f',b'\xff',b'\xc0\x80',b'\xc2\x85',b'\xe2\x80\xa8',b'\xe2\x80\xa9']
        for mode,lines in formats.items():
            expected=self.records(mode,b'\n'.join(lines))
            self.assertEqual(len(expected),2)
            self.assertEqual(expected,self.records(mode,b'\r\n'.join(lines)+b'\r\n'))
            for sep in invalid:
                with self.subTest(mode=mode,separator=sep),self.assertRaises(ValueError):
                    self.records(mode,sep.join(lines))

    def test_escaped_fields(self):
        for field in ('board','firmware','artifact','source','compatible','provider_version'):
            for value in ('abc\x00','a\nb','x\t','\x1c','\u2028','\u2029','a\u202eb'):
                with self.assertRaises(ValueError):
                    parse(json.dumps({field:value}).encode())
        text='First line\nSecond line · café'
        self.assertEqual(parse(json.dumps({'schema':'nuclear.board/v2','notes':[text]}).encode())['notes'],[text])
        with self.assertRaises(ValueError):
            parse(b'{"a\\u0000b":1}')
        with self.assertRaises(ValueError):
            blob('bad\npath')

    def test_dt_and_module_ambiguity(self):
        self.assertEqual(self.records('dt',b'lab,a\0lab,b\0'),['lab,a','lab,b'])
        for raw in (b'lab,a\0lab,a\0',b'lab,a\nlab,b\0',b'lab,a\0\0'):
            with self.assertRaises(ValueError):
                self.records('dt',raw)
        with self.assertRaises(ValueError):
            self.records('modules',b'name: demo\nfirmware: a\nfirmware:  a\n')

    def test_numeric_and_size_limits(self):
        self.assertEqual(parse(b'18446744073709551615'),2**64-1)
        for raw in (b'18446744073709551616',b'-18446744073709551616',b'1e400',b'"\xff"'):
            with self.assertRaises(ValueError):
                parse(raw)
        with self.assertRaisesRegex(ValueError,'input limit'):
            self.records('usb',b'0'*262145)


class Intake(unittest.TestCase):
    def test_rehearsal(self):
        board='lab/intake'
        inv=read(ROOT/'examples/ports/intake.json')
        scanned=decode('dt',ROOT/'examples/raw/intake-compatible',board)
        self.assertEqual(inv['sources']['dt'],scanned['sources']['dt'][:-1])
        inv['sources'].update(scanned['sources'])
        snapshot=resolve(board)
        self.assertEqual(snapshot['family']['id'],'lab')
        self.assertEqual(snapshot['integration']['inherited'],['iio'])
        report=port(board,inv)
        self.assertEqual(report['identity'],'exact declaration only')
        self.assertEqual(report['reusable']['assembly'],['accel','lab-motion'])
        self.assertEqual(report['providers'],['iio','motion'])
        self.assertIn('emergency-calling',report['tests']['phone'])
        self.assertEqual(comparison('lab/alpha',board)['additional_leads'],['lab-motion'])
        # Use independently issued synthetic grants and observations. Imported
        # records never grant permission or become trusted heartbeats.
        b=Broker(board)
        b.grant('test',Grant(frozenset(['motion']),frozenset(['estimated'])))
        b.update(ready={'accel'})
        b.observe('motion',True,90,1)
        lease=b.acquire('test',Request('motion.estimate',('estimated',),'synthetic'))
        self.assertIn(lease.provider,report['providers'])
        b.cancel('test',lease.handle,lease.generation)
        self.assertFalse(b.leases)
        gate=assess(snapshot,[],'phone')
        self.assertEqual(gate['release'],'blocked')
        self.assertIn('recovery',gate['missing'])

    def test_intake_fail_closed(self):
        inv=read(ROOT/'examples/ports/intake.json')
        board=inv['board']
        no_base=port(board,dict(inv,parts=inv['parts'][1:]))
        self.assertEqual(no_base['reusable']['dependencies'],['accel'])
        self.assertEqual(no_base['providers'],[])
        inv['parts'][1]['firmware']='wrong'
        self.assertEqual(port(board,inv)['providers'],['iio'])
        inv['kernel']['firmware']=False
        with self.assertRaises(ValueError):
            port(board,inv)

    def test_lab_fixture_subset(self):
        from nuclear.broker import fixture
        b=fixture('lab/intake')
        self.assertEqual(set(b.observations),{'motion','iio'})
        with self.assertRaises(ValueError):
            b.observe('unregistered',True,90,1)


class SourceInventory(unittest.TestCase):
    def test_manifest_paths_exist(self):
        from nuclear.safe import blob
        # sanitize.sh intentionally copies only runtime inputs and tests.  In
        # that isolated tree the full release manifest is not present; run the
        # package inventory guard in a source checkout.
        if not (ROOT / 'SOURCES').is_file():
            self.assertTrue((ROOT / 'VERSION').is_file())
            return
        paths = blob(ROOT / 'SOURCES').decode().splitlines()
        missing = [path for path in paths if path != 'SOURCES' and not (ROOT / path).is_file()]
        self.assertEqual(missing, [])
