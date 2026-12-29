"""One console binary for integrated diagnostics and interactive lab routes."""
import subprocess
import re
from . import ROOT, VERSION
from .profiles import require

ROUTES = ('menu','shortcut','once','failures','bad-a','bad-both','vendor')


def binary():
    path = ROOT / 'doctor/nuclear-rescue'
    require(not path.is_symlink() and not path.parent.is_symlink() and path.is_file(), 'run make doctor first')
    return path


def console(route):
    require(route in ROUTES, 'unknown lab event')
    return subprocess.run([binary(), route]).returncode


def report():
    result = subprocess.run([binary(), 'menu'], input='info\nusb-status\npower-status\nstorage-list\nquit\n',
                            capture_output=True, text=True, timeout=5, check=True)
    return parse(result.stdout)


def parse(response):
    require(len(response) < 4096 and response.endswith('\n') and '\r' not in response, 'framing')
    lines = response[:-1].split('\n')
    require(len(lines) >= 10 and lines[0] == 'DOCTOR/0.2 READ_ONLY' and
            lines[-1] == 'BYE' and lines.count('.') == 4 and
            not any(x.startswith('ERR') for x in lines), 'unexpected Doctor response')
    require(lines[1:3] == ['version=0.2 mode=read-only trust=unknown','.'] and
            lines[4] == '.' and lines[-4] == lines[-2] == '.', 'protocol order')
    for line, label, maximum in [(lines[3],'udc_entries',512),(lines[-3],'block_entries',512)] + [
            (line,'battery_pct',100) for line in lines[5:-4]]:
        value = line.removeprefix(label+'=')
        require(line.startswith(label+'=') and (value == 'unknown' or
                (value == 'limit' and maximum == 512) or
                (re.fullmatch('[0-9]{1,3}',value) and int(value) <= maximum)), 'invalid diagnostic')
    return dict(usb_data_link='unknown', nuclear=VERSION, context='host diagnostics via simulated menu',
                protocol=lines[0], responses=[x for x in lines[1:-1] if x != '.'])
