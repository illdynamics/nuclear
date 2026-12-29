"""Private-bus latency, throughput, idle CPU and memory measurements.

Runs one service on an isolated private dbus-daemon and measures startup
latency, request latency (median/p95/p99), concurrent throughput, idle CPU and
resident memory. Run only on a host with Gio, PyGObject and dbus-daemon.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from private_bus import daemon  # noqa: E402
from nuclear.bus import Gio, GLib, NAME, PATH  # noqa: E402

FLAGS = (Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT |
         Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION)


def connect(address):
    c = Gio.DBusConnection.new_for_address_sync(address, FLAGS, None, None)
    c.set_exit_on_close(False)
    return c


def call(c, method, sig='()', args=()):
    return c.call_sync(NAME, PATH, NAME, method, GLib.Variant(sig, args),
                       None, Gio.DBusCallFlags.NONE, 2500, None).unpack()


def percentile(values, p):
    values = sorted(values)
    if not values:
        return None
    idx = min(len(values) - 1, max(0, int(round((p / 100.0) * (len(values) - 1)))))
    return values[idx]


def proc_stats(pid):
    stat = Path(f'/proc/{pid}/stat').read_text().split()
    ticks = os.sysconf('SC_CLK_TCK')
    utime, stime = int(stat[13]) / ticks, int(stat[14]) / ticks
    rss_kb = None
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        if line.startswith('VmRSS:'):
            rss_kb = int(line.split()[1])
    return utime + stime, rss_kb


def main():
    samples = int(os.environ.get('BENCH_SAMPLES', '200'))
    rounds = int(os.environ.get('BENCH_ROUNDS', '5'))
    result = {}
    with daemon() as (address, _):
        env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address)
        # Startup latency: time from launch to name appearing on the bus.
        starts = []
        for _ in range(rounds):
            t0 = time.perf_counter()
            p = subprocess.Popen([sys.executable, '-m', 'nuclear.bus'], env=env)
            try:
                subprocess.run(['gdbus', 'wait', '--address', address, '--timeout', '6', NAME],
                               check=True, timeout=8, capture_output=True)
                starts.append(time.perf_counter() - t0)
            finally:
                p.terminate()
                p.wait(timeout=5)
        result['startup_latency_s'] = dict(n=len(starts), median=statistics_median(starts),
                                           p95=percentile(starts, 95), p99=percentile(starts, 99),
                                           values=starts)

        # Long-running service for latency/throughput/idle/resident measurements.
        service = subprocess.Popen([sys.executable, '-m', 'nuclear.bus'], env=env)
        try:
            subprocess.run(['gdbus', 'wait', '--address', address, '--timeout', '6', NAME],
                           check=True, timeout=8, capture_output=True)
            c = connect(address)
            # warm-up
            for _ in range(20):
                call(c, 'Describe')
            # request latency for Describe
            latency = []
            t0 = time.perf_counter()
            for _ in range(samples):
                s = time.perf_counter()
                call(c, 'Describe')
                latency.append((time.perf_counter() - s) * 1000.0)
            elapsed = time.perf_counter() - t0
            result['describe_latency_ms'] = dict(
                n=samples, median=statistics_median(latency), p95=percentile(latency, 95),
                p99=percentile(latency, 99), mean=sum(latency) / len(latency),
                throughput_per_s=samples / elapsed)
            # Acquire/Release latency
            lat = []
            for _ in range(min(samples, 100)):
                s = time.perf_counter()
                handle = call(c, 'Acquire', '(ss)', ('orientation', 'rotation'))[0]
                call(c, 'Release', '(s)', (handle,))
                lat.append((time.perf_counter() - s) * 1000.0)
            result['acquire_release_latency_ms'] = dict(
                n=len(lat), median=statistics_median(lat), p95=percentile(lat, 95),
                p99=percentile(lat, 99), mean=sum(lat) / len(lat))
            c.close_sync(None)
            # idle CPU over 2 seconds and resident memory
            cpu0, rss0 = proc_stats(service.pid)
            time.sleep(2.0)
            cpu1, rss1 = proc_stats(service.pid)
            result['idle_cpu_percent_2s'] = (cpu1 - cpu0) / 2.0 * 100.0
            result['rss_kb'] = rss1
        finally:
            service.terminate()
            service.wait(timeout=5)
    print(json.dumps(result, indent=2))
    return 0


def statistics_median(values):
    import statistics
    return statistics.median(values) if values else None


if __name__ == '__main__':
    sys.exit(main())
