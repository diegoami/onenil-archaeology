#!/usr/bin/env python3
"""T264: the European Cup group tables page `01EF:487C` (with `47EE`, `44D1`, `06E8:0000`): the listing it is run from, the table it reads, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T264/check.py --check       the listing (digests of the routines, every instruction of the four, the callers), the table, the rule against the machine code on the named pages
                                             and on seeded random clubs, orders, records, flags and keys (the events: the stored screens, the names, the numbers and where they end)
    python3 runs/T264/check.py --record      write groups-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't264_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'groups-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('01EF', '487C'): ('seg_01EF_07.asm', 'ab1997de707f0d69ff96e036c734b58f0f67914ee80ae66886d41efb4a62e3b2', 45),
    ('01EF', '47EE'): ('seg_01EF_07.asm', '46d1cf8d9d077e10a0cdbc13ab4b739ed0870ee1c8b72506bce6f89ac0634ef4', 57),
    ('01EF', '44D1'): ('seg_01EF_06.asm', '94d7e587a413f3de994bf84853fb7d3e3064d57282ba930523f86845283dea4f', 179),
    ('06E8', '0000'): ('seg_06E8_01.asm', '352e844a17b9000b9ccb821114ed09c4e0e1459ace45bd124314b00bc7ed7038', 25),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines and the callers' sites
    ('seg_01EF_07.asm', '487C', 'push bp'),
    ('seg_01EF_07.asm', '487D', 'mov bp, sp'),
    ('seg_01EF_07.asm', '487F', 'mov di, 0x5666'),
    ('seg_01EF_07.asm', '4882', 'push ds'),
    ('seg_01EF_07.asm', '4883', 'push di'),
    ('seg_01EF_07.asm', '4884', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '4887', 'push ds'),
    ('seg_01EF_07.asm', '4888', 'push di'),
    ('seg_01EF_07.asm', '4889', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '488E', 'push 1'),
    ('seg_01EF_07.asm', '4890', 'push bp'),
    ('seg_01EF_07.asm', '4891', 'call 0x47ee'),
    ('seg_01EF_07.asm', '4894', 'push 5'),
    ('seg_01EF_07.asm', '4896', 'push bp'),
    ('seg_01EF_07.asm', '4897', 'call 0x47ee'),
    ('seg_01EF_07.asm', '489A', 'cmp byte ptr [bp + 4], 0'),
    ('seg_01EF_07.asm', '489E', 'je 0x48af'),
    ('seg_01EF_07.asm', '48A0', 'mov di, 0x4eda'),
    ('seg_01EF_07.asm', '48A3', 'push ds'),
    ('seg_01EF_07.asm', '48A4', 'push di'),
    ('seg_01EF_07.asm', '48A5', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '48A8', 'push ds'),
    ('seg_01EF_07.asm', '48A9', 'push di'),
    ('seg_01EF_07.asm', '48AA', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '48AF', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_07.asm', '48B3', 'push es'),
    ('seg_01EF_07.asm', '48B4', 'push di'),
    ('seg_01EF_07.asm', '48B5', 'les di, ptr [0xdd58]'),
    ('seg_01EF_07.asm', '48B9', 'push es'),
    ('seg_01EF_07.asm', '48BA', 'push di'),
    ('seg_01EF_07.asm', '48BB', 'push 0xfa0'),
    ('seg_01EF_07.asm', '48BE', 'call far 26C9:0A12'),
    ('seg_01EF_07.asm', '48C3', 'cmp byte ptr [bp + 4], 0'),
    ('seg_01EF_07.asm', '48C7', 'jne 0x48cb'),
    ('seg_01EF_07.asm', '48C9', 'jmp 0x48d7'),
    ('seg_01EF_07.asm', '48CB', 'call far 06E8:0000'),
    ('seg_01EF_07.asm', '48D0', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_07.asm', '48D5', 'je 0x487f'),
    ('seg_01EF_07.asm', '48D7', 'leave'),
    ('seg_01EF_07.asm', '48D8', 'ret 2'),
    ('seg_01EF_07.asm', '47EE', 'enter 0xa, 0'),
    ('seg_01EF_07.asm', '47F2', 'cmp word ptr [bp + 6], 1'),
    ('seg_01EF_07.asm', '47F6', 'mov al, 0'),
    ('seg_01EF_07.asm', '47F8', 'jne 0x47fb'),
    ('seg_01EF_07.asm', '47FA', 'inc ax'),
    ('seg_01EF_07.asm', '47FB', 'cwde'),
    ('seg_01EF_07.asm', '47FC', 'mov di, ax'),
    ('seg_01EF_07.asm', '47FE', 'mov al, byte ptr [di + 0x2bc]'),
    ('seg_01EF_07.asm', '4802', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4804', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_07.asm', '4807', 'cmp byte ptr [0xdca6], 0'),
    ('seg_01EF_07.asm', '480C', 'je 0x4878'),
    ('seg_01EF_07.asm', '480E', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '4811', 'add ax, 3'),
    ('seg_01EF_07.asm', '4814', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_07.asm', '4817', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '481A', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '481D', 'ja 0x4878'),
    ('seg_01EF_07.asm', '481F', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_07.asm', '4822', 'jmp 0x4827'),
    ('seg_01EF_07.asm', '4824', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4827', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '482A', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '482E', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4830', 'imul ax, ax, 0xc'),
    ('seg_01EF_07.asm', '4833', 'les di, ptr [0xdcb6]'),
    ('seg_01EF_07.asm', '4837', 'add di, ax'),
    ('seg_01EF_07.asm', '4839', 'add di, 0xfff4'),
    ('seg_01EF_07.asm', '483D', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4840', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '4844', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4846', 'imul ax, ax, 0xc'),
    ('seg_01EF_07.asm', '4849', 'les di, ptr [0xdcb6]'),
    ('seg_01EF_07.asm', '484D', 'add di, ax'),
    ('seg_01EF_07.asm', '484F', 'add di, 0xfff4'),
    ('seg_01EF_07.asm', '4853', 'push es'),
    ('seg_01EF_07.asm', '4854', 'push di'),
    ('seg_01EF_07.asm', '4855', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4858', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '485C', 'xor ah, ah'),
    ('seg_01EF_07.asm', '485E', 'mov di, ax'),
    ('seg_01EF_07.asm', '4860', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_01EF_07.asm', '4864', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4866', 'push ax'),
    ('seg_01EF_07.asm', '4867', 'push word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '486A', 'call 0x44d1'),
    ('seg_01EF_07.asm', '486D', 'inc word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4870', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4873', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4876', 'jne 0x4824'),
    ('seg_01EF_07.asm', '4878', 'leave'),
    ('seg_01EF_07.asm', '4879', 'ret 4'),
    ('seg_01EF_06.asm', '44D1', 'enter 0x104, 0'),
    ('seg_01EF_06.asm', '44D5', 'les di, ptr [bp + 8]'),
    ('seg_01EF_06.asm', '44D8', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_06.asm', '44DB', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_06.asm', '44DE', 'push word ptr [bp + 6]'),
    ('seg_01EF_06.asm', '44E1', 'push word ptr [bp + 4]'),
    ('seg_01EF_06.asm', '44E4', 'push 7'),
    ('seg_01EF_06.asm', '44E6', 'call far 1B55:0EE3'),
    ('seg_01EF_06.asm', '44EB', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '44EF', 'push ss'),
    ('seg_01EF_06.asm', '44F0', 'push di'),
    ('seg_01EF_06.asm', '44F1', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '44F4', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_06.asm', '44F7', 'xor ah, ah'),
    ('seg_01EF_06.asm', '44F9', 'xor dx, dx'),
    ('seg_01EF_06.asm', '44FB', 'push dx'),
    ('seg_01EF_06.asm', '44FC', 'push ax'),
    ('seg_01EF_06.asm', '44FD', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4502', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4505', 'push ax'),
    ('seg_01EF_06.asm', '4506', 'push 0x1a'),
    ('seg_01EF_06.asm', '4508', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '450B', 'push ds'),
    ('seg_01EF_06.asm', '450C', 'push di'),
    ('seg_01EF_06.asm', '450D', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4512', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4516', 'push ss'),
    ('seg_01EF_06.asm', '4517', 'push di'),
    ('seg_01EF_06.asm', '4518', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '451B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_01EF_06.asm', '451F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4521', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4523', 'push dx'),
    ('seg_01EF_06.asm', '4524', 'push ax'),
    ('seg_01EF_06.asm', '4525', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '452A', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '452D', 'push ax'),
    ('seg_01EF_06.asm', '452E', 'push 0x1f'),
    ('seg_01EF_06.asm', '4530', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4533', 'push ds'),
    ('seg_01EF_06.asm', '4534', 'push di'),
    ('seg_01EF_06.asm', '4535', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '453A', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '453E', 'push ss'),
    ('seg_01EF_06.asm', '453F', 'push di'),
    ('seg_01EF_06.asm', '4540', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4543', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_06.asm', '4547', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4549', 'xor dx, dx'),
    ('seg_01EF_06.asm', '454B', 'push dx'),
    ('seg_01EF_06.asm', '454C', 'push ax'),
    ('seg_01EF_06.asm', '454D', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4552', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4555', 'push ax'),
    ('seg_01EF_06.asm', '4556', 'push 0x24'),
    ('seg_01EF_06.asm', '4558', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '455B', 'push ds'),
    ('seg_01EF_06.asm', '455C', 'push di'),
    ('seg_01EF_06.asm', '455D', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4562', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4566', 'push ss'),
    ('seg_01EF_06.asm', '4567', 'push di'),
    ('seg_01EF_06.asm', '4568', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '456B', 'mov al, byte ptr es:[di + 6]'),
    ('seg_01EF_06.asm', '456F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4571', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4573', 'push dx'),
    ('seg_01EF_06.asm', '4574', 'push ax'),
    ('seg_01EF_06.asm', '4575', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '457A', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '457D', 'push ax'),
    ('seg_01EF_06.asm', '457E', 'push 0x29'),
    ('seg_01EF_06.asm', '4580', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4583', 'push ds'),
    ('seg_01EF_06.asm', '4584', 'push di'),
    ('seg_01EF_06.asm', '4585', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '458A', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '458E', 'push ss'),
    ('seg_01EF_06.asm', '458F', 'push di'),
    ('seg_01EF_06.asm', '4590', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4593', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_06.asm', '4597', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4599', 'xor dx, dx'),
    ('seg_01EF_06.asm', '459B', 'push dx'),
    ('seg_01EF_06.asm', '459C', 'push ax'),
    ('seg_01EF_06.asm', '459D', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45A2', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45A5', 'push ax'),
    ('seg_01EF_06.asm', '45A6', 'push 0x2e'),
    ('seg_01EF_06.asm', '45A8', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45AB', 'push ds'),
    ('seg_01EF_06.asm', '45AC', 'push di'),
    ('seg_01EF_06.asm', '45AD', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '45B2', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '45B6', 'push ss'),
    ('seg_01EF_06.asm', '45B7', 'push di'),
    ('seg_01EF_06.asm', '45B8', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '45BB', 'mov al, byte ptr es:[di + 5]'),
    ('seg_01EF_06.asm', '45BF', 'xor ah, ah'),
    ('seg_01EF_06.asm', '45C1', 'xor dx, dx'),
    ('seg_01EF_06.asm', '45C3', 'push dx'),
    ('seg_01EF_06.asm', '45C4', 'push ax'),
    ('seg_01EF_06.asm', '45C5', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45CA', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45CD', 'push ax'),
    ('seg_01EF_06.asm', '45CE', 'push 0x33'),
    ('seg_01EF_06.asm', '45D0', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45D3', 'push ds'),
    ('seg_01EF_06.asm', '45D4', 'push di'),
    ('seg_01EF_06.asm', '45D5', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '45DA', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '45DE', 'push ss'),
    ('seg_01EF_06.asm', '45DF', 'push di'),
    ('seg_01EF_06.asm', '45E0', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '45E3', 'mov al, byte ptr es:[di + 7]'),
    ('seg_01EF_06.asm', '45E7', 'xor ah, ah'),
    ('seg_01EF_06.asm', '45E9', 'xor dx, dx'),
    ('seg_01EF_06.asm', '45EB', 'push dx'),
    ('seg_01EF_06.asm', '45EC', 'push ax'),
    ('seg_01EF_06.asm', '45ED', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45F2', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45F5', 'push ax'),
    ('seg_01EF_06.asm', '45F6', 'push 0x38'),
    ('seg_01EF_06.asm', '45F8', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45FB', 'push ds'),
    ('seg_01EF_06.asm', '45FC', 'push di'),
    ('seg_01EF_06.asm', '45FD', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4602', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4606', 'push ss'),
    ('seg_01EF_06.asm', '4607', 'push di'),
    ('seg_01EF_06.asm', '4608', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '460B', 'mov ax, word ptr es:[di + 8]'),
    ('seg_01EF_06.asm', '460F', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4611', 'push dx'),
    ('seg_01EF_06.asm', '4612', 'push ax'),
    ('seg_01EF_06.asm', '4613', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4618', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '461B', 'push ax'),
    ('seg_01EF_06.asm', '461C', 'push 0x3e'),
    ('seg_01EF_06.asm', '461E', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4621', 'push ds'),
    ('seg_01EF_06.asm', '4622', 'push di'),
    ('seg_01EF_06.asm', '4623', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4628', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '462C', 'push ss'),
    ('seg_01EF_06.asm', '462D', 'push di'),
    ('seg_01EF_06.asm', '462E', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4631', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_01EF_06.asm', '4635', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4637', 'push dx'),
    ('seg_01EF_06.asm', '4638', 'push ax'),
    ('seg_01EF_06.asm', '4639', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '463E', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4641', 'push ax'),
    ('seg_01EF_06.asm', '4642', 'push 0x44'),
    ('seg_01EF_06.asm', '4644', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4647', 'push ds'),
    ('seg_01EF_06.asm', '4648', 'push di'),
    ('seg_01EF_06.asm', '4649', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '464E', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4652', 'push ss'),
    ('seg_01EF_06.asm', '4653', 'push di'),
    ('seg_01EF_06.asm', '4654', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4657', 'mov al, byte ptr es:[di + 1]'),
    ('seg_01EF_06.asm', '465B', 'xor ah, ah'),
    ('seg_01EF_06.asm', '465D', 'xor dx, dx'),
    ('seg_01EF_06.asm', '465F', 'push dx'),
    ('seg_01EF_06.asm', '4660', 'push ax'),
    ('seg_01EF_06.asm', '4661', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4666', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4669', 'push ax'),
    ('seg_01EF_06.asm', '466A', 'push 0x4a'),
    ('seg_01EF_06.asm', '466C', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '466F', 'push ds'),
    ('seg_01EF_06.asm', '4670', 'push di'),
    ('seg_01EF_06.asm', '4671', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4676', 'leave'),
    ('seg_01EF_06.asm', '4677', 'ret 8'),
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
    ('seg_01EF_07.asm', '4904', 'call 0x487c'),
    ('seg_01EF_07.asm', '4C79', 'call 0x487c'),
]
TABLE_SHA = '5b14ff9634f797f01b64af9964c0b9a43a06989180386a60cdedc811e772e8bb'      # DS:02BC, 02BD
FUZZ = [(1, 80), (2, 80), (3, 80)]
KEYS = [0, 1, 2, 3, 5, 6, 0xB, 0xC, 0xE, 0xF, 0x10, 0x20, 0xFF]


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


def table():
    return ORACLE.T256.data_bytes(*ORACLE.TABLE)


def table_problems(raw=None, model=MODEL):
    """The data table the page reads (the first rows of the two group tables) against the model's constants."""
    raw = table() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLE_SHA:
        problems.append('the table at DS:02BC changed')
    if list(raw) != [model.ROW_B, model.ROW_A]:
        problems.append(f'the model\'s rows differ from the data: {list(raw)}')
    return problems


