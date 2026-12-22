#!/usr/bin/env python3
"""T457: four match-area routines (`1B55:4759`, `1998:186C`, `1B55:24C3`, `1B55:500B`): the listing they are run from (with the runtime's nibble split, one-character string and Pos), the rule (`model.py`) and the routine's machine code.

    python3 runs/T457/check.py --check       the listing (digests of the routine, the three runtime routines, every instruction of the four), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the answer, the calls to the stubs, the data segment, the regions, the stack)
    python3 runs/T457/check.py --record      write four-r0002.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't457_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'four-r0002.json'    # r0001 lists the zero padding of the regions as changed bytes (F452)
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '4759'): ('seg_1B55_07.asm', 'd69b98cc03d0c1ace03b68fe0e986d1d0946eed5b964768b431127826e3d6d4d', 22),
    ('1998', '186C'): ('seg_1998_03.asm', '9370291268557d25a62a2b731b01c59081f52b851d3109edc1ed1dd89cadbb87', 17),
    ('1B55', '24C3'): ('seg_1B55_04.asm', '1a6a4f56c0f336540e57d655ecd76c0d9c0569d9ca1bca45f8c1df589b4d86f4', 140),
    ('1B55', '500B'): ('seg_1B55_08.asm', '90073ecb440813f36ab21f0d0956eb71047c990f3120637ab9e6d922ab29801c', 92),
    ('232A', '01E3'): ('seg_232A_01.asm', 'b650b6a98325ca86e54a112d96e25c26f5c0745c8c5622c960cf94665c9d994b', 14),
    ('26C9', '0C6F'): ('seg_26C9_02.asm', 'b3e8697086031abf291296a9ffbe60bbb0f62f1c59b72596b66abf605bbd57b4', 9),
    ('26C9', '0BFE'): ('seg_26C9_02.asm', '999c347b1f0858275eea453fc310aa89bb8f8a79cd61c3809d4c73f56d05473e', 43),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines
    ('seg_1B55_07.asm', '4759', 'enter 2, 0'),
    ('seg_1B55_07.asm', '475D', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4760', 'cwde'),
    ('seg_1B55_07.asm', '4761', 'mov di, ax'),
    ('seg_1B55_07.asm', '4763', 'mov al, byte ptr [di - 0x2922]'),
    ('seg_1B55_07.asm', '4767', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4769', 'mov cx, ax'),
    ('seg_1B55_07.asm', '476B', 'mov al, byte ptr [0xd6dd]'),
    ('seg_1B55_07.asm', '476E', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4770', 'mov dx, ax'),
    ('seg_1B55_07.asm', '4772', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4775', 'cwde'),
    ('seg_1B55_07.asm', '4776', 'mov di, ax'),
    ('seg_1B55_07.asm', '4778', 'mov al, byte ptr [di - 0x2920]'),
    ('seg_1B55_07.asm', '477C', 'xor ah, ah'),
    ('seg_1B55_07.asm', '477E', 'add ax, dx'),
    ('seg_1B55_07.asm', '4780', 'sub ax, cx'),
    ('seg_1B55_07.asm', '4782', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '4785', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '4788', 'leave'),
    ('seg_1B55_07.asm', '4789', 'retf 2'),
    ('seg_1998_03.asm', '186C', 'enter 4, 0'),
    ('seg_1998_03.asm', '1870', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1998_03.asm', '1874', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '1878', 'add di, ax'),
    ('seg_1998_03.asm', '187A', 'mov word ptr [bp - 4], di'),
    ('seg_1998_03.asm', '187D', 'mov word ptr [bp - 2], es'),
    ('seg_1998_03.asm', '1880', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1998_03.asm', '1885', 'jne 0x1889'),
    ('seg_1998_03.asm', '1887', 'jmp 0x1893'),
    ('seg_1998_03.asm', '1889', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '188C', 'inc byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '1890', 'inc word ptr es:[di]'),
    ('seg_1998_03.asm', '1893', 'leave'),
    ('seg_1998_03.asm', '1894', 'retf 2'),
    ('seg_1B55_04.asm', '24C3', 'enter 8, 0'),
    ('seg_1B55_04.asm', '24C7', 'mov dx, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '24CA', 'imul ax, word ptr [bp + 8], 0x3a'),
    ('seg_1B55_04.asm', '24CE', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_04.asm', '24D2', 'add di, ax'),
    ('seg_1B55_04.asm', '24D4', 'add di, dx'),
    ('seg_1B55_04.asm', '24D6', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_04.asm', '24DA', 'push ax'),
    ('seg_1B55_04.asm', '24DB', 'lea di, [bp - 2]'),
    ('seg_1B55_04.asm', '24DE', 'push ss'),
    ('seg_1B55_04.asm', '24DF', 'push di'),
    ('seg_1B55_04.asm', '24E0', 'call far 232A:01E3'),
    ('seg_1B55_04.asm', '24E5', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_04.asm', '24EA', 'jmp 0x24ef'),
    ('seg_1B55_04.asm', '24EC', 'inc word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '24EF', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '24F2', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_1B55_04.asm', '24F6', 'xor ah, ah'),
    ('seg_1B55_04.asm', '24F8', 'cmp ax, word ptr [bp + 8]'),
    ('seg_1B55_04.asm', '24FB', 'jne 0x2503'),
    ('seg_1B55_04.asm', '24FD', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2500', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_04.asm', '2503', 'cmp word ptr [bp - 4], 8'),
    ('seg_1B55_04.asm', '2507', 'jne 0x24ec'),
    ('seg_1B55_04.asm', '2509', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_04.asm', '250E', 'jmp 0x2513'),
    ('seg_1B55_04.asm', '2510', 'inc word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2513', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '2516', 'mov si, ax'),
    ('seg_1B55_04.asm', '2518', 'shl ax, 1'),
    ('seg_1B55_04.asm', '251A', 'add ax, si'),
    ('seg_1B55_04.asm', '251C', 'mov dx, ax'),
    ('seg_1B55_04.asm', '251E', 'imul ax, word ptr [bp + 8], 0xae'),
    ('seg_1B55_04.asm', '2523', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_04.asm', '2527', 'add di, ax'),
    ('seg_1B55_04.asm', '2529', 'add di, dx'),
    ('seg_1B55_04.asm', '252B', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_04.asm', '2530', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2533', 'cmp al, byte ptr [di - 0x235b]'),
    ('seg_1B55_04.asm', '2537', 'jne 0x253f'),
    ('seg_1B55_04.asm', '2539', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '253C', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_04.asm', '253F', 'cmp word ptr [bp - 4], 8'),
    ('seg_1B55_04.asm', '2543', 'jne 0x2510'),
    ('seg_1B55_04.asm', '2545', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '2549', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '254D', 'add di, ax'),
    ('seg_1B55_04.asm', '254F', 'inc byte ptr es:[di - 0xc]'),
    ('seg_1B55_04.asm', '2553', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '2557', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '255B', 'add di, ax'),
    ('seg_1B55_04.asm', '255D', 'inc byte ptr es:[di - 0xc]'),
    ('seg_1B55_04.asm', '2561', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_04.asm', '2564', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2566', 'mov dx, ax'),
    ('seg_1B55_04.asm', '2568', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '256C', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2570', 'add di, ax'),
    ('seg_1B55_04.asm', '2572', 'add word ptr es:[di - 4], dx'),
    ('seg_1B55_04.asm', '2576', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_04.asm', '2579', 'xor ah, ah'),
    ('seg_1B55_04.asm', '257B', 'mov dx, ax'),
    ('seg_1B55_04.asm', '257D', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '2581', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2585', 'add di, ax'),
    ('seg_1B55_04.asm', '2587', 'add word ptr es:[di - 2], dx'),
    ('seg_1B55_04.asm', '258B', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '258E', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2590', 'mov dx, ax'),
    ('seg_1B55_04.asm', '2592', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '2596', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '259A', 'add di, ax'),
    ('seg_1B55_04.asm', '259C', 'add word ptr es:[di - 2], dx'),
    ('seg_1B55_04.asm', '25A0', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '25A3', 'xor ah, ah'),
    ('seg_1B55_04.asm', '25A5', 'mov dx, ax'),
    ('seg_1B55_04.asm', '25A7', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '25AB', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '25AF', 'add di, ax'),
    ('seg_1B55_04.asm', '25B1', 'add word ptr es:[di - 4], dx'),
    ('seg_1B55_04.asm', '25B5', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_04.asm', '25B8', 'cmp al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '25BB', 'jbe 0x25ea'),
    ('seg_1B55_04.asm', '25BD', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '25C1', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '25C5', 'add di, ax'),
    ('seg_1B55_04.asm', '25C7', 'inc byte ptr es:[di - 0xa]'),
    ('seg_1B55_04.asm', '25CB', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '25CF', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '25D3', 'add di, ax'),
    ('seg_1B55_04.asm', '25D5', 'add byte ptr es:[di - 0xb], 2'),
    ('seg_1B55_04.asm', '25DA', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '25DE', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '25E2', 'add di, ax'),
    ('seg_1B55_04.asm', '25E4', 'inc byte ptr es:[di - 5]'),
    ('seg_1B55_04.asm', '25E8', 'jmp 0x2657'),
    ('seg_1B55_04.asm', '25EA', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_04.asm', '25ED', 'cmp al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '25F0', 'jne 0x262c'),
    ('seg_1B55_04.asm', '25F2', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '25F6', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '25FA', 'add di, ax'),
    ('seg_1B55_04.asm', '25FC', 'inc byte ptr es:[di - 8]'),
    ('seg_1B55_04.asm', '2600', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '2604', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2608', 'add di, ax'),
    ('seg_1B55_04.asm', '260A', 'inc byte ptr es:[di - 0xb]'),
    ('seg_1B55_04.asm', '260E', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '2612', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2616', 'add di, ax'),
    ('seg_1B55_04.asm', '2618', 'inc byte ptr es:[di - 7]'),
    ('seg_1B55_04.asm', '261C', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '2620', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2624', 'add di, ax'),
    ('seg_1B55_04.asm', '2626', 'inc byte ptr es:[di - 0xb]'),
    ('seg_1B55_04.asm', '262A', 'jmp 0x2657'),
    ('seg_1B55_04.asm', '262C', 'imul ax, word ptr [bp - 8], 0xc'),
    ('seg_1B55_04.asm', '2630', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2634', 'add di, ax'),
    ('seg_1B55_04.asm', '2636', 'inc byte ptr es:[di - 6]'),
    ('seg_1B55_04.asm', '263A', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '263E', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2642', 'add di, ax'),
    ('seg_1B55_04.asm', '2644', 'inc byte ptr es:[di - 9]'),
    ('seg_1B55_04.asm', '2648', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '264C', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_04.asm', '2650', 'add di, ax'),
    ('seg_1B55_04.asm', '2652', 'add byte ptr es:[di - 0xb], 2'),
    ('seg_1B55_04.asm', '2657', 'leave'),
    ('seg_1B55_04.asm', '2658', 'retf 4'),
    ('seg_1B55_08.asm', '500B', 'enter 0x10c, 0'),
    ('seg_1B55_08.asm', '500F', 'xor ax, ax'),
    ('seg_1B55_08.asm', '5011', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '5014', 'xor ax, ax'),
    ('seg_1B55_08.asm', '5016', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_08.asm', '5019', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_08.asm', '501D', 'push ss'),
    ('seg_1B55_08.asm', '501E', 'push di'),
    ('seg_1B55_08.asm', '501F', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '5022', 'push ax'),
    ('seg_1B55_08.asm', '5023', 'call far 26C9:0C6F'),
    ('seg_1B55_08.asm', '5028', 'mov di, 0xd9a'),
    ('seg_1B55_08.asm', '502B', 'push ds'),
    ('seg_1B55_08.asm', '502C', 'push di'),
    ('seg_1B55_08.asm', '502D', 'call far 26C9:0BFE'),
    ('seg_1B55_08.asm', '5032', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_08.asm', '5035', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_08.asm', '5038', 'mov word ptr [bp - 0xe], ax'),
    ('seg_1B55_08.asm', '503B', 'mov ax, 0xc'),
    ('seg_1B55_08.asm', '503E', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_1B55_08.asm', '5041', 'jbe 0x5046'),
    ('seg_1B55_08.asm', '5043', 'jmp 0x50de'),
    ('seg_1B55_08.asm', '5046', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_08.asm', '5049', 'jmp 0x504e'),
    ('seg_1B55_08.asm', '504B', 'inc word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '504E', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '5051', 'shl ax, 1'),
    ('seg_1B55_08.asm', '5053', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '5056', 'add di, ax'),
    ('seg_1B55_08.asm', '5058', 'push word ptr es:[di - 2]'),
    ('seg_1B55_08.asm', '505C', 'push cs'),
    ('seg_1B55_08.asm', '505D', 'call 0x4f89'),
    ('seg_1B55_08.asm', '5060', 'or al, al'),
    ('seg_1B55_08.asm', '5062', 'jne 0x50d3'),
    ('seg_1B55_08.asm', '5064', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '5067', 'shl ax, 1'),
    ('seg_1B55_08.asm', '5069', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '506C', 'add di, ax'),
    ('seg_1B55_08.asm', '506E', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_08.asm', '5072', 'shl ax, 3'),
    ('seg_1B55_08.asm', '5075', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '5079', 'add di, ax'),
    ('seg_1B55_08.asm', '507B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_08.asm', '507F', 'xor ah, ah'),
    ('seg_1B55_08.asm', '5081', 'imul di, word ptr [bp + 6], 0xe'),
    ('seg_1B55_08.asm', '5085', 'add di, ax'),
    ('seg_1B55_08.asm', '5087', 'mov al, byte ptr [di + 0xda6]'),
    ('seg_1B55_08.asm', '508B', 'xor ah, ah'),
    ('seg_1B55_08.asm', '508D', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_08.asm', '5090', 'cmp word ptr [bp - 0xc], 0'),
    ('seg_1B55_08.asm', '5094', 'jbe 0x50bf'),
    ('seg_1B55_08.asm', '5096', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '5099', 'shl ax, 1'),
    ('seg_1B55_08.asm', '509B', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '509E', 'add di, ax'),
    ('seg_1B55_08.asm', '50A0', 'push word ptr es:[di - 2]'),
    ('seg_1B55_08.asm', '50A4', 'push cs'),
    ('seg_1B55_08.asm', '50A5', 'call 0x4e81'),
    ('seg_1B55_08.asm', '50A8', 'mov dl, al'),
    ('seg_1B55_08.asm', '50AA', 'cmp word ptr [bp - 0xc], 3'),
    ('seg_1B55_08.asm', '50AE', 'mov al, 0'),
    ('seg_1B55_08.asm', '50B0', 'jbe 0x50b3'),
    ('seg_1B55_08.asm', '50B2', 'inc ax'),
    ('seg_1B55_08.asm', '50B3', 'cmp al, dl'),
    ('seg_1B55_08.asm', '50B5', 'je 0x50bf'),
    ('seg_1B55_08.asm', '50B7', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_1B55_08.asm', '50BA', 'shr ax, 1'),
    ('seg_1B55_08.asm', '50BC', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_08.asm', '50BF', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_1B55_08.asm', '50C2', 'cmp ax, word ptr [bp - 8]'),
    ('seg_1B55_08.asm', '50C5', 'jbe 0x50d3'),
    ('seg_1B55_08.asm', '50C7', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '50CA', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '50CD', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_1B55_08.asm', '50D0', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_08.asm', '50D3', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_08.asm', '50D6', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_1B55_08.asm', '50D9', 'je 0x50de'),
    ('seg_1B55_08.asm', '50DB', 'jmp 0x504b'),
    ('seg_1B55_08.asm', '50DE', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '50E1', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '50E4', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '50E7', 'leave'),
    ('seg_1B55_08.asm', '50E8', 'retf 8'),
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, regions, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, regions, script)


def compare(name, args, ds, regions, script, model=MODEL):
    """The problem the rule has on a call, or None: the answer, the calls to the stubs, the data segment, the regions and the stack."""
    want = machine(name, args, ds, regions, script)
    try:
        answer, calls, d2, r2 = model.rule(name, list(args), ds, regions, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['exhausted']:
        return f'{name}{args}: the script was exhausted (a case the checker should not hold)'
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced'] or (answer is not None and want['ax'] != answer):
        return f'{name}{args}: the routine gives {want["ax"]:#x} calls {want["calls"]}, the rule {answer} {calls}; data segment {want["ds"] == d2} regions {[k for k in want["regions"] if want["regions"][k] != r2[k]]} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rules (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

OWN, SIDES, SLOT_WORD, GROUP, ROLES, ROLE_ROW = 0xD6DD, 0xD6DE, 0xD6E0, 0xDCA5, 0xD9A, 0xDA6
PLAYERS_N = 1000                    # the players the regions hold (15 and 8 bytes each)


def make(name, args, put=None, regions=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, tuple(args), bytes(ds), {k: bytes(v) for k, v in (regions or {}).items()}, {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    name = name or rng.choice(['4759', '186C', '24C3', '24C3', '500B', '500B'])
    put = {OWN: rng.choice([0, 1, 2, 7, 255]), **{SIDES + k: rng.randrange(256) for k in range(-130, 130, 1) if rng.random() < 0.02}, **{SLOT_WORD + k: rng.randrange(256) for k in range(-130, 130, 1) if rng.random() < 0.02}}
    regions = {}
    if name == '4759':
        side = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0xFF, 0xFE, rng.randrange(256), 0x100, 0x1FF])
        for k in range(-2, 4):
            put[SIDES + k], put[SLOT_WORD + k] = rng.randrange(256), rng.randrange(256)
        return make(name, [side], put)
    if name == '186C':
        regions['players'] = rng.randbytes(PLAYERS_N * 15 + 15)
        return make(name, [rng.choice([0, 1, 2, 7, 500, PLAYERS_N, rng.randrange(PLAYERS_N)])], put, regions)
    if name == '24C3':
        club, week = rng.choice([1, 2, 3, 5, 8]), rng.choice([1, 2, 5, 20, 22, 33, 43, 58])
        order = [rng.randrange(1, 60) for _ in range(8)]
        order[rng.randrange(8)] = club
        opponent = rng.choice([c for c in order if c != club] or [club])
        for j in range(1, 9):
            put[GROUP + j] = order[j - 1]
        put[GROUP + 9] = rng.choice([club, opponent, 0])        # the bytes next to the table: the search must stop at 8 and start at 1
        put[GROUP] = rng.choice([club, opponent, 0])
        res = bytearray(rng.randbytes(0x2000))
        res[club * 0x3A + week - 0x3B] = rng.choice([0x00, 0x01, 0x10, 0x11, 0x21, 0x12, 0x33, 0x54, 0x45, rng.randrange(256)])
        cal = bytearray(rng.randbytes(0x1000))
        cal[club * 0xAE + week * 3 - 0xB0] = opponent
        regions.update(results=bytes(res), calendar=bytes(cal), table=rng.randbytes(0x100))
        return make(name, [club, week], put, regions)
    # 500B
    n = rng.choice([0, 1, 2, 3, 5, 7, 8])
    for k in range(0x100):
        pass
    text = bytes(rng.randrange(256) for _ in range(n))
    put[ROLES] = n
    for k, ch in enumerate(text):
        put[ROLES + 1 + k] = ch
    role = rng.choice([0, 1, 2, 5, 13, 0x41, rng.randrange(256)] + ([text[rng.randrange(n)]] if n else []))
    for k in range(0, 14 * 16, 1):
        if rng.random() < 0.5:
            put[ROLE_ROW + (role * 14 & 0xFFFF) + k - 14] = rng.randrange(256)
    last = rng.choice([8, 11, 12, 13, 14, 20, 30])
    row = bytearray(0x100)
    for j in range(1, 40):
        row[2 * j - 2:2 * j] = rng.randrange(PLAYERS_N).to_bytes(2, 'little')
    regions.update(row=bytes(row), records=rng.randbytes(PLAYERS_N * 8 + 8))
    script = {'4F89': [rng.choice([0, 0, 0, 1, 0x100, 0xFF]) for _ in range(40)], '4E81': [rng.choice([0, 1, 2, 0x100, 0x101]) for _ in range(40)]}
    return make(name, [0x5A00, 0, last, role], put, regions, script)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('4759(side) is DS:D6E0[side] + DS:D6DD - DS:D6DE[side] as a word: three counts of the side and the match (the allowance read)', *make('4759', [1], {SLOT_WORD + 1: 5, OWN: 3, SIDES + 1: 2}))
named('4759: the difference is a word: below zero it wraps to 0xFFFF', *make('4759', [0], {SLOT_WORD: 0, OWN: 0, SIDES: 1}))
named('186C(player): when DS:D6DD is not 0, the player record\'s byte +4 and word +0 are each raised by one; when it is 0 nothing changes', *make('186C', [3], {OWN: 1}, {'players': bytes(range(255)) * 4}))
named('186C: DS:D6DD = 0 leaves the record alone', *make('186C', [3], {OWN: 0}, {'players': bytes(range(255)) * 4}))
named('24C3(week, club): a home win: played +0 of both rows, points +1 += 2 for the home row, home wins +2, away losses +7, the goals for/against words at +8/+10 of both', *make('24C3', [2, 5], {GROUP + 1: 9, GROUP + 2: 2, GROUP + 3: 7}, {'results': bytes([0] * 117 + [0x21] + [0] * 100), 'calendar': bytes([0] * 400 + [7] * 3 + [0] * 400)}))
named('500B(role, last, row): the best available player of the role by the rating of his class, halved when the role character\'s position and the player\'s kind (4E81) disagree', *make('500B', [0x5A00, 0, 14, 1], {ROLES: 3, ROLES + 1: 7, ROLES + 2: 1, ROLES + 3: 9}, {'row': (bytes([0, 0] * 11) + bytes([5, 0, 6, 0, 7, 0, 8, 0])), 'records': bytes(range(64))}, {'4F89': [0] * 10, '4E81': [1] * 10}))


def boundary_cases():
    cases = []
    rng = random.Random(55)
    cases += [random_case(rng) for _ in range(600)]
    for side in range(-3, 4):
        cases.append(make('4759', [side & 0xFF], {SLOT_WORD + side: 9, OWN: 1, SIDES + side: 2}))
    for result in range(256):
        order = {GROUP + j: j + 1 for j in range(1, 9)}
        res = bytearray(0x2000)
        res[2 * 0x3A + 5 - 0x3B] = result
        cal = bytearray(0x1000)
        cal[2 * 0xAE + 15 - 0xB0] = 5
        cases.append(make('24C3', [2, 5], {**{GROUP + j: j for j in range(1, 9)}}, {'results': bytes(res), 'calendar': bytes(cal), 'table': bytes(range(256))}))
    for last in range(0, 22):
        for role in (0, 1, 7):
            row = bytearray(0x100)
            for j in range(1, 30):
                row[2 * j - 2:2 * j] = (j * 7).to_bytes(2, 'little')
            cases.append(make('500B', [0x5A00, 0, last, role], {ROLES: 2, ROLES + 1: role, ROLES + 2: 3, **{ROLE_ROW + role * 14 + k: (k * 5) & 0xFF for k in range(14)}},
                              {'row': bytes(row), 'records': bytes((k * 3) & 0xFF for k in range(PLAYERS_N * 8))}, {'4F89': [0] * 30, '4E81': [0, 1] * 15}))
    for position in (0, 2, 3, 4, 5):                     # the role character's place in the string (Pos 1 ... 6) against the kinds 4E81 answers
        for answers in ([0, 0, 0, 0], [1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3], [0xFF, 0xFF, 0xFF, 0xFF], [1, 0, 1, 0], [0, 1, 0, 1], [1, 0, 0, 1], [0, 0, 1, 1], [1, 1, 0, 0]):
            text = [0x31, 0x32, 0x33, 0x34, 0x35, 0x36]
            row = bytearray(0x100)
            for j in range(1, 6):
                row[2 * j - 2:2 * j] = (j + 3).to_bytes(2, 'little')
            put = {ROLES: 6, **{ROLES + 1 + k: ch for k, ch in enumerate(text)}, **{ROLE_ROW + 0x32 * 14 + k: 40 + 8 * k for k in range(14)}}
            cases.append(make('500B', [0x5A00, 0, 16, text[position]], {**put, **{ROLE_ROW + text[position] * 14 + k: 40 + 8 * k for k in range(14)}},
                              {'row': bytes(row), 'records': bytes((k * 3) % 7 for k in range(PLAYERS_N * 8))}, {'4F89': [0] * 30, '4E81': answers * 8}))
    for answers in ([0, 1, 0, 1], [1, 0, 1, 0], [1, 1, 1, 1], [0, 0, 0, 0]):          # a role character that occurs twice: Pos is the first place, 1 (not above 3) here, 6 for the last
        text = [0x31, 0x32, 0x33, 0x34, 0x35, 0x31]
        row = bytearray(0x100)
        for j in range(1, 6):
            row[2 * j - 2:2 * j] = (j + 3).to_bytes(2, 'little')
        put = {ROLES: 6, **{ROLES + 1 + k: ch for k, ch in enumerate(text)}, **{ROLE_ROW + 0x31 * 14 + k: 40 + 8 * k for k in range(14)}}
        cases.append(make('500B', [0x5A00, 0, 16, 0x31], put, {'row': bytes(row), 'records': bytes((k * 3) % 7 for k in range(PLAYERS_N * 8))}, {'4F89': [0] * 30, '4E81': answers * 8}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, *c in (NAMED if named_ is None else named_):
        p = compare(*c, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, name, args, ds, regions, script in NAMED:
        want = machine(name, args, ds, regions, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'answer': want['ax'], 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']),
                    'regions_changed': {k: c for k, v in want['regions'].items() if (c := changed(regions.get(k, b'').ljust(len(v), b'\0'), v))}, 'balanced': want['balanced']})
    return {'task': 'T457', 'what': 'the answers, the calls to the stubs and the bytes written by 1B55:4759, 1998:186C, 1B55:24C3 and 1B55:500B run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["answer"]} {old["data_changed"]}, the routine gives {new["answer"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:600])
    if problems:
        return 1
    print(f'T457 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
