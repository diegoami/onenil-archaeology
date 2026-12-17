#!/usr/bin/env python3
"""T268: fourteen routines of the match engine's scene actions (`0AB9:43D2`, `406A`, `474B`, `4B4C`, `57E3`, `5902`, `5996`, `59B7`, `5A06`, `5A56`, `5A81`, `5AB6`, `5B21`, `5CC4`): the listing they are run
from, the rule against the machine code, the record.

    python3 runs/T268/check.py --check       the listing (digests of the routines, every instruction of the fourteen and the `ret` of the stubbed callees), the data table, the rule against the
                                             machine code on the named calls and on seeded random states (the value, the data windows, the calls to the routines outside the batch, the stack)
    python3 runs/T268/check.py --record      write scene-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't268_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'scene-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '406A'): ('seg_0AB9_07.asm', 'b66e6b1dfbe23af64e365dfd763fb76762aef3dfc6a5e5ddc54075500c102350', 35),
    ('0AB9', '43D2'): ('seg_0AB9_07.asm', 'b8593d47ea8f6ed8e702eb95865fcc1e4a7936bbe0e43b8f11cf9bd71d490be9', 30),
    ('0AB9', '474B'): ('seg_0AB9_08.asm', 'de9727e773f5e3d8002d73852129e04caaf8b8aa4f05f8eecabab48e4d55d097', 30),
    ('0AB9', '4B4C'): ('seg_0AB9_08.asm', '95ba071166707109b039635476f1ae8a0fa73d9fea8ef7ee690cac826c79c81e', 17),
    ('0AB9', '57E3'): ('seg_0AB9_09.asm', 'cd3222271d862370c763dd1f71b70fc064c4847f539ca5e267fc409f9bdf1810', 129),
    ('0AB9', '5902'): ('seg_0AB9_09.asm', '586118e013f20b4da41753ba7f0261844365f3a9d1b7edfe797f605056c2989a', 64),
    ('0AB9', '5996'): ('seg_0AB9_09.asm', 'bd55090aade2d94bb83ae1368bb58ef1dc15b5844561b7b481ed17289fa2f69d', 17),
    ('0AB9', '59B7'): ('seg_0AB9_09.asm', '18c98feb83176449c1013be41bad3d77af86b8e2906814b6346c48bf7260cb3b', 40),
    ('0AB9', '5A06'): ('seg_0AB9_09.asm', '9f3e25d333a5b11608e4c8719dafd2696d1b4557bcc027d431ef30e62801c292', 40),
    ('0AB9', '5A56'): ('seg_0AB9_10.asm', '35994e3487cbd4368172adc2a845a59d601a6f530942f1df29fec6c4311eecf0', 18),
    ('0AB9', '5A81'): ('seg_0AB9_10.asm', '6474f4bd8b7d80723cb9a4b68d279a3b541ad973ca3fa599abb5494eb5daa5f3', 24),
    ('0AB9', '5AB6'): ('seg_0AB9_10.asm', '47993e45f4ea59ddd204bee7e9427399eccd68e4e29ac6b302fbc1008b199e89', 52),
    ('0AB9', '5B21'): ('seg_0AB9_10.asm', '2d1f80c2c4b943842f244e659440128668211c15e2687fa31e62c2635fbf5f14', 26),
    ('0AB9', '5CC4'): ('seg_0AB9_10.asm', 'e3ebc371991f86920f4bdab20c1ec690e21fbdf7cf18813fb462508c10aef89c', 37),
}
CITED = [   # (file, address, the listing's text): every instruction of the fourteen routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_07.asm', '406A', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '406E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4071', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4075', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '4079', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_07.asm', '407D', 'jne 0x40b8'),
    ('seg_0AB9_07.asm', '407F', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_07.asm', '4083', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '4087', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4089', 'push ax'),
    ('seg_0AB9_07.asm', '408A', 'call 0'),
    ('seg_0AB9_07.asm', '408D', 'or al, al'),
    ('seg_0AB9_07.asm', '408F', 'jne 0x4098'),
    ('seg_0AB9_07.asm', '4091', 'cmp word ptr [0xcf51], 0xa'),
    ('seg_0AB9_07.asm', '4096', 'jae 0x40a8'),
    ('seg_0AB9_07.asm', '4098', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '409B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '409E', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '40A2', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '40A6', 'jmp 0x40b6'),
    ('seg_0AB9_07.asm', '40A8', 'mov ax, word ptr [0xd0a6]'),
    ('seg_0AB9_07.asm', '40AB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '40AE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '40B2', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '40B6', 'jmp 0x40bc'),
    ('seg_0AB9_07.asm', '40B8', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '40BC', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '40BF', 'leave'),
    ('seg_0AB9_07.asm', '40C0', 'ret 2'),
    ('seg_0AB9_07.asm', '43D2', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '43D6', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '43DA', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_07.asm', '43DF', 'jbe 0x440f'),
    ('seg_0AB9_07.asm', '43E1', 'mov al, byte ptr [0xd0a1]'),
    ('seg_0AB9_07.asm', '43E4', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '43E6', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '43E9', 'add di, 0xccef'),
    ('seg_0AB9_07.asm', '43ED', 'push ds'),
    ('seg_0AB9_07.asm', '43EE', 'push di'),
    ('seg_0AB9_07.asm', '43EF', 'push cs'),
    ('seg_0AB9_07.asm', '43F0', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '43F3', 'or al, al'),
    ('seg_0AB9_07.asm', '43F5', 'mov al, 0'),
    ('seg_0AB9_07.asm', '43F7', 'jge 0x43fa'),
    ('seg_0AB9_07.asm', '43F9', 'inc ax'),
    ('seg_0AB9_07.asm', '43FA', 'push ax'),
    ('seg_0AB9_07.asm', '43FB', 'call 0x1a18'),
    ('seg_0AB9_07.asm', '43FE', 'cmp byte ptr [0xd0bd], 0'),
    ('seg_0AB9_07.asm', '4403', 'jne 0x440a'),
    ('seg_0AB9_07.asm', '4405', 'push 0x43'),
    ('seg_0AB9_07.asm', '4407', 'call 0x1e14'),
    ('seg_0AB9_07.asm', '440A', 'mov byte ptr [0xd0bd], 1'),
    ('seg_0AB9_07.asm', '440F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '4412', 'leave'),
    ('seg_0AB9_07.asm', '4413', 'ret 2'),
    ('seg_0AB9_08.asm', '474B', 'push bp'),
    ('seg_0AB9_08.asm', '474C', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '474E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4751', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4755', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4759', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_08.asm', '475C', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '475F', 'push ax'),
    ('seg_0AB9_08.asm', '4760', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '4763', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_08.asm', '4768', 'jne 0x4781'),
    ('seg_0AB9_08.asm', '476A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '476D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4771', 'push es'),
    ('seg_0AB9_08.asm', '4772', 'push di'),
    ('seg_0AB9_08.asm', '4773', 'push cs'),
    ('seg_0AB9_08.asm', '4774', 'call 0x1cbb'),
    ('seg_0AB9_08.asm', '4777', 'cwde'),
    ('seg_0AB9_08.asm', '4778', 'imul di, ax, 0xa'),
    ('seg_0AB9_08.asm', '477B', 'inc byte ptr [di - 0x2f29]'),
    ('seg_0AB9_08.asm', '477F', 'jmp 0x478b'),
    ('seg_0AB9_08.asm', '4781', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4784', 'mov al, byte ptr ss:[di - 2]'),
    ('seg_0AB9_08.asm', '4788', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_08.asm', '478B', 'mov byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '4790', 'leave'),
    ('seg_0AB9_08.asm', '4791', 'ret 4'),
    ('seg_0AB9_08.asm', '4B4C', 'enter 2, 0'),
    ('seg_0AB9_08.asm', '4B50', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_08.asm', '4B53', 'cmp al, 1'),
    ('seg_0AB9_08.asm', '4B55', 'jb 0x4b5b'),
    ('seg_0AB9_08.asm', '4B57', 'cmp al, 4'),
    ('seg_0AB9_08.asm', '4B59', 'jbe 0x4b5f'),
    ('seg_0AB9_08.asm', '4B5B', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4B5D', 'jmp 0x4b61'),
    ('seg_0AB9_08.asm', '4B5F', 'mov al, 1'),
    ('seg_0AB9_08.asm', '4B61', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_08.asm', '4B64', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_08.asm', '4B67', 'leave'),
    ('seg_0AB9_08.asm', '4B68', 'ret 2'),
    ('seg_0AB9_09.asm', '57E3', 'enter 4, 0'),
    ('seg_0AB9_09.asm', '57E7', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '57EA', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_09.asm', '57ED', 'call 0x1d3a'),
    ('seg_0AB9_09.asm', '57F0', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_09.asm', '57F5', 'mov byte ptr [0xcf53], 1'),
    ('seg_0AB9_09.asm', '57FA', 'xor ax, ax'),
    ('seg_0AB9_09.asm', '57FC', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_09.asm', '57FF', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '5802', 'push ax'),
    ('seg_0AB9_09.asm', '5803', 'call 0x1c7e'),
    ('seg_0AB9_09.asm', '5806', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '5809', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '580B', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '580E', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '5812', 'push ds'),
    ('seg_0AB9_09.asm', '5813', 'pop es'),
    ('seg_0AB9_09.asm', '5814', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_09.asm', '5817', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_09.asm', '581A', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '581D', 'cmp al, 0xa'),
    ('seg_0AB9_09.asm', '581F', 'jne 0x5836'),
    ('seg_0AB9_09.asm', '5821', 'mov byte ptr [0xd0a8], 0'),
    ('seg_0AB9_09.asm', '5826', 'push es'),
    ('seg_0AB9_09.asm', '5827', 'push di'),
    ('seg_0AB9_09.asm', '5828', 'push cs'),
    ('seg_0AB9_09.asm', '5829', 'call 0x1ecc'),
    ('seg_0AB9_09.asm', '582C', 'cwde'),
    ('seg_0AB9_09.asm', '582D', 'imul ax, ax, 0x1c'),
    ('seg_0AB9_09.asm', '5830', 'mov byte ptr [0xd0a9], al'),
    ('seg_0AB9_09.asm', '5833', 'jmp 0x58d2'),
    ('seg_0AB9_09.asm', '5836', 'cmp al, 9'),
    ('seg_0AB9_09.asm', '5838', 'jne 0x586c'),
    ('seg_0AB9_09.asm', '583A', 'cmp byte ptr [0xcf46], 0'),
    ('seg_0AB9_09.asm', '583F', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5841', 'jle 0x5844'),
    ('seg_0AB9_09.asm', '5843', 'inc ax'),
    ('seg_0AB9_09.asm', '5844', 'cwde'),
    ('seg_0AB9_09.asm', '5845', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5847', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '584B', 'cwde'),
    ('seg_0AB9_09.asm', '584C', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '584F', 'mov byte ptr [0xd0a8], al'),
    ('seg_0AB9_09.asm', '5852', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_09.asm', '5857', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5859', 'jle 0x585c'),
    ('seg_0AB9_09.asm', '585B', 'inc ax'),
    ('seg_0AB9_09.asm', '585C', 'cwde'),
    ('seg_0AB9_09.asm', '585D', 'mov di, ax'),
    ('seg_0AB9_09.asm', '585F', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '5863', 'cwde'),
    ('seg_0AB9_09.asm', '5864', 'imul ax, ax, 0x24'),
    ('seg_0AB9_09.asm', '5867', 'mov byte ptr [0xd0a9], al'),
    ('seg_0AB9_09.asm', '586A', 'jmp 0x58d2'),
    ('seg_0AB9_09.asm', '586C', 'cmp al, 0xb'),
    ('seg_0AB9_09.asm', '586E', 'jne 0x5878'),
    ('seg_0AB9_09.asm', '5870', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_09.asm', '5873', 'mov word ptr [0xd0a8], ax'),
    ('seg_0AB9_09.asm', '5876', 'jmp 0x58d2'),
    ('seg_0AB9_09.asm', '5878', 'cmp al, 8'),
    ('seg_0AB9_09.asm', '587A', 'jne 0x58a5'),
    ('seg_0AB9_09.asm', '587C', 'cmp byte ptr [0xcf46], 0'),
    ('seg_0AB9_09.asm', '5881', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5883', 'jle 0x5886'),
    ('seg_0AB9_09.asm', '5885', 'inc ax'),
    ('seg_0AB9_09.asm', '5886', 'cwde'),
    ('seg_0AB9_09.asm', '5887', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5889', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '588D', 'cwde'),
    ('seg_0AB9_09.asm', '588E', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '5890', 'mov byte ptr [0xd0a8], al'),
    ('seg_0AB9_09.asm', '5893', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '5896', 'push es'),
    ('seg_0AB9_09.asm', '5897', 'push di'),
    ('seg_0AB9_09.asm', '5898', 'push cs'),
    ('seg_0AB9_09.asm', '5899', 'call 0x1ecc'),
    ('seg_0AB9_09.asm', '589C', 'cwde'),
    ('seg_0AB9_09.asm', '589D', 'imul ax, ax, -0x21'),
    ('seg_0AB9_09.asm', '58A0', 'mov byte ptr [0xd0a9], al'),
    ('seg_0AB9_09.asm', '58A3', 'jmp 0x58d2'),
    ('seg_0AB9_09.asm', '58A5', 'cmp al, 7'),
    ('seg_0AB9_09.asm', '58A7', 'jne 0x58c9'),
    ('seg_0AB9_09.asm', '58A9', 'cmp byte ptr [0xcf46], 0'),
    ('seg_0AB9_09.asm', '58AE', 'mov al, 0'),
    ('seg_0AB9_09.asm', '58B0', 'jle 0x58b3'),
    ('seg_0AB9_09.asm', '58B2', 'inc ax'),
    ('seg_0AB9_09.asm', '58B3', 'cwde'),
    ('seg_0AB9_09.asm', '58B4', 'mov di, ax'),
    ('seg_0AB9_09.asm', '58B6', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '58BA', 'cwde'),
    ('seg_0AB9_09.asm', '58BB', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '58BE', 'mov byte ptr [0xd0a8], al'),
    ('seg_0AB9_09.asm', '58C1', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_09.asm', '58C4', 'mov byte ptr [0xd0a9], al'),
    ('seg_0AB9_09.asm', '58C7', 'jmp 0x58d2'),
    ('seg_0AB9_09.asm', '58C9', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '58CC', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_09.asm', '58CF', 'mov word ptr [0xd0a8], ax'),
    ('seg_0AB9_09.asm', '58D2', 'mov ax, word ptr [0xd0a8]'),
    ('seg_0AB9_09.asm', '58D5', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '58D8', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '58DC', 'mov ax, word ptr [0xd0a8]'),
    ('seg_0AB9_09.asm', '58DF', 'mov word ptr [0xcf46], ax'),
    ('seg_0AB9_09.asm', '58E2', 'push es'),
    ('seg_0AB9_09.asm', '58E3', 'push di'),
    ('seg_0AB9_09.asm', '58E4', 'push cs'),
    ('seg_0AB9_09.asm', '58E5', 'call 0x215d'),
    ('seg_0AB9_09.asm', '58E8', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '58EA', 'imul ax, ax, 0xa'),
    ('seg_0AB9_09.asm', '58ED', 'push ax'),
    ('seg_0AB9_09.asm', '58EE', 'call 0x19a0'),
    ('seg_0AB9_09.asm', '58F1', 'add ax, 0xa'),
    ('seg_0AB9_09.asm', '58F4', 'pop dx'),
    ('seg_0AB9_09.asm', '58F5', 'add ax, dx'),
    ('seg_0AB9_09.asm', '58F7', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '58FA', 'mov byte ptr es:[di + 0x11], al'),
    ('seg_0AB9_09.asm', '58FE', 'leave'),
    ('seg_0AB9_09.asm', '58FF', 'ret 4'),
    ('seg_0AB9_09.asm', '5902', 'enter 2, 0'),
    ('seg_0AB9_09.asm', '5906', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '5909', 'cwde'),
    ('seg_0AB9_09.asm', '590A', 'mov di, ax'),
    ('seg_0AB9_09.asm', '590C', 'shl di, 1'),
    ('seg_0AB9_09.asm', '590E', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_09.asm', '5912', 'call far 1B55:0E7A'),
    ('seg_0AB9_09.asm', '5917', 'or al, al'),
    ('seg_0AB9_09.asm', '5919', 'je 0x593e'),
    ('seg_0AB9_09.asm', '591B', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '591E', 'push ax'),
    ('seg_0AB9_09.asm', '591F', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5922', 'push ax'),
    ('seg_0AB9_09.asm', '5923', 'call 0xb6bd'),
    ('seg_0AB9_09.asm', '5926', 'mov cx, ax'),
    ('seg_0AB9_09.asm', '5928', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '592B', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '592D', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '592F', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '5932', 'cwde'),
    ('seg_0AB9_09.asm', '5933', 'imul di, ax, 0xa'),
    ('seg_0AB9_09.asm', '5936', 'add di, dx'),
    ('seg_0AB9_09.asm', '5938', 'mov word ptr [di - 0x30a4], cx'),
    ('seg_0AB9_09.asm', '593C', 'jmp 0x5952'),
    ('seg_0AB9_09.asm', '593E', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '5941', 'push ax'),
    ('seg_0AB9_09.asm', '5942', 'mov di, word ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5945', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_09.asm', '5949', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '594B', 'push ax'),
    ('seg_0AB9_09.asm', '594C', 'push word ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '594F', 'call 0x1455'),
    ('seg_0AB9_09.asm', '5952', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '5955', 'push ax'),
    ('seg_0AB9_09.asm', '5956', 'push word ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5959', 'call 0x577f'),
    ('seg_0AB9_09.asm', '595C', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_09.asm', '595F', 'cmp word ptr [bp - 2], 0xc'),
    ('seg_0AB9_09.asm', '5963', 'jae 0x5979'),
    ('seg_0AB9_09.asm', '5965', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '5968', 'cwde'),
    ('seg_0AB9_09.asm', '5969', 'mov di, ax'),
    ('seg_0AB9_09.asm', '596B', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_09.asm', '596F', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5971', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '5974', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_09.asm', '5977', 'jmp 0x5988'),
    ('seg_0AB9_09.asm', '5979', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '597C', 'cwde'),
    ('seg_0AB9_09.asm', '597D', 'mov di, ax'),
    ('seg_0AB9_09.asm', '597F', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_09.asm', '5983', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5985', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_09.asm', '5988', 'push word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '598B', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '598E', 'push ax'),
    ('seg_0AB9_09.asm', '598F', 'call 0x57e3'),
    ('seg_0AB9_09.asm', '5992', 'leave'),
    ('seg_0AB9_09.asm', '5993', 'ret 6'),
    ('seg_0AB9_09.asm', '5996', 'push bp'),
    ('seg_0AB9_09.asm', '5997', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '5999', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '599C', 'push ax'),
    ('seg_0AB9_09.asm', '599D', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '59A0', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '59A3', 'cwde'),
    ('seg_0AB9_09.asm', '59A4', 'push ax'),
    ('seg_0AB9_09.asm', '59A5', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '59A8', 'cwde'),
    ('seg_0AB9_09.asm', '59A9', 'imul di, ax, 0xa'),
    ('seg_0AB9_09.asm', '59AC', 'pop ax'),
    ('seg_0AB9_09.asm', '59AD', 'add di, ax'),
    ('seg_0AB9_09.asm', '59AF', 'inc byte ptr [di - 0x2f2e]'),
    ('seg_0AB9_09.asm', '59B3', 'leave'),
    ('seg_0AB9_09.asm', '59B4', 'ret 4'),
    ('seg_0AB9_09.asm', '59B7', 'push bp'),
    ('seg_0AB9_09.asm', '59B8', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '59BA', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '59BF', 'jne 0x5a04'),
    ('seg_0AB9_09.asm', '59C1', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_09.asm', '59C6', 'call 0x6b2f'),
    ('seg_0AB9_09.asm', '59C9', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '59CC', 'or al, al'),
    ('seg_0AB9_09.asm', '59CE', 'mov al, 0'),
    ('seg_0AB9_09.asm', '59D0', 'jne 0x59d3'),
    ('seg_0AB9_09.asm', '59D2', 'inc ax'),
    ('seg_0AB9_09.asm', '59D3', 'cwde'),
    ('seg_0AB9_09.asm', '59D4', 'mov di, ax'),
    ('seg_0AB9_09.asm', '59D6', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_09.asm', '59DA', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '59DC', 'push ax'),
    ('seg_0AB9_09.asm', '59DD', 'push 7'),
    ('seg_0AB9_09.asm', '59DF', 'call 0x57e3'),
    ('seg_0AB9_09.asm', '59E2', 'push 0x2b'),
    ('seg_0AB9_09.asm', '59E4', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '59E7', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '59EA', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '59EC', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '59EF', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '59F3', 'push ds'),
    ('seg_0AB9_09.asm', '59F4', 'push di'),
    ('seg_0AB9_09.asm', '59F5', 'push cs'),
    ('seg_0AB9_09.asm', '59F6', 'call 0x1ecc'),
    ('seg_0AB9_09.asm', '59F9', 'or al, al'),
    ('seg_0AB9_09.asm', '59FB', 'mov al, 0'),
    ('seg_0AB9_09.asm', '59FD', 'jle 0x5a00'),
    ('seg_0AB9_09.asm', '59FF', 'inc ax'),
    ('seg_0AB9_09.asm', '5A00', 'push ax'),
    ('seg_0AB9_09.asm', '5A01', 'call 0x1a18'),
    ('seg_0AB9_09.asm', '5A04', 'leave'),
    ('seg_0AB9_09.asm', '5A05', 'ret'),
    ('seg_0AB9_09.asm', '5A06', 'push bp'),
    ('seg_0AB9_09.asm', '5A07', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '5A09', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '5A0E', 'jne 0x5a54'),
    ('seg_0AB9_09.asm', '5A10', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_09.asm', '5A15', 'call 0x6b2f'),
    ('seg_0AB9_09.asm', '5A18', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '5A1B', 'or al, al'),
    ('seg_0AB9_09.asm', '5A1D', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5A1F', 'jne 0x5a22'),
    ('seg_0AB9_09.asm', '5A21', 'inc ax'),
    ('seg_0AB9_09.asm', '5A22', 'push ax'),
    ('seg_0AB9_09.asm', '5A23', 'push 2'),
    ('seg_0AB9_09.asm', '5A25', 'push 9'),
    ('seg_0AB9_09.asm', '5A27', 'call 0x5902'),
    ('seg_0AB9_09.asm', '5A2A', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '5A2D', 'mov byte ptr [0xd09e], al'),
    ('seg_0AB9_09.asm', '5A30', 'push 0'),
    ('seg_0AB9_09.asm', '5A32', 'push 0x2d'),
    ('seg_0AB9_09.asm', '5A34', 'call 0x5996'),
    ('seg_0AB9_09.asm', '5A37', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '5A3A', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5A3C', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '5A3F', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '5A43', 'push ds'),
    ('seg_0AB9_09.asm', '5A44', 'push di'),
    ('seg_0AB9_09.asm', '5A45', 'push cs'),
    ('seg_0AB9_09.asm', '5A46', 'call 0x1ecc'),
    ('seg_0AB9_09.asm', '5A49', 'or al, al'),
    ('seg_0AB9_09.asm', '5A4B', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5A4D', 'jle 0x5a50'),
    ('seg_0AB9_09.asm', '5A4F', 'inc ax'),
    ('seg_0AB9_09.asm', '5A50', 'push ax'),
    ('seg_0AB9_09.asm', '5A51', 'call 0x1a18'),
    ('seg_0AB9_09.asm', '5A54', 'leave'),
    ('seg_0AB9_09.asm', '5A55', 'ret'),
    ('seg_0AB9_10.asm', '5A56', 'push bp'),
    ('seg_0AB9_10.asm', '5A57', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5A59', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_10.asm', '5A5E', 'push 2'),
    ('seg_0AB9_10.asm', '5A60', 'call far 1998:01E0'),
    ('seg_0AB9_10.asm', '5A65', 'call 0x6b2f'),
    ('seg_0AB9_10.asm', '5A68', 'call 0x1cd6'),
    ('seg_0AB9_10.asm', '5A6B', 'push ax'),
    ('seg_0AB9_10.asm', '5A6C', 'push 3'),
    ('seg_0AB9_10.asm', '5A6E', 'push 0xa'),
    ('seg_0AB9_10.asm', '5A70', 'call 0x5902'),
    ('seg_0AB9_10.asm', '5A73', 'push 2'),
    ('seg_0AB9_10.asm', '5A75', 'push 0x39'),
    ('seg_0AB9_10.asm', '5A77', 'call 0x5996'),
    ('seg_0AB9_10.asm', '5A7A', 'mov byte ptr [0xd0b7], 1'),
    ('seg_0AB9_10.asm', '5A7F', 'leave'),
    ('seg_0AB9_10.asm', '5A80', 'ret'),
    ('seg_0AB9_10.asm', '5A81', 'push bp'),
    ('seg_0AB9_10.asm', '5A82', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5A84', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_10.asm', '5A89', 'jne 0x5ab2'),
    ('seg_0AB9_10.asm', '5A8B', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_10.asm', '5A90', 'call 0x6b2f'),
    ('seg_0AB9_10.asm', '5A93', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5A96', 'push ax'),
    ('seg_0AB9_10.asm', '5A97', 'push 5'),
    ('seg_0AB9_10.asm', '5A99', 'push 8'),
    ('seg_0AB9_10.asm', '5A9B', 'call 0x5902'),
    ('seg_0AB9_10.asm', '5A9E', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_10.asm', '5AA2', 'je 0x5aad'),
    ('seg_0AB9_10.asm', '5AA4', 'push 1'),
    ('seg_0AB9_10.asm', '5AA6', 'push 0x3a'),
    ('seg_0AB9_10.asm', '5AA8', 'call 0x5996'),
    ('seg_0AB9_10.asm', '5AAB', 'jmp 0x5ab2'),
    ('seg_0AB9_10.asm', '5AAD', 'push 0x38'),
    ('seg_0AB9_10.asm', '5AAF', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5AB2', 'leave'),
    ('seg_0AB9_10.asm', '5AB3', 'ret 4'),
    ('seg_0AB9_10.asm', '5AB6', 'push bp'),
    ('seg_0AB9_10.asm', '5AB7', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5AB9', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_10.asm', '5ABE', 'call 0x6b2f'),
    ('seg_0AB9_10.asm', '5AC1', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5AC4', 'cwde'),
    ('seg_0AB9_10.asm', '5AC5', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5AC7', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_10.asm', '5ACB', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5ACD', 'inc ax'),
    ('seg_0AB9_10.asm', '5ACE', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5AD1', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '5AD5', 'push ds'),
    ('seg_0AB9_10.asm', '5AD6', 'push di'),
    ('seg_0AB9_10.asm', '5AD7', 'push cs'),
    ('seg_0AB9_10.asm', '5AD8', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '5ADB', 'cwde'),
    ('seg_0AB9_10.asm', '5ADC', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '5ADE', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_10.asm', '5AE1', 'cwde'),
    ('seg_0AB9_10.asm', '5AE2', 'mul dx'),
    ('seg_0AB9_10.asm', '5AE4', 'cmp ax, 0x12'),
    ('seg_0AB9_10.asm', '5AE7', 'jl 0x5b04'),
    ('seg_0AB9_10.asm', '5AE9', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_10.asm', '5AEC', 'cwde'),
    ('seg_0AB9_10.asm', '5AED', 'cdq'),
    ('seg_0AB9_10.asm', '5AEE', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '5AF0', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '5AF2', 'cmp ax, 4'),
    ('seg_0AB9_10.asm', '5AF5', 'jg 0x5b04'),
    ('seg_0AB9_10.asm', '5AF7', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5AFA', 'push ax'),
    ('seg_0AB9_10.asm', '5AFB', 'push 4'),
    ('seg_0AB9_10.asm', '5AFD', 'push 0xb'),
    ('seg_0AB9_10.asm', '5AFF', 'call 0x5902'),
    ('seg_0AB9_10.asm', '5B02', 'jmp 0x5b16'),
    ('seg_0AB9_10.asm', '5B04', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5B07', 'cwde'),
    ('seg_0AB9_10.asm', '5B08', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5B0A', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_10.asm', '5B0E', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5B10', 'push ax'),
    ('seg_0AB9_10.asm', '5B11', 'push 0xb'),
    ('seg_0AB9_10.asm', '5B13', 'call 0x57e3'),
    ('seg_0AB9_10.asm', '5B16', 'push 1'),
    ('seg_0AB9_10.asm', '5B18', 'push 0x3a'),
    ('seg_0AB9_10.asm', '5B1A', 'call 0x5996'),
    ('seg_0AB9_10.asm', '5B1D', 'leave'),
    ('seg_0AB9_10.asm', '5B1E', 'ret 2'),
    ('seg_0AB9_10.asm', '5B21', 'push bp'),
    ('seg_0AB9_10.asm', '5B22', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5B24', 'push word ptr [0xcf46]'),
    ('seg_0AB9_10.asm', '5B28', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5B2B', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5B2D', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5B30', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '5B34', 'push ds'),
    ('seg_0AB9_10.asm', '5B35', 'push di'),
    ('seg_0AB9_10.asm', '5B36', 'push cs'),
    ('seg_0AB9_10.asm', '5B37', 'call 0x207f'),
    ('seg_0AB9_10.asm', '5B3A', 'or al, al'),
    ('seg_0AB9_10.asm', '5B3C', 'je 0x5b49'),
    ('seg_0AB9_10.asm', '5B3E', 'call 0x1cd6'),
    ('seg_0AB9_10.asm', '5B41', 'push ax'),
    ('seg_0AB9_10.asm', '5B42', 'push 1'),
    ('seg_0AB9_10.asm', '5B44', 'call 0x5a81'),
    ('seg_0AB9_10.asm', '5B47', 'jmp 0x5b50'),
    ('seg_0AB9_10.asm', '5B49', 'call 0x1cd6'),
    ('seg_0AB9_10.asm', '5B4C', 'push ax'),
    ('seg_0AB9_10.asm', '5B4D', 'call 0x5ab6'),
    ('seg_0AB9_10.asm', '5B50', 'leave'),
    ('seg_0AB9_10.asm', '5B51', 'ret'),
    ('seg_0AB9_10.asm', '5CC4', 'enter 6, 0'),
    ('seg_0AB9_10.asm', '5CC8', 'mov byte ptr [bp - 5], 1'),
    ('seg_0AB9_10.asm', '5CCC', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_10.asm', '5CD1', 'jmp 0x5cd6'),
    ('seg_0AB9_10.asm', '5CD3', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '5CD6', 'push word ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '5CD9', 'call 0'),
    ('seg_0AB9_10.asm', '5CDC', 'or al, al'),
    ('seg_0AB9_10.asm', '5CDE', 'jne 0x5d0c'),
    ('seg_0AB9_10.asm', '5CE0', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5CE3', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5CE5', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '5CE8', 'je 0x5d0c'),
    ('seg_0AB9_10.asm', '5CEA', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_10.asm', '5CEE', 'push word ptr [di - 0x3311]'),
    ('seg_0AB9_10.asm', '5CF2', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5CF5', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5CF7', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5CFA', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '5CFE', 'push ds'),
    ('seg_0AB9_10.asm', '5CFF', 'push di'),
    ('seg_0AB9_10.asm', '5D00', 'push cs'),
    ('seg_0AB9_10.asm', '5D01', 'call 0x20f5'),
    ('seg_0AB9_10.asm', '5D04', 'or al, al'),
    ('seg_0AB9_10.asm', '5D06', 'je 0x5d0c'),
    ('seg_0AB9_10.asm', '5D08', 'mov byte ptr [bp - 5], 0'),
    ('seg_0AB9_10.asm', '5D0C', 'cmp word ptr [bp - 4], 0x16'),
    ('seg_0AB9_10.asm', '5D10', 'jne 0x5cd3'),
    ('seg_0AB9_10.asm', '5D12', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_10.asm', '5D15', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_10.asm', '5D18', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_10.asm', '5D1B', 'leave'),
    ('seg_0AB9_10.asm', '5D1C', 'ret 2'),
    ('seg_0AB9_01.asm', '001D', 'ret 2'),
    ('seg_0AB9_02.asm', '1536', 'ret 6'),
    ('seg_0AB9_03.asm', '19C9', 'ret'),
    ('seg_0AB9_03.asm', '1A35', 'ret 2'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_03.asm', '1CD3', 'retf 4'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_0AB9_03.asm', '1D88', 'ret'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_03.asm', '1E25', 'ret 2'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
    ('seg_0AB9_04.asm', '20C2', 'retf 6'),
    ('seg_0AB9_04.asm', '2126', 'retf 6'),
    ('seg_0AB9_04.asm', '21D4', 'retf 4'),
    ('seg_0AB9_09.asm', '57E0', 'ret 4'),
    ('seg_0AB9_11.asm', '6CCD', 'ret'),
    ('seg_0AB9_18.asm', 'BAD8', 'ret 4'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_1998_01.asm', '0228', 'retf 2'),
]
TABLE_SHA = '437cb43a30226e639b33d84533cfc3ddd970a40055b9c8c0bf7e3795cf184eb6'      # DS:A338, A339
FUZZ = [(1, 120), (2, 120), (3, 120)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
R = MODEL.RECORDS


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
    """The data table the routines index against the model's constant."""
    raw = table() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLE_SHA:
        problems.append('the table at DS:A338 changed')
    if list(raw) != list(model.TABLE):
        problems.append(f"the model's table differs from the data: {list(raw)}")
    return problems


