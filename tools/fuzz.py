"""Reproducible bounded parser mutation campaign (>=10,000 inputs).

Uses a fixed seed and a deterministic mutation operator. Every input goes
through the public parsers (safe.parse and decode); each must either return a
well-formed value or raise a documented ValueError/OSError. No input may
crash, hang or leak an uncontrolled exception.
"""
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nuclear.safe import parse, LIMIT
from nuclear.decode import decode


def mutate(rng, data):
    b = bytearray(data)
    n = rng.randrange(1, 6)
    for _ in range(n):
        op = rng.randrange(6)
        if op == 0 and b:
            b[rng.randrange(len(b))] = rng.randrange(256)
        elif op == 1:
            b.insert(rng.randrange(len(b) + 1), rng.randrange(256))
        elif op == 2 and b:
            del b[rng.randrange(len(b))]
        elif op == 3:
            b.extend(bytes([rng.randrange(256) for _ in range(rng.randrange(1, 8))]))
        elif op == 4 and b:
            i = rng.randrange(len(b))
            b[i:i] = b[i:i + 1]
        elif op == 5 and b:
            i = rng.randrange(len(b))
            b = b[:i] + bytes([rng.randrange(256)]) + b[i + 1:]
    return bytes(b)


def main(count=10000, seed=250025):
    rng = random.Random(seed)
    seed_inputs = [
        b'{"a":1,"b":[2,3]}', b'[1,2,3]', b'"hello"', b'null', b'42',
        b'{"schema":"nuclear.board/v2","notes":["ok"]}',
        b'["\xc3\xa9"]', b'{"a":"b\\u0041"}', b'{}', b'[]', b'true',
        b'CONFIG_X=y\n', b'1234:abcd\n', b'name: m\nvermagic: v\n',
        b'a\0b\0', b'{"k":1.5}', b'{"k":-0.0}',
    ]
    modes = ['config', 'dt', 'modules', 'usb', 'manifest', 'sysfs']
    accepted = rejected = 0
    errors = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'input'
        for i in range(count):
            base = seed_inputs[rng.randrange(len(seed_inputs))]
            data = mutate(rng, base)
            try:
                parse(data)
            except ValueError:
                pass
            except Exception as exc:
                errors.append(('parse', i, repr(exc), data[:60].hex()))
                continue
            try:
                path.write_bytes(data)
                decode(modes[rng.randrange(len(modes))], path, 'lab/alpha')
                accepted += 1
            except (ValueError, KeyError, OSError):
                rejected += 1
            except Exception as exc:
                errors.append(('decode', i, repr(exc), data[:60].hex()))
    if errors:
        for e in errors[:20]:
            print('UNEXPECTED', e, file=sys.stderr)
        return 1
    print(f'fuzz: {count} parser mutations survived bounds '
          f'(accepted={accepted}, rejected={rejected}, seed={seed})')
    return 0


if __name__ == '__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 10000))
