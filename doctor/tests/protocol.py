import subprocess
def run(data):
    p = subprocess.run(["./doctor-agent"], input=data, capture_output=True,
                       check=True, timeout=4)
    assert p.stdout.startswith(b"DOCTOR/0.2 READ_ONLY\n")
    return p.stdout.splitlines()[1:]
assert run(b"info\r\nquit\ninfo\n")==[b"version=0.2 mode=read-only trust=unknown",b".",b"BYE"]
for bad in [b"info\0",b"info\rjunk",b"\xff",b"",b"x"*64,b"x"*1024+b"info"]:
    assert run(bad+b"\nquit\n")==[b"ERR invalid",b".",b"BYE"]
for cmd in [b"flash",b"shell",b"mount",b"info;id",b"reboot",b"read /dev/block"]:
    assert run(cmd+b"\n")==[b"ERR denied",b"."]
assert run(b"info")==[]
assert run(b"info\n"*256).count(b".")==128
assert run(b"A"*8192+b"\ninfo\n")==[]
for cmd in [b"usb-status",b"power-status",b"storage-list"]:
    assert b"=" in run(cmd+b"\n")[0]
print("protocol tests passed")