def random_case(rng):
    clubs = [rng.choice([0, rng.randrange(1, 177), rng.randrange(1, 177)]) for _ in range(8)]
    if rng.random() < 0.6:
        clubs[0] = rng.randrange(1, 177)
    if rng.random() < 0.5:
        orders = [rng.randrange(0, 9) for _ in range(8)]
    else:
        orders = rng.sample(range(1, 9), 8)
    records = bytes(rng.choice([0, 1, 255, rng.randrange(256)]) for _ in range(108))
    flag = rng.choice([0, 1, 1])
    keys = [0xD] * rng.randrange(0, 3) + [rng.choice(KEYS)] if flag else []
    return flag, clubs, orders, records, keys, rng.randrange(256)


ORACLES = []


def machine(flag, clubs, orders, records, keys, base):
    if not ORACLES:
        ORACLES.append(ORACLE.Tables())
    return ORACLES[0].page(flag, clubs, orders, records, keys, base)


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random pages: the events, the stack balanced, the keys all read."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count * 2)]
        cases += [named[1:] for named in NAMED + EXTRA]
    problems = []
    for flag, clubs, orders, records, keys, base in cases:
        want = machine(flag, clubs, orders, records, keys, base)
        try:
            events = model.page(flag, clubs, orders, records, keys, base)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'flag {flag}: the rule fails with {e!r}')
            continue
        if 'error' in want or want['events'] != events or not want['balanced'] or want['keys_left'] != 0:
            problems.append(f'flag {flag} clubs {clubs} keys {keys}: the routine gives {want.get("events", want)[:6]} ({len(want.get("events", []))}), the rule {events[:6]} ({len(events)})')
    return problems


