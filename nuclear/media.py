"""Single-plane metadata and producer handoff. No buffer mappings."""
from dataclasses import dataclass
from .safe import require

PATHS = ('dmabuf','v4l2','drm','gpu','pipewire','memfd','shm')


@dataclass(frozen=True)
class Layout:
    format: str
    width: int
    height: int
    stride: int
    size: int
    modifier: int = 0

    def validate(self):
        require(self.format in ('RAW10','RGBX','GRAY8'), 'format')
        bits = {'RAW10':10,'RGBX':32,'GRAY8':8}[self.format]
        require(all(type(i) is int for i in (self.width,self.height,self.stride,self.size,self.modifier))
                and 0 < self.width <= 16384 and 0 < self.height <= 16384
                and 0 <= self.modifier < 2**64 and self.width*bits <= self.stride*8
                and self.stride*self.height <= self.size <= 2**30, 'invalid layout')
        require(self.format != 'RAW10' or self.width % 4 == 0, 'raw packing')


def negotiate(layout, producer, consumer, tested, allow_copy=False):
    """Endpoints map transport to supported layouts. Tested binds this exact endpoint pair."""
    layout.validate()
    for path in PATHS:
        if layout not in producer.get(path,()) or layout not in consumer.get(path,()):
            continue
        if path in ('shm','memfd','pipewire'):
            if allow_copy is True and layout.modifier == 0:
                return path, 'copy'
        elif (path,layout) in tested:
            return path, 'direct'
    raise ValueError('incompatible endpoints')


class Buffer:
    def __init__(self, layout, owner, fenced=True):
        layout.validate()
        require(type(owner) is str and owner and type(fenced) is bool, 'owner or fence')
        self.layout, self.owner, self.fenced = layout, owner, fenced
        self.generation = 1

    def transfer(self, owner, generation, target=None, signalled=False):
        require(self.owner and owner == self.owner and type(generation) is int and
                generation == self.generation and (not self.fenced or signalled is True), 'stale or busy')
        require(target is None or type(target) is str and target, 'invalid target')
        self.owner = target
        self.generation += 1
        return self.generation
