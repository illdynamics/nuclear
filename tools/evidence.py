"""Source and gate identities for the native certifier. No command execution on import."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nuclear.safe import blob, require

GENERATED = {'SHA256SUMS', *('doctor/'+n for n in (
    'lab-init lab.cpio.gz nuclear-rescue doctor-agent test-policy test-selector '
    'test-state test-verified test-bridge doctor.o verified.o state.o nuclear.o '
    'libnuclear-recovery.a').split())}
BASE = ('toolchain native selector cli demo review analysis host-ramdisk host-inspection '
        'inputs invariants harness parser-fuzz mutation certify-selftest local live-1 '
        'live-10 live-50 live-100 live-500 clients faults policy asan-ubsan lsan '
        'arm64-core arm64-static-and-embedded version-and-inventory package '
        'clean-archive reproducible identity').split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root=Path('.')):
    root = root.resolve()
    paths = blob(root/'SOURCES').decode('ascii').splitlines()
    require(paths == sorted(set(paths)) and {'SOURCES','VERSION'} <= set(paths),
            'missing, duplicate or unsorted inventory')
    manifest = []
    for name in paths:
        p = Path(name)
        require(re.fullmatch(r'[A-Za-z0-9_./-]+',name) and not p.is_absolute()
                and str(p)==name and '..' not in p.parts and name not in GENERATED
                and p.parts[0] not in {'.git','dist','out'}, 'unsafe inventory entry '+name)
        contents = blob(root/p, 16*1024*1024)
        mode = (root/p).lstat().st_mode
        require(stat.S_ISREG(mode) and bool(mode & 0o111)==(name=='scripts/certify-native.sh'),
                'unexpected source mode '+name)
        manifest.append((name, bool(mode & 0o111), digest(contents)))
    known = set(paths) | GENERATED
    def failed(exc):
        raise exc
    for folder, dirs, files in os.walk(root,onerror=failed):
        for entry in list(dirs)+files:
            path = Path(folder)/entry
            name = path.relative_to(root).as_posix()
            require(not path.is_symlink(), 'unexpected symlink '+name)
            if entry in dirs:
                if name in ('.git','dist','out') or entry=='__pycache__':
                    dirs.remove(entry)
            elif name != '.git':
                require(name in known and path.is_file(), 'unlisted file '+name)
    commit = None
    dirty = False
    if (root/'.git').exists():
        def git(*args):
            return subprocess.check_output(['git',*args],cwd=root).decode().strip()
        require(set(git('ls-files').splitlines())==set(paths),'Git inventory mismatch')
        commit = git('rev-parse','HEAD')
        dirty = bool(git('status','--porcelain','--untracked-files=no'))
    return dict(commit=commit, dirty=dirty, version=blob(root/'VERSION').decode().strip(),
                source_inventory_hash=digest(json.dumps(manifest,separators=(',',':')).encode()))


def required(mode, extra=50):
    names=set(BASE)
    if mode=='extended':
        names.update(('live-1000','clients-extended'))
    names.add('live-'+str(extra))
    return names


def passed(mode, rows, extra=50):
    return (mode in ('full','extended') and len(rows)==len(required(mode,extra))
            and {r['gate'] for r in rows}==required(mode,extra)
            and all(r['status']=='PASS' and r['exit']==0 for r in rows))


def exit_code(rows):
    return int(any(r['status'] in ('FAIL','BLOCKED') for r in rows))


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)


def validate(report, identity, directory, run_id):
    require(report['certified'] is True and not identity['dirty'], 'uncertified or dirty')
    require(all(report[k]==v for k,v in identity.items()),'stale source identity')
    require(report['run_id']==run_id and bool(run_id), 'wrong run')
    rows=report['gates']
    require(passed(report['mode'],rows,report['extra']), 'incomplete gates')
    require(report['totals']=={'PASS':len(rows),'BLOCKED':0,'FAIL':0,'NOT RUN':0},'bad totals')
    for row in rows:
        path=directory/(row['gate']+'.log')
        require(row['log']==path.name and not path.is_symlink(),'bad log')
        data=path.read_bytes()
        require(data.startswith(('$ '+row['command']+'\n').encode()) and
                digest(data)==row['sha256'], 'bad evidence '+row['gate'])
        if row['gate'].startswith('live-'):
            count=int(row['gate'][5:])
            stats,=[json.loads(line) for line in data.splitlines() if line.startswith(b'{"requested"')]
            require(all(stats[k]==count for k in ('requested','attempted','passed','consecutive',
                    'cleaned_sessions','reaped_groups')) and stats['failed']==0, 'bad trial counts')
    data=(directory/'mutation.json').read_bytes()
    require(digest(data)==report['mutation_sha256'],'bad mutations')
    experiments=json.loads(data)
    require(len(experiments)==64 and len({m['id'] for m in experiments})==64 and
            all(m['status']=='KILLED' or (m['status']=='EQUIVALENT' and
                m['id'] in ('doctor-rollback-protect','doctor-trial-not-preferred')) for m in experiments),
            'incomplete mutation campaign')
