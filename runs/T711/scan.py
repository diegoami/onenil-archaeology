#!/usr/bin/env python3
"""T711: the answer to the proposed terms for every place of the twenty, each in a new session of its own process (memory).

    python3 runs/T711/scan.py <week>     writes `scan-week<NN>-r0001.json`, never over one; holds .cache/capture.lock"""
import fcntl
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]


def one(week, place):
    import oracle
    import team_selection as ts
    raw = (ROOT / f'.cache/oracle/T704/run2/week-{week:02d}.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    club = g.rd(0xDCBA + g.mem(g.far(0xD7D2) + 4, 1)[0] - 1, 1)

    def key(name):
        g.press(name)
        assert g.run(max_steps=400_000_000), name
        return g.screen().text()
    key('space')
    for _ in range(place - 1):
        key('Down')
    text = key('n')
    row = {'place': place, 'id': ts.roster(g, club)[place - 1], 'contract_screen': 'PLAYER CONTRACT' in text, 'answer': None}
    if row['contract_screen']:
        for _ in range(5):
            text = key('Return')
        row['answer'] = next(line.strip() for line in text.splitlines() if 'hit any key' in line).removesuffix(' : hit any key')
    print(json.dumps(row))


def main():
    week = int(sys.argv[1])
    if len(sys.argv) > 2:
        return one(week, int(sys.argv[2]))
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    rows = [json.loads(subprocess.check_output([sys.executable, '-B', __file__, str(week), str(place)], cwd=ROOT, text=True).splitlines()[-1])
            for place in range(1, 21)]
    raw = (ROOT / f'.cache/oracle/T704/run2/week-{week:02d}.1-0').read_bytes()
    with open(HERE / f'scan-week{week:02d}-r0001.json', 'x') as handle:
        handle.write(json.dumps({'schema': 'onenil-arch/t711-scan/1', 'start_sha256': hashlib.sha256(raw).hexdigest(), 'week': week, 'places': rows}, separators=(',', ':')) + '\n')
    print('scan', week, 'done')


if __name__ == '__main__':
    main()
