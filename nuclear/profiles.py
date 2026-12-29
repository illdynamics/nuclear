"""Resolve a reviewed source tree. No manifest may authorize a live device."""
import hashlib
import json
import re
from . import ROOT, VERSION


from .safe import read, unique, require, blob, check_text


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
    version = 1 if kind == 'provider' else 2
    require(obj['id'] == name and obj['schema'] == f'nuclear.{kind}/v{version}', 'incompatible package')
    return obj


def validate_graph(ps):
    owners, active, done = {}, set(), set()

    def visit(name):
        require(len(active) < 32, 'dependency depth')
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
        if p['operation'] == 'location':
            expected = {'network':('C3',True,'internet'), 'gnss':('C1',False,'gnss'),
                        'usb':('C4',False,'gnss')}
            require(p['source'] in expected, 'unknown location source')
            capability, remote, permission = expected[p['source']]
            require(p['axes'][1] == capability and p['network'] == remote and
                    permission in p['permissions'], 'location semantics')
        if p['axes'][1] == 'C4':
            require('usb' in p['permissions'] and 'usb_host' in p['requires'], 'external policy')
        require(owners.setdefault(p['resource'], p['owner']) == p['owner'], 'conflicting owners')
        require(type(p['inputs']) is list, 'bad inputs')
        linked = set()
        for link in p['inputs']:
            keys(link, 'provider format')
            dep = link['provider']
            require(isinstance(dep, str) and dep in ps, 'missing upstream provider')
            require(dep not in linked, 'duplicate edge')
            linked.add(dep)
            require(ps[dep]['output'] == link['format'], 'incompatible stage format')
            visit(dep)
        active.remove(name)
        done.add(name)

    for name in ps:
        require(ps[name]['id'] == name, 'provider identity')
        visit(name)
        upstream = set()
        def gather(node):
            if node in upstream:
                return
            upstream.add(node)
            for edge in ps[node]['inputs']:
                gather(edge['provider'])
        gather(name)
        resources = [ps[n]['resource'] for n in upstream if ps[n]['resource'] != 'hub']
        require(len(resources) == len(set(resources)), 'exclusive chain conflict')


def resolve(board):
    require(type(board) is str and board in catalog(), 'unknown board')
    b = migrate(read(ROOT / 'devices' / (board + '.json')))
    require(b['board'] == board, 'wrong board')
    validate_board(b)
    fam = package('family', b['family'], 'revision leads defaults architectures provenance')
    require(type(fam['revision']) is int and fam['revision'] > 0 and strings(fam['leads']), 'family')
    from .port import registry
    components = registry()
    parts = [components[c] for c in sorted(b['components'])]
    selected = set(b['components'])
    for c in parts:
        require(selected.issuperset(c['depends']) and selected.isdisjoint(c['conflicts']),
                'component dependency conflict')
    require(all(re.fullmatch('[a-z0-9_-]+',name) for name in selected), 'invalid component ID')
    ps = {p: package('provider', p, 'version operation source axes requires any_of permissions '
                     'resource owner network high_load inputs output priority') for p in b['providers']}
    validate_graph(ps)
    if all(b['match'].values()):
        matches = [read(ROOT/'devices'/(n+'.json')) for n in catalog()]
        require(exact_match(b['match'],matches) == board,'conflicting declared identity')
    if b['kind'] == 'lab':
        from .orientation import validate_mount
        validate_mount(b['mount'])
    # Bind the actual code and test inputs, excluding outputs, observations and credentials.
    sources = {}
    for pattern in ('nuclear/*.py', 'nuclear/*.xml', 'doctor/*.[ch]', 'doctor/Makefile', 'doctor/ramdisk.py',
                    'doctor/tests/*.*', 'tests/*.py', 'Makefile', 'doctor/VERSION'):
        for file in ROOT.glob(pattern):
            sources[str(file.relative_to(ROOT))] = hashlib.sha256(blob(file)).hexdigest()
    from .contracts import contract
    integration = compose(fam,b)
    data = dict(integration=integration, schema='nuclear.snapshot/v2', version=VERSION, board=b, family=fam,
                components=parts, providers=ps, contracts={n:contract(p) for n,p in ps.items()}, sources=sources, fact_sources={k: b['provenance'] for k in b if b[k] is not None}, release='blocked')
    data['build'] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return data


