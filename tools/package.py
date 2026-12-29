"""Package only reviewed paths. Ignore checkout state, local credentials and compiler output."""
import hashlib
from io import BytesIO
from pathlib import Path
import sys
import re
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nuclear.safe import blob, require

version = blob('VERSION').decode().strip()
require(re.fullmatch(r'[0-9]+(?:[.][0-9]+){1,2}',version), 'version format')
name = 'NUCLEAR-v'+version
output = Path('dist',name+'.zip')
paths = blob('SOURCES').decode().splitlines()
require(paths == sorted(set(paths)) and 'SOURCES' in paths, 'bad source inventory')
missing = [path for path in paths if path != 'SOURCES' and not Path(path).is_file()]
require(not missing, 'source inventory contains missing paths: ' + ', '.join(missing))
stream = BytesIO()
sums = []
with zipfile.ZipFile(stream, 'w') as archive:
    require('SHA256SUMS' not in paths, 'generated manifest must not be listed')
    for path in paths+['SHA256SUMS']:
        require(re.fullmatch(r'[A-Za-z0-9_./-]+',path) and
                not set(Path(path).parts).intersection({'.git','dist','__pycache__','.ssh','private','.venv'}) and
                not any(part.startswith('.env') for part in Path(path).parts) and
                not path.lower().endswith(('.pem','.key','.sig','.p12','.pyc','.o','.a','.zip','.cpio.gz')),
                'forbidden archive member')
        require(path == str(Path(path)) and not Path(path).is_absolute() and
                '..' not in Path(path).parts and '\\' not in path, 'unsafe source')
        if path == 'SHA256SUMS':
            data = ''.join(sums).encode()
        else:
            data = blob(path,16*1024*1024)
            sums.append(hashlib.sha256(data).hexdigest()+'  '+path+'\n')
        info=zipfile.ZipInfo(name+'/'+path)
        info.create_system=3
        info.external_attr=(0o100755 if path == 'scripts/certify-native.sh' else 0o100644) << 16
        archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
content=stream.getvalue()
digest=hashlib.sha256(content).hexdigest()+'  '+output.name+'\n'
if '--compare' in sys.argv:
    require(content==output.read_bytes(), 'different archive')
else:
    output.parent.mkdir(exist_ok=True)
    require(not any(p.is_symlink() for p in (output.parent,output,output.with_suffix('.zip.sha256'))),
            'unsafe destination')
    output.write_bytes(content)
    output.with_suffix('.zip.sha256').write_text(digest)
print(digest,end='')
