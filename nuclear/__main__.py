"""Run from the repository root with python3 -m nuclear."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from . import VERSION
from . import doctor, inventory, qualification
from .broker import fixture, Request, Grant, Refused
from .orientation import Sample, pose, iio_sample
from .profiles import catalog, resolve, read, blockers


def demo(board, mode):
    b = fixture(board, mode)
    b.grant('demo', Grant(frozenset(('location','gnss','internet','motion')),
                          frozenset(('gnss','network','accel'))))
    req = Request('location', ('gnss','network'), 'navigation')
    loc = b.acquire('demo', req)
    hub = b.acquire('demo', Request('orientation', ('accel',), 'rotation'))
    first = b.access('demo', loc.handle)
    b.update(gnss=False)
    try:
        second = b.access('demo', b.acquire('demo', req).handle)
    except Refused as e:
        second = str(e)
    mount = resolve(board)['board']['mount']
    poses = []
    for v in [(0,1,0),(0,-1,0),(1,0,0),(-1,0,0),(0,0,1),(0,0,-1)]:
        x,y,z = v
        raw = v if board == 'lab/alpha' else (-y,x,z)
        poses.append(pose(Sample(0, tuple(i*9.81 for i in raw)), mount))
    return dict(simulated=True, board=board, mode=mode, first=first,
                revoked=loc.handle not in b.leases, next_request=second,
                shared_hub=b.access('demo', hub.handle), poses=poses)


def main():
    parser = argparse.ArgumentParser(prog='nuclear')
    parser.add_argument('--version', action='version', version=VERSION)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('boards')
    sub.add_parser('preview').add_argument('--html', action='store_true')
    new = sub.add_parser('draft')
    new.add_argument('board')
    new.add_argument('family')
    new.add_argument('origin')
    imp = sub.add_parser('port')
    imp.add_argument('board')
    imp.add_argument('--inventory', type=Path)
    sub.add_parser('migrate').add_argument('manifest', type=Path)
    from .decode import FORMATS
    decoder = sub.add_parser('decode', help='convert a recorded file into an untrusted import')
    decoder.add_argument('board')
    decoder.add_argument('format',choices=FORMATS)
    decoder.add_argument('file',type=Path)
    sub.add_parser('inventory').add_argument('--recorded',type=Path)
    sub.add_parser('iio').add_argument('directory', type=Path)
    d = sub.add_parser('demo')
    d.add_argument('--board', default='lab/alpha', choices=['lab/alpha','lab/beta'])
    d.add_argument('--mode', choices=['lean','selective','adaptive'], default='selective')
    sub.add_parser('doctor').add_argument('route', choices=('report',)+doctor.ROUTES)
    for name in ('diff','resolve','plan','gate'):
        p = sub.add_parser(name)
        p.add_argument('board')
        if name == 'diff':
            p.add_argument('second')
        if name == 'plan':
            p.add_argument('method', choices=qualification.METHODS)
        if name == 'gate':
            p.add_argument('--level', default='bring-up', choices=qualification.LEVELS)
            p.add_argument('--evidence', type=Path)
    a = parser.parse_args()
    rc = 0
    if a.command == 'preview':
        from .ui import DEMO, html, text
        print(html(DEMO) if a.html else text(DEMO))
        return 0
    if a.command == 'draft':
        from .port import draft
        result = draft(a.board,a.family,a.origin)
    elif a.command == 'port':
        from .port import port
        result = port(a.board, read(a.inventory) if a.inventory else None)
    elif a.command == 'migrate':
        from .profiles import migrate, validate_board
        result = migrate(read(a.manifest))
        validate_board(result)
    elif a.command == 'boards':
        result = {n: blockers(resolve(n)) for n in catalog()}
    elif a.command == 'decode':
        from .decode import decode
        from .port import port
        result = decode(a.format,a.file,a.board)
        port(a.board,result)
    elif a.command == 'inventory':
        result = inventory.collect(a.recorded) if a.recorded else inventory.collect()
    elif a.command == 'iio':
        result = vars(iio_sample(a.directory))
    elif a.command == 'doctor':
        if a.route != 'report':
            return doctor.console(a.route)
        result = doctor.report()
    elif a.command == 'demo':
        result = demo(a.board, a.mode)
    else:
        result = resolve(a.board)
        if a.command == 'diff':
            result = inventory.compare(result, resolve(a.second))
        elif a.command == 'plan':
            result = qualification.plan(result, a.method)
        elif a.command == 'gate':
            result = qualification.assess(result, read(a.evidence) if a.evidence else [], a.level)
            rc = 4
    print(json.dumps(result, indent=2, sort_keys=True))
    return rc


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError, Refused) as exc:
        if isinstance(exc,KeyError):
            sys.exit(f'nuclear: missing field or unknown reference {exc!s:.100}')
        if isinstance(exc,(TypeError,AttributeError)):
            sys.exit('nuclear: unexpected field type. Check the input schema.')
        sys.exit('nuclear: '+ascii(str(exc))[1:-1][:300])
