"""Evidence screening and non-executing update rehearsals."""
from .profiles import blockers, keys, require

METHODS = {
    'existing-recovery': ['confirm independent restore', 'operator restores compatible set'],
    'ab': ['validate inactive targets and retry budget', 'reserve trial via boot control'],
    'rauc': ['verify bundle and slot mapping', 'delegate slot status to RAUC integration'],
    'systemd-sysupdate': ['verify versioned transfer set', 'check separate boot selection'],
}
LEVELS = {
    'bring-up': ['cold-boot','failed-trial','restore','storage'],
    'handheld': ['input','display','power','thermal','wake','connectivity','privacy','update'],
    'phone': ['call-in','call-out','call-audio','sms','data','bearer','ring-wake'],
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
    accepted, seen = set(), set()
    for r in rows:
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
        if r['result'] == 'pass' and r['suite'] and r['timestamp'] and r['evidence']:
            accepted.add(op)
    return dict(level=level, missing=sorted(set(required) - accepted),
                blockers=blockers(profile), emergency_calls='unverified', release='blocked')
