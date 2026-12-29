"""Decode selected offline records. No probing or driver loading."""
import hashlib
import json
import re
from .safe import LIMIT, blob, parse, require, check_text
from .profiles import strings, keys, migrate, validate_board

FORMATS = ('config','dt','modules','usb','manifest','sysfs')


def decode(kind, path, board):
    require(kind in FORMATS, 'unsupported format')
    raw = blob(path)
    require(raw, 'empty record')
    if kind == 'dt':
        require(raw.endswith(b'\0'), 'expected NUL-terminated compatible list')
        values = raw[:-1].decode('ascii').split('\0')
        require(all(re.fullmatch(r'[A-Za-z0-9_.,+#@/\-]{1,255}',v) for v in values),
                'invalid compatible')
    elif kind == 'manifest':
        row = migrate(parse(raw))
        validate_board(row)
        require(row['board'] == board, 'different manifest board')
        values = [board]+row['match']['compatible']
    elif kind == 'sysfs':
        row = parse(raw)
        keys(row,'schema source machine kernel interfaces dt_status component_leads release')
        require(row['schema']=='nuclear.inventory/v1' and row['source']=='sysfs'
                and row['release']=='blocked' and row['dt_status'] in
                ('unknown','scanned','incomplete','truncated') and strings(row['component_leads'])
                and type(row['interfaces']) is dict and
                all(isinstance(row[k],str) and row[k] for k in ('machine','kernel')), 'invalid sysfs export')
        values = list(row['component_leads'])
        for name,value in sorted(row['interfaces'].items()):
            require(re.fullmatch('[a-z0-9_]+',name) and (value in (None,'limit') or
                    type(value) is int and 0 <= value <= 512),'invalid interface count')
            values.append(name+'='+('unknown' if value is None else str(value)))
    else:
        entries = {}
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('record is not valid UTF-8') from None
        text = text.replace('\r\n','\n')
        for line in text.split('\n'):
            check_text(line)
            require(len(line.encode()) <= 4096 and line.isprintable() or not line,'invalid line')
            if not line:
                continue
            if kind=='config':
                disabled = re.fullmatch(r'# (CONFIG_[A-Za-z0-9_]+) is not set',line)
                if disabled:
                    line = disabled[1]+'=n'
                elif line.startswith('# CONFIG_'):
                    raise ValueError('malformed disabled option')
                elif line.startswith('#'):
                    continue
                require(re.fullmatch(r'CONFIG_[A-Za-z0-9_]+=(?:[ymn]|-?[0-9]+|0x[0-9a-fA-F]+|".*")',line),
                        'invalid config option')
                key = line.split('=',1)[0]
            elif kind=='modules':
                # One sanitized modinfo text record per file. No .ko execution.
                match = re.fullmatch(r'(name|vermagic|license|depends|firmware|alias): *(.*)',line)
                require(match and (match[2].strip() or match[1]=='depends'),'invalid module field')
                line = match[1]+'='+match[2].strip()
                key = line if match[1] in ('firmware','alias') else match[1]
            else:
                require(re.fullmatch('[0-9A-Fa-f]{4}:[0-9A-Fa-f]{4}',line),'expected VID:PID')
                key = line = line.lower()
            require(key not in entries, 'duplicate record')
            entries[key] = line
        if kind=='modules':
            require('name' in entries, 'module name missing')
        values = sorted(entries.values())
    require(strings(values) and 0 < len(values) <= 511, 'duplicate or excessive observations')
    result = dict(schema='nuclear.import/v1', board=board, identity=None, kernel=None, parts=[],
                  sources={kind:values+['sha256:'+hashlib.sha256(raw).hexdigest()]})
    require(len(json.dumps(result, indent=2, sort_keys=True).encode()) < LIMIT,
            'normalized output too large, use a smaller recorded subset')
    return result
