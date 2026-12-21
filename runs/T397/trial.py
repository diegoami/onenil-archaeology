#!/usr/bin/env python3
"""T397: the shoot-out trials. The original plays one cup week (a final shown between two computer clubs, so nobody picks penalty takers) from the same start image many times; each trial sets the game's RandSeed (`DS:A51C`, F02) to a declared value,
which is what a different session start (Randomize from the timer) would give. Hooks record the shown match (E1F2 -> E008), `D904`'s two answers, the goals `8434` leaves in `DS:D0C4`/`D0C5` and the venue bytes of both clubs before and after.

    .cache/venv/bin/python runs/T397/trial.py --run --save league16 --lead 4 --trials 30      (takes .cache/capture.lock; writes trials-<save>-r<nnnn>.json: append-only)
    python3 runs/T397/trial.py --check

`--lead N` plays N weeks from the save first (its image is kept under `.cache/T397/`); every trial then plays the week after. The records hold seeds, club numbers, weeks and the decoded bytes read and written: no original byte (rule 14).
"""
import argparse
import fcntl
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
SEED_AT = 0xA51C
SITES = {'0AB9:E1F2': 'e1f2', '0AB9:E008': 'e008', '0AB9:E0AC': 'd904_first', '0AB9:E0F7': 'd904_second', '0AB9:E101': 'after_8434', '0AB9:E476': 'e1f2_end'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def seeds(n):
    return [(0x1F123BB5 * (k + 1) + 12345) & 0x7FFFFFFF for k in range(n)]


def make_hooks(g, state):
    def entry_bytes(guest, clubs, week):
        base = guest.far(0xD7CA)
        return {str(c): guest.mem(base + 0xAE * c + 3 * week - 0xAF, 1)[0] for c in clubs}

    def hook(site):
        def fn(guest):
            what = SITES[site]
            ev = {'at': what}
            clubs = (guest.rd(0xD6E4, 2), guest.rd(0xD6E6, 2))
            if what == 'e1f2':
                state['cur'] = {'club': guest.stack_word(4) & 0xFFFF, 'week': guest.stack_word(2) & 0xFFFF}
                ev.update(state['cur'])
                ev['venues_before'] = entry_bytes(guest, (state['cur']['club'],), state['cur']['week'])
            elif what == 'e008':
                ev.update(clubs=list(clubs), d2a=guest.rd(0xD2A, 1))
            elif what in ('d904_first', 'd904_second'):
                ev['answer'] = guest.reg('ax') & 0xFF
                ev.update(d0c4=guest.rd(0xD0C4, 1), d0c5=guest.rd(0xD0C5, 1), d086=guest.rd(0xD086, 1), d087=guest.rd(0xD087, 1))
            elif what == 'after_8434':
                ev.update(d0c4=guest.rd(0xD0C4, 1), d0c5=guest.rd(0xD0C5, 1))
            elif what == 'e1f2_end':
                cur = state.get('cur', {})
                ev['clubs'] = list(clubs)
                ev['venues_after'] = entry_bytes(guest, clubs, cur.get('week', 0)) if cur else {}
            state['events'].append(ev)
        return fn
    for site in SITES:
        g.code_hook(site, hook(site))


def run(save, lead, trials, policy, watch=None, skip=0, until=0):
    sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
    sys.path.insert(0, str(ROOT / 'tools' / 'data'))
    import oracle
    raw = (CACHE / 'saves' / save / 'SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy=policy)
    image = raw
    for _ in range(lead):
        image, info = o.week()
        print('lead week', image[oracle.WEEK], flush=True)
    private = CACHE / 'T397'
    private.mkdir(exist_ok=True)
    (private / f'{save}-lead{lead}.sav').write_bytes(image)
    out = []
    for seed in seeds(trials + skip)[skip:]:
        o = oracle.Oracle(image, team_policy=policy)
        state = {'events': []}
        if watch is not None:
            import configuration as cfg
            cfg.set_watch(o, watch)
        make_hooks(o.g, state)
        o.g.put(o.g.DS * 16 + SEED_AT, seed.to_bytes(4, 'little'))
        started = time.monotonic()
        try:
            after, info = o.week()
        except Exception as error:
            out.append({'seed': seed, 'error': repr(error), 'events': list(state['events'])})
            continue
        row = {'seed': seed, 'week': after[oracle.WEEK], 'seconds': round(time.monotonic() - started), 'draws': info['draws'], 'image_sha256': sha(after), 'events': list(state['events'])}
        out.append(row)
        (HERE / 'trials').mkdir(exist_ok=True)
        (HERE / 'trials' / f'trial-{save}-lead{lead}-seed{seed}.json').write_text(json.dumps({'task': 'T397', 'save': save, 'lead_weeks': lead, 'team_policy': policy, 'randseed_at': 'DS:A51C', **row}, indent=1) + '\n')
        shoot = [e for e in row['events'] if e['at'] == 'after_8434']
        d9 = [e['answer'] for e in row['events'] if e['at'].startswith('d904')]
        print('seed', seed, row['seconds'], 's d904', d9, 'shoot-out', [(e['d0c4'], e['d0c5']) for e in shoot], flush=True)
        if until and sum(1 for r in out if any(e['at'] == 'after_8434' for e in r.get('events', []))) >= until:
            break
    return {'task': 'T397', 'save': save, 'save_sha256': sha(raw), 'lead_weeks': lead, 'lead_image_sha256': sha(image), 'start_state_sha256': oracle.START, 'team_policy': policy,
            'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'randseed_at': 'DS:A51C', 'watch_setting': watch, 'trials': out}


def check():
    problems = []
    records = sorted(HERE.glob('trials-*-r*.json')) + sorted((HERE / 'trials').glob('trial-*.json'))
    for path in records:
        rec = json.loads(path.read_text())
        if rec.get('task') != 'T397' or not (rec.get('trials') or rec.get('events') is not None):
            problems.append(f'{path.name}: not a T397 trial record')
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T397 trial records ok:', len(records))
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--save')
    ap.add_argument('--lead', type=int, default=0)
    ap.add_argument('--trials', type=int, default=10)
    ap.add_argument('--policy', default='first-eligible-remaining-v1')
    ap.add_argument('--watch', type=int, default=None, help="set Watch match (0 or 1) through the original's own menu before each trial (T167)")
    ap.add_argument('--skip', type=int, default=0, help='the first seeds already used')
    ap.add_argument('--until', type=int, default=0, help='stop after this many trials with a shoot-out')
    ap.add_argument('--lead-image', default=None, help='start the trials from this private image (a lead already played)')
    a = ap.parse_args()
    if a.run:
        n = 1
        while (HERE / f'trials-{a.save}-r{n:04d}.json').exists():
            n += 1
        path = HERE / f'trials-{a.save}-r{n:04d}.json'
        with open(CACHE / 'capture.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            rec = run(a.save, a.lead, a.trials, a.policy, a.watch, a.skip, a.until)
        path.write_text(json.dumps(rec, indent=1) + '\n')
        print('wrote', path.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
