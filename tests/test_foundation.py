import json
import random
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from nuclear import ROOT, doctor, ui
from nuclear.broker import fixture, Request, Grant, Refused, Broker
from nuclear.media import Layout, Buffer, negotiate
from nuclear.port import registry, match, port, order, comparison
from nuclear.profiles import resolve, read, migrate, catalog, validate_board, compose
from nuclear.qualification import transition, qualified_graph, CAMERA, assess
from nuclear.recovery import survival


def replay(name='alpha'):
    return read(ROOT/'examples/ports'/(name+'.json'))


class Foundation(unittest.TestCase):
    def test_matrix(self):
        phones = [n for n in catalog() if not n.startswith('lab/')]
        self.assertEqual(len(phones),9)
        for name in phones:
            with self.subTest(name=name):
                report = port(name)
                self.assertEqual(report['release'],'blocked')
                self.assertFalse(report['recovery']['available'])
                self.assertEqual(report['providers'],[])
                with self.assertRaises(ValueError):
                    Broker(name)
                if name.startswith(('apple/','google/')):
                    self.assertEqual(report['candidate']['track'],'experimental')

    def test_migration(self):
        board = resolve('samsung/beyond1lte')['board']
        old = {k:v for k,v in board.items() if k not in
               'architecture manufacturer soc_revision region calibration fitted track provenance'.split()}
        new = migrate(dict(old,schema='nuclear.board/v1'))
        validate_board(new)
        self.assertEqual(new,migrate(new))
        with self.assertRaises(ValueError):
            migrate(dict(old,schema='nuclear.board/v3'))
        with self.assertRaises(ValueError):
            validate_board(dict(new,fitted=['accel']))

    def test_family_policy(self):
        s = resolve('lab/alpha')
        with self.assertRaises(ValueError):
            compose(s['family'],dict(s['board'],architecture='other'))
        self.assertEqual(compose(s['family'],dict(s['board'],providers=[]))['disabled'],['iio'])
        self.assertEqual(comparison('oneplus/fajita','xiaomi/beryllium')['shared_family'],'sdm845')

    def test_kernel_matrix(self):
        for name in ('alpha','beta'):
            inv = replay(name)
            self.assertEqual(port(inv['board'], inv)['providers'],['iio'])
            inv['kernel']['modules']['motion'] = 'wrong'
            with self.assertRaises(ValueError):
                port(inv['board'],inv)

    def test_missing_features(self):
        inv = replay()
        inv['kernel']['interfaces'] = []
        report = port(inv['board'], inv)
        self.assertFalse(report['providers'])
        self.assertEqual(report['reusable']['interfaces'],['iio'])

    def test_mismatch(self):
        for key in ('firmware','transport','electrical','revision','compatible'):
            inv = replay()
            inv['parts'][0][key] = 'unknown'
            inv['sources']['dt'].append('unknown')
            self.assertFalse(port(inv['board'],inv)['providers'])

    def test_identity_conflict(self):
        inv = replay()
        inv['identity']['sku']='wrong'
        with self.assertRaises(ValueError):
            port(inv['board'], inv)

    def test_ambiguity_and_cycles(self):
        r = registry()
        r['clone']=dict(r['accel'],id='clone')
        with self.assertRaises(ValueError):
            match(replay()['parts'],['iio'],r)
        for graph in ({'a':['a']},{'a':['b'],'b':['a']},{'a':['absent']}):
            with self.assertRaises(ValueError):
                order(graph)
        self.assertEqual(order({'b':['a'],'a':[]}),['a','b'])

    def test_conflict(self):
        r = registry()
        r['accel']['conflicts']=['other']
        r['other']=dict(r['accel'],id='other',compatible='other',conflicts=[])
        p = replay()['parts'][0]
        with self.assertRaises(ValueError):
            match([p,dict(p,slot='2',compatible='other')],['iio'],r)

    def test_untrusted_files(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'data'
            link = Path(d)/'link'
            link.symlink_to(p)
            p.write_text('{}')
            with self.assertRaises(OSError):
                read(link)
            for data in ('{"x":0,"x":1}', '1e500','NaN','['*1100+']'*1100,' '*262145):
                p.write_text(data)
                with self.assertRaises(ValueError):
                    read(p)

    def test_recovery(self):
        graph={'doctor':['boot'],'boot':['hardware'],'hardware':[]}
        r=survival(graph,['userspace'])
        self.assertEqual((r['userspace'],r['hardware'],r['os_kernel']),('independent','dependent','unknown'))

    def test_ui(self):
        s=ui.Screen(usb='unavailable')
        self.assertNotIn('USB diagnostics',ui.text(s))
        self.assertEqual(s.navigate('VolumeUp').navigate('Down'),s)
        self.assertIn('SIMULATED',ui.html(s))
        self.assertNotIn('<img',ui.html(s,False))
        self.assertNotIn('<bad>',ui.html(ui.Screen(storage='<bad>')))

    def test_protocol_rejects_malformed(self):
        for s in ('','DOCTOR/0.2 READ_ONLY\n'+'.\n'*9+'BYE\n','X'*8192):
            with self.assertRaises(ValueError):
                doctor.parse(s)

    def test_protocol_mutations(self):
        rng=random.Random(222)
        for _ in range(12):
            data=b''.join(b'!'+rng.randbytes(rng.randrange(1,90)).replace(b'\n',b'!')+b'\n' for _ in range(45))
            p=subprocess.run([ROOT/'doctor/doctor-agent'],input=data,capture_output=True,timeout=3,check=True)
            self.assertTrue(set(p.stdout.splitlines()[1:]) <= {b'.',b'ERR invalid',b'ERR denied'})


class Runtime(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.b=fixture(mode='adaptive',clock=lambda:self.now)
        self.b.grant('a',Grant(frozenset(('camera','motion','location','internet','gnss')),
                               frozenset(('rear','accel','network','gnss'))))
        self.req=Request('camera.preview',('rear',),'preview')

    def test_atomic_race(self):
        def acquire(i):
            try:
                return self.b.acquire('a',self.req)
            except Refused:
                return None
        with ThreadPoolExecutor(8) as pool:
            wins=list(filter(None,pool.map(acquire,range(40))))
        self.assertEqual(len(wins),1)
        self.assertEqual(set(self.b.chains[wins[0].provider]),{'capture','softisp'})
        self.b.restart('capture')
        self.assertFalse(self.b.leases)

    def test_generation(self):
        l=self.b.acquire('a',self.req)
        with self.assertRaises(Refused):
            self.b.cancel('a',l.handle,l.generation+1)
        self.b.cancel('a',l.handle,l.generation)
        self.assertFalse(self.b.leases)

    def test_contract(self):
        for r in (replace(self.req,capability='C1'),replace(self.req,output='hardware.isp'),
                  replace(self.req,max_energy=0)):
            with self.assertRaises(Refused):
                self.b.acquire('a',r)

    def test_quarantine(self):
        for _ in range(3):
            self.b.failure('capture')
        self.b.restart('capture')
        self.now=3
        self.b.observe('capture',True,90,1)
        self.assertNotIn('capture',self.b.observations)
        self.now=31
        for n in ('capture','softisp'):
            self.b.observe(n,True,90,1)
        self.assertEqual(self.b.acquire('a',self.req).provider,'softisp')

    def test_replug(self):
        ready=self.b.ready
        self.b.update(ready=ready-{'sensor'})
        self.b.update(ready=ready)
        with self.assertRaises(Refused):
            self.b.acquire('a',self.req)

    def test_hysteresis(self):
        l=self.b.acquire('a',Request('location',('network','gnss'),'map'))
        new=self.b.reconsider('a',l.handle)
        with self.assertRaisesRegex(Refused,'cooldown'):
            self.b.reconsider('a',new.handle)

    def test_permutation(self):
        for i in range(12):
            pairs=list(self.b.ps.items())
            random.Random(i).shuffle(pairs)
            self.b.ps=dict(pairs)
            l=self.b.acquire('a',Request('orientation',('accel',),'rotate'))
            self.assertEqual(l.provider,'iio')
            self.b.release('a',l.handle)


class Boundaries(unittest.TestCase):
    def test_buffer(self):
        l=Layout('RAW10',640,480,800,384000)
        p={'dmabuf':[l],'memfd':[l]}
        with self.assertRaises(ValueError):
            negotiate(l,p,p,set())
        self.assertEqual(negotiate(l,p,p,set(),True)[1],'copy')
        self.assertEqual(negotiate(l,p,p,{('dmabuf',l)})[1],'direct')
        b=Buffer(l,'producer')
        with self.assertRaises(ValueError):
            b.transfer('producer',1)
        b.transfer('producer',1,'app',True)
        with self.assertRaises(ValueError):
            b.transfer('producer',1,'app',True)
        b.transfer('app',2,signalled=True)
        self.assertIsNone(b.owner)

    def test_stride_property(self):
        for stride in range(800):
            with self.assertRaises(ValueError):
                Layout('RAW10',640,480,stride,384000).validate()

    def test_evidence(self):
        bind=dict(board='motorola/ocean',board_revision='1',firmware='a',kernel='k',
                  provider_version='1',build='a'*64,dependencies='b'*64)
        r=dict(bind,schema='nuclear.evidence/v2',capability='preview',test='preview.offline_validated',
               environment='synthetic',timestamp='2026-12-29T00:00:00Z',result='pass',limitations='',artifact='fixture')
        self.assertEqual(transition('implemented','offline_validated','preview',r,bind),'offline_validated')
        for field in bind:
            with self.assertRaises(ValueError):
                transition('implemented','offline_validated','preview',r,dict(bind,**{field:'stale'}))
        for mode in ('host','replay','synthetic','physical'):
            with self.assertRaises(ValueError):
                transition('offline_validated','hardware_detected','preview',
                           dict(r,test='preview.hardware_detected',environment=mode),bind)

    def test_legacy_forgery(self):
        s=resolve('motorola/ocean')
        r=dict(board='motorola/ocean',build=s['build'],capability='restore',kind='physical',
               mode='required',result='pass',suite='suite',timestamp='now',evidence='fake',subset='')
        self.assertIn('restore',assess(s,[r],'phone')['missing'])

    def test_compound(self):
        states={'preview':'physically_qualified','app':'physically_qualified'}
        self.assertEqual(qualified_graph(CAMERA,states),['preview'])


class PortalBoundary(unittest.TestCase):
    def test_isolation(self):
        from nuclear.contracts import Session

        class Local:
            def authenticate_peer(self, transport):
                return transport, Grant(frozenset(['motion']),frozenset(['accel']))

        b=fixture()
        with self.assertRaises(ValueError):
            Session(Local(), None, b)
        a,c=Session(Local(),object(),b),Session(Local(),object(),b)
        lease=a.acquire(Request('orientation',('accel',),'rotate'))
        with self.assertRaises(Refused):
            c.cancel(*lease)
        a.disconnect()
        self.assertFalse(b.leases)


class Porting(unittest.TestCase):
    def test_draft(self):
        from nuclear.port import draft
        self.assertEqual(draft('vendor/example','sdm845','lab notes')['track'],'research')
        for bad in ('lab/new','apple/iphone-x','../evil'):
            with self.assertRaises(ValueError):
                draft(bad,'sdm845','notes')

    def test_unknown_pci(self):
        inv=replay()
        inv['sources']['pci']=['example']
        self.assertEqual(port(inv['board'],inv)['unclassified_identifiers'],{'pci':['example']})

    def test_no_lab_on_phone(self):
        inv=dict(replay(),board='motorola/ocean',identity=None)
        self.assertFalse(port(inv['board'],inv)['reusable']['matched'])


class Review(unittest.TestCase):
    def test_false_location(self):
        from nuclear.profiles import validate_graph
        providers = resolve('lab/alpha')['providers']
        providers['network']['source']='gnss'
        with self.assertRaises(ValueError):
            validate_graph(providers)

    def test_parser_mutations(self):
        rng=random.Random(44)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data'
            for _ in range(128):
                p.write_bytes(b'{"x":'+rng.randbytes(rng.randrange(1,100))+b'}')
                try:
                    value=read(p)
                except ValueError:
                    continue
                self.assertIsInstance(value,dict)

    def test_non_production(self):
        s=resolve('lab/alpha')
        r=read(ROOT/'examples/evidence.json')[0]
        r.update(build=s['build'],environment='physical',result='pass',limitations='')
        result=assess(s,[r],'phone')
        self.assertEqual(result['screened'][0]['status'],'unverified')
        self.assertIn('emergency-calling',result['missing'])

    def test_board_isolation(self):
        before=resolve('samsung/beyond1lte')
        sibling=resolve('samsung/beyond2lte')
        sibling['providers']['ssp']['priority']=100
        self.assertEqual(before,resolve('samsung/beyond1lte'))
