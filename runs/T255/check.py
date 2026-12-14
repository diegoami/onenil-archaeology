#!/usr/bin/env python3
"""T255: the 12 bytes by which the autosave's file and the viewer's later save differ (review #559, F248 limit) are the Players screen's reorder of the first eleven and its recount (F169, F170), seen key by key.

    python3 runs/T255/check.py --check             the listing; the record of two runs (the human club's record after each key) against the model
    python3 runs/T255/check.py --record DIR DIR2   write club-r0001.json from the two runs (append-only: refuses to overwrite)

1. The listing (committed under static/): the main menu's space (`0006:1C61-1C8C`: the key becomes row 3 and Return), row 3 (`1D4E-1D6B`: `0AB9:CBF0`), the Players screen's entry (`CBF0-CC39`:
`1B55:7777` when `DS:0D91` is 0) and exit (`D128-D1AE`: the recount of `+0x32`), and the reorder `1B55:7777-7823`.
2. The model: `recount` (the number of non-zero words of the club's list and of the manager's own list), `reordered` (the first eleven keep their ids and the holes go last, the rest is not touched).
3. The runs (runs/T255/probe.py): the human club's 20 squad words and `+0x32` read from the emulator's memory after each key, with markers of the screen; the transitions are the model's.
Records hold decoded numbers (the ids and the count) and markers (rule 13, 14).
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    """A task's checker, loaded once per process (a test run that loads it for its own tests shares it)."""
    key = f't{task}_check'
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules[key] = mod
    return mod


