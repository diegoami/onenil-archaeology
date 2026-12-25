#!/usr/bin/env python3
"""T701 (F695): the record of the watched week 22.

    python3 runs/T701/check.py --check      without the originals: the record holds what F695 states"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load():
    return json.loads((HERE / 'week22-r0001.json').read_text())


def problems(r=None):
    r = r or load()
    out = []
    if not r['image_in_sha256'].startswith('392ed82f') or (r['week_before'], r['week_after'], r['watch_byte']) != (21, 22, 1):
        out.append('not the week F695 states')
    if (r['draws'], r['image_sha256'][:8], r['result']['goals'], r['team_selections'], r['resumed_at']) != (174849, 'b062df66', [4, 1], 0, []):
        out.append('draws, image, result or repairs differ')
    words = [(e['at'], e['draw'], e['D142'], e['D144'], e['D146']) for e in r['events']]
    if words != [('before 4D61', 0, 0, 0, 0), ('after 4D61', 174674, 291, 0, 0)]:
        out.append(f'the three words: {words}')
    if r['words_after_load'] != {'D142': 0, 'D144': 0, 'D146': 0} or r['words_at_end'] != {'D142': 291, 'D144': 0, 'D146': 0}:
        out.append('the words after the load or at the end')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    found = problems()
    print('T701 check:', '; '.join(found) or 'ok')
    sys.exit(bool(found))


if __name__ == '__main__':
    main()
