#!/usr/bin/env python3
"""T701 (F695): week 22 of an image onenil made (not the original), loaded in a new session and played by the original as it stands (Watch match as the image has it),
the usual keys, nothing picked.

    python3 runs/T701/run.py          snapshots every 15 minutes: the same command goes on after a stop

`DS:D142`, `D144`, `D146` are read before and after `01EF:4D61` (the call of `0AB9:EAB6`, T699's words). Private output in .cache/oracle/T701 (image copied there from
the Drive, `oracle/T699/career-r0004-week-21.1-0`); the record is runs/T701/week22-r0001.json. Team policy `first-eligible-remaining-v2`. The capture lock of rule 18 is
held by this session's T692 supervisor when it runs; else it is taken here."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T403')]
OUT = ROOT / '.cache/oracle/T701'
IMAGE = OUT / 'week-21.1-0'
IMAGE_SHA = '392ed82fc4d5626799a64dbca3431743f6bdea7579c827d07f3ac7754cc4e6d4'
WORDS = {'D142': 0xD142, 'D144': 0xD144, 'D146': 0xD146}
AT = {'01EF:4D61': 'before 4D61', '01EF:4D66': 'after 4D61'}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def main():
    import oracle
    import configuration as cfg
    import snapshot
    import derive
    lock = open(ROOT / '.cache/capture.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('the capture lock is held by T692 of this session: running beside it', flush=True)
    raw = IMAGE.read_bytes()
    assert sha(raw) == IMAGE_SHA, 'not the image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w
    words = lambda: {k: g.rd(at) for k, at in WORDS.items()}
    after_load, events, meta = words(), [], {}

    def note(label):
        events.append({'at': label, 'draw': w.draws - meta['draws_at_start'], 'minutes_left': g.rd(0xD0AE), **words()})
        print(json.dumps(events[-1]), flush=True)
    for at, label in AT.items():
        g.code_hook(at, lambda g_, label=label: note(label))
    img, info, _ = snapshot.run_week(o, OUT / 'week22.pkl.gz', {}, {}, extra={'events': events}, source=f'{IMAGE_SHA}:22', into=meta)
    chains, draws, marks = {}, [], []
    for e in w.events[meta['start']:]:
        if e['kind'] == 'draw':
            draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n']])
        else:
            marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
    doc = {'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks}
    (OUT / 'week22-draws.json').write_text(json.dumps(doc, separators=(',', ':')) + '\n')
    (OUT / 'week22.1-0').write_bytes(img)
    record = {'task': 'T701', 'image_in_sha256': IMAGE_SHA, 'watch_byte': raw[cfg.WATCH], 'week_before': raw[oracle.WEEK], 'week_after': img[oracle.WEEK],
              'words_after_load': after_load, 'draws': len(draws), 'sequence_sha256': derive.census(doc)['sequence_sha256'], 'image_sha256': info['image_sha256'],
              'result': info['result'], 'team_selections': len(info['team_selections']), 'key_waits': info['key_waits'], 'actions': info['actions'],
              'delay_stops': sum(e[1] == 'delay' for e in marks), 'events': events, 'words_at_end': words(), 'resumed_at': meta['resumed_at'],
              'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T478/snapshot.py', 'runs/T701/run.py')}}
    with open(HERE / 'week22-r0001.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print('landed', len(draws), info['image_sha256'], flush=True)


if __name__ == '__main__':
    main()
