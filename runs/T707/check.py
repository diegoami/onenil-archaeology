#!/usr/bin/env python3
"""T707 (F700): the finding's cited instructions, its cells and its four runs, without the originals.

    python3 runs/T707/check.py --check
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

CODE = ROOT / 'static/1-0-exe/code'
# (segment, offset, bytes, what the finding says of it)
CITED = [('0AB9', 'CCAB', '803E180D00', 'during a match?'), ('0AB9', 'CCB2', 'C6067E0301', 'squad bar := 1'),
         ('0AB9', 'AD83', 'BF7E03', "the browser's squad: DS:037E"), ('0AB9', 'D101', 'BF7E03', 'the squad list: DS:037E'),
         ('0AB9', 'D10C', '9AC40E2A23', 'the squad list turns its bar'), ('0AB9', 'AD8A', '9AC40E2A23', "the browser's squad turns the same bar"),
         ('1B55', '333B', 'C606900D03', 'tactics panel: view := 3'), ('0006', '1C68', 'C606E00003', 'space: menu row 3'), ('0006', '1D46', 'C606E00001', 'menu row 1'),
         ('0AB9', 'C4D1', 'C6062A9A00', 'player screen: page 0'), ('01EF', '0BCB', 'C6062A9A00', 'bid: page 0'), ('0AB9', 'C0F5', 'C6062A9A00', 'contract: page 0'),
         ('06E8', '2FC7', 'C6062A9A00', 'page 0'), ('1B55', '5B0D', 'BFE012', 'youth position box on DS:12E0'), ('0AB9', '963C', 'BFE80B', 'trial length on DS:0BE8'),
         ('01EF', '3582', 'BF7F02', 'staff role'), ('01EF', '3603', 'BF7E02', 'staff bar'), ('01EF', '3608', 'BF7C02', 'staff top'),
         ('0AB9', '96BF', 'BFEE0B', 'tactics row'), ('0006', '1144', 'BF2000', 'configuration row'), ('01EF', '15EB', 'C606E3011D', 'scout cursor'),
         ('01EF', '0E83', '36C745FE0100', 'market row'), ('01EF', '48E9', 'C646FF01', 'cup results page'), ('0AB9', 'D5F7', 'C646FB03', 'pre-match menu bar')]
# the cells the finding calls static: (offset in DS, size)
STATIC = [(0xE0, 1), (0x28, 1), (0x0D90, 1), (0x037E, 1), (0x9A2A, 1), (0x0CD4, 1), (0x0C74, 1), (0x0BEE, 1), (0x20, 1), (0x027F, 1), (0x027C, 2), (0x027E, 1), (0x12E0, 1), (0x0BE8, 1)]
RECORD = HERE / 'bars-r0001.json'


def listing(segment):
    """{offset: bytes} of one code segment of the committed listings."""
    out = {}
    for path in sorted(CODE.glob(f'seg_{segment}_*.asm')):
        for line in path.read_text().splitlines():
            m = re.match(r'([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)', line)
            if m:
                out[m[1]] = m[2].replace(' ', '')
    return out


def cited_problems(cited=CITED):
    segments, bad = {}, []
    for segment, at, raw, what in cited:
        found = segments.setdefault(segment, listing(segment)).get(at)
        if found != raw:
            bad.append(f'{segment}:{at} ({what}): the listing has {found}, not {raw}')
    return bad


def saved_problems(static=STATIC):
    ranges = [(int(d[3:], 16), size) for d, size in save.BLOCKS if d.startswith('DS:')]
    return [f'DS:{at:04X} lies in the saved block at DS:{start:04X}' for at, size in static for start, length in ranges if at < start + length and start < at + size]


def run_problems(record):
    """The four rows of the finding's table of runs, read from the record."""
    steps = {s['after']: s for s in record['steps']}

    def v(after, cell):
        return steps[after][cell]
    claims = {
        'the own list leaves the bar at 5': v('own list, Down 4', 'squad_037E') == 5,
        "another club's squad moves it to 8": v('that squad, Down 3', 'squad_037E') == 8,
        'the own list opens at 8': v('own list opened again', 'squad_037E') == 8,
        'the staff bar survives a change of role': (v('staff, Down 3', 'staff_bar_027E'), v('staff, the next role', 'staff_bar_027E'), v('new staff, second visit', 'staff_bar_027E')) == (4, 4, 4),
        'the role is kept': v('new staff, second visit', 'staff_role_027F') == 2,
        'the first youth box marks row 5': v('youth position box, first visit', 'highlighted_rows') == [5],
        'the second marks row 7': v('youth position box, second visit', 'highlighted_rows') == [7] and v('youth position box, second visit', 'youth_position_12E0') == 3,
        'the menu bar is on row 1 after a week': v('a week played from row 1', 'main_menu_00E0') == 1,
        'space sets row 3': v('space at the main menu', 'main_menu_00E0') == 3,
    }
    return [f'the record does not show: {name}' for name, holds in claims.items() if not holds]


def finding_problems(text):
    """Every static cell is named in the finding."""
    names = {f'{at:04X}' for at, _ in STATIC}
    return [f'F700 does not name DS:{n}' for n in sorted(names) if n not in text]


def main():
    record = json.loads(RECORD.read_text())
    problems = cited_problems() + saved_problems() + run_problems(record) + finding_problems((ROOT / 'findings/F700.md').read_text())
    for name, digest in record['harness'].items():
        if name == 'runs/T707/run.py' and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            problems.append(f'{name} is not the program that wrote the record')
    for line in problems:
        print(line)
    print('T707 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
