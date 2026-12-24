#!/usr/bin/env python3
"""T676 / F671: the saved marker view stands in the next watched match. `--check` needs no original: it reads this
task's two records, T478's record of the same week at view 0 and the listings."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PINS = (
    # at a match's start the pointer DS:D0C0 is set to [DS:DCC0] + 17h; nothing is stored through it here
    ('seg_0AB9_14.asm', '86F1', 'lea ax, es:[di + 0x17]'),
    ('seg_0AB9_14.asm', '86F7', 'mov word ptr [0xd0c0], ax'),
    # the key step reaches the byte through that pointer
    ('seg_0AB9_13.asm', '7979', 'les di, ptr [0xd0c0]'),
)

CLAIMS = {
    'start': {0: '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36',
              1: '91b8936ea7f9d1067a01cc6d6229b5d6cdf864aa514a546016d574ad49ab34f5'},
    'draws': {0: 176134, 1: 195537},
    'image': {0: 'f3aa2e4f', 1: '2c6a1e08'},
    'result': {0: [1, 4], 1: [2, 0]},
    'first_difference': 3544,
    # at the first difference: view 0 draws 1..5 for the new direction after a refused step; view 1 does not
    'refusal_draw': ('0AB9:72AA', 5),
}


def load():
    records = {view: json.loads((HERE / f'run-v{view}-r0001.json').read_text()) for view in (0, 1)}
    records['t478'] = json.loads((ROOT / 'runs/T478/census-r0001.json').read_text())['weeks']['1']
    return records


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def problems(records, claims=CLAIMS):
    out = pin_problems()
    for view in (0, 1):
        run = records[view]
        if run['start_image_sha256'] != claims['start'][view]:
            out.append(f'view {view}: another start image')
        if run['draw_count'] != claims['draws'][view] or not run['image_sha256'].startswith(claims['image'][view]):
            out.append(f"view {view}: {run['draw_count']} draws, image {run['image_sha256'][:8]}")
        if run['result']['goals'] != claims['result'][view]:
            out.append(f"view {view}: the result {run['result']['goals']}")
        kept = (run['view_at_start'], run['view_at_end'], run['view_in_image'], [b for _, b in run['kickoffs']])
        if kept != (view, view, view, [view]) or run['view_writes']:
            out.append(f'view {view}: the byte {kept}, writes {run["view_writes"]}')
        if run['first_difference'] != claims['first_difference']:
            out.append(f"view {view}: the first difference {run['first_difference']}")
    zero, one = (records[view]['around_first_difference'] for view in (0, 1))
    # the window starts 20 draws before the first difference: equal up to it, then not
    if zero[:20] != one[:20] or zero[20] == one[20]:
        out.append('the window does not part at its middle')
    chain, n, _ = zero[20]
    if (claims['refusal_draw'][0] not in chain or n != claims['refusal_draw'][1]
            or claims['refusal_draw'][0] in one[20][0]):
        out.append(f'the first difference is not the refused step: {zero[20]}')
    census = records['t478']
    if (records[0]['draw_count'], records[0]['site_sequence_sha256'], records[0]['image_sha256']) != (
            census['draws'], census['sequence_sha256'], census['image_sha256']):
        out.append('view 0 is not the week T478 recorded')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T676: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
