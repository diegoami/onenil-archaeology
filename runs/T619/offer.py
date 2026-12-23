#!/usr/bin/env python3
"""T619: which screens calls 3 and 4 of the continuation answered with Escape and n. Plays each call again from the same private image and records,
at that key, the digest of the screen, the draw count, which stored words it carries and the offering club; then that the call's image is the record's.

    python3 runs/T619/offer.py        takes .cache/capture.lock; writes runs/T619/offer-r0001.json (never overwritten)
"""
import fcntl
import hashlib
import json
from pathlib import Path

import capture as base                      # the same directory: paths and policy; its import sets sys.path

CASES = ((3, 'Escape', ('wants you to manage', 'Press ESC')), (4, 'n', ('Do you want to join', '(Y/N)')))


def main():
    import oracle
    import configuration as cfg
    out = base.HERE / 'offer-r0001.json'
    assert not out.exists(), 'records are not overwritten'
    lock = open(base.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    calls = []
    for call, key, words in CASES:
        o = oracle.Oracle((base.OUT / 'season/images' / f'call-{call - 1:02d}.1-0').read_bytes(), team_policy=base.POLICY)
        cfg.set_watch(o, 0)
        g, press, seen = o.w.g, o.w.g.press, []

        def spy(*keys):
            if key in keys:
                sc = g.screen()
                seen.append({'screen_sha256': sc.digest(), 'draws': o.w.draws, 'words': [w for w in words if w in sc.text()], 'derby_county': 'Derby County' in sc.text()})
            return press(*keys)

        g.press = spy
        img, info = o.week()
        record = json.loads(sorted((base.HERE / 'season').glob(f'call-{call:02d}-r????.json'))[-1].read_text())
        calls.append({'call': call, 'key': key, 'at': seen, 'image_sha256': hashlib.sha256(img).hexdigest(), 'equals_call_record': hashlib.sha256(img).hexdigest() == record['image_sha256']})
    out.write_text(json.dumps({'task': 'T619', 'calls': calls}, indent=1) + '\n')
    print(json.dumps(calls))


if __name__ == '__main__':
    main()
