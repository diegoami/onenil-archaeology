#!/usr/bin/env python3
"""T263: the cups' second pages `06E8:1B31` (with `188E`, `192D`, `1AAA`, `1746`, `16EF`, `1650`, `19F3`, `1B55:1798`): the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn (`oracle.py`) with the leaf drawers stubbed.

    python3 runs/T263/check.py --check       the listing (digests of the routines, every instruction of the ten, the callers), the tables, the rule against the machine code on the named
                                             pages and on seeded random calendars, weeks, kinds, flags and groups (the events and the calendar's bytes afterwards)
    python3 runs/T263/check.py --record      write second-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't263_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'second-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('06E8', '1B31'): ('seg_06E8_03.asm', 'd7a566a7b10d2ffe6b5884fb2d6f0361aba80f4fb5d1984194a4229b2abeb9af', 62),
    ('06E8', '188E'): ('seg_06E8_03.asm', '05ff1928a5fa9c78b74a5981389f5e77673b9cb9e12021041e5f41a5e4f7a052', 67),
    ('06E8', '192D'): ('seg_06E8_03.asm', 'a6edab0aef038ab48a80cf1a6f23a77ca1058dcb84646385c5d3ac89a04e01de', 91),
    ('06E8', '1AAA'): ('seg_06E8_03.asm', 'e9bd38b430c2793b1bac7591d3e0ff0e1eff31ae65be9ef34c97dbcf88ad64e8', 62),
    ('06E8', '1746'): ('seg_06E8_03.asm', '7c68722d1799fd649d6b4c94438d4090a185f642c409cbea10f6c97165248695', 130),
    ('06E8', '16EF'): ('seg_06E8_03.asm', 'c01700c43b86c02d1678295d7a59bd0fc2ae53ddab91b8cb0a3c5818a7cf3a5a', 32),
    ('06E8', '1650'): ('seg_06E8_02.asm', '034a6483813613121d077dc37d54f26c4f49e50ee11ad936c00a80aa76c10618', 63),
    ('06E8', '19F3'): ('seg_06E8_03.asm', '88a3837886396c7cb1ce83fe983e0edfe0ed55f884460197230a6a700220a3cf', 77),
    ('1B55', '1798'): ('seg_1B55_03.asm', 'dab4cb9f0d1232d4741785f0745bc3e5151cfef0566d4ca154bf6ed97f550d1e', 19),
    ('06E8', '0000'): ('seg_06E8_01.asm', '352e844a17b9000b9ccb821114ed09c4e0e1459ace45bd124314b00bc7ed7038', 25),
}
CITED = [   # (file, address, the listing's text): every instruction of the ten routines and the callers' sites
    ('seg_06E8_03.asm', '1B31', 'enter 2, 0'),
    ('seg_06E8_03.asm', '1B35', 'mov word ptr [0xdd64], 7'),
    ('seg_06E8_03.asm', '1B3B', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1B3E', 'cmp al, 3'),
    ('seg_06E8_03.asm', '1B40', 'jb 0x1b4c'),
    ('seg_06E8_03.asm', '1B42', 'cmp al, 4'),
    ('seg_06E8_03.asm', '1B44', 'ja 0x1b4c'),
    ('seg_06E8_03.asm', '1B46', 'push bp'),
    ('seg_06E8_03.asm', '1B47', 'call 0x188e'),
    ('seg_06E8_03.asm', '1B4A', 'jmp 0x1b5c'),
    ('seg_06E8_03.asm', '1B4C', 'cmp byte ptr [bp + 8], 6'),
    ('seg_06E8_03.asm', '1B50', 'jne 0x1b58'),
    ('seg_06E8_03.asm', '1B52', 'push bp'),
    ('seg_06E8_03.asm', '1B53', 'call 0x1aaa'),
    ('seg_06E8_03.asm', '1B56', 'jmp 0x1b5c'),
    ('seg_06E8_03.asm', '1B58', 'push bp'),
    ('seg_06E8_03.asm', '1B59', 'call 0x192d'),
    ('seg_06E8_03.asm', '1B5C', 'cmp byte ptr [0x2d6], 0'),
    ('seg_06E8_03.asm', '1B61', 'je 0x1b74'),
    ('seg_06E8_03.asm', '1B63', 'mov di, 0x4eae'),
    ('seg_06E8_03.asm', '1B66', 'push ds'),
    ('seg_06E8_03.asm', '1B67', 'push di'),
    ('seg_06E8_03.asm', '1B68', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1B6B', 'push ds'),
    ('seg_06E8_03.asm', '1B6C', 'push di'),
    ('seg_06E8_03.asm', '1B6D', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1B72', 'jmp 0x1b89'),
    ('seg_06E8_03.asm', '1B74', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_03.asm', '1B78', 'je 0x1b89'),
    ('seg_06E8_03.asm', '1B7A', 'mov di, 0x4ef4'),
    ('seg_06E8_03.asm', '1B7D', 'push ds'),
    ('seg_06E8_03.asm', '1B7E', 'push di'),
    ('seg_06E8_03.asm', '1B7F', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1B82', 'push ds'),
    ('seg_06E8_03.asm', '1B83', 'push di'),
    ('seg_06E8_03.asm', '1B84', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1B89', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_03.asm', '1B8D', 'push es'),
    ('seg_06E8_03.asm', '1B8E', 'push di'),
    ('seg_06E8_03.asm', '1B8F', 'les di, ptr [0xdd58]'),
    ('seg_06E8_03.asm', '1B93', 'push es'),
    ('seg_06E8_03.asm', '1B94', 'push di'),
    ('seg_06E8_03.asm', '1B95', 'push 0xfa0'),
    ('seg_06E8_03.asm', '1B98', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '1B9D', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_03.asm', '1BA1', 'jne 0x1ba5'),
    ('seg_06E8_03.asm', '1BA3', 'jmp 0x1bb0'),
    ('seg_06E8_03.asm', '1BA5', 'push cs'),
    ('seg_06E8_03.asm', '1BA6', 'call 0'),
    ('seg_06E8_03.asm', '1BA9', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_06E8_03.asm', '1BAE', 'je 0x1b35'),
    ('seg_06E8_03.asm', '1BB0', 'leave'),
    ('seg_06E8_03.asm', '1BB1', 'retf 4'),
    ('seg_06E8_03.asm', '188E', 'enter 0xa, 0'),
    ('seg_06E8_03.asm', '1892', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1896', 'mov word ptr [bp - 0xa], di'),
    ('seg_06E8_03.asm', '1899', 'mov word ptr [bp - 8], es'),
    ('seg_06E8_03.asm', '189C', 'push 0'),
    ('seg_06E8_03.asm', '189E', 'push 1'),
    ('seg_06E8_03.asm', '18A0', 'push 0x50'),
    ('seg_06E8_03.asm', '18A2', 'push 1'),
    ('seg_06E8_03.asm', '18A4', 'push 0x18'),
    ('seg_06E8_03.asm', '18A6', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '18A9', 'push ds'),
    ('seg_06E8_03.asm', '18AA', 'push di'),
    ('seg_06E8_03.asm', '18AB', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '18B0', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '18B3', 'cmp byte ptr ss:[di + 8], 3'),
    ('seg_06E8_03.asm', '18B8', 'jne 0x18c7'),
    ('seg_06E8_03.asm', '18BA', 'mov ax, 0x33c'),
    ('seg_06E8_03.asm', '18BD', 'mov dx, ds'),
    ('seg_06E8_03.asm', '18BF', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '18C2', 'mov word ptr [bp - 4], dx'),
    ('seg_06E8_03.asm', '18C5', 'jmp 0x18d2'),
    ('seg_06E8_03.asm', '18C7', 'mov ax, 0x342'),
    ('seg_06E8_03.asm', '18CA', 'mov dx, ds'),
    ('seg_06E8_03.asm', '18CC', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '18CF', 'mov word ptr [bp - 4], dx'),
    ('seg_06E8_03.asm', '18D2', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '18D7', 'jmp 0x18dc'),
    ('seg_06E8_03.asm', '18D9', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18DC', 'cmp word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '18E0', 'je 0x18f7'),
    ('seg_06E8_03.asm', '18E2', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18E5', 'dec ax'),
    ('seg_06E8_03.asm', '18E6', 'les di, ptr [bp - 6]'),
    ('seg_06E8_03.asm', '18E9', 'add di, ax'),
    ('seg_06E8_03.asm', '18EB', 'mov al, byte ptr es:[di - 1]'),
    ('seg_06E8_03.asm', '18EF', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_03.asm', '18F2', 'cmp al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '18F5', 'ja 0x1923'),
    ('seg_06E8_03.asm', '18F7', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18FA', 'les di, ptr [bp - 6]'),
    ('seg_06E8_03.asm', '18FD', 'add di, ax'),
    ('seg_06E8_03.asm', '18FF', 'mov al, byte ptr es:[di - 1]'),
    ('seg_06E8_03.asm', '1903', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1905', 'push ax'),
    ('seg_06E8_03.asm', '1906', 'push 0'),
    ('seg_06E8_03.asm', '1908', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '190B', 'mov al, byte ptr [di + 0x347]'),
    ('seg_06E8_03.asm', '190F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1911', 'push ax'),
    ('seg_06E8_03.asm', '1912', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1915', 'mov al, byte ptr [di + 0x34d]'),
    ('seg_06E8_03.asm', '1919', 'xor ah, ah'),
    ('seg_06E8_03.asm', '191B', 'push ax'),
    ('seg_06E8_03.asm', '191C', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '191F', 'push di'),
    ('seg_06E8_03.asm', '1920', 'call 0x1746'),
    ('seg_06E8_03.asm', '1923', 'cmp word ptr [bp - 2], 5'),
    ('seg_06E8_03.asm', '1927', 'jne 0x18d9'),
    ('seg_06E8_03.asm', '1929', 'leave'),
    ('seg_06E8_03.asm', '192A', 'ret 2'),
    ('seg_06E8_03.asm', '192D', 'enter 4, 0'),
    ('seg_06E8_03.asm', '1931', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1935', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_03.asm', '1938', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_03.asm', '193B', 'push 0'),
    ('seg_06E8_03.asm', '193D', 'push 1'),
    ('seg_06E8_03.asm', '193F', 'push 0x50'),
    ('seg_06E8_03.asm', '1941', 'push 1'),
    ('seg_06E8_03.asm', '1943', 'push 0x18'),
    ('seg_06E8_03.asm', '1945', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1948', 'push ds'),
    ('seg_06E8_03.asm', '1949', 'push di'),
    ('seg_06E8_03.asm', '194A', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '194F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1952', 'cmp byte ptr es:[di], 0xc'),
    ('seg_06E8_03.asm', '1956', 'jb 0x196f'),
    ('seg_06E8_03.asm', '1958', 'push 0x14'),
    ('seg_06E8_03.asm', '195A', 'push 0x16'),
    ('seg_06E8_03.asm', '195C', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '195F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1961', 'push ax'),
    ('seg_06E8_03.asm', '1962', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1965', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1967', 'push ax'),
    ('seg_06E8_03.asm', '1968', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '196B', 'push di'),
    ('seg_06E8_03.asm', '196C', 'call 0x1746'),
    ('seg_06E8_03.asm', '196F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1972', 'cmp byte ptr es:[di], 0x16'),
    ('seg_06E8_03.asm', '1976', 'jb 0x198f'),
    ('seg_06E8_03.asm', '1978', 'push 0x1b'),
    ('seg_06E8_03.asm', '197A', 'push 0x21'),
    ('seg_06E8_03.asm', '197C', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '197F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1981', 'push ax'),
    ('seg_06E8_03.asm', '1982', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '1985', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1987', 'push ax'),
    ('seg_06E8_03.asm', '1988', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '198B', 'push di'),
    ('seg_06E8_03.asm', '198C', 'call 0x1746'),
    ('seg_06E8_03.asm', '198F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1992', 'cmp byte ptr es:[di], 0x21'),
    ('seg_06E8_03.asm', '1996', 'jb 0x19af'),
    ('seg_06E8_03.asm', '1998', 'push 0x27'),
    ('seg_06E8_03.asm', '199A', 'push 0x2b'),
    ('seg_06E8_03.asm', '199C', 'mov al, byte ptr [0x34a]'),
    ('seg_06E8_03.asm', '199F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19A1', 'push ax'),
    ('seg_06E8_03.asm', '19A2', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19A5', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19A7', 'push ax'),
    ('seg_06E8_03.asm', '19A8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19AB', 'push di'),
    ('seg_06E8_03.asm', '19AC', 'call 0x1746'),
    ('seg_06E8_03.asm', '19AF', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '19B2', 'cmp byte ptr es:[di], 0x2b'),
    ('seg_06E8_03.asm', '19B6', 'jb 0x19ef'),
    ('seg_06E8_03.asm', '19B8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19BB', 'cmp byte ptr ss:[di + 8], 7'),
    ('seg_06E8_03.asm', '19C0', 'jne 0x19d8'),
    ('seg_06E8_03.asm', '19C2', 'push 0x30'),
    ('seg_06E8_03.asm', '19C4', 'push 0'),
    ('seg_06E8_03.asm', '19C6', 'mov al, byte ptr [0x34b]'),
    ('seg_06E8_03.asm', '19C9', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19CB', 'push ax'),
    ('seg_06E8_03.asm', '19CC', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19CF', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19D1', 'push ax'),
    ('seg_06E8_03.asm', '19D2', 'push di'),
    ('seg_06E8_03.asm', '19D3', 'call 0x1746'),
    ('seg_06E8_03.asm', '19D6', 'jmp 0x19ef'),
    ('seg_06E8_03.asm', '19D8', 'push 0x30'),
    ('seg_06E8_03.asm', '19DA', 'push 0x35'),
    ('seg_06E8_03.asm', '19DC', 'mov al, byte ptr [0x34b]'),
    ('seg_06E8_03.asm', '19DF', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19E1', 'push ax'),
    ('seg_06E8_03.asm', '19E2', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19E5', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19E7', 'push ax'),
    ('seg_06E8_03.asm', '19E8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19EB', 'push di'),
    ('seg_06E8_03.asm', '19EC', 'call 0x1746'),
    ('seg_06E8_03.asm', '19EF', 'leave'),
    ('seg_06E8_03.asm', '19F0', 'ret 2'),
    ('seg_06E8_03.asm', '1AAA', 'push bp'),
    ('seg_06E8_03.asm', '1AAB', 'mov bp, sp'),
    ('seg_06E8_03.asm', '1AAD', 'push 0'),
    ('seg_06E8_03.asm', '1AAF', 'push 1'),
    ('seg_06E8_03.asm', '1AB1', 'push 0x50'),
    ('seg_06E8_03.asm', '1AB3', 'push 1'),
    ('seg_06E8_03.asm', '1AB5', 'push 0x18'),
    ('seg_06E8_03.asm', '1AB7', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1ABA', 'push ds'),
    ('seg_06E8_03.asm', '1ABB', 'push di'),
    ('seg_06E8_03.asm', '1ABC', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '1AC1', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1AC4', 'cmp byte ptr ss:[di + 6], 0'),
    ('seg_06E8_03.asm', '1AC9', 'jne 0x1aed'),
    ('seg_06E8_03.asm', '1ACB', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1ACF', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '1AD2', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AD4', 'push ax'),
    ('seg_06E8_03.asm', '1AD5', 'call far 1B55:1798'),
    ('seg_06E8_03.asm', '1ADA', 'or al, al'),
    ('seg_06E8_03.asm', '1ADC', 'je 0x1aed'),
    ('seg_06E8_03.asm', '1ADE', 'mov di, 0x59a6'),
    ('seg_06E8_03.asm', '1AE1', 'push ds'),
    ('seg_06E8_03.asm', '1AE2', 'push di'),
    ('seg_06E8_03.asm', '1AE3', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1AE6', 'push ds'),
    ('seg_06E8_03.asm', '1AE7', 'push di'),
    ('seg_06E8_03.asm', '1AE8', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1AED', 'push 0x14'),
    ('seg_06E8_03.asm', '1AEF', 'push 0x16'),
    ('seg_06E8_03.asm', '1AF1', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '1AF4', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AF6', 'push ax'),
    ('seg_06E8_03.asm', '1AF7', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1AFA', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AFC', 'push ax'),
    ('seg_06E8_03.asm', '1AFD', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1B00', 'push di'),
    ('seg_06E8_03.asm', '1B01', 'call 0x1746'),
    ('seg_06E8_03.asm', '1B04', 'push 1'),
    ('seg_06E8_03.asm', '1B06', 'push bp'),
    ('seg_06E8_03.asm', '1B07', 'call 0x19f3'),
    ('seg_06E8_03.asm', '1B0A', 'push 5'),
    ('seg_06E8_03.asm', '1B0C', 'push bp'),
    ('seg_06E8_03.asm', '1B0D', 'call 0x19f3'),
    ('seg_06E8_03.asm', '1B10', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1B14', 'cmp byte ptr es:[di], 0x35'),
    ('seg_06E8_03.asm', '1B18', 'jb 0x1b2d'),
    ('seg_06E8_03.asm', '1B1A', 'push 0x39'),
    ('seg_06E8_03.asm', '1B1C', 'push 0'),
    ('seg_06E8_03.asm', '1B1E', 'push 0x17'),
    ('seg_06E8_03.asm', '1B20', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1B23', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1B25', 'push ax'),
    ('seg_06E8_03.asm', '1B26', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1B29', 'push di'),
    ('seg_06E8_03.asm', '1B2A', 'call 0x1746'),
    ('seg_06E8_03.asm', '1B2D', 'leave'),
    ('seg_06E8_03.asm', '1B2E', 'ret 2'),
    ('seg_06E8_03.asm', '1746', 'enter 0x108, 0'),
    ('seg_06E8_03.asm', '174A', 'xor ax, ax'),
    ('seg_06E8_03.asm', '174C', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_03.asm', '174F', 'mov ax, word ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1752', 'dec ax'),
    ('seg_06E8_03.asm', '1753', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '1756', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1759', 'sub ax, 0x12'),
    ('seg_06E8_03.asm', '175C', 'mov word ptr [bp - 8], ax'),
    ('seg_06E8_03.asm', '175F', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1764', 'jmp 0x1769'),
    ('seg_06E8_03.asm', '1766', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1769', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '176C', 'mov si, ax'),
    ('seg_06E8_03.asm', '176E', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1770', 'add ax, si'),
    ('seg_06E8_03.asm', '1772', 'mov dx, ax'),
    ('seg_06E8_03.asm', '1774', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1777', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_03.asm', '177B', 'xor ah, ah'),
    ('seg_06E8_03.asm', '177D', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1781', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1785', 'add di, ax'),
    ('seg_06E8_03.asm', '1787', 'add di, dx'),
    ('seg_06E8_03.asm', '1789', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '178D', 'mov word ptr [bp - 0xc], di'),
    ('seg_06E8_03.asm', '1790', 'mov word ptr [bp - 0xa], es'),
    ('seg_06E8_03.asm', '1793', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_03.asm', '1798', 'jne 0x179d'),
    ('seg_06E8_03.asm', '179A', 'jmp 0x1834'),
    ('seg_06E8_03.asm', '179D', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '17A0', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '17A3', 'cmp al, byte ptr ss:[di + 8]'),
    ('seg_06E8_03.asm', '17A7', 'je 0x17ac'),
    ('seg_06E8_03.asm', '17A9', 'jmp 0x1834'),
    ('seg_06E8_03.asm', '17AC', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '17AF', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '17B3', 'and al, 0xf'),
    ('seg_06E8_03.asm', '17B5', 'or al, al'),
    ('seg_06E8_03.asm', '17B7', 'je 0x1834'),
    ('seg_06E8_03.asm', '17B9', 'inc word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '17BC', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '17BF', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_03.asm', '17C3', 'xor ah, ah'),
    ('seg_06E8_03.asm', '17C5', 'push ax'),
    ('seg_06E8_03.asm', '17C6', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '17C9', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_03.asm', '17CC', 'lea di, [bp + 8]'),
    ('seg_06E8_03.asm', '17CF', 'push ss'),
    ('seg_06E8_03.asm', '17D0', 'push di'),
    ('seg_06E8_03.asm', '17D1', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '17D4', 'call 0x16ef'),
    ('seg_06E8_03.asm', '17D7', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '17DA', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '17DE', 'and al, 0xf'),
    ('seg_06E8_03.asm', '17E0', 'cmp al, 2'),
    ('seg_06E8_03.asm', '17E2', 'jne 0x1834'),
    ('seg_06E8_03.asm', '17E4', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '17E7', 'mov si, ax'),
    ('seg_06E8_03.asm', '17E9', 'shl ax, 1'),
    ('seg_06E8_03.asm', '17EB', 'add ax, si'),
    ('seg_06E8_03.asm', '17ED', 'mov dx, ax'),
    ('seg_06E8_03.asm', '17EF', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_03.asm', '17F3', 'xor ah, ah'),
    ('seg_06E8_03.asm', '17F5', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '17F9', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '17FD', 'add di, ax'),
    ('seg_06E8_03.asm', '17FF', 'add di, dx'),
    ('seg_06E8_03.asm', '1801', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_06E8_03.asm', '1806', 'and al, 0xf0'),
    ('seg_06E8_03.asm', '1808', 'xor ah, ah'),
    ('seg_06E8_03.asm', '180A', 'add ax, 0'),
    ('seg_06E8_03.asm', '180D', 'mov cl, al'),
    ('seg_06E8_03.asm', '180F', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1812', 'mov si, ax'),
    ('seg_06E8_03.asm', '1814', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1816', 'add ax, si'),
    ('seg_06E8_03.asm', '1818', 'mov dx, ax'),
    ('seg_06E8_03.asm', '181A', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '181D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_03.asm', '1821', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1823', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1827', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '182B', 'add di, ax'),
    ('seg_06E8_03.asm', '182D', 'add di, dx'),
    ('seg_06E8_03.asm', '182F', 'mov byte ptr es:[di - 0xaf], cl'),
    ('seg_06E8_03.asm', '1834', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_06E8_03.asm', '1839', 'je 0x183e'),
    ('seg_06E8_03.asm', '183B', 'jmp 0x1766'),
    ('seg_06E8_03.asm', '183E', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1841', 'call 0x1650'),
    ('seg_06E8_03.asm', '1844', 'cmp word ptr [bp - 4], 0'),
    ('seg_06E8_03.asm', '1848', 'jbe 0x188a'),
    ('seg_06E8_03.asm', '184A', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '184D', 'cmp byte ptr ss:[di + 8], 6'),
    ('seg_06E8_03.asm', '1852', 'jne 0x185f'),
    ('seg_06E8_03.asm', '1854', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1857', 'cmp al, 0x14'),
    ('seg_06E8_03.asm', '1859', 'je 0x185f'),
    ('seg_06E8_03.asm', '185B', 'cmp al, 0x39'),
    ('seg_06E8_03.asm', '185D', 'jne 0x188a'),
    ('seg_06E8_03.asm', '185F', 'push 7'),
    ('seg_06E8_03.asm', '1861', 'lea di, [bp - 0x108]'),
    ('seg_06E8_03.asm', '1865', 'push ss'),
    ('seg_06E8_03.asm', '1866', 'push di'),
    ('seg_06E8_03.asm', '1867', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '186A', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_06E8_03.asm', '186E', 'push ax'),
    ('seg_06E8_03.asm', '186F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1872', 'push ax'),
    ('seg_06E8_03.asm', '1873', 'call far 1B55:12B1'),
    ('seg_06E8_03.asm', '1878', 'mov al, byte ptr [bp - 6]'),
    ('seg_06E8_03.asm', '187B', 'push ax'),
    ('seg_06E8_03.asm', '187C', 'mov al, byte ptr [bp - 8]'),
    ('seg_06E8_03.asm', '187F', 'push ax'),
    ('seg_06E8_03.asm', '1880', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1883', 'push ds'),
    ('seg_06E8_03.asm', '1884', 'push di'),
    ('seg_06E8_03.asm', '1885', 'call far 232A:041B'),
    ('seg_06E8_03.asm', '188A', 'leave'),
    ('seg_06E8_03.asm', '188B', 'ret 0xa'),
    ('seg_06E8_03.asm', '16EF', 'enter 4, 0'),
    ('seg_06E8_03.asm', '16F3', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '16F6', 'mov si, ax'),
    ('seg_06E8_03.asm', '16F8', 'shl ax, 1'),
    ('seg_06E8_03.asm', '16FA', 'add ax, si'),
    ('seg_06E8_03.asm', '16FC', 'mov dx, ax'),
    ('seg_06E8_03.asm', '16FE', 'imul ax, word ptr [bp + 0xe], 0xae'),
    ('seg_06E8_03.asm', '1703', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1707', 'add di, ax'),
    ('seg_06E8_03.asm', '1709', 'add di, dx'),
    ('seg_06E8_03.asm', '170B', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '170F', 'les di, ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1712', 'inc word ptr es:[di]'),
    ('seg_06E8_03.asm', '1715', 'push word ptr [bp + 0xe]'),
    ('seg_06E8_03.asm', '1718', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '171B', 'push word ptr es:[di]'),
    ('seg_06E8_03.asm', '171E', 'push word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1721', 'call far 1B55:167D'),
    ('seg_06E8_03.asm', '1726', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_06E8_03.asm', '172A', 'je 0x1742'),
    ('seg_06E8_03.asm', '172C', 'push word ptr [bp + 0xe]'),
    ('seg_06E8_03.asm', '172F', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1732', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_03.asm', '1735', 'les di, ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1738', 'push es'),
    ('seg_06E8_03.asm', '1739', 'push di'),
    ('seg_06E8_03.asm', '173A', 'push word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '173D', 'call far 1B55:18BB'),
    ('seg_06E8_03.asm', '1742', 'leave'),
    ('seg_06E8_03.asm', '1743', 'ret 0xc'),
    ('seg_06E8_02.asm', '1650', 'enter 6, 0'),
    ('seg_06E8_02.asm', '1654', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_02.asm', '1659', 'jmp 0x165e'),
    ('seg_06E8_02.asm', '165B', 'inc word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '165E', 'mov ax, word ptr [bp + 4]'),
    ('seg_06E8_02.asm', '1661', 'mov si, ax'),
    ('seg_06E8_02.asm', '1663', 'shl ax, 1'),
    ('seg_06E8_02.asm', '1665', 'add ax, si'),
    ('seg_06E8_02.asm', '1667', 'mov dx, ax'),
    ('seg_06E8_02.asm', '1669', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '166C', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '1670', 'xor ah, ah'),
    ('seg_06E8_02.asm', '1672', 'imul ax, ax, 0xae'),
    ('seg_06E8_02.asm', '1676', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_02.asm', '167A', 'add di, ax'),
    ('seg_06E8_02.asm', '167C', 'add di, dx'),
    ('seg_06E8_02.asm', '167E', 'add di, 0xff4f'),
    ('seg_06E8_02.asm', '1682', 'mov word ptr [bp - 6], di'),
    ('seg_06E8_02.asm', '1685', 'mov word ptr [bp - 4], es'),
    ('seg_06E8_02.asm', '1688', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_02.asm', '168C', 'and al, 0xf'),
    ('seg_06E8_02.asm', '168E', 'cmp al, 2'),
    ('seg_06E8_02.asm', '1690', 'jne 0x16e1'),
    ('seg_06E8_02.asm', '1692', 'mov ax, word ptr [bp + 4]'),
    ('seg_06E8_02.asm', '1695', 'mov si, ax'),
    ('seg_06E8_02.asm', '1697', 'shl ax, 1'),
    ('seg_06E8_02.asm', '1699', 'add ax, si'),
    ('seg_06E8_02.asm', '169B', 'mov dx, ax'),
    ('seg_06E8_02.asm', '169D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_02.asm', '16A1', 'xor ah, ah'),
    ('seg_06E8_02.asm', '16A3', 'imul ax, ax, 0xae'),
    ('seg_06E8_02.asm', '16A7', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_02.asm', '16AB', 'add di, ax'),
    ('seg_06E8_02.asm', '16AD', 'add di, dx'),
    ('seg_06E8_02.asm', '16AF', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_06E8_02.asm', '16B4', 'and al, 0xf0'),
    ('seg_06E8_02.asm', '16B6', 'xor ah, ah'),
    ('seg_06E8_02.asm', '16B8', 'inc ax'),
    ('seg_06E8_02.asm', '16B9', 'inc ax'),
    ('seg_06E8_02.asm', '16BA', 'mov cl, al'),
    ('seg_06E8_02.asm', '16BC', 'mov ax, word ptr [bp + 4]'),
    ('seg_06E8_02.asm', '16BF', 'mov si, ax'),
    ('seg_06E8_02.asm', '16C1', 'shl ax, 1'),
    ('seg_06E8_02.asm', '16C3', 'add ax, si'),
    ('seg_06E8_02.asm', '16C5', 'mov dx, ax'),
    ('seg_06E8_02.asm', '16C7', 'les di, ptr [bp - 6]'),
    ('seg_06E8_02.asm', '16CA', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_02.asm', '16CE', 'xor ah, ah'),
    ('seg_06E8_02.asm', '16D0', 'imul ax, ax, 0xae'),
    ('seg_06E8_02.asm', '16D4', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_02.asm', '16D8', 'add di, ax'),
    ('seg_06E8_02.asm', '16DA', 'add di, dx'),
    ('seg_06E8_02.asm', '16DC', 'mov byte ptr es:[di - 0xaf], cl'),
    ('seg_06E8_02.asm', '16E1', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_06E8_02.asm', '16E6', 'je 0x16eb'),
    ('seg_06E8_02.asm', '16E8', 'jmp 0x165b'),
    ('seg_06E8_02.asm', '16EB', 'leave'),
    ('seg_06E8_02.asm', '16EC', 'ret 2'),
    ('seg_06E8_03.asm', '19F3', 'enter 0xc, 0'),
    ('seg_06E8_03.asm', '19F7', 'mov di, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '19FA', 'cmp byte ptr [di - 0x235b], 0'),
    ('seg_06E8_03.asm', '19FF', 'jne 0x1a04'),
    ('seg_06E8_03.asm', '1A01', 'jmp 0x1aa6'),
    ('seg_06E8_03.asm', '1A04', 'cmp word ptr [bp + 6], 1'),
    ('seg_06E8_03.asm', '1A08', 'mov al, 0'),
    ('seg_06E8_03.asm', '1A0A', 'jne 0x1a0d'),
    ('seg_06E8_03.asm', '1A0C', 'inc ax'),
    ('seg_06E8_03.asm', '1A0D', 'cwde'),
    ('seg_06E8_03.asm', '1A0E', 'mov di, ax'),
    ('seg_06E8_03.asm', '1A10', 'mov al, byte ptr [di + 0x354]'),
    ('seg_06E8_03.asm', '1A14', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A16', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '1A19', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1A1E', 'jmp 0x1a23'),
    ('seg_06E8_03.asm', '1A20', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A23', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1A26', 'add ax, 3'),
    ('seg_06E8_03.asm', '1A29', 'mov word ptr [bp - 8], ax'),
    ('seg_06E8_03.asm', '1A2C', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1A2F', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_03.asm', '1A32', 'ja 0x1a9d'),
    ('seg_06E8_03.asm', '1A34', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_03.asm', '1A37', 'jmp 0x1a3c'),
    ('seg_06E8_03.asm', '1A39', 'inc word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A3C', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A3F', 'mov al, byte ptr [di - 0x5da5]'),
    ('seg_06E8_03.asm', '1A43', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A45', 'mov si, ax'),
    ('seg_06E8_03.asm', '1A47', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1A49', 'add ax, si'),
    ('seg_06E8_03.asm', '1A4B', 'mov dx, ax'),
    ('seg_06E8_03.asm', '1A4D', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A50', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_03.asm', '1A54', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A56', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1A5A', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1A5E', 'add di, ax'),
    ('seg_06E8_03.asm', '1A60', 'add di, dx'),
    ('seg_06E8_03.asm', '1A62', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '1A66', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '1A6A', 'and al, 0xf'),
    ('seg_06E8_03.asm', '1A6C', 'cmp al, 1'),
    ('seg_06E8_03.asm', '1A6E', 'jne 0x1a95'),
    ('seg_06E8_03.asm', '1A70', 'inc word ptr [bp - 6]'),
    ('seg_06E8_03.asm', '1A73', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A76', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_03.asm', '1A7A', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A7C', 'push ax'),
    ('seg_06E8_03.asm', '1A7D', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A80', 'mov al, byte ptr [di - 0x5da5]'),
    ('seg_06E8_03.asm', '1A84', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A86', 'push ax'),
    ('seg_06E8_03.asm', '1A87', 'push word ptr [bp - 6]'),
    ('seg_06E8_03.asm', '1A8A', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '1A8D', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A8F', 'push ax'),
    ('seg_06E8_03.asm', '1A90', 'call far 1B55:167D'),
    ('seg_06E8_03.asm', '1A95', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A98', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_03.asm', '1A9B', 'jne 0x1a39'),
    ('seg_06E8_03.asm', '1A9D', 'cmp word ptr [bp - 2], 6'),
    ('seg_06E8_03.asm', '1AA1', 'je 0x1aa6'),
    ('seg_06E8_03.asm', '1AA3', 'jmp 0x1a20'),
    ('seg_06E8_03.asm', '1AA6', 'leave'),
    ('seg_06E8_03.asm', '1AA7', 'ret 4'),
    ('seg_1B55_03.asm', '1798', 'enter 2, 0'),
    ('seg_1B55_03.asm', '179C', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '179F', 'cmp byte ptr [di - 0x5d96], 5'),
    ('seg_1B55_03.asm', '17A4', 'jne 0x17b2'),
    ('seg_1B55_03.asm', '17A6', 'cmp word ptr [bp + 6], 0x16'),
    ('seg_1B55_03.asm', '17AA', 'jbe 0x17b2'),
    ('seg_1B55_03.asm', '17AC', 'cmp word ptr [bp + 6], 0x39'),
    ('seg_1B55_03.asm', '17B0', 'jb 0x17b6'),
    ('seg_1B55_03.asm', '17B2', 'mov al, 0'),
    ('seg_1B55_03.asm', '17B4', 'jmp 0x17b8'),
    ('seg_1B55_03.asm', '17B6', 'mov al, 1'),
    ('seg_1B55_03.asm', '17B8', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_03.asm', '17BB', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '17BE', 'leave'),
    ('seg_1B55_03.asm', '17BF', 'retf 2'),
    ('seg_06E8_01.asm', '0000', 'push bp'),
    ('seg_06E8_01.asm', '0001', 'mov bp, sp'),
    ('seg_06E8_01.asm', '0003', 'call far 232A:099B'),
    ('seg_06E8_01.asm', '0008', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '000B', 'cmp al, 2'),
    ('seg_06E8_01.asm', '000D', 'je 0x13'),
    ('seg_06E8_01.asm', '000F', 'cmp al, 0xc'),
    ('seg_06E8_01.asm', '0011', 'jne 0x1a'),
    ('seg_06E8_01.asm', '0013', 'mov byte ptr [0xde88], 6'),
    ('seg_06E8_01.asm', '0018', 'jmp 0x2e'),
    ('seg_06E8_01.asm', '001A', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '001D', 'cmp al, 0xb'),
    ('seg_06E8_01.asm', '001F', 'je 0x29'),
    ('seg_06E8_01.asm', '0021', 'cmp al, 0xe'),
    ('seg_06E8_01.asm', '0023', 'jb 0x2e'),
    ('seg_06E8_01.asm', '0025', 'cmp al, 0xf'),
    ('seg_06E8_01.asm', '0027', 'ja 0x2e'),
    ('seg_06E8_01.asm', '0029', 'mov byte ptr [0xde88], 5'),
    ('seg_06E8_01.asm', '002E', 'leave'),
    ('seg_06E8_01.asm', '002F', 'retf'),
    ('seg_01EF_07.asm', '491E', 'call far 06E8:1B31'),
    ('seg_01EF_07.asm', '4BB0', 'call far 06E8:1B31'),
    ('seg_01EF_07.asm', '4BE7', 'call far 06E8:1B31'),
    ('seg_01EF_07.asm', '4C35', 'call far 06E8:1B31'),
]
TABLES_SHA = 'd982fa21be265d9564cfd38b424b5052410fbb8a980bbbe683e4b24df97fcb37'      # DS:033C ... 0357 and DS:A25B ... A2A6
FUZZ = [(1, 80), (2, 80), (3, 80)]
CUP_KINDS = [3, 4, 6, 7, 8]
ROUND_WEEKS = [0x0E, 0x12, 0x19, 0x1F, 0x25, 0x1D, 0x23, 0x29, 0x2E, 0x33, 0x14, 0x16, 0x1B, 0x21, 0x27, 0x2B, 0x30, 0x35, 0x39]
THRESHOLDS = [0, 0x0B, 0x0C, 0x0D, 0x15, 0x16, 0x17, 0x20, 0x21, 0x22, 0x2A, 0x2B, 0x2C, 0x34, 0x35, 0x36, 0x38, 0x39, 0x3A]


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


def tables():
    return b''.join(ORACLE.T256.data_bytes(lo, hi) for lo, hi in ORACLE.TABLES)


def table_problems(raw=None, model=MODEL):
    """The data tables the pages read against the model's constants."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the tables at DS:033C and DS:A25B changed')
    if (list(raw[0:5]) != model.ROUNDS[3] or list(raw[6:11]) != model.ROUNDS[4] or list(raw[0x0C:0x11]) != model.ROWS[1:]
            or list(raw[0x12:0x17]) != model.COLUMNS[1:6][:5] or raw[0x348 - 0x33C] != model.BOX_ROW['a'] or raw[0x34A - 0x33C] != model.BOX_ROW['b']
            or raw[0x34B - 0x33C] != model.BOX_ROW['c'] or raw[0x34E - 0x33C] != model.LEFT or raw[0x34F - 0x33C] != model.RIGHT
            or list(raw[0x354 - 0x33C:0x356 - 0x33C]) != [model.GROUP_ROW[5], model.GROUP_ROW[1]]):
        problems.append(f'the model\'s tables differ from the data: {list(raw[:28])}')
    base = 0x358 - 0x33C
    if list(raw[base + 1:base + 7]) != model.GROUP_WEEKS[1:]:
        problems.append(f'the group weeks differ: {list(raw[base:base + 8])}')
    cl = classes()
    if [w for w in range(len(cl)) if cl[w] == 5 and 0x16 < w < 0x39] != list(model.DUE_WEEKS):
        problems.append(f'the weeks of the draw differ: {[w for w in range(len(cl)) if cl[w] == 5]}')
    return problems


