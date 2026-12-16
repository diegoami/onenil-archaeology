#!/usr/bin/env python3
"""T266: the match engine's entity-record and pitch-map helpers (`1998:081B`, `084B`, `087B`, `0987`, `09A3`, `09E9`, `0B3F`, `0DD5`, `0E25`): the listing they are run from, the table they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T266/check.py --check       the listing (digests of the routines, every instruction of the twelve), the table, the rule against the machine code on the named calls and on seeded random
                                             records, maps, rows, globals and arguments (the value, the record, both maps, the rows, the sizes asked of `random`)
    python3 runs/T266/check.py --record      write pitch-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't266_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'pitch-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1998', '081B'): ('seg_1998_01.asm', 'b4f237c0cd1a92b954b3320363678ae6db1a15e35a5537daf137649a843cc6de', 26),
    ('1998', '084B'): ('seg_1998_01.asm', '208999a813dac125251716010d442de685dc1540fc4d47961ab1a686cb4f985e', 26),
    ('1998', '087B'): ('seg_1998_01.asm', 'ba21eae75af1cd80f8d73536d673a241bcef91c3e77b67f24e36b5726c57b41e', 69),
    ('1998', '0987'): ('seg_1998_01.asm', '240ec2e27d85f2dde5348c7033ba7cc6bf2a4badd8b089edb89f4cb23608e556', 11),
    ('1998', '09A3'): ('seg_1998_02.asm', '9b879ca70eb7a10655dd59a3c43ebc774c7743c5c7dd41a8e59c69f9d42e8d8b', 32),
    ('1998', '09E9'): ('seg_1998_02.asm', 'e9869bec313c5df55d17277fb65965c367d2cba90f3bc63e33eb34e29abcc5b5', 15),
    ('1998', '0B3F'): ('seg_1998_02.asm', '375dc1fcf7edcea80ef0ab1ec0ebace085bf4894aab5cf90c1f02632b5e9f9c7', 23),
    ('1998', '0DD5'): ('seg_1998_02.asm', '2064a45a5aa40da146dda8e74e1e11204a70d2bbd9719e28744e90cb0144e480', 30),
    ('1998', '0DAE'): ('seg_1998_02.asm', '2b77d88ebca58d6dff68cbae4514f7817482030e71ac0d093c96387025753833', 16),
    ('1998', '0E25'): ('seg_1998_02.asm', 'fe25b89fbd7d7ac4f01ad821384762b1bdfde50eba6e43d6a94a4839bd09ecf5', 102),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
}
CITED = [   # (file, address, the listing's text): every instruction of the twelve routines
    ('seg_1998_01.asm', '081B', 'enter 2, 0'),
    ('seg_1998_01.asm', '081F', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_01.asm', '0822', 'cwde'),
    ('seg_1998_01.asm', '0823', 'cdq'),
    ('seg_1998_01.asm', '0824', 'xor ax, dx'),
    ('seg_1998_01.asm', '0826', 'sub ax, dx'),
    ('seg_1998_01.asm', '0828', 'cmp ax, 9'),
    ('seg_1998_01.asm', '082B', 'jg 0x83b'),
    ('seg_1998_01.asm', '082D', 'mov al, byte ptr [bp + 7]'),
    ('seg_1998_01.asm', '0830', 'cwde'),
    ('seg_1998_01.asm', '0831', 'cdq'),
    ('seg_1998_01.asm', '0832', 'xor ax, dx'),
    ('seg_1998_01.asm', '0834', 'sub ax, dx'),
    ('seg_1998_01.asm', '0836', 'cmp ax, 0x27'),
    ('seg_1998_01.asm', '0839', 'jle 0x83f'),
    ('seg_1998_01.asm', '083B', 'mov al, 0'),
    ('seg_1998_01.asm', '083D', 'jmp 0x841'),
    ('seg_1998_01.asm', '083F', 'mov al, 1'),
    ('seg_1998_01.asm', '0841', 'mov byte ptr [bp - 1], al'),
    ('seg_1998_01.asm', '0844', 'mov al, byte ptr [bp - 1]'),
    ('seg_1998_01.asm', '0847', 'leave'),
    ('seg_1998_01.asm', '0848', 'retf 2'),
    ('seg_1998_01.asm', '084B', 'enter 2, 0'),
    ('seg_1998_01.asm', '084F', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_01.asm', '0852', 'cwde'),
    ('seg_1998_01.asm', '0853', 'cdq'),
    ('seg_1998_01.asm', '0854', 'xor ax, dx'),
    ('seg_1998_01.asm', '0856', 'sub ax, dx'),
    ('seg_1998_01.asm', '0858', 'cmp ax, 8'),
    ('seg_1998_01.asm', '085B', 'jg 0x86b'),
    ('seg_1998_01.asm', '085D', 'mov al, byte ptr [bp + 7]'),
    ('seg_1998_01.asm', '0860', 'cwde'),
    ('seg_1998_01.asm', '0861', 'cdq'),
    ('seg_1998_01.asm', '0862', 'xor ax, dx'),
    ('seg_1998_01.asm', '0864', 'sub ax, dx'),
    ('seg_1998_01.asm', '0866', 'cmp ax, 0x25'),
    ('seg_1998_01.asm', '0869', 'jle 0x86f'),
    ('seg_1998_01.asm', '086B', 'mov al, 0'),
    ('seg_1998_01.asm', '086D', 'jmp 0x871'),
    ('seg_1998_01.asm', '086F', 'mov al, 1'),
    ('seg_1998_01.asm', '0871', 'mov byte ptr [bp - 1], al'),
    ('seg_1998_01.asm', '0874', 'mov al, byte ptr [bp - 1]'),
    ('seg_1998_01.asm', '0877', 'leave'),
    ('seg_1998_01.asm', '0878', 'retf 2'),
    ('seg_1998_01.asm', '087B', 'enter 4, 0'),
    ('seg_1998_01.asm', '087F', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '0882', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1998_01.asm', '0886', 'cwde'),
    ('seg_1998_01.asm', '0887', 'shl ax, 1'),
    ('seg_1998_01.asm', '0889', 'mov dx, ax'),
    ('seg_1998_01.asm', '088B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_01.asm', '088F', 'cwde'),
    ('seg_1998_01.asm', '0890', 'imul ax, ax, 0xa0'),
    ('seg_1998_01.asm', '0894', 'les di, ptr [0xd08a]'),
    ('seg_1998_01.asm', '0898', 'add di, ax'),
    ('seg_1998_01.asm', '089A', 'add di, dx'),
    ('seg_1998_01.asm', '089C', 'lea ax, es:[di + 0x90e]'),
    ('seg_1998_01.asm', '08A1', 'mov dx, es'),
    ('seg_1998_01.asm', '08A3', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_01.asm', '08A6', 'mov word ptr [bp - 2], dx'),
    ('seg_1998_01.asm', '08A9', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '08AC', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1998_01.asm', '08B0', 'cmp ax, word ptr es:[di]'),
    ('seg_1998_01.asm', '08B3', 'je 0x90f'),
    ('seg_1998_01.asm', '08B5', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '08B8', 'cmp byte ptr es:[di + 1], 5'),
    ('seg_1998_01.asm', '08BD', 'je 0x8e7'),
    ('seg_1998_01.asm', '08BF', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '08C2', 'cmp word ptr es:[di], 0xcfe'),
    ('seg_1998_01.asm', '08C7', 'je 0x8e7'),
    ('seg_1998_01.asm', '08C9', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '08CC', 'cmp word ptr es:[di], 0xefe'),
    ('seg_1998_01.asm', '08D1', 'je 0x8e7'),
    ('seg_1998_01.asm', '08D3', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '08D6', 'cmp word ptr es:[di], 0xeaf'),
    ('seg_1998_01.asm', '08DB', 'je 0x8e7'),
    ('seg_1998_01.asm', '08DD', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '08E0', 'cmp word ptr es:[di], 0xeae'),
    ('seg_1998_01.asm', '08E5', 'jne 0x90f'),
    ('seg_1998_01.asm', '08E7', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '08EA', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1998_01.asm', '08EE', 'cwde'),
    ('seg_1998_01.asm', '08EF', 'shl ax, 1'),
    ('seg_1998_01.asm', '08F1', 'mov dx, ax'),
    ('seg_1998_01.asm', '08F3', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_01.asm', '08F7', 'cwde'),
    ('seg_1998_01.asm', '08F8', 'imul ax, ax, 0xa0'),
    ('seg_1998_01.asm', '08FC', 'les di, ptr [0xd092]'),
    ('seg_1998_01.asm', '0900', 'add di, ax'),
    ('seg_1998_01.asm', '0902', 'add di, dx'),
    ('seg_1998_01.asm', '0904', 'mov ax, word ptr es:[di + 0x90e]'),
    ('seg_1998_01.asm', '0909', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '090C', 'mov word ptr es:[di], ax'),
    ('seg_1998_01.asm', '090F', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '0912', 'mov ax, word ptr es:[di]'),
    ('seg_1998_01.asm', '0915', 'mov word ptr es:[di + 2], ax'),
    ('seg_1998_01.asm', '0919', 'mov cx, word ptr es:[di + 4]'),
    ('seg_1998_01.asm', '091D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_01.asm', '0921', 'cwde'),
    ('seg_1998_01.asm', '0922', 'shl ax, 1'),
    ('seg_1998_01.asm', '0924', 'mov dx, ax'),
    ('seg_1998_01.asm', '0926', 'mov al, byte ptr es:[di]'),
    ('seg_1998_01.asm', '0929', 'cwde'),
    ('seg_1998_01.asm', '092A', 'imul ax, ax, 0xa0'),
    ('seg_1998_01.asm', '092E', 'les di, ptr [0xd08a]'),
    ('seg_1998_01.asm', '0932', 'add di, ax'),
    ('seg_1998_01.asm', '0934', 'add di, dx'),
    ('seg_1998_01.asm', '0936', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_1998_01.asm', '093B', 'leave'),
    ('seg_1998_01.asm', '093C', 'retf 4'),
    ('seg_1998_01.asm', '0987', 'push bp'),
    ('seg_1998_01.asm', '0988', 'mov bp, sp'),
    ('seg_1998_01.asm', '098A', 'mov ax, word ptr [0xd32]'),
    ('seg_1998_01.asm', '098D', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '0990', 'mov word ptr es:[di], ax'),
    ('seg_1998_01.asm', '0993', 'mov ax, word ptr es:[di]'),
    ('seg_1998_01.asm', '0996', 'mov word ptr es:[di + 2], ax'),
    ('seg_1998_01.asm', '099A', 'mov byte ptr es:[di + 6], 0'),
    ('seg_1998_01.asm', '099F', 'leave'),
    ('seg_1998_01.asm', '09A0', 'retf 4'),
    ('seg_1998_02.asm', '09A3', 'push bp'),
    ('seg_1998_02.asm', '09A4', 'mov bp, sp'),
    ('seg_1998_02.asm', '09A6', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1998_02.asm', '09A9', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '09AC', 'mov word ptr es:[di + 4], ax'),
    ('seg_1998_02.asm', '09B0', 'cmp word ptr es:[di + 4], 0xeae'),
    ('seg_1998_02.asm', '09B6', 'mov al, 0'),
    ('seg_1998_02.asm', '09B8', 'je 0x9bb'),
    ('seg_1998_02.asm', '09BA', 'inc ax'),
    ('seg_1998_02.asm', '09BB', 'cwde'),
    ('seg_1998_02.asm', '09BC', 'mov di, ax'),
    ('seg_1998_02.asm', '09BE', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_1998_02.asm', '09C2', 'cwde'),
    ('seg_1998_02.asm', '09C3', 'mov dx, ax'),
    ('seg_1998_02.asm', '09C5', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_1998_02.asm', '09C8', 'cwde'),
    ('seg_1998_02.asm', '09C9', 'add ax, dx'),
    ('seg_1998_02.asm', '09CB', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '09CE', 'mov byte ptr es:[di + 1], al'),
    ('seg_1998_02.asm', '09D2', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '09D5', 'mov byte ptr es:[di], al'),
    ('seg_1998_02.asm', '09D8', 'cmp byte ptr [0xd074], 0'),
    ('seg_1998_02.asm', '09DD', 'jne 0x9e5'),
    ('seg_1998_02.asm', '09DF', 'push es'),
    ('seg_1998_02.asm', '09E0', 'push di'),
    ('seg_1998_02.asm', '09E1', 'push cs'),
    ('seg_1998_02.asm', '09E2', 'call 0x87b'),
    ('seg_1998_02.asm', '09E5', 'leave'),
    ('seg_1998_02.asm', '09E6', 'retf 8'),
    ('seg_1998_02.asm', '09E9', 'push bp'),
    ('seg_1998_02.asm', '09EA', 'mov bp, sp'),
    ('seg_1998_02.asm', '09EC', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '09EF', 'xor ax, ax'),
    ('seg_1998_02.asm', '09F1', 'mov word ptr es:[di + 0xb], ax'),
    ('seg_1998_02.asm', '09F5', 'mov word ptr es:[di + 4], 0xf07'),
    ('seg_1998_02.asm', '09FB', 'mov byte ptr es:[di + 0xd], 0'),
    ('seg_1998_02.asm', '0A00', 'mov byte ptr es:[di + 0xe], 0'),
    ('seg_1998_02.asm', '0A05', 'mov ax, word ptr [0xd2e]'),
    ('seg_1998_02.asm', '0A08', 'mov word ptr es:[di], ax'),
    ('seg_1998_02.asm', '0A0B', 'mov ax, word ptr es:[di]'),
    ('seg_1998_02.asm', '0A0E', 'mov word ptr es:[di + 2], ax'),
    ('seg_1998_02.asm', '0A12', 'leave'),
    ('seg_1998_02.asm', '0A13', 'retf 4'),
    ('seg_1998_02.asm', '0B3F', 'enter 2, 0'),
    ('seg_1998_02.asm', '0B43', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0B46', 'mov ax, word ptr es:[di + 7]'),
    ('seg_1998_02.asm', '0B4A', 'cdq'),
    ('seg_1998_02.asm', '0B4B', 'xor ax, dx'),
    ('seg_1998_02.asm', '0B4D', 'sub ax, dx'),
    ('seg_1998_02.asm', '0B4F', 'mov cx, ax'),
    ('seg_1998_02.asm', '0B51', 'mov ax, word ptr es:[di + 9]'),
    ('seg_1998_02.asm', '0B55', 'cdq'),
    ('seg_1998_02.asm', '0B56', 'xor ax, dx'),
    ('seg_1998_02.asm', '0B58', 'sub ax, dx'),
    ('seg_1998_02.asm', '0B5A', 'add ax, cx'),
    ('seg_1998_02.asm', '0B5C', 'cdq'),
    ('seg_1998_02.asm', '0B5D', 'mov cx, ax'),
    ('seg_1998_02.asm', '0B5F', 'mov bx, dx'),
    ('seg_1998_02.asm', '0B61', 'mov ax, word ptr es:[di + 0xb]'),
    ('seg_1998_02.asm', '0B65', 'xor dx, dx'),
    ('seg_1998_02.asm', '0B67', 'call far 26C9:0A2A'),
    ('seg_1998_02.asm', '0B6C', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '0B6F', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0B72', 'leave'),
    ('seg_1998_02.asm', '0B73', 'retf 4'),
    ('seg_1998_02.asm', '0DD5', 'enter 6, 0'),
    ('seg_1998_02.asm', '0DD9', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1998_02.asm', '0DDD', 'les di, ptr [0xd7be]'),
    ('seg_1998_02.asm', '0DE1', 'add di, ax'),
    ('seg_1998_02.asm', '0DE3', 'mov word ptr [bp - 6], di'),
    ('seg_1998_02.asm', '0DE6', 'mov word ptr [bp - 4], es'),
    ('seg_1998_02.asm', '0DE9', 'cmp byte ptr es:[di + 6], 8'),
    ('seg_1998_02.asm', '0DEE', 'jge 0xdf7'),
    ('seg_1998_02.asm', '0DF0', 'mov word ptr [bp - 2], 2'),
    ('seg_1998_02.asm', '0DF5', 'jmp 0xe1e'),
    ('seg_1998_02.asm', '0DF7', 'les di, ptr [bp - 6]'),
    ('seg_1998_02.asm', '0DFA', 'cmp byte ptr es:[di + 6], 0x10'),
    ('seg_1998_02.asm', '0DFF', 'jge 0xe08'),
    ('seg_1998_02.asm', '0E01', 'mov word ptr [bp - 2], 1'),
    ('seg_1998_02.asm', '0E06', 'jmp 0xe1e'),
    ('seg_1998_02.asm', '0E08', 'les di, ptr [bp - 6]'),
    ('seg_1998_02.asm', '0E0B', 'cmp byte ptr es:[di + 6], 0x18'),
    ('seg_1998_02.asm', '0E10', 'jge 0xe19'),
    ('seg_1998_02.asm', '0E12', 'xor ax, ax'),
    ('seg_1998_02.asm', '0E14', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '0E17', 'jmp 0xe1e'),
    ('seg_1998_02.asm', '0E19', 'mov word ptr [bp - 2], 0xffff'),
    ('seg_1998_02.asm', '0E1E', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0E21', 'leave'),
    ('seg_1998_02.asm', '0E22', 'ret 4'),
    ('seg_1998_02.asm', '0DAE', 'enter 2, 0'),
    ('seg_1998_02.asm', '0DB2', 'cmp byte ptr [bp + 6], 1'),
    ('seg_1998_02.asm', '0DB6', 'jge 0xdbe'),
    ('seg_1998_02.asm', '0DB8', 'mov byte ptr [bp + 6], 1'),
    ('seg_1998_02.asm', '0DBC', 'jmp 0xdc8'),
    ('seg_1998_02.asm', '0DBE', 'cmp byte ptr [bp + 6], 0x20'),
    ('seg_1998_02.asm', '0DC2', 'jle 0xdc8'),
    ('seg_1998_02.asm', '0DC4', 'mov byte ptr [bp + 6], 0x20'),
    ('seg_1998_02.asm', '0DC8', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_02.asm', '0DCB', 'mov byte ptr [bp - 1], al'),
    ('seg_1998_02.asm', '0DCE', 'mov al, byte ptr [bp - 1]'),
    ('seg_1998_02.asm', '0DD1', 'leave'),
    ('seg_1998_02.asm', '0DD2', 'retf 2'),
    ('seg_1998_02.asm', '0E25', 'enter 4, 0'),
    ('seg_1998_02.asm', '0E29', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_1998_02.asm', '0E2D', 'les di, ptr [0xd7be]'),
    ('seg_1998_02.asm', '0E31', 'add di, ax'),
    ('seg_1998_02.asm', '0E33', 'mov word ptr [bp - 4], di'),
    ('seg_1998_02.asm', '0E36', 'mov word ptr [bp - 2], es'),
    ('seg_1998_02.asm', '0E39', 'cmp word ptr [bp + 8], 0'),
    ('seg_1998_02.asm', '0E3D', 'jle 0xe7e'),
    ('seg_1998_02.asm', '0E3F', 'push word ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '0E42', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0E45', 'push di'),
    ('seg_1998_02.asm', '0E46', 'call 0xdd5'),
    ('seg_1998_02.asm', '0E49', 'push ax'),
    ('seg_1998_02.asm', '0E4A', 'push 2'),
    ('seg_1998_02.asm', '0E4C', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0E51', 'push ax'),
    ('seg_1998_02.asm', '0E52', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0E55', 'inc ax'),
    ('seg_1998_02.asm', '0E56', 'inc ax'),
    ('seg_1998_02.asm', '0E57', 'push ax'),
    ('seg_1998_02.asm', '0E58', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0E5D', 'mov dx, ax'),
    ('seg_1998_02.asm', '0E5F', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0E62', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_02.asm', '0E66', 'cwde'),
    ('seg_1998_02.asm', '0E67', 'add ax, dx'),
    ('seg_1998_02.asm', '0E69', 'pop dx'),
    ('seg_1998_02.asm', '0E6A', 'sub ax, dx'),
    ('seg_1998_02.asm', '0E6C', 'pop dx'),
    ('seg_1998_02.asm', '0E6D', 'add ax, dx'),
    ('seg_1998_02.asm', '0E6F', 'push ax'),
    ('seg_1998_02.asm', '0E70', 'push cs'),
    ('seg_1998_02.asm', '0E71', 'call 0xdae'),
    ('seg_1998_02.asm', '0E74', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0E77', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_02.asm', '0E7B', 'jmp 0xf02'),
    ('seg_1998_02.asm', '0E7E', 'cmp word ptr [bp + 8], 0'),
    ('seg_1998_02.asm', '0E82', 'jge 0xec2'),
    ('seg_1998_02.asm', '0E84', 'push word ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '0E87', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0E8A', 'push di'),
    ('seg_1998_02.asm', '0E8B', 'call 0xdd5'),
    ('seg_1998_02.asm', '0E8E', 'push ax'),
    ('seg_1998_02.asm', '0E8F', 'push 2'),
    ('seg_1998_02.asm', '0E91', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0E96', 'push ax'),
    ('seg_1998_02.asm', '0E97', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0E9A', 'inc ax'),
    ('seg_1998_02.asm', '0E9B', 'inc ax'),
    ('seg_1998_02.asm', '0E9C', 'push ax'),
    ('seg_1998_02.asm', '0E9D', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0EA2', 'mov dx, ax'),
    ('seg_1998_02.asm', '0EA4', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0EA7', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_02.asm', '0EAB', 'cwde'),
    ('seg_1998_02.asm', '0EAC', 'sub ax, dx'),
    ('seg_1998_02.asm', '0EAE', 'pop dx'),
    ('seg_1998_02.asm', '0EAF', 'add ax, dx'),
    ('seg_1998_02.asm', '0EB1', 'pop dx'),
    ('seg_1998_02.asm', '0EB2', 'add ax, dx'),
    ('seg_1998_02.asm', '0EB4', 'push ax'),
    ('seg_1998_02.asm', '0EB5', 'push cs'),
    ('seg_1998_02.asm', '0EB6', 'call 0xdae'),
    ('seg_1998_02.asm', '0EB9', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0EBC', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_02.asm', '0EC0', 'jmp 0xf02'),
    ('seg_1998_02.asm', '0EC2', 'push word ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '0EC5', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0EC8', 'push di'),
    ('seg_1998_02.asm', '0EC9', 'call 0xdd5'),
    ('seg_1998_02.asm', '0ECC', 'push ax'),
    ('seg_1998_02.asm', '0ECD', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0ED0', 'inc ax'),
    ('seg_1998_02.asm', '0ED1', 'inc ax'),
    ('seg_1998_02.asm', '0ED2', 'push ax'),
    ('seg_1998_02.asm', '0ED3', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0ED8', 'push ax'),
    ('seg_1998_02.asm', '0ED9', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0EDC', 'inc ax'),
    ('seg_1998_02.asm', '0EDD', 'inc ax'),
    ('seg_1998_02.asm', '0EDE', 'push ax'),
    ('seg_1998_02.asm', '0EDF', 'call far 232A:076D'),
    ('seg_1998_02.asm', '0EE4', 'mov dx, ax'),
    ('seg_1998_02.asm', '0EE6', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0EE9', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_02.asm', '0EED', 'cwde'),
    ('seg_1998_02.asm', '0EEE', 'add ax, dx'),
    ('seg_1998_02.asm', '0EF0', 'pop dx'),
    ('seg_1998_02.asm', '0EF1', 'sub ax, dx'),
    ('seg_1998_02.asm', '0EF3', 'pop dx'),
    ('seg_1998_02.asm', '0EF4', 'add ax, dx'),
    ('seg_1998_02.asm', '0EF6', 'push ax'),
    ('seg_1998_02.asm', '0EF7', 'push cs'),
    ('seg_1998_02.asm', '0EF8', 'call 0xdae'),
    ('seg_1998_02.asm', '0EFB', 'les di, ptr [bp - 4]'),
    ('seg_1998_02.asm', '0EFE', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_02.asm', '0F02', 'leave'),
    ('seg_1998_02.asm', '0F03', 'ret 8'),
    ('seg_232A_01.asm', '076D', 'enter 2, 0'),
    ('seg_232A_01.asm', '0771', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '0774', 'call far 24BC:0D01'),
    ('seg_232A_01.asm', '0779', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_01.asm', '077C', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_01.asm', '077F', 'leave'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_26C9_02.asm', '0A2A', 'cmp byte ptr [0xa52a], 2'),
    ('seg_26C9_02.asm', '0A2F', 'jb 0xa4c'),
    ('seg_26C9_02.asm', '0A31', 'shl eax, 0x10'),
    ('seg_26C9_02.asm', '0A35', 'shrd eax, edx, 0x10'),
    ('seg_26C9_02.asm', '0A3A', 'shl ecx, 0x10'),
    ('seg_26C9_02.asm', '0A3E', 'shrd ecx, ebx, 0x10'),
    ('seg_26C9_02.asm', '0A43', 'imul ecx'),
    ('seg_26C9_02.asm', '0A46', 'shld edx, eax, 0x10'),
    ('seg_26C9_02.asm', '0A4B', 'retf'),
    ('seg_26C9_02.asm', '0A4C', 'mov si, ax'),
    ('seg_26C9_02.asm', '0A4E', 'mov di, dx'),
    ('seg_26C9_02.asm', '0A50', 'mul cx'),
    ('seg_26C9_02.asm', '0A52', 'push ax'),
    ('seg_26C9_02.asm', '0A53', 'push dx'),
    ('seg_26C9_02.asm', '0A54', 'mov ax, si'),
    ('seg_26C9_02.asm', '0A56', 'mul bx'),
    ('seg_26C9_02.asm', '0A58', 'mov bx, ax'),
    ('seg_26C9_02.asm', '0A5A', 'mov ax, di'),
    ('seg_26C9_02.asm', '0A5C', 'mul cx'),
    ('seg_26C9_02.asm', '0A5E', 'mov cx, ax'),
    ('seg_26C9_02.asm', '0A60', 'pop dx'),
    ('seg_26C9_02.asm', '0A61', 'pop ax'),
    ('seg_26C9_02.asm', '0A62', 'add dx, bx'),
    ('seg_26C9_02.asm', '0A64', 'add dx, cx'),
    ('seg_26C9_02.asm', '0A66', 'retf'),
]
TABLE_SHA = '437cb43a30226e639b33d84533cfc3ddd970a40055b9c8c0bf7e3795cf184eb6'      # DS:A338, A339
FUZZ = [(1, 100), (2, 100), (3, 100)]
NAMES = list(ORACLE.ENTRIES)
TILES = [0, 0x0E05, 0xCFE, 0xEFE, 0xEAF, 0xEAE, 0xF07, 0x0501]
SPECIAL = [(0xFE, 0x0C), (0xFE, 0x0E), (0xAF, 0x0E), (0xAE, 0x0E), (1, 1), (7, 5), (0, 0)]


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
    """The data table `09A3` indexes against the model's constant."""
    raw = table() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLE_SHA:
        problems.append('the table at DS:A338 changed')
    if list(raw) != list(model.DIRECTION):
        problems.append(f'the model\'s table differs from the data: {list(raw)}')
    return problems


