import json
from pathlib import Path
import tempfile
import unittest
import subprocess
from nuclear import doctor
from nuclear.profiles import resolve, catalog, validate_graph, exact_match, unique
from nuclear.qualification import assess, plan, METHODS
from nuclear.orientation import Sample, Rotation, pose, validate_mount, legacy_export, iio_sample
from nuclear.inventory import compare, collect
from nuclear.__main__ import demo


class Integration(unittest.TestCase):
    def test_doctor_routes(self):
        for route, expected in zip(doctor.ROUTES, ['A','A','A','A','B','fallback','pass']):
            p = subprocess.run([doctor.binary(),route], input='info\nquit\n', text=True,
                               timeout=4, capture_output=True)
            self.assertIn('route '+expected,p.stderr)
            self.assertEqual(p.returncode,3 if expected=='fallback' else 0)
            self.assertEqual('READ_ONLY' in p.stdout,expected in ('A','B'))
        self.assertIn('READ_ONLY',doctor.report()['protocol'])

    def test_all_profiles(self):
        self.assertGreaterEqual(len(catalog()),10)
        for n in catalog():
            data = resolve(n)
            self.assertEqual(resolve(n)['build'],data['build'])
            for method in METHODS:
                self.assertFalse(plan(data,method)['writable'])
            self.assertEqual(assess(data,[],'phone')['release'],'blocked')
        pair = compare(resolve('motorola/ocean'),resolve('fairphone/fp3'))
        self.assertTrue(pair['shared_family'])
        self.assertEqual(pair['added'],['hx83112b'])
        self.assertEqual(pair['usb'],['peripheral','dual'])

    def test_evidence(self):
        data = resolve('lab/beta')
        row = dict(board='lab/beta', build=data['build'], kind='synthetic', capability='restore',
                   result='pass', mode='required', suite='1', timestamp='t', evidence='example', subset='')
        for changes in ({},{'kind':'physical','build':'wrong'},{'kind':'physical','result':'fail'}):
            self.assertIn('restore',assess(data,[row|changes],'bring-up')['missing'])
        with self.assertRaises(ValueError):
            assess(data,[row|{'result':'partial'}],'phone')

    def test_composition(self):
        a = resolve('lab/alpha')['board']
        self.assertEqual(exact_match(a['match'],[a]),'lab/alpha')
        with self.assertRaises(ValueError):
            exact_match(a['match'],[a,a])
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
        for change in ['owner','cycle','format','version','dependency']:
            ps = resolve('lab/alpha')['providers']
            if change == 'owner':
                ps['ssp']['owner']='duplicate'
            if change == 'cycle':
                ps['capture']['inputs']=[dict(provider='softisp',format=ps['softisp']['output'])]
            if change == 'format':
                ps['capture']['output']='raw12'
            if change == 'version':
                ps['iio']['version']=2
            if change == 'dependency':
                del ps['capture']
            with self.assertRaises(ValueError):
                validate_graph(ps)

    def test_replay(self):
        for name in ('lab/alpha','lab/beta'):
            self.assertEqual(demo(name,'selective')['poses'],['top','bottom','right','left','front','back'])
        with self.assertRaises(ValueError):
            validate_mount([-1,2,3])
        s=legacy_export(dict(unit='m/s2',clock='monotonic',frame='device',
                             valid=True,t_ns=1,xyz=[0,9.81,0]))
        self.assertEqual(pose(s,[2,-1,3]),'top')

    def test_lock_flat_wake(self):
        r = Rotation([1,2,3])
        for ms,v,locked,expected in [(0,(0,9,0),False,None),(160,(0,9,0),False,'top'),
                                      (200,(9,0,0),True,'top'),(400,(9,0,0),True,'top'),
                                      (500,(0,0,9),False,'top'),(600,(9,0,0),False,'top'),
                                      (770,(9,0,0),False,'right')]:
            if r.locked != locked:
                r.lock(locked)
            self.assertEqual(r.feed(Sample(ms*1000000,v)),expected)
        r.resume()
        self.assertEqual(r.feed(Sample(0,(-9,0,0))),'right')

    def test_iio_and_inventory(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            d=Path(tmp)
            for k,v in [('x_raw','0'),('y_raw','981'),('z_raw','0'),('scale','0.01')]:
                (d/('in_accel_'+k)).write_text(v)
            self.assertEqual(pose(iio_sample(d), [1,2,3]),'top')
            dt=d/'firmware/devicetree/base'
            dt.mkdir(parents=True)
            (dt/'compatible').write_bytes(b'lab,accelerometer\0secret\0')
            inv=collect(d)
            self.assertNotIn('secret',str(inv))
            self.assertEqual(inv['component_leads'],['lab,accelerometer'])
