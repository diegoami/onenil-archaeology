#!/usr/bin/env python3
"""T709 (F701), the note on depth: the stack at every entry of the match loop `0AB9:7C3F`, and at `0AB9:1AE2` within it.

    python3 runs/T709/depth.py NAME [--seeds 0 1 ...] [--watched]

NAME is an image of `IMAGES`. Each try loads the image, sets Watch match off (`--watched`: leaves it on and stops at the first entry), and, when a seed is given, writes
it to `DS:A51C` (a declared intervention, to reach other match courses), then plays one week. `--extra` forces extra time (D2A := 1, D904 answered 1 at the first ask and 0
at the second; declared). Code hooks only. Writes `runs/T709/depth-NAME-rNNNN.json` (addresses,
numbers and digests)."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
IMAGES = {'week-10': 'oracle/T705/week-10.1-0', 'week-14': 'oracle/T705/week-14.1-0', 'week-20': 'oracle/T705/week-20.1-0', 'week-34': 'oracle/T705/week-34.1-0',
          'week-22': 'oracle/T701/week-21.1-0'}


RETURNS = {'0AB9:7DCB': 'half 1', '0AB9:7E71': 'half 2', '0AB9:7EBC': 'extra 1', '0AB9:7EEE': 'extra 2'}


class Enough(Exception):
    pass


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def one(raw, seed, watched, extra):
    import configuration as cfg
    import listing
    import oracle
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    g.code_hook('24BC:19A6', lambda g_: g_.put(g_.reg('ss') * 16 + ((g_.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    if not watched:
        cfg.set_watch(o, 0)
    if seed is not None:
        g.put(g.DS * 16 + 0xA51C, seed.to_bytes(2, 'little'))
    entries, inner = [], {}
    start = w.draws

    def word(off):
        return g.word_at(g.reg('ss') * 16 + (off & 0xFFFF))

    def chain(depth=12):
        # at a routine's first instruction: the return address is on top, the caller's BP still in BP
        out, cs, bp = [], g.reg('cs'), g.reg('bp')
        ip = word(g.reg('sp'))
        out.append(g.image_address(cs, ip))
        for _ in range(depth):
            form = listing.frame_form((cs - g.load) & 0xFFFF, ip)
            if form is None or not bp:
                break
            ip, cs, bp = word(bp + 2), word(bp + 4) if form == 'far' else cs, word(bp)
            out.append(g.image_address(cs, ip))
        return out

    def loop(g_):
        entries.append({'sp': g.reg('sp'), 'bp': g.reg('bp'), 'ss': g.reg('ss'), 'chain': chain(), 'draw': w.draws - start, 'D074': g.rd(0xD074, 1),
                        'D0AE': g.rd(0xD0AE, 1)})
        if watched:
            raise Enough

    def rating(g_):
        # in the loop when a return address of its callers is the loop's (7DCB, 7E71, 7EBC, 7EEE); else the call stands outside `7C3F`
        above = chain(24)
        half = next((RETURNS[c] for c in above if c in RETURNS), 'outside the loop')
        key = f'{half}:{g.reg("sp"):04X}:{">".join(a[5:] for a in above[:4])}'
        inner[key] = inner.get(key, 0) + 1
    g.code_hook('0AB9:7C3F', loop)
    if extra:                                    # a declared intervention: the tie goes to extra time, and ends there
        g.code_hook('0AB9:E094', lambda g_: g_.put(g_.DS * 16 + 0x0D2A, b'\x01'))
        g.code_hook('0AB9:E0AC', lambda g_: g_.set_reg('al', 1))
        g.code_hook('0AB9:E0F7', lambda g_: g_.set_reg('al', 0))
    g.code_hook('0AB9:1AE2', rating)
    try:
        o.week()
        ended = 'week played'
    except Enough:
        ended = 'stopped at the first entry'
    return {'seed': seed, 'watched': watched, 'extra_time_forced': extra, 'ended': ended, 'entries': entries, '1AE2_by_half_sp_and_callers': inner, 'draws': w.draws - start,
            'image_sha256': sha(o.image()) if ended == 'week played' else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', choices=list(IMAGES))
    ap.add_argument('--seeds', type=int, nargs='*', default=[])
    ap.add_argument('--watched', action='store_true')
    ap.add_argument('--extra', action='store_true')
    a = ap.parse_args()
    raw = (ROOT / '.cache' / IMAGES[a.name]).read_bytes()
    tries = [one(raw, s, a.watched, a.extra) for s in (a.seeds or [None])]
    record = {'task': 'T709', 'image': a.name, 'start_image_sha256': sha(raw), 'tries': tries}
    n = 1
    while (HERE / f'depth-{a.name}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'depth-{a.name}-r{n:04d}.json', 'x') as out:
        out.write(json.dumps(record, separators=(',', ':')) + '\n')
    for t in tries:
        base = t['entries'][0]['sp'] if t['entries'] else 0
        print(a.name, t['seed'], t['ended'], [(e['chain'][0], e['chain'][1] if len(e['chain']) > 1 else None, f"{e['sp']:04X}", e['sp'] - base, e['D0AE']) for e in t['entries']],
              flush=True)
        print('   1AE2', t['1AE2_by_half_sp_and_callers'])


if __name__ == '__main__':
    main()
