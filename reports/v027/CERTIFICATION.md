# NUCLEAR v0.2.7 · certification evidence

## Scope

Extended native Linux certification of the code commit
`4c2a0be695207496c66b1f4d30e5548512be5df5` (the release commit adds only the
`reports/v027/` documentation; the release workflow re-runs extended
certification on the exact final commit and publishes that report) on
Fedora Linux 43 (Cloud Edition),
aarch64, GCC 15.2.1, Python 3.14.0, dbus-daemon 1.16.2, `BUS_WORKERS=8`.
Source inventory hash `3f97810a2333b3ec2dbc2c0f50bb857564b7a97fc92f704ee66423b610b7a5b3`.
Archive SHA-256 `b66a713e6bde141d9fe9a04d65495d152d7ac9a4cc721cbe0687f3feff02c02b`.
Mutation report SHA-256 `07eae8dd6f066407b66e90271c34c7a4ce29dc2433dd790c78eaa0a252dc55c8`.

## Gate result

35/35 PASS (`certified = true`, mode `extended`, 1531.8 s). Machine evidence:
`certification.json`, `mutation.json`, `performance.json`.

## Source identity and fail-closed behaviour

The certifier snapshots the declared `SOURCES` inventory before and after the
run: every entry must be a regular file, sorted, unique, mode-checked, and the
tree must contain no unlisted file or symlink; Git-tracked files must equal the
inventory; the working tree must be clean; the tree must not change during the
run. The last `certification.json` write is atomic. `validate_run.py` re-checks
the completed report against the live tree, the archive digest and the trial
counts.

## Certification self-verification (BAM 99)

`python3 tools/certify_selftest.py` — 19 fixture tests, all PASS:

1. recursion guard (nested certifier refused);
2. version guard (wrong release version refused);
3. inventory (missing entry, parent traversal, duplicate, unsorted, symlink,
   unexpected file, modified source);
4. gate failure (BLOCKED/FAIL/NOT RUN, wrong count, duplicate);
5. binding (wrong commit, wrong run, wrong digest, tampered log, missing log);
6. missing mandatory gate;
7. blocked gate;
8. incorrectly skipped gate;
9. wrong version;
10. wrong commit;
11. tampered evidence;
12. stale evidence;
13. missing evidence artifact;
14. modified source during certification (live re-snapshot);
15. unexpected source file;
16. duplicate inventory entry;
17. invalid certification mode;
18. interrupted report never certified;
19. subprocess failure propagation.

The certifier refuses `--smoke` with `--extended`, requires assertions
(`-O` refused), refuses in-tree output outside `out/`, kills the process group
on timeout, and propagates every subprocess failure.

## Independent CI run

GitHub Actions run
`https://github.com/illdynamics/nuclear/actions/runs/52623304278`
(commit `4c2a0be`): six verify jobs (native, bus, isolation, arm64, sanitizer,
reproducible) and the `certification` job (full mode) all succeeded.
`publish` was skipped because this is not a release commit.
