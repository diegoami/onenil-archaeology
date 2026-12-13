#!/usr/bin/env python3
"""T251: the history block holds thirty records: a season's end moves the first twenty-nine one place on, drops the oldest and writes the new record first (06E8:26C3, F182 item 1), on a crafted block of thirty records.

    python3 runs/T251/check.py --check       the listing (committed); the record of the run (committed screenshots and digests) against the model of the shift and T250's model of the page
    python3 runs/T251/check.py --record DIR DIR2   write history-limit-r0001.json from the two runs (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions that F182 item 1 and 2 cite (the move of `0x6AF` bytes, the clear of the first record, the year), and the head's call (`01EF:2CE1-2CF5`).
2. The model `shifted(block, new)`: the block after the season's end. 3. The run (runs/T251/run.py): the block read from the emulator's memory, five screenshots of the list; every cell
of each screenshot against T250's model of the page for the record the model puts at that position.
Records hold digests and counts (rule 13, 14); the screenshots are rendered screens (committed).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    """A task's checker, loaded once per process: a test run that loads T250's checker for its own tests (tests/static/test_history_list_drawing.py) shares it (each load of its chain of checkers costs 1.8 GB)."""
    key = f't{task}_check'
    if path is None and key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if path is None:
        sys.modules[key] = mod
    return mod


T250 = _load(250)
SPEC = _load(251, HERE / 'spec.py')
LISTING = T250.LISTING
RECORD = HERE / 'history-limit-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_06E8_04.asm', '26C3', 'enter 8, 0'),
    ('seg_06E8_04.asm', '26C7', 'les di, ptr [0xdcbc]'),
    ('seg_06E8_04.asm', '26CB', 'push es'),
    ('seg_06E8_04.asm', '26CC', 'push di'),
    ('seg_06E8_04.asm', '26CD', 'les di, ptr [0xdcbc]'),
    ('seg_06E8_04.asm', '26D1', 'add di, 0x3b'),
    ('seg_06E8_04.asm', '26D5', 'push es'),
    ('seg_06E8_04.asm', '26D6', 'push di'),
    ('seg_06E8_04.asm', '26D7', 'push 0x6af'),
    ('seg_06E8_04.asm', '26DA', 'call far 24BC:01C2'),
    ('seg_06E8_04.asm', '26DF', 'les di, ptr [0xdcbc]'),
    ('seg_06E8_04.asm', '26E3', 'push es'),
    ('seg_06E8_04.asm', '26E4', 'push di'),
    ('seg_06E8_04.asm', '26E5', 'push 0x3b'),
    ('seg_06E8_04.asm', '26E7', 'push 0'),
    ('seg_06E8_04.asm', '26E9', 'call far 24BC:0222'),
    ('seg_06E8_04.asm', '26EE', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_04.asm', '26F2', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_04.asm', '26F6', 'xor ah, ah'),
    ('seg_06E8_04.asm', '26F8', 'add ax, word ptr [0xdcda]'),
    ('seg_06E8_04.asm', '26FC', 'les di, ptr [0xdcbc]'),
    ('seg_06E8_04.asm', '2700', 'mov word ptr es:[di + 0x27], ax'),
    ('seg_24BC_01.asm', '01C2', 'push bp'),
    ('seg_24BC_01.asm', '01C3', 'mov bp, sp'),
    ('seg_24BC_01.asm', '01C5', 'push ds'),
    ('seg_24BC_01.asm', '01C6', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '01CA', 'les di, ptr [bp + 8]'),
    ('seg_24BC_01.asm', '01CE', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01D2', 'mov dx, 0'),
    ('seg_24BC_01.asm', '01D5', 'mov bx, 2'),
    ('seg_24BC_01.asm', '01D8', 'div bx'),
    ('seg_24BC_01.asm', '01DA', 'mov cx, ax'),
    ('seg_24BC_01.asm', '01DC', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01E0', 'cld'),
    ('seg_24BC_01.asm', '01E1', 'cmp si, di'),
    ('seg_24BC_01.asm', '01E3', 'ja 0x1f6'),
    ('seg_24BC_01.asm', '01E5', 'std'),
    ('seg_24BC_01.asm', '01E6', 'add si, ax'),
    ('seg_24BC_01.asm', '01E8', 'dec si'),
    ('seg_24BC_01.asm', '01E9', 'add di, ax'),
    ('seg_24BC_01.asm', '01EB', 'dec di'),
    ('seg_24BC_01.asm', '01EC', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01EF', 'je 0x1f2'),
    ('seg_24BC_01.asm', '01F1', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01F2', 'dec si'),
    ('seg_24BC_01.asm', '01F3', 'dec di'),
    ('seg_24BC_01.asm', '01F4', 'jmp 0x1fc'),
    ('seg_24BC_01.asm', '01F6', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01F9', 'je 0x1fc'),
    ('seg_24BC_01.asm', '01FB', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01FC', 'rep movsw word ptr es:[di], word ptr [si]'),
    ('seg_24BC_01.asm', '01FE', 'pop ds'),
    ('seg_24BC_01.asm', '01FF', 'leave'),
    ('seg_24BC_01.asm', '0200', 'retf 0xa'),
    ('seg_24BC_01.asm', '0222', 'push bp'),
    ('seg_24BC_01.asm', '0223', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0225', 'mov cx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0229', 'push cx'),
    ('seg_24BC_01.asm', '022A', 'shr cx, 1'),
    ('seg_24BC_01.asm', '022C', 'cld'),
    ('seg_24BC_01.asm', '022D', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0231', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0235', 'mov ah, al'),
    ('seg_24BC_01.asm', '0237', 'rep stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0239', 'pop cx'),
    ('seg_24BC_01.asm', '023A', 'and cx, 1'),
    ('seg_24BC_01.asm', '023D', 'rep stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '023F', 'leave'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
    ('seg_01EF_04.asm', '2CE1', 'inc byte ptr es:[di + 1]'),
    ('seg_01EF_04.asm', '2CE5', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_04.asm', '2CE9', 'cmp byte ptr es:[di + 1], 1'),
    ('seg_01EF_04.asm', '2CEE', 'je 0x2cf7'),
    ('seg_01EF_04.asm', '2CF0', 'call far 06E8:26C3'),
    ('seg_01EF_04.asm', '2CF5', 'jmp 0x2cfc'),
]

COUNT, SIZE = 30, 0x3B                      # 1A8D (cmp word ptr [bp - 4], 0x1e), 1A79 (imul ax, word ptr [bp - 4], 0x3b): F241, F182
MOVE = 0x6AF                                # 26D7: push 0x6af, the bytes that 24BC:01C2 moves
YEAR_AT, PRESENT_AT = 0x27, 0x18            # 26FC ... 2700 (the word es:[di + 0x27]), 1A83 (the byte es:[di - 0x23] of the next record)
SHOTS = ['p01', 'p02', 'p29', 'p30', 'p30-again']
SHOT_FILES = [s + '.png' for s in SHOTS]
POSITION = {'p01': 1, 'p02': 2, 'p29': 29, 'p30': 30, 'p30-again': 30}      # the list's cursor at each screenshot: Return, Down, 27 Downs, Down, Down (F241: it stops at the last record)


def listing_errors():
    errs, cache = [], {}
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def shifted(block, new):
    """06E8:26C3 (26C7 ... 26E9): the first `0x6AF` bytes of the block (twenty-nine records) are moved one record on (`24BC:01C2`, source the block, destination the block + 0x3B, 26DA), the first record
    is cleared (`24BC:0222`, 0x3B bytes of 0): the thirtieth record is not copied (it is overwritten by the twenty-ninth). The new record is then written into the first (the year word 26EE ... 2700)."""
    assert MOVE == (COUNT - 1) * SIZE and len(block) == COUNT
    return [new] + list(block[:MOVE // SIZE])


def year_of(record):
    return record[YEAR_AT] | record[YEAR_AT + 1] << 8


def new_year(season, base):
    """26EE ... 2700: the season counter [DS:D7D2 + 1] plus the word DS:DCDA (the save's year, F182 item 2)."""
    return season + base


def positions(block):
    """The record that the list shows at each cursor position 1 ... 30 (the newest first; F241)."""
    return {n + 1: r for n, r in enumerate(block)}


def digest(record):
    return hashlib.sha256(bytes(record)).hexdigest()


def run_errors(rec, directory):
    """The record's claims about the block, then every cell of the five screens against T250's model of the page for the record at that position."""
    errs = []
    before, after, new = [bytes(r) for r in SPEC.RECORDS], rec['after'], bytes(rec['new_record'])
    if [digest(r) for r in before] != rec['before'] or len(after) != COUNT or len(new) != SIZE:
        errs.append('the block before')
    if after != [digest(r) for r in shifted(before, new)]:
        errs.append('the block after is not the shifted one')
    if rec['years_after'] != [year_of(r) for r in shifted(before, new)] or year_of(new) != new_year(rec['season_after'], rec['year_base']):
        errs.append('the years')
    if digest(before[-1]) in rec['after'] or digest(new) in rec['before'] or not new[PRESENT_AT]:
        errs.append('the oldest record is kept or the new one is not new')
    if (rec['week_after'], rec['season_after'], rec['year_base']) != (0, 2, 1995) or rec['manager_index'] != T250.MANAGER:
        errs.append('the state after the season')
    pngs, glyphs, seen = {}, {}, {}
    page = positions(shifted(before, new))
    for shot in SHOTS:
        pngs[shot] = (directory / f'{shot}.png').read_bytes()
        errs += T250.screen_errors(page[POSITION[shot]], pngs[shot], shot, glyphs, seen)
    if len({hashlib.sha256(p).hexdigest() for p in pngs.values()}) != len(SHOTS) - 1 or pngs['p30'] != pngs['p30-again']:
        errs.append('the screens are not four different ones with the last repeated')
    for shot, png in pngs.items():
        if hashlib.sha256(png).hexdigest() != rec['shots'].get(shot):
            errs.append(f'{shot}.png: digest')
    return errs


def make_record(run1, run2):
    a, b = Path(run1), Path(run2)
    for name in SHOT_FILES:
        if (a / name).read_bytes() != (b / name).read_bytes():
            raise SystemExit(f'{name} differs between the two runs')
    fa, fb = json.loads((a / 'files.json').read_text()), json.loads((b / 'files.json').read_text())
    if fa != fb:
        raise SystemExit('files.json differs between the two runs')
    fa['shots'] = {n[:-4]: hashlib.sha256((a / n).read_bytes()).hexdigest() for n in SHOT_FILES}
    fa['task'] = 'T251'
    return fa


def record_errors(rec, directory=HERE / 'run-r0001'):
    errs = []
    if rec.get('task') != 'T251' or sorted(rec['shots']) != sorted(SHOTS):
        errs.append('task or shots')
    return errs or run_errors(rec, directory)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T251 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T251 listing ok: {len(CITED)} cited instructions')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T251 FAILED:\n  ' + '\n  '.join(errs[:40]))
        print(f'T251 run ok: the block of thirty records is shifted, the oldest dropped; {len(SHOTS)} screens, every cell as the model draws it')
    return 0


if __name__ == '__main__':
    sys.exit(main())
