#!/usr/bin/env python3
"""T694: the case with no reserve keeper, key by key from a snapshot kept at the notice.

    python3 runs/T694/explore.py snapshot                 from T661's keep-half, the intervention of probe.py, a snapshot at the notice's first key wait
    python3 runs/T694/explore.py keys KEY ... [--show]    restore it, give these keys one a wait, print the screen after each (private output)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import probe  # noqa: E402

KEEP = ROOT / '.cache/oracle/T694/keep-notice-none.pkl.gz'


def make():
    import snapshot
    p = probe.Probe('keeper-none', None)
    p.forked = True                                     # probe.py's own fork at the notice is not wanted here
    p.o.w.screen_keys = None                            # a bound method does not pickle
    seen = {'notice': False}

    def notice(g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) == '0AB9:6AFE' and p.pressed:
            seen['notice'] = True
    p.o.g.code_hook('24BC:19A6', notice)

    def done():
        raise probe.Enough
    taken = snapshot.Snapshots(p.o, KEEP, lambda: {'meta': p.meta, 'selections': p.selections, 'extra': {'script': p.ks.box}, 'head': p.head}, due=lambda: seen['notice'], after=done)
    try:
        snapshot.play_on(p.o, p.selections, p.meta['start'])
    except probe.Enough:
        print('kept at draw', p.draw(), flush=True)
    finally:
        p.o.g.mu = taken.uc


def restored():
    import oracle
    import configuration as cfg
    import snapshot
    import guest
    for name, code in {"h": 0x23, "r": 0x13, "R": 0x13, "t": 0x14}.items():
        guest.SCAN.setdefault(name, code)
        guest.KEYS.setdefault(name, code << 8 | ord(name))
    (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-07-*.1-0')
    o = oracle.Oracle(image.read_bytes(), team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    kept = snapshot.restore(o, KEEP)
    return o, kept


def main():
    if sys.argv[1] == 'snapshot':
        make()
        return
    show = '--show' in sys.argv
    keys = [k for k in sys.argv[2:] if k != '--show']
    o, kept = restored()
    g, w = o.g, o.w

    def facts():
        club = g.rd(0xDCBA, 1)
        record = g.far(0xD7C2) + 62 * (club - 1)
        squad = [g.word_at(record + 2 * k) for k in range(20)]
        p8 = g.far(0xD7BA)
        return {'draw': w.draws - kept['meta']['draws_at_start'], 'squad': squad, 'positions': [g.mem(p8 + 8 * i + 6, 1)[0] if i else None for i in squad[:14]], 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D6E2': g.rd(0xD6E2, 1)}
    for n, key in enumerate(['(none)'] + keys):
        if key != '(none)':
            g.press(key)
        if not g.run(max_steps=200_000_000):
            print(n, key, 'no key wait', g.where())
            break
        text = g.screen().text()
        last = [l.strip() for l in text.split('\n') if l.strip()]
        print(n, key, '| wait', g.wait_caller, '|', last[-1][-110:] if last else '')
        if show and (n == len(keys) or '--all' in keys):
            print(text)
    print(json.dumps(facts()))


if __name__ == '__main__':
    main()
