#!/usr/bin/env python3
"""T160: the oracle's chain over the local corpus - the original's weeks from each save to the next
save of the same career, compared byte for byte (F160).

    .cache/venv/bin/python runs/T160/chain.py --plan     list the pairs
    .cache/venv/bin/python runs/T160/chain.py --run [--commit]
                                                         play every pair not yet in the record
                                                         (append-only; --commit pushes after each)
    .cache/venv/bin/python runs/T160/chain.py --check    the record's consistency, the week-4 ->
                                                         week-5 pair re-run byte for byte, and its
                                                         mutation (one score byte of the input)

Runs boot the emulator: they take .cache/capture.lock (CLAUDE.md rule 18) themselves.

Pairs. In a season, B follows A when B's week is the first later week among the saves whose
calendars and score bytes equal A's for A's weeks (T159's same_career; for a week-0 A, equal
fixtures, venues and kinds for all 58 weeks). Across a season end there is no such test: the one
pair is the T61 session's (runs/T61/private-backup-pending-r0001.json lists post-league30 and
new-season as members of one session's backup).

Each week's state is checked by T156's membership and T159's rules (the earlier weeks of the same
run are the same-career states T159's form-row check may need). Images stay under .cache/oracle/
(rule 14); the record holds digests, counts, verdicts and decoded results.
"""
import argparse
import fcntl
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
RECORD = HERE / 'chain-r0001.jsonl'
LOCK = CACHE / 'capture.lock'
IMAGES = CACHE / 'oracle'
sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
CROSS_SEASON = [('saves/post-league30/SAVE1.1-0', 'saves/new-season/SAVE1.1-0')]
IDENTITY = ('saves/interrupted-week-file/SAVE1.1-0', 'saves/league-one-verified/SAVE1.1-0')
MAX_WEEKS = 62
WATCH = 144042 + 0xF2          # R32 +0xF2: Watch match


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


t159 = module('t159check', 'runs/T159/check.py')
t156 = module('t156check', 'runs/T156/check.py')
league, world = t159.league, t159.world


def sha(b):
    return t159.sha(b)


def state(raw):
    lp = t159.league_file(bytes(raw))
    return league.State(world.World(bytes(raw), world.League(bytearray(lp.read_bytes()))))


def corpus():
    return {str(p.relative_to(CACHE)): p.read_bytes() for p in t159.corpus()}


def same_season_start(a, b):
    return all(a.entry(c, w)[:3] == b.entry(c, w)[:3] for c in range(1, world.CLUBS + 1)
               for w in range(1, league.WEEKS + 1))


def plan(saves):
    st = {k: state(v) for k, v in saves.items()}
    pairs = []
    for ka, a in sorted(st.items(), key=lambda kv: (kv[1].week(), kv[0])):
        later = [(kb, b) for kb, b in st.items() if b.week() > a.week() and
                 (t159.same_career(b, a, a.week()) if a.week() else same_season_start(a, b))]
        if later:
            first = min(b.week() for _, b in later)
            pairs += [(ka, kb) for kb, b in sorted(later) if b.week() == first]
    pairs += [p for p in CROSS_SEASON if p[0] in saves and p[1] in saves]
    return pairs


def rules(raw, earlier):
    """T156's membership and T159's rules on one oracle state."""
    s = state(raw)
    s.key = f'oracle week {s.week()}'
    errs = [f'membership: {e}' for e in t156.membership_errors(s.w)][:5]
    f = t159.facts(s, earlier + [s])
    return {'errors': errs + f['errors'][:5], 'form_rows': f['form_rows'],
            'start_order': f.get('start_order')}, s


def play(ka, kb, saves, mutate=None):
    import oracle                                       # needs unicorn: only for runs
    src = bytearray(saves[ka])
    if mutate:
        mutate(src)
    o = oracle.Oracle(bytes(src))
    target, want_week = saves[kb], saves[kb][oracle.WEEK]
    weeks, earlier, img = [], [state(bytes(src))], None
    earlier[0].key = ka                               # T159's facts name the states it compares
    outdir = IMAGES / sha(saves[ka])[:16]
    outdir.mkdir(parents=True, exist_ok=True)
    stopped = None
    for _ in range(MAX_WEEKS):
        t = time.monotonic()
        try:
            img, info = o.week()
        except oracle.NeedsInput as e:              # the human acted between the saves: a finding
            stopped = {'week': (img or src)[oracle.WEEK] + 1, 'screen_line': str(e)}
            print(f'  {ka} -> {kb}: stopped in week {stopped["week"]}: {e}', file=sys.stderr, flush=True)
            break
        info['seconds'] = round(time.monotonic() - t)
        info['rules'], s = rules(img, earlier)
        earlier.append(s)
        if not mutate:
            (outdir / f'week-{len(weeks) + 1:02d}-{img[oracle.WEEK]:02d}.1-0').write_bytes(img)
        weeks.append(info)
        print(f'  {ka} -> {kb}: week {img[oracle.WEEK]} in {info["seconds"]} s, {info["draws"]} draws',
              file=sys.stderr, flush=True)
        if img[oracle.WEEK] == want_week:
            break
    else:
        raise SystemExit(f'{ka} -> {kb}: week {want_week} not reached in {MAX_WEEKS} weeks')
    if stopped:
        return {'from': ka, 'from_sha256': sha(saves[ka]), 'to': kb, 'to_sha256': sha(target),
                'weeks_played': len(weeks), 'start_state_sha256': oracle.START, 'weeks': weeks,
                'final_sha256': sha(img or bytes(src)), 'verdict': 'stopped', 'stopped': stopped,
                'differing_blocks': []}
    diff = []
    for (dest, size), off in zip(oracle.save.BLOCKS, offsets()):
        n = sum(x != y for x, y in zip(img[off:off + size], target[off:off + size]))
        if n:
            diff.append({'block': dest, 'bytes_differing': n, 'size': size})
    return {'from': ka, 'from_sha256': sha(saves[ka]), 'to': kb, 'to_sha256': sha(target),
            'weeks_played': len(weeks), 'start_state_sha256': oracle.START, 'weeks': weeks,
            'final_sha256': sha(img), 'verdict': 'identical' if img == target else 'differs',
            'differing_blocks': diff}


