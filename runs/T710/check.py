#!/usr/bin/env python3
"""T710 (F702): the record against T619's and the finding. Reads tracked files only.

    python3 runs/T710/check.py --check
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

    r = read(HERE / 'writes-r0001.json')
    t619 = read(ROOT / 'runs/T619/chain-r0002.json')['calls']
    need(r['writes'] == [] and r['byte_at_start'] == 76 and all(c['byte_after'] == 76 for c in r['calls']), 'the byte changed')
    (a,) = r['at_2A94']
    need((a['week'], a['person'], a['address'], a['byte'], a['writes_before']) == (58, 130, 'DS:DD3B', 76, 0), 'what 2A94 reads')
    need(r['start_image_sha256'] == t619[0]['start_sha256'] and [c['image_sha256'] for c in r['calls']] == [c['end_sha256'] for c in t619[:2]], 'not T619\'s weeks')
    finding = (ROOT / 'findings/F702.md').read_text()
    ptr = read(HERE / 'pointers-r0001.json')
    cold, moved, saved = (ptr[k] for k in ('cold_start_at_the_first_key_wait', 'cold_start_loaded_at_1000h', 'save_loaded'))
    need((cold['load'], moved['load'], saved['load']) == (0x823, 0x1000, 0x823) and cold['cells'] == saved['cells'], 'the pointers: the two states')
    need(all(moved['cells'][c]['offset'] == v['offset'] and (moved['cells'][c]['segment'] == v['segment'] if c == 'DD58' else moved['cells'][c]['segment_less_load'] == v['segment_less_load'])
             for c, v in cold['cells'].items()), 'the pointers: segment = load + constant')
    for cell, v in saved['cells'].items():
        if cell != 'DCB6':
            need(f"**{v['segment'] & 255}, {v['segment'] >> 8}**" in finding, f'the pointers: {cell} in the finding')
    n = read(HERE / 'names-r0001.json')
    need((len(n['same_in_all_four']), len(n['past_the_name_in_all_four_and_zero'])) == (52, 23) and '52 ids hold the same byte in all four, 23 of them' in finding, 'the names across the league files')
    need(f"draw {a['draws']:,}" in finding and '**no write**' in finding, 'the finding')
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T710:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