def classes():
    return list(ORACLE.T256.data_bytes(0xA26A, 0xA2A7))


DUE_AROUND = [w + d for w in MODEL.DUE_WEEKS for d in (-1, 0, 1)]     # the weeks of the draw and their neighbours


def random_case(rng):
    order = list(range(1, ORACLE.CLUBS + 1))
    rng.shuffle(order)
    kind = rng.choice(CUP_KINDS * 3 + [0, 1, 2, 5, 9])
    flag = rng.choice([0, 0, 1])
    week = rng.choice(THRESHOLDS + ROUND_WEEKS + DUE_AROUND + [rng.randrange(0, 58)])
    calendar = {}
    weeks = rng.sample(ROUND_WEEKS, rng.randrange(1, 9)) + [0x14, 0x39, 0x1B]
    for wk in weeks:
        clubs = rng.sample(range(1, 177), rng.randrange(0, 40) * 2 if rng.random() < 0.7 else 90)
        for a, b in zip(clubs[0::2], clubs[1::2]):
            k = kind if rng.random() < 0.8 else rng.choice(CUP_KINDS)
            high_a, high_b = rng.choice([0, 0x10, 0x40, 0x80, 0xF0]), rng.choice([0, 0x10, 0x40, 0x80, 0xF0])
            venue_a, venue_b = rng.choice([(1, 0), (0, 1), (2, 2), (2, 2), (1, 1), (2, 0), (0, 0), (9, 1), (0xA, 0xA), (0xB, 0)])
            calendar[(a, wk)] = (k, b, high_a + venue_a)
            if rng.random() < 0.9:
                calendar[(b, wk)] = (k, a, high_b + venue_b)
    groups = [rng.choice([0, rng.randrange(1, 177)]) for _ in range(8)]
    if rng.random() < 0.6:
        groups = rng.sample(range(1, 177), 8)
        for g_week in (0x1B, 0x21, 0x27, 0x2B, 0x30):
            for club in groups:
                if rng.random() < 0.7:
                    calendar[(club, g_week)] = (5, rng.randrange(1, 177), rng.choice([1, 0, 2]))
    keys = [0xD] * rng.randrange(0, 3) + [rng.choice([1, 2, 5, 6, 0x20, 0xC])] if flag else []
    return kind, flag, order, calendar, keys, dict(week=week, flag_02d6=rng.choice([0, 0, 0, 1]), groups=groups)


