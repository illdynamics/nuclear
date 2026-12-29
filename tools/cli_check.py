"""Verify examples offline without selecting any live device paths."""
from pathlib import Path
import tempfile
import json
import subprocess
import sys
import shlex

calls=0


def run(cmd, status=0, contains=''):
    global calls
    args=shlex.split(cmd)
    p=subprocess.run([sys.executable,'-m','nuclear',*args],capture_output=True,
                     text=True,input='info\nquit\n',timeout=10)
    if p.returncode!=status or contains not in p.stdout+p.stderr or 'Traceback' in p.stderr:
        raise RuntimeError((cmd,p.returncode,p.stderr))
    calls+=1
    print(cmd, 'exit',status)
    return p.stdout


run('--version',contains=Path('VERSION').read_text().strip())
run('--help',contains='decode')
for cmd in ['boards','resolve lab/alpha','port samsung/beyond2lte','diff samsung/beyond2lte samsung/beyond1lte',
            'diff motorola/ocean fairphone/fp3','diff oneplus/enchilada xiaomi/beryllium',
            'plan motorola/ocean existing-recovery',"draft vendor/model sdm845 'local schematic revision 4'",
            'demo','demo --board lab/beta','demo --mode lean','demo --mode adaptive',
            'port lab/alpha --inventory examples/ports/alpha.json',
            'port lab/beta --inventory examples/ports/beta.json','doctor report']:
    json.loads(run(cmd))
for route in ['shortcut','once','failures','menu','bad-a','vendor','bad-both']:
    run('doctor '+route,3 if route=='bad-both' else 0,'route')
for cmd in ['preview','preview --html']:
    run(cmd,contains='SIMULATED')
for name in ['google/mustang','samsung/beyond2lte']:
    run('gate '+name+' --level phone',4,'emergency-calling')
run('resolve missing/board',1,'unknown board')
run('gate lab/alpha --evidence examples/evidence.json',1,'stale evidence')
run('decode lab/alpha usb examples/raw/kernel.config',1,'VID:PID')
with tempfile.TemporaryDirectory(dir='.') as tmp:
    path=Path(tmp)
    run(f'inventory --recorded {shlex.quote(str(path))}',contains='blocked')
    for axis,value in zip(('scale','x_raw','y_raw','z_raw'),('0.01','0','981','0')):
        (path/('in_accel_'+axis)).write_text(value)
    run(f'iio {shlex.quote(str(path))}',contains='9.81')
    f=path/'test.json'
    for mode,file in [('dt','compatible'),('usb','usb.txt'),('sysfs','sysfs.json'),
                      ('config','kernel.config'),('modules','module.txt'),('manifest',None)]:
        source='examples/raw/'+file if file else 'devices/lab/alpha.json'
        f.write_text(run(f'decode lab/alpha {mode} {source}'))
        run(f'port lab/alpha --inventory {shlex.quote(str(f))}',contains='blocked')
    p=json.loads(run('resolve lab/alpha'))
    row=json.loads(Path('examples/evidence.json').read_text())[0]
    row['build']=p['build']
    f.write_text(json.dumps([row]))
    run(f'gate lab/alpha --evidence {shlex.quote(str(f))}',4,'unverified')
    b=p['board']
    for k in 'architecture manufacturer soc_revision region calibration fitted track provenance'.split():
        del b[k]
    b['schema']='nuclear.board/v1'
    f.write_text(json.dumps(b))
    run(f'migrate {shlex.quote(str(f))}',contains='nuclear.board/v2')
run('port lab/intake --inventory examples/ports/intake.json',contains='lab-motion')
run('gate lab/intake --level phone',4,'blocked')
run('diff lab/alpha lab/intake',contains='lab-motion')
print(calls,'CLI checks passed')