def records(*rows):
    """The 108 bytes of the nine records (the positions 0 ... 8) from the given 12-byte rows (the rest 0)."""
    raw = bytearray(108)
    for position, row in rows:
        raw[12 * position:12 * position + 12] = bytes(row)
    return bytes(raw)


A_ROW = [8, 16, 3, 2, 3, 1, 2, 3, 0, 0, 0, 0]
NAMED = [   # (name, flag, clubs, orders, records, keys, base)
    ('the page without the prompt: both groups, a table of four clubs each, the stored screen 5666 and the copy', 0, [11, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8],
     records(*[(p, [p, 2 * p, 3, 4, 5, 6, 7, 8, p, 0, 100 + p, 1]) for p in range(1, 9)]), [], 0),
    ('the clubs are drawn in the order of the array, not of the positions', 0, [11, 12, 13, 14, 15, 16, 17, 18], [4, 3, 2, 1, 8, 7, 6, 5],
     records(*[(p, [p, 2 * p, 3, 4, 5, 6, 7, 8, p, 0, 100 + p, 1]) for p in range(1, 9)]), [], 0),
    ('the numbers are bytes and words: the goals have a high byte', 0, [11, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8],
     records(*[(p, [10 + p, 20 + p, 30 + p, 40 + p, 50 + p, 60 + p, 70 + p, 0x34, 0x12, 0xCD, 0xAB, 90 + p]) for p in range(1, 9)]), [], 0),
    ('with the flag the prompt row is decoded last and a key other than Insert ends the page', 1, [11, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8],
     records(*[(p, A_ROW) for p in range(1, 9)]), [1], 0),
    ('Insert draws the page again', 1, [11, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8], records(*[(p, A_ROW) for p in range(1, 9)]), [0xD, 0xD, 0x20], 0),
    ('the keys 2 and 0xC end the page like the others (the translator maps them to 6)', 1, [11, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8], records(*[(p, A_ROW) for p in range(1, 9)]), [0xC], 0),
    ('the first club 0 leaves both group tables empty (the test is on DS:DCA6 for the two groups)', 0, [0, 12, 13, 14, 15, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8], records(*[(p, A_ROW) for p in range(1, 9)]), [], 0),
    ('the group B is drawn though its own first club is 0', 0, [11, 12, 13, 14, 0, 16, 17, 18], [1, 2, 3, 4, 5, 6, 7, 8], records(*[(p, A_ROW) for p in range(1, 9)]), [], 0),
    ('a position 0 takes the club from DS:DCA5 and the record before the first', 0, [11, 12, 13, 14, 15, 16, 17, 18], [0, 2, 3, 4, 5, 6, 7, 0], records((0, [9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 12]), (2, A_ROW)), [], 77),
]
EXTRA = [   # more pages checked with the rest but not kept in the record (it is immutable)
]


def named_problems(named=None, model=MODEL):
    problems = []
    for name, flag, clubs, orders, records_, keys, base in (NAMED if named is None else named):
        want = machine(flag, clubs, orders, records_, keys, base)
        events = model.page(flag, clubs, orders, records_, keys, base)
        if want['events'] != events:
            problems.append(f'{name}: the routine gives {want["events"][:6]}, the rule {events[:6]}')
    return problems


def build_record():
    rows = []
    for name, flag, clubs, orders, records_, keys, base in NAMED:
        out = machine(flag, clubs, orders, records_, keys, base)
        rows.append({'claim': name, 'flag': flag, 'keys': keys, 'events': [list(e) for e in out['events']]})
    return {'task': 'T264', 'what': 'the calls the stubs see when 01EF:487C runs as machine code from the listing bytes', 'cases': rows}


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
    print(f'T264 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the table, {len(NAMED)} named pages, {2 * sum(c for _, c in FUZZ)} random pages, '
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
