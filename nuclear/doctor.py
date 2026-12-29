"""One console binary for integrated diagnostics and interactive lab routes."""
import subprocess
from . import ROOT, VERSION
from .profiles import require

ROUTES = ('menu','shortcut','once','failures','bad-a','bad-both','vendor')


def binary():
    path = ROOT / 'doctor/nuclear-rescue'
    require(path.is_file(), 'run make doctor first')
    return path


def console(route):
    require(route in ROUTES, 'unknown lab event')
    return subprocess.run([binary(), route]).returncode


def report():
    result = subprocess.run([binary(), 'menu'], input='info\nusb-status\npower-status\nstorage-list\nquit\n',
                            capture_output=True, text=True, timeout=5, check=True)
    lines = result.stdout.splitlines()
    require(len(lines) >= 10 and lines[0] == 'DOCTOR/0.2 READ_ONLY' and
            lines[-1] == 'BYE' and lines.count('.') == 4 and
            not any(x.startswith('ERR') for x in lines), 'unexpected Doctor response')
    return dict(nuclear=VERSION, context='host diagnostics via simulated menu',
                protocol=lines[0], responses=[x for x in lines[1:-1] if x != '.'])
