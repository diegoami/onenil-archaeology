#!/usr/bin/env python3
"""T699 (F694): the save map, the cited instructions and the three records, without the originals.   python3 runs/T699/check.py --check"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

CODE = ROOT / 'static/1-0-exe/code'
WORDS = (0xD142, 0xD144, 0xD146)
CITED = [('0AB9', 'E2C4', 'A342D1'), ('0AB9', 'B4B1', 'A342D1'), ('0AB9', 'B526', '899542D1'), ('0AB9', 'EAC1', 'A344D1'), ('0AB9', 'EAC4', 'A346D1'),
         ('01EF', '0099', '8B9542D1'), ('01EF', '021C', '83BD42D100'), ('01EF', '4D61', '9AB6EAB90A'), ('01EF', '4E31', 'E87EB3'), ('1998', '0504', '833E42D100')]


def listing(segment):
    out = {}
    for path in sorted(CODE.glob(f'seg_{segment}_*.asm')):
        for line in path.read_text().splitlines():
            m = re.match(r'([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)', line)
            if m:
                out[m[1]] = m[2].replace(' ', '')
    return out


def cited_problems(cited=CITED):
    segments, bad = {}, []
    for segment, at, raw in cited:
        found = segments.setdefault(segment, listing(segment)).get(at)
        if found != raw:
            bad.append(f'{segment}:{at}: the listing has {found}, not {raw}')
    return bad


def saved_problems(words=WORDS):
    ranges = [(int(d[3:], 16), size) for d, size in save.BLOCKS if d.startswith('DS:')]
    return [f'DS:{w:04X} lies in a saved block' for w in words if any(at <= w < at + size for at, size in ranges)]


def records():
    return {n: json.loads((HERE / f'{n}-r0001.json').read_text()) for n in ('week31-fresh', 'week31-carried', 'load')}, json.loads((ROOT / 'runs/T478/census-r0002.json').read_text())['weeks']['2']


def record_problems(r, control):
    bad = []
    fresh, carried, load = r['week31-fresh'], r['week31-carried'], r['load']
    if any(fresh[k] != carried[k] for k in ('draws', 'sequence_sha256', 'image_sha256')):
        bad.append('week 31 is not the same with the words set')
    if not all(carried['words_before_week'].values()) and carried['words_before_week']['D144'] == 0:
        bad.append('the carried run had no word set')
    if any(e['D144'] or e['D146'] for run in (carried, load) for e in run['events'] if e['at'] in ('after EAC4', '01EF:021C', '01EF:0099')):
        bad.append('D144 or D146 is not 0 at the clearing or at a read')
    week = load['weeks'][0]
    if (week['draws'], week['sequence_sha256'], week['image_sha256']) != (control['draws'], control['sequence_sha256'], control['image_sha256']):
        bad.append("the loaded week 2 is not T478's")
    if any(load['words_after_load'].values()):
        bad.append('a word is set after the load')
    return bad


def main():
    problems = cited_problems() + saved_problems() + record_problems(*records())
    for line in problems:
        print(line)
    print('T699 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
