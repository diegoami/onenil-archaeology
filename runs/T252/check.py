#!/usr/bin/env python3
"""T252: what writes SAVE1.1-0 after the new season's screens: the `Auto save game` setting queues the save key after a week advance (F248; 0006:1D17-1D38, 232A:0783, 24BC:0C81 and 0C17, 1B55:0DE2).

    python3 runs/T252/check.py --check        the listing (committed); the record of the runs (digests and counts) against the model
    python3 runs/T252/check.py --record DIR...   write autosave-r0001.json from the runs' files.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions of the main menu's Return on row 1 (`0006:1CF5-1D38`), the commands of the key (`1C8F-1CAA`), the key queue (`232A:0783`,
`24BC:0C81`, `24BC:0C17`, the move `24BC:01C2`), the save (`1B55:0DE2`) and the week advance's entry (`01EF:4D08`).
2. The model: `play_next_game(rec)` (does the week advance, and what the menu queues after it), `queue_push`, `queue_read`, `command(key)`.
3. The runs (runs/T252/run.py: T246's route on the shipped save with the week byte 0x39 and the `Auto save game` byte set to 1 or 0, twice each, the files of the game directory read at every
step): the file `SAVE1.1-0` is the new season's game after the advance when the setting is 1, and is not written until the viewer's own save when it is 0.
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
    """A task's checker, loaded once per process (a test run that loads it for its own tests shares it)."""
    key = f't{task}_check'
    if path is None and key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if path is None:
        sys.modules[key] = mod
    return mod


