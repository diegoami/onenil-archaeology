#!/usr/bin/env python3
"""T712 (F702): the record of the far pointers against itself and the finding's table. Reads tracked files only.

    python3 runs/T712/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    ptr = read(HERE / 'pointers-r0001.json')
    finding = (ROOT / 'findings/F702.md').read_text()
    cold, moved, saved = (ptr[k] for k in ('cold_start_at_the_first_key_wait', 'cold_start_loaded_at_1000h', 'save_loaded'))
    need((cold['load'], moved['load'], saved['load']) == (0x823, 0x1000, 0x823) and cold['cells'] == saved['cells'], 'the two states')
    need(all(moved['cells'][c]['offset'] == v['offset'] and (moved['cells'][c]['segment'] == v['segment'] if c == 'DD58' else moved['cells'][c]['segment_less_load'] == v['segment_less_load'])
             for c, v in cold['cells'].items()), 'segment = load + constant')
    for cell, v in saved['cells'].items():
        if cell != 'DCB6':
            a = int(cell, 16) - 0xDCB9
            row = f"| `DS:{cell}` |"
            line = next((x for x in finding.splitlines() if x.startswith(row)), '')
            need(f"| {a}, {a + 1}: {v['offset']}, 0 | {a + 2}, {a + 3} |" in line and f"**{v['segment'] & 255}, {v['segment'] >> 8}**" in line, f'{cell}: its row in the finding')
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T712:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
