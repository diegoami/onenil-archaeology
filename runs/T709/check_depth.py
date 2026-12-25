#!/usr/bin/env python3
"""T709, the depth note: `python3 runs/T709/check_depth.py --check`, without the originals: the records hold the offsets `DEPTH.md` states."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFSETS = [('0AB9:7DCB', 0), ('0AB9:7E71', -6), ('0AB9:7EBC', 4), ('0AB9:7EEE', 4)]
RATING = {'half 1': '3E4E', 'half 2': '3E48', 'extra 1': '3E52', 'extra 2': '3E52'}


def records():
    return {w: json.loads((HERE / f'depth-week-{w}-r0001.json').read_text()) for w in (10, 14, 20, 22, 34)}


def problems(docs=None):
    out = []
    for week, doc in (docs or records()).items():
        trial = doc['tries'][0]
        entries = trial['entries']
        if not trial['extra_time_forced'] or trial['watched'] or [(e['chain'][0], e['sp'] - entries[0]['sp']) for e in entries] != OFFSETS:
            out.append(f'week {week}: not the four entries at 0, -6, +4, +4')
        if entries[0]['sp'] != 0x3EA2 or len({e['ss'] for e in entries}) != 1:
            out.append(f'week {week}: not the depth stated')
        seen = {}
        for key in trial['1AE2_by_half_sp_and_callers']:
            half, sp, callers = key.split(':', 2)
            if callers.startswith('DC71>DFEC>7C71>'):
                seen.setdefault(half, set()).add(sp)
        if seen != {h: {sp} for h, sp in RATING.items()}:
            out.append(f'week {week}: 1AE2 from one chain at {seen}')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    found = problems()
    print('T709 depth check:', '; '.join(found) or 'ok')
    sys.exit(bool(found))