def blockers(profile):
    b = profile['board']
    issues = ['lab only' if b['kind'] == 'lab' else 'source only']
    for group in (b['match'], {k: b[k] for k in ('kernel','firmware','boot','recovery','architecture','soc_revision','region','calibration')}):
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


def migrate(b):
    require(type(b) is dict and type(b.get('board')) is str and
            type(b.get('family')) is str and 'schema' in b, 'invalid manifest')
    if b['schema'] == 'nuclear.board/v2':
        return b
    require(b['schema'] == 'nuclear.board/v1', 'unsupported board')
    keys(b, 'schema board family kind match kernel components usb host_verified providers '
            'mount firmware boot recovery notes')
    return dict(b, schema='nuclear.board/v2', architecture=None, manufacturer=b['board'].split('/')[0],
                soc_revision=None, region=None, calibration=None, fitted=[],
                track='synthetic' if b['kind'] == 'lab' else
                'experimental' if b['family'] in ('a11','tensor-g5') else 'research',
                provenance='v0.1 import, unverified')


def validate_board(b):
    keys(b, 'schema board family kind match kernel components usb host_verified providers '
            'mount firmware boot recovery notes architecture manufacturer soc_revision region calibration fitted track provenance')
    board = b['board']
    require(type(board) is str and type(b['family']) is str and
            b['schema'] == 'nuclear.board/v2', 'wrong board')
    keys(b['match'], 'compatible sku revision')
    require(strings(b['match']['compatible']) and strings(b['components']) and
            strings(b['providers']) and strings(b['notes']), 'invalid board lists')
    require(b['kind'] == ('lab' if board.startswith('lab/') else 'source'), 'wrong profile type')
    require(b['usb'] in ('peripheral', 'dual', 'unknown') and b['host_verified'] is False,
            'no USB host qualification in v0.2')
    require(re.fullmatch('[a-z0-9_-]+',b['family']) and
            (b['family'] == 'lab') == (b['kind'] == 'lab'), 'invalid family')
    expected = 'synthetic' if b['kind'] == 'lab' else (
        'experimental' if b['family'] in ('a11','tensor-g5') else 'research')
    require(all(re.fullmatch('[a-z0-9_-]+',x) for x in b['components'] + b['providers']), 'package ID')
    require(b['track'] == expected and b['manufacturer'] == b['board'].split('/')[0],
            'board identity conflict')
    require(re.fullmatch('[a-z0-9_-]+/[a-z0-9_-]+', b['board']), 'board id')
    check_text(board)
    require(isinstance(b['provenance'], str) and b['provenance'].strip(), 'missing provenance')
    check_text(b['provenance'])
    for value in [b[k] for k in ('soc_revision','region','architecture','calibration','kernel',
                                  'firmware','boot','recovery')] + [b['match'][k] for k in ('sku','revision')]:
        require(value is None or isinstance(value, str) and value.strip(), 'invalid fact')
    require(strings(b['fitted']) and set(b['fitted']) <= set(b['components']), 'fitted part')
    if b['mount'] is not None:
        from .orientation import validate_mount
        validate_mount(b['mount'])


def compose(family, board):
    """Family defaults are suggestions. The board explicitly narrows and extends them."""
    require(family['id'] == board['family'] and strings(family['defaults']) and
            strings(family['architectures']) and type(family['provenance']) is str and
            family['provenance'].strip(), 'family identity')
    require(not family['architectures'] or board['architecture'] in family['architectures'],
            'incompatible architecture')
    defaults, selected = set(family['defaults']), set(board['providers'])
    return dict(inherited=sorted(defaults & selected), disabled=sorted(defaults-selected),
                board_additions=sorted(selected-defaults))
