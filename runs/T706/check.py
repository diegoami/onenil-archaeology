#!/usr/bin/env python3
"""T706 (F699): the record shows what the finding says, without the originals.   python3 runs/T706/check.py --check"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = HERE / 'leftovers-r0001.json'
NAMED = ['DS:0028', 'DS:D1D4', 'DS:D1D6', 'DS:D1D8', 'DS:D676', 'DS:D67A', 'DS:D67E', 'DS:D682', 'DS:DE88', 'DS:DE8A', 'DS:DEFE', 'DS:DF04']
STAGES = {'control', 'visit', 'fill-00', 'fill-FF', 'fill-A5'}


def problems(record):
    bad = []
    top = record['stack_at_the_menu']['ss'] * 16 + record['stack_at_the_menu']['sp']
    named, stack, ticks = [], 0, 0
    for where, length in record['runs']:
        if where.startswith('DS:'):
            named += [where] * length
        elif int(where.split()[1], 16) == 0x46C:
            ticks += length
        elif top - 0x1000 <= int(where.split()[1], 16) and int(where.split()[1], 16) + length <= top:
            stack += length
        else:
            bad.append(f'{where}: not in the data segment, the tick count or the dead stack')
    if named != NAMED:
        bad.append(f'the data-segment bytes are {named}')
    if (stack, ticks, record['differing_bytes_outside']) != (1868, 1, 1881):
        bad.append(f'{stack} stack bytes, {ticks} tick byte, {record["differing_bytes_outside"]} in all')
    if record['saved_bytes_that_differ'] != 0 or len(set(record['images_before_week'])) != 1:
        bad.append('a saved byte differs after the visit')
    weeks = record['weeks']
    if set(weeks) != STAGES or any(w is None for w in weeks.values()) or len({(w['draws'], w['sequence_sha256'], w['image_sha256']) for w in weeks.values()}) != 1:
        bad.append('the five weeks are not one week')
    elif (weeks['control']['draws'], weeks['control']['image_sha256'][:8]) != (17157, '4ccdda39'):
        bad.append('the week is not the one the finding names')
    return bad


def finding_problems(text):
    return [f'F699 does not name {n}' for n in NAMED if n[3:] not in text]


def main():
    found = problems(json.loads(RECORD.read_text())) + finding_problems((ROOT / 'findings/F699.md').read_text())
    for line in found:
        print(line)
    print('T706 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