def calendar_bytes(calendar):
    raw = bytearray(ORACLE.CLUBS * 174)
    for (club, week), entry in calendar.items():
        if club < 1:
            continue                    # a write for the club 0 (an entry whose pair is missing) lands before the array in the machine
        base = 174 * (club - 1) + 3 * (week - 1)
        raw[base:base + 3] = bytes(entry)
    return bytes(raw)


ROUNDS = []


def machine(kind, flag, order, calendar, keys, state):
    if not ROUNDS:
        ROUNDS.append(ORACLE.Rounds())
    return ROUNDS[0].second_page(kind, flag, order, calendar, keys, **state)


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random second pages: the events and the calendar's bytes afterwards."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count * 2)]
        cases += [named[1:] for named in NAMED + EXTRA]
    problems = []
    for kind, flag, order, calendar, keys, state in cases:
        want = machine(kind, flag, order, calendar, keys, state)
        try:
            events, after = model.second_page(kind, flag, order, calendar, state['week'], state['flag_02d6'], (list(state['groups']) + [0] * 8)[:8], keys)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'kind {kind} week {state["week"]}: the rule fails with {e!r}')
            continue
        if 'error' in want or want['events'] != events or want['calendar'] != calendar_bytes(after):
            what = 'events' if want.get('events') != events else 'calendar'
            problems.append(f'kind {kind} flag {flag} week {state["week"]}: the {what} differ: the routine {want.get("events", want)[:5]}, the rule {events[:5]}')
    return problems


