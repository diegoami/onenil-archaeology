#!/usr/bin/env python3
"""T397: does the original's shoot-out (0AB9:E008 -> D904 -> 8434) happen, and what does it do? Plays weeks of the original from a corpus save through the differential oracle (T160) with code hooks, and records, for each shown match
(E1F2 -> E008): the week and the two clubs, the venue bytes of the two calendar entries before and after, `D904`'s two answers, and the goals `8434` leaves in `DS:D0C4`/`D0C5`.

    .cache/venv/bin/python runs/T397/scan.py --run --save league12-cup-qf --weeks 13     (takes .cache/capture.lock; writes scan-<save>-r<nnnn>.json: append-only)
    python3 runs/T397/scan.py --check                                                      (validates the records' shape: no originals needed)

The records hold counts, club numbers, weeks and the decoded bytes the routines read and write, digests: no original byte (rule 14); the saves stay in `.cache/saves/`.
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
SITES = {       # image address: what the visit means
    '0AB9:E1F2': 'e1f2',        # E1F2(club, week): the shown match
    '0AB9:E008': 'e008',        # E008(link): the result and the shoot-out
    '0AB9:E0AC': 'd904_first',  # after the first D904 call (AL: the match needs a decision)
    '0AB9:E0F7': 'd904_second', # after the second D904 call
    '0AB9:E101': 'after_8434',  # after 8434 (the shoot-out): DS:D0C4, D0C5 hold its goals
    '0AB9:E476': 'e1f2_end',    # E1F2's return
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(save, weeks, policy=None):
    sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
    sys.path.insert(0, str(ROOT / 'tools' / 'data'))
    import oracle
    raw = (CACHE / 'saves' / save / 'SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy=policy)
    g = o.g
    state = {'events': []}

    def entry_bytes(guest, club, week):
        base = guest.far(0xD7CA)
        return {str(c): guest.mem(base + 0xAE * c + 3 * week - 0xAF, 1)[0] for c in club}

    def hook(site):
        def fn(guest):
            try:
                body(guest)
            except Exception:
                import traceback
                traceback.print_exc()
                raise

        def body(guest):
            what = SITES[site]
            ev = {'at': what}
            clubs = (guest.rd(0xD6E4, 2), guest.rd(0xD6E6, 2))
            if what == 'e1f2':
                state['cur'] = {'club': guest.stack_word(4) & 0xFFFF, 'week': guest.stack_word(2) & 0xFFFF}
                ev.update(state['cur'])
                ev['venues_before'] = entry_bytes(guest, (state['cur']['club'],), state['cur']['week'])
            elif what == 'e008':
                ev.update(clubs=list(clubs), d0c4=guest.rd(0xD0C4, 1), d0c5=guest.rd(0xD0C5, 1), d2a=guest.rd(0xD2A, 1))
            elif what in ('d904_first', 'd904_second'):
                ev['answer'] = guest.reg('ax') & 0xFF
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
    out = []
    for number in range(weeks):
        state['events'].clear()
        started = time.monotonic()
        try:
            image, info = o.week()
        except Exception as error:      # the oracle stops where the original waits for an input it does not give
            out.append({'error': repr(error), 'events': list(state['events'])})
            break
        out.append({'week': image[oracle.WEEK], 'seconds': round(time.monotonic() - started), 'draws': info['draws'], 'image_sha256': sha(image), 'events': list(state['events'])})
        shoot = sum(1 for e in state['events'] if e['at'] == 'after_8434')
        print('week', out[-1]['week'], out[-1]['seconds'], 's', 'shown', sum(1 for e in state['events'] if e['at'] == 'e1f2'), 'shoot-outs', shoot, flush=True)
    return {'task': 'T397', 'save': save, 'save_sha256': sha(raw), 'start_state_sha256': oracle.START, 'team_policy': policy,
            'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'weeks': out}


def check():
    problems = []
    records = sorted(HERE.glob('scan-*-r*.json'))
    for path in records:
        rec = json.loads(path.read_text())
        if rec.get('task') != 'T397' or not rec.get('weeks'):
            problems.append(f'{path.name}: not a T397 scan')
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T397 scan records ok:', len(records))
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--save')
    ap.add_argument('--weeks', type=int, default=4)
    ap.add_argument('--policy', default=None, help="the oracle's declared team policy (T160's first-eligible-remaining-v1) for weeks in which the original waits for a team change")
    a = ap.parse_args()
    if a.run:
        n = 1
        while (HERE / f'scan-{a.save}-r{n:04d}.json').exists():
            n += 1
        path = HERE / f'scan-{a.save}-r{n:04d}.json'
        with open(CACHE / 'capture.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            rec = run(a.save, a.weeks, a.policy)
        path.write_text(json.dumps(rec, indent=1) + '\n')
        print('wrote', path.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
