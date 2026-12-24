#!/usr/bin/env python3
"""T675: one week of the original with every key wait written down as it happens (the caller, the draws, the screen's digest, its last row, the key the week
loop gives), so a week that does not end shows what it stands on.

    python3 runs/T675/waits.py --run NAME [--image PATH | --weeks N] [--stop 250] [--skip-delays]

From `--image` (a saved image) or from the shipped save after `--weeks N` weeks played in one process. Private output in
.cache/oracle/T675/NAME.jsonl; takes the capture lock.
"""
import argparse
import fcntl
import json
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'T658'))
import harness as h  # noqa: E402

OUT = h.ROOT / '.cache/oracle/T675'


class Stood(Exception):
    pass


def watch(o, path, stop, skip=False):
    g = o.w.g
    press, out, n = g.press, open(path, 'a'), [0]

    def logged(*keys):
        screen = g.screen()
        rows = [l.strip() for l in screen.text().splitlines() if l.strip()]
        n[0] += 1
        out.write(json.dumps({'i': n[0], 'keys': list(keys), 'draws': o.w.draws, 'caller': g.wait_caller, 'digest': screen.digest(), 'last': rows[-1] if rows else '',
                              'private_text': screen.text()}) + '\n')
        out.flush()
        if stop and n[0] >= stop:
            raise Stood(f'{stop} key waits')
        return press(*keys)

    g.press = logged
    run, stops, last = g.run, [0], {}

    def counted(*args, **kwargs):
        done = run(*args, **kwargs)
        screen = g.screen()
        rows = [l.strip() for l in screen.text().splitlines() if l.strip()]
        stops[0] += 1
        key = (done, g.wait_caller, rows[-1] if rows else '')
        if key != last.get('key') or stops[0] < 3000:           # every stop
            last['key'] = key
            out.write(json.dumps({'stop': stops[0], 'waits': n[0], 'done': done, 'caller': g.wait_caller, 'where': g.where(), 'draws': o.w.draws, 'digest': screen.digest(),
                                  'last': rows[-1] if rows else '', 'private_text': screen.text()}) + '\n')
            out.flush()
        return done

    g.run = counted

    def delay(g):      # 24BC:19A6(n): a delay of n x 18 x DS:E0DA ticks of the counter behind DS:DE26, cut short by a key (F614)
        stack = g.reg('ss') * 16 + g.reg('sp')
        out.write(json.dumps({'delay': g.word_at(stack + 4), 'per': g.rd(0xE0DA, 1), 'counter': int.from_bytes(g.mem(g.far(0xDE26), 4), 'little'), 'draws': o.w.draws,
                              'budget': g.budget}) + '\n')
        out.flush()
        if skip:      # declared: the delay's length word set to 0, so it runs out at once; no key is pressed either way
            g.put(stack + 4, bytes(2))

    g.code_hook('24BC:19A6', delay)

    def sample():      # every 20 s: the instructions run, where the guest is and whether interrupts are on (read while it runs: a sample, not an exact state)
        while True:
            time.sleep(20)
            with open(str(path) + '.samples', 'a') as f:
                f.write(json.dumps({'stops': stops[0], 'waits': n[0], 'budget': g.budget, 'counter': int.from_bytes(g.mem(g.far(0xDE26), 4), 'little'), 'draws': o.w.draws, 'where': g.where(), 'if': bool(g.reg('eflags') & 0x200)}) + '\n')

    threading.Thread(target=sample, daemon=True).start()
    return press


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--image')
    ap.add_argument('--weeks', type=int, default=0)
    ap.add_argument('--stop', type=int, default=250)
    ap.add_argument('--skip-delays', action='store_true')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(a.image or h.SAVE)
    for n in range(1, a.weeks + 1):
        print('week', n, o.week()[1]['draws'], flush=True)
    path = OUT / f'{a.run}.jsonl'
    path.unlink(missing_ok=True)
    press = watch(o, path, a.stop, a.skip_delays)
    try:
        img, info = o.week()
    except Stood as error:
        print('stood:', error)
        return 0
    except Exception as error:
        print('error', type(error).__name__, str(error)[:300])
        return 0
    o.w.g.press = press
    (OUT / f'{a.run}.1-0').write_bytes(img)
    print('done', info['draws'], flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
