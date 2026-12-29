"""Mutation testing over isolated disposable copies. Never edits the release tree.

Each mutation is a (file, old, new) substitution applied to a fresh temporary
copy of the sources listed in SOURCES.  The dependent test command runs there.
A mutation is KILLED when the test command exits non-zero; SURVIVED when it
passes, meaning the suite cannot detect that defect.
"""
import sys
import shlex
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

# id, subsystem, file, old, new, test command, intent
MUTATIONS = [
    # --- authorization / caller identity ---
    ('auth-owner-compare', 'D-Bus/session', 'nuclear/broker.py',
     'if not l or l.caller != caller or (generation is not None',
     'if not l or (generation is not None',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept any caller as owner'),
    ('auth-grant-check', 'D-Bus/session', 'nuclear/broker.py',
     'if (not g or req.operation not in OPERATIONS or OPERATIONS[req.operation] not in g.permissions',
     'if (not g or req.operation not in OPERATIONS',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'skip permission check'),
    ('auth-release-owner', 'D-Bus/session', 'nuclear/broker.py',
     'if l and l.caller == caller:',
     'if l:',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'release foreign handle'),
    ('auth-endpoint-sender', 'D-Bus/endpoint', 'nuclear/bus.py',
     "if (conn != self.bus or not sender or not Gio.dbus_is_unique_name(sender)",
     "if (conn != self.bus",
     'env PYTHONPATH=tests:. /opt/homebrew/bin/python3.14 tests/bus_boundary.py', 'accept non-unique sender'),
    ('auth-generation', 'D-Bus/generation', 'nuclear/broker.py',
     "if not l or l.caller != caller or (generation is not None and (type(generation) is not int or generation != l.generation)):",
     "if not l or l.caller != caller or (generation is not None and type(generation) is not int):",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'ignore generation mismatch'),
    # --- resource invariants ---
    ('cap-off-by-one', 'broker/capacity', 'nuclear/broker.py',
     'if len(self.leases) >= 64:',
     'if len(self.leases) > 64:',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'allow 65 leases'),
    ('cap-count-two', 'broker/capacity', 'nuclear/broker.py',
     'if len(self.leases) >= 64:',
     'if len(self.leases) >= 63:',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'only allow 63 leases'),
    ('expire-no-drop', 'broker/expiry', 'nuclear/broker.py',
     "reason = 'expired' if self.clock() >= lease.expires else self._check(",
     "reason = None if self.clock() >= lease.expires else self._check(",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'never expire leases'),
    ('expire-boundary', 'broker/expiry', 'nuclear/broker.py',
     "reason = 'expired' if self.clock() >= lease.expires else self._check(",
     "reason = 'expired' if self.clock() > lease.expires else self._check(",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'treat expiry boundary as live'),
    ('tick-ignored', 'broker/expiry', 'nuclear/broker.py',
     '    def tick(self):\n        for lease in list(self.leases.values()):',
     '    def tick(self):\n        if False: for lease in list(self.leases.values()):',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'no expiry on tick'),
    ('max-energy-bound', 'broker/budget', 'nuclear/broker.py',
     'if req.max_energy is not None and energy > req.max_energy:',
     'if req.max_energy is not None and energy > req.max_energy + 1:',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'overrun max_energy by 1'),
    ('quality-bound', 'broker/quality', 'nuclear/broker.py',
     'if o.quality < req.minimum:',
     'if o.quality < req.minimum - 1:',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept quality below minimum'),
    ('busy-skip', 'broker/exclusive', 'nuclear/broker.py',
     "                        return 'busy'",
     "                        pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'skip exclusive busy check'),
    ('grant-cleanup', 'broker/lifecycle', 'nuclear/broker.py',
     "if grant is None:\n            self.grants.pop(caller, None)",
     "if grant is None:\n            pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'disconnect leaves grant'),
    ('disconnect-reconcile', 'D-Bus/endpoint', 'nuclear/bus.py',
     "            self.b.grant(peer, None)\n            self.reconcile(previous, (peer,))",
     "            pass",
     'env PYTHONPATH=tests:. /opt/homebrew/bin/python3.14 tests/bus_boundary.py', 'NameOwnerChanged ignored'),
    # --- provider lifecycle ---
    ('provider-loss-quarantine', 'broker/provider', 'nuclear/broker.py',
     'self.observations.pop(name, None)\n        self.cooldown[name] = self.clock() + (2, 4, 30)[count-1]',
     'self.cooldown[name] = 0',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'no quarantine on failure'),
    ('provider-restart-cooldown', 'broker/provider', 'nuclear/broker.py',
     'self.cooldown[name] = max(self.cooldown.get(name, 0), self.clock() + 2)',
     'self.cooldown[name] = 0',
     'python3 -m unittest discover -s tests -p "test_*.py"', 'restart ignores cooldown'),
    ('restart-clears-ready', 'broker/provider', 'nuclear/broker.py',
     "self.observations.pop(name, None)\n        self.cooldown[name] = max(self.cooldown.get(name, 0), self.clock() + 2)",
     "self.cooldown[name] = max(self.cooldown.get(name, 0), self.clock() + 2)",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'stale observation survives restart'),
    # --- parser / validation ---
    ('json-duplicate-keys', 'parser/json', 'nuclear/safe.py',
     "require(key not in result, 'duplicate field')",
     "pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept duplicate JSON keys'),
    ('json-nesting-limit', 'parser/json', 'nuclear/safe.py',
     "require(depth <= 20, 'excessive nesting')",
     "require(depth <= 200, 'excessive nesting')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'relax nesting limit'),
    ('json-collection-limit', 'parser/json', 'nuclear/safe.py',
     "require(len(v) <= 512, 'collection limit')",
     "require(len(v) <= 4096, 'collection limit')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'relax collection limit'),
    ('json-string-limit', 'parser/json', 'nuclear/safe.py',
     "require(len(v.encode()) <= 4096, 'string limit')",
     "require(len(v.encode()) <= 65536, 'string limit')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'relax string limit'),
    ('json-integer-limit', 'parser/json', 'nuclear/safe.py',
     "require(v.bit_length() <= 64, 'integer limit')",
     "require(v.bit_length() <= 512, 'integer limit')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'relax integer limit'),
    ('json-control-char', 'parser/text', 'nuclear/safe.py',
     "require(unicodedata.category(ch) not in ('Cc','Cs','Zl','Zp') and",
     "require(unicodedata.category(ch) not in ('Cs','Zl','Zp') and",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'allow C0 control characters'),
    ('json-nonfinite', 'parser/json', 'nuclear/safe.py',
     "require(math.isfinite(v), 'nonfinite')",
     "pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'allow NaN/Infinity'),
    ('safe-path-traversal', 'parser/path', 'nuclear/safe.py',
     "require(p.name and '..' not in p.parts, 'unsafe path')",
     "require(p.name, 'unsafe path')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'allow .. in path'),
    ('safe-symlink-follow', 'parser/path', 'nuclear/safe.py',
     "fd = os.open(rel[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)",
     "fd = os.open(rel[-1], os.O_RDONLY | os.O_NONBLOCK, dir_fd=parent)",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'follow final symlink'),
    ('decode-usb-dup', 'parser/decode', 'nuclear/decode.py',
     "require(key not in entries, 'duplicate record')",
     "pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept duplicate decoded records'),
    ('decode-config-disabled', 'parser/decode', 'nuclear/decode.py',
     "elif line.startswith('# CONFIG_'):\n                    raise ValueError('malformed disabled option')",
     "elif line.startswith('# CONFIG_'):\n                    continue",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'ignore malformed disabled config'),
    ('decode-size-limit', 'parser/decode', 'nuclear/decode.py',
     "require(len(json.dumps(result, indent=2, sort_keys=True).encode()) < LIMIT,",
     "require(len(json.dumps(result, indent=2, sort_keys=True).encode()) < LIMIT*2,",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept oversized normalized output'),
    ('validate-graph-cycle', 'profiles/graph', 'nuclear/profiles.py',
     "require(name not in active, 'provider dependency cycle')",
     "pass",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept provider cycle'),
    ('validate-graph-owner', 'profiles/graph', 'nuclear/profiles.py',
     "require(owners.setdefault(p['resource'], p['owner']) == p['owner'], 'conflicting owners')",
     "require(True, 'conflicting owners')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'allow conflicting resource owners'),
    ('validate-identity-board', 'profiles/identity', 'nuclear/profiles.py',
     "require(b['board'] == board, 'wrong board')",
     "require(True, 'wrong board')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept manifest for another board'),
    ('validate-board-kind', 'profiles/identity', 'nuclear/profiles.py',
     "require(b['kind'] == ('lab' if board.startswith('lab/') else 'source'), 'wrong profile type')",
     "require(True, 'wrong profile type')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept wrong profile kind'),
    ('validate-architecture', 'profiles/identity', 'nuclear/profiles.py',
     "require(not family['architectures'] or board['architecture'] in family['architectures'],\n            'incompatible architecture')",
     "require(True, 'incompatible architecture')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'ignore architecture mismatch'),
    # --- Doctor recovery policy ---
    ('doctor-rollback-protect', 'doctor/selector', 'doctor/doctor.c',
     'if (!b->metadata_ok || b->preferred > 1 || b->trial > 2 ||\n        b->tries > 2 || (!b->trial && b->tries) ||\n        b->trial == b->preferred+1) return ND_FALLBACK;',
     'if (!b->metadata_ok || b->preferred > 1 || b->trial > 2 ||\n        b->tries > 2 || (!b->trial && b->tries)) return ND_FALLBACK;',
     'make -C doctor test', 'equivalent: redundant guard; later healthy/verified checks catch it'),
    ('doctor-trial-verified', 'doctor/selector', 'doctor/doctor.c',
     'if (!good->verified || !good->healthy || b->slot[i].healthy)\n            return ND_FALLBACK;',
     'if (!good->healthy || b->slot[i].healthy)\n            return ND_FALLBACK;',
     'make -C doctor test', 'unverified known-good admitted'),
    ('doctor-choose-verified', 'doctor/selector', 'doctor/doctor.c',
     'if (b->slot[p].healthy && b->slot[p].verified)',
     'if (b->slot[p].healthy)',
     'make -C doctor test', 'select unverified slot as recovery'),
    ('doctor-tries-bound', 'doctor/selector', 'doctor/doctor.c',
     '        if (b->tries && b->slot[i].verified && reserve &&\n            reserve(ctx, i, b->tries-1)) return i ? ND_B : ND_A;',
     '        if (b->tries && b->slot[i].verified && reserve &&\n            reserve(ctx, i, b->tries-2)) return i ? ND_B : ND_A;',
     'make -C doctor test', 'spend wrong remaining attempt counter'),
    ('doctor-metadata-ok', 'doctor/selector', 'doctor/doctor.c',
     'if (!b->metadata_ok || b->preferred > 1 || b->trial > 2 ||',
     'if (b->preferred > 1 || b->trial > 2 ||',
     'make -C doctor test', 'select on invalid metadata'),
    ('doctor-trial-not-preferred', 'doctor/selector', 'doctor/doctor.c',
     'b->trial == b->preferred+1) return ND_FALLBACK;',
     'false) return ND_FALLBACK;',
     'make -C doctor test', 'equivalent: same redundant guard as rollback-protect'),
    ('doctor-bridge-vendor', 'doctor/bridge', 'doctor/nuclear.c',
     'if (!state || !state->profile_ok || state->vendor_requested) return ND_PASS;',
     'if (!state || !state->profile_ok) return ND_PASS;',
     'make -C doctor test', 'override OEM vendor request'),
    ('doctor-bridge-consume', 'doctor/bridge', 'doctor/nuclear.c',
     'else if (e.one_shot && b.metadata_ok && consume && consume(ctx, ND_ONCE)) {',
     'else if (e.one_shot && b.metadata_ok) {',
     'make -C doctor test', 'grant one-shot without spending budget'),
    ('doctor-bridge-budget', 'doctor/bridge', 'doctor/nuclear.c',
     'else if (e.normal_retries_exhausted && e.failed_normal_starts >= 3 &&\n               b.metadata_ok && consume && consume(ctx, ND_FAILURE)) {',
     'else if (e.normal_retries_exhausted && b.metadata_ok && consume && consume(ctx, ND_FAILURE)) {',
     'make -C doctor test', 'open menu after 1-2 failures'),
    ('doctor-verified-allowed', 'doctor/verified', 'doctor/verified.c',
     'b.slot[i].verified = b.slot[i].verified && p->image_allowed(ctx, i);',
     'b.slot[i].verified = b.slot[i].verified;',
     'make -C doctor test', 'ignore rollback floor on slot'),
    ('doctor-verified-watchdog', 'doctor/verified', 'doctor/verified.c',
     'if ((route == ND_A || route == ND_B) && !p->arm_watchdog(ctx, 30))\n        return ND_FALLBACK;',
     'if ((route == ND_A || route == ND_B) && !p->arm_watchdog(ctx, 30))\n        return route;',
     'make -C doctor test', 'boot without armed watchdog'),
    ('doctor-verified-oem', 'doctor/verified', 'doctor/verified.c',
     'if (oem || !(event.menu || event.shortcut || event.one_shot ||',
     'if (!(event.menu || event.shortcut || event.one_shot ||',
     'make -C doctor test', 'ignore OEM recovery route'),
    ('doctor-gesture-max', 'doctor/gesture', 'doctor/doctor.c',
     'if ((held && dt > 600) || (g->phase == 2 && dt > 500)) {',
     'if ((held && dt > 6000) || (g->phase == 2 && dt > 5000)) {',
     'make -C doctor test', 'accept arbitrarily long hold'),
    ('doctor-gesture-debounce', 'doctor/gesture', 'doctor/doctor.c',
     'if (dt < (held ? 60u : 80u)) {',
     'if (dt < 1u) {',
     'make -C doctor test', 'accept contact bounce'),
    ('doctor-agent-allowlist', 'doctor/agent', 'doctor/agent.c',
     'else if (!strcmp(s,"help")) puts("info usb-status storage-list power-status help quit");\n    else puts("ERR denied");',
     'else puts("ERR denied");',
     'sh -c "make -C doctor all >/dev/null && cd doctor && python3 tests/protocol.py && python3 tests/protocol_v025.py"', 'remove help from allowlist (expect killed by invalid-cmd style)'),
    ('doctor-agent-ctrls', 'doctor/agent', 'doctor/agent.c',
     "else if (c<32 || c>126 || len>=sizeof line-1) bad=1;",
     "else if (c>126 || len>=sizeof line-1) bad=1;",
     'sh -c "make -C doctor all >/dev/null && cd doctor && python3 tests/protocol.py && python3 tests/protocol_v025.py"', 'accept control characters'),
    ('doctor-agent-limit', 'doctor/agent', 'doctor/agent.c',
     'if (++requests>=128 || ferror(stdout)) return 0;',
     'if (++requests>=512 || ferror(stdout)) return 0;',
     'sh -c "make -C doctor all >/dev/null && cd doctor && python3 tests/protocol.py && python3 tests/protocol_v025.py"', 'unbounded request count'),
    # --- certification / release integrity ---
    ('release-version-check', 'release/inventory', 'tools/release_check.py',
     "if version != '0.2.5' or Path('doctor/VERSION').read_text().strip() != '0.2':",
     "if False:",
     'python3 tools/release_check.py', 'skip release metadata check'),
    ('package-traversal', 'release/archive', 'tools/package.py',
     "'..' not in Path(path).parts and '\\\\' not in path, 'unsafe source')",
     "'..' not in Path(path).parts, 'unsafe source')",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'accept backslash in archive name'),
    ('certify-fail-exit', 'certification', 'scripts/certify.py',
     "sys.exit(int(bool(counts['FAIL'] or counts['BLOCKED'])))",
     "sys.exit(int(bool(counts['FAIL'])))",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'blocked gate yields zero exit'),
    ('certify-smoke-certified', 'certification', 'scripts/certify.py',
     "complete = not args.smoke and counts['PASS']==len(rows)",
     "complete = counts['PASS']==len(rows)",
     'python3 -m unittest discover -s tests -p "test_*.py"', 'smoke run claims certified'),
    ('certify-source-binding', 'certification', 'scripts/certify.py',
     "version=Path('VERSION').read_text().strip(),\n              source_inventory_hash=_inv, host=distro, machine=platform.machine(),",
     "version='0.0.0',\n              source_inventory_hash=_inv, host=distro, machine=platform.machine(),",
     'python3 tools/certify_selftest.py', 'report not bound to source version'),
]


def run_mutation(work, command):
    try:
        p = subprocess.run(shlex.split(command), cwd=work, capture_output=True, text=True,
                           timeout=300, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        return p.returncode, (p.stdout + p.stderr)[-400:]
    except subprocess.TimeoutExpired:
        return 'timeout', 'timeout'


def main():
    only = sys.argv[1:] or None
    source = (ROOT / 'SOURCES').read_text().splitlines()
    results = []
    for mid, sub, rel, old, new, cmd, intent in MUTATIONS:
        if only and mid not in only:
            continue
        with tempfile.TemporaryDirectory(prefix='nuclear-mut-') as tmp:
            work = Path(tmp) / 'src'
            for path in source:
                if path == 'SOURCES':
                    continue
                target = work / path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, target)
            target = work / rel
            original = target.read_text()
            if original.count(old) != 1:
                results.append(dict(id=mid, subsystem=sub, intent=intent, status='INVALID',
                                    detail=f'pattern count {original.count(old)}'))
                print('INVALID', mid, 'pattern count', original.count(old))
                continue
            target.write_text(original.replace(old, new, 1))
            code, out = run_mutation(work, cmd)
            if code != 0:
                status = 'KILLED'
            elif intent.startswith('equivalent'):
                status = 'EQUIVALENT'
            else:
                status = 'SURVIVED'
            results.append(dict(id=mid, subsystem=sub, intent=intent, status=status,
                                exit=code, output=out))
            print(f'{status:8} {mid:28} {sub}  ({intent})')
    out = ROOT / 'reports' / 'v025'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'mutation.json').write_text(json.dumps(results, indent=2) + '\n')
    killed = sum(r['status'] == 'KILLED' for r in results)
    equiv = sum(r['status'] == 'EQUIVALENT' for r in results)
    survived = [r['id'] for r in results if r['status'] == 'SURVIVED']
    invalid = [r['id'] for r in results if r['status'] == 'INVALID']
    print(f'\n{killed} killed, {equiv} equivalent, {len(results)} total; survived={survived}; invalid={invalid}')
    return 0 if not survived and not invalid else 1


if __name__ == '__main__':
    sys.exit(main())
