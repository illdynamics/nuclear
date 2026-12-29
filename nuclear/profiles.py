"""Resolve a reviewed source tree. No manifest may authorize a live device."""
import hashlib
import json
import re
from . import ROOT, VERSION


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate field: ' + key)
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique,
                      parse_constant=lambda x: require(False, 'invalid constant ' + x))


def keys(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), 'invalid fields: expected ' + names)


def strings(xs):
    return type(xs) is list and all(type(x) is str and x for x in xs) and len(xs) == len(set(xs))


def catalog():
    return sorted(str(p.relative_to(ROOT / 'devices').with_suffix(''))
                  for p in (ROOT / 'devices').glob('*/*.json'))


def package(kind, name, fields):
    require(type(name) is str and re.fullmatch(r'[a-z0-9_-]+', name), 'invalid package ID')
    directory = {'provider': 'providers', 'family': 'families', 'component': 'components'}[kind]
    obj = read(ROOT / 'hardware' / directory / (name + '.json'))
    keys(obj, 'schema id ' + fields)
    require(obj['id'] == name and obj['schema'] == f'nuclear.{kind}/v1', 'incompatible package')
    return obj


def validate_graph(ps):
    owners, active, done = {}, set(), set()

    def visit(name):
        require(name not in active, 'provider dependency cycle')
        if name in done:
            return
        active.add(name)
        p = ps[name]
        require(p['version'] == 1 and type(p['version']) is int, 'unsupported provider version')
        require(type(p['priority']) is int and p['priority'] >= 0, 'bad priority')
        require(type(p['network']) is bool and type(p['high_load']) is bool, 'policy flags required')
        for field in ('source', 'operation', 'owner', 'resource', 'output'):
            require(isinstance(p[field], str) and p[field], 'missing ' + field)
        for field in ('permissions', 'requires', 'any_of', 'axes'):
            require(strings(p[field]), 'invalid ' + field)
        require(p['permissions'], 'missing permission')
        require(len(p['axes']) == 3 and all(a in allowed.split() for a, allowed in
                zip(p['axes'], ('E1 E2 E3', 'C1 C2 C3 C4', 'R1 R2 R3'))), 'bad axes')
        require(owners.setdefault(p['resource'], p['owner']) == p['owner'], 'conflicting owners')
        require(type(p['inputs']) is list, 'bad inputs')
        for link in p['inputs']:
            keys(link, 'provider format')
            dep = link['provider']
            require(isinstance(dep, str) and dep in ps, 'missing upstream provider')
            require(ps[dep]['output'] == link['format'], 'incompatible stage format')
            visit(dep)
        active.remove(name)
        done.add(name)

    for name in ps:
        visit(name)


def resolve(board):
    require(board in catalog(), 'unknown board')
    b = read(ROOT / 'devices' / (board + '.json'))
    keys(b, 'schema board family kind match kernel components usb host_verified providers '
            'mount firmware boot recovery notes')
    require(b['board'] == board and b['schema'] == 'nuclear.board/v1', 'wrong board')
    keys(b['match'], 'compatible sku revision')
    require(strings(b['match']['compatible']) and strings(b['components']) and
            strings(b['providers']) and strings(b['notes']), 'invalid board lists')
    require(b['kind'] == ('lab' if board.startswith('lab/') else 'source'), 'wrong profile type')
    require(b['usb'] in ('peripheral', 'dual', 'unknown') and b['host_verified'] is False,
            'no USB host qualification in v0.1')
    fam = package('family', b['family'], 'revision leads')
    parts = [package('component', c, 'revision compatible candidate') for c in b['components']]
    ps = {p: package('provider', p, 'version operation source axes requires any_of permissions '
                     'resource owner network high_load inputs output priority') for p in b['providers']}
    validate_graph(ps)
    if b['kind'] == 'lab':
        from .orientation import validate_mount
        validate_mount(b['mount'])
    # Bind the actual code and test inputs, excluding outputs, observations and credentials.
    sources = {}
    for pattern in ('nuclear/*.py', 'nuclear/*.xml', 'doctor/*.[ch]', 'doctor/Makefile', 'doctor/ramdisk.py',
                    'doctor/tests/*.*', 'tests/*.py', 'Makefile', 'doctor/VERSION'):
        for file in ROOT.glob(pattern):
            sources[str(file.relative_to(ROOT))] = hashlib.sha256(file.read_bytes()).hexdigest()
    data = dict(schema='nuclear.snapshot/v1', version=VERSION, board=b, family=fam,
                components=parts, providers=ps, sources=sources, release='blocked')
    data['build'] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return data


def blockers(profile):
    b = profile['board']
    issues = ['lab only' if b['kind'] == 'lab' else 'source only']
    for group in (b['match'], {k: b[k] for k in ('kernel', 'firmware', 'boot', 'recovery')}):
        issues.extend('unresolved ' + name for name, value in group.items() if not value)
    return issues + ['no physical qualification', 'no deployment backend']


def exact_match(ident, boards):
    """Review aid only. No fallback to a partial compatible or family."""
    keys(ident, 'compatible sku revision')
    require(strings(ident['compatible']) and ident['compatible'] and
            all(isinstance(ident[k], str) and ident[k] for k in ('sku', 'revision')),
            'identity incomplete')
    matches = [b['board'] for b in boards if b['match'] == ident]
    require(len(matches) == 1, 'absent or ambiguous board')
    return matches[0]
