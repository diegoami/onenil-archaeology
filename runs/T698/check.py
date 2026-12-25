#!/usr/bin/env python3
"""T698 (F693): the four records hold what VALUES.md says.

    python3 runs/T698/check.py --check      without the originals"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ('A', 'B', 'release-on-the-squad-page', 'release-in-the-player-panel')


def load():
    return {n: json.loads((HERE / f'{n}-r0001.json').read_text()) for n in NAMES}


def problems(docs=None):
    d, out = docs or load(), []
    if len({x['image_at_the_screen_sha256'] for x in d.values()}) != 1:
        out.append('the forks do not share the screen')
    if any(not x.get('returned') or x['keys_left'] for x in d.values()):
        out.append('a run did not use its keys')
    a, b = d['A'], d['B']
    if a['changed_at_the_screen'] != [] or b['changed_at_the_screen'] != [['[DS:D7BE]', 38728, 0, 2]]:
        out.append('the sale: not the one byte')
    if (a['draws'], a['result']) != (b['draws'], b['result']) or a['image_sha256'] == b['image_sha256']:
        out.append('A and B: draws and result differ, or the images do not')
    for name in NAMES[2:]:
        if d[name]['changed_at_the_screen'] or any(w['message'] for w in d[name]['waits']):
            out.append(f'{name}: a byte or a question')
    panel = json.loads((HERE / 'panel-r0001.json').read_text())['changes']
    if [row for row, *_ in panel] != [6, 18] or not all(same for *_, same in panel):
        out.append('the player panel: more than the highlight moving to the seventh item')
    squad = d['release-on-the-squad-page']['waits']
    if squad[1]['screen_sha256'] != squad[2]['screen_sha256']:
        out.append('F on the squad page changed the screen')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    found = problems()
    for line in found:
        print(line)
    print('T698 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
