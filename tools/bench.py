"""Comparative performance measurements across source revisions.

Each revision is exported to an isolated disposable tree. The same workloads
run on the same host with the same compiler settings and measurement method.
Warm-up runs are discarded. Results are recorded with sample counts and
variability. This is host measurement evidence, not a performance promise.
"""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def export(rev, dest):
    archive = subprocess.run(['git', 'archive', rev], cwd=ROOT,
                             capture_output=True, check=True).stdout
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(['tar', '-x'], cwd=dest, input=archive, check=True)


def make(work, *args, **kw):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', LC_ALL='C', TZ='UTC')
    for key in ('MAKEFLAGS', 'MFLAGS', 'MAKELEVEL', 'PYTHONPATH'):
        env.pop(key, None)
    return subprocess.run(['make', *args], cwd=work, env=env,
                          capture_output=True, text=True, timeout=kw.get('timeout', 600))


def timed(fn, samples, warmup=1):
    for _ in range(warmup):
        fn()
    values = []
    for _ in range(samples):
        t0 = time.perf_counter()
        fn()
        values.append(time.perf_counter() - t0)
    values.sort()
    return dict(n=samples, median=statistics.median(values),
                p95=values[max(0, int(len(values) * 0.95) - 1)],
                min=values[0], max=values[-1],
                mean=statistics.mean(values), stdev=statistics.stdev(values) if samples > 1 else 0.0)


def measure(work, python):
    results = {}

    def run(cmd, **kw):
        return subprocess.run(cmd, cwd=work, capture_output=True, text=True,
                              timeout=kw.get('timeout', 600),
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH='.'))

    # Build Doctor once.
    make(work, 'doctor')

    # Native regression duration (full unittest discover).
    results['native_tests'] = timed(
        lambda: run([python, '-m', 'unittest', 'discover', '-s', 'tests']), 3)

    # Parser campaign: fuzz 10,000 mutations.
    results['parser_fuzz'] = timed(
        lambda: run([python, 'tools/fuzz.py', '10000']), 3)

    # Resource model 10,000 operations (test_v025 ResourceModel.test_model_10k).
    results['resource_model'] = timed(
        lambda: run([python, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_v025.py',
                     '-k', 'test_model_10k']), 3)

    # Doctor selector suite (983,040 combinations).
    results['doctor_selector'] = timed(
        lambda: subprocess.run(['./test-selector'], cwd=work / 'doctor',
                               capture_output=True, text=True, timeout=120), 3)

    # Doctor diagnostic command processing: info + quit through the agent.
    results['doctor_agent_info'] = timed(
        lambda: subprocess.run(['./doctor/doctor-agent'], input='info\nquit\n', cwd=work,
                               capture_output=True, text=True, timeout=30), 15)

    # Recovery startup: the lab init binary starts the agent and quits.
    results['recovery_startup'] = timed(
        lambda: subprocess.run(['./doctor/nuclear-rescue', 'menu'], input='info\nquit\n', cwd=work,
                               capture_output=True, text=True, timeout=30), 15)

    # Recovery artifact size: native lab archive bytes.
    make(work, 'lab')
    results['lab_archive_bytes'] = (work / 'doctor/lab.cpio.gz').stat().st_size

    return results


def main():
    revisions = sys.argv[1:] or ['v0.2.6', 'HEAD']
    python = os.environ.get('BENCH_PYTHON', sys.executable)
    out = {}
    with tempfile.TemporaryDirectory(prefix='nuclear-bench-') as tmp:
        for rev in revisions:
            dest = Path(tmp) / rev.replace('/', '_')
            export(rev, dest)
            print('measuring', rev, flush=True)
            out[rev] = measure(dest, python)
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
