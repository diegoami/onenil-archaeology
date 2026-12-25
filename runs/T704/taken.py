#!/usr/bin/env python3
"""T704 (F697): which player each squad action of the recorded season took. The squad page on the screen kept before the action's command key names the man under
the bar and lists the twenty places; the id is the roster word of that place in the private image the week before. Names stay private.

    python3 runs/T704/taken.py          needs the private cache; writes `taken-r0001.json`, never over one
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / '.cache/oracle/T704/run2'
CLUB = 130
# action, week, index of the kept screen that shows the man (main actions: after that key; team actions: before it)
CASES = [(3, 2, 2), (3, 2, 14), (4, 3, 14), (8, 5, 16), (9, 6, 1), (12, 9, 0), (14, 11, 2), (19, 18, 9), (20, 20, 2), (22, 23, 10), (22, 23, 14),
         (24, 27, 0), (25, 30, 3), (26, 33, 13), (27, 36, 15)]


def roster(image):
    start = 90186 + (CLUB - 1) * 62
    return [int.from_bytes(image[start + 2 * k:start + 2 * k + 2], 'little') for k in range(20)]


def main():
    images = {0: (ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes()}
    images.update({n: (PRIVATE / f'week-{n:02d}.1-0').read_bytes() for n in range(1, 45)})
    rows = []
    for action, week, index in CASES:
        text = json.loads((PRIVATE / f'screens-{week:02d}.json').read_text())['actions'][str(action)][index]
        listed = [m.group(1).strip() for line in text.splitlines() for m in [re.search(r'║([^║]{14})║.║', line)] if m]
        header = re.search(r'│ ?([A-Z] [^ │]+(?: [^ │]+)?) +Age ', text)
        assert len(listed) == 20, (action, week, len(listed))
        place = listed.index(header.group(1)) + 1 if header else None
        rows.append({'action': action, 'week': week, 'screen': index, 'place': place, 'id': roster(images[week - 1])[place - 1] if place else 0})
    moves = []
    for n in range(1, 45):
        old, new = set(roster(images[n - 1])) - {0}, set(roster(images[n])) - {0}
        if old != new:
            moves.append({'week': n, 'in': sorted(new - old), 'out': sorted(old - new)})
    with open(HERE / 'taken-r0001.json', 'x') as handle:
        handle.write(json.dumps({'task': 'T704', 'code': 'runs/T704/taken.py', 'club': CLUB, 'under_the_bar': rows, 'twenty_places_changed': moves}, indent=1) + '\n')


if __name__ == '__main__':
    main()
