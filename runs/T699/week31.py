#!/usr/bin/env python3
"""T699 (F694) part 2: week 31 of onenil's week-30 image (an image onenil made, not the original), as loaded and with the three words set.

    python3 runs/T699/week31.py fresh|carried [--lock-held]

fresh:   a new oracle from the image, the week.      carried: the same, DS:D142 = 07EBh, D144 = 0A1Eh, D146 = 0 put right after the load.
Watch match as the image has it; team policy `first-eligible-remaining-v2`. Private output in .cache/oracle/T699; the record is
runs/T699/week31-<mode>-rNNNN.json (decoded values and digests only).
"""
import argparse
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T403'), str(HERE)]
IMAGE = ROOT / '.cache/oracle/T699/drive/career-r0003-week-30.1-0'
IMAGE_SHA = '8d11953db0176d5a4dfe858c2d42b5aa2a790d0b980db14a15cc09ee5a5a6cea'
SET = {'D142': 0x07EB, 'D144': 0x0A1E, 'D146': 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('fresh', 'carried'))
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import derive
    from run import WORDS, READS, AFTER_WRITES, OUT, sha
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    raw = IMAGE.read_bytes()
    assert sha(raw) == IMAGE_SHA, 'not the image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w

    def words():
        return {k: g.rd(at) for k, at in WORDS.items()}
    after_load = words()
    if a.mode == 'carried':
        for k, at in WORDS.items():
            g.put(g.DS * 16 + at, SET[k].to_bytes(2, 'little'))
    before_week = words()
    events, base = [], w.draws

    def note(at, extra=None):
        events.append({'at': at, 'draw': w.draws - base, **words(), **(extra or {})})

    def reader(at):
        def hook(g_):
            m = g.reg('di') >> 1
            note(at, {'m': m, 'address': f'DS:{0xD142 + 2 * m:04X}', 'value': g.rd(0xD142 + 2 * m)})
        return hook
    for at in READS:
        g.code_hook(at, reader(at))
    for at, label in AFTER_WRITES.items():
        g.code_hook(at, lambda g_, label=label: note(label))
    start = len(w.events)
    img, info = o.week()
    chains, draws, marks = {}, [], []
    for e in w.events[start:]:
        if e['kind'] == 'draw':
            draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n']])
        else:
            marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
    doc = {'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks}
    (OUT / f'week31-{a.mode}-draws.json').write_text(json.dumps(doc, separators=(',', ':')) + '\n')
    (OUT / f'week31-{a.mode}.1-0').write_bytes(img)
    record = {'schema': 'onenil-arch/t699-week31/1', 'mode': a.mode, 'image_in_sha256': IMAGE_SHA, 'watch_byte': raw[cfg.WATCH], 'week_before': raw[oracle.WEEK],
              'week_after': img[oracle.WEEK], 'words_after_load': after_load, 'words_before_week': before_week, 'draws': len(draws),
              'sequence_sha256': hashlib.sha256(''.join(f'{derive.site(doc["chains"][c])}:{n};' for c, n in draws).encode()).hexdigest(),
              'image_sha256': info['image_sha256'], 'team_selections': len(info['team_selections']), 'events': events, 'words_at_end': words(),
              'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T699/week31.py')}}
    n = 1
    while (HERE / f'week31-{a.mode}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'week31-{a.mode}-r{n:04d}.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print(a.mode, len(draws), record['image_sha256'][:8], json.dumps(events), flush=True)


if __name__ == '__main__':
    main()
