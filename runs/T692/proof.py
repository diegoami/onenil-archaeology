#!/usr/bin/env python3
"""T692: career b's week 23 (step 23) played again from week 22's image as T619 plays it, delays and all, beside the record made with the delays ended at once: the
second proof of the short way. Writes `runs/T692/proof-b-step-023.json` once; needs the private image `b/step-022.1-0`."""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import run as careers  # noqa: E402
import oracle  # noqa: E402
import configuration as cfg  # noqa: E402

STEP = 23


def main():
    before = json.loads((HERE / f'b/step-{STEP - 1:03d}.json').read_text())
    short = json.loads((HERE / f'b/step-{STEP:03d}.json').read_text())
    raw = careers.fetch(f'oracle/T692/b/step-{STEP - 1:03d}.1-0', careers.OUT / f'b/step-{STEP - 1:03d}.1-0', before['image_sha256'])
    assert short['start_image_sha256'] == before['image_sha256'] and short['delays'] == 'ended at once'
    o = oracle.Oracle(raw, team_policy=careers.POLICY)
    cfg.set_watch(o, 0)
    mark, started = len(o.w.events), time.time()
    image, _ = o.week()
    events = o.w.events[mark:]
    out = {'career': 'b', 'step': STEP, 'delays': 'as T619', 'start_image_sha256': before['image_sha256'], 'draws': sum(e['kind'] == 'draw' for e in events),
           'delay_stops': sum(e['kind'] == 'delay' for e in events), 'image_sha256': hashlib.sha256(image).hexdigest(), 'seconds': round(time.time() - started),
           'short_way': {'draws': short['draws'], 'image_sha256': short['image_sha256']}}
    out['equal'] = (out['draws'], out['image_sha256']) == (short['draws'], short['image_sha256'])
    with open(HERE / f'proof-b-step-{STEP:03d}.json', 'x') as f:
        f.write(json.dumps(out, separators=(',', ':')) + '\n')
    print(out['equal'], out['delay_stops'], out['seconds'])


if __name__ == '__main__':
    main()
