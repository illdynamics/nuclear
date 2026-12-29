# NUCLEAR v0.2.7 · comparative performance (BAM 97)

Controlled comparison on one native Linux host (Fedora Linux 43 Cloud Edition,
aarch64, GCC 15.2.1, Python 3.14.0) using the same method for every revision.
Revisions: `50b54a5` (v0.2.5), `a52187e` (v0.2.6), `4c2a0be` (v0.2.7). Each
source tree was exported cleanly and measured with the same commands. Warm-up
runs were discarded. Sample counts and variability are recorded. Raw data:
`performance.json`; harness: `tools/bench.py`, `tools/bench_bus.py`.

## Python / native workloads (median seconds, n=3; agent n=15)

| Workload | v0.2.5 | v0.2.6 | v0.2.7 | v0.2.7 vs v0.2.6 |
|---|---:|---:|---:|---|
| Native regression (`discover`) | 1.9605 | 1.9738 | 1.9036 | -3.6% |
| Parser campaign (10,000 mutations) | 0.3750 | 0.3626 | 0.3593 | -0.9% |
| ResourceModel 10,000 ops | 0.4024 | 0.4046 | 0.4012 | -0.8% |
| Doctor selector (983,040 combos) | 0.0065 | 0.0062 | 0.0062 | 0.0% |
| Doctor agent `info`+`quit` | 0.0004 | 0.0002 | 0.0003 | +0.0001 s |
| Recovery startup (`nuclear-rescue`) | 0.0004 | 0.0002 | 0.0002 | 0.0% |
| Native lab archive, bytes | 2,651,802 | 2,652,069 | 2,652,069 | 0 |

## D-Bus service (private daemon, n=200 Describe, n=50 Acquire+Release, 5 startups)

| Metric | v0.2.5 | v0.2.6 | v0.2.7 |
|---|---:|---:|---:|
| Startup latency median (s) | 0.0842 | 0.0737 | 0.0758 |
| Describe latency median (ms) | 0.432 | 0.386 | 0.382 |
| Describe p95 (ms) | 0.576 | 0.551 | 0.398 |
| Describe p99 (ms) | 0.642 | 1.219 | 0.411 |
| Describe throughput (req/s) | 2224.9 | 2359.6 | 2606.0 |
| Acquire+Release median (ms) | 0.828 | 0.728 | 0.716 |
| Idle CPU over 2 s (%) | 0.0 | 0.0 | 0.5 |
| Resident memory (VmRSS, kB) | 32812 | 32772 | 32820 |

## Interpretation

No regression is demonstrated between v0.2.6 and v0.2.7: native tests, parser
campaign, resource model, selector, agent, startup and D-Bus median/p95/p99 and
throughput are equal or improved within noise. The ~0.5% idle-CPU sample for
v0.2.7 is one 2-second sample at the host's tick resolution (0.5% = one tick);
resident memory is flat within ~50 kB. The v0.2.6 review's earlier Python
regression (parser 432.9 → 503.4 ms) is not reproduced under this controlled
single-host method and is superseded by these measurements.

## Reproducibility and method limits

- Timing is host-noise dependent; medians over repeated samples are reported,
  not single runs. Values are not a throughput or latency guarantee.
- All measurements ran on the same VM; they are not claims about a deployment
  target or physical device latency.

Acceptance for BAM 97: comparative data with warm-up, repeated samples,
medians, p95/p99 for D-Bus, concurrency throughput, idle CPU, resident memory,
resource-lifecycle behaviour and recovery artifact size, with no unexplained
regression. Satisfied.
