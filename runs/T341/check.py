#!/usr/bin/env python3
"""T341: the match engine's substitution-swap check `0AB9:C866`: the listing it is run from (with the runtime's routines), the rule the finding states (`model.py`) and the routine's machine code.

    python3 runs/T341/check.py --check       the listing (digests of the routine and of the runtime's `04C0`, `04FA`, `0259`, `0203`, `0BD2`, every instruction of `C866`), the rule against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the calls to the stubs, the data segment, the list, the parent's frame, the stack)
    python3 runs/T341/check.py --record      write swap-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't341_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'swap-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'C866'): ('seg_0AB9_19.asm', '67ea3da39b13bdd6edb4cc0c497f7e8438b901f43d246bd53ec3bcaf8cb6ee14', 323),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),
    ('24BC', '0259'): ('seg_24BC_01.asm', '57e56f99b324b49d1fad4c9b157110e7b6013c4e623eee45007419e9df894fa3', 13),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_19.asm', 'C866', 'enter 0x108, 0'),
    ('seg_0AB9_19.asm', 'C86A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C86D', 'cmp byte ptr ss:[di - 0xa], 0'),
    ('seg_0AB9_19.asm', 'C872', 'je 0xc877'),
    ('seg_0AB9_19.asm', 'C874', 'jmp 0xc8fc'),
    ('seg_0AB9_19.asm', 'C877', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'C87A', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C87C', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'C87E', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'C882', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C884', 'cmp word ptr es:[di - 2], 0'),
    ('seg_0AB9_19.asm', 'C889', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C88B', 'jne 0xc88e'),
    ('seg_0AB9_19.asm', 'C88D', 'inc ax'),
    ('seg_0AB9_19.asm', 'C88E', 'push ax'),
    ('seg_0AB9_19.asm', 'C88F', 'mov di, 0xc7cb'),
    ('seg_0AB9_19.asm', 'C892', 'push cs'),
    ('seg_0AB9_19.asm', 'C893', 'push di'),
    ('seg_0AB9_19.asm', 'C894', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'C899', 'or al, al'),
    ('seg_0AB9_19.asm', 'C89B', 'jne 0xc8e7'),
    ('seg_0AB9_19.asm', 'C89D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C8A0', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'C8A4', 'cwde'),
    ('seg_0AB9_19.asm', 'C8A5', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'C8A7', 'cmp byte ptr [di - 0x2920], 0'),
    ('seg_0AB9_19.asm', 'C8AC', 'jne 0xc8d2'),
    ('seg_0AB9_19.asm', 'C8AE', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'C8B1', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C8B3', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'C8B5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C8B8', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'C8BC', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C8BE', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'C8C2', 'shl ax, 3'),
    ('seg_0AB9_19.asm', 'C8C5', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_19.asm', 'C8C9', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C8CB', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_19.asm', 'C8D0', 'jne 0xc8d6'),
    ('seg_0AB9_19.asm', 'C8D2', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C8D4', 'jmp 0xc8d8'),
    ('seg_0AB9_19.asm', 'C8D6', 'mov al, 1'),
    ('seg_0AB9_19.asm', 'C8D8', 'push ax'),
    ('seg_0AB9_19.asm', 'C8D9', 'mov di, 0xc7e3'),
    ('seg_0AB9_19.asm', 'C8DC', 'push cs'),
    ('seg_0AB9_19.asm', 'C8DD', 'push di'),
    ('seg_0AB9_19.asm', 'C8DE', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'C8E3', 'or al, al'),
    ('seg_0AB9_19.asm', 'C8E5', 'je 0xc8ea'),
    ('seg_0AB9_19.asm', 'C8E7', 'jmp 0xcb69'),
    ('seg_0AB9_19.asm', 'C8EA', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'C8ED', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C8F0', 'mov byte ptr ss:[di - 0xc], al'),
    ('seg_0AB9_19.asm', 'C8F4', 'mov byte ptr ss:[di - 0xa], 1'),
    ('seg_0AB9_19.asm', 'C8F9', 'jmp 0xcb69'),
    ('seg_0AB9_19.asm', 'C8FC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C8FF', 'mov byte ptr ss:[di - 0xa], 0'),
    ('seg_0AB9_19.asm', 'C904', 'cmp byte ptr ss:[di - 0xc], 0xc'),
    ('seg_0AB9_19.asm', 'C909', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C90B', 'jae 0xc90e'),
    ('seg_0AB9_19.asm', 'C90D', 'inc ax'),
    ('seg_0AB9_19.asm', 'C90E', 'mov dl, al'),
    ('seg_0AB9_19.asm', 'C910', 'cmp byte ptr [0x37e], 0xc'),
    ('seg_0AB9_19.asm', 'C915', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C917', 'jae 0xc91a'),
    ('seg_0AB9_19.asm', 'C919', 'inc ax'),
    ('seg_0AB9_19.asm', 'C91A', 'cmp al, dl'),
    ('seg_0AB9_19.asm', 'C91C', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C91E', 'jne 0xc921'),
    ('seg_0AB9_19.asm', 'C920', 'inc ax'),
    ('seg_0AB9_19.asm', 'C921', 'push ax'),
    ('seg_0AB9_19.asm', 'C922', 'mov di, 0xc80e'),
    ('seg_0AB9_19.asm', 'C925', 'push cs'),
    ('seg_0AB9_19.asm', 'C926', 'push di'),
    ('seg_0AB9_19.asm', 'C927', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'C92C', 'or al, al'),
    ('seg_0AB9_19.asm', 'C92E', 'je 0xc933'),
    ('seg_0AB9_19.asm', 'C930', 'jmp 0xcb69'),
    ('seg_0AB9_19.asm', 'C933', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'C936', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C938', 'xor dx, dx'),
    ('seg_0AB9_19.asm', 'C93A', 'push dx'),
    ('seg_0AB9_19.asm', 'C93B', 'push ax'),
    ('seg_0AB9_19.asm', 'C93C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C93F', 'mov al, byte ptr ss:[di - 0xc]'),
    ('seg_0AB9_19.asm', 'C943', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C945', 'xor dx, dx'),
    ('seg_0AB9_19.asm', 'C947', 'push dx'),
    ('seg_0AB9_19.asm', 'C948', 'push ax'),
    ('seg_0AB9_19.asm', 'C949', 'call far 24BC:04C0'),
    ('seg_0AB9_19.asm', 'C94E', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_19.asm', 'C951', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'C954', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C956', 'xor dx, dx'),
    ('seg_0AB9_19.asm', 'C958', 'push dx'),
    ('seg_0AB9_19.asm', 'C959', 'push ax'),
    ('seg_0AB9_19.asm', 'C95A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'C95D', 'mov al, byte ptr ss:[di - 0xc]'),
    ('seg_0AB9_19.asm', 'C961', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C963', 'xor dx, dx'),
    ('seg_0AB9_19.asm', 'C965', 'push dx'),
    ('seg_0AB9_19.asm', 'C966', 'push ax'),
    ('seg_0AB9_19.asm', 'C967', 'call far 24BC:04FA'),
    ('seg_0AB9_19.asm', 'C96C', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_19.asm', 'C96F', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_19.asm', 'C973', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_19.asm', 'C977', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C979', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'C97B', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_19.asm', 'C97F', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C981', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_19.asm', 'C984', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_19.asm', 'C988', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C98A', 'add di, 0xffc2'),
    ('seg_0AB9_19.asm', 'C98E', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_19.asm', 'C991', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_19.asm', 'C994', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_19.asm', 'C997', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'C999', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C99B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'C99F', 'shl ax, 3'),
    ('seg_0AB9_19.asm', 'C9A2', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_19.asm', 'C9A6', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C9A8', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_19.asm', 'C9AD', 'jne 0xca14'),
    ('seg_0AB9_19.asm', 'C9AF', 'mov word ptr [bp - 6], 1'),
    ('seg_0AB9_19.asm', 'C9B4', 'jmp 0xc9b9'),
    ('seg_0AB9_19.asm', 'C9B6', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_19.asm', 'C9B9', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_19.asm', 'C9BC', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_19.asm', 'C9BF', 'je 0xca0e'),
    ('seg_0AB9_19.asm', 'C9C1', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_19.asm', 'C9C4', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'C9C6', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_19.asm', 'C9C9', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C9CB', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'C9CF', 'call far 1B55:4F89'),
    ('seg_0AB9_19.asm', 'C9D4', 'or al, al'),
    ('seg_0AB9_19.asm', 'C9D6', 'jne 0xc9f6'),
    ('seg_0AB9_19.asm', 'C9D8', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_19.asm', 'C9DB', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'C9DD', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_19.asm', 'C9E0', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C9E2', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'C9E6', 'shl ax, 3'),
    ('seg_0AB9_19.asm', 'C9E9', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_19.asm', 'C9ED', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C9EF', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_19.asm', 'C9F4', 'je 0xc9fa'),
    ('seg_0AB9_19.asm', 'C9F6', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C9F8', 'jmp 0xc9fc'),
    ('seg_0AB9_19.asm', 'C9FA', 'mov al, 1'),
    ('seg_0AB9_19.asm', 'C9FC', 'push ax'),
    ('seg_0AB9_19.asm', 'C9FD', 'mov di, 0xc823'),
    ('seg_0AB9_19.asm', 'CA00', 'push cs'),
    ('seg_0AB9_19.asm', 'CA01', 'push di'),
    ('seg_0AB9_19.asm', 'CA02', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'CA07', 'or al, al'),
    ('seg_0AB9_19.asm', 'CA09', 'je 0xca0e'),
    ('seg_0AB9_19.asm', 'CA0B', 'jmp 0xcb69'),
    ('seg_0AB9_19.asm', 'CA0E', 'cmp word ptr [bp - 6], 0xb'),
    ('seg_0AB9_19.asm', 'CA12', 'jne 0xc9b6'),
    ('seg_0AB9_19.asm', 'CA14', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_19.asm', 'CA17', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CA19', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CA1C', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'CA20', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CA22', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'CA26', 'call far 1B55:4F89'),
    ('seg_0AB9_19.asm', 'CA2B', 'push ax'),
    ('seg_0AB9_19.asm', 'CA2C', 'lea di, [bp - 0x108]'),
    ('seg_0AB9_19.asm', 'CA30', 'push ss'),
    ('seg_0AB9_19.asm', 'CA31', 'push di'),
    ('seg_0AB9_19.asm', 'CA32', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_19.asm', 'CA35', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CA37', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CA3A', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'CA3E', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CA40', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'CA44', 'call far 1B55:44DC'),
    ('seg_0AB9_19.asm', 'CA49', 'mov di, 0xc850'),
    ('seg_0AB9_19.asm', 'CA4C', 'push cs'),
    ('seg_0AB9_19.asm', 'CA4D', 'push di'),
    ('seg_0AB9_19.asm', 'CA4E', 'call far 26C9:0BD2'),
    ('seg_0AB9_19.asm', 'CA53', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'CA58', 'or al, al'),
    ('seg_0AB9_19.asm', 'CA5A', 'jne 0xca92'),
    ('seg_0AB9_19.asm', 'CA5C', 'push 6'),
    ('seg_0AB9_19.asm', 'CA5E', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_19.asm', 'CA61', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CA63', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CA66', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'CA6A', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CA6C', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_19.asm', 'CA71', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_19.asm', 'CA75', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CA77', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_19.asm', 'CA7B', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CA7D', 'push ax'),
    ('seg_0AB9_19.asm', 'CA7E', 'call far 24BC:0259'),
    ('seg_0AB9_19.asm', 'CA83', 'push ax'),
    ('seg_0AB9_19.asm', 'CA84', 'mov di, 0xc85d'),
    ('seg_0AB9_19.asm', 'CA87', 'push cs'),
    ('seg_0AB9_19.asm', 'CA88', 'push di'),
    ('seg_0AB9_19.asm', 'CA89', 'call far 232A:0098'),
    ('seg_0AB9_19.asm', 'CA8E', 'or al, al'),
    ('seg_0AB9_19.asm', 'CA90', 'je 0xca95'),
    ('seg_0AB9_19.asm', 'CA92', 'jmp 0xcb69'),
    ('seg_0AB9_19.asm', 'CA95', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'CA98', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CA9A', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CA9C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CA9F', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'CAA3', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CAA5', 'add di, 0xfffe'),
    ('seg_0AB9_19.asm', 'CAA9', 'push es'),
    ('seg_0AB9_19.asm', 'CAAA', 'push di'),
    ('seg_0AB9_19.asm', 'CAAB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CAAE', 'mov al, byte ptr ss:[di - 0xc]'),
    ('seg_0AB9_19.asm', 'CAB2', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CAB4', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CAB6', 'les di, ptr ss:[di - 8]'),
    ('seg_0AB9_19.asm', 'CABA', 'add di, ax'),
    ('seg_0AB9_19.asm', 'CABC', 'add di, 0xfffe'),
    ('seg_0AB9_19.asm', 'CAC0', 'push es'),
    ('seg_0AB9_19.asm', 'CAC1', 'push di'),
    ('seg_0AB9_19.asm', 'CAC2', 'push 2'),
    ('seg_0AB9_19.asm', 'CAC4', 'call far 24BC:0203'),
    ('seg_0AB9_19.asm', 'CAC9', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'CACC', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CACE', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CAD0', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'CAD2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CAD5', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CAD9', 'cwde'),
    ('seg_0AB9_19.asm', 'CADA', 'imul di, ax, 0x28'),
    ('seg_0AB9_19.asm', 'CADD', 'add di, dx'),
    ('seg_0AB9_19.asm', 'CADF', 'add di, 0xd146'),
    ('seg_0AB9_19.asm', 'CAE3', 'push ds'),
    ('seg_0AB9_19.asm', 'CAE4', 'push di'),
    ('seg_0AB9_19.asm', 'CAE5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CAE8', 'mov al, byte ptr ss:[di - 0xc]'),
    ('seg_0AB9_19.asm', 'CAEC', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CAEE', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'CAF0', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'CAF2', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CAF6', 'cwde'),
    ('seg_0AB9_19.asm', 'CAF7', 'imul di, ax, 0x28'),
    ('seg_0AB9_19.asm', 'CAFA', 'add di, dx'),
    ('seg_0AB9_19.asm', 'CAFC', 'add di, 0xd146'),
    ('seg_0AB9_19.asm', 'CB00', 'push ds'),
    ('seg_0AB9_19.asm', 'CB01', 'push di'),
    ('seg_0AB9_19.asm', 'CB02', 'push 2'),
    ('seg_0AB9_19.asm', 'CB04', 'call far 24BC:0203'),
    ('seg_0AB9_19.asm', 'CB09', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'CB0C', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CB0E', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'CB10', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CB13', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CB17', 'cwde'),
    ('seg_0AB9_19.asm', 'CB18', 'imul di, ax, 0x14'),
    ('seg_0AB9_19.asm', 'CB1B', 'add di, dx'),
    ('seg_0AB9_19.asm', 'CB1D', 'add di, 0xd197'),
    ('seg_0AB9_19.asm', 'CB21', 'push ds'),
    ('seg_0AB9_19.asm', 'CB22', 'push di'),
    ('seg_0AB9_19.asm', 'CB23', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CB26', 'mov al, byte ptr ss:[di - 0xc]'),
    ('seg_0AB9_19.asm', 'CB2A', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CB2C', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'CB2E', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CB32', 'cwde'),
    ('seg_0AB9_19.asm', 'CB33', 'imul di, ax, 0x14'),
    ('seg_0AB9_19.asm', 'CB36', 'add di, dx'),
    ('seg_0AB9_19.asm', 'CB38', 'add di, 0xd197'),
    ('seg_0AB9_19.asm', 'CB3C', 'push ds'),
    ('seg_0AB9_19.asm', 'CB3D', 'push di'),
    ('seg_0AB9_19.asm', 'CB3E', 'push 1'),
    ('seg_0AB9_19.asm', 'CB40', 'call far 24BC:0203'),
    ('seg_0AB9_19.asm', 'CB45', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_19.asm', 'CB48', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CB4C', 'push ax'),
    ('seg_0AB9_19.asm', 'CB4D', 'mov al, byte ptr ss:[di - 0x10]'),
    ('seg_0AB9_19.asm', 'CB51', 'cwde'),
    ('seg_0AB9_19.asm', 'CB52', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'CB54', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_19.asm', 'CB58', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'CB5A', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_19.asm', 'CB5D', 'push ax'),
    ('seg_0AB9_19.asm', 'CB5E', 'push word ptr [bp - 2]'),
    ('seg_0AB9_19.asm', 'CB61', 'call 0xaeb8'),
    ('seg_0AB9_19.asm', 'CB64', 'mov byte ptr [0xd6e2], 0'),
    ('seg_0AB9_19.asm', 'CB69', 'leave'),
    ('seg_0AB9_19.asm', 'CB6A', 'ret 2'),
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
KEYS = ('ds', 'rows', 'rows15', 'teams', 'table2', 'lst', 'frame')


def machine(name, ds, rows, rows15, teams, table2, lst, frame, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, ds, rows, rows15, teams, table2, lst, frame, script)


def compare(name, ds, rows, rows15, teams, table2, lst, frame, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the list, the parent's frame, the stack."""
    want = machine(name, ds, rows, rows15, teams, table2, lst, frame, script)
    try:
        calls, d2, l2, f2 = model.rule(name, ds, rows, rows15, teams, table2, lst, frame, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['list'][:len(l2)] != l2 or want['frame'] != f2 or not want['balanced']:
        return f'{name}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} list {want["list"] == l2} frame {want["frame"].hex()} {f2.hex()} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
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

BYTES = [0, 1, 2, 5, 0x7F, 0x80, 0xFF]
STATES = [0, 0, 1, 2, 0xFF]
PLACES = [1, 2, 5, 11, 12, 13, 20, 0x30]               # the places clicked (0 would read the list below its start)
LIST_AT = 0                                            # the list is a region: the words at 2 place - 2
CLUB_TABLE = 0xDCB9


def case(name='C866', state=0, held=1, side=0, current=1, put=None, rows=None, rows15=None, teams=None, table2=None, lst=None, script=None):
    ds = base_ds()
    ds[0x37E] = current
    ds[0xD6E2] = 1
    for at, v in (put or {}).items():
        ds[at] = v
    frame = bytearray(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH)
    frame[ORACLE.FRAME_LOW - 0x10] = side
    frame[ORACLE.FRAME_LOW - 0xC] = held
    frame[ORACLE.FRAME_LOW - 0xA] = state
    t2 = bytearray(ORACLE.TABLE2_SIZE)
    t2[4] = 1
    if table2:
        t2[:len(table2)] = table2
    ds[CLUB_TABLE + t2[4]] = max(ds[CLUB_TABLE + t2[4]], 1)
    return name, bytes(ds), bytes(rows or bytes(ORACLE.ROWS_SIZE)), bytes(rows15 or bytes(ORACLE.ROWS15_SIZE)), bytes(teams or bytes(ORACLE.TEAMS_SIZE)), bytes(t2), bytes(lst or bytes(ORACLE.LIST_SIZE)), \
        ORACLE.with_frame_pointer(frame), {k: [x for x in v] for k, v in (script or {}).items()}


def words(values, size=ORACLE.LIST_SIZE, at=0):
    out = bytearray(size)
    for i, v in enumerate(values):
        out[at + 2 * i], out[at + 2 * i + 1] = v & 0xFF, v >> 8
    return bytes(out)


def random_case(rng, name=None):
    state = rng.choice(STATES)
    held, current = rng.choice(PLACES), rng.choice(PLACES)
    side = rng.choice(BYTES)
    put = {}
    for at in range(0xD140, 0xD1E0):
        put[at] = rng.randrange(256)
    for at in range(0xD6E0, 0xD6E4):
        put[at] = rng.choice(BYTES)
    for at in range(0xD50, 0xD60):
        put[at] = rng.choice([0, 1, 5, 0x80, 0xFF])
    for at in (0xDCB9, 0xDCBA, 0xDCBB):
        put[at] = rng.choice([1, 2, 3, 4])
    rows = bytes(rng.choice([0, 0, 1, 7, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    rows15 = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS15_SIZE))
    ids = [rng.choice([0, 1, 2, 3, 0x10, 0xFF, 0x100, 0x101, 0x3FF, rng.randrange(0x400)]) for _ in range(0x30)]
    lst = words(ids, ORACLE.LIST_SIZE)
    team_words = [rng.choice([0, 1, 2, 3, 0x10, 0xFF, rng.randrange(256)]) for _ in range(0x100)]
    teams = bytearray(ORACLE.TEAMS_SIZE)
    for team in range(0, 6):
        at = ORACLE.TEAMS_SIZE and 0x3E * team
        for k in range(0x30):
            w = rng.choice([0, 1, 2, 3, 0x10, 0xFF, 0x100, 0x2FF, rng.randrange(0x400)])
            teams[at + 2 * k], teams[at + 2 * k + 1] = w & 0xFF, w >> 8
    table2 = bytes([0, 0, 0, 0, rng.choice([1, 2, 3])])
    names = [bytes([n]) + bytes(rng.randrange(0x20, 0x7F) for _ in range(n)) for n in (rng.choice([0, 1, 5, 0x20, 0x40]),)]
    names = [n + b'\x07\x08' if rng.random() < 0.3 else n for n in names]       # (bytes after the string's length are ignored)
    script = {'0098': [rng.choice([0, 0, 0, 1, 0x100, 0x101, 0xFF00]) for _ in range(rng.choice([1, 2, 4, 20]))], '4F89': [rng.choice([0, 0, 1, 0x100, 0x101]) for _ in range(14)], '44DC': names}
    return case('C866', state, held, side, current, put, rows, rows15, bytes(teams), table2, lst, script)


NAMED = []          # (claim, routine, ds, rows, rows15, teams, table2, lst, frame, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('C866: first click, the place holds no player (the list word 0): the message cs:C7CB, flag 1; an answer 1 ends it', *case(current=2, script={'0098': [1]}))
named('C866: first click, a player in the place: the message cs:C7CB with 0, then cs:C7E3: the click is kept (the parent\'s byte -0xC := the place, byte -0xA := 1)', *case(current=2, lst=words([7, 9]), rows=bytes(9 * 8 + 7) , script={'0098': [0, 0]}))
named('C866: first click refused by the second message (answer 1): nothing kept', *case(current=1, lst=words([7]), script={'0098': [0, 1]}))
named('C866: second click: the state byte is cleared; the places on the same side of 12: flag 1 (cs:C80E)', *case(state=1, held=3, current=5, script={'0098': [1]}))
named('C866: second click across the substitutes line: flag 0', *case(state=1, held=3, current=13, script={'0098': [1]}))
named('C866: second click: the swap goes through (the list, the two tables, the call AEB8 and the reset of DS:D6E2)', *case(state=1, held=2, current=5, lst=words([1, 2, 3, 4, 5, 6]), teams=bytes(ORACLE.TEAMS_SIZE), script={'0098': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], '44DC': [b'\x03Bob']}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for state in (0, 1):
        for held in (1, 11, 12, 13):
            for current in (1, 11, 12, 13):
                for answer in (0, 1, 0x100):
                    cases.append(case(state=state, held=held, current=current, lst=words(list(range(1, 0x20))), rows=bytes(ORACLE.ROWS_SIZE), script={'0098': [answer] * 20, '4F89': [0] * 14}))
    for held in (1, 3, 11):                              # the eleven places of the team are all tried
        for stub in range(0, 14):
            script = {'0098': [0] * stub + [1] + [0] * 14, '4F89': [0] * 14, '44DC': [b'\x02Al']}
            cases.append(case(state=1, held=held, current=held + 1 if held < 11 else 5, lst=words(list(range(1, 0x20))), teams=bytes(ORACLE.TEAMS_SIZE), script=script))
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


def jsonable(value):
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, (tuple, list)):
        return [jsonable(v) for v in value]
    return value


def build_record():
    out = []
    for claim, name, ds, rows, rows15, teams, table2, lst, frame, script in NAMED:
        want = machine(name, ds, rows, rows15, teams, table2, lst, frame, script)
        out.append({'claim': claim, 'routine': name, 'calls': jsonable(want['calls']), 'data_changed': changed(ds, want['ds']), 'list_changed': changed(lst, want['list']), 'frame': want['frame'].hex(), 'balanced': want['balanced']})
    return {'task': 'T341', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:C866 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["data_changed"]}, the routine gives {new["calls"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T341 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
