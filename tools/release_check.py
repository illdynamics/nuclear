"""Verify release metadata and require exact Git inventory when available."""
from pathlib import Path
import subprocess
import sys
import hashlib
from evidence import snapshot
snapshot()

version = Path('VERSION').read_text().strip()
if version != '0.2.6' or Path('doctor/VERSION').read_text().strip() != '0.2':
    sys.exit('unexpected release version')
for path in ('README.md','CHANGELOG.md','docs/PATCH-026.md'):
    if 'v'+version not in ' '.join(Path(path).read_text().splitlines()[:5]):
        sys.exit('missing release header '+path)
if subprocess.check_output([sys.executable,'-m','nuclear','--version'],text=True).strip()!=version:
    sys.exit('CLI mismatch')
paths = Path('SOURCES').read_text().splitlines()
if paths!=sorted(set(paths)) or any(not Path(p).is_file() for p in paths):
    sys.exit('invalid inventory')
if Path('.git').exists():
    tracked = subprocess.check_output(['git','ls-files'],text=True).splitlines()
    if set(paths)!=set(tracked):
        sys.exit('inventory differs from Git '+str(set(paths)^set(tracked)))
if Path('SHA256SUMS').exists():
    expected = ''.join(hashlib.sha256(Path(p).read_bytes()).hexdigest()+'  '+p+'\n' for p in paths)
    if expected!=Path('SHA256SUMS').read_text():
        sys.exit('extracted sources changed')
if not Path('scripts/certify-native.sh').stat().st_mode & 0o111:
    sys.exit('certifier is not executable')
print('verified',version,len(paths),'source entries')
