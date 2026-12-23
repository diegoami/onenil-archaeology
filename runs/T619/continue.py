#!/usr/bin/env python3
"""T619: the chain after week 56 - week 57, the season's end (the call that ends at week 0) and season two's weeks 1-4, as F514's `runs/T519/capture.py`.

    python3 runs/T619/continue.py --from .cache/oracle/T619/images/week-56-56.1-0

One `Week.week()` a call; each call writes a tracked record `runs/T619/season/call-NN-rRRRR.json` (a stopped call is played again from the same image into the next `r`) and commits and pushes it, resuming from the last
call's private image; a stopped call is played again from the same image into the next `r` file. It records the timed-delay stops and the openings of `0AB9:D5D6`,
writes the dismissals at the end of `01EF:29CE` (hooks at 2A94 and 2AAC, reads only) to a file of its own, `runs/T619/dismissals-r0001.json`, and, when a call stops on a screen the loop does not know, the screen's text; no key is chosen. Takes `.cache/capture.lock`.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import subprocess
import time
from pathlib import Path

import capture as base                      # the same directory: paths, policy, publish; its import sets sys.path

OUT, TRACKED = base.OUT / 'season', base.HERE / 'season'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='start', required=True)
    ap.add_argument('--calls', type=int, default=12)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    (OUT / 'images').mkdir(parents=True, exist_ok=True)
    TRACKED.mkdir(parents=True, exist_ok=True)
    lock = open(base.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    records = lambda k: sorted(TRACKED.glob(f'call-{k:02d}-r????.json'))
    k = 1
    while records(k) and not json.loads(records(k)[-1].read_text())['stopped']:    # a stopped call is played again, as the next r
        k += 1
    raw = (OUT / 'images' / f'call-{k - 1:02d}.1-0' if k > 1 else Path(a.start)).read_bytes()
    if k > 1:
        assert hashlib.sha256(raw).hexdigest() == json.loads(records(k - 1)[-1].read_text())['image_sha256'], 'not the last call\'s image'
    o = oracle.Oracle(raw, team_policy=base.POLICY)
    openings, dismissals = [], []
    g = o.w.g
    g.code_hook(base.TEAM_SCREEN, lambda g: openings.append([g.image_address(g.stack_word(2), g.stack_word(0)), g.stack_word(4), o.w.draws]))

    def before(g):                          # 01EF:2A94: DI is the person id, [BP+4] the manager's slot
        person = g.reg('di')
        where = (0xDCB9 + person) & 0xFFFF
        dismissals.append({'week': o.image()[oracle.WEEK], 'slot': g.word_at(g.reg('ss') * 16 + ((g.reg('bp') + 4) & 0xFFFF)), 'person': person,
                           'address': f'DS:{where:04X}', 'byte': g.rd(where, 1), 'draws': o.w.draws})

    def after(g):                           # 01EF:2AAC: ES:DI is the entry of [DS:DCC8], AL the new byte +2
        at = g.reg('es') * 16 + g.reg('di')
        dismissals[-1].update(entry=((g.reg('di') - g.rd(0xDCC8)) & 0xFFFF) // 4, byte2_before=g.mem(at + 2, 1)[0], byte2_after=g.reg('ax') & 0xFF)

    g.code_hook('01EF:2A94', before)
    g.code_hook('01EF:2AAC', after)
    setting = cfg.set_watch(o, 0)
    first = None
    for k in range(k, a.calls + 1):
        t = time.time()
        start, opened, fired = len(o.w.events), len(openings), len(dismissals)
        first = first or k
        r = len(records(k)) + 1
        week_before = o.image()[oracle.WEEK]
        try:
            img, info = o.week()
            stopped = None
        except Exception as error:
            img, info = o.image(), None
            stopped = {'type': type(error).__name__, 'message': str(error)[:400], 'screen': g.screen().text()}
        events = o.w.events[start:]
        kinds = [e['kind'] for e in events]
        with gzip.open(OUT / (f'call-{k:02d}.json.gz' if r == 1 else f'call-{k:02d}-r{r}.json.gz'), 'wt') as f:
            json.dump({'events': [{kk: (v if kk == 'callers' else str(v)[:80]) for kk, v in e.items()} for e in events]}, f)
        (OUT / 'images' / f'call-{k:02d}.1-0').write_bytes(img)
        record = {'call': k, 'week_before': week_before, 'week_after': img[oracle.WEEK], 'start_image_sha256': base.hashlib.sha256(raw).hexdigest(),
                  'image_sha256': hashlib.sha256(img).hexdigest(), 'draws': kinds.count('draw'), 'delay_stops': kinds.count('delay'),
                  'team_screen_openings': openings[opened:], 'team_selections': info['team_selections'] if info else [],
                  'actions': info['actions'] if info else None, 'stopped': stopped, 'setting': {x: setting[x] for x in ('setting', 'want', 'before', 'before_sha256')},
                  'code_commit': subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'runtime/emul'], cwd=base.ROOT, text=True).strip(),
                  'seconds': round(time.time() - t)}
        line = (f"call {k} week {week_before}->{record['week_after']}: {record['draws']} draws, image {record['image_sha256'][:8]}, delays {record['delay_stops']}, "
                f"dismissals {len(dismissals) - fired}, {record['seconds']} s" + (f", STOPPED {stopped['type']}: {stopped['message']}" if stopped else ''))
        with open(OUT / 'progress.log', 'a') as f:
            f.write(line + '\n')
        print(line, flush=True)
        base.publish(TRACKED / f'call-{k:02d}-r{r:04d}.json', f'57+ call {k}', record)
        if stopped or (record['week_after'] == 4 and week_before < 10):
            break
        raw = img
    if first:                                 # a file of its own, empty if 29CE's end was never reached in these calls
        run = len(list(base.HERE.glob('dismissals-r*.json'))) + 1
        base.publish(base.HERE / f'dismissals-r{run:04d}.json', f'57+ calls {first}-{k}, dismissals', {'calls': [first, k], 'dismissals': dismissals})


if __name__ == '__main__':
    main()
