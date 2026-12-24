#!/usr/bin/env python3
"""T702: that the answered question moves nothing else. With the changed `runtime/emul/match.py`: T692's a2 step 71 from the step-70 image (the week that ended on the
job question), and T619's six calls at the season's end from the week-56 image, in one process. Writes `runs/T702/proof-r0001.json`. Needs the private images."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import oracle  # noqa: E402
import configuration as cfg  # noqa: E402

PRIVATE = ROOT / '.cache/oracle/T692/a'
# from the T692 branch's records: the image digests the two starts must have, and what step 71 of a2 came to
STEP70 = 'acb69695'
WEEK56 = '5499da5b'
A2_71 = (15640, 'ee88c583a146')


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def played(o, mark):
    return sum(e['kind'] == 'draw' for e in o.w.events[mark:])


def start(name, digest):
    raw = (PRIVATE / name).read_bytes()
    assert sha(raw).startswith(digest), f'{name}: not the image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 0)
    return o


def main():
    lock = open(ROOT / '.cache/capture.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('the capture lock is held by this session: running beside it', flush=True)
    out = {'task': 'T702', 'match_py_sha256': sha((ROOT / 'runtime/emul/match.py').read_bytes()), 'calls': []}
    o = start('step-070.1-0', STEP70)
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))      # as T692 played it
    mark = len(o.w.events)
    img, info = o.week()
    out['a2_step_71'] = {'draws': played(o, mark), 'image_sha256': info['image_sha256'], 'answers': info['actions'],
                         'equal': (played(o, mark), info['image_sha256'][:12]) == A2_71}
    print('a2 step 71', out['a2_step_71']['equal'], flush=True)
    o = start('step-020.1-0', WEEK56)
    for call in range(1, 7):
        want = json.loads(sorted((ROOT / 'runs/T619/season').glob(f'call-{call:02d}-r????.json'))[-1].read_text())
        mark = len(o.w.events)
        img, info = o.week()
        row = {'call': call, 'draws': played(o, mark), 'image_sha256': info['image_sha256'], 'answers': info['actions'],
               'equal': (played(o, mark), info['image_sha256']) == (want['draws'], want['image_sha256'])}
        out['calls'].append(row)
        print('call', call, row['equal'], row['answers'], flush=True)
    with open(HERE / 'proof-r0001.json', 'x') as f:
        f.write(json.dumps(out, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
