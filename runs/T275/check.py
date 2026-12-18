#!/usr/bin/env python3
"""T275: ten routines of the match engine's action loop (`0AB9:4180`, `4218`, `4416`, `4613`, `4665`, `46D4`, `4794`, `4B6B`, `4E5C`, `537C`): the listing they are run from, the rule against the
machine code, the record.

    python3 runs/T275/check.py --check       the listing (digests of the routines, every instruction of the ten and the `ret` of the stubbed callees), the rule against the machine code on the
                                             named calls and on seeded random states (the scene record, the data windows, the calls to the routines outside the batch, the stack)
    python3 runs/T275/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't275_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '4180'): ('seg_0AB9_07.asm', '705005f932d43826f153572b65eda73fe9b245d51c18a30a45d6db33b6137b40', 69),
    ('0AB9', '4218'): ('seg_0AB9_07.asm', 'fd8847a3f17376e748f9ea60b27bbe1c682e49ac4643be341e963a3777d12bb5', 33),
    ('0AB9', '4416'): ('seg_0AB9_07.asm', '7590d1a7d7cdc9869812b37ca4b7487b18df4df370d30c4c32449408318cac90', 55),
    ('0AB9', '4613'): ('seg_0AB9_07.asm', '2843a23f774660e3402b0aaa14dab8387c9101cfca2d77b95e49a3ee76a21c40', 32),
    ('0AB9', '4665'): ('seg_0AB9_07.asm', '70b9821d24d19bbd671b7e9f0e135092c956cdd0cbfe7bbaa378b128bedefeac', 46),
    ('0AB9', '46D4'): ('seg_0AB9_08.asm', '742026fc9b38aa0f83140c0c04ae559e48c5c203643836105d6e6ae96054b234', 59),
    ('0AB9', '4794'): ('seg_0AB9_08.asm', 'a55661ac7ae4c15640ea68f65e33257cd9982a133ef1b23b7b6a3aa919236091', 47),
    ('0AB9', '4B6B'): ('seg_0AB9_08.asm', '3a9ba97e24cf154a8341ba79fa67d4a2206a8fffc304f806bb02f2280ea54d0e', 53),
    ('0AB9', '4E5C'): ('seg_0AB9_08.asm', 'f0053369fea146b95aa6f140fcfd5eb6b5c91980907bbafa8efe6acd4cb63a08', 35),
    ('0AB9', '537C'): ('seg_0AB9_09.asm', 'b1a564c6ad3a705b1addca434ea1aa47bba72658d14339a5939bb11c7783d90d', 45),
}
CITED = [   # (file, address, the listing's text): every instruction of the ten routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_07.asm', '4180', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '4184', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '4188', 'mov al, byte ptr [0xcf54]'),
    ('seg_0AB9_07.asm', '418B', 'cwde'),
    ('seg_0AB9_07.asm', '418C', 'mov di, ax'),
    ('seg_0AB9_07.asm', '418E', 'mov al, byte ptr [di + 0xa92]'),
    ('seg_0AB9_07.asm', '4192', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4194', 'push ax'),
    ('seg_0AB9_07.asm', '4195', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '4198', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '419A', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '419D', 'add di, 0xccef'),
    ('seg_0AB9_07.asm', '41A1', 'push ds'),
    ('seg_0AB9_07.asm', '41A2', 'push di'),
    ('seg_0AB9_07.asm', '41A3', 'push cs'),
    ('seg_0AB9_07.asm', '41A4', 'call 0x1ae2'),
    ('seg_0AB9_07.asm', '41A7', 'push ax'),
    ('seg_0AB9_07.asm', '41A8', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '41AD', 'push ax'),
    ('seg_0AB9_07.asm', '41AE', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '41B3', 'jne 0x41ce'),
    ('seg_0AB9_07.asm', '41B5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '41B8', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '41BC', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '41C0', 'push es'),
    ('seg_0AB9_07.asm', '41C1', 'push di'),
    ('seg_0AB9_07.asm', '41C2', 'push cs'),
    ('seg_0AB9_07.asm', '41C3', 'call 0x1f33'),
    ('seg_0AB9_07.asm', '41C6', 'or al, al'),
    ('seg_0AB9_07.asm', '41C8', 'je 0x41ce'),
    ('seg_0AB9_07.asm', '41CA', 'mov al, 0'),
    ('seg_0AB9_07.asm', '41CC', 'jmp 0x41d0'),
    ('seg_0AB9_07.asm', '41CE', 'mov al, 1'),
    ('seg_0AB9_07.asm', '41D0', 'cwde'),
    ('seg_0AB9_07.asm', '41D1', 'mov di, ax'),
    ('seg_0AB9_07.asm', '41D3', 'mov al, byte ptr [di + 0xa94]'),
    ('seg_0AB9_07.asm', '41D7', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '41D9', 'push ax'),
    ('seg_0AB9_07.asm', '41DA', 'mov al, byte ptr [0xcf54]'),
    ('seg_0AB9_07.asm', '41DD', 'cwde'),
    ('seg_0AB9_07.asm', '41DE', 'mov di, ax'),
    ('seg_0AB9_07.asm', '41E0', 'mov al, byte ptr [di + 0xa90]'),
    ('seg_0AB9_07.asm', '41E4', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '41E6', 'push ax'),
    ('seg_0AB9_07.asm', '41E7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '41EA', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '41EE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '41F2', 'push es'),
    ('seg_0AB9_07.asm', '41F3', 'push di'),
    ('seg_0AB9_07.asm', '41F4', 'push cs'),
    ('seg_0AB9_07.asm', '41F5', 'call 0x1ae2'),
    ('seg_0AB9_07.asm', '41F8', 'pop dx'),
    ('seg_0AB9_07.asm', '41F9', 'mul dx'),
    ('seg_0AB9_07.asm', '41FB', 'push ax'),
    ('seg_0AB9_07.asm', '41FC', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '4201', 'pop dx'),
    ('seg_0AB9_07.asm', '4202', 'cmp ax, dx'),
    ('seg_0AB9_07.asm', '4204', 'jle 0x4211'),
    ('seg_0AB9_07.asm', '4206', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4209', 'push di'),
    ('seg_0AB9_07.asm', '420A', 'call 0x40c3'),
    ('seg_0AB9_07.asm', '420D', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_07.asm', '4211', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '4214', 'leave'),
    ('seg_0AB9_07.asm', '4215', 'ret 2'),
    ('seg_0AB9_07.asm', '4218', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '421C', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '4220', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4223', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4227', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '422B', 'push es'),
    ('seg_0AB9_07.asm', '422C', 'push di'),
    ('seg_0AB9_07.asm', '422D', 'push cs'),
    ('seg_0AB9_07.asm', '422E', 'call 0x3b5a'),
    ('seg_0AB9_07.asm', '4231', 'or al, al'),
    ('seg_0AB9_07.asm', '4233', 'je 0x4260'),
    ('seg_0AB9_07.asm', '4235', 'call far 24BC:0D3F'),
    ('seg_0AB9_07.asm', '423A', 'or al, al'),
    ('seg_0AB9_07.asm', '423C', 'je 0x4255'),
    ('seg_0AB9_07.asm', '423E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4241', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4245', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4249', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '424D', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '424F', 'push ax'),
    ('seg_0AB9_07.asm', '4250', 'call 0x6cce'),
    ('seg_0AB9_07.asm', '4253', 'jmp 0x425c'),
    ('seg_0AB9_07.asm', '4255', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4258', 'push di'),
    ('seg_0AB9_07.asm', '4259', 'call 0x40c3'),
    ('seg_0AB9_07.asm', '425C', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_07.asm', '4260', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '4263', 'leave'),
    ('seg_0AB9_07.asm', '4264', 'ret 2'),
    ('seg_0AB9_07.asm', '4416', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '441A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '441D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4421', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '4425', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4427', 'push ax'),
    ('seg_0AB9_07.asm', '4428', 'call 0'),
    ('seg_0AB9_07.asm', '442B', 'or al, al'),
    ('seg_0AB9_07.asm', '442D', 'jne 0x447c'),
    ('seg_0AB9_07.asm', '442F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4432', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4436', 'push es'),
    ('seg_0AB9_07.asm', '4437', 'push di'),
    ('seg_0AB9_07.asm', '4438', 'push cs'),
    ('seg_0AB9_07.asm', '4439', 'call 0x1e4e'),
    ('seg_0AB9_07.asm', '443C', 'or al, al'),
    ('seg_0AB9_07.asm', '443E', 'jne 0x447c'),
    ('seg_0AB9_07.asm', '4440', 'push word ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '4444', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4447', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '444B', 'push es'),
    ('seg_0AB9_07.asm', '444C', 'push di'),
    ('seg_0AB9_07.asm', '444D', 'push cs'),
    ('seg_0AB9_07.asm', '444E', 'call 0x20f5'),
    ('seg_0AB9_07.asm', '4451', 'or al, al'),
    ('seg_0AB9_07.asm', '4453', 'je 0x447c'),
    ('seg_0AB9_07.asm', '4455', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4458', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '445C', 'push word ptr es:[di]'),
    ('seg_0AB9_07.asm', '445F', 'push es'),
    ('seg_0AB9_07.asm', '4460', 'push di'),
    ('seg_0AB9_07.asm', '4461', 'push cs'),
    ('seg_0AB9_07.asm', '4462', 'call 0x2129'),
    ('seg_0AB9_07.asm', '4465', 'or al, al'),
    ('seg_0AB9_07.asm', '4467', 'jne 0x4480'),
    ('seg_0AB9_07.asm', '4469', 'push 6'),
    ('seg_0AB9_07.asm', '446B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '446E', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4472', 'push es'),
    ('seg_0AB9_07.asm', '4473', 'push di'),
    ('seg_0AB9_07.asm', '4474', 'push cs'),
    ('seg_0AB9_07.asm', '4475', 'call 0x1a4c'),
    ('seg_0AB9_07.asm', '4478', 'or al, al'),
    ('seg_0AB9_07.asm', '447A', 'je 0x4480'),
    ('seg_0AB9_07.asm', '447C', 'mov al, 0'),
    ('seg_0AB9_07.asm', '447E', 'jmp 0x4482'),
    ('seg_0AB9_07.asm', '4480', 'mov al, 1'),
    ('seg_0AB9_07.asm', '4482', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_07.asm', '4485', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '4488', 'leave'),
    ('seg_0AB9_07.asm', '4489', 'ret 2'),
    ('seg_0AB9_07.asm', '4613', 'push bp'),
    ('seg_0AB9_07.asm', '4614', 'mov bp, sp'),
    ('seg_0AB9_07.asm', '4616', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4619', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '461D', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '461F', 'push ax'),
    ('seg_0AB9_07.asm', '4620', 'call 0'),
    ('seg_0AB9_07.asm', '4623', 'or al, al'),
    ('seg_0AB9_07.asm', '4625', 'je 0x463f'),
    ('seg_0AB9_07.asm', '4627', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_07.asm', '462C', 'je 0x463f'),
    ('seg_0AB9_07.asm', '462E', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_07.asm', '4633', 'jne 0x463f'),
    ('seg_0AB9_07.asm', '4635', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4638', 'mov byte ptr es:[di + 0x13], 5'),
    ('seg_0AB9_07.asm', '463D', 'jmp 0x4657'),
    ('seg_0AB9_07.asm', '463F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4642', 'cmp byte ptr es:[di + 0x11], 0'),
    ('seg_0AB9_07.asm', '4647', 'jbe 0x464f'),
    ('seg_0AB9_07.asm', '4649', 'dec byte ptr es:[di + 0x11]'),
    ('seg_0AB9_07.asm', '464D', 'jmp 0x4657'),
    ('seg_0AB9_07.asm', '464F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4652', 'mov byte ptr es:[di + 0x13], 5'),
    ('seg_0AB9_07.asm', '4657', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '465A', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_07.asm', '465D', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '4661', 'leave'),
    ('seg_0AB9_07.asm', '4662', 'retf 4'),
    ('seg_0AB9_07.asm', '4665', 'push bp'),
    ('seg_0AB9_07.asm', '4666', 'mov bp, sp'),
    ('seg_0AB9_07.asm', '4668', 'mov al, byte ptr [0xd0b7]'),
    ('seg_0AB9_07.asm', '466B', 'cwde'),
    ('seg_0AB9_07.asm', '466C', 'mov di, ax'),
    ('seg_0AB9_07.asm', '466E', 'mov al, byte ptr [di + 0xa98]'),
    ('seg_0AB9_07.asm', '4672', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4674', 'push ax'),
    ('seg_0AB9_07.asm', '4675', 'call far 24BC:0D1C'),
    ('seg_0AB9_07.asm', '467A', 'or al, al'),
    ('seg_0AB9_07.asm', '467C', 'je 0x46d0'),
    ('seg_0AB9_07.asm', '467E', 'cmp byte ptr [0xd0bb], 5'),
    ('seg_0AB9_07.asm', '4683', 'je 0x4694'),
    ('seg_0AB9_07.asm', '4685', 'cmp byte ptr [bp + 6], 0x1b'),
    ('seg_0AB9_07.asm', '4689', 'jne 0x4696'),
    ('seg_0AB9_07.asm', '468B', 'call far 24BC:0D3F'),
    ('seg_0AB9_07.asm', '4690', 'or al, al'),
    ('seg_0AB9_07.asm', '4692', 'je 0x4696'),
    ('seg_0AB9_07.asm', '4694', 'jmp 0x46d0'),
    ('seg_0AB9_07.asm', '4696', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_07.asm', '4699', 'neg ax'),
    ('seg_0AB9_07.asm', '469B', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_07.asm', '469E', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_07.asm', '46A1', 'neg ax'),
    ('seg_0AB9_07.asm', '46A3', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_07.asm', '46A6', 'push 0'),
    ('seg_0AB9_07.asm', '46A8', 'push 1'),
    ('seg_0AB9_07.asm', '46AA', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_07.asm', '46AD', 'shr ax, 2'),
    ('seg_0AB9_07.asm', '46B0', 'xor dx, dx'),
    ('seg_0AB9_07.asm', '46B2', 'push dx'),
    ('seg_0AB9_07.asm', '46B3', 'push ax'),
    ('seg_0AB9_07.asm', '46B4', 'call far 24BC:04C0'),
    ('seg_0AB9_07.asm', '46B9', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_07.asm', '46BC', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '46BF', 'push ax'),
    ('seg_0AB9_07.asm', '46C0', 'call 0x1db7'),
    ('seg_0AB9_07.asm', '46C3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '46C6', 'mov byte ptr ss:[di - 1], 1'),
    ('seg_0AB9_07.asm', '46CB', 'mov byte ptr [0xd0b7], 0'),
    ('seg_0AB9_07.asm', '46D0', 'leave'),
    ('seg_0AB9_07.asm', '46D1', 'ret 4'),
    ('seg_0AB9_08.asm', '46D4', 'enter 2, 0'),
    ('seg_0AB9_08.asm', '46D8', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_08.asm', '46DD', 'jne 0x46e6'),
    ('seg_0AB9_08.asm', '46DF', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '46E4', 'je 0x4746'),
    ('seg_0AB9_08.asm', '46E6', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_08.asm', '46EA', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '46ED', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '46EF', 'push ax'),
    ('seg_0AB9_08.asm', '46F0', 'call 0'),
    ('seg_0AB9_08.asm', '46F3', 'or al, al'),
    ('seg_0AB9_08.asm', '46F5', 'jne 0x46fe'),
    ('seg_0AB9_08.asm', '46F7', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_08.asm', '46FC', 'jne 0x4700'),
    ('seg_0AB9_08.asm', '46FE', 'jmp 0x4746'),
    ('seg_0AB9_08.asm', '4700', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_08.asm', '4703', 'cwde'),
    ('seg_0AB9_08.asm', '4704', 'cdq'),
    ('seg_0AB9_08.asm', '4705', 'xor ax, dx'),
    ('seg_0AB9_08.asm', '4707', 'sub ax, dx'),
    ('seg_0AB9_08.asm', '4709', 'cmp ax, 0x25'),
    ('seg_0AB9_08.asm', '470C', 'jne 0x4746'),
    ('seg_0AB9_08.asm', '470E', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_08.asm', '4711', 'cwde'),
    ('seg_0AB9_08.asm', '4712', 'cdq'),
    ('seg_0AB9_08.asm', '4713', 'xor ax, dx'),
    ('seg_0AB9_08.asm', '4715', 'sub ax, dx'),
    ('seg_0AB9_08.asm', '4717', 'cmp ax, 1'),
    ('seg_0AB9_08.asm', '471A', 'jg 0x4746'),
    ('seg_0AB9_08.asm', '471C', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_08.asm', '471F', 'cwde'),
    ('seg_0AB9_08.asm', '4720', 'cdq'),
    ('seg_0AB9_08.asm', '4721', 'xor ax, dx'),
    ('seg_0AB9_08.asm', '4723', 'sub ax, dx'),
    ('seg_0AB9_08.asm', '4725', 'or ax, ax'),
    ('seg_0AB9_08.asm', '4727', 'je 0x4738'),
    ('seg_0AB9_08.asm', '4729', 'push 4'),
    ('seg_0AB9_08.asm', '472B', 'call far 24BC:0D1C'),
    ('seg_0AB9_08.asm', '4730', 'or al, al'),
    ('seg_0AB9_08.asm', '4732', 'jne 0x4738'),
    ('seg_0AB9_08.asm', '4734', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4736', 'jmp 0x473a'),
    ('seg_0AB9_08.asm', '4738', 'mov al, 1'),
    ('seg_0AB9_08.asm', '473A', 'cwde'),
    ('seg_0AB9_08.asm', '473B', 'mov di, ax'),
    ('seg_0AB9_08.asm', '473D', 'mov al, byte ptr [di + 0xa96]'),
    ('seg_0AB9_08.asm', '4741', 'push ax'),
    ('seg_0AB9_08.asm', '4742', 'push bp'),
    ('seg_0AB9_08.asm', '4743', 'call 0x4665'),
    ('seg_0AB9_08.asm', '4746', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_08.asm', '4749', 'leave'),
    ('seg_0AB9_08.asm', '474A', 'ret'),
    ('seg_0AB9_08.asm', '4794', 'push bp'),
    ('seg_0AB9_08.asm', '4795', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '4797', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_08.asm', '479C', 'je 0x47a5'),
    ('seg_0AB9_08.asm', '479E', 'xor ax, ax'),
    ('seg_0AB9_08.asm', '47A0', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_08.asm', '47A3', 'jmp 0x47b2'),
    ('seg_0AB9_08.asm', '47A5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '47A8', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '47AC', 'push es'),
    ('seg_0AB9_08.asm', '47AD', 'push di'),
    ('seg_0AB9_08.asm', '47AE', 'push cs'),
    ('seg_0AB9_08.asm', '47AF', 'call 0x6f6e'),
    ('seg_0AB9_08.asm', '47B2', 'push 0x1d'),
    ('seg_0AB9_08.asm', '47B4', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '47B7', 'push di'),
    ('seg_0AB9_08.asm', '47B8', 'call 0x474b'),
    ('seg_0AB9_08.asm', '47BB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '47BE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '47C2', 'push word ptr es:[di]'),
    ('seg_0AB9_08.asm', '47C5', 'push es'),
    ('seg_0AB9_08.asm', '47C6', 'push di'),
    ('seg_0AB9_08.asm', '47C7', 'push cs'),
    ('seg_0AB9_08.asm', '47C8', 'call 0x20f5'),
    ('seg_0AB9_08.asm', '47CB', 'or al, al'),
    ('seg_0AB9_08.asm', '47CD', 'je 0x47de'),
    ('seg_0AB9_08.asm', '47CF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '47D2', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '47D6', 'push es'),
    ('seg_0AB9_08.asm', '47D7', 'push di'),
    ('seg_0AB9_08.asm', '47D8', 'push cs'),
    ('seg_0AB9_08.asm', '47D9', 'call 0x3b21'),
    ('seg_0AB9_08.asm', '47DC', 'jmp 0x47ed'),
    ('seg_0AB9_08.asm', '47DE', 'push 9'),
    ('seg_0AB9_08.asm', '47E0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '47E3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '47E7', 'push es'),
    ('seg_0AB9_08.asm', '47E8', 'push di'),
    ('seg_0AB9_08.asm', '47E9', 'push cs'),
    ('seg_0AB9_08.asm', '47EA', 'call 0x2faa'),
    ('seg_0AB9_08.asm', '47ED', 'leave'),
    ('seg_0AB9_08.asm', '47EE', 'ret 2'),
    ('seg_0AB9_08.asm', '4B6B', 'enter 2, 0'),
    ('seg_0AB9_08.asm', '4B6F', 'mov al, byte ptr [0xcf54]'),
    ('seg_0AB9_08.asm', '4B72', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_08.asm', '4B75', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4B78', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_08.asm', '4B7C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4B80', 'push es'),
    ('seg_0AB9_08.asm', '4B81', 'push di'),
    ('seg_0AB9_08.asm', '4B82', 'push cs'),
    ('seg_0AB9_08.asm', '4B83', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4B86', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_08.asm', '4B89', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_08.asm', '4B8D', 'je 0x4bad'),
    ('seg_0AB9_08.asm', '4B8F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4B92', 'push di'),
    ('seg_0AB9_08.asm', '4B93', 'call 0x4b4c'),
    ('seg_0AB9_08.asm', '4B96', 'or al, al'),
    ('seg_0AB9_08.asm', '4B98', 'jne 0x4bad'),
    ('seg_0AB9_08.asm', '4B9A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4B9D', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_08.asm', '4BA1', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4BA5', 'push es'),
    ('seg_0AB9_08.asm', '4BA6', 'push di'),
    ('seg_0AB9_08.asm', '4BA7', 'push cs'),
    ('seg_0AB9_08.asm', '4BA8', 'call 0x4b14'),
    ('seg_0AB9_08.asm', '4BAB', 'jmp 0x4be1'),
    ('seg_0AB9_08.asm', '4BAD', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4BB0', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_08.asm', '4BB4', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4BB8', 'push es'),
    ('seg_0AB9_08.asm', '4BB9', 'push di'),
    ('seg_0AB9_08.asm', '4BBA', 'push cs'),
    ('seg_0AB9_08.asm', '4BBB', 'call 0x4ab1'),
    ('seg_0AB9_08.asm', '4BBE', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_08.asm', '4BC2', 'je 0x4bcb'),
    ('seg_0AB9_08.asm', '4BC4', 'push 0x20'),
    ('seg_0AB9_08.asm', '4BC6', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '4BC9', 'jmp 0x4bd9'),
    ('seg_0AB9_08.asm', '4BCB', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_08.asm', '4BCE', 'cwde'),
    ('seg_0AB9_08.asm', '4BCF', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4BD1', 'mov al, byte ptr [di + 0xaa2]'),
    ('seg_0AB9_08.asm', '4BD5', 'push ax'),
    ('seg_0AB9_08.asm', '4BD6', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '4BD9', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '4BDE', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_08.asm', '4BE1', 'leave'),
    ('seg_0AB9_08.asm', '4BE2', 'ret 2'),
    ('seg_0AB9_08.asm', '4E5C', 'push bp'),
    ('seg_0AB9_08.asm', '4E5D', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '4E5F', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_08.asm', '4E64', 'call 0x6b2f'),
    ('seg_0AB9_08.asm', '4E67', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_08.asm', '4E6C', 'je 0x4e82'),
    ('seg_0AB9_08.asm', '4E6E', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4E71', 'cwde'),
    ('seg_0AB9_08.asm', '4E72', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4E74', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_08.asm', '4E78', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4E7A', 'add ax, 0xa'),
    ('seg_0AB9_08.asm', '4E7D', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_08.asm', '4E80', 'jmp 0x4e9b'),
    ('seg_0AB9_08.asm', '4E82', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4E85', 'or al, al'),
    ('seg_0AB9_08.asm', '4E87', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4E89', 'jne 0x4e8c'),
    ('seg_0AB9_08.asm', '4E8B', 'inc ax'),
    ('seg_0AB9_08.asm', '4E8C', 'cwde'),
    ('seg_0AB9_08.asm', '4E8D', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4E8F', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_08.asm', '4E93', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4E95', 'add ax, 0xa'),
    ('seg_0AB9_08.asm', '4E98', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_08.asm', '4E9B', 'mov byte ptr [0xd1ca], 0'),
    ('seg_0AB9_08.asm', '4EA0', 'call 0x1d3a'),
    ('seg_0AB9_08.asm', '4EA3', 'push 1'),
    ('seg_0AB9_08.asm', '4EA5', 'call 0x1c7e'),
    ('seg_0AB9_08.asm', '4EA8', 'leave'),
    ('seg_0AB9_08.asm', '4EA9', 'ret'),
    ('seg_0AB9_09.asm', '537C', 'push bp'),
    ('seg_0AB9_09.asm', '537D', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '537F', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_09.asm', '5384', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5386', 'jle 0x5389'),
    ('seg_0AB9_09.asm', '5388', 'inc ax'),
    ('seg_0AB9_09.asm', '5389', 'cwde'),
    ('seg_0AB9_09.asm', '538A', 'mov di, ax'),
    ('seg_0AB9_09.asm', '538C', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '5390', 'cwde'),
    ('seg_0AB9_09.asm', '5391', 'imul ax, ax, 0x27'),
    ('seg_0AB9_09.asm', '5394', 'mov byte ptr [0xcf47], al'),
    ('seg_0AB9_09.asm', '5397', 'cmp byte ptr [0xcf46], 0'),
    ('seg_0AB9_09.asm', '539C', 'jne 0x53a5'),
    ('seg_0AB9_09.asm', '539E', 'push 0x28'),
    ('seg_0AB9_09.asm', '53A0', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '53A3', 'jmp 0x53aa'),
    ('seg_0AB9_09.asm', '53A5', 'push 0x29'),
    ('seg_0AB9_09.asm', '53A7', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '53AA', 'mov word ptr [0xd0be], 0x14'),
    ('seg_0AB9_09.asm', '53B0', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_09.asm', '53B5', 'je 0x53be'),
    ('seg_0AB9_09.asm', '53B7', 'call 0x6d83'),
    ('seg_0AB9_09.asm', '53BA', 'or al, al'),
    ('seg_0AB9_09.asm', '53BC', 'je 0x53d0'),
    ('seg_0AB9_09.asm', '53BE', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '53C1', 'or al, al'),
    ('seg_0AB9_09.asm', '53C3', 'mov al, 0'),
    ('seg_0AB9_09.asm', '53C5', 'jne 0x53c8'),
    ('seg_0AB9_09.asm', '53C7', 'inc ax'),
    ('seg_0AB9_09.asm', '53C8', 'push ax'),
    ('seg_0AB9_09.asm', '53C9', 'push 0'),
    ('seg_0AB9_09.asm', '53CB', 'call 0x5a81'),
    ('seg_0AB9_09.asm', '53CE', 'jmp 0x53d3'),
    ('seg_0AB9_09.asm', '53D0', 'call 0x6dc0'),
    ('seg_0AB9_09.asm', '53D3', 'leave'),
    ('seg_0AB9_09.asm', '53D4', 'ret 2'),
    ('seg_0AB9_01.asm', '001D', 'ret 2'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_04.asm', '2126', 'retf 6'),
    ('seg_0AB9_04.asm', '215A', 'retf 6'),
    ('seg_0AB9_03.asm', '1ADF', 'retf 6'),
    ('seg_0AB9_03.asm', '1BD3', 'retf 6'),
    ('seg_0AB9_03.asm', '1F5B', 'retf 4'),
    ('seg_0AB9_07.asm', '417D', 'ret 2'),
    ('seg_0AB9_06.asm', '3BCC', 'retf 4'),
    ('seg_0AB9_11.asm', '6D80', 'ret 2'),
    ('seg_0AB9_12.asm', '6F95', 'retf 4'),
    ('seg_0AB9_08.asm', '4791', 'ret 4'),
    ('seg_0AB9_06.asm', '3B57', 'retf 4'),
    ('seg_0AB9_05.asm', '306D', 'retf 6'),
    ('seg_0AB9_08.asm', '4B49', 'retf 4'),
    ('seg_0AB9_08.asm', '4B11', 'retf 4'),
    ('seg_0AB9_08.asm', '4B68', 'ret 2'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_11.asm', '6CCD', 'ret'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_0AB9_03.asm', '1D88', 'ret'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_11.asm', '6DBF', 'ret'),
    ('seg_0AB9_11.asm', '6E27', 'ret'),
    ('seg_0AB9_10.asm', '5AB3', 'ret 4'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_24BC_02.asm', '0D3C', 'retf 2'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
]
FUZZ = [(1, 200), (2, 200), (3, 200)]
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
    """(routine, args, regions, record, rets, ax0)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF

    def putw(a, v):
        put(a, v)
        put(a + 1, v >> 8)
    put(0xD56, rng.choice([0, 5, 6, 12]))
    put(0xD57, rng.choice([0, 5, 6, 12]))
    put(0xD09F, rng.choice([0, 1, 3, 7, 22, rng.randrange(256)]))
    put(0xD0B9, rng.choice([0, 0, 1, 0xFF]))
    put(0xD0B7, rng.choice([0, 0, 1, 2, 3, 0xFF]))
    put(0xD0B8, rng.choice([0, 0, 1]))
    put(0xD0BB, rng.choice([0, 1, 4, 5, 5, 6]))
    put(0xD0A1, rng.choice([0, 0, 1, 7]))
    put(0xD1CA, rng.choice([0, 1, 0xFF]))
    put(0xCF53, rng.choice([0, 1]))
    put(0xCF54, rng.choice([0, 0, 1, 2, 3, 0x7F, 0xFF, 0xFE]))
    putw(0xCF51, rng.choice([0, 0, 1, 4, 7, 0x100, rng.randrange(65536)]))
    put(0xCF46, rng.choice([0, 1, 2, 0xFF, 0xFE, 0x7F, 0x80, rng.randrange(256)]))
    put(0xCF47, rng.choice([0, 1, 0x25, 0xDB, 0x24, 0x26, 0x80, 0xFF, rng.randrange(256)]))
    record = bytearray(rng.randrange(256) for _ in range(32))
    record[0x11] = rng.choice([0, 1, 2, 255])
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(40)] for k in ORACLE.STUBS}
    for k, choices in (('1CD6', [0, 1, 0, 1, 2, 0xFF, 0xFE]), ('1E4E', [0, 0, 1, 2, 0xFF, 0xFE]), ('0000', [0, 0, 1]), ('0D1C', [0, 1, 1]), ('0D3F', [0, 1, 1, rng.randrange(256)]),
                       ('1F33', [0, 1]), ('3B5A', [0, 1]), ('20F5', [0, 1]), ('2129', [0, 1]), ('1A4C', [0, 1]), ('6D83', [0, 1]), ('4B4C', [0, 1])):
        rets[k] = [rng.choice(choices) + ah() for _ in range(40)]
    rets['076D'] = [rng.choice([0, 1, 2, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(40)]
    rets['1AE2'] = [rng.choice([0, 1, 2, 0x100, rng.randrange(65536)]) for _ in range(40)]
    rets['04C0'] = [rng.randrange(65536) for _ in range(40)]
    entry = ORACLE.ENTRIES[name][1]
    args = [rng.choice([0x1B, 0x1B, 0x1C, 0, 0x11B, rng.randrange(65536)]) for _ in range(entry.count('w'))]
    return name, args, {lo: bytes(raw) for lo, raw in regions.items()}, bytes(record), rets, rng.randrange(65536)


SCENE = []


def machine(name, args, regions, record, rets, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, record, rets, ax0)


def value_of(name, out, model=MODEL):
    """The byte a routine leaves in AL (the high byte of AX is stale), none for a procedure."""
    return out['ax'] & 0xFF if name in model.VALUES else None


def differs(want, got, name, model=MODEL):
    return ('error' in want or value_of(name, want, model) != got['value'] or want['regions'] != got['regions'] or want['record'] != got['record'] or want['flag'] != got['flag']
            or want['calls'] != got['calls'] or not want['balanced'])


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the value, the record, the parent's flag byte, every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, record, rets, ax0 in cases:
        want = machine(name, args, regions, record, rets, ax0)
        try:
            got = model.rule(name, args, regions, record, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got["calls"]}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
T = {0xD09F: 3, 0xD56: 5, 0xD57: 6, 0xCF53: 1, 0xA96: 0x31, 0xA97: 0x32}
TW = {0xCF4D: 0x0102, 0xCF4F: 0x0003}


def W(b=None, w=None):
    return state({**T, **(b or {})}, {**TW, **(w or {})})


def N(claim, name, record=None, args=(), regions=None, rets=NO, ax0=0xBEEF):
    return (claim, name, list(args), W() if regions is None else regions, rec() if record is None else record, rets, ax0)


NAMED = [   # (claim, routine, args, regions, record, rets, ax0)
    N('4613: a record 0000 names, with CF53 set and CF51 = 0, gets mode 5 (byte +0x13); word +8 takes word +0', '4613', rec(w0=0x1234, b7=2, b11=4), rets={'0000': [1]}),
    N('4613: otherwise a countdown above 0 (byte +0x11) is lowered', '4613', rec(w0=0x1234, b7=2, b11=4, b13=9), rets={'0000': [0]}),
    N('4613: a countdown of 0 gives mode 5', '4613', rec(w0=0x1234, b7=2, b13=9), rets={'0000': [0]}),
    N('4613: with CF51 not 0 the record 0000 names is counted down too', '4613', rec(b7=2, b11=1, b13=9), regions=W(w={0xCF51: 3}), rets={'0000': [1]}),
    N('4665: no draw (0D1C = 0): nothing happens', '4665', args=[0x1B], rets={'0D1C': [0]}),
    N('4665: with D0BB = 5 nothing happens', '4665', args=[0x1B], regions=W(b={0xD0BB: 5, 0xD0B7: 1}), rets={'0D1C': [1]}),
    N('4665: the key 0x1B with 0D3F true: nothing happens', '4665', args=[0x1B], rets={'0D1C': [1], '0D3F': [1]}),
    N('4665: the key 0x1B with 0D3F false: the signs of CF4D and CF4F turn, CF51 := 04C0(0, 1, 0, CF51 >> 2), 1DB7(key), the parent\'s flag, D0B7 := 0', '4665', args=[0x1B],
      regions=W(b={0xD0B7: 1}, w={0xCF51: 0x0013}), rets={'0D1C': [1], '0D3F': [0], '04C0': [0x4242]}),
    N('4665: another key needs no 0D3F', '4665', args=[0x41], regions=W(b={0xD0B7: 2}), rets={'0D1C': [1], '04C0': [7]}),
    N('46D4: with D0B7 or D0B8 set, a record at the cell, CF51 not 0 and CF46 within 1: 0D1C(4) and 4665 with the key A96[k]', '46D4',
      regions=W(b={0xD0B7: 1, 0xCF47: 0x25, 0xCF46: 1}, w={0xCF51: 8}), rets={'0000': [0], '0D1C': [1, 1], '04C0': [5]}),
    N('46D4: with CF46 = 0 no draw is made (k = 1)', '46D4', regions=W(b={0xD0B8: 1, 0xCF47: 0xDB, 0xCF46: 0}, w={0xCF51: 8}), rets={'0000': [0], '0D1C': [1]}),
    N('46D4: CF47 of 37 in size is needed (|CF47| = 0x25)', '46D4', regions=W(b={0xD0B7: 1, 0xCF47: 0x24, 0xCF46: 0}, w={0xCF51: 8}), rets={'0000': [0]}),
    N('46D4: with CF51 = 0 nothing happens', '46D4', regions=W(b={0xD0B7: 1, 0xCF47: 0x25}), rets={'0000': [0]}),
    N('46D4: when neither D0B7 nor D0B8 is set nothing is called', '46D4', regions=W(b={0xCF47: 0x25}, w={0xCF51: 8})),
    N('4180: the second draw above the first calls 40C3 and returns 1', '4180', rec(), regions=W(b={0xCF54: 1}), rets={'076D': [3, 5], '1AE2': [2, 4]}),
    N('4180: not above: returns 0', '4180', rec(), regions=W(b={0xCF54: 1}), rets={'076D': [5, 5]}),
    N('4180: with CF54 = 0 the test 1F33 chooses the table entry', '4180', rec(), regions=W(b={0xCF54: 0}), rets={'1F33': [1], '076D': [1, 2]}),
    N('4180: the draws are signed', '4180', rec(), regions=W(b={0xCF54: 1}), rets={'076D': [0xFFFF, 0x7FFF]}),
    N('4218: 3B5A true with 0D3F true: 6CCE(byte +7); returns 1', '4218', rec(b7=9), rets={'3B5A': [1], '0D3F': [1]}),
    N('4218: with 0D3F false: 40C3', '4218', rec(b7=9), rets={'3B5A': [1], '0D3F': [0]}),
    N('4218: 3B5A false: returns 0', '4218', rec(b7=9), rets={'3B5A': [0]}),
    N('4416: a record 0000 names gives 0', '4416', rec(b7=9), rets={'0000': [1]}),
    N('4416: 1E4E true gives 0', '4416', rec(b7=9), rets={'1E4E': [1]}),
    N('4416: 20F5 false gives 0', '4416', rec(b7=9), rets={'20F5': [0]}),
    N('4416: 2129 true gives 1', '4416', rec(b7=9, w0=0x1111), rets={'20F5': [1], '2129': [1]}),
    N('4416: 2129 false and 1A4C(6) false gives 1', '4416', rec(b7=9), rets={'20F5': [1], '2129': [0], '1A4C': [0]}),
    N('4416: 2129 false and 1A4C true gives 0', '4416', rec(b7=9), rets={'20F5': [1], '2129': [0], '1A4C': [1]}),
    N('4794: with D0B9 clear 6F6E(rec); then 474B(0x1D), and 20F5 true gives 3B21', '4794', rec(w0=0x1111), rets={'20F5': [1]}),
    N('4794: with D0B9 set CF51 := 0; 20F5 false gives 2FAA(9, rec)', '4794', rec(w0=0x1111), regions=W(b={0xD0B9: 1}, w={0xCF51: 9}), rets={'20F5': [0]}),
    N('4B6B: with CF54 = 0 and no 4B4C: 4AB1, 1DB7(AA2[1E4E]) and CF54 := 0D3F', '4B6B', rec(), regions=W(b={0xAA3: 0x44}), rets={'1E4E': [1], '0D3F': [7]}),
    N('4B6B: with CF54 set and 4B4C true: 4AB1, 1DB7(0x20), CF54 := 0D3F', '4B6B', rec(), regions=W(b={0xCF54: 2}), rets={'4B4C': [1], '0D3F': [9]}),
    N('4B6B: with CF54 set and 4B4C false: 4B14 alone', '4B6B', rec(), regions=W(b={0xCF54: 2}), rets={'4B4C': [0]}),
    N('4E5C: D1CA set: the actor is the side\'s slot + 10 (side from 1CD6); D1CA := 0, 1D3A, 1C7E(1)', '4E5C', regions=W(b={0xD1CA: 1, 0xD0B8: 1}), rets={'1CD6': [1]}),
    N('4E5C: D1CA clear: the other side (1CD6 = 0 gives side 1)', '4E5C', regions=W(b={0xD0B8: 1}), rets={'1CD6': [0]}),
    N('4E5C: D1CA clear: 1CD6 non-zero gives side 0', '4E5C', rets={'1CD6': [1]}),
    N('537C: CF47 := 39 times the step of its sign; 1DB7(0x28) when CF46 = 0, D0BE := 20; no D0A1: 5A81(side, 0)', '537C', args=[0], regions=W(b={0xCF47: 5, 0xCF46: 0}), rets={'1CD6': [0]}),
    N('537C: CF46 not 0 gives 1DB7(0x29); a negative CF47 steps the other way', '537C', args=[0], regions=W(b={0xCF47: 0xF0, 0xCF46: 2}), rets={'1CD6': [1]}),
    N('537C: with D0A1 set and 6D83 true: 5A81', '537C', args=[0], regions=W(b={0xD0A1: 1}), rets={'6D83': [1], '1CD6': [1]}),
    N('537C: with D0A1 set and 6D83 false: 6DC0', '537C', args=[0], regions=W(b={0xD0A1: 1}), rets={'6D83': [0]}),
]


def B(name, record=None, args=(), regions=None, rets=NO):
    return N('b', name, record, args, regions, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for answer in (0, 1, 0x100):
        for cf53 in (0, 1):
            for cf51 in (0, 1, 0x100):
                for countdown in (0, 1, 2, 0xFF):
                    cases.append(B('4613', rec(w0=0x1234, b7=2, b11=countdown, b13=9), regions=W(b={0xCF53: cf53}, w={0xCF51: cf51}), rets={'0000': [answer]}))
    for key in (0x1B, 0x1C, 0x11B):
        for draw in (0, 1, 0x100):
            for d0bb in (4, 5, 6):
                for third in (0, 1, 0x100):
                    for cf51 in (0, 3, 4, 0xFFFF):
                        cases.append(B('4665', args=[key], regions=W(b={0xD0B7: 2, 0xD0BB: d0bb}, w={0xCF51: cf51, 0xCF4D: 0x8000, 0xCF4F: 0xFFFF}), rets={'0D1C': [draw], '0D3F': [third], '04C0': [0x1357]}))
    for a in (0xD0B7, 0xD0B8):
        for v in (0, 1):
            for cf47 in (0x24, 0x25, 0x26, 0xDB):
                for cf46 in (0, 1, 2, 0xFF, 0xFE):
                    for z, cf51 in ((0, 0), (0, 2), (1, 2), (0x100, 2)):
                        for draw in (0, 1, 0x100):
                            cases.append(B('46D4', regions=W(b={a: v, 0xCF47: cf47, 0xCF46: cf46}, w={0xCF51: cf51}), rets={'0000': [z], '0D1C': [draw, 1], '04C0': [3]}))
    for cf54 in (0, 1, 2, 0x7F):
        for f in (0, 1, 0x100):
            for first, second in ((0, 0), (1, 0), (0, 1), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (0xFFFF, 0), (5, 5)):
                cases.append(B('4180', rec(), regions=W(b={0xCF54: cf54}), rets={'076D': [first, second], '1F33': [f], '1AE2': [3, 0x100]}))
    for a in (0, 1, 0x100, 0x1FF):
        for b in (0, 1, 0x100):
            cases.append(B('4218', rec(b7=9), rets={'3B5A': [a], '0D3F': [b]}))
    for z in (0, 1, 0x100):
        for e in (0, 1, 0x100):
            for h in (0, 1, 0x100):
                for i in (0, 1, 0x100):
                    for j in (0, 1, 0x100):
                        cases.append(B('4416', rec(b7=9, w0=0x4321), rets={'0000': [z], '1E4E': [e], '20F5': [h], '2129': [i], '1A4C': [j]}))
    for free in (0, 1, 0xFF):
        for hit in (0, 1, 0x100):
            cases.append(B('4794', rec(w0=0x1111), regions=W(b={0xD0B9: free}, w={0xCF51: 5}), rets={'20F5': [hit]}))
    for cf54 in (0, 1, 2):
        for z in (0, 1, 0x100):
            for near in (0, 1, 2, 0xFF, 0xFE):
                for rnd in (0, 0x80, 0xFF, 0x1FF):
                    cases.append(B('4B6B', rec(), regions=W(b={0xCF54: cf54, 0xAA0: 0x10, 0xAA1: 0x11, 0xAA2: 0x12, 0xAA3: 0x13, 0xAA4: 0x14}), rets={'1E4E': [near], '4B4C': [z], '0D3F': [rnd]}))
    for d1ca in (0, 1, 0xFF):
        for side in (0, 1, 2, 0xFF, 0xFE, 0x100):
            for slot in (0, 5, 0xF6, 0xFF):
                cases.append(B('4E5C', regions=W(b={0xD1CA: d1ca, 0xD56: slot, 0xD57: slot ^ 1, 0xD55: 7, 0xD54: 9, 0xD58: 3}), rets={'1CD6': [side]}))
    for cf47 in (0, 1, 2, 0x7F, 0x80, 0xFF, 0xFE):
        for cf46 in (0, 1, 0x100 >> 8, 0xFF):
            for a1 in (0, 1):
                for ans in (0, 1, 0x100):
                    for side in (0, 1, 0x100):
                        cases.append(B('537C', args=[0], regions=W(b={0xCF47: cf47, 0xCF46: cf46, 0xD0A1: a1}), rets={'6D83': [ans], '1CD6': [side]}))
    return cases



def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, record, rets, ax0 in (NAMED if named is None else named):
        want = machine(name, args, regions, record, rets, ax0)
        got = model.rule(name, args, regions, record, rets)
        if differs(want, got, name, model):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, record, rets, ax0 in NAMED:
        out = machine(name, args, regions, record, rets, ax0)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'value': value_of(name, out), 'flag': out['flag'], 'calls': [list(c) for c in out['calls']], 'record': out['record'].hex(),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T275', 'what': 'the effects of the routines 0AB9:4180 ... 537C run as machine code from the listing bytes (the value, the scene record after, the flag byte of the parent frame, digests of the data windows, the calls to the stubbed routines)', 'cases': cases}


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
    print(f'T275 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