def offsets():
    import save
    out, o = [], 0
    for _, size in save.BLOCKS:
        out.append(o)
        o += size
    return out


def recorded():
    if not RECORD.exists():
        return []
    return [json.loads(ln) for ln in RECORD.read_text().splitlines() if ln.strip()]


def locked():
    LOCK.parent.mkdir(exist_ok=True)
    f = open(LOCK, 'w')
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def commit(line_count):
    subprocess.run(['git', 'add', str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-q', '-m', f'T160 chain: {line_count} pairs recorded (append-only)\n\n'
                    'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], cwd=ROOT, check=True)
    subprocess.run(['git', 'push', '-q'], cwd=ROOT, check=True)


def check(saves):
    lines = recorded()
    if not lines:
        raise SystemExit('T160: no record')
    for r in lines:
        for k, key in (('from_sha256', 'from'), ('to_sha256', 'to')):
            if r[key] in saves and sha(saves[r[key]]) != r[k]:
                raise SystemExit(f'T160 FAILED: {r[key]} is not the recorded save')
        if r['verdict'] == 'stopped':
            if r['differing_blocks'] or not r.get('stopped', {}).get('screen_line') or \
                    r['final_sha256'] != (r['weeks'][-1]['image_sha256'] if r['weeks'] else r['from_sha256']):
                raise SystemExit(f'T160 FAILED: the stopped pair {r["from"]} -> {r["to"]} is inconsistent')
            continue
        if r['verdict'] not in ('identical', 'differs') or \
                (r['verdict'] == 'identical') != (r['final_sha256'] == r['to_sha256']) or \
                (r['verdict'] == 'identical') == bool(r['differing_blocks']):
            raise SystemExit(f'T160 FAILED: the verdict of {r["from"]} -> {r["to"]} contradicts its digests')
        if r['weeks'][-1]['image_sha256'] != r['final_sha256']:
            raise SystemExit(f'T160 FAILED: {r["from"]} -> {r["to"]}: the last week is not the final state')
    want = [r for r in lines if (r['from'], r['to']) == IDENTITY]
    if not want or want[0]['verdict'] != 'identical':
        raise SystemExit('T160 FAILED: the identity pair is not recorded identical')
    if set(map(tuple, ([r['from'], r['to']] for r in lines))) != set(plan(saves)):
        raise SystemExit('T160 FAILED: the record does not hold exactly the planned pairs')
    with locked():
        again = play(*IDENTITY, saves)
        bad = play(*IDENTITY, saves, mutate=lambda raw: raw.__setitem__(league.R31, raw[league.R31] ^ 0x11))
    if again['final_sha256'] != want[0]['final_sha256'] or again['verdict'] != 'identical':
        raise SystemExit('T160 FAILED: the identity pair did not reproduce')
    if bad['verdict'] != 'differs':
        raise SystemExit('mutation NOT refused: one score byte of the input')
    print(f'T160 ok: {len(lines)} pairs recorded, {sum(r["verdict"] == "identical" for r in lines)} identical; '
          f'the week-4 -> week-5 pair reproduced byte for byte; the mutated input differs '
          f'({", ".join(d["block"] for d in bad["differing_blocks"])})')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--commit', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    saves = corpus()
    if not saves:
        print('T160 skipped: no 96 saves under .cache (the original is private, rule 14)')
        return
    pairs = plan(saves)
    if a.plan:
        for p in pairs:
            print(f'{p[0]} (week {saves[p[0]][144042]}) -> {p[1]} (week {saves[p[1]][144042]})')
    if a.run:
        done = {(r['from'], r['to']) for r in recorded()}
        # A save with Watch match on (game state +0xF2: the two week-0 saves) plays the watched pitch,
        # about three hours a week under Unicorn: those pairs run last.
        for p in sorted(pairs, key=lambda p: saves[p[0]][WATCH] != 0):                                 # one capture per pair: the lock per pair
            if p in done:
                continue
            with locked():
                r = play(*p, saves)
            with open(RECORD, 'a') as f:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
                print(f'{p[0]} -> {p[1]}: {r["verdict"]} after {r["weeks_played"]} weeks '
                      f'{[d["block"] for d in r["differing_blocks"]]} {r.get("stopped", "")}', flush=True)
            if a.commit:
                commit(len(recorded()))
    if a.check:
        check(saves)


if __name__ == '__main__':
    main()
