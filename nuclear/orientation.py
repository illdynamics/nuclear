"""One device frame for replay, legacy exports and opt-in IIO readings."""
from dataclasses import dataclass
from math import isfinite, hypot
from pathlib import Path
import time
from .profiles import require
from .safe import blob


def validate_mount(m):
    require(isinstance(m, (tuple, list)) and all(type(i) is int for i in m) and
            sorted(map(abs, m)) == [1, 2, 3], 'expected a signed axis permutation')
    inversions = sum(abs(a) > abs(b) for i, a in enumerate(m) for b in m[i+1:])
    require((-1)**inversions * m[0]*m[1]*m[2] == 6, 'mount must preserve handedness')


@dataclass(frozen=True)
class Sample:
    t_ns: int  # CLOCK_MONOTONIC
    xyz: tuple  # m/s², positive up at rest
    device_frame: bool = False
    valid: bool = True


def legacy_export(row):
    """Sanitized SSP/BBD service export. No vendor protocol assumptions."""
    require(row['unit'] == 'm/s2' and row['clock'] == 'monotonic' and
            row['frame'] in ('sensor', 'device'), 'unknown sample semantics')
    return Sample(row['t_ns'], tuple(row['xyz']), row['frame'] == 'device', row['valid'])


def iio_sample(directory):
    """Read an explicitly selected Linux IIO directory with a common scale."""
    d = Path(directory)
    scale = float(blob(d / 'in_accel_scale',128))
    require(isfinite(scale) and scale > 0, 'bad scale')
    values = []
    for axis in 'xyz':
        base = 'in_accel_' + axis
        require(not (d / (base + '_scale')).exists(), 'per-axis scale unsupported')
        raw = int(blob(d / (base + '_raw'),128))
        offset = d / (base + '_offset')
        if not offset.exists():
            offset = d / 'in_accel_offset'
        values.append((raw + (float(blob(offset,128)) if offset.exists() else 0)) * scale)
    return Sample(time.monotonic_ns(), tuple(values))


def pose(s, mount):
    validate_mount(mount)
    require(type(s.t_ns) is int and s.t_ns >= 0 and type(s.device_frame) is bool,
            'invalid metadata')
    if s.valid is not True or len(s.xyz) != 3 or not all(
            type(x) in (float, int) and isfinite(x) for x in s.xyz):
        return None
    v = s.xyz if s.device_frame else tuple(s.xyz[abs(i)-1] * (1 if i > 0 else -1) for i in mount)
    norm = hypot(*v)
    if not 8.0 <= norm <= 11.6:
        return None
    axis = max(range(3), key=lambda i: abs(v[i]))
    if abs(v[axis]) < 0.85 * norm:
        return None
    return (('right', 'left'), ('top', 'bottom'), ('front', 'back'))[axis][v[axis] < 0]


class Rotation:
    def __init__(self, mount):
        validate_mount(mount)
        self.mount = tuple(mount)
        self.current = self.pending = None
        self.last = -1
        self.locked = False

    def lock(self, value):
        self.locked, self.pending = value, None

    def resume(self):
        self.pending, self.last = None, -1

    def feed(self, sample):
        value = pose(sample, self.mount)
        if sample.t_ns <= self.last:
            return self.current
        if sample.t_ns - self.last > 500_000_000:
            self.pending = None
        self.last = sample.t_ns
        if self.locked or value in (None, 'front', 'back'):
            self.pending = None
        elif value != self.pending:
            self.pending, self.since = value, self.last
        elif self.last - self.since >= 150_000_000:
            self.current = value
        return self.current
