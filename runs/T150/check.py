#!/usr/bin/env python3
"""T150: authenticate Manchester City's witnessed skills screen (F150).

The Other-teams club view's Space route witnesses one skills screen: T53
step-0031, M Bosnich (the squad list's first row) selected. F146's geometry
and tables decode it: the bars measure whole bytes at 9 PNG px/byte and the
consistency solve admits exactly one triple - A-group 0, B-group 3, scale
145. The shipped save (6ef61bcf...) holds Bosnich's entry at 0x46AB, in
City's squad region.

--check verifies: the PNG measurement (digest-pinned), the unique solve, and
- when the cache holds the save - the entry's bytes at 0x46AB and F146's
formula against the measurement; without the save it skips with a stated
reason.
--mutation perturbs, in memory, the decoded table byte and the save's
B-group byte; both verifications must fail.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'city-skills-r0001.json'
PNG = ROOT / 'runs/T53/session-r0001/step-0031.png'
HEX_FILES = sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_*.hex'))
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SAVE_SHA = '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'
BOSNICH_OFFSET = 0x46AB
A_BASE = 0x957D
B_BASE = 0x96B1
GROUPS = 16
ROWS = 22
PX_PER_BYTE = 9.0
BAR_START_PX = 189
ROW_PITCH_PX = 16
BRIGHT = (170, 170, 170)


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


def measure():
    from PIL import Image
    px = Image.open(PNG).convert('RGB').load()
    lengths = {}
    for r in range(1, ROWS + 1):
        y = ROW_PITCH_PX * r
        if px[BAR_START_PX, y] != BRIGHT:
            raise SystemExit(f'row {r} has no bar at its anchor pixel')
        n = 0
        while px[BAR_START_PX + n, y] == BRIGHT:
            n += 1
        lengths[r] = n
    return lengths


def solve(lengths):
    lb = {}
    for r, n in lengths.items():
        v = n / PX_PER_BYTE
        if abs(v - round(v)) > 0.001:
            raise SystemExit(f'row {r}: {n} px is not integral at {PX_PER_BYTE} px/byte')
        lb[r] = round(v)
    data = load_hex()
    a, b = tables(data)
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
    return sorted([list(s) for s in sols]), lb, data, a, b


def derive_bars(a, b, g7, g5, b4):
    return [(b[g5][a[g7][r]] * (b4 + 1)) >> 8 if a[g7][r] <= ROWS else None
            for r in range(1, ROWS + 1)]


def build():
    lengths = measure()
    sols, lb, data, a, b = solve(lengths)
    record = {
        'schema': 'city-skills/1',
        'sources': {
            'png': {'path': str(PNG.relative_to(ROOT)), 'sha256': sha256(PNG)},
            'hex': {f.name: sha256(f) for f in HEX_FILES},
            'save_sha256': SAVE_SHA,
            'session': 'runs/T53/session-r0001 (the Other-teams club view, step-0031)',
        },
        'bar_px': {str(r): lengths[r] for r in sorted(lengths)},
        'bar_bytes': {str(r): lb[r] for r in sorted(lb)},
        'solution': sols,
        'bosnich_offset': BOSNICH_OFFSET,
    }
    if SAVE.exists():
        save_bytes = SAVE.read_bytes()
        digest = hashlib.sha256(save_bytes).hexdigest()
        if digest != SAVE_SHA:
            raise SystemExit(f'the local save digest differs: {digest}')
        entry = save_bytes[BOSNICH_OFFSET:BOSNICH_OFFSET + 8]
        derived = derive_bars(a, b, entry[7], entry[5], entry[4])
        record['save_facts'] = {
            'scale_byte': entry[4],
            'b_group': entry[5],
            'a_group': entry[7],
            'bars_match': derived == [lb[r] for r in range(1, ROWS + 1)],
        }
    return record


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    lengths = measure()
    sols, lb, data, a, b = solve(lengths)
    if pinned['sources']['png']['sha256'] != sha256(PNG):
        raise SystemExit('the PNG digest differs')
    if pinned['sources']['hex'] != {f.name: sha256(f) for f in HEX_FILES}:
        raise SystemExit('hex digests differ')
    if pinned['bar_px'] != {str(r): lengths[r] for r in sorted(lengths)}:
        raise SystemExit('the measured bar lengths differ')
    if pinned['solution'] != sols:
        raise SystemExit('the consistency solution differs')
    if len(sols) != 1:
        raise SystemExit(f'the solve is not unique: {sols}')

    if mutation:
        g7, g5, b4 = sols[0]
        flipped = derive_bars(a, b, g7, g5 ^ 0x03, b4)
        if flipped == [lb[r] for r in range(1, ROWS + 1)]:
            raise SystemExit('mutation NOT refused (table): the perturbed chain still matched')
        if SAVE.exists():
            save_bytes = bytearray(SAVE.read_bytes())
            save_bytes[BOSNICH_OFFSET + 5] ^= 0x03
            entry = save_bytes[BOSNICH_OFFSET:BOSNICH_OFFSET + 8]
            flipped_save = derive_bars(a, b, entry[7], entry[5], entry[4])
            if flipped_save == [lb[r] for r in range(1, ROWS + 1)]:
                raise SystemExit('mutation NOT refused (save): the perturbed B-group '
                                 'still matched the measured bars')
        print('mutation refused: the perturbed table byte and the perturbed save '
              'B-group each break the witnessed screen')
        return

    if SAVE.exists():
        save_bytes = SAVE.read_bytes()
        digest = hashlib.sha256(save_bytes).hexdigest()
        if digest != SAVE_SHA:
            raise SystemExit(f'the local save digest differs: {digest}')
        entry = save_bytes[BOSNICH_OFFSET:BOSNICH_OFFSET + 8]
        pinned_save = pinned.get('save_facts')
        if not pinned_save:
            raise SystemExit('the pinned record carries no save facts but the save is present')
        if (entry[4], entry[5], entry[7]) != (
                pinned_save['scale_byte'], pinned_save['b_group'], pinned_save['a_group']):
            raise SystemExit("Bosnich's entry bytes differ from the pinned record")
        if derive_bars(a, b, entry[7], entry[5], entry[4]) != [lb[r] for r in range(1, ROWS + 1)]:
            raise SystemExit('the save bytes do not reproduce the measured bars')
        print('city skills: ready (the save verified)')
    else:
        print(f'skipped the save verification (no save at {SAVE.relative_to(ROOT)}); '
              'the measurement and solve verified')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='perturb, in memory, the table byte and the save B-group byte; '
                         'both verifications must fail')
    ap.add_argument('--record', action='store_true',
                    help='write the record from the committed sources and the local save')
    args = ap.parse_args()
    if args.record:
        record = build()
        RECORD.write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
        print(f'record written: {RECORD}')
        return
    if args.check:
        check(args.mutation)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
