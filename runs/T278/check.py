#!/usr/bin/env python3
"""T278: seven routines of the match engine's action loop and its set-up (`0AB9:47F1`, `4DFF`, `54E2`, `55EF`, `5FAB`, `79ED`, `7CD4`): the listing they are run from, the rule against the
machine code, the record.

    python3 runs/T278/check.py --check       the listing (digests of the routines, every instruction of the seven and the `ret` of the stubbed callees), the rule against the machine code on the
                                             named calls and on seeded random states (the scene record, the data windows, the rows the calls to the routines outside the batch, the stack)
    python3 runs/T278/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't278_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '47F1'): ('seg_0AB9_08.asm', '2a16d06d2e63622f0eabd4180e572abdad33bb6225c2f6011883afa2c7906ee0', 334),
    ('0AB9', '4DFF'): ('seg_0AB9_08.asm', '412a97ff24a972fe808baa138611346306c618ead90a049c7d644f0cafb185a4', 40),
    ('0AB9', '54E2'): ('seg_0AB9_09.asm', '3e227606d6896e41cc07c8994c51d47f03b05c23e1aee140ed960dd6ac298f8e', 117),
    ('0AB9', '55EF'): ('seg_0AB9_09.asm', '66eb4abe39faa23a8a5c44e6a35341b093c96cabaa030fa73478112bae01c4c3', 23),
    ('0AB9', '5FAB'): ('seg_0AB9_10.asm', '7d570c81bfd2c4d897eddd024badc33e413d59b2af68ee4fb19bff57d50b7fdb', 115),
    ('0AB9', '79ED'): ('seg_0AB9_13.asm', 'ba4eb9413417ccd7a3caddb4fe40d796ca4dadcd935eaad33e83f60bddf067af', 10),
    ('0AB9', '7CD4'): ('seg_0AB9_13.asm', 'd22f15839f951455b8dbb79cba2c1a6cc988f913094434a9764b8f0923072ae1', 56),
}
CITED = [   # (file, address, the listing's text): every instruction of the seven routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_08.asm', '47F1', 'enter 8, 0'),
    ('seg_0AB9_08.asm', '47F5', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_08.asm', '47FA', 'jne 0x4806'),
    ('seg_0AB9_08.asm', '47FC', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '4801', 'jne 0x4806'),
    ('seg_0AB9_08.asm', '4803', 'jmp 0x4aad'),
    ('seg_0AB9_08.asm', '4806', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4809', 'push es'),
    ('seg_0AB9_08.asm', '480A', 'push di'),
    ('seg_0AB9_08.asm', '480B', 'push cs'),
    ('seg_0AB9_08.asm', '480C', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '480F', 'or al, al'),
    ('seg_0AB9_08.asm', '4811', 'je 0x4816'),
    ('seg_0AB9_08.asm', '4813', 'jmp 0x4a98'),
    ('seg_0AB9_08.asm', '4816', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4819', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '481B', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_08.asm', '481E', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_08.asm', '4823', 'je 0x4828'),
    ('seg_0AB9_08.asm', '4825', 'jmp 0x4926'),
    ('seg_0AB9_08.asm', '4828', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '482B', 'push word ptr es:[di]'),
    ('seg_0AB9_08.asm', '482E', 'push es'),
    ('seg_0AB9_08.asm', '482F', 'push di'),
    ('seg_0AB9_08.asm', '4830', 'push cs'),
    ('seg_0AB9_08.asm', '4831', 'call 0x20f5'),
    ('seg_0AB9_08.asm', '4834', 'or al, al'),
    ('seg_0AB9_08.asm', '4836', 'jne 0x483e'),
    ('seg_0AB9_08.asm', '4838', 'mov byte ptr [bp - 7], 0xb'),
    ('seg_0AB9_08.asm', '483C', 'jmp 0x484f'),
    ('seg_0AB9_08.asm', '483E', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_08.asm', '4843', 'je 0x484b'),
    ('seg_0AB9_08.asm', '4845', 'mov byte ptr [bp - 7], 0x41'),
    ('seg_0AB9_08.asm', '4849', 'jmp 0x484f'),
    ('seg_0AB9_08.asm', '484B', 'mov byte ptr [bp - 7], 0xd'),
    ('seg_0AB9_08.asm', '484F', 'mov al, byte ptr [bp - 7]'),
    ('seg_0AB9_08.asm', '4852', 'push ax'),
    ('seg_0AB9_08.asm', '4853', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4856', 'push es'),
    ('seg_0AB9_08.asm', '4857', 'push di'),
    ('seg_0AB9_08.asm', '4858', 'push cs'),
    ('seg_0AB9_08.asm', '4859', 'call 0x1e28'),
    ('seg_0AB9_08.asm', '485C', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_08.asm', '4861', 'je 0x4896'),
    ('seg_0AB9_08.asm', '4863', 'push 0xa'),
    ('seg_0AB9_08.asm', '4865', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4868', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '486A', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '486D', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '4871', 'push ds'),
    ('seg_0AB9_08.asm', '4872', 'push di'),
    ('seg_0AB9_08.asm', '4873', 'push cs'),
    ('seg_0AB9_08.asm', '4874', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '4877', 'push ax'),
    ('seg_0AB9_08.asm', '4878', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '487D', 'push ax'),
    ('seg_0AB9_08.asm', '487E', 'push 3'),
    ('seg_0AB9_08.asm', '4880', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4883', 'push es'),
    ('seg_0AB9_08.asm', '4884', 'push di'),
    ('seg_0AB9_08.asm', '4885', 'push cs'),
    ('seg_0AB9_08.asm', '4886', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '4889', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '488B', 'push ax'),
    ('seg_0AB9_08.asm', '488C', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '4891', 'pop dx'),
    ('seg_0AB9_08.asm', '4892', 'cmp ax, dx'),
    ('seg_0AB9_08.asm', '4894', 'jg 0x48dd'),
    ('seg_0AB9_08.asm', '4896', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_08.asm', '489B', 'jne 0x48e3'),
    ('seg_0AB9_08.asm', '489D', 'push 0xe'),
    ('seg_0AB9_08.asm', '489F', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '48A2', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '48A4', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '48A7', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '48AB', 'push ds'),
    ('seg_0AB9_08.asm', '48AC', 'push di'),
    ('seg_0AB9_08.asm', '48AD', 'push cs'),
    ('seg_0AB9_08.asm', '48AE', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '48B1', 'push ax'),
    ('seg_0AB9_08.asm', '48B2', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '48B7', 'push ax'),
    ('seg_0AB9_08.asm', '48B8', 'push 2'),
    ('seg_0AB9_08.asm', '48BA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '48BD', 'push es'),
    ('seg_0AB9_08.asm', '48BE', 'push di'),
    ('seg_0AB9_08.asm', '48BF', 'push cs'),
    ('seg_0AB9_08.asm', '48C0', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '48C3', 'mov dx, ax'),
    ('seg_0AB9_08.asm', '48C5', 'cmp byte ptr [bp - 7], 0xb'),
    ('seg_0AB9_08.asm', '48C9', 'mov al, 0'),
    ('seg_0AB9_08.asm', '48CB', 'je 0x48ce'),
    ('seg_0AB9_08.asm', '48CD', 'inc ax'),
    ('seg_0AB9_08.asm', '48CE', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '48D0', 'add ax, dx'),
    ('seg_0AB9_08.asm', '48D2', 'push ax'),
    ('seg_0AB9_08.asm', '48D3', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '48D8', 'pop dx'),
    ('seg_0AB9_08.asm', '48D9', 'cmp ax, dx'),
    ('seg_0AB9_08.asm', '48DB', 'jle 0x48e3'),
    ('seg_0AB9_08.asm', '48DD', 'push bp'),
    ('seg_0AB9_08.asm', '48DE', 'call 0x4794'),
    ('seg_0AB9_08.asm', '48E1', 'jmp 0x4923'),
    ('seg_0AB9_08.asm', '48E3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '48E6', 'push es'),
    ('seg_0AB9_08.asm', '48E7', 'push di'),
    ('seg_0AB9_08.asm', '48E8', 'push cs'),
    ('seg_0AB9_08.asm', '48E9', 'call 0x3b5a'),
    ('seg_0AB9_08.asm', '48EC', 'or al, al'),
    ('seg_0AB9_08.asm', '48EE', 'je 0x490e'),
    ('seg_0AB9_08.asm', '48F0', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '48F5', 'or al, al'),
    ('seg_0AB9_08.asm', '48F7', 'je 0x4908'),
    ('seg_0AB9_08.asm', '48F9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '48FC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4900', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4902', 'push ax'),
    ('seg_0AB9_08.asm', '4903', 'call 0x6cce'),
    ('seg_0AB9_08.asm', '4906', 'jmp 0x490c'),
    ('seg_0AB9_08.asm', '4908', 'push bp'),
    ('seg_0AB9_08.asm', '4909', 'call 0x4794'),
    ('seg_0AB9_08.asm', '490C', 'jmp 0x4923'),
    ('seg_0AB9_08.asm', '490E', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_08.asm', '4913', 'jne 0x491a'),
    ('seg_0AB9_08.asm', '4915', 'push 0xc'),
    ('seg_0AB9_08.asm', '4917', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '491A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '491D', 'push es'),
    ('seg_0AB9_08.asm', '491E', 'push di'),
    ('seg_0AB9_08.asm', '491F', 'push cs'),
    ('seg_0AB9_08.asm', '4920', 'call 0x3b21'),
    ('seg_0AB9_08.asm', '4923', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '4926', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '492B', 'je 0x4934'),
    ('seg_0AB9_08.asm', '492D', 'mov word ptr [bp - 4], 5'),
    ('seg_0AB9_08.asm', '4932', 'jmp 0x4951'),
    ('seg_0AB9_08.asm', '4934', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_08.asm', '4937', 'cmp al, 5'),
    ('seg_0AB9_08.asm', '4939', 'jb 0x493f'),
    ('seg_0AB9_08.asm', '493B', 'cmp al, 7'),
    ('seg_0AB9_08.asm', '493D', 'jbe 0x4943'),
    ('seg_0AB9_08.asm', '493F', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4941', 'jmp 0x4945'),
    ('seg_0AB9_08.asm', '4943', 'mov al, 1'),
    ('seg_0AB9_08.asm', '4945', 'cwde'),
    ('seg_0AB9_08.asm', '4946', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4948', 'mov al, byte ptr [di + 0xa9a]'),
    ('seg_0AB9_08.asm', '494C', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '494E', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_08.asm', '4951', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '4956', 'jne 0x495f'),
    ('seg_0AB9_08.asm', '4958', 'xor ax, ax'),
    ('seg_0AB9_08.asm', '495A', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_08.asm', '495D', 'jmp 0x49aa'),
    ('seg_0AB9_08.asm', '495F', 'cmp byte ptr [0xd0bb], 4'),
    ('seg_0AB9_08.asm', '4964', 'jne 0x4981'),
    ('seg_0AB9_08.asm', '4966', 'push 0x16'),
    ('seg_0AB9_08.asm', '4968', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '496B', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '496D', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '4970', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '4974', 'push ds'),
    ('seg_0AB9_08.asm', '4975', 'push di'),
    ('seg_0AB9_08.asm', '4976', 'push cs'),
    ('seg_0AB9_08.asm', '4977', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '497A', 'shr ax, 1'),
    ('seg_0AB9_08.asm', '497C', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_08.asm', '497F', 'jmp 0x49aa'),
    ('seg_0AB9_08.asm', '4981', 'push 3'),
    ('seg_0AB9_08.asm', '4983', 'call far 24BC:0D1C'),
    ('seg_0AB9_08.asm', '4988', 'or al, al'),
    ('seg_0AB9_08.asm', '498A', 'jne 0x4991'),
    ('seg_0AB9_08.asm', '498C', 'jmp 0x4aad'),
    ('seg_0AB9_08.asm', '4991', 'push 0x15'),
    ('seg_0AB9_08.asm', '4993', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4996', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4998', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '499B', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '499F', 'push ds'),
    ('seg_0AB9_08.asm', '49A0', 'push di'),
    ('seg_0AB9_08.asm', '49A1', 'push cs'),
    ('seg_0AB9_08.asm', '49A2', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '49A5', 'shr ax, 1'),
    ('seg_0AB9_08.asm', '49A7', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_08.asm', '49AA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '49AD', 'push word ptr es:[di]'),
    ('seg_0AB9_08.asm', '49B0', 'push es'),
    ('seg_0AB9_08.asm', '49B1', 'push di'),
    ('seg_0AB9_08.asm', '49B2', 'push cs'),
    ('seg_0AB9_08.asm', '49B3', 'call 0x20f5'),
    ('seg_0AB9_08.asm', '49B6', 'or al, al'),
    ('seg_0AB9_08.asm', '49B8', 'jne 0x49bd'),
    ('seg_0AB9_08.asm', '49BA', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '49BD', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_08.asm', '49C2', 'je 0x4a0c'),
    ('seg_0AB9_08.asm', '49C4', 'mov di, 0xcf46'),
    ('seg_0AB9_08.asm', '49C7', 'push ds'),
    ('seg_0AB9_08.asm', '49C8', 'push di'),
    ('seg_0AB9_08.asm', '49C9', 'call far 1998:0B3F'),
    ('seg_0AB9_08.asm', '49CE', 'shl ax, 2'),
    ('seg_0AB9_08.asm', '49D1', 'push ax'),
    ('seg_0AB9_08.asm', '49D2', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '49D7', 'cdq'),
    ('seg_0AB9_08.asm', '49D8', 'mov cx, ax'),
    ('seg_0AB9_08.asm', '49DA', 'mov bx, dx'),
    ('seg_0AB9_08.asm', '49DC', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_08.asm', '49DF', 'xor dx, dx'),
    ('seg_0AB9_08.asm', '49E1', 'add ax, cx'),
    ('seg_0AB9_08.asm', '49E3', 'adc dx, bx'),
    ('seg_0AB9_08.asm', '49E5', 'push dx'),
    ('seg_0AB9_08.asm', '49E6', 'push ax'),
    ('seg_0AB9_08.asm', '49E7', 'push word ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '49EA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '49ED', 'push es'),
    ('seg_0AB9_08.asm', '49EE', 'push di'),
    ('seg_0AB9_08.asm', '49EF', 'push cs'),
    ('seg_0AB9_08.asm', '49F0', 'call 0x1ae2'),
    ('seg_0AB9_08.asm', '49F3', 'push ax'),
    ('seg_0AB9_08.asm', '49F4', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '49F9', 'cdq'),
    ('seg_0AB9_08.asm', '49FA', 'pop cx'),
    ('seg_0AB9_08.asm', '49FB', 'pop bx'),
    ('seg_0AB9_08.asm', '49FC', 'cmp dx, bx'),
    ('seg_0AB9_08.asm', '49FE', 'jg 0x4a0c'),
    ('seg_0AB9_08.asm', '4A00', 'jge 0x4a05'),
    ('seg_0AB9_08.asm', '4A02', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '4A05', 'cmp ax, cx'),
    ('seg_0AB9_08.asm', '4A07', 'ja 0x4a0c'),
    ('seg_0AB9_08.asm', '4A09', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '4A0C', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_08.asm', '4A11', 'jne 0x4a25'),
    ('seg_0AB9_08.asm', '4A13', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_08.asm', '4A16', 'cmp al, 1'),
    ('seg_0AB9_08.asm', '4A18', 'jb 0x4a25'),
    ('seg_0AB9_08.asm', '4A1A', 'cmp al, 4'),
    ('seg_0AB9_08.asm', '4A1C', 'ja 0x4a25'),
    ('seg_0AB9_08.asm', '4A1E', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4A21', 'push ax'),
    ('seg_0AB9_08.asm', '4A22', 'call 0x2cb4'),
    ('seg_0AB9_08.asm', '4A25', 'push 4'),
    ('seg_0AB9_08.asm', '4A27', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '4A2C', 'cmp ax, 1'),
    ('seg_0AB9_08.asm', '4A2F', 'jne 0x4a5f'),
    ('seg_0AB9_08.asm', '4A31', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_08.asm', '4A34', 'neg ax'),
    ('seg_0AB9_08.asm', '4A36', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_08.asm', '4A39', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_08.asm', '4A3C', 'neg ax'),
    ('seg_0AB9_08.asm', '4A3E', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_08.asm', '4A41', 'push 0'),
    ('seg_0AB9_08.asm', '4A43', 'push 1'),
    ('seg_0AB9_08.asm', '4A45', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_08.asm', '4A48', 'shr ax, 2'),
    ('seg_0AB9_08.asm', '4A4B', 'xor dx, dx'),
    ('seg_0AB9_08.asm', '4A4D', 'push dx'),
    ('seg_0AB9_08.asm', '4A4E', 'push ax'),
    ('seg_0AB9_08.asm', '4A4F', 'call far 24BC:04C0'),
    ('seg_0AB9_08.asm', '4A54', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_08.asm', '4A57', 'push 0x1e'),
    ('seg_0AB9_08.asm', '4A59', 'push bp'),
    ('seg_0AB9_08.asm', '4A5A', 'call 0x474b'),
    ('seg_0AB9_08.asm', '4A5D', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '4A5F', 'cmp ax, 2'),
    ('seg_0AB9_08.asm', '4A62', 'jne 0x4a92'),
    ('seg_0AB9_08.asm', '4A64', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '4A69', 'cwde'),
    ('seg_0AB9_08.asm', '4A6A', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4A6C', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_08.asm', '4A70', 'cwde'),
    ('seg_0AB9_08.asm', '4A71', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_08.asm', '4A74', 'push 0'),
    ('seg_0AB9_08.asm', '4A76', 'push 1'),
    ('seg_0AB9_08.asm', '4A78', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_08.asm', '4A7B', 'shr ax, 2'),
    ('seg_0AB9_08.asm', '4A7E', 'xor dx, dx'),
    ('seg_0AB9_08.asm', '4A80', 'push dx'),
    ('seg_0AB9_08.asm', '4A81', 'push ax'),
    ('seg_0AB9_08.asm', '4A82', 'call far 24BC:04C0'),
    ('seg_0AB9_08.asm', '4A87', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_08.asm', '4A8A', 'push 0x1f'),
    ('seg_0AB9_08.asm', '4A8C', 'push bp'),
    ('seg_0AB9_08.asm', '4A8D', 'call 0x474b'),
    ('seg_0AB9_08.asm', '4A90', 'jmp 0x4a96'),
    ('seg_0AB9_08.asm', '4A92', 'push bp'),
    ('seg_0AB9_08.asm', '4A93', 'call 0x4794'),
    ('seg_0AB9_08.asm', '4A96', 'jmp 0x4aad'),
    ('seg_0AB9_08.asm', '4A98', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_08.asm', '4A9D', 'jne 0x4aad'),
    ('seg_0AB9_08.asm', '4A9F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4AA2', 'push es'),
    ('seg_0AB9_08.asm', '4AA3', 'push di'),
    ('seg_0AB9_08.asm', '4AA4', 'push cs'),
    ('seg_0AB9_08.asm', '4AA5', 'call 0x6f6e'),
    ('seg_0AB9_08.asm', '4AA8', 'push 0x1c'),
    ('seg_0AB9_08.asm', '4AAA', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '4AAD', 'leave'),
    ('seg_0AB9_08.asm', '4AAE', 'retf 4'),
    ('seg_0AB9_08.asm', '4DFF', 'enter 2, 0'),
    ('seg_0AB9_08.asm', '4E03', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_08.asm', '4E08', 'jne 0x4e58'),
    ('seg_0AB9_08.asm', '4E0A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4E0D', 'cmp byte ptr es:[di + 0x13], 0xd'),
    ('seg_0AB9_08.asm', '4E12', 'je 0x4e58'),
    ('seg_0AB9_08.asm', '4E14', 'push es'),
    ('seg_0AB9_08.asm', '4E15', 'push di'),
    ('seg_0AB9_08.asm', '4E16', 'push cs'),
    ('seg_0AB9_08.asm', '4E17', 'call 0x1fb6'),
    ('seg_0AB9_08.asm', '4E1A', 'or al, al'),
    ('seg_0AB9_08.asm', '4E1C', 'je 0x4e58'),
    ('seg_0AB9_08.asm', '4E1E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4E21', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4E25', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4E27', 'push ax'),
    ('seg_0AB9_08.asm', '4E28', 'call 0'),
    ('seg_0AB9_08.asm', '4E2B', 'or al, al'),
    ('seg_0AB9_08.asm', '4E2D', 'je 0x4e3a'),
    ('seg_0AB9_08.asm', '4E2F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4E32', 'push es'),
    ('seg_0AB9_08.asm', '4E33', 'push di'),
    ('seg_0AB9_08.asm', '4E34', 'push cs'),
    ('seg_0AB9_08.asm', '4E35', 'call 0x47f1'),
    ('seg_0AB9_08.asm', '4E38', 'jmp 0x4e58'),
    ('seg_0AB9_08.asm', '4E3A', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_08.asm', '4E3F', 'jne 0x4e58'),
    ('seg_0AB9_08.asm', '4E41', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_08.asm', '4E46', 'jne 0x4e58'),
    ('seg_0AB9_08.asm', '4E48', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4E4B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4E4E', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4E52', 'je 0x4e58'),
    ('seg_0AB9_08.asm', '4E54', 'push bp'),
    ('seg_0AB9_08.asm', '4E55', 'call 0x4be5'),
    ('seg_0AB9_08.asm', '4E58', 'leave'),
    ('seg_0AB9_08.asm', '4E59', 'retf 4'),
    ('seg_0AB9_09.asm', '54E2', 'enter 8, 0'),
    ('seg_0AB9_09.asm', '54E6', 'cmp byte ptr [0xd0bb], 4'),
    ('seg_0AB9_09.asm', '54EB', 'ja 0x5505'),
    ('seg_0AB9_09.asm', '54ED', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '54F0', 'cwde'),
    ('seg_0AB9_09.asm', '54F1', 'mov di, ax'),
    ('seg_0AB9_09.asm', '54F3', 'cmp byte ptr [di - 0x2f3c], 0xf'),
    ('seg_0AB9_09.asm', '54F8', 'jne 0x5501'),
    ('seg_0AB9_09.asm', '54FA', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '54FF', 'je 0x5505'),
    ('seg_0AB9_09.asm', '5501', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5503', 'jmp 0x5507'),
    ('seg_0AB9_09.asm', '5505', 'mov al, 1'),
    ('seg_0AB9_09.asm', '5507', 'mov byte ptr [bp - 5], al'),
    ('seg_0AB9_09.asm', '550A', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_09.asm', '550E', 'jne 0x5581'),
    ('seg_0AB9_09.asm', '5510', 'push word ptr [0xd6e6]'),
    ('seg_0AB9_09.asm', '5514', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_09.asm', '5518', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_09.asm', '551B', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '551D', 'push ax'),
    ('seg_0AB9_09.asm', '551E', 'call far 1998:0273'),
    ('seg_0AB9_09.asm', '5523', 'or al, al'),
    ('seg_0AB9_09.asm', '5525', 'je 0x5581'),
    ('seg_0AB9_09.asm', '5527', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '552A', 'cwde'),
    ('seg_0AB9_09.asm', '552B', 'mov di, ax'),
    ('seg_0AB9_09.asm', '552D', 'shl di, 1'),
    ('seg_0AB9_09.asm', '552F', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_09.asm', '5533', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_09.asm', '5537', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_09.asm', '553A', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '553C', 'push ax'),
    ('seg_0AB9_09.asm', '553D', 'call far 1998:022B'),
    ('seg_0AB9_09.asm', '5542', 'push ax'),
    ('seg_0AB9_09.asm', '5543', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_09.asm', '5547', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_09.asm', '554A', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '554C', 'push ax'),
    ('seg_0AB9_09.asm', '554D', 'lea di, [bp - 8]'),
    ('seg_0AB9_09.asm', '5550', 'push ss'),
    ('seg_0AB9_09.asm', '5551', 'push di'),
    ('seg_0AB9_09.asm', '5552', 'call far 1B55:17F9'),
    ('seg_0AB9_09.asm', '5557', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '555A', 'cwde'),
    ('seg_0AB9_09.asm', '555B', 'mov di, ax'),
    ('seg_0AB9_09.asm', '555D', 'mov al, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_09.asm', '5561', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5563', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '5565', 'mov al, byte ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5568', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '556A', 'add ax, dx'),
    ('seg_0AB9_09.asm', '556C', 'cmp ax, 0xf'),
    ('seg_0AB9_09.asm', '556F', 'jne 0x5578'),
    ('seg_0AB9_09.asm', '5571', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '5576', 'je 0x557c'),
    ('seg_0AB9_09.asm', '5578', 'mov al, 0'),
    ('seg_0AB9_09.asm', '557A', 'jmp 0x557e'),
    ('seg_0AB9_09.asm', '557C', 'mov al, 1'),
    ('seg_0AB9_09.asm', '557E', 'mov byte ptr [bp - 5], al'),
    ('seg_0AB9_09.asm', '5581', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_09.asm', '5585', 'je 0x558d'),
    ('seg_0AB9_09.asm', '5587', 'push bp'),
    ('seg_0AB9_09.asm', '5588', 'call 0x537c'),
    ('seg_0AB9_09.asm', '558B', 'jmp 0x55e3'),
    ('seg_0AB9_09.asm', '558D', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '5592', 'jne 0x55d9'),
    ('seg_0AB9_09.asm', '5594', 'cmp byte ptr [0xd1c9], 0'),
    ('seg_0AB9_09.asm', '5599', 'jne 0x55d9'),
    ('seg_0AB9_09.asm', '559B', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_09.asm', '559E', 'cmp al, 3'),
    ('seg_0AB9_09.asm', '55A0', 'jb 0x55df'),
    ('seg_0AB9_09.asm', '55A2', 'cmp al, 4'),
    ('seg_0AB9_09.asm', '55A4', 'ja 0x55df'),
    ('seg_0AB9_09.asm', '55A6', 'push 0x20'),
    ('seg_0AB9_09.asm', '55A8', 'call far 232A:076D'),
    ('seg_0AB9_09.asm', '55AD', 'push ax'),
    ('seg_0AB9_09.asm', '55AE', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_09.asm', '55B1', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '55B3', 'mov di, ax'),
    ('seg_0AB9_09.asm', '55B5', 'mov al, byte ptr [di + 0xaa4]'),
    ('seg_0AB9_09.asm', '55B9', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '55BB', 'push ax'),
    ('seg_0AB9_09.asm', '55BC', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '55BF', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '55C1', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '55C4', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '55C8', 'push ds'),
    ('seg_0AB9_09.asm', '55C9', 'push di'),
    ('seg_0AB9_09.asm', '55CA', 'push cs'),
    ('seg_0AB9_09.asm', '55CB', 'call 0x1ae2'),
    ('seg_0AB9_09.asm', '55CE', 'push ax'),
    ('seg_0AB9_09.asm', '55CF', 'call far 232A:076D'),
    ('seg_0AB9_09.asm', '55D4', 'pop dx'),
    ('seg_0AB9_09.asm', '55D5', 'cmp ax, dx'),
    ('seg_0AB9_09.asm', '55D7', 'jle 0x55df'),
    ('seg_0AB9_09.asm', '55D9', 'push bp'),
    ('seg_0AB9_09.asm', '55DA', 'call 0x53d7'),
    ('seg_0AB9_09.asm', '55DD', 'jmp 0x55e3'),
    ('seg_0AB9_09.asm', '55DF', 'push bp'),
    ('seg_0AB9_09.asm', '55E0', 'call 0x537c'),
    ('seg_0AB9_09.asm', '55E3', 'mov byte ptr [0xd0b7], 0'),
    ('seg_0AB9_09.asm', '55E8', 'mov byte ptr [0xd1c9], 0'),
    ('seg_0AB9_09.asm', '55ED', 'leave'),
    ('seg_0AB9_09.asm', '55EE', 'ret'),
    ('seg_0AB9_09.asm', '55EF', 'push bp'),
    ('seg_0AB9_09.asm', '55F0', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '55F2', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '55F5', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '55F7', 'push ax'),
    ('seg_0AB9_09.asm', '55F8', 'call 0'),
    ('seg_0AB9_09.asm', '55FB', 'or al, al'),
    ('seg_0AB9_09.asm', '55FD', 'jne 0x560a'),
    ('seg_0AB9_09.asm', '55FF', 'push 3'),
    ('seg_0AB9_09.asm', '5601', 'call far 24BC:0D1C'),
    ('seg_0AB9_09.asm', '5606', 'or al, al'),
    ('seg_0AB9_09.asm', '5608', 'jne 0x560f'),
    ('seg_0AB9_09.asm', '560A', 'call 0x5a06'),
    ('seg_0AB9_09.asm', '560D', 'jmp 0x561c'),
    ('seg_0AB9_09.asm', '560F', 'mov byte ptr [0xd0bb], 0'),
    ('seg_0AB9_09.asm', '5614', 'mov byte ptr [0xd1ca], 1'),
    ('seg_0AB9_09.asm', '5619', 'call 0x54e2'),
    ('seg_0AB9_09.asm', '561C', 'leave'),
    ('seg_0AB9_09.asm', '561D', 'ret'),
    ('seg_0AB9_10.asm', '5FAB', 'enter 2, 0'),
    ('seg_0AB9_10.asm', '5FAF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5FB2', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5FB6', 'push es'),
    ('seg_0AB9_10.asm', '5FB7', 'push di'),
    ('seg_0AB9_10.asm', '5FB8', 'push cs'),
    ('seg_0AB9_10.asm', '5FB9', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5FBC', 'or al, al'),
    ('seg_0AB9_10.asm', '5FBE', 'jne 0x5fc3'),
    ('seg_0AB9_10.asm', '5FC0', 'jmp 0x60c6'),
    ('seg_0AB9_10.asm', '5FC3', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_10.asm', '5FC8', 'jne 0x5fcd'),
    ('seg_0AB9_10.asm', '5FCA', 'jmp 0x60a3'),
    ('seg_0AB9_10.asm', '5FCD', 'call 0x1cd6'),
    ('seg_0AB9_10.asm', '5FD0', 'or al, al'),
    ('seg_0AB9_10.asm', '5FD2', 'mov al, 0'),
    ('seg_0AB9_10.asm', '5FD4', 'jne 0x5fd7'),
    ('seg_0AB9_10.asm', '5FD6', 'inc ax'),
    ('seg_0AB9_10.asm', '5FD7', 'cwde'),
    ('seg_0AB9_10.asm', '5FD8', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5FDA', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_10.asm', '5FDE', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5FE0', 'inc ax'),
    ('seg_0AB9_10.asm', '5FE1', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5FE4', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_10.asm', '5FE8', 'cwde'),
    ('seg_0AB9_10.asm', '5FE9', 'cdq'),
    ('seg_0AB9_10.asm', '5FEA', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '5FEC', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '5FEE', 'cmp ax, 0x25'),
    ('seg_0AB9_10.asm', '5FF1', 'je 0x5ff6'),
    ('seg_0AB9_10.asm', '5FF3', 'jmp 0x60c6'),
    ('seg_0AB9_10.asm', '5FF6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5FF9', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5FFD', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_10.asm', '6001', 'shl ax, 3'),
    ('seg_0AB9_10.asm', '6004', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_10.asm', '6008', 'add di, ax'),
    ('seg_0AB9_10.asm', '600A', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_10.asm', '600E', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '6010', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_10.asm', '6013', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '6016', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '601A', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_10.asm', '601E', 'shl ax, 3'),
    ('seg_0AB9_10.asm', '6021', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_10.asm', '6025', 'add di, ax'),
    ('seg_0AB9_10.asm', '6027', 'mov byte ptr es:[di + 6], 1'),
    ('seg_0AB9_10.asm', '602C', 'call far 24BC:0D3F'),
    ('seg_0AB9_10.asm', '6031', 'or al, al'),
    ('seg_0AB9_10.asm', '6033', 'je 0x6074'),
    ('seg_0AB9_10.asm', '6035', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '6038', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '603C', 'push es'),
    ('seg_0AB9_10.asm', '603D', 'push di'),
    ('seg_0AB9_10.asm', '603E', 'push cs'),
    ('seg_0AB9_10.asm', '603F', 'call 0x215d'),
    ('seg_0AB9_10.asm', '6042', 'or al, al'),
    ('seg_0AB9_10.asm', '6044', 'je 0x6074'),
    ('seg_0AB9_10.asm', '6046', 'mov dl, byte ptr [bp - 2]'),
    ('seg_0AB9_10.asm', '6049', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '604C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '6050', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_10.asm', '6054', 'shl ax, 3'),
    ('seg_0AB9_10.asm', '6057', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_10.asm', '605B', 'add di, ax'),
    ('seg_0AB9_10.asm', '605D', 'mov byte ptr es:[di + 6], dl'),
    ('seg_0AB9_10.asm', '6061', 'push 0x11'),
    ('seg_0AB9_10.asm', '6063', 'push 4'),
    ('seg_0AB9_10.asm', '6065', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '6068', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '606C', 'push es'),
    ('seg_0AB9_10.asm', '606D', 'push di'),
    ('seg_0AB9_10.asm', '606E', 'push cs'),
    ('seg_0AB9_10.asm', '606F', 'call 0x2ccd'),
    ('seg_0AB9_10.asm', '6072', 'jmp 0x609c'),
    ('seg_0AB9_10.asm', '6074', 'mov dl, byte ptr [bp - 2]'),
    ('seg_0AB9_10.asm', '6077', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '607A', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '607E', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_10.asm', '6082', 'shl ax, 3'),
    ('seg_0AB9_10.asm', '6085', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_10.asm', '6089', 'add di, ax'),
    ('seg_0AB9_10.asm', '608B', 'mov byte ptr es:[di + 6], dl'),
    ('seg_0AB9_10.asm', '608F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '6092', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '6096', 'push es'),
    ('seg_0AB9_10.asm', '6097', 'push di'),
    ('seg_0AB9_10.asm', '6098', 'push cs'),
    ('seg_0AB9_10.asm', '6099', 'call 0x24eb'),
    ('seg_0AB9_10.asm', '609C', 'push 5'),
    ('seg_0AB9_10.asm', '609E', 'call 0x1c7e'),
    ('seg_0AB9_10.asm', '60A1', 'jmp 0x60c6'),
    ('seg_0AB9_10.asm', '60A3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '60A6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '60AA', 'cmp byte ptr es:[di + 0x11], 0'),
    ('seg_0AB9_10.asm', '60AF', 'jbe 0x60b7'),
    ('seg_0AB9_10.asm', '60B1', 'dec byte ptr es:[di + 0x11]'),
    ('seg_0AB9_10.asm', '60B5', 'jmp 0x60c6'),
    ('seg_0AB9_10.asm', '60B7', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_10.asm', '60BC', 'push 0x30'),
    ('seg_0AB9_10.asm', '60BE', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '60C1', 'mov byte ptr [0xd0b6], 1'),
    ('seg_0AB9_10.asm', '60C6', 'leave'),
    ('seg_0AB9_10.asm', '60C7', 'ret 2'),
    ('seg_0AB9_13.asm', '79ED', 'push bp'),
    ('seg_0AB9_13.asm', '79EE', 'mov bp, sp'),
    ('seg_0AB9_13.asm', '79F0', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_13.asm', '79F4', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_13.asm', '79F8', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '79FA', 'push ax'),
    ('seg_0AB9_13.asm', '79FB', 'call far 1998:00D6'),
    ('seg_0AB9_13.asm', '7A00', 'leave'),
    ('seg_0AB9_13.asm', '7A01', 'ret'),
    ('seg_0AB9_13.asm', '7CD4', 'enter 6, 0'),
    ('seg_0AB9_13.asm', '7CD8', 'push 0xa'),
    ('seg_0AB9_13.asm', '7CDA', 'call far 232A:076D'),
    ('seg_0AB9_13.asm', '7CDF', 'inc ax'),
    ('seg_0AB9_13.asm', '7CE0', 'mov dx, ax'),
    ('seg_0AB9_13.asm', '7CE2', 'mov al, byte ptr [0xd0c5]'),
    ('seg_0AB9_13.asm', '7CE5', 'cmp al, byte ptr [0xd0c4]'),
    ('seg_0AB9_13.asm', '7CE9', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7CEB', 'jbe 0x7cee'),
    ('seg_0AB9_13.asm', '7CED', 'inc ax'),
    ('seg_0AB9_13.asm', '7CEE', 'cwde'),
    ('seg_0AB9_13.asm', '7CEF', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7CF1', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7CF5', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7CF7', 'add ax, dx'),
    ('seg_0AB9_13.asm', '7CF9', 'push ax'),
    ('seg_0AB9_13.asm', '7CFA', 'push 3'),
    ('seg_0AB9_13.asm', '7CFC', 'call 0x57e3'),
    ('seg_0AB9_13.asm', '7CFF', 'mov byte ptr [0xd0b8], 1'),
    ('seg_0AB9_13.asm', '7D04', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '7D09', 'jmp 0x7d0e'),
    ('seg_0AB9_13.asm', '7D0B', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7D0E', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_13.asm', '7D12', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '7D16', 'push ds'),
    ('seg_0AB9_13.asm', '7D17', 'pop es'),
    ('seg_0AB9_13.asm', '7D18', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_13.asm', '7D1B', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_13.asm', '7D1E', 'push es'),
    ('seg_0AB9_13.asm', '7D1F', 'push di'),
    ('seg_0AB9_13.asm', '7D20', 'push cs'),
    ('seg_0AB9_13.asm', '7D21', 'call 0x1e4e'),
    ('seg_0AB9_13.asm', '7D24', 'or al, al'),
    ('seg_0AB9_13.asm', '7D26', 'je 0x7d30'),
    ('seg_0AB9_13.asm', '7D28', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_13.asm', '7D2B', 'mov byte ptr es:[di + 0x13], 6'),
    ('seg_0AB9_13.asm', '7D30', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_13.asm', '7D34', 'jne 0x7d0b'),
    ('seg_0AB9_13.asm', '7D36', 'call 0x4f95'),
    ('seg_0AB9_13.asm', '7D39', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7D3E', 'jne 0x7d4c'),
    ('seg_0AB9_13.asm', '7D40', 'call 0x7a02'),
    ('seg_0AB9_13.asm', '7D43', 'push 1'),
    ('seg_0AB9_13.asm', '7D45', 'call 0x1c1e'),
    ('seg_0AB9_13.asm', '7D48', 'or al, al'),
    ('seg_0AB9_13.asm', '7D4A', 'je 0x7d40'),
    ('seg_0AB9_13.asm', '7D4C', 'call far 232A:022E'),
    ('seg_0AB9_13.asm', '7D51', 'leave'),
    ('seg_0AB9_13.asm', '7D52', 'ret'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_03.asm', '1E4B', 'retf 6'),
    ('seg_0AB9_04.asm', '2126', 'retf 6'),
    ('seg_0AB9_03.asm', '1BD3', 'retf 6'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_0AB9_08.asm', '47EE', 'ret 2'),
    ('seg_0AB9_06.asm', '3BCC', 'retf 4'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_0AB9_11.asm', '6D80', 'ret 2'),
    ('seg_0AB9_06.asm', '3B57', 'retf 4'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_12.asm', '6F95', 'retf 4'),
    ('seg_1998_02.asm', '0B73', 'retf 4'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_0AB9_08.asm', '4791', 'ret 4'),
    ('seg_0AB9_05.asm', '2CCA', 'ret 2'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_24BC_02.asm', '0D3C', 'retf 2'),
    ('seg_1998_01.asm', '02DC', 'retf 4'),
    ('seg_1998_01.asm', '0270', 'retf 2'),
    ('seg_1B55_03.asm', '185A', 'retf 0xa'),
    ('seg_0AB9_09.asm', '53D4', 'ret 2'),
    ('seg_0AB9_09.asm', '54DF', 'ret 2'),
    ('seg_0AB9_01.asm', '001D', 'ret 2'),
    ('seg_0AB9_09.asm', '5A55', 'ret'),
    ('seg_0AB9_03.asm', '1FB3', 'retf 4'),
    ('seg_0AB9_04.asm', '21D4', 'retf 4'),
    ('seg_0AB9_05.asm', '2DB1', 'retf 8'),
    ('seg_0AB9_04.asm', '2502', 'retf 4'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_1998_01.asm', '00FD', 'retf 2'),
    ('seg_0AB9_09.asm', '58FF', 'ret 4'),
    ('seg_0AB9_08.asm', '5082', 'ret'),
    ('seg_0AB9_03.asm', '1C7B', 'ret 2'),
    ('seg_0AB9_13.asm', '7B7A', 'ret'),
    ('seg_232A_01.asm', '023F', 'retf'),
    ('seg_0AB9_04.asm', '1FD0', 'retf 4'),
    ('seg_0AB9_08.asm', '4DFC', 'ret 2'),
]
FUZZ = [(1, 250), (2, 250), (3, 250)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG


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


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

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


def rec(**fields):
    """A scene record of 32 bytes with the given fields (`b7`, `w0`, ...: the hexadecimal offset)."""
    raw = bytearray(32)
    for k, v in fields.items():
        if k[0] == 'b':
            raw[int(k[1:], 16)] = v & 0xFF
        else:
            raw[int(k[1:], 16):int(k[1:], 16) + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng):
    """(routine, regions, record, rows, bank, rets, ax0)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF

    def putw(a, v):
        put(a, v)
        put(a + 1, v >> 8)
    small = lambda: rng.choice([0, 1, 2, 3, 7, 12, 21, 22, rng.randrange(0, 30)])
    put(0xD56, small())
    put(0xD57, small())
    put(0xD09F, small())
    for a, choices in ((0xD0B7, [0, 1]), (0xD0B8, [0, 1]), (0xD0BB, [0, 1, 2, 3, 4, 4, 5, 6, 7, 8]), (0xCF53, [0, 1]), (0xCF54, [0, 1, 2]), (0xD0B9, [0, 0, 1]),
                        (0xD074, [0, 0, 1]), (0xD0A0, [0, 0, 3]), (0xD1CA, [0, 1]), (0xD1C9, [0, 1]), (0xD0B6, [0, 1]), (0xD0C4, [0xF, 0, 1, 5, 0xE, 0x10]), (0xD0C5, [0xF, 0, 1, 5, 0xE, 0x10]),
                        (0xCF46, [0, 1, 2, 0xFF, 0x7F, 0x80]), (0xCF47, [0, 1, 0x25, 0xDB, 0x80, 0xFF])):
        put(a, rng.choice(choices))
    putw(0xCF51, rng.choice([0, 0, 1, 4, 7, 0x100, rng.randrange(65536)]))
    record = bytearray(rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([rng.randrange(0, 30), regions[0xCC00][0xD09F - 0xCC00]])
    record[0x13] = rng.choice([0xD, 0xD, rng.randrange(256)])
    record[0x11] = rng.choice([0, 1, 2, 255])
    record[0xE:0x10] = rng.randrange(0x80).to_bytes(2, 'little')
    rows = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    bank = bytes(rng.randrange(256) for _ in range(ORACLE.BANK_SIZE))
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(40)] for k in ORACLE.STUBS}
    for k in ('1E4E', '20F5', '3B5A', '1F99', '215D', '1FB6', '0000', '0273', '0D1C'):
        rets[k] = [rng.choice([0, 1, 1]) + ah() for _ in range(40)]
    rets['1C1E'] = [rng.choice([0, 0, 1]) + ah() for _ in range(40)]
    rets['0D3F'] = [rng.choice([0, 1, 1, 0x100]) + ah() for _ in range(40)]
    rets['1CD6'] = [rng.choice([0, 1, 0, 1, 2, 0xFF, 0xFE]) + ah() for _ in range(40)]
    rets['076D'] = [rng.choice([0, 1, 2, 3, 4, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(40)]
    for k in ('1AE2', '0B3F', '04C0', '022B'):
        rets[k] = [rng.choice([0, 1, 2, 0x100, 0x8000, rng.randrange(65536)]) for _ in range(40)]
    rets['17F9'] = [rng.choice([0, 0xF, 0xE, 1, rng.randrange(256)]) for _ in range(40)]
    return name, {lo: bytes(raw) for lo, raw in regions.items()}, bytes(record), rows, bank, rets, rng.randrange(65536)


SCENE = []


def machine(name, regions, record, rows, bank, rets, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, regions, record, rows, bank, rets, ax0)


def differs(want, got):
    return 'error' in want or want['regions'] != got['regions'] or want['record'] != got['record'] or want['rows'] != got['rows'] or want['calls'] != got['calls'] or not want['balanced']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the record, every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, regions, record, rows, bank, rets, ax0 in cases:
        want = machine(name, regions, record, rows, bank, rets, ax0)
        try:
            got = model.rule(name, regions, record, rows, bank, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got):
            problems.append(f'{name}: the routine made {want.get("calls", want)}, the rule {got["calls"]}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
ROWS = bytes([0] * 22 + [9] + [0] * 100)       # the row of index 2 (8 bytes each): byte +6 is 9
T = {0xD09F: 3, 0xD56: 5, 0xD57: 6, 0xD0B7: 1, 0xA9A: 0x31, 0xA9B: 0x32}
TW = {0xCF51: 8, 0xCF4D: 0x0102, 0xCF4F: 0x0003, 0xD6E4: 0x1111, 0xD6E6: 0x2222}


def W(b=None, w=None):
    return state({**T, **(b or {})}, {**TW, **(w or {})})


def N(claim, name, record=None, regions=None, rows=ROWS, bank=bytes([7, 8, 9] + [0] * 13), rets=NO, ax0=0xBEEF):
    return (claim, name, W() if regions is None else regions, rec() if record is None else record, rows, bank, rets, ax0)


NAMED = [   # (claim, routine, regions, record, rows, bank, rets, ax0)
    N('47F1: with neither D0B7 nor D0B8 set nothing happens', '47F1', rec(b7=9), W(b={0xD0B7: 0})),
    N('47F1: 1E4E true with D0B9 clear: 6F6E(rec), 1DB7(0x1C)', '47F1', rec(b7=9), rets={'1E4E': [1]}),
    N('47F1: 1E4E true with D0B9 set: nothing', '47F1', rec(b7=9), W(b={0xD0B9: 1}), rets={'1E4E': [1]}),
    N('47F1 (CF53 clear): 20F5 false: code 0xB for 1E28; the second gamble beating the first calls 4794', '47F1', rec(w0=0x1111), W(b={0xD0B7: 1}), rets={'20F5': [0], '076D': [1, 5], '1AE2': [1, 1]}),
    N('47F1: 20F5 true with CF54 set: code 0x41, the first gamble 1AE2(0xA) against 1AE2(3) doubled', '47F1', rec(w0=0x1111), W(b={0xCF54: 1}), rets={'20F5': [1], '076D': [1, 5], '3B5A': [0]}),
    N('47F1: 20F5 true with CF54 clear: code 0xD', '47F1', rec(w0=0x1111), rets={'20F5': [1], '076D': [9, 1], '3B5A': [1], '0D3F': [1]}),
    N('47F1: the gambles lost: 3B5A true and 0D3F true: 6CCE(byte +7)', '47F1', rec(b7=9), rets={'20F5': [1], '076D': [9, 1], '3B5A': [1], '0D3F': [1]}),
    N('47F1: 3B5A true and 0D3F false: 4794', '47F1', rec(b7=9), rets={'20F5': [1], '076D': [9, 1], '3B5A': [1], '0D3F': [0]}),
    N('47F1: 3B5A false: 1DB7(0xC) when CF54 is clear, then 3B21', '47F1', rec(b7=9), rets={'20F5': [1], '076D': [9, 1], '3B5A': [0]}),
    N('47F1 (CF53 set), D0B7 clear: the reach comes from the table A9A and the base is 0; with 20F5 false nothing more', '47F1', rec(b7=9), W(b={0xD0B7: 0, 0xD0B8: 1, 0xCF53: 1}), rets={'20F5': [0]}),
    N('47F1 (CF53 set): D0BB = 4: the base is 1AE2(0x16) halved', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 4}), rets={'20F5': [1], '1AE2': [0x20, 0x10], '076D': [1, 2], '0B3F': [3]}),
    N('47F1 (CF53 set): another D0BB needs the draw 0D1C(3); its 1AE2(0x15) halved is the base', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 6}), rets={'0D1C': [1], '20F5': [1], '1AE2': [0x20, 0x10], '076D': [1, 2], '0B3F': [3]}),
    N('47F1 (CF53 set): no draw: nothing', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 6}), rets={'0D1C': [0]}),
    N('47F1 (CF53 set): the roll must beat the 32-bit bound: a draw of 1 flips CF4D, CF4F and asks 474B(0x1E)', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 4}), rets={'20F5': [1], '1AE2': [0, 0x7000], '076D': [0, 0x7FFF, 1], '0B3F': [0]}),
    N('47F1 (CF53 set): a draw of 2: CF4D := the step of 0D3F, 474B(0x1F)', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 4}), rets={'20F5': [1], '1AE2': [0, 0x7000], '076D': [0, 0x7FFF, 2], '0B3F': [0], '0D3F': [1]}),
    N('47F1 (CF53 set): another draw: 4794', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 0}, w={0xCF51: 0}), rets={'20F5': [1], '076D': [3]}),
    N('47F1 (CF53 set): with D0BB in 1 ... 4 and D0B9 clear 2CB4(1CD6) is asked first', '47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0BB: 2}, w={0xCF51: 0}), rets={'20F5': [1], '076D': [3], '1CD6': [1]}),
    N('4DFF: 1FB6 true and 0000 true: 47F1', '4DFF', rec(b7=9), W(b={0xD0B7: 0}), rets={'1FB6': [1], '0000': [1]}),
    N('4DFF: 0000 false with D0B9, D0A0 clear and another record: 4BE5', '4DFF', rec(b7=9), rets={'1FB6': [1], '0000': [0]}),
    N('4DFF: the actor\'s own record: nothing', '4DFF', rec(b7=3), rets={'1FB6': [1], '0000': [0]}),
    N('4DFF: mode 0xD: nothing', '4DFF', rec(b7=9, b13=0xD), rets={'1FB6': [1], '0000': [0]}),
    N('4DFF: D074 set: nothing', '4DFF', rec(b7=9), W(b={0xD074: 1}), rets={'1FB6': [1], '0000': [0]}),
    N('54E2: D0BB above 4 goes straight to 537C; D0B7 and D1C9 are cleared', '54E2', rec(), W(b={0xD0BB: 5, 0xD1C9: 1})),
    N('54E2: D0BB of 4 or less with D0C4[side] = 0xF and D0B9 clear: 537C', '54E2', rec(), W(b={0xD0BB: 2, 0xD0C4: 0xF, 0xD0C5: 0xF}), rets={'1CD6': [1]}),
    N('54E2: otherwise 0273 true and the byte 17F9 gives plus D0C4[side] = 0xF: 537C', '54E2', rec(), W(b={0xD0BB: 2, 0xD0C4: 0x5, 0xD0C5: 0x5}), rets={'1CD6': [1], '0273': [1], '17F9': [0xA]}),
    N('54E2: ... not 0xF: with D1CA set 53D7', '54E2', rec(), W(b={0xD0BB: 2, 0xD1CA: 1}), rets={'1CD6': [1], '0273': [1], '17F9': [0x1]}),
    N('54E2: with D0BB in 3 ... 4 and the gamble lost 537C', '54E2', rec(), W(b={0xD0BB: 3, 0xAA7: 5}), rets={'1CD6': [1], '0273': [0], '076D': [9, 1]}),
    N('54E2: with D0BB in 3 ... 4 and the gamble won 53D7', '54E2', rec(), W(b={0xD0BB: 3, 0xAA7: 5}), rets={'1CD6': [1], '0273': [0], '076D': [1, 9]}),
    N('55EF: 0000 true: 5A06', '55EF', rec(), rets={'0000': [1]}),
    N('55EF: 0000 false and the draw 0D1C(3) false: 5A06', '55EF', rec(), rets={'0000': [0], '0D1C': [0]}),
    N('55EF: 0000 false and the draw true: D0BB := 0, D1CA := 1, then 54E2 runs', '55EF', rec(), W(b={0xD0BB: 7}), rets={'0000': [0], '0D1C': [1], '1CD6': [1]}),
    N('5FAB: 1F99 false: nothing', '5FAB', rec(), W(b={0xD0B6: 1}), rets={'1F99': [0]}),
    N('5FAB: without the flag the countdown (byte +0x11) is lowered', '5FAB', rec(b11=3), W(b={0xD0B6: 0}), rets={'1F99': [1]}),
    N('5FAB: at 0: CF53 := 0, 1DB7(0x30), the flag', '5FAB', rec(), W(b={0xD0B6: 0, 0xCF53: 1}), rets={'1F99': [1]}),
    N('5FAB: with the flag, the other side\'s record at the cell (|byte +1| = 0x25): 0D3F and 215D true: 2CCD(0x11, 4), 1C7E(5)', '5FAB', rec(w0xE=2), W(b={0xD0B6: 1, 0xCCF0 + 25 * 7: 0x25}),
      rets={'1F99': [1], '1CD6': [1], '0D3F': [1], '215D': [1]}),
    N('5FAB: 215D false: 24EB, 1C7E(5); the row\'s byte is restored', '5FAB', rec(w0xE=2), W(b={0xD0B6: 1, 0xCCF0 + 25 * 7: 0xDB}), rets={'1F99': [1], '1CD6': [1], '0D3F': [1], '215D': [0]}),
    N('5FAB: another size of byte +1: nothing', '5FAB', rec(w0xE=2), W(b={0xD0B6: 1, 0xCCF0 + 25 * 7: 0x24}), rets={'1F99': [1], '1CD6': [1]}),
    N('79ED: 00D6(the bank\'s byte +2)', '79ED', rec()),
    N('7CD4: a chance of 1 ... 10 added to the slot, 57E3(.., 3), D0B8 := 1, the other records\' mode 6 where 1E4E says so, 4F95, the key wait, 022E', '7CD4', rec(), W(b={0xD0C4: 1, 0xD0C5: 2}),
      rets={'076D': [4], '1E4E': [0, 1] + [0] * 20, '1C1E': [0, 1]}),
    N('7CD4: with D074 set no key is waited for', '7CD4', rec(), W(b={0xD074: 1, 0xD0C4: 2, 0xD0C5: 1}), rets={'076D': [9], '1E4E': [1] * 22}),
]