def ties(pairs, week, kind, venues=(1, 0)):
    out = {}
    for a, b in pairs:
        out[(a, week)] = (kind, b, venues[0])
        out[(b, week)] = (kind, a, venues[1])
    return out


ORDER = list(range(1, 177))
NAMED = [   # (name, kind, flag, order, calendar, keys, state)
    ('the League Cup page lists the first round from the week 14', 3, 0, ORDER, ties([(5, 9), (20, 21)], 0x0E, 3), [], dict(week=0x0E, flag_02d6=0, groups=[])),
    ('a round is shown when the round before has been played', 3, 0, ORDER, {**ties([(5, 9)], 0x0E, 3), **ties([(30, 31)], 0x12, 3)}, [], dict(week=0x11, flag_02d6=0, groups=[])),
    ('the round after is shown from the week of the round before', 3, 0, ORDER, {**ties([(5, 9)], 0x0E, 3), **ties([(30, 31)], 0x12, 3)}, [], dict(week=0x12, flag_02d6=0, groups=[])),
    ('the FA Cup page uses its own weeks', 4, 0, ORDER, {**ties([(5, 9)], 0x1D, 4), **ties([(30, 31)], 0x23, 4)}, [], dict(week=0x23, flag_02d6=0, groups=[])),
    ('a neutral tie is listed once and the calendar is as it was', 3, 0, ORDER, ties([(5, 9)], 0x25, 3, venues=(2, 2)), [], dict(week=0x25, flag_02d6=0, groups=[])),
    ('the UEFA Cup page: the first round from the week 12 with the second leg of the week 22', 8, 0, ORDER, ties([(5, 9)], 0x14, 8), [], dict(week=0x0C, flag_02d6=0, groups=[])),
    ('the Cup Winners\' Cup final has no second leg', 7, 0, ORDER, ties([(5, 9)], 0x30, 7, venues=(2, 2)), [], dict(week=0x2B, flag_02d6=0, groups=[])),
    ('the European Cup page: the first round, the groups, the final from the week 53', 6, 0, ORDER,
     {**ties([(5, 9)], 0x14, 6), **ties([(11, 12)], 0x39, 6, venues=(2, 2)), **{(c, 0x1B): (5, 100 + c, 1) for c in (1, 2, 3, 4)}}, [], dict(week=0x35, flag_02d6=0, groups=[1, 2, 3, 4, 0, 0, 0, 0])),
    ('with the flag the stored screen is decoded and Insert draws the page again', 8, 1, ORDER, ties([(5, 9)], 0x14, 8), [0xD, 1], dict(week=0x0C, flag_02d6=0, groups=[])),
]


