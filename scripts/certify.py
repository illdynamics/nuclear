"""Fail closed, preserve every attempted gate and keep logs outside SOURCES."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import secrets
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from evidence import snapshot, passed, digest, atomic, exit_code, validate
if os.getenv('NUCLEAR_CERT_ACTIVE'):
    sys.exit('recursive certification refused')
os.environ['NUCLEAR_CERT_ACTIVE']='1'


parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--smoke', action='store_true', help='development only')
mode.add_argument('--full', action='store_true', help='all gates (default)')
parser.add_argument('--check-deps', action='store_true')
parser.add_argument('--install-deps', action='store_true')
parser.add_argument('--report-dir', type=Path, default=Path('out/certification'))
parser.add_argument('--bus-runs', type=int, default=50, help='optional extra stage, 50..1000')
parser.add_argument('--extended', action='store_true', help='include extended endurance/stress gates')
args = parser.parse_args()
if args.smoke and args.extended:
    parser.error('extended requires full mode')
if not 50 <= args.bus_runs <= 1000:
    parser.error('expected 50..1000')
if args.bus_runs > 500 and not args.extended:
    parser.error('--bus-runs above 500 requires --extended')
if not __debug__ or os.getenv('PYTHONOPTIMIZE'):
    parser.error('assertions required')
host = platform.system()
distro = platform.freedesktop_os_release()['PRETTY_NAME'] if Path('/etc/os-release').exists() else host
if args.install_deps:
    if shutil.which('dnf'):
        cmd = ('dnf install make gcc glibc-static binutils openssl dbus-daemon glib2 '
               'python3-gobject gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu')
    elif shutil.which('apt-get'):
        cmd = ('apt-get install build-essential openssl dbus-daemon libglib2.0-bin python3-gi '
               'gir1.2-glib-2.0 gcc-aarch64-linux-gnu libc6-dev-arm64-cross binutils-aarch64-linux-gnu')
    else:
        sys.exit('No supported package manager')
    subprocess.run(([] if os.geteuid()==0 else ['sudo'])+cmd.split(), check=True)

def probe(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return '' if not p.returncode else shlex.join(cmd)+' '+(p.stderr or p.stdout).strip()
    except (OSError,subprocess.TimeoutExpired) as exc:
        return shlex.join(cmd)+' '+str(exc)


def need(*names):
    missing = [n for n in names if not shutil.which(n)]
    return 'missing '+', '.join(missing) if missing else ''


bus = os.getenv('BUS_PYTHON')
gio = 'from gi.repository import Gio, GLib; import sys; assert sys.version_info >= (3,10) and __debug__'
if not bus:
    bus = next((p for p in (sys.executable,'/usr/bin/python3','/opt/homebrew/bin/python3')
                if not probe([p,'-c',gio])),sys.executable)
os.environ['BUS_PYTHON'] = bus
local = probe([bus,'-c',gio])
socket = probe([bus,'-c',"""import socket,tempfile
with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_UNIX) as s:
    s.bind(d+'/probe')
    s.listen(1)"""])
live = local or need('dbus-daemon','gdbus') or socket
cc = os.getenv('CC','cc')
native = need('make',cc,'python3','ar')
cross = os.getenv('ARM_CC','aarch64-linux-gnu-gcc')
core = '' if shutil.which('clang') else need(cross)
static = need(cross)
if not static:
    libc = subprocess.check_output([cross,'-print-file-name=libc.a'],text=True).strip()
    if not Path(libc).is_file():
        static = f'{cross} -print-file-name=libc.a returned {libc}, missing target static libc'
linux = '' if host=='Linux' else 'requires Linux'
print(distro, platform.machine(),sys.version.split()[0],bus,flush=True)
if args.check_deps:
    errors = [native,live,core,static,linux,need('openssl','readelf','sha256sum')]
    for error in filter(bool,errors):
        print(error)
    sys.exit(int(any(errors)))

out = args.report_dir.resolve()
out.mkdir(parents=True,exist_ok=True)
if out==Path.cwd() or (Path.cwd() in out.parents and out.relative_to(Path.cwd()).parts[0]!='out'):
    sys.exit('use out/ or an external directory')
run_id=os.environ.get('NUCLEAR_RUN_ID') or secrets.token_hex(16)
atomic(out/'run-id', (run_id+'\n').encode())
for item in ('certification.json','certification.md','mutation.json'):
    (out/item).unlink(missing_ok=True)
os.environ['NUCLEAR_RESULTS']=str(out)
before=snapshot()
rows = []
start = time.monotonic()


def gate(name, command, reason='', *, extended=False, timeout=240):
    t = time.monotonic()
    log = out/(name+'.log')
    status = 'NOT RUN' if extended and args.smoke else 'BLOCKED' if reason else 'FAIL'
    code = None
    log.unlink(missing_ok=True)
    with log.open('x') as stream:
        print('$ '+command,file=stream,flush=True)
        if status == 'FAIL':
            try:
                with subprocess.Popen(shlex.split(command),stdout=stream,stderr=subprocess.STDOUT,
                                      start_new_session=True) as p:
                    try:
                        code = p.wait(timeout=timeout)
                    except BaseException:
                        os.killpg(p.pid,signal.SIGKILL)
                        p.wait(timeout=5)
                        raise
                if code == 0:
                    status = 'PASS'
            except (OSError,subprocess.TimeoutExpired) as exc:
                print(exc,file=stream)
        else:
            print('smoke mode' if status=='NOT RUN' else reason,file=stream)
    detail = log.read_text(errors='replace')
    if name=='lsan' and 'LeakSanitizer has encountered a fatal error' in detail and 'ERROR: ' not in detail:
        status = 'BLOCKED'
    rows.append(dict(gate=name,command=command,status=status,exit=code,log=log.name,
                     sha256=digest(log.read_bytes()), seconds=round(time.monotonic()-t,3),detail=detail[-900:]))
    if name.startswith('live-'):
        for entry in detail.splitlines():
            if entry.startswith('{"requested"'):
                print(entry,flush=True)
    print(status,name,flush=True)


with tempfile.TemporaryDirectory(prefix='nc-cert-') as work:
    os.environ['TMPDIR'] = str(Path(work).resolve())
    # The host compiler, probes and each mandatory runtime have separate evidence.
    gate('toolchain','env '+cc+' --version',native)
    gate('native','make test',native)
    gate('selector','make -C doctor test',native)
    gate('cli','make cli-test',native)
    gate('demo','make demo',native)
    gate('review','sh tools/review-test.sh',need('openssl'))
    gate('analysis','make analyze',native)
    gate('host-ramdisk','make lab',linux or native)
    gate('host-inspection','python3 tests/ramdisk.py',linux or native)
    for cls in ('Inputs','Invariants'):
        gate(cls.lower(),'env PYTHONPATH=tests:. python3 -m unittest -v test_diamond.'+cls)
    gate('harness','python3 -m unittest discover -s tests -p test_harness.py')
    gate('parser-fuzz','python3 tools/fuzz.py 10000',native)
    gate('mutation','python3 tools/mutate.py',native or local,extended=True,timeout=1800)
    gate('certify-selftest','python3 tools/certify_selftest.py',native,timeout=1200)
    gate('local','make bus-local',local)
    if args.extended:
        os.environ['BUS_EXTENDED']='1'
    for n in sorted({1,10,50,100,500,args.bus_runs}):
        gate('live-'+str(n),f'env BUS_RUNS={n} make bus-test',live,extended=n>1,timeout=50*n+60)
    if args.extended and args.bus_runs!=1000:
        gate('live-1000','env BUS_EXTENDED=1 BUS_RUNS=1000 make bus-test',live,timeout=50*1000+120)
    os.environ.pop('BUS_EXTENDED',None)
    for target in ('clients','faults','policy'):
        gate(target,'make bus-'+target,live,extended=True)
    if args.extended:
        gate('clients-extended','env BUS_EXTENDED=1 make bus-clients',live,timeout=400)
    gate('asan-ubsan','env ASAN_OPTIONS=detect_leaks=0 make sanitize',native,extended=True)
    gate('lsan','env ASAN_OPTIONS=detect_leaks=1 make sanitize',native or linux,extended=True)
    gate('arm64-core','make arm64',core,extended=True)
    gate('arm64-static-and-embedded','make arm64-linux',static,extended=True)
    gate('version-and-inventory','python3 tools/release_check.py')
    gate('package','make package')
    gate('clean-archive','python3 tools/verify_zip.py',linux or native,extended=True,timeout=480)
    gate('reproducible','make reproducible',linux or native,extended=True,timeout=600)
mode='smoke' if args.smoke else 'extended' if args.extended else 'full'
try:
    after=snapshot()
    stable=(before==after and not after['dirty'])
    message=str(after)
except (ValueError,OSError,subprocess.SubprocessError) as exc:
    stable=False
    message=str(exc)
data=('$ compare-source\n'+message+'\n').encode()
atomic(out/'identity.log',data)
rows.append(dict(gate='identity',command='compare-source',status='PASS' if stable else 'FAIL',
                 exit=0 if stable else 1,log='identity.log',sha256=digest(data),detail=message))
counts=Counter(r['status'] for r in rows)
complete=passed(mode,rows,args.bus_runs)
archive=Path('dist','NUCLEAR-v'+before['version']+'.zip')
mutation=out/'mutation.json'
report=dict(**before,run_id=run_id,host=distro,machine=platform.machine(),
            compiler=rows[0]['detail'],bus_python=bus,mode=mode,extra=args.bus_runs,
            workers=int(os.getenv('BUS_WORKERS','1')),
            archive_sha256=digest(archive.read_bytes()) if archive.exists() else None,
            mutation_sha256=digest(mutation.read_bytes()) if mutation.exists() else None,
            certified=complete,totals={k:counts[k] for k in ('PASS','FAIL','BLOCKED','NOT RUN')},
            seconds=round(time.monotonic()-start,3),gates=rows)
if complete:
    validate(report,before,out,run_id)
lines=[f"# NUCLEAR {report['version']} · {mode}",'',distro,'',
       f"Commit {before['commit'] or 'archive'} · run {run_id}",
       f"Source inventory {before['source_inventory_hash']}",
       f"Archive SHA-256 {report['archive_sha256']}",
       f"Certified **{complete}** · {dict(counts)}",'',
       '|Gate|Result|Command|','|---|---|---|']
lines += [f"|[{r['gate']}]({r['log']})|{r['status']}|`{r['command']}`|" for r in rows]
atomic(out/'certification.md',('\n'.join(lines)+'\n').encode())
atomic(out/'certification.json',(json.dumps(report,indent=2)+'\n').encode())
print(report['totals'], 'certified',complete)
sys.exit(exit_code(rows) or int(not args.smoke and not complete))
