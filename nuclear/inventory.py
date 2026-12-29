"""Small allowlisted inventory. No raw sysfs dumps or serials."""
from pathlib import Path
import platform
from . import ROOT
from .profiles import read

CLASSES = ('drm', 'video4linux', 'sound', 'power_supply', 'thermal',
           'typec', 'udc', 'input', 'block', 'wwan', 'net')


def count(path):
    try:
        i = 0
        for i, _ in enumerate(path.iterdir(), 1):
            if i > 512:
                return 'limit'
        return i
    except OSError:
        return None


def collect(root=Path('/sys')):
    dt = root / 'firmware/devicetree/base'
    known = {read(p)['compatible'] for p in (ROOT / 'hardware/components').glob('*.json')}
    matched = set()
    status = 'unknown'
    try:
        if dt.is_dir():
            status = 'scanned'
            for i, p in enumerate(dt.rglob('compatible')):
                if i >= 4096:
                    status = 'truncated'
                    break
                with p.open('rb') as f:
                    values = f.read(4096).decode('ascii', 'ignore').split('\0')
                matched.update(known.intersection(values))
    except OSError:
        status = 'incomplete'
    classes = {name: count(root / 'class' / name) for name in CLASSES}
    classes['iio'] = count(root / 'bus/iio/devices')
    return dict(schema='nuclear.inventory/v1', source='sysfs', machine=platform.machine(),
                kernel=platform.release(), interfaces=classes, dt_status=status,
                component_leads=sorted(matched), release='blocked')


NEXT = {
    'reusable': 'Replay the component test on this board.',
    'board description needed': 'Review wiring and compare the fitted part.',
    'integration missing': 'Check the controller and bound driver.',
    'unknown component': 'Read the exact compatible and revision.',
    'firmware missing': 'Review provenance and driver compatibility locally.',
    'new provider required': 'Define the missing service contract and owner.',
}


def finding(*, known, described, driver, firmware, provider):
    if not known:
        return 'unknown component'
    if not described:
        return 'board description needed'
    if not driver:
        return 'integration missing'
    if not firmware:
        return 'firmware missing'
    if not provider:
        return 'new provider required'
    return 'reusable'


def compare(a, b):
    left, right = a['board'], b['board']
    common = set(left['providers']) & set(right['providers'])
    findings = []
    for c in b['components']:
        label = finding(known=True, described=c['id'] in left['components'],
                        driver=bool(c['candidate']), firmware=bool(right['firmware']),
                        provider=bool(common))
        findings.append(dict(component=c['id'], candidate=c['candidate'], status=label,
                             next_test=NEXT[label], evidence='manifest only'))
    return dict(shared_family=left['family'] == right['family'],
                shared_provider_leads=sorted(common), target_findings=findings,
                added=sorted(set(right['components'])-set(left['components'])),
                removed=sorted(set(left['components'])-set(right['components'])),
                usb=[left['usb'], right['usb']], target_notes=right['notes'], release='blocked')
