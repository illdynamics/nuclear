"""Offline advisory matching. No data from an import enters the runtime broker."""
from . import ROOT
from .profiles import keys, require, strings, read, resolve, exact_match, blockers, catalog
from .qualification import LEVELS

SOURCES = set('dt acpi sysfs config modules usb pci i2c spi alsa v4l2 drm iio manifest firmware kernel'.split())
LISTS = 'revisions transports firmware electrical interfaces depends optional conflicts provides evidence'
PREDICATES = dict(revision='revisions', transport='transports', firmware='firmware', electrical='electrical')


def order(graph):
    result, active, seen = [], set(), set()

    def visit(name):
        require(name in graph and name not in active and len(active) < 64, 'missing or cyclic dependency')
        if name in seen:
            return
        active.add(name)
        for dep in sorted(graph[name]):
            visit(dep)
        result.append(name)
        active.remove(name)
        seen.add(name)

    for name in sorted(graph):
        visit(name)
    return result


def registry():
    records = {}
    for path in sorted((ROOT/'hardware/components').glob('*.json')):
        c = read(path)
        keys(c, 'schema id revision compatible candidate maintainer provenance license redistribution '+LISTS)
        require(c['schema'] == 'nuclear.component/v2' and c['id'] == path.stem and
                type(c['revision']) is int and c['revision'] > 0, 'component version')
        require(all(strings(c[k]) for k in LISTS.split()), 'component constraints')
        require(all(isinstance(c[k], str) and c[k].strip() for k in
                    'id compatible candidate maintainer provenance license redistribution'.split()), 'metadata')
        require(c['id'] not in records, 'duplicate component')
        records[c['id']] = c
    order({n: c['depends'] + [i for i in c['optional'] if i in records] for n,c in records.items()})
    return records


def match(parts, interfaces, records):
    chosen, gaps, missing, firmware = set(), {}, set(), {}
    for part in parts:
        keys(part, 'slot compatible revision transport firmware electrical source')
        slot = part['slot']
        require(part['source'] in SOURCES and isinstance(slot,str) and slot and slot not in gaps,
                'duplicate slot or invalid source')
        require(all(v is None or isinstance(v,str) and v for v in part.values()), 'invalid descriptor')
        candidates = [c for c in records.values() if c['compatible'] == part['compatible']]
        fits = []
        gaps[slot] = []
        for c in candidates:
            reasons = [k for k,field in PREDICATES.items() if part[k] not in c[field]]
            absent = sorted(set(c['interfaces']) - set(interfaces))
            firmware[c['id']] = c['firmware'] or None
            if reasons or absent:
                gaps[slot].append(dict(candidate=c['id'], mismatch=reasons, interfaces=absent))
            else:
                fits.append(c['id'])
        require(len(fits) <= 1, 'ambiguous component')
        if fits:
            chosen.add(fits[0])
            gaps[slot] = []
        else:
            for reason in gaps[slot]:
                missing.update(reason['interfaces'])
        if not candidates:
            gaps[slot] = ['new component investigation']
    graph = {}
    for name in sorted(chosen):
        c = records[name]
        require(chosen.isdisjoint(c['conflicts']), 'component conflict')
        graph[name] = c['depends'] + sorted(chosen.intersection(c['optional']))
    unresolved = sorted({dep for deps in graph.values() for dep in deps} - chosen)
    return dict(matched=sorted(chosen), assembly=[] if unresolved else order(graph),
                unresolved={k:v for k,v in gaps.items() if v}, dependencies=unresolved,
                interfaces=sorted(missing), firmware=firmware)


def kernel(record):
    keys(record, 'schema series architecture build abi dtb firmware modules interfaces')
    require(record['schema'] == 'nuclear.kernel/v1' and strings(record['interfaces']) and
            type(record['modules']) is dict, 'kernel record')
    require(all(isinstance(record[k], str) and record[k].strip()
                for k in 'series architecture build abi dtb firmware'.split()), 'kernel identity')
    for module, abi in record['modules'].items():
        require(module and abi == record['abi'], 'module ABI mismatch')
    return record['interfaces']


