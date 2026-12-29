"""Small controlled fixtures. No production certification is launched."""
import shutil
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evidence import digest, exit_code, passed, required, snapshot, validate

ROOT=Path(__file__).resolve().parents[1]


class Certification(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/'VERSION').write_text('0.2.7\n')
        (self.root/'SOURCES').write_text('SOURCES\nVERSION\n')
        self.identity=snapshot(self.root)

    def test_recursion_guard(self):
        # --help exits before scheduling any work even if the guard is mutated.
        result=subprocess.run([sys.executable,'scripts/certify.py','--help'],cwd=ROOT,
                              env=dict(os.environ,NUCLEAR_CERT_ACTIVE='1'),
                              capture_output=True,text=True,timeout=5)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('recursive certification refused',result.stderr)

    def test_version_guard(self):
        for folder in ('tools','nuclear','doctor'):
            (self.root/folder).mkdir()
        for name in ('tools/evidence.py','tools/release_check.py','nuclear/safe.py','doctor/VERSION'):
            shutil.copy(ROOT/name,self.root/name)
        (self.root/'VERSION').write_text('0.2.8')
        (self.root/'README.md').write_text('invalid')
        files=sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*') if p.is_file())
        (self.root/'SOURCES').write_text('\n'.join(files)+'\n')
        p=subprocess.run([sys.executable,'tools/release_check.py'],cwd=self.root,capture_output=True,text=True,timeout=5)
        self.assertIn('unexpected release version',p.stderr)

    def test_inventory(self):
        (self.root/'SOURCES').write_text('SOURCES\nVERSION\nmissing\n')
        with self.assertRaises((ValueError,OSError)):
            snapshot(self.root)
        (self.root/'SOURCES').write_text('../foo\nSOURCES\nVERSION\n')
        with self.assertRaisesRegex(ValueError,'unsafe inventory entry'):
            snapshot(self.root)
        (self.root/'SOURCES').write_text('SOURCES\nVERSION\n')
        v=self.root/'VERSION'
        v.write_text('0.2.8')
        self.assertNotEqual(snapshot(self.root),self.identity)
        v.unlink()
        with self.assertRaises((ValueError,OSError)):
            snapshot(self.root)
        v.symlink_to(self.root/'SOURCES')
        with self.assertRaises((ValueError,OSError)):
            snapshot(self.root)
        v.unlink()
        v.write_text('0.2.7\n')
        (self.root/'unexpected').touch()
        with self.assertRaises(ValueError):
            snapshot(self.root)
        (self.root/'unexpected').unlink()
        for bad in ('VERSION\nSOURCES\n','SOURCES\nVERSION\nVERSION\n','../foo\nSOURCES\nVERSION\n'):
            (self.root/'SOURCES').write_text(bad)
            with self.assertRaises(ValueError):
                snapshot(self.root)

    def test_gate_failure(self):
        rows=[dict(gate=n,status='PASS',exit=0) for n in required('full')]
        self.assertTrue(passed('full',rows))
        self.assertFalse(passed('smoke',rows))
        self.assertFalse(passed('extended',rows))
        self.assertFalse(passed('full',rows[:-1]))
        self.assertFalse(passed('full',rows[:-1]+rows[0:1]))
        for status in ('BLOCKED','FAIL','NOT RUN'):
            rows[0]['status']=status
            self.assertFalse(passed('full',rows))
            if status!='NOT RUN':
                self.assertEqual(exit_code(rows),1)

    def test_binding(self):
        import json
        root=self.root
        rows=[]
        for name in sorted(required('extended')):
            data=b'$ fixture\n'
            if name.startswith('live-'):
                stats=dict.fromkeys(('requested','attempted','passed','consecutive','cleaned_sessions',
                                     'reaped_groups'),int(name[5:]))
                data+=json.dumps(dict(stats,failed=0)).encode()
            (root/(name+'.log')).write_bytes(data)
            rows.append(dict(gate=name,status='PASS',exit=0,log=name+'.log',
                             command='fixture',sha256=digest(data)))
        mutations=json.dumps([dict(id=i,status='KILLED') for i in range(64)]).encode()
        (root/'mutation.json').write_bytes(mutations)
        report=dict(**self.identity,gates=rows,mode='extended',extra=50,run_id='fixture',
                    totals={'PASS':len(rows),'FAIL':0,'BLOCKED':0,'NOT RUN':0},
                    certified=True,mutation_sha256=digest(mutations))
        validate(report,self.identity,root,'fixture')
        for k in ('commit','version','source_inventory_hash','run_id','certified'):
            with self.assertRaises(ValueError):
                validate({**report,k:'wrong'},self.identity,root,'fixture')
        with self.assertRaises(ValueError):
            validate(dict(report,gates=rows[:-1]),self.identity,root,'fixture')
        log=root/'native.log'
        log.write_text('truncated')
        with self.assertRaises(ValueError):
            validate(report,self.identity,root,'fixture')
        log.unlink()
        with self.assertRaises(FileNotFoundError):
            validate(report,self.identity,root,'fixture')

    def _fixtures(self, mode='extended'):
        """Create a complete synthetic report directory that validate() accepts."""
        import json
        rows = []
        for name in sorted(required(mode)):
            data = b'$ fixture\n'
            if name.startswith('live-'):
                stats = dict.fromkeys(('requested','attempted','passed','consecutive',
                                       'cleaned_sessions','reaped_groups'), int(name[5:]))
                data += json.dumps(dict(stats, failed=0)).encode()
            (self.root/(name+'.log')).write_bytes(data)
            rows.append(dict(gate=name, status='PASS', exit=0, log=name+'.log',
                             command='fixture', sha256=digest(data)))
        mutations = json.dumps([dict(id=i, status='KILLED') for i in range(64)]).encode()
        (self.root/'mutation.json').write_bytes(mutations)
        report = dict(**self.identity, gates=rows, mode=mode, extra=50, run_id='fixture',
                      totals={'PASS':len(rows),'FAIL':0,'BLOCKED':0,'NOT RUN':0},
                      certified=True, mutation_sha256=digest(mutations))
        return report, rows

    def test_missing_mandatory_gate(self):
        report, rows = self._fixtures('extended')
        with self.assertRaises(ValueError):
            validate(dict(report, gates=rows[:-1]), self.identity, self.root, 'fixture')

    def test_blocked_gate_refused(self):
        report, rows = self._fixtures('extended')
        bad = [dict(r) for r in rows]
        bad[0]['status'] = 'BLOCKED'
        with self.assertRaises(ValueError):
            validate(dict(report, gates=bad), self.identity, self.root, 'fixture')

    def test_incorrectly_skipped_gate(self):
        report, rows = self._fixtures('extended')
        bad = [dict(r) for r in rows]
        bad[0]['status'] = 'NOT RUN'
        with self.assertRaises(ValueError):
            validate(dict(report, gates=bad), self.identity, self.root, 'fixture')

    def test_wrong_version(self):
        report, _ = self._fixtures('extended')
        with self.assertRaises(ValueError):
            validate(dict(report, version='0.9.9'), self.identity, self.root, 'fixture')

    def test_wrong_commit(self):
        report, _ = self._fixtures('extended')
        with self.assertRaises(ValueError):
            validate(dict(report, commit='0'*40), self.identity, self.root, 'fixture')

    def test_tampered_evidence(self):
        report, _ = self._fixtures('extended')
        log = self.root/'native.log'
        log.write_bytes(log.read_bytes() + b'tampered\n')
        with self.assertRaises(ValueError):
            validate(report, self.identity, self.root, 'fixture')

    def test_stale_evidence(self):
        report, _ = self._fixtures('extended')
        with self.assertRaises(ValueError):
            validate(dict(report, run_id='other-run'), self.identity, self.root, 'fixture')

    def test_missing_evidence_artifact(self):
        report, _ = self._fixtures('extended')
        (self.root/'native.log').unlink()
        with self.assertRaises(FileNotFoundError):
            validate(report, self.identity, self.root, 'fixture')

    def test_modified_source_during_certification(self):
        report, _ = self._fixtures('extended')
        v = self.root/'VERSION'
        v.write_text('0.2.8\n')
        # validate_run re-snapshots the live tree; a changed source identity must fail.
        with self.assertRaises(ValueError):
            validate(report, snapshot(self.root), self.root, 'fixture')

    def test_unexpected_source_file(self):
        (self.root/'stray.txt').write_text('x')
        with self.assertRaises(ValueError):
            snapshot(self.root)

    def test_duplicate_inventory_entry(self):
        (self.root/'SOURCES').write_text('SOURCES\nVERSION\nVERSION\n')
        with self.assertRaises(ValueError):
            snapshot(self.root)

    def test_invalid_mode(self):
        rows = [dict(gate=n, status='PASS', exit=0) for n in required('full')]
        self.assertFalse(passed('bogus', rows))
        self.assertFalse(passed('', rows))

    def test_interrupted_report_never_certified(self):
        # The certifier writes certification.json only after a complete run.
        # A partially written report must fail validate(): certified missing is not True.
        report, _ = self._fixtures('extended')
        broken = dict(report)
        del broken['certified']
        with self.assertRaises((ValueError, KeyError)):
            validate(broken, self.identity, self.root, 'fixture')

    def test_subprocess_failure_propagates(self):
        report, rows = self._fixtures('extended')
        bad = [dict(r) for r in rows]
        bad[0]['status'] = 'FAIL'
        bad[0]['exit'] = 1
        self.assertEqual(exit_code(bad), 1)
        with self.assertRaises(ValueError):
            validate(dict(report, gates=bad), self.identity, self.root, 'fixture')


if __name__=='__main__':
    unittest.main()
