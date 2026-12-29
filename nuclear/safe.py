"""Bounded local JSON import. Linux directory descriptors pin each ancestor."""
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import unicodedata

LIMIT = 262144


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_text(value, prose=False):
    for ch in value:
        if prose and ch in '\n\t':
            continue
        require(unicodedata.category(ch) not in ('Cc','Cs','Zl','Zp') and
                (prose or unicodedata.category(ch) != 'Cf'), 'invalid control or separator')


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate field')
        result[key] = value
    return result


def _root(path):
    """Return (root, rel) used to walk *path* without following symlinks.

    The repository is reached from the working directory; a repository that
    itself is reached through a symlink is refused.  On hosts whose system temp
    root is a symlink alias (macOS: /var -> private/var), the fixed system alias
    is resolved once and every remaining component below it is still opened with
    O_NOFOLLOW.
    """
    p = Path(path)
    if not p.is_absolute():
        return Path(os.getcwd()), p.parts
    tmp = Path(tempfile.gettempdir())
    resolved_tmp = Path(os.path.realpath(tmp))
    for alias in (tmp, resolved_tmp):
        for prefix in (alias, *alias.parents):
            try:
                rel = p.relative_to(prefix)
            except ValueError:
                continue
            return Path(os.path.realpath(prefix)), rel.parts
    return Path(os.path.realpath(p.anchor or os.sep)), p.parts[bool(p.anchor):]


def blob(path, limit=LIMIT):
    p = Path(path)
    check_text(str(p))
    require(p.name and '..' not in p.parts, 'unsafe path')
    dirflags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root, rel = _root(p)
    parent = os.open(root, dirflags)
    try:
        for part in rel[:-1]:
            child = os.open(part, dirflags, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(rel[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
    finally:
        os.close(parent)
    with os.fdopen(fd, 'rb') as stream:
        require(stat.S_ISREG(os.fstat(fd).st_mode), 'regular file required')
        data = stream.read(limit+1)
        require(len(data) <= limit, 'input limit')
        return data


def read(path):
    return parse(blob(path))


def parse(data):
    require(len(data) <= LIMIT, "input limit")
    def validate(v, depth, prose=False):
        require(depth <= 20, 'excessive nesting')
        if isinstance(v, (list, dict)):
            require(len(v) <= 512, 'collection limit')
            if isinstance(v, dict):
                for key,item in v.items():
                    validate(key, depth+1)
                    text_field = ((key == 'notes' and isinstance(item, list) and
                                   v.get('schema') in ('nuclear.board/v1','nuclear.board/v2')) or
                                  (key == 'limitations' and v.get('schema') == 'nuclear.evidence/v2'))
                    validate(item, depth+1, text_field)
            else:
                for item in v:
                    validate(item, depth+1, prose)
        elif isinstance(v, str):
            check_text(v, prose)
            require(len(v.encode()) <= 4096, 'string limit')
        elif isinstance(v, float):
            require(math.isfinite(v), 'nonfinite')
        elif type(v) is int:
            require(v.bit_length() <= 64, 'integer limit')
    try:
        value = json.loads(data.decode(), object_pairs_hook=unique)
        validate(value, 0)
        return value
    except RecursionError:
        raise ValueError('JSON depth limit') from None
