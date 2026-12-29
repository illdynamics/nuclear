"""Extract only fixed expected binaries from the locally built newc archive."""
from pathlib import Path
import gzip
import hashlib
import sys


def extract(root):
    data = gzip.decompress((root/'lab.cpio.gz').read_bytes())
    for name in ('dev','sys','dev/console','init','doctor-agent','TRAILER!!!'):
        if len(data)<110 or data[:6]!=b'070701':
            raise ValueError('bad newc header')
        fields = [int(data[6+8*i:14+8*i],16) for i in range(13)]
        end = 110+fields[11]
        offset = (end+3)&~3
        size = fields[6]
        if data[110:end]!=name.encode()+b'\0' or offset+size>len(data):
            raise ValueError('bad member or size')
        if name in ('init','doctor-agent'):
            body=data[offset:offset+size]
            source=root/('lab-init' if name=='init' else name)
            if fields[1]!=0o100755 or body!=source.read_bytes():
                raise ValueError('embedded executable mismatch')
            with (root/('embedded-'+name)).open('xb') as out:
                out.write(body)
            print(name,hashlib.sha256(body).hexdigest())
        elif size:
            raise ValueError('unexpected payload')
        data=data[(offset+size+3)&~3:]
    if data:
        raise ValueError('unexpected trailing data')


if __name__=='__main__':
    extract(Path(sys.argv[1]))
