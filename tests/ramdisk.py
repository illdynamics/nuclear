"""Independently parse the generated newc and verify members and their modes."""
import gzip
from pathlib import Path

d = Path('doctor')
x = gzip.decompress((d/'lab.cpio.gz').read_bytes())
for name in ['dev','sys','dev/console','init','doctor-agent','TRAILER!!!']:
    assert x[:6] == b'070701'
    fields = [int(x[6+8*i:14+8*i],16) for i in range(13)]
    end = 110 + fields[11]
    assert x[110:end] == name.encode()+b'\0'
    offset = (end+3)&~3
    size = fields[6]
    if name in ('init','doctor-agent'):
        assert fields[1] == 0o100755
        assert x[offset:offset+size] == (d/('lab-init' if name=='init' else name)).read_bytes()
    else:
        assert not size
    if name=='dev/console':
        assert fields[1] == 0o20600 and fields[9:11] == [5,1]
    x = x[(offset+size+3)&~3:]
assert not x
print('Lab archive verified')
