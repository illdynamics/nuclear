"""Build a deterministic Linux newc initramfs using local static binaries."""
import gzip, os, pathlib, subprocess, sys
buf=bytearray()
def pad():
    buf.extend(bytes(-len(buf)%4))
def entry(ino,name,mode,data=b'',major=0,minor=0):
    name=name.encode()+b'\0'
    fields=[ino,mode,0,0,2 if mode==0o40755 else 1,0,len(data),0,0,major,minor,len(name),0]
    buf.extend(b'070701'+b''.join(b'%08x'%i for i in fields)+name)
    pad()
    buf.extend(data)
    pad()
def readelf(binary):
    """Use the target-prefixed readelf when the cross toolchain provides one."""
    for name in (os.environ.get('READELF'), 'readelf',
                 'aarch64-linux-gnu-readelf', 'aarch64-unknown-linux-gnu-readelf'):
        if not name:
            continue
        try:
            return subprocess.check_output([name,'-lW',binary])
        except (FileNotFoundError, OSError):
            continue
    sys.exit('readelf not found; install binutils for the target')
entry(1,'dev',0o40755)
entry(2,'sys',0o40755)
entry(3,'dev/console',0o20600,b'',5,1)
for i,path in enumerate(['lab-init','doctor-agent'],4):
    headers=readelf(path)
    if b'INTERP' in headers or b'DYNAMIC' in headers:
        sys.exit('Use static non-PIE binaries')
    entry(i,'init' if i==4 else path,0o100755,pathlib.Path(path).read_bytes())
entry(6,'TRAILER!!!',0)
pathlib.Path('lab.cpio.gz').write_bytes(gzip.compress(buf,mtime=0))
