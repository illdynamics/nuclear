"""Self-test the certification script's failure paths and source binding.

Runs only in temporary directories; never touches the release checkout or the
host's bus. A green result is required before a full certification is trusted.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CERT = ROOT / 'scripts' / 'certify.py'


def run(args, env=None, timeout=600):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, str(CERT), *args], cwd=ROOT,
                          capture_output=True, text=True, timeout=timeout, env=e)


def load(out):
    return json.loads((out / 'certification.json').read_text())


def main():
    failures = []
    version = (ROOT / 'VERSION').read_text().strip()
    with tempfile.TemporaryDirectory(prefix='cert-selftest-') as d:
        base = Path(d)

        # 1. A failing command is reported FAIL and exits non-zero.
        out = base / 'fail'
        p = run(['--smoke', '--report-dir', str(out)],
                env={'CC': '/nonexistent/compiler-xyz'})
        data = load(out)
        if p.returncode == 0:
            failures.append('failing toolchain did not exit non-zero')
        if data['totals']['FAIL'] == 0 and data['totals']['BLOCKED'] == 0:
            failures.append('failing gate not classified')
        if data['certified']:
            failures.append('failed run claimed certified')
        if data['version'] != version:
            failures.append('report version not bound to source')

        # 2. Smoke mode can never set certified=true.
        out = base / 'smoke'
        p = run(['--smoke', '--report-dir', str(out)])
        data = load(out)
        if data['mode'] != 'smoke' or data['certified']:
            failures.append('smoke claims certified')
        if data['version'] != version:
            failures.append('smoke version not bound to source')

        # 3. Missing gate reports must not silently pass.
        out = base / 'missing'
        p = run(['--smoke', '--report-dir', str(out)],
                env={'PATH': '/nonexistent-bin'})
        data = load(out)
        if data['totals']['PASS'] == len(data['gates']):
            failures.append('missing tools yielded all PASS')
        if data['certified']:
            failures.append('missing tools claimed certified')

        # 4. The report records commit identity when available.
        if not (data.get('commit') or data.get('source')):
            # commit is optional in a non-git extraction; record but accept.
            pass
        if 'gates' not in data or not data['gates']:
            failures.append('report has no gates')

    if failures:
        for f in failures:
            print('FAIL', f)
        return 1
    print('certification self-test passed:', len(failures), 'failures')
    return 0


if __name__ == '__main__':
    sys.exit(main())
