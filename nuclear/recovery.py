"""Conservative deployment analysis. A missing edge is never proof of independence."""
from .port import order
from .safe import require

FAILURES = ('userspace','os_kernel','ordinary_recovery','shared_boot','partition_metadata',
            'vendor_firmware','storage','hardware')


def survival(graph, verified):
    require('doctor' in graph and set(verified) <= set(FAILURES), 'recovery scope')
    dependencies = {}
    for node in order(graph):
        dependencies[node] = set(graph[node])
        for dep in graph[node]:
            dependencies[node].update(dependencies[dep])
    return {f: 'dependent' if f in dependencies['doctor'] else
            'independent' if f in verified else 'unknown' for f in FAILURES}


def feasibility(b):
    graph = {'doctor':['selector','storage'], 'selector':['vendor_firmware'],
             'vendor_firmware':['hardware'], 'storage':['hardware'], 'hardware':[]}
    return dict(graph=graph, basis='proposed local image only', failures=survival(graph,()),
                architecture=b['recovery'], boot=b['boot'], board=b['board'],
                entries=['menu','volume-up-twice','authenticated-once'] if b['kind']=='lab' else [],
                prerequisites=['verify OEM priority and authorized selector','authenticate image and rollback floor',
                               'bound attempts and prove exit to verified menu'], repair=False, available=False)
