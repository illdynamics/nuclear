"""Generate offline review materials from the current source checkout."""
import json
from pathlib import Path
from nuclear.port import comparison, port
from nuclear.profiles import catalog, read
from nuclear.ui import DEMO, html


def save(name, value):
    Path('reports', name+'.json').write_text(json.dumps(value, indent=2, sort_keys=True)+'\n')


reports = {}
for board in catalog():
    inv = Path('examples/ports',board.split('/')[-1]+'.json')
    reports[board] = port(board,read(inv) if board.startswith('lab/') and inv.exists() else None)
save('ports',reports)
s10p,s10,ocean,fp3,op6,op6t,poco,apple,pixel = (
    'samsung/beyond2lte samsung/beyond1lte motorola/ocean fairphone/fp3 oneplus/enchilada '
    'oneplus/fajita xiaomi/beryllium apple/iphone-x google/mustang').split()
pairs=[(s10p,s10),(ocean,fp3),(op6,op6t),(op6,poco),(s10p,ocean),(s10p,op6)]
pairs.extend((src,dst) for dst in (apple,pixel) for src in (s10p,ocean,op6))
save('reuse',[comparison(*pair) for pair in pairs])
Path('reports/doctor.html').write_text(html(DEMO)+'\n')
save('intake',dict(rehearsal=reports['lab/intake'],reuse=comparison('lab/alpha','lab/intake')))
