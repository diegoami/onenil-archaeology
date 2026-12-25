#!/usr/bin/env python3
"""T707 (F700): the four remembered cells that matter most, in one run of the original from the shipped save (Watch off), by keys from the main menu.

    python3 runs/T707/run.py        writes runs/T707/bars-rNNNN.json (cell values, row numbers and digests only)
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T658')]
import guest      # noqa: E402
import harness    # noqa: E402

CELLS = {'main_menu_00E0': (0xE0, 1), 'squad_037E': (0x37E, 1), 'staff_role_027F': (0x27F, 1), 'staff_top_027C': (0x27C, 2), 'staff_bar_027E': (0x27E, 1), 'youth_position_12E0': (0x12E0, 1)}


def main():
    guest.SCAN.setdefault('h', 0x23)
    save = ROOT / '.cache/One-Nil96/SAVE1.1-0'
    o = harness.build(save, watch=0)
    g = o.w.g
    steps = []

    def screen():
        return bytes(g.mem(0xB8000, 4000))

    def note(what, **extra):
        steps.append({'after': what, **{k: g.rd(a, n) for k, (a, n) in CELLS.items()}, **extra})
        print(json.dumps(steps[-1]), flush=True)

    def keys(*names):
        for name in names:
            harness.press(o, name)

    def box(what):
        """Press h and name the screen rows (from 1) where the box that comes up has a cell in attribute 70h."""
        before = screen()
        keys('h')
        after = screen()
        rows = sorted({i // 160 + 1 for i in range(0, 4000, 2) if after[i:i + 2] != before[i:i + 2] and after[i + 1] == 0x70})
        note(what, highlighted_rows=rows)

    def menu(row):
        harness.to_row(o, row)

    note('start')
    menu(3)
    keys('Return', 'Down', 'Down', 'Down', 'Down')
    note('own list, Down 4')
    box('youth position box, first visit')
    keys('Down', 'Down')
    note('youth box, Down 2')
    keys('Escape')
    box('youth position box, second visit')
    keys('Escape', 'Escape')
    note('back at the main menu')
    menu(16)
    keys('Return', 'Down', 'space')
    note('other teams, the next club, its squad')
    keys('Down', 'Down', 'Down')
    note('that squad, Down 3')
    keys('Escape', 'Escape')
    menu(3)
    keys('Return')
    note('own list opened again')
    keys('Escape')
    menu(7)
    keys('Return')
    note('new staff, first visit')
    keys('Down', 'Down', 'Down')
    note('staff, Down 3')
    keys('Right')
    note('staff, the next role')
    keys('Escape')
    menu(7)
    keys('Return')
    note('new staff, second visit')
    keys('Escape')
    menu(1)
    info = o.week()[1]
    note('a week played from row 1', draws=info['draws'])
    keys('space')
    note('space at the main menu')
    record = {'schema': 'onenil-arch/t707-bars/1', 'save_sha256': hashlib.sha256(save.read_bytes()).hexdigest(), 'steps': steps,
              'harness': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T658/harness.py', 'runs/T707/run.py')}}
    n = 1
    while (HERE / f'bars-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'bars-r{n:04d}.json', 'x') as f:
        f.write(json.dumps(record, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
