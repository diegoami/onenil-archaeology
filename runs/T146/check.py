#!/usr/bin/env python3
"""T146: authenticate the skills screen's bar decode (F146).

The mechanism (F146, from the committed listing): the skills draw 1B55:478C
reads an 8-byte per-player record at D7BA + index*8, walks rows 1..22, pulls
each row's value through two DS tables indexed by record byte 7 (table A at
DS:0x957D + g7*22 + row) and record byte 5 (table B at DS:0x96B1 + g5*22 +
A's output), scales it by (record byte 4 + 1) >> 8, and fills that many
bytes of colour 0x70 at byte 42 of the row's scanline band.

--check re-derives the tables from the committed hex dumps, re-measures the
committed T45 PNGs' bar rows (9 PNG px per buffer byte; the capture scales
the 640-px logical row by 1.125), re-solves each screen's (g7, g5, byte4)
consistency triple, and requires equality with the pinned record.
--mutation perturbs one decoded table byte in memory and must make the
verification fail (the checker refuses; nothing on disk is touched).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'skills-bars-r0001.json'
HEX_FILES = sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_*.hex'))
SCREENS = [
    ('T Flowers', ROOT / 'runs/T45/session-r0001/step-0003.png'),
    ('I Pearce', ROOT / 'runs/T45/session-r0001/step-0006.png'),
]
A_BASE = 0x957D  # [di - 0x6A83]: 0x10000 - 0x6A83, entry g7*22 + row
B_BASE = 0x96B1  # [di - 0x694F]: 0x10000 - 0x694F, entry g5*22 + A's output
GROUPS = 16      # search bound for both group selectors
PX_PER_BYTE = 9.0  # the capture's 1.125 x scale of the 8-px buffer byte
BAR_START_PX = 189  # byte 21 of the 160-byte logical row
ROW_PITCH_PX = 16
ROWS = 22

BRIGHT = (170, 170, 170)  # palette 7: the bar fill's bright dots


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_hex():
    data = {}
    for f in HEX_FILES:
        for line in f.read_text().splitlines():
            m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+) ', line)
            if m:
                off = int(m.group(1), 16)
                for i, b in enumerate(m.group(2).split()):
                    data[off + i] = int(b, 16)
    if not data:
        raise SystemExit('no hex rows parsed')
    return data


def tables(data):
    a = {g: {r: data[A_BASE + g * 22 + r] for r in range(1, ROWS + 1)} for g in range(GROUPS)}
    b = {g: {v: data[B_BASE + g * 22 + v] for v in range(0, ROWS + 1)} for g in range(GROUPS)}
    return a, b


def measure(png):
    """The solid bright run at each row's scanline band, in PNG px."""
    from PIL import Image
    px = Image.open(png).convert('RGB').load()
    lengths = {}
    for r in range(1, ROWS + 1):
        y = ROW_PITCH_PX * r
        if px[BAR_START_PX, y] != BRIGHT:
            raise SystemExit(f'{png.name}: row {r} has no bar at its anchor pixel')
        n = 0
        while px[BAR_START_PX + n, y] == BRIGHT:
            n += 1
        lengths[r] = n
    return lengths


def solve(lengths):
    """All (g7, g5, byte4) triples satisfying F146's formula at k=9 px/byte."""
    data = load_hex()
    a, b = tables(data)
    lb = {}
    for r, n in lengths.items():
        v = n / PX_PER_BYTE
        if abs(v - round(v)) > 0.001:
            raise SystemExit(f'row {r}: {n} px is not integral at {PX_PER_BYTE} px/byte')
        lb[r] = round(v)
    sols = set()
    for g7 in range(GROUPS):
        for g5 in range(GROUPS):
            for b4p1 in range(1, 257):
                if all(
                    a[g7][r] <= ROWS
                    and (b[g5][a[g7][r]] * b4p1) >> 8 == lb[r]
                    for r in range(1, ROWS + 1)
                ):
                    sols.add((g7, g5, b4p1 - 1))
    return sorted([list(s) for s in sols]), lb


def build():
    screens = {}
    for name, png in SCREENS:
        lengths = measure(png)
        sols, lb = solve(lengths)
        screens[name] = {
            'png': str(png.relative_to(ROOT)),
            'png_sha256': sha256(png),
            'bar_px': {str(r): lengths[r] for r in sorted(lengths)},
            'bar_bytes': {str(r): lb[r] for r in sorted(lb)},
            'solutions': sorted(sols),
        }
    return {
        'schema': 'skills-bars/1',
        'sources': {
            'hex': {f.name: sha256(f) for f in HEX_FILES},
            'session': 'runs/T45/session-r0001 (the witnessed skills screens)',
        },
        'geometry': {
            'bar_start_px': BAR_START_PX,
            'row_pitch_px': ROW_PITCH_PX,
            'px_per_byte': PX_PER_BYTE,
            'a_base': A_BASE,
            'b_base': B_BASE,
        },
        'screens': screens,
    }


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    built = build()
    if mutation:
        # perturb, per screen, one decoded table byte that the screen's own
        # pinned solution reads; that screen's solution must then vanish
        data = load_hex()
        refused_all = True
        for name, _ in SCREENS:
            sols = pinned['screens'][name]['solutions']
            if not sols:
                refused_all = False
                continue
            g7, g5, b4 = sols[0]
            victim = B_BASE + g5 * 22 + data[A_BASE + g7 * 22 + 1]
            d2 = dict(data)
            d2[victim] ^= 0xFF
            a, b = tables(d2)
            lb = {int(r): v for r, v in built['screens'][name]['bar_bytes'].items()}
            still = any(
                all(
                    a[g7p][r] <= ROWS
                    and (b[g5p][a[g7p][r]] * b4p1) >> 8 == lb[r]
                    for r in range(1, ROWS + 1)
                )
                for g7p in range(GROUPS) for g5p in range(GROUPS)
                for b4p1 in range(1, 257)
            )
            if still:
                refused_all = False
        if not refused_all:
            raise SystemExit('mutation NOT refused: a perturbed table byte left a screen solvable')
        print('mutation refused: each screen\'s perturbed table byte breaks its solution')
        return
    if pinned['schema'] != 'skills-bars/1':
        raise SystemExit('record schema differs')
    for key in ('hex',):
        if pinned['sources'][key] != built['sources'][key]:
            raise SystemExit(f'source digests differ: {key}')
    if pinned['geometry'] != built['geometry']:
        raise SystemExit('geometry differs')
    for name, _ in SCREENS:
        got, want = built['screens'][name], pinned['screens'][name]
        if got['png_sha256'] != want['png_sha256']:
            raise SystemExit(f'{name}: PNG digest differs')
        if got['bar_px'] != want['bar_px']:
            raise SystemExit(f'{name}: measured bar lengths differ')
        if got['bar_bytes'] != want['bar_bytes']:
            raise SystemExit(f'{name}: derived bar bytes differ')
        if got['solutions'] != want['solutions']:
            raise SystemExit(f'{name}: consistency solutions differ')
        if not want['solutions']:
            raise SystemExit(f'{name}: no consistency solution')
    print('skills bars: ready')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='perturb one decoded table byte in memory; the verification must fail')
    ap.add_argument('--record', action='store_true',
                    help='write the record from the committed sources')
    args = ap.parse_args()
    if args.record:
        RECORD.write_text(json.dumps(build(), indent=1, sort_keys=True) + '\n')
        print(f'record written: {RECORD}')
        return
    if args.check:
        check(args.mutation)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
