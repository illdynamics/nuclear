"""Validate the complete payload, extract only expected files and test a clean tree."""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import zipfile

if not __debug__:
    raise RuntimeError('assertions required')
name = 'NUCLEAR-v'+Path('VERSION').read_text().strip()
source = Path('dist',name+'.zip')
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert source.with_suffix('.zip.sha256').read_text() == f'{digest}  {source.name}\n'
paths = Path('SOURCES').read_text().splitlines()
with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(source) as archive:
    assert archive.testzip() is None
    assert archive.namelist()==[name+'/'+p for p in paths+['SHA256SUMS']]
    root = Path(work)/name
    for p in paths+['SHA256SUMS']:
        assert not Path(p).is_absolute() and '..' not in Path(p).parts
        member = archive.getinfo(name+'/'+p)
        mode = member.external_attr >> 16
        assert mode == (0o100755 if p=='scripts/certify-native.sh' else 0o100644)
        data = archive.read(member)
        if p!='SHA256SUMS':
            assert data == Path(p).read_bytes(), p
        for marker in (b'-----BEGIN '+b'PRIVATE KEY-----',b'-----BEGIN '+b'OPENSSH PRIVATE KEY-----',
                       b'-----BEGIN '+b'RSA PRIVATE KEY-----',b'-----BEGIN '+b'EC PRIVATE KEY-----'):
            assert marker not in data, p
        path = root/p
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode & 0o777)
    env = dict(os.environ)
    for var in ('PYTHONPATH','MAKEFLAGS','MFLAGS','MAKELEVEL'):
        env.pop(var,None)
    for cmd in (['python3','tools/release_check.py'], ['make','check','cli-test'],
                ['python3','tools/release_check.py']):
        subprocess.run(cmd,cwd=root,check=True,env=env,timeout=180)
print(source,len(paths),'verified',digest)