def B(name, record=None, regions=None, rows=ROWS, bank=bytes([7, 8, 9] + [0] * 13), rets=NO):
    return N('b', name, record, regions, rows, bank, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d7 in (0, 1):
        for d8 in (0, 1):
            for e in (0, 1, 0x100):
                for free in (0, 1):
                    cases.append(B('47F1', rec(b7=9), W(b={0xD0B7: d7, 0xD0B8: d8, 0xD0B9: free}), rets={'1E4E': [e]}))
    for cf54 in (0, 1, 2):
        for hit in (0, 1, 0x100):
            for first, second in ((0, 0), (1, 0), (0, 1), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (5, 5), (0xFFFF, 0)):
                for t, c in ((0, 0), (1, 0), (1, 1), (0x100, 1)):
                    cases.append(B('47F1', rec(w0=0x1111, b7=9), W(b={0xCF54: cf54}), rets={'20F5': [hit], '076D': [first, second], '3B5A': [t], '0D3F': [c], '1AE2': [3, 4]}))
    for d7 in (0, 1):
        for d0bb in (0, 1, 4, 5, 6, 7, 8):
            for dd in (0, 1):
                for cf51 in (0, 0x100):
                    for roll, base_noise in ((0, 0), (1, 0), (0, 1), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (0xFFFF, 0xFFFF), (5, 5), (8, 0), (9, 0), (0x10, 0), (0x11, 0), (0x8010, 0x8000), (0x8011, 0x8000), (0x8012, 0x8000)):
                        for draw in (0, 1, 2, 0x101):
                            for step in (0, 1):
                                cases.append(B('47F1', rec(b7=9), W(b={0xCF53: 1, 0xD0B7: d7, 0xD0B8: 1, 0xD0BB: d0bb}, w={0xCF51: cf51}),
                                               rets={'0D1C': [dd], '20F5': [1], '1AE2': [0x20, 0x10], '0B3F': [0x4000], '076D': [base_noise, roll, draw], '0D3F': [step], '1CD6': [1]}))
    for d074 in (0, 1):
        for mode in (0xC, 0xD, 0xE):
            for fb in (0, 1, 0x100):
                for z in (0, 1, 0x100):
                    for free, tgt, b7 in ((0, 0, 9), (1, 0, 9), (0, 3, 9), (0, 0, 3)):
                        cases.append(B('4DFF', rec(b7=b7, b13=mode), W(b={0xD074: d074, 0xD0B9: free, 0xD0A0: tgt, 0xD0B7: 0}), rets={'1FB6': [fb], '0000': [z]}))
    for d0bb in (0, 2, 4, 5):
        for c4 in (0xF, 0x10, 5):
            for c5 in (0xF, 0xE, 5):
                for free in (0, 1):
                    for z in (0, 1, 0x100):
                        for byte in (0, 1, 0xA, 0xB, 0xF, 0x10, 0x10A):
                            for d1ca, d1c9 in ((0, 0), (1, 0)):
                                cases.append(B('54E2', rec(), W(b={0xD0BB: d0bb, 0xD0C4: c4, 0xD0C5: c5, 0xD0B9: free, 0xD1CA: d1ca, 0xD1C9: d1c9, 0xAA4: 3, 0xAA7: 9, 0xAA8: 9}),
                                               rets={'1CD6': [1, 0, 1], '0273': [z], '17F9': [byte], '076D': [3, 7]}))
    for d1c9 in (0, 1):
        cases.append(B('54E2', rec(), W(b={0xD0BB: 2, 0xD1C9: d1c9}), rets={'1CD6': [1], '0273': [0], '076D': [3, 7]}))
    for gamble in ((0, 0), (1, 0), (0, 1), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (5, 5)):
        for d0bb in (2, 3, 4, 5):
            cases.append(B('54E2', rec(), W(b={0xD0BB: d0bb, 0xAA4: 3, 0xAA5: 4, 0xAA6: 5, 0xAA7: 6, 0xAA8: 7}), rets={'1CD6': [1, 1, 1], '0273': [0], '076D': list(gamble), '1AE2': [4]}))
    for a in (0, 1, 0x100):
        for b in (0, 1, 0x100):
            for d0bb in (0, 3, 4):
                cases.append(B('55EF', rec(), W(b={0xD0BB: d0bb, 0xD0C4: 0xF, 0xD0C5: 0xF}), rets={'0000': [a], '0D1C': [b], '1CD6': [1]}))
    for ok in (0, 1, 0x100):
        for flag in (0, 1):
            for count in (0, 1, 2, 0xFF):
                cases.append(B('5FAB', rec(b11=count), W(b={0xD0B6: flag}), rets={'1F99': [ok]}))
    for size in (0x23, 0x24, 0x25, 0x26, 0xDA, 0xDB, 0xDC):
        for side in (0, 1, 0x100):
            for d in (0, 1, 0x100):
                for e in (0, 1, 0x100):
                    cases.append(B('5FAB', rec(w0xE=2), W(b={0xD0B6: 1, 0xCCF0 + 25 * 6: size, 0xCCF0 + 25 * 7: size}), rows=ROWS, rets={'1F99': [1], '1CD6': [side], '0D3F': [d], '215D': [e]}))
    for c4 in (0, 1, 2):
        for c5 in (0, 1, 2):
            for d074 in (0, 1):
                for chance in (0, 9, 0x100):
                    cases.append(B('7CD4', rec(), W(b={0xD0C4: c4, 0xD0C5: c5, 0xD074: d074}), rets={'076D': [chance], '1E4E': [(i % 3 == 0) + 256 * (i % 2) for i in range(22)], '1C1E': [0, 0, 0x100, 1]}))
    return cases



def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, regions, record, rows, bank, rets, ax0 in (NAMED if named is None else named):
        want = machine(name, regions, record, rows, bank, rets, ax0)
        got = model.rule(name, regions, record, rows, bank, rets)
        if differs(want, got):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, regions, record, rows, bank, rets, ax0 in NAMED:
        out = machine(name, regions, record, rows, bank, rets, ax0)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'record': out['record'].hex(),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T278', 'what': 'the effects of the routines 0AB9:561E ... 5EB3 run as machine code from the listing bytes (the scene record after, digests of the data windows, the calls to the stubbed routines)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]}, the routine gives {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T278 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
