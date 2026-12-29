"""v0.2.5 protocol regressions: control chars, request cap, allowlist, framing."""
import subprocess

def run(data):
    p = subprocess.run(["./doctor-agent"], input=data, capture_output=True,
                       check=True, timeout=4)
    assert p.stdout.startswith(b"DOCTOR/0.2 READ_ONLY\n"), p.stdout[:40]
    return p.stdout.splitlines()[1:]

# Minimal allowlist: help is present, every other undocumented verb is denied.
assert run(b"help\n") == [b"info usb-status storage-list power-status help quit", b"."]
for cmd in (b"flash", b"shell", b"mount", b"reboot", b"read", b"write", b"exec",
            b"ls", b"cat", b"reboot", b"poweroff"):
    out = run(cmd + b"\n")
    assert out == [b"ERR denied", b"."], (cmd, out)

# Every non-printable ASCII byte inside a command must be rejected as invalid.
for byte in list(range(0, 32)) + [127, 255]:
    if byte in (10,):
        continue  # LF is the line terminator
    out = run(b"info" + bytes([byte]) + b"x\n")
    assert out == [b"ERR invalid", b"."], (byte, out)

# A line longer than 63 bytes is invalid, and does not leak into the next line.
assert run(b"x" * 64 + b"\ninfo\n")[0] == b"ERR invalid"
assert run(b"x" * 63 + b"\n")[0] == b"ERR denied"

# Request cap: at most 128 requests per session, then the stream closes.
out = run(b"info\n" * 256)
assert out.count(b".") == 128, out.count(b".")

# Total input cap: at most 8192 bytes per session.
out = run(b"A" * 8192 + b"\ninfo\n")
assert out == [], out

# CRLF is accepted exactly once; a stray CR is rejected.
assert run(b"info\r\n") == [b"version=0.2 mode=read-only trust=unknown", b"."]
assert run(b"info\r\r\n") == [b"ERR invalid", b"."]

# Invalid UTF-8 and embedded NUL are rejected, not treated as text.
assert run(b"\xff\n") == [b"ERR invalid", b"."]
assert run(b"info\x00\n") == [b"ERR invalid", b"."]

# EOF without a trailing newline discards the partial line.
assert run(b"info") == []

# BYE terminates only on the exact word 'quit', never on prefixes.
assert run(b"quitting\n") == [b"ERR denied", b"."]
print("v0.2.5 protocol regressions passed")