EXTRA = [   # more pages checked with the rest but not kept in the record (it is immutable): the boundaries
    ('a round is shown in the week of the round before it, with its ties', 3, 0, ORDER, {**ties([(5, 9)], 0x0E, 3), **ties([(30, 31)], 0x12, 3), **ties([(40, 41)], 0x19, 3)}, [],
     dict(week=0x12, flag_02d6=0, groups=[])),
    ('a neutral tie with a venue whose bit 3 is set and a high nibble with bit 7', 3, 0, ORDER, {(5, 0x0E): (3, 9, 0x8A), (9, 0x0E): (3, 5, 0xFA)}, [], dict(week=0x0E, flag_02d6=0, groups=[])),
]

EXTRA += [(f'the European Cup page in the week {w}: the draw screen only in a due week', 6, 0, ORDER, {}, [], dict(week=w, flag_02d6=0, groups=[])) for w in DUE_AROUND]


def named_problems(named=None, model=MODEL):
    problems = []
    for name, kind, flag, order, calendar, keys, state in (NAMED if named is None else named):
        want = machine(kind, flag, order, calendar, keys, state)
        events, after = model.second_page(kind, flag, order, calendar, state['week'], state['flag_02d6'], (list(state['groups']) + [0] * 8)[:8], keys)
        if want['events'] != events or want['calendar'] != calendar_bytes(after):
            problems.append(f'{name}: the routine gives {want["events"]}, the rule {events}')
    return problems


def build_record():
    rows = []
    for name, kind, flag, order, calendar, keys, state in NAMED:
        out = machine(kind, flag, order, calendar, keys, state)
        rows.append({'claim': name, 'kind': kind, 'flag': flag, 'week': state['week'], 'keys': keys,
                     'events': [list(e) for e in out['events']], 'calendar_unchanged': out['calendar'] == calendar_bytes(calendar)})
    return {'task': 'T263', 'what': 'the calls the stubs see when 06E8:1B31 runs as machine code from the listing bytes, and whether the calendar is as it was', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["events"][:5]}, the routine gives {new["events"][:5]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T263 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named pages, {2 * sum(c for _, c in FUZZ)} random pages, '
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
