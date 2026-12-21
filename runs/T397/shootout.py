#!/usr/bin/env python3
"""T397: the shoot-out run from a checkpoint. `--make` plays the final of league16's week 37 from the lead image with the declared intervention of `trial.py --force` (the match made level at E069 and again at E0B9) up to the last key wait before `8434`, and keeps the machine
(memory, CPU context, harness state) privately under `.cache/T397/`; `--resume` restores it, declares a RandSeed for `8434` and plays on to the main menu, with the declared keys of `KEYS` for the shoot-out's screens, recording `D904`, the goals `8434` leaves, the venue bytes
and the screens' digests (the screens' text stays in the private log: rule 14).

    .cache/venv/bin/python runs/T397/shootout.py --make                          (about 40 minutes: the match's commentary)
    .cache/venv/bin/python runs/T397/shootout.py --resume --seed 5 [--stop-at-unknown]    (the tail only)
Both take `.cache/capture.lock`.
"""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
import checkpoint  # noqa: E402
import guest  # noqa: E402
import match  # noqa: E402
import oracle  # noqa: E402

spec = importlib.util.spec_from_file_location('t397_trial', HERE / 'trial.py')
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)
SAVE, LEAD, FORCE = 'league16', 4, 1
CKPT = CACHE / 'T397' / f'ckpt-{SAVE}-lead{LEAD}-force{FORCE}.pkl.gz'


def sha(b):
    return hashlib.sha256(b).hexdigest()


SCRIPT = []           # the keys to press, in order, at the screens the loop does not know (set by --keys)
SEEN = []             # the screens met there: (digest, key pressed)


def screen_keys(sc, text, highlighted):
    if not SCRIPT:
        return None
    key = SCRIPT.pop(0)
    SEEN.append({'digest': sc.digest(), 'key': key})
    print('--- screen (private), pressing', key, flush=True)
    print(text, flush=True)
    return [key]


def make():
    image = (CACHE / 'T397' / f'{SAVE}-lead{LEAD}.sav').read_bytes()
    o = oracle.Oracle(image, team_policy='first-eligible-remaining-v1')
    state = {'events': [], 'last': None, 'saved': False}
    trial.make_hooks(o.g, state, FORCE, 1)

    def boundary(week):
        for line in week.g.screen().text().splitlines():              # as Oracle.week's stop_on_input: the original waits for a team change here
            if any(m in line for m in oracle.NEEDS_INPUT):
                raise oracle.NeedsInput(line.strip())
        names = [e['at'] for e in state['events']]
        if 'd904_first' in names and 'before_8434' not in names:
            state['last'] = checkpoint.capture(week)
        if 'before_8434' in names and not state['saved']:
            print('saving the checkpoint taken before 8434', flush=True)
            checkpoint.write_private(CKPT, state['last'])
            state['saved'] = True
            raise SystemExit(0)

    w = o.w
    w.started = w.finished = False
    w.board = None
    w.screen_i = w.run_on = 0
    while True:
        try:
            w.play(max_screens=oracle.MAX_KEY_WAITS, on_boundary=boundary)
            break
        except oracle.NeedsInput as error:
            import team_selection
            team_selection.repair(o, str(error))
    print('the week ended without reaching 8434', flush=True)


def resume(seed, keys):
    state_ck = checkpoint.read_private(CKPT)
    events = []
    week = checkpoint.restore(state_ck, match.Week, events)
    week.screen_keys = screen_keys
    SCRIPT[:] = keys
    week.g.put(week.g.DS * 16 + trial.SEED_AT, (seed & 0xFFFF).to_bytes(2, 'little'))      # the declared RandSeed for the shoot-out (the match is over: nothing else draws before 8434's takers)
    state = {'events': [], 'cur': {'club': 130, 'week': 37}}                    # the shown match is the one of the checkpoint: club 130's entry of week 37 (E1F2 is not entered again)
    trial.make_hooks(week.g, state, FORCE, seed)

    def venues_at_8434(guest):
        base = guest.far(0xD7CA)
        state['events'].append({'at': 'venues_before_8434', 'venues': {str(c): guest.mem(base + 0xAE * c + 3 * 37 - 0xAF, 1)[0] for c in (102, 130)}})
    week.g.code_hook('0AB9:E0FE', venues_at_8434)
    started = time.monotonic()
    import signal

    def progress(sig, frm, g=week.g):
        print('  ..', round(time.monotonic() - started), 's at', g.where(), 'DE88', g.rd(0xDE88, 1), 'D0C4/5', g.rd(0xD0C4, 1), g.rd(0xD0C5, 1), 'keys left', len(SCRIPT), flush=True)
    signal.signal(signal.SIGALRM, progress)
    signal.setitimer(signal.ITIMER_REAL, 30, 30)
    result = {'task': 'T397', 'checkpoint_sha256': sha(CKPT.read_bytes()), 'seed': seed, 'keys': list(keys)}
    try:
        week.play(max_screens=oracle.MAX_KEY_WAITS)
        result['finished'] = True
    except guest.GuestError as error:
        result['error'] = repr(error)
        text = week.g.screen().text()
        print('UNKNOWN SCREEN (private):\n' + text, flush=True)
        result['screen_digest'] = week.g.screen().digest()
    signal.setitimer(signal.ITIMER_REAL, 0)
    result['seconds'] = round(time.monotonic() - started)
    result['events'] = state['events']
    result['screens'] = [{'i': e.get('i'), 'digest': e.get('digest'), 'action': e.get('action')} for e in events if e.get('kind') == 'screen']
    result['unknown_screens'] = SEEN
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--make', action='store_true')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--keys', default='', help='comma-separated keys for the unknown screens, in order')
    a = ap.parse_args()
    with open(CACHE / 'capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if a.make:
            make()
            return 0
        if a.resume:
            res = resume(a.seed, [k for k in a.keys.split(',') if k])
            out = HERE / 'trials' / f'shootout-{SAVE}-lead{LEAD}-force{FORCE}-seed{a.seed}-{hashlib.sha256(a.keys.encode()).hexdigest()[:8]}.json'
            if not out.exists():
                out.write_text(json.dumps(res, indent=1) + '\n')
                print('wrote', out.name)
            return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
