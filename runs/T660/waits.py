#!/usr/bin/env python3
"""T660: every wait for a key from 8434's entry to the first kick's set-up, resumed from T656's kept snapshot (week 18): the caller of `24BC:0C17`, and whether T642's KeyScript counts it as an `order`
(or `team`) wait. Read-only towards the capture: no script entry, the loop's own keys.

    python3 runs/T660/waits.py        takes .cache/capture.lock; writes runs/T660/waits-r0001.json
"""
import fcntl
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T642')]
import keyscript  # noqa: E402


def screen_keys(sc, text, highlighted):      # the snapshot holds a reference to T656's by this name; it answered nothing here
    return None


class First(Exception):
    pass


def main():
    import oracle
    import configuration as cfg
    import snapshot
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-17-*.1-0')
    o = oracle.Oracle(image.read_bytes(), team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    kept = snapshot.restore(o, ROOT / '.cache/oracle/T656/keep-8434.pkl.gz')
    base = kept['meta']['draws_at_start']
    ks, waits, at_start = keyscript.KeyScript([]), [], o.w.draws - base
    ks.install(o.w)
    ks.s['poll'] = 1                         # the match's first poll is long past
    g = o.w.g

    def wait(g_):
        waits.append({'draw': o.w.draws - base, 'caller': g.image_address(g.stack_word(2), g.stack_word(0)), 'queued': g.word_at(g.DS * 16 + keyscript.QUEUE_COUNT),
                      'inside': dict(ks.s['inside']), 'order_waits_so_far': ks.s['waits']['order'], 'team_waits_so_far': ks.s['waits']['team'],
                      'screen_sha256': g.screen().digest()})

    def first_kick(g_):
        raise First

    g.code_hook('24BC:0C17', wait)
    g.code_hook('0AB9:83A5', first_kick)
    try:
        snapshot.play_on(o, [], kept['meta']['start'])
    except First:
        pass
    keys = [[e['draws'] - base, e.get('action'), e['digest']] for e in o.w.events if e['kind'] == 'screen' and e['draws'] - base >= at_start]
    doc = {'task': 'T660', 'snapshot_of': 'T656 keep-8434', 'from_draw': at_start, 'first_kick_draw': o.w.draws - base, 'waits': waits, 'loop_keys': keys}
    (HERE / 'waits-r0001.json').write_text(json.dumps(doc, indent=1) + '\n')
    for w in waits:
        print(w['draw'], w['caller'], 'queued', w['queued'], 'inside', w['inside'], 'order count', w['order_waits_so_far'], w['screen_sha256'][:8])
    print('keys', [(d, k, s[:8]) for d, k, s in keys])


if __name__ == '__main__':
    main()