def put(raw, offset, pair):
    raw[offset:offset + 2] = bytes(pair)


def word_count(name):
    return sum(1 for kind in ORACLE.ENTRIES[name][2] if kind == 'w')


def random_case(rng):
    """(routine, args, record, map_a, map_b, rows, variables, draws)."""
    name = rng.choice(NAMES)
    record = bytearray(rng.randrange(256) for _ in range(32))
    record[0], record[1], record[2], record[3] = rng.randrange(0, 40), rng.randrange(0, 79), rng.randrange(0, 40), rng.randrange(0, 79)
    if rng.random() < 0.4:
        record[2:4] = record[0:2]
    map_a = bytearray(rng.choice([0, 5, 0xFE, 0x0C, 0x0E, 0xAF, 0xAE, rng.randrange(256)]) for _ in range(ORACLE.MAP_SIZE))
    map_b = bytearray(rng.randrange(256) for _ in range(ORACLE.MAP_SIZE))
    if rng.random() < 0.6:
        put(map_a, record[2] * 0xA0 + record[3] * 2 + 0x90E, rng.choice(SPECIAL))
    rows = bytes(rng.choice([0, 7, 8, 9, 15, 16, 17, 23, 24, 25, 0x7F, 0x80, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    variables = {'D074': rng.choice([0, 0, 1]), '0D32': rng.randrange(65536), '0D2E': rng.randrange(65536), 'A52A': rng.choice([0, 1, 2, 3])}
    args = [rng.choice([0, 1, 2, 3, 0x2709, 0x2809, 0x2509, 0x2609, 0xFFFF, 0x8000, rng.randrange(65536)]) for _ in range(word_count(name))]
    if name == '09A3':
        args = [rng.choice(TILES + [rng.randrange(65536)]), (rng.randrange(1, 70) << 8) + rng.randrange(0, 38)]
    if name in ('0DD5', '0E25'):
        args[0] = rng.randrange(0, 20)
    if name == '0E25':
        args[1] = rng.choice([0, 1, 0xFFFF, 0x8000, 0x7FFF, rng.randrange(65536)])
        args[2] = rng.choice([0, 1, 5, 0xFFFE, 0xFFFF, rng.randrange(65536)])
    if name == '0B3F':
        for offset in (7, 9, 0xB):
            if rng.random() < 0.4:
                record[offset:offset + 2] = bytes(rng.choice([(0, 0), (0xFF, 0xFF), (0, 0x80), (0xFF, 0x7F), (1, 0)]))
    draws = [rng.choice([0, 1, 2, 5, 0x100, 0xFFFF, rng.randrange(65536)]) for _ in range(3)]
    return name, args, bytes(record), bytes(map_a), bytes(map_b), rows, variables, draws


PITCH = []


def machine(name, args, record, map_a, map_b, rows, variables, draws):
    if not PITCH:
        PITCH.append(ORACLE.Pitch())
    return PITCH[0].run(name, args, record, map_a, map_b, rows, variables, draws)


def value_of(name, out, model=MODEL):
    """The value the routine returns: the low byte of a predicate, the word of a routine that returns one, none for a procedure."""
    if name in model.WORD:
        return out['ax']
    return out['ax'] & 0xFF if name in model.BOUNDS else None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the value, the record, both maps, the rows, the sizes `random` was asked, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED + EXTRA] + boundary_cases()
    problems = []
    for name, args, record, map_a, map_b, rows, variables, draws in cases:
        want = machine(name, args, record, map_a, map_b, rows, variables, draws)
        try:
            got = model.rule(name, args, record, map_a, map_b, rows, variables, draws)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if ('error' in want or value_of(name, want, model) != got['value'] or want['record'] != got['record'] or want['map_a'] != got['map_a'] or want['map_b'] != got['map_b']
                or want['rows'] != got['rows'] or want['asked'] != got['asked'] or not want['balanced']):
            problems.append(f'{name} {args} record {record[:8].hex()}: the routine gives {value_of(name, want, model) if "ax" in want else want} (asked {want.get("asked")}), the rule {got["value"]} (asked {got["asked"]})')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


def blank():
    return bytes(ORACLE.MAP_SIZE)


def rec(**fields):
    """An entity record of 32 bytes with the given fields (`b0`, `b2`, `w4`, ...)."""
    raw = bytearray(32)
    for k, v in fields.items():
        if k[0] == 'b':
            raw[int(k[1:], 16)] = v & 0xFF
        else:
            raw[int(k[1:], 16):int(k[1:], 16) + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return bytes(raw)


def cells(*placed):
    """A map of the given (row, col, word)."""
    raw = bytearray(ORACLE.MAP_SIZE)
    for row, col, word in placed:
        put(raw, row * 0xA0 + col * 2 + 0x90E, (word & 0xFF, word >> 8))
    return bytes(raw)


V = {'D074': 0, '0D32': 0x0A0B, '0D2E': 0x0C0D, 'A52A': 2}
ROWS = bytes(([0] * 6 + [5] + [0] * 8) * 20)
NAMED = [   # (name, routine, args, record, map_a, map_b, rows, variables, draws)
    ('the grid bounds: 9 across and 39 along are inside (081B)', '081B', [0x2709], rec(), blank(), blank(), ROWS, V, []),
    ('the grid bounds: 10 across is outside (081B)', '081B', [0x270A], rec(), blank(), blank(), ROWS, V, []),
    ('the grid bounds: 40 along is outside (081B)', '081B', [0x2809], rec(), blank(), blank(), ROWS, V, []),
    ('the narrower bounds: 8 and 37 are inside, 9 is not (084B)', '084B', [0x2508], rec(), blank(), blank(), ROWS, V, []),
    ('the narrower bounds: 9 across is outside (084B)', '084B', [0x2509], rec(), blank(), blank(), ROWS, V, []),
    ('the narrower bounds: negative values count by their size (084B)', '084B', [0xDBF8], rec(), blank(), blank(), ROWS, V, []),
    ('an entity moves: the new cell takes its tile (087B)', '087B', [], rec(b0=3, b1=4, b2=1, b3=2, w4=0x0E05), cells((1, 2, 0x0E05)), blank(), ROWS, V, []),
    ('a moved entity gives the old cell back the map beneath when it holds a free tile (087B)', '087B', [], rec(b0=3, b1=4, b2=1, b3=2, w4=0x0E05), cells((1, 2, 0xEAE)), cells((1, 2, 0x1234)), ROWS, V, []),
    ('a cell whose byte +1 is 5 is given back too (087B)', '087B', [], rec(b0=3, b1=4, b2=1, b3=2, w4=0x0E05), cells((1, 2, 0x0501)), cells((1, 2, 0x4321)), ROWS, V, []),
    ('another tile is left (087B)', '087B', [], rec(b0=3, b1=4, b2=1, b3=2, w4=0x0E05), cells((1, 2, 0x0A0B)), cells((1, 2, 0x4321)), ROWS, V, []),
    ('an entity that did not move gives nothing back (087B)', '087B', [], rec(b0=3, b1=4, b2=3, b3=4, w4=0x0E05), cells((3, 4, 0xEAE)), cells((3, 4, 0x4321)), ROWS, V, []),
    ('an entity starts at the word 0D32 (0987)', '0987', [], rec(b6=9, b0=1), blank(), blank(), ROWS, V, []),
    ('a tile other than 0EAE steps the row by +1 (09A3)', '09A3', [0x0E05, 0x0307], rec(), blank(), blank(), ROWS, {**V, 'D074': 1}, []),
    ('the tile 0EAE steps the row by -1 (09A3)', '09A3', [0x0EAE, 0x0307], rec(), blank(), blank(), ROWS, {**V, 'D074': 1}, []),
    ('with D074 = 0 the new entity is placed on the map (09A3)', '09A3', [0x0E05, 0x0307], rec(), blank(), blank(), ROWS, V, []),
    ('an entity starts with the tile 0F07 at the word 0D2E (09E9)', '09E9', [], rec(w4=1), blank(), blank(), ROWS, V, []),
    ('the weight: (|w7| + |w9|) times w11 (0B3F)', '0B3F', [], rec(w7=0xFFFD, w9=4, wb=1000), blank(), blank(), ROWS, V, []),
    ('the weight wraps to 16 bits (0B3F)', '0B3F', [], rec(w7=0x7000, w9=0x7000, wb=3), blank(), blank(), ROWS, {**V, 'A52A': 0}, []),
    ('a low rating gives 2 (0DD5)', '0DD5', [2, 0], rec(), blank(), blank(), bytes([0] * 36 + [5] + [0] * 100), V, []),
    ('a rating of 8 gives 1 (0DD5)', '0DD5', [0, 0], rec(), blank(), blank(), bytes([0] * 6 + [8] + [0] * 100), V, []),
    ('a rating of 0x18 gives -1 (0DD5)', '0DD5', [0, 0], rec(), blank(), blank(), bytes([0] * 6 + [0x18] + [0] * 100), V, []),
    ('the rating rises: the draws of 2 and of spread + 2 (0E25, sign > 0)', '0E25', [1, 1, 5, 0], rec(), blank(), blank(), ROWS, V, [1, 6]),
    ('the rating falls: the draws are taken the other way (0E25, sign < 0)', '0E25', [1, 0xFFFF, 5, 0], rec(), blank(), blank(), ROWS, V, [1, 6]),
    ('no direction: two draws of spread + 2 (0E25, sign = 0)', '0E25', [1, 0, 5, 0], rec(), blank(), blank(), ROWS, V, [1, 6]),
    ('the rating is kept between 1 and 32 (0E25)', '0E25', [1, 1, 5, 0], rec(), blank(), blank(), bytes([0] * 21 + [0x1F] + [0] * 100), V, [0, 9]),
]
EXTRA = [   # more calls checked with the rest but not kept in the record (it is immutable): boundaries
]


def boundary_cases():
    """The thresholds of the bounds tests and of the rating steps, each side of them."""
    cases = []
    for name in ('081B', '084B'):
        for along in (0, 8, 9, 10, 36, 37, 38, 39, 40, 41):
            for across in (0, 7, 8, 9, 10, 11):
                for sa, sc in ((1, 1), (-1, 1), (1, -1)):
                    cases.append((name, [((sa * along & 0xFF) << 8) + (sc * across & 0xFF)], rec(), blank(), blank(), ROWS, V, []))
    for rating in (0, 7, 8, 9, 15, 16, 17, 23, 24, 25, 0x7F, 0x80, 0xFF):
        rows = bytearray(300)
        rows[3 * 15 + 6] = rating
        cases.append(('0DD5', [3, 0], rec(), blank(), blank(), bytes(rows), V, []))
        for sign in (1, 0, 0xFFFF):
            for draws in ([0, 0], [1, 6], [0, 5], [1, 0], [0xFFFF, 0x100]):
                cases.append(('0E25', [3, sign, 4, 0], rec(), blank(), blank(), bytes(rows), V, draws))
    for rating in (1, 2, 30, 31, 32, 33):                     # the clamp 1 ... 32
        for draws in ([0, 0], [1, 6], [0, 6], [1, 0], [0, 9], [1, 9]):
            rows = bytearray(300)
            rows[3 * 15 + 6] = rating
            cases.append(('0E25', [3, 1, 5, 0], rec(), blank(), blank(), bytes(rows), V, draws))
    for w7, w9 in ((0, 0), (1, 1), (0xFFFF, 0xFFFF), (0x8000, 0), (0x7FFF, 0x7FFF), (0, 0x8000)):
        for cpu in (0, 1, 2, 3):
            cases.append(('0B3F', [], rec(w7=w7, w9=w9, wb=0xFFFF), blank(), blank(), ROWS, {**V, 'A52A': cpu}, []))
    for tile in (0xCFD, 0xCFE, 0xCFF, 0xEFD, 0xEFE, 0xEFF, 0xEAD, 0xEAE, 0xEAF, 0xEB0, 0x0401, 0x0501, 0x0601):      # `087B`: the tiles given back and their neighbours
        cases.append(('087B', [], rec(b0=3, b1=4, b2=1, b3=2, w4=0x0E05), cells((1, 2, tile)), cells((1, 2, 0x1234)), ROWS, V, []))
    for tile in (0xEAE, 0xEAF, 0, 0xFFFF):
        for hi in (0, 1, 0xFF, 0x7F, 0x80):
            cases.append(('09A3', [tile, (hi << 8) + 5], rec(), blank(), blank(), ROWS, {**V, 'D074': 1}, []))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for name, routine, args, record, map_a, map_b, rows, variables, draws in (NAMED if named is None else named):
        want = machine(routine, args, record, map_a, map_b, rows, variables, draws)
        got = model.rule(routine, args, record, map_a, map_b, rows, variables, draws)
        if (value_of(routine, want, model) != got['value'] or want['record'] != got['record'] or want['map_a'] != got['map_a'] or want['map_b'] != got['map_b']
                or want['rows'] != got['rows'] or want['asked'] != got['asked']):
            problems.append(f'{name}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    rows = []
    for name, routine, args, record, map_a, map_b, rows_, variables, draws in NAMED:
        out = machine(routine, args, record, map_a, map_b, rows_, variables, draws)
        rows.append({'claim': name, 'routine': routine, 'args': args, 'value': value_of(routine, out), 'record': out['record'][:16].hex(), 'map_a': digest(out['map_a']), 'map_b': digest(out['map_b']),
                     'rows': digest(out['rows']), 'asked': out['asked'], 'balanced': out['balanced']})
    return {'task': 'T266', 'what': 'the effects of the routines 1998:081B ... 0E25 run as machine code from the listing bytes (digests of the maps and the rows after)', 'cases': rows}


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
    print(f'T266 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the table, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
