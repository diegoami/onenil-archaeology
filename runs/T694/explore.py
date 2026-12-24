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
    p.key_draw = 10**9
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


WAY_OUT = ['space', 'space'] + ['Down'] * 9 + ['r', 'r', 'Escape', 'Return']     # dismiss the message, the squad, place 10, two steps of its position, back, PLAY GAME


def finish():
    """WAY_OUT from the notice, then the week to its end as the capture's loop and script play it. Private .cache/oracle/T694/keeper-none-way-out.*"""
    import gzip
    import keyscript
    import snapshot
    o, kept = restored()
    g, w, meta = o.g, o.w, kept['meta']
    for key in WAY_OUT:
        g.press(key)
        assert g.run(max_steps=200_000_000)
    squad_draw = w.draws - meta['draws_at_start']
    club = g.rd(0xDCBA, 1)
    record = g.far(0xD7C2) + 62 * (club - 1)
    squad = [g.word_at(record + 2 * k) for k in range(20)]
    positions = [g.mem(g.far(0xD7BA) + 8 * i + 6, 1)[0] if i else None for i in squad[:14]]
    ks = keyscript.KeyScript(json.loads((ROOT / probe.SOURCES['T661'][1]).read_text()))
    ks.box[:] = kept['extra']['script']
    ks.draws = lambda: w.draws - meta['draws_at_start']
    ks.install(w)
    unknown = []

    def screen_keys(sc, text, hi):
        unknown.append([ks.draws(), probe.sha(text.encode())])
        return ['space'] if len(unknown) < 40 else None
    w.screen_keys = screen_keys
    import resume
    path = ROOT / '.cache/oracle/T694/resume-way-out.pkl.gz'
    if path.exists():
        again = snapshot.restore(o, path)
        ks.box[:], meta, unknown[:] = again['script'], again['meta'], again['unknown']
        kept = again
        squad_draw, squad, positions = again['at_play_game']
        w.screen_keys = screen_keys
    img, info = resume.play(o, path, kept['selections'], meta['start'],
                            lambda: {'script': ks.box, 'meta': meta, 'selections': kept['selections'], 'unknown': unknown, 'at_play_game': [squad_draw, squad, positions]})
    seq = [[list(e['callers'][:6]), e['n'], e['value']] for e in w.events[meta['start']:] if e['kind'] == 'draw']
    out = {'keys': WAY_OUT, 'draw_at_play_game': squad_draw, 'squad_at_play_game': squad, 'positions_at_play_game': positions, 'draws': len(seq),
           'sequence_sha256': probe.sha(json.dumps(seq, separators=(',', ':')).encode()), 'image_sha256': probe.sha(img), 'goals_D0C4_D0C5': [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)], 'unknown_screens': unknown}
    out_path = ROOT / '.cache/oracle/T694/keeper-none-way-out'
    out_path.with_suffix('.1-0').write_bytes(img)
    out_path.with_suffix('.json').write_text(json.dumps(out) + '\n')
    with gzip.open(str(out_path) + '-draws.json.gz', 'wt') as f:
        json.dump(seq, f)
    print('done', len(seq), out['image_sha256'][:8], flush=True)


def main():
    if sys.argv[1] == 'snapshot':
        make()
        return
    if sys.argv[1] == 'finish':
        finish()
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
        if key == 'R':                                  # shift held: the game converts scancodes itself
            g.scancodes += [('shift', 0x2A), ('r', 0x13), ('r', 0x93), ('shift', 0xAA)]
        elif key != '(none)':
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
