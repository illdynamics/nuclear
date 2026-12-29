"""Evidence screening and non-executing update rehearsals."""
from datetime import datetime
import json
import re
from typing import Protocol

from .profiles import blockers, keys, require

METHODS = {
    'existing-recovery': ['confirm independent restore', 'operator restores compatible set'],
    'ab': ['validate inactive targets and retry budget', 'reserve trial via boot control'],
    'rauc': ['verify bundle and slot mapping', 'delegate slot status to RAUC integration'],
    'systemd-sysupdate': ['verify versioned transfer set', 'check separate boot selection'],
}
LEVELS = {
    'bring-up': ['cold-boot','failed-trial','restore','storage','recovery'],
    'handheld': ['input','display','power','thermal','wake','connectivity','privacy','update','charging','thermal-safety'],
    'phone': ['call-in','call-out','call-audio','sms','data','bearer','ring-wake','emergency-calling','call-reliability'],
}


def plan(profile, method):
    return dict(board=profile['board']['board'], build=profile['build'], method=method,
                actions=['match SKU, firmware, layout and boot state',
                         'verify image set, power, space, migration and rollback floor',
                         *METHODS[method], 'check build ID and mandatory local health',
                         'rehearse interruption and permitted restore via OEM or qualified Doctor'],
                doctor='read-only diagnostics only', blockers=blockers(profile), writable=False)


def assess(profile, rows, level):
    required = []
    require(level in LEVELS, 'unknown level')
    for key, items in LEVELS.items():
        required.extend(items)
        if key == level:
            break
    require(type(rows) is list, 'evidence array required')
    screened, seen = [], set()
    for r in rows:
        if isinstance(r,dict) and r.get('schema') == 'nuclear.evidence/v2':
            keys(r, FIELDS)
            binding = {k:r[k] for k in BINDINGS.split()}
            binding.update(board=profile['board']['board'], build=profile['build'])
            check_record(r,binding)
            screened.append(dict(test=r['test'],status='unverified'))
            continue
        keys(r, 'board build capability mode result kind suite timestamp evidence subset')
        require(r['result'] in ('pass','partial','fail','blocked','untested','not_applicable'),
                'invalid result')
        require(r['result'] != 'partial' or r['subset'], 'partial needs subset')
        if (r['board'] != profile['board']['board'] or r['build'] != profile['build'] or
                r['kind'] != 'physical' or r['mode'] != 'required'):
            continue
        op = r['capability']
        require(op not in seen, 'conflicting results')
        seen.add(op)
        # Legacy rows have no authenticated binding and cannot satisfy a gate.
    return dict(level=level, missing=sorted(set(required)), screened=screened,
                blockers=blockers(profile), emergency_calls='unverified', release='blocked')


# v2 receipts are supplied separately from verifier configuration.
BINDINGS = 'board board_revision firmware kernel provider_version build dependencies'
FIELDS = BINDINGS+' schema capability test environment timestamp result limitations artifact'
PHYSICAL = ('hardware_detected','physically_functional','physically_qualified')
PROGRESS = ('unknown','identified','implemented','offline_validated') + PHYSICAL
EXCEPTIONS = ('degraded','blocked','unsupported','regressed')
CAMERA = {'preview':[], 'autofocus':[], 'stabilization':[], 'hardware_isp':[],
          'recording':['preview'], 'app':['preview','recording']}


class Verifier(Protocol):
    def verify_production(self, payload: bytes, receipt: bytes) -> bool:
        """Authenticate trusted lab, artifact, device, test scope and freshness. Reject test keys."""
        ...


def check_record(row, binding, verifier=None, receipt=None):
    keys(row, FIELDS)
    keys(binding, BINDINGS)
    require(row['schema'] == 'nuclear.evidence/v2' and
            row['environment'] in ('synthetic','host','replay','physical') and
            row['result'] in ('pass','fail','blocked','partial'), 'invalid evidence')
    require(all(type(v) is str and v.strip() for k,v in row.items() if k != 'limitations')
            and type(row['limitations']) is str, 'incomplete record')
    require(all(re.fullmatch('[a-f0-9]{64}',row[k]) for k in ('build','dependencies')), 'digest')
    require(datetime.fromisoformat(row['timestamp'].replace('Z','+00:00')).tzinfo is not None, 'timezone')
    require(all(binding[k] == row[k] for k in binding), 'stale evidence')
    if row['environment'] != 'physical':
        return False
    payload = json.dumps(row, sort_keys=True, separators=(',',':')).encode()
    return bool(not row['board'].startswith('lab/') and verifier is not None and
                type(receipt) is bytes and receipt and verifier.verify_production(payload, receipt) is True)


def transition(current, target, capability, row, binding, verifier=None, receipt=None):
    trusted = check_record(row, binding, verifier, receipt)
    require(current in PROGRESS+EXCEPTIONS and row['capability'] == capability and
            row['test'] == capability+'.'+target, 'incorrect test scope')
    if target in EXCEPTIONS:
        require(row['result'] != 'pass', 'missing failure evidence')
        return target
    previous = current if current in PROGRESS else 'unknown'
    require(target in PROGRESS and PROGRESS.index(target) == PROGRESS.index(previous)+1
            and row['result'] == 'pass', 'invalid transition')
    require(target not in PHYSICAL or trusted, 'physical verification required')
    require(target != 'physically_qualified' or not row['limitations'], 'limited result')
    return target


def qualified_graph(graph, states):
    from .port import order
    accepted = set()
    for feature in order(graph):
        if states.get(feature) == 'physically_qualified' and accepted.issuperset(graph[feature]):
            accepted.add(feature)
    return sorted(accepted)
