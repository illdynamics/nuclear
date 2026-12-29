"""Build from two independent source-only copies. Compare source ZIP and lab payload."""
import os
from pathlib import Path
import hashlib
import subprocess
import tempfile
import zipfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nuclear.safe import blob, require

paths = blob('SOURCES').decode().splitlines()
name = 'NUCLEAR-v'+blob('VERSION').decode().strip()
with tempfile.TemporaryDirectory() as tmp:
    copies=[]
    for i,folder in enumerate(('first','independent checkout with spaces')):
        root=Path(tmp)/folder
        for path in paths if i==0 else reversed(paths):
            require(not Path(path).is_absolute() and '..' not in Path(path).parts, 'invalid path')
            target=root/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(blob(path,16*1024*1024))
            target.chmod(0o644 if i else 0o600)
            os.utime(target,(100000+i,100000+i))
        env=dict(os.environ,LC_ALL='C', TZ='UTC', SOURCE_DATE_EPOCH='315532800',
                 PYTHONHASHSEED=str(i+1), PYTHONDONTWRITEBYTECODE='1')
        for key in ('MAKEFLAGS','MFLAGS','MAKELEVEL','PYTHONPATH'):
            env.pop(key,None)
        subprocess.run(['make','lab','package'],cwd=root,env=env,check=True)
        if i:
            before = (root/'doctor/lab.cpio.gz').read_bytes()
            subprocess.run(['make','lab','package'],cwd=root,env=env,check=True)
            require(before==(root/'doctor/lab.cpio.gz').read_bytes(),'incremental ramdisk drift')
            subprocess.run(['make','cli-test'],cwd=root,env=env,check=True)
        files=[root/'dist'/(name+'.zip'),root/'doctor/lab.cpio.gz']
        with zipfile.ZipFile(files[0]) as z:
            require(z.testzip() is None,'damaged ZIP')
            require(z.getinfo(name+'/scripts/certify-native.sh').external_attr >> 16 == 0o100755,'certifier mode')
            require(z.namelist()==[name+'/'+p for p in paths+['SHA256SUMS']], 'unexpected files')
            records = ''.join(hashlib.sha256(z.read(name+'/'+p)).hexdigest()+'  '+p+'\n' for p in paths)
            require(z.read(name+'/SHA256SUMS') == records.encode(),'internal checksums')
            for path in paths:
                require(z.read(name+'/'+path)==blob(path,16*1024*1024),'stale source or report '+path)
        digests={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        require(files[0].with_suffix('.zip.sha256').read_text() ==
                digests[files[0].name]+'  '+files[0].name+'\n', 'sidecar checksum')
        copies.append(digests)
        print(folder,digests,flush=True)
    require(copies[0]==copies[1],'nonreproducible output')
    require(copies[0][name+'.zip']==hashlib.sha256(Path('dist',name+'.zip').read_bytes()).hexdigest(),
            'release ZIP differs from independent builds')