def state(bytes_=None, words=None, blank=0):
    """The data windows: `blank` everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray([blank]) * size for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def random_state(rng):
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF
    small = lambda: rng.choice([0, 1, 2, 3, 7, 12, 21, 22, rng.randrange(0, 38)])       # an index into the 25-byte records inside the window
    for a in range(0xD56 - 3, 0xD56 + 3):
        put(a, small())
    for a in range(0xD0A4 - 3, 0xD0A4 + 3):
        put(a, small())
    put(0xD09F, small())
    put(0xD0A1, rng.choice([0, 0, small()]))
    put(0xD0B9, rng.choice([0, 0, 0, 1, 0xFF]))
    put(0xD0BD, rng.choice([0, 1]))
    put(0xD0BB, rng.choice([0, 1, 2, 3, 4, 5, 6, 255]))
    put(0xCF51, rng.choice([0, 9, 10, 11, 0xFF]))
    put(0xCF52, rng.choice([0, 0, 1]))
    for a in (0xCF46, 0xCF47):
        put(a, rng.choice([0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFF, rng.randrange(256)]))
    return {lo: bytes(raw) for lo, raw in regions.items()}


SIDE = [0, 1, 0, 1, 2, 0xFF, 0xFE]


def random_case(rng):
    """(routine, args, regions, frame, rets, ax0)."""
    name = rng.choice(NAMES)
    regions = random_state(rng)
    code = lambda: rng.choice([0, 5, 6, 7, 8, 9, 10, 11, 12, 0x107, 0x10B, 0xFF, rng.randrange(65536)])
    entry = ORACLE.ENTRIES[name][1]
    args = [rng.choice(SIDE) + 256 * rng.choice([0, 0, rng.randrange(256)]) if i == 0 else code() for i, _ in enumerate(entry)]
    if name == '57E3':
        args = [rng.choice([0, 1, 5, 21, 22, 30, 0x102, rng.randrange(0, 50)]), code()]
    elif name == '5902':
        args = [rng.choice(SIDE), rng.randrange(0, 13), code()]
    elif name == '5996':
        args = [rng.choice([0, 1, 2, 3, 0xFF, 0x80, 0x7F, rng.randrange(256)]) + 256 * rng.randrange(0, 2), code()]
    elif name == '474B':
        args = [rng.randrange(256) + 256 * rng.randrange(2), 0]
    j = rng.randrange(1, 40)
    frame = (R + 25 * j, DS, rng.randrange(0, 50))
    if name in ('406A', '474B'):
        regions = dict(regions)
        raw = bytearray(regions[0xCC00])
        raw[R + 25 * j + 7 - 0xCC00] = rng.choice([regions[0xCC00][0xD0A0 - 0xCC00], regions[0xCC00][0xD0A0 - 0xCC00], rng.randrange(256)])
        regions[0xCC00] = bytes(raw)
    value = lambda: rng.choice([0, 1, 2, 0x80, 0xFF, 0x7F, rng.randrange(256)]) + 256 * rng.randrange(256)
    rets = {k: [value() for _ in range(40)] for k in ORACLE.STUBS}
    rets['1CD6'] = [rng.choice([0, 1, 0, 1, 2, 0xFF]) + 256 * rng.randrange(256) for _ in range(40)]
    rets['1CBB'] = [rng.choice([0, 1, 0, 1, 2, 0xFF]) + 256 * rng.randrange(256) for _ in range(40)]
    rets['577F'] = [rng.choice([0, 1, 5, 11, 12, 13, 0xFFFF, 0x10, rng.randrange(0, 40)]) for _ in range(40)]
    rets['0000'] = [rng.choice([0, 0, 0, 1, 0x100, rng.randrange(65536)]) for _ in range(40)]
    return name, args, regions, frame, rets, rng.randrange(65536)


SCENE = []


def machine(name, args, regions, frame, rets, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, frame, rets, ax0)


def value_of(name, out, model=MODEL):
    """The byte a routine leaves in AL (the high byte of AX is stale), none for a procedure."""
    return out['ax'] & 0xFF if name in model.VALUES else None


def differs(want, got, name, model=MODEL):
    return ('error' in want or value_of(name, want, model) != got['value'] or want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced'])


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the value, every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, frame, rets, ax0 in cases:
        want = machine(name, args, regions, frame, rets, ax0)
        try:
            got = model.rule(name, args, regions, frame, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got["calls"]}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


F = (R + 25 * 4, DS, 9)             # the frame of the nested routines: the record 4, a byte 9
NO = {}
T = {0xD56: 5, 0xD57: 6, 0xD0A4: 7, 0xD0A5: 8, 0xD09F: 3}      # the slots of the two sides, the sides' actors, the actor


def C(claim, name, args, regions=None, frame=F, rets=NO, ax0=0xBEEF):
    return (claim, name, args, state(T) if regions is None else regions, frame, rets, ax0)


def W(**fields):
    """The ready state with some more bytes: `W(b={addr: v}, w={addr: v})`."""
    return state({**T, **fields.get('b', {})}, fields.get('w', {}))


NAMED = [   # (claim, routine, args, regions, frame, rets, ax0)
    C('4B4C: a byte of 1 to 4 at DS:D0BB gives 1 (1)', '4B4C', [0], state({0xD0BB: 1})),
    C('4B4C: 4 gives 1 (4)', '4B4C', [0], state({0xD0BB: 4})),
    C('4B4C: 0 gives 0', '4B4C', [0], state({0xD0BB: 0})),
    C('4B4C: 5 gives 0', '4B4C', [0], state({0xD0BB: 5})),
    C('43D2: with no record taken (D0A1 = 0) it does nothing and returns 0', '43D2', [0]),
    C('43D2: a taken record whose answer is negative asks 1A18(1) and, the first time, 1E14(0x43)', '43D2', [0], W(b={0xD0A1: 3}), rets={'1ECC': [0x80]}),
    C('43D2: a non-negative answer asks 1A18(0); once D0BD is set 1E14 is not asked again', '43D2', [0], W(b={0xD0A1: 3, 0xD0BD: 1}), rets={'1ECC': [5]}),
    C('406A: the record is the one aimed at and the point is 0 (CF51 < 10): its word +8 becomes the word CF46', '406A', [0],
      W(b={0xD0A0: 0x41, R + 107: 0x41}, w={0xCF46: 0x1234, 0xD0A6: 0x5678, 0xCF51: 9})),
    C('406A: CF51 of 10 or more takes the word D0A6 instead', '406A', [0], W(b={0xD0A0: 0x41, R + 107: 0x41}, w={0xCF46: 0x1234, 0xD0A6: 0x5678, 0xCF51: 10})),
    C('406A: unless the routine 0000 says the record is the kind it asks for', '406A', [0], W(b={0xD0A0: 0x41, R + 107: 0x41}, w={0xCF46: 0x1234, 0xD0A6: 0x5678, 0xCF51: 10}), rets={'0000': [1]}),
    C('406A: another record than D0A0 gives 0 and writes nothing', '406A', [0], W(b={0xD0A0: 0x42, R + 107: 0x41}, w={0xCF46: 0x1234, 0xD0A6: 0x5678})),
    C("474B: the actor becomes the record's byte +7 and the side's counter D0D7 + 10 side rises", '474B', [0x21, 0], W(b={R + 107: 12}), rets={'1CBB': [1]}),
    C('474B: while D0B9 is set the actor is the byte of the parent frame instead and no counter rises', '474B', [0x21, 0], W(b={R + 107: 12, 0xD0B9: 1, 0xD0B7: 1}), rets={'1CBB': [1]}),
    C('5CC4: no other record the stub finds returns 1', '5CC4', [0], rets={'0000': [0] * 22, '20F5': [0] * 22}),
    C("5CC4: one hit gives 0; the actor's own record and the slots 0000 names are skipped", '5CC4', [0], rets={'0000': [1] + [0] * 21, '20F5': [0, 0, 1]}),
    C('57E3 code 10: the point is (0, 28 times the answer) and the record learns it', '57E3', [4, 10], W(w={0xCF46: 0x0102}), rets={'1ECC': [3], '215D': [2], '19A0': [0x21]}),
    C('57E3 code 9: the point is the sides of the two bytes of CF46 (8 and 36 times the table)', '57E3', [4, 9], W(w={0xCF46: 0x0105}), rets={'215D': [2], '19A0': [0x21]}),
    C('57E3 code 9 with non-positive bytes steps the other way (-8, -36)', '57E3', [4, 9], W(w={0xCF46: 0x8000})),
    C('57E3 code 11: the point is the word CF46', '57E3', [4, 11], W(w={0xCF46: 0x4321})),
    C('57E3 code 8: the point is (2 times the table, -33 times the answer)', '57E3', [4, 8], W(w={0xCF46: 0x0105}), rets={'1ECC': [2]}),
    C('57E3 code 7: the point is (8 times the table, the byte CF47)', '57E3', [4, 7], W(w={0xCF46: 0x0505})),
    C("57E3 another code: the point is the record's own first word", '57E3', [4, 6], W(w={R + 100: 0x7788})),
    C('5902: the club is the managed one: the table word comes from B6BD', '5902', [1, 2, 9], W(w={0xD6E6: 0x0302}), rets={'0E7A': [1], 'B6BD': [0x1234], '577F': [4]}),
    C('5902: another club: 1455 is asked with the kind byte', '5902', [1, 2, 9], W(b={0x9F8: 0x44}), rets={'0E7A': [0], '577F': [4]}),
    C("5902: a slot of 12 or more is the side's own actor", '5902', [1, 2, 9], rets={'0E7A': [0], '577F': [12]}),
    C('5996: the counter of the side and the column rises (D0D2 + 10 side + column)', '5996', [1, 0x2D], rets={'1CD6': [1]}),
    C('5996: a negative column steps back', '5996', [0xFF, 0x2D], rets={'1CD6': [1]}),
    C('59B7: while D0B9 is set nothing happens', '59B7', [], W(b={0xD0B9: 1, 0xD0A1: 5})),
    C("59B7: the side's actor is staged with the code 7 (side 0), then 1DB7(0x2B) and 1A18", '59B7', [], rets={'1CD6': [1], '1ECC': [1], '215D': [2]}),
    C('59B7: the other side (1CD6 = 0) takes the second actor', '59B7', [], rets={'1CD6': [0], '1ECC': [0x80]}),
    C('5A06: the take-off: the side is staged with code 9, D09E keeps the actor, the counter 0x2D rises', '5A06', [], rets={'1CD6': [0, 0], '0E7A': [0], '577F': [2], '1ECC': [1]}),
    C('5A06: while D0B9 is set nothing happens', '5A06', [], W(b={0xD0B9: 1})),
    C('5A56: clears D0A1, asks 01E0(2), stages code 10 and sets D0B7', '5A56', [], rets={'1CD6': [1], '0E7A': [0], '577F': [3]}),
    C('5A81: with a flag the counter 0x3A rises', '5A81', [1, 1], rets={'1CD6': [0], '0E7A': [0], '577F': [3]}),
    C('5A81: with no flag 1DB7(0x38) is asked', '5A81', [1, 0], rets={'0E7A': [0], '577F': [3]}),
    C('5A81: while D0B9 is set nothing happens', '5A81', [1, 1], W(b={0xD0B9: 1})),
    C('5AB6: the answer times CF47 of 18 or more and CF46 within 4 stage code 11 through 5902', '5AB6', [1], W(w={0xCF46: 0x0904}), rets={'1ECC': [2], '0E7A': [0], '577F': [3]}),
    C("5AB6: a shorter reach stages code 11 through 57E3 with the side's actor", '5AB6', [1], W(w={0xCF46: 0x0904}), rets={'1ECC': [1], '0E7A': [0]}),
    C('5AB6: CF46 beyond 4 does too', '5AB6', [1], W(w={0xCF46: 0x0905}), rets={'1ECC': [2], '0E7A': [0]}),
    C('5B21: 207F true: 5A81 with the flag', '5B21', [], rets={'207F': [1], '1CD6': [1], '0E7A': [0], '577F': [3]}),
    C('5B21: 207F false: 5AB6', '5B21', [], rets={'207F': [0], '1CD6': [1], '1ECC': [1], '0E7A': [0]}),
]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for v in (0, 1, 2, 3, 4, 5, 6, 0xFF):
        cases.append(C('b', '4B4C', [0], state({0xD0BB: v}))[1:])
    for r in (0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x180):
        for done in (0, 1):
            cases.append(C('b', '43D2', [0], W(b={0xD0A1: 3, 0xD0BD: done}), rets={'1ECC': [r]})[1:])
    for count in (8, 9, 10, 11, 0x100, 0x109, 0x1FF):
        for r in (0, 1, 0x100):
            cases.append(C('b', '406A', [0], W(b={0xD0A0: 0x41, R + 107: 0x41}, w={0xCF46: 0x1234, 0xD0A6: 0x5678, 0xCF51: count}), rets={'0000': [r]})[1:])
    for first in range(1, 23):
        cases.append(C('b', '5CC4', [0], rets={'0000': [1 if i + 1 == first else 0 for i in range(22)], '20F5': [0] * 22})[1:])
        cases.append(C('b', '5CC4', [0], rets={'0000': [0] * 22, '20F5': [1 if i == first - 1 else 0 for i in range(22)]})[1:])
    for code in (5, 6, 7, 8, 9, 10, 11, 12, 0x107, 0x10A):
        for pointers in (0x0000, 0x0101, 0x8081, 0xFF7F, 0x0100, 0x0001):
            cases.append(C('b', '57E3', [4, code], W(b={0xCF50: 7, 0xCF52: 9, 0xCF53: 4, 0xD0A0: 6}, w={0xCF46: pointers}),
                           rets={'1ECC': [0xFF], '215D': [0x1FF], '19A0': [0xFFF0]})[1:])
    for side in (0, 1, 2, 0xFF, 0xFE, 0x101, 0x1FF):
        for free in (0, 1):
            cases.append(C('b', '474B', [0x121, 0], W(b={R + 107: 12, 0xD0B9: free, 0xD0D7: 255, 0xD0D2: 255, 0xD0CD: 255, 0xD0E1: 255}), rets={'1CBB': [side]})[1:])
    for slot in (0, 11, 12, 13, 0x100, 0x10B, 0x10C, 0xFFFF):
        for club in (0, 1):
            cases.append(C('b', '5902', [1, 2, 9], W(), rets={'0E7A': [club], '577F': [slot], 'B6BD': [0xABCD]})[1:])
    for reach in range(0x10, 0x14):
        for across in (3, 4, 5, 0xFC, 0xFB, 0x80):
            for r, pt in ((reach, 1), (reach // 2, 2), (reach // 3, 3)):
                cases.append(C('b', '5AB6', [1], W(b={0xCF46: across, 0xCF47: pt}), rets={'1ECC': [r], '0E7A': [0], '577F': [3]})[1:])
    for pt in (0x12, 0x11, 9, 6):
        for r in (1, 2, 3, 0xFF, 0x7F, 0x80, 0x100):
            cases.append(C('b', '5AB6', [0], W(b={0xCF46: 4, 0xCF47: pt}), rets={'1ECC': [r], '0E7A': [1], 'B6BD': [7]})[1:])
    for taken in (0, 1):
        for free in (0, 1, 0xFF):
            for name in ('59B7', '5A06', '5A81'):
                cases.append(C('b', name, [1, 1] if name == '5A81' else [], W(b={0xD0A1: taken, 0xD0B9: free}), rets={'1CD6': [taken], '1ECC': [0x7F]})[1:])
    for flag in (0, 1, 0x80, 0xFF, 0x100, 0x1FF, 0x101):
        cases.append(C('b', '5A81', [1, flag], W(), rets={'0E7A': [0], '577F': [3]})[1:])
    return cases



def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, frame, rets, ax0 in (NAMED if named is None else named):
        want = machine(name, args, regions, frame, rets, ax0)
        got = model.rule(name, args, regions, frame, rets)
        if differs(want, got, name, model):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, frame, rets, ax0 in NAMED:
        out = machine(name, args, regions, frame, rets, ax0)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'value': value_of(name, out), 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T268', 'what': 'the effects of the routines 0AB9:43D2 ... 5CC4 run as machine code from the listing bytes (digests of the data windows after, the calls to the stubbed routines)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]}, the routine gives {new["value"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T268 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the table, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