T189 = _load(189)
LISTING = T189.listing
T254 = _load(254)
RECORD = HERE / 'club-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_0006_03.asm', '1C61', 'cmp byte ptr [0xde88], 0x20'),
    ('seg_0006_03.asm', '1C66', 'jne 0x1c72'),
    ('seg_0006_03.asm', '1C68', 'mov byte ptr [0xe0], 3'),
    ('seg_0006_03.asm', '1C6D', 'mov byte ptr [0xde88], 2'),
    ('seg_0006_03.asm', '1C72', 'cmp byte ptr [0xe0], 2'),
    ('seg_0006_03.asm', '1C77', 'jne 0x1c8f'),
    ('seg_0006_03.asm', '1C79', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1C7C', 'cmp byte ptr es:[di + 4], 2'),
    ('seg_0006_03.asm', '1C81', 'je 0x1c8f'),
    ('seg_0006_03.asm', '1C83', 'mov al, byte ptr [0xde88]'),
    ('seg_0006_03.asm', '1C86', 'push ax'),
    ('seg_0006_03.asm', '1C87', 'call far 232A:0783'),
    ('seg_0006_03.asm', '1C8C', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1D4E', 'cmp al, 3'),
    ('seg_0006_03.asm', '1D50', 'jne 0x1d6e'),
    ('seg_0006_03.asm', '1D52', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1D55', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_03.asm', '1D59', 'xor ah, ah'),
    ('seg_0006_03.asm', '1D5B', 'mov di, ax'),
    ('seg_0006_03.asm', '1D5D', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_0006_03.asm', '1D62', 'je 0x1d6b'),
    ('seg_0006_03.asm', '1D64', 'push 1'),
    ('seg_0006_03.asm', '1D66', 'call far 0AB9:CBF0'),
    ('seg_0006_03.asm', '1D6B', 'jmp 0x1e7d'),
    ('seg_0AB9_19.asm', 'CBF0', 'enter 0x18, 0'),
    ('seg_0AB9_19.asm', 'CBF4', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_19.asm', 'CBF8', 'mov word ptr [bp - 0x14], di'),
    ('seg_0AB9_19.asm', 'CBFB', 'mov word ptr [bp - 0x12], es'),
    ('seg_0AB9_19.asm', 'CBFE', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_19.asm', 'CC03', 'jne 0xcc39'),
    ('seg_0AB9_19.asm', 'CC05', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_19.asm', 'CC09', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CC0B', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'CC0D', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_19.asm', 'CC11', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CC13', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_19.asm', 'CC16', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_19.asm', 'CC1A', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CC1C', 'add di, 0xffc2'),
    ('seg_0AB9_19.asm', 'CC20', 'push es'),
    ('seg_0AB9_19.asm', 'CC21', 'push di'),
    ('seg_0AB9_19.asm', 'CC22', 'les di, ptr [bp - 0x14]'),
    ('seg_0AB9_19.asm', 'CC25', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_19.asm', 'CC29', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CC2B', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'CC2D', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_19.asm', 'CC31', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CC33', 'push ax'),
    ('seg_0AB9_19.asm', 'CC34', 'call far 1B55:7777'),
    ('seg_0AB9_19.asm', 'CC39', 'mov byte ptr [bp - 0xa], 0'),
    ('seg_0AB9_19.asm', 'D128', 'les di, ptr [bp - 0x14]'),
    ('seg_0AB9_19.asm', 'D12B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_19.asm', 'D12F', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'D131', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'D133', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_19.asm', 'D137', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'D139', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_19.asm', 'D13C', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_19.asm', 'D140', 'add di, ax'),
    ('seg_0AB9_19.asm', 'D142', 'add di, 0xffc2'),
    ('seg_0AB9_19.asm', 'D146', 'mov word ptr [bp - 0x18], di'),
    ('seg_0AB9_19.asm', 'D149', 'mov word ptr [bp - 0x16], es'),
    ('seg_0AB9_19.asm', 'D14C', 'mov byte ptr es:[di + 0x32], 0'),
    ('seg_0AB9_19.asm', 'D151', 'mov word ptr [bp - 0xe], 1'),
    ('seg_0AB9_19.asm', 'D156', 'jmp 0xd15b'),
    ('seg_0AB9_19.asm', 'D158', 'inc word ptr [bp - 0xe]'),
    ('seg_0AB9_19.asm', 'D15B', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_19.asm', 'D15E', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'D160', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_19.asm', 'D163', 'add di, ax'),
    ('seg_0AB9_19.asm', 'D165', 'cmp word ptr es:[di - 2], 0'),
    ('seg_0AB9_19.asm', 'D16A', 'je 0xd173'),
    ('seg_0AB9_19.asm', 'D16C', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_19.asm', 'D16F', 'inc byte ptr es:[di + 0x32]'),
    ('seg_0AB9_19.asm', 'D173', 'cmp word ptr [bp - 0xe], 0x14'),
    ('seg_0AB9_19.asm', 'D177', 'jne 0xd158'),
    ('seg_0AB9_19.asm', 'D179', 'mov word ptr [bp - 0xe], 1'),
    ('seg_0AB9_19.asm', 'D17E', 'jmp 0xd183'),
    ('seg_0AB9_19.asm', 'D180', 'inc word ptr [bp - 0xe]'),
    ('seg_0AB9_19.asm', 'D183', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_19.asm', 'D186', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'D188', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'D18A', 'les di, ptr [bp - 0x14]'),
    ('seg_0AB9_19.asm', 'D18D', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_19.asm', 'D191', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'D193', 'imul ax, ax, 0x28'),
    ('seg_0AB9_19.asm', 'D196', 'add di, ax'),
    ('seg_0AB9_19.asm', 'D198', 'add di, dx'),
    ('seg_0AB9_19.asm', 'D19A', 'cmp word ptr es:[di + 0x2e], 0'),
    ('seg_0AB9_19.asm', 'D19F', 'je 0xd1a8'),
    ('seg_0AB9_19.asm', 'D1A1', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_19.asm', 'D1A4', 'inc byte ptr es:[di + 0x32]'),
    ('seg_0AB9_19.asm', 'D1A8', 'cmp word ptr [bp - 0xe], 0x14'),
    ('seg_0AB9_19.asm', 'D1AC', 'jne 0xd180'),
    ('seg_0AB9_19.asm', 'D1AE', 'les di, ptr [bp - 0x14]'),
    ('seg_1B55_11.asm', '7777', 'enter 0x12, 0'),
    ('seg_1B55_11.asm', '777B', 'mov word ptr [bp - 0xe], 1'),
    ('seg_1B55_11.asm', '7780', 'jmp 0x7785'),
    ('seg_1B55_11.asm', '7782', 'inc word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '7785', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '7788', 'shl ax, 1'),
    ('seg_1B55_11.asm', '778A', 'les di, ptr [bp + 8]'),
    ('seg_1B55_11.asm', '778D', 'add di, ax'),
    ('seg_1B55_11.asm', '778F', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_11.asm', '7793', 'shl ax, 3'),
    ('seg_1B55_11.asm', '7796', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_11.asm', '779A', 'add di, ax'),
    ('seg_1B55_11.asm', '779C', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_11.asm', '779F', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_11.asm', '77A2', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_11.asm', '77A6', 'mov di, word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '77A9', 'mov byte ptr [bp + di - 0xd], al'),
    ('seg_1B55_11.asm', '77AC', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '77AF', 'shl ax, 1'),
    ('seg_1B55_11.asm', '77B1', 'les di, ptr [bp + 8]'),
    ('seg_1B55_11.asm', '77B4', 'add di, ax'),
    ('seg_1B55_11.asm', '77B6', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_11.asm', '77BB', 'jne 0x77c5'),
    ('seg_1B55_11.asm', '77BD', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_11.asm', '77C0', 'mov byte ptr es:[di + 6], 0xe'),
    ('seg_1B55_11.asm', '77C5', 'cmp word ptr [bp - 0xe], 0xb'),
    ('seg_1B55_11.asm', '77C9', 'jne 0x7782'),
    ('seg_1B55_11.asm', '77CB', 'push word ptr [bp + 6]'),
    ('seg_1B55_11.asm', '77CE', 'push cs'),
    ('seg_1B55_11.asm', '77CF', 'call 0xe7a'),
    ('seg_1B55_11.asm', '77D2', 'or al, al'),
    ('seg_1B55_11.asm', '77D4', 'je 0x77e0'),
    ('seg_1B55_11.asm', '77D6', 'push 1'),
    ('seg_1B55_11.asm', '77D8', 'push 0xb'),
    ('seg_1B55_11.asm', '77DA', 'push bp'),
    ('seg_1B55_11.asm', '77DB', 'call 0x7688'),
    ('seg_1B55_11.asm', '77DE', 'jmp 0x77e8'),
    ('seg_1B55_11.asm', '77E0', 'push 1'),
    ('seg_1B55_11.asm', '77E2', 'push 0xb'),
    ('seg_1B55_11.asm', '77E4', 'push bp'),
    ('seg_1B55_11.asm', '77E5', 'call 0x7541'),
    ('seg_1B55_11.asm', '77E8', 'mov word ptr [bp - 0xe], 1'),
    ('seg_1B55_11.asm', '77ED', 'jmp 0x77f2'),
    ('seg_1B55_11.asm', '77EF', 'inc word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '77F2', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '77F5', 'shl ax, 1'),
    ('seg_1B55_11.asm', '77F7', 'les di, ptr [bp + 8]'),
    ('seg_1B55_11.asm', '77FA', 'add di, ax'),
    ('seg_1B55_11.asm', '77FC', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_11.asm', '7800', 'shl ax, 3'),
    ('seg_1B55_11.asm', '7803', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_11.asm', '7807', 'add di, ax'),
    ('seg_1B55_11.asm', '7809', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_11.asm', '780C', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_11.asm', '780F', 'mov di, word ptr [bp - 0xe]'),
    ('seg_1B55_11.asm', '7812', 'mov al, byte ptr [bp + di - 0xd]'),
    ('seg_1B55_11.asm', '7815', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_11.asm', '7818', 'mov byte ptr es:[di + 6], al'),
    ('seg_1B55_11.asm', '781C', 'cmp word ptr [bp - 0xe], 0xb'),
    ('seg_1B55_11.asm', '7820', 'jne 0x77ef'),
    ('seg_1B55_11.asm', '7822', 'leave'),
    ('seg_1B55_11.asm', '7823', 'retf 6'),
]

SLOTS, STARTERS = 20, 11
SPACE_ROW, PLAYERS_ROW = 3, 3                      # 1C68: mov byte ptr [0xe0], 3 (the space key selects row 3: Players); 1D4E-1D66: row 3 calls 0AB9:CBF0
OWN_RECORD_OFFSET = (T254.OWN_CLUB - 1) * T254.RECORD_SIZE
SIZE_AT = 0x32                                     # D14C: mov byte ptr es:[di + 0x32], 0 (the squad size), then D16F: inc once per non-zero word
LEAVER_SLOT = 2                                    # the word index of the hole in the crafted game: the retired player's slot (F169: player 2592)


def listing_errors():
    errs, cache = [], {}
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def recount(words, own=()):
    """0AB9:D14C-D1A4: `+0x32` is zeroed and then incremented once for each non-zero word of the club's twenty (D158-D177) and of the manager's own twenty (D180-D1AC)."""
    return sum(1 for w in words if w) + sum(1 for w in own if w)


def reordered(before, after):
    """1B55:7777 (F169, F170): the first eleven words keep their ids and the holes go to the end of the eleven; the nine others are not touched."""
    present = [w for w in after[:STARTERS] if w]
    return (len(before) == len(after) == SLOTS and sorted(before[:STARTERS]) == sorted(after[:STARTERS]) and after[:STARTERS] == present + [0] * (STARTERS - len(present))
            and after[STARTERS:] == before[STARTERS:])


def record_bytes(words, size):
    """The club's record as the (offset, value) pairs the checks compare: the twenty words (little-endian) at +0 and the size at +0x32."""
    out = {}
    for k, w in enumerate(words):
        out[2 * k], out[2 * k + 1] = w & 255, w >> 8
    out[SIZE_AT] = size
    return out


def byte_changes(words_a, size_a, words_b, size_b):
    a, b = record_bytes(words_a, size_a), record_bytes(words_b, size_b)
    return [(o, a[o], b[o]) for o in sorted(a) if a[o] != b[o]]


def run_errors(name, run):
    errs = []
    tags = list(run)
    steps = [run[t] for t in tags]
    if len(steps) < 15:
        return [f'{name}: the steps']
    first = steps[0]
    initial = first['words']
    if first['size'] != recount(initial) or initial[LEAVER_SLOT] == 0:
        errs.append(f'{name}: the first state is not a squad with a full list and its count')
    hole = next((i for i, s in enumerate(steps) if s['words'][LEAVER_SLOT] == 0), None)
    if hole is None or hole == 0:
        return errs + [f'{name}: no slot is emptied']
    if any(s['words'] != initial or s['size'] != first['size'] for s in steps[:hole]):
        errs.append(f'{name}: the squad changes before the slot is emptied')
    h = steps[hole]
    if h['words'] != initial[:LEAVER_SLOT] + [0] + initial[LEAVER_SLOT + 1:] or h['size'] != first['size'] or recount(h['words']) != h['size'] - 1:
        errs.append(f'{name}: the emptied slot (the count is stale by one)')
    if not (h['main_menu'] and steps[hole - 1]['player_details'] and steps[hole - 1]['press_key']):
        errs.append(f'{name}: the slot is emptied when the notice of the leaving player is dismissed')
    reorder = hole + 1
    r = steps[reorder]
    if not (r['players_screen'] and r['words'] != h['words'] and reordered(h['words'], r['words']) and r['size'] == h['size']):
        errs.append(f'{name}: the reorder of the first eleven at the Players screen')
    change = next((i for i, s in enumerate(steps) if s['size'] != first['size']), None)
    if change is None:
        return errs + [f'{name}: the count never changes']
    c = steps[change]
    if not (c['main_menu'] and steps[change - 1]['players_screen'] and c['size'] == recount(c['words']) == first['size'] - 1 and c['words'] == steps[change - 1]['words']):
        errs.append(f'{name}: the recount when the Players screen is left')
    if any(s['words'] != c['words'] or s['size'] != c['size'] for s in steps[change:]) or change <= reorder:
        errs.append(f'{name}: the squad changes after the recount')
    if byte_changes(h['words'], h['size'], c['words'], c['size']) != [(o - OWN_RECORD_OFFSET, a, b) for o, a, b in T254.CHANGED]:
        errs.append(f'{name}: the changed bytes are not those of the autosave and the viewer (T254)')
    return errs


def record_errors(rec):
    if rec.get('task') != 'T255' or sorted(rec['runs']) != ['run1', 'run2']:
        return ['task or runs']
    errs = []
    for name in ('run1', 'run2'):
        errs += run_errors(name, rec['runs'][name])
    if rec['runs']['run1'] != rec['runs']['run2']:
        errs.append('the two runs differ')
    return errs


def make_record(run1, run2):
    return {'task': 'T255', 'runs': {name: json.loads((Path(d) / 'club.json').read_text()) for name, d in (('run1', run1), ('run2', run2))}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T255 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T255 listing ok: {len(CITED)} cited instructions')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if not RECORD.exists():
        raise SystemExit(f'T255 FAILED: {RECORD.name} is missing')
    errs = record_errors(json.loads(RECORD.read_text()))
    if errs:
        raise SystemExit('T255 FAILED:\n  ' + '\n  '.join(errs[:40]))
    print('T255 run ok: the slot is emptied, the first eleven are reordered at the Players screen and the count is redone when it is left; two runs')
    return 0


if __name__ == '__main__':
    sys.exit(main())