T244 = _load(244)
LISTING = T244.T216.T189.listing
DS = T244.DS
RECORD = HERE / 'autosave-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_0006_03.asm', '1B52', 'enter 0x106, 0'),
    ('seg_0006_03.asm', '1B56', 'les di, ptr [0xd7d2]'),
    ('seg_0006_03.asm', '1B5A', 'mov word ptr [bp - 6], di'),
    ('seg_0006_03.asm', '1B5D', 'mov word ptr [bp - 4], es'),
    ('seg_0006_03.asm', '1C8F', 'cmp byte ptr [0xde88], 0xd2'),
    ('seg_0006_03.asm', '1C94', 'jne 0x1c9e'),
    ('seg_0006_03.asm', '1C96', 'call far 1B55:0E40'),
    ('seg_0006_03.asm', '1C9B', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1C9E', 'cmp byte ptr [0xde88], 0xcf'),
    ('seg_0006_03.asm', '1CA3', 'jne 0x1cad'),
    ('seg_0006_03.asm', '1CA5', 'call far 1B55:0DE2'),
    ('seg_0006_03.asm', '1CAA', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1CF5', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_03.asm', '1CFA', 'je 0x1cff'),
    ('seg_0006_03.asm', '1CFC', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1CFF', 'mov al, byte ptr [0xe0]'),
    ('seg_0006_03.asm', '1D02', 'cmp al, 1'),
    ('seg_0006_03.asm', '1D04', 'jne 0x1d3b'),
    ('seg_0006_03.asm', '1D06', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1D09', 'cmp byte ptr es:[di + 3], 1'),
    ('seg_0006_03.asm', '1D0E', 'je 0x1d17'),
    ('seg_0006_03.asm', '1D10', 'cmp byte ptr es:[di + 4], 2'),
    ('seg_0006_03.asm', '1D15', 'jne 0x1d31'),
    ('seg_0006_03.asm', '1D17', 'call far 01EF:4D08'),
    ('seg_0006_03.asm', '1D1C', 'les di, ptr [0xd7d2]'),
    ('seg_0006_03.asm', '1D20', 'cmp byte ptr es:[di + 0xf4], 0'),
    ('seg_0006_03.asm', '1D26', 'je 0x1d2f'),
    ('seg_0006_03.asm', '1D28', 'push -0x31'),
    ('seg_0006_03.asm', '1D2A', 'call far 232A:0783'),
    ('seg_0006_03.asm', '1D2F', 'jmp 0x1d38'),
    ('seg_0006_03.asm', '1D31', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1D34', 'inc byte ptr es:[di + 4]'),
    ('seg_0006_03.asm', '1D38', 'jmp 0x1e7d'),
    ('seg_232A_01.asm', '0783', 'push bp'),
    ('seg_232A_01.asm', '0784', 'mov bp, sp'),
    ('seg_232A_01.asm', '0786', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_01.asm', '0789', 'xor ah, ah'),
    ('seg_232A_01.asm', '078B', 'push ax'),
    ('seg_232A_01.asm', '078C', 'call far 24BC:0C81'),
    ('seg_232A_01.asm', '0791', 'leave'),
    ('seg_232A_01.asm', '0792', 'retf 2'),
    ('seg_24BC_02.asm', '0C17', 'push bp'),
    ('seg_24BC_02.asm', '0C18', 'mov bp, sp'),
    ('seg_24BC_02.asm', '0C1A', 'cmp word ptr [0xde8e], 0'),
    ('seg_24BC_02.asm', '0C1F', 'jbe 0xc3d'),
    ('seg_24BC_02.asm', '0C21', 'mov ax, word ptr [0xde90]'),
    ('seg_24BC_02.asm', '0C24', 'mov word ptr [0xde88], ax'),
    ('seg_24BC_02.asm', '0C27', 'mov di, 0xde92'),
    ('seg_24BC_02.asm', '0C2A', 'push ds'),
    ('seg_24BC_02.asm', '0C2B', 'push di'),
    ('seg_24BC_02.asm', '0C2C', 'mov di, 0xde90'),
    ('seg_24BC_02.asm', '0C2F', 'push ds'),
    ('seg_24BC_02.asm', '0C30', 'push di'),
    ('seg_24BC_02.asm', '0C31', 'push 0x12'),
    ('seg_24BC_02.asm', '0C33', 'push cs'),
    ('seg_24BC_02.asm', '0C34', 'call 0x1c2'),
    ('seg_24BC_02.asm', '0C37', 'dec word ptr [0xde8e]'),
    ('seg_24BC_02.asm', '0C3B', 'jmp 0xc50'),
    ('seg_24BC_02.asm', '0C3D', 'push cs'),
    ('seg_24BC_02.asm', '0C3E', 'call 0xc58'),
    ('seg_24BC_02.asm', '0C41', 'or al, al'),
    ('seg_24BC_02.asm', '0C43', 'je 0xc3d'),
    ('seg_24BC_02.asm', '0C45', 'mov ax, word ptr [0xde8c]'),
    ('seg_24BC_02.asm', '0C48', 'mov word ptr [0xde88], ax'),
    ('seg_24BC_02.asm', '0C4B', 'xor ax, ax'),
    ('seg_24BC_02.asm', '0C4D', 'mov word ptr [0xde8c], ax'),
    ('seg_24BC_02.asm', '0C50', 'mov ax, word ptr [0xde88]'),
    ('seg_24BC_02.asm', '0C53', 'mov word ptr [0xde8a], ax'),
    ('seg_24BC_02.asm', '0C56', 'leave'),
    ('seg_24BC_02.asm', '0C57', 'retf'),
    ('seg_24BC_02.asm', '0C81', 'push bp'),
    ('seg_24BC_02.asm', '0C82', 'mov bp, sp'),
    ('seg_24BC_02.asm', '0C84', 'cmp word ptr [0xde8e], 0xa'),
    ('seg_24BC_02.asm', '0C89', 'jae 0xc9c'),
    ('seg_24BC_02.asm', '0C8B', 'inc word ptr [0xde8e]'),
    ('seg_24BC_02.asm', '0C8F', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '0C92', 'mov di, word ptr [0xde8e]'),
    ('seg_24BC_02.asm', '0C96', 'shl di, 1'),
    ('seg_24BC_02.asm', '0C98', 'mov word ptr [di - 0x2172], ax'),
    ('seg_24BC_02.asm', '0C9C', 'leave'),
    ('seg_24BC_02.asm', '0C9D', 'retf 2'),
    ('seg_1B55_02.asm', '0DE2', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0DE6', 'push 0'),
    ('seg_1B55_02.asm', '0DE8', 'push 0'),
    ('seg_1B55_02.asm', '0DEA', 'push cs'),
    ('seg_1B55_02.asm', '0DEB', 'call 0xc3a'),
    ('seg_1B55_02.asm', '0DEE', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0DF1', 'cmp byte ptr [bp - 1], 0'),
    ('seg_1B55_02.asm', '0DF5', 'jne 0xe02'),
    ('seg_1B55_02.asm', '0DF7', 'push 0'),
    ('seg_1B55_02.asm', '0DF9', 'call far 232A:1194'),
    ('seg_1B55_02.asm', '0DFE', 'or al, al'),
    ('seg_1B55_02.asm', '0E00', 'jne 0xde6'),
    ('seg_1B55_02.asm', '0E02', 'leave'),
    ('seg_1B55_02.asm', '0E03', 'retf'),
    ('seg_01EF_07.asm', '4D08', 'enter 8, 0'),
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
]

HUMANS_AT, MANAGER_AT, AUTO_AT = 3, 4, 0xF4        # 1D06-1D15 (es:[di + 3], es:[di + 4]) and 1D20 (es:[di + 0xf4]) of the week-state record [DS:D7D2]
ROW_PLAY, KEY_RETURN, KEY_SAVE, KEY_QUIT = 1, 2, 0xCF, 0xD2     # [DS:00E0] = 1 is PLAY NEXT GAME (F167); 1CFA (cmp [0xde88], 2), 1D28 (push -0x31), 1C9E and 1C8F
QUEUE_MAX = 10                                      # 0C84 (cmp word ptr [0xde8e], 0xa)
RECORD_MIN = AUTO_AT + 1


def listing_errors():
    errs, cache = [], {}
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    if DS.get(0xE0) != ROW_PLAY:
        errs.append('DS:00E0')
    return errs


def play_next_game(rec):
    """Return on the main menu's row 1 (0006:1CF5-1D38): with one human manager, or with the second manager's turn (1D06-1D15), the week advances (`01EF:4D08`, 1D17) and
    then, when the setting `Auto save game` (+0xF4) is not 0 (1D20-1D26), the key 0xCF is queued (`232A:0783`, 1D28-1D2A); otherwise the turn passes to the next manager (+4 plus 1, 1D31-1D34)."""
    assert len(rec) >= RECORD_MIN
    if rec[HUMANS_AT] == 1 or rec[MANAGER_AT] == 2:
        return {'advance': True, 'manager': rec[MANAGER_AT], 'queue': queue_push([], KEY_SAVE) if rec[AUTO_AT] else []}
    return {'advance': False, 'manager': (rec[MANAGER_AT] + 1) & 0xFF, 'queue': []}


def queue_push(queue, key):
    """24BC:0C81: a key joins the end of the queue (DS:DE90 ...) unless it holds ten."""
    return list(queue) + [key] if len(queue) < QUEUE_MAX else list(queue)


def queue_read(queue):
    """24BC:0C17 (0C1A-0C3B): the first queued key is taken and the others move up (`24BC:01C2` over 0x12 bytes); with an empty queue the key is the keyboard's (None)."""
    return (queue[0], list(queue[1:])) if queue else (None, [])


def command(key):
    """0006:1C8F-1CAA: the main menu's commands of a key."""
    return {KEY_QUIT: 'quit', KEY_SAVE: 'save'}.get(key)


def next_command(rec):
    """What the main menu does next after Return on PLAY NEXT GAME: the queued key is read before any keyboard key, and the key 0xCF is the save (1B55:0DE2)."""
    state = play_next_game(rec)
    key, _rest = queue_read(state['queue'])
    return None if key is None else command(key)


def saves_after_the_advance(rec):
    return next_command(rec) == 'save'