def port(board, inv=None):
    from .recovery import feasibility
    profile = resolve(board)
    b = profile['board']
    report = dict(board=board, draft=True, release='blocked', identity='unresolved',
                  family=profile['family'], candidate=b, blockers=blockers(profile),
                  recovery=feasibility(b), evidence=['board and family declarations only'],
                  tests=LEVELS, tasks=['verify SKU, board revision, region and boot authority',
                  'pin kernel, DT, module ABI, firmware and calibration', 'prove OEM restore independently',
                  'qualify each fitted component and run physical checklist'],
                  provider_leads=sorted(profile['providers']), providers=[], reusable=None)
    if inv is None:
        return report
    keys(inv, 'schema board identity sources parts kernel')
    require(inv['schema'] == 'nuclear.import/v1' and inv['board'] == board and
            type(inv['sources']) is dict and inv['sources'].keys() <= SOURCES and
            all(strings(v) for v in inv['sources'].values()) and type(inv['parts']) is list,
            'invalid inventory')
    require(all(type(p) is dict and type(p.get('source')) is str for p in inv['parts']), 'invalid part')
    require(all(p['source'] in inv['sources'] and p['compatible'] in inv['sources'][p['source']]
                for p in inv['parts']), 'unreferenced observation')
    observed = inv['identity']
    if observed is not None:
        keys(observed, 'compatible sku revision')
        require(strings(observed['compatible']) and all(observed[k] is None or
                isinstance(observed[k],str) and observed[k] for k in ('sku','revision')), 'identity')
        for k,v in b['match'].items():
            require(not v or not observed[k] or v == observed[k], 'identity conflict')
        if all(observed.values()):
            matches = [read(ROOT/'devices'/(n+'.json')) for n in catalog()]
            if any(row['match'] == observed for row in matches):
                require(exact_match(observed, matches) == board, 'different board')
                report['identity'] = 'exact declaration only'
        report['candidate'] = dict(b, match={k:v or observed[k] for k,v in b['match'].items()},
                                   provenance='draft with untrusted inventory')
    interfaces = kernel(inv['kernel']) if inv['kernel'] is not None else []
    if inv['kernel'] and b['architecture']:
        require(inv['kernel']['architecture'] == b['architecture'], 'architecture mismatch')
    records = registry()
    if b['kind'] != 'lab':
        records = {k:v for k,v in records.items() if not v['compatible'].startswith('lab,')}
    result = match(inv['parts'], interfaces, records)
    report.update(reusable=result, evidence=['untrusted offline '+s for s in sorted(inv['sources'])],
                  kernel_candidate=inv['kernel'], observations=inv['parts'])
    report['source_records'] = inv['sources']
    observed = {p['compatible'] for p in inv['parts']}
    identifiers = {k:{x for x in v if not x.startswith('sha256:')} for k,v in inv['sources'].items()}
    undeclared = {k:sorted(set(v)-observed) for k,v in identifiers.items()
                  if k in ('dt','i2c','spi','usb','pci','acpi') and set(v)-observed}
    report['unclassified_identifiers'] = undeclared
    if undeclared:
        report['tasks'].append('classify unmatched identifiers by source')
    if report['identity'] == 'exact declaration only':
        for name in result['assembly']:
            if name not in b['components']:
                report['tasks'].append('review new board component '+name)
                continue
            for provider in records[name]['provides']:
                p = profile['providers'].get(provider)
                if p and not p['inputs'] and set(p['requires']) <= set(interfaces) and (
                        not p['any_of'] or set(interfaces).intersection(p['any_of'])):
                    report['providers'].append(provider)
    for k in ('unresolved','dependencies','interfaces'):
        if result[k]:
            report['tasks'].append('investigate '+k+' — '+', '.join(sorted(result[k])))
    return report


def comparison(a,b):
    x,y = resolve(a)['board'], resolve(b)['board']
    return dict(pair=[a,b], target_overrides=resolve(b)['integration'], shared_family=x['family'] if x['family']==y['family'] else None,
                shared_components=sorted(set(x['components']) & set(y['components'])),
                shared_providers=sorted(set(x['providers']) & set(y['providers'])),
                additional_leads=sorted(set(y['components'])-set(x['components'])),
                different_fields=sorted(k for k in x if x[k]!=y[k]),
                unresolved=port(b)['blockers'], demonstrated_reuse=None, required_new_components=None,
                engineering_hours=None, physical_passes=0, basis='declared leads only')


def draft(board, family, origin):
    """Emit an unqualified new package without changing any files."""
    from .profiles import migrate, validate_board, package
    require(board not in catalog() and not board.startswith('lab/'), 'reserved board')
    package('family', family, 'revision leads defaults architectures provenance')
    b = migrate(dict(schema='nuclear.board/v1', board=board, family=family, kind='source',
                     match=dict(compatible=[],sku=None,revision=None), kernel=None, components=[],
                     usb='unknown', host_verified=False, providers=[], mount=None, firmware=None,
                     boot=None, recovery=None, notes=[]))
    b['provenance'] = origin
    validate_board(b)
    return b
