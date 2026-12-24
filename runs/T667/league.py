#!/usr/bin/env python3
"""T667: the league results page needs a week with a league round (the byte DS:A26A + week is 0, F219). The state is built from a week of the configuration run's
control (config.py) that is such a week, then visits.py's league-results visit is run on it.

    python3 runs/T667/league.py --run     private output in .cache/oracle/T667; takes the capture lock
"""
import argparse
import fcntl
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import visits  # noqa: E402

h, OUT = visits.h, visits.OUT
NO_ROUND = 0xA26A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    o = h.build(h.SAVE)
    found = []
    for path in sorted(OUT.glob('config-*control-week*.1-0')):
        week = path.read_bytes()[144042]
        if o.w.g.rd(NO_ROUND + week, 1) == 0:
            found.append((week, path))
    if not found:
        sys.exit('no league week among the control images')
    week, path = max(found)
    o = h.build(path)
    (OUT / 'start-league.1-0').write_bytes(o.image())
    (OUT / 'league.json').write_text(json.dumps({'from': path.name, 'week_byte': week}))
    visits.scenario(o, 'league', 'league-results')
    return 0


if __name__ == '__main__':
    sys.exit(main())
