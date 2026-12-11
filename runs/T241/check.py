#!/usr/bin/env python3
"""T241: the saved-game list of the opening question (1B55:03A5 with 02A9, 0258, 030C; the stored screens DS:8238 and DS:4366): the search, the names, the bar and the keys, against the committed sessions.

    python3 runs/T241/check.py --check       the listing and the tables (committed); the committed sessions: every list screen is the model's drawing of the saved files the session recorded, the highlighted row is the selection, and the list ends with Return on the file the game then shows
    python3 runs/T241/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F238 cites are present (the list, the search, the names, the file name, the selector and the routines they call) and the tables it reads (the stored screens DS:8238, DS:4366 and DS:6AE8, the first selection DS:0EA6, 0EA8).
2. The sessions (committed step records under runs/T43): the saved files a session restored (its restart record) are the files the search finds; the list screens, their highlighted rows, the keys that move the bar and the Return that ends it.
Records hold counts (rule 13, 14).
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T234 = _load(234)
T236 = _load(236)
T237 = _load(237)
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x8238, 235): 'b693053d74f3e962c270b0c4a8effef150e67bc42b9395c08fbd446e7d4afcf5',      # the stored screen of the box of the lists (1B55:03A5)
    (0x4366, 19): '12f63cd0e5f17dbf5e52cd44a13f09eb39af4d98e21790e1624bb427ee113eb1',      # the stored screen of the help of the saved-game list (1B55:03A5)
    (0x6ae8, 297): '7846051309fd7dca22b218a2fa1f8aff89c59af645e330ce690b6bab6b89047f',      # the stored title screen (1B55:0CF2)
    (0xea6, 4): '507503b51960cceda8d924904fb85377fe7d177fb8dfcf56b24e4557644ed486',      # the first selection and the first listed file (1B55:03A5)
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_01.asm', '0258', 'enter 0x100, 0'),
    ('seg_1B55_01.asm', '025C', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '025F', 'inc word ptr ss:[di - 2]'),
    ('seg_1B55_01.asm', '0263', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0267', 'push ss'),
    ('seg_1B55_01.asm', '0268', 'push di'),
    ('seg_1B55_01.asm', '0269', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '026C', 'add di, 0xffdc'),
    ('seg_1B55_01.asm', '0270', 'push ss'),
    ('seg_1B55_01.asm', '0271', 'push di'),
    ('seg_1B55_01.asm', '0272', 'push 1'),
    ('seg_1B55_01.asm', '0274', 'mov di, 0x256'),
    ('seg_1B55_01.asm', '0277', 'push cs'),
    ('seg_1B55_01.asm', '0278', 'push di'),
    ('seg_1B55_01.asm', '0279', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '027C', 'add di, 0xffdc'),
    ('seg_1B55_01.asm', '0280', 'push ss'),
    ('seg_1B55_01.asm', '0281', 'push di'),
    ('seg_1B55_01.asm', '0282', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '0287', 'dec ax'),
    ('seg_1B55_01.asm', '0288', 'push ax'),
    ('seg_1B55_01.asm', '0289', 'call far 26C9:0B91'),
    ('seg_1B55_01.asm', '028E', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '0291', 'imul ax, word ptr ss:[di - 2], 0xd'),
    ('seg_1B55_01.asm', '0296', 'add di, ax'),
    ('seg_1B55_01.asm', '0298', 'add di, 0xfda9'),
    ('seg_1B55_01.asm', '029C', 'push ss'),
    ('seg_1B55_01.asm', '029D', 'push di'),
    ('seg_1B55_01.asm', '029E', 'push 0xc'),
    ('seg_1B55_01.asm', '02A0', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '02A5', 'leave'),
    ('seg_1B55_01.asm', '02A6', 'ret 2'),
    ('seg_1B55_01.asm', '02A9', 'enter 0xe, 0'),
    ('seg_1B55_01.asm', '02AD', 'mov bx, ss'),
    ('seg_1B55_01.asm', '02AF', 'mov es, bx'),
    ('seg_1B55_01.asm', '02B1', 'mov bx, ds'),
    ('seg_1B55_01.asm', '02B3', 'cld'),
    ('seg_1B55_01.asm', '02B4', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '02B7', 'lds si, ptr [bp + 6]'),
    ('seg_1B55_01.asm', '02BA', 'lodsb al, byte ptr [si]'),
    ('seg_1B55_01.asm', '02BB', 'cmp al, 0xc'),
    ('seg_1B55_01.asm', '02BD', 'jb 0x2c1'),
    ('seg_1B55_01.asm', '02BF', 'mov al, 0xc'),
    ('seg_1B55_01.asm', '02C1', 'stosb byte ptr es:[di], al'),
    ('seg_1B55_01.asm', '02C2', 'xchg cx, ax'),
    ('seg_1B55_01.asm', '02C3', 'xor ch, ch'),
    ('seg_1B55_01.asm', '02C5', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_1B55_01.asm', '02C7', 'mov ds, bx'),
    ('seg_1B55_01.asm', '02C9', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '02CC', 'push ss'),
    ('seg_1B55_01.asm', '02CD', 'push di'),
    ('seg_1B55_01.asm', '02CE', 'push 0x20'),
    ('seg_1B55_01.asm', '02D0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02D3', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '02D7', 'push ss'),
    ('seg_1B55_01.asm', '02D8', 'push di'),
    ('seg_1B55_01.asm', '02D9', 'call far 26B8:0000'),
    ('seg_1B55_01.asm', '02DE', 'cmp word ptr [0xf924], 0'),
    ('seg_1B55_01.asm', '02E3', 'jne 0x303'),
    ('seg_1B55_01.asm', '02E5', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02E8', 'cmp word ptr ss:[di - 2], 0x28'),
    ('seg_1B55_01.asm', '02ED', 'jae 0x303'),
    ('seg_1B55_01.asm', '02EF', 'push di'),
    ('seg_1B55_01.asm', '02F0', 'call 0x258'),
    ('seg_1B55_01.asm', '02F3', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02F6', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '02FA', 'push ss'),
    ('seg_1B55_01.asm', '02FB', 'push di'),
    ('seg_1B55_01.asm', '02FC', 'call far 26B8:003E'),
    ('seg_1B55_01.asm', '0301', 'jmp 0x2de'),
    ('seg_1B55_01.asm', '0303', 'leave'),
    ('seg_1B55_01.asm', '0304', 'ret 6'),
    ('seg_1B55_01.asm', '030C', 'enter 0x100, 0'),
    ('seg_1B55_01.asm', '0310', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0314', 'push ss'),
    ('seg_1B55_01.asm', '0315', 'push di'),
    ('seg_1B55_01.asm', '0316', 'imul ax, word ptr [bp + 6], 0xd'),
    ('seg_1B55_01.asm', '031A', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '031D', 'add di, ax'),
    ('seg_1B55_01.asm', '031F', 'add di, 0xfda9'),
    ('seg_1B55_01.asm', '0323', 'push ss'),
    ('seg_1B55_01.asm', '0324', 'push di'),
    ('seg_1B55_01.asm', '0325', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '032A', 'mov di, 0x307'),
    ('seg_1B55_01.asm', '032D', 'push cs'),
    ('seg_1B55_01.asm', '032E', 'push di'),
    ('seg_1B55_01.asm', '032F', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0334', 'mov di, 0xd6ec'),
    ('seg_1B55_01.asm', '0337', 'push ds'),
    ('seg_1B55_01.asm', '0338', 'push di'),
    ('seg_1B55_01.asm', '0339', 'call far 24BC:14EE'),
    ('seg_1B55_01.asm', '033E', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0342', 'push ss'),
    ('seg_1B55_01.asm', '0343', 'push di'),
    ('seg_1B55_01.asm', '0344', 'mov di, 0xd6ec'),
    ('seg_1B55_01.asm', '0347', 'push ds'),
    ('seg_1B55_01.asm', '0348', 'push di'),
    ('seg_1B55_01.asm', '0349', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '034E', 'mov di, 0xd731'),
    ('seg_1B55_01.asm', '0351', 'push ds'),
    ('seg_1B55_01.asm', '0352', 'push di'),
    ('seg_1B55_01.asm', '0353', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0358', 'mov di, 0xd73e'),
    ('seg_1B55_01.asm', '035B', 'push ds'),
    ('seg_1B55_01.asm', '035C', 'push di'),
    ('seg_1B55_01.asm', '035D', 'push 0x50'),
    ('seg_1B55_01.asm', '035F', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0364', 'leave'),
    ('seg_1B55_01.asm', '0365', 'ret 4'),
    ('seg_1B55_01.asm', '03A5', 'enter 0x24c, 0'),
    ('seg_1B55_01.asm', '03A9', 'push 0x19'),
    ('seg_1B55_01.asm', '03AB', 'mov di, 0x368'),
    ('seg_1B55_01.asm', '03AE', 'push cs'),
    ('seg_1B55_01.asm', '03AF', 'push di'),
    ('seg_1B55_01.asm', '03B0', 'mov di, 0xdd58'),
    ('seg_1B55_01.asm', '03B3', 'push ds'),
    ('seg_1B55_01.asm', '03B4', 'push di'),
    ('seg_1B55_01.asm', '03B5', 'call far 232A:0555'),
    ('seg_1B55_01.asm', '03BA', 'xor ax, ax'),
    ('seg_1B55_01.asm', '03BC', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_01.asm', '03BF', 'mov di, 0x383'),
    ('seg_1B55_01.asm', '03C2', 'push cs'),
    ('seg_1B55_01.asm', '03C3', 'push di'),
    ('seg_1B55_01.asm', '03C4', 'push bp'),
    ('seg_1B55_01.asm', '03C5', 'call 0x2a9'),
    ('seg_1B55_01.asm', '03C8', 'cmp word ptr [bp - 2], 0'),
    ('seg_1B55_01.asm', '03CC', 'jne 0x3e2'),
    ('seg_1B55_01.asm', '03CE', 'mov di, 0x389'),
    ('seg_1B55_01.asm', '03D1', 'push cs'),
    ('seg_1B55_01.asm', '03D2', 'push di'),
    ('seg_1B55_01.asm', '03D3', 'call far 24BC:0702'),
    ('seg_1B55_01.asm', '03D8', 'xor ax, ax'),
    ('seg_1B55_01.asm', '03DA', 'call far 26C9:0116'),
    ('seg_1B55_01.asm', '03DF', 'jmp 0x4b9'),
    ('seg_1B55_01.asm', '03E2', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_01.asm', '03E6', 'jne 0x3f1'),
    ('seg_1B55_01.asm', '03E8', 'push 1'),
    ('seg_1B55_01.asm', '03EA', 'push bp'),
    ('seg_1B55_01.asm', '03EB', 'call 0x30c'),
    ('seg_1B55_01.asm', '03EE', 'jmp 0x4b9'),
    ('seg_1B55_01.asm', '03F1', 'mov di, 0x8238'),
    ('seg_1B55_01.asm', '03F4', 'push ds'),
    ('seg_1B55_01.asm', '03F5', 'push di'),
    ('seg_1B55_01.asm', '03F6', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '03F9', 'push ds'),
    ('seg_1B55_01.asm', '03FA', 'push di'),
    ('seg_1B55_01.asm', '03FB', 'call far 232A:052F'),
    ('seg_1B55_01.asm', '0400', 'mov di, 0x4366'),
    ('seg_1B55_01.asm', '0403', 'push ds'),
    ('seg_1B55_01.asm', '0404', 'push di'),
    ('seg_1B55_01.asm', '0405', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '0408', 'push ds'),
    ('seg_1B55_01.asm', '0409', 'push di'),
    ('seg_1B55_01.asm', '040A', 'call far 232A:052F'),
    ('seg_1B55_01.asm', '040F', 'mov word ptr [bp - 6], 0xe'),
    ('seg_1B55_01.asm', '0414', 'mov ax, word ptr [0xea8]'),
    ('seg_1B55_01.asm', '0417', 'add ax, 8'),
    ('seg_1B55_01.asm', '041A', 'mov word ptr [bp - 0x24c], ax'),
    ('seg_1B55_01.asm', '041E', 'mov ax, word ptr [0xea8]'),
    ('seg_1B55_01.asm', '0421', 'cmp ax, word ptr [bp - 0x24c]'),
    ('seg_1B55_01.asm', '0425', 'ja 0x45f'),
    ('seg_1B55_01.asm', '0427', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_01.asm', '042A', 'jmp 0x42f'),
    ('seg_1B55_01.asm', '042C', 'inc word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '042F', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '0432', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1B55_01.asm', '0435', 'ja 0x456'),
    ('seg_1B55_01.asm', '0437', 'inc word ptr [bp - 6]'),
    ('seg_1B55_01.asm', '043A', 'push 0x1f'),
    ('seg_1B55_01.asm', '043C', 'imul di, word ptr [bp - 4], 0xd'),
    ('seg_1B55_01.asm', '0440', 'lea di, [bp + di - 0x257]'),
    ('seg_1B55_01.asm', '0444', 'push ss'),
    ('seg_1B55_01.asm', '0445', 'push di'),
    ('seg_1B55_01.asm', '0446', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_01.asm', '0449', 'push ax'),
    ('seg_1B55_01.asm', '044A', 'push 0x1c'),
    ('seg_1B55_01.asm', '044C', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '044F', 'push ds'),
    ('seg_1B55_01.asm', '0450', 'push di'),
    ('seg_1B55_01.asm', '0451', 'call far 232A:041B'),
    ('seg_1B55_01.asm', '0456', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '0459', 'cmp ax, word ptr [bp - 0x24c]'),
    ('seg_1B55_01.asm', '045D', 'jne 0x42c'),
    ('seg_1B55_01.asm', '045F', 'mov al, byte ptr [0xea6]'),
    ('seg_1B55_01.asm', '0462', 'xor ah, ah'),
    ('seg_1B55_01.asm', '0464', 'add ax, 0xe'),
    ('seg_1B55_01.asm', '0467', 'push ax'),
    ('seg_1B55_01.asm', '0468', 'push 0x1b'),
    ('seg_1B55_01.asm', '046A', 'push 0x12'),
    ('seg_1B55_01.asm', '046C', 'call far 232A:0203'),
    ('seg_1B55_01.asm', '0471', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_01.asm', '0475', 'push es'),
    ('seg_1B55_01.asm', '0476', 'push di'),
    ('seg_1B55_01.asm', '0477', 'les di, ptr [0xdd58]'),
    ('seg_1B55_01.asm', '047B', 'push es'),
    ('seg_1B55_01.asm', '047C', 'push di'),
    ('seg_1B55_01.asm', '047D', 'push 0xfa0'),
    ('seg_1B55_01.asm', '0480', 'call far 26C9:0A12'),
    ('seg_1B55_01.asm', '0485', 'call far 232A:099B'),
    ('seg_1B55_01.asm', '048A', 'mov di, 0xea6'),
    ('seg_1B55_01.asm', '048D', 'push ds'),
    ('seg_1B55_01.asm', '048E', 'push di'),
    ('seg_1B55_01.asm', '048F', 'mov di, 0xea8'),
    ('seg_1B55_01.asm', '0492', 'push ds'),
    ('seg_1B55_01.asm', '0493', 'push di'),
    ('seg_1B55_01.asm', '0494', 'push 9'),
    ('seg_1B55_01.asm', '0496', 'push word ptr [bp - 2]'),
    ('seg_1B55_01.asm', '0499', 'call far 232A:0FD7'),
    ('seg_1B55_01.asm', '049E', 'cmp byte ptr [0xde88], 2'),
    ('seg_1B55_01.asm', '04A3', 'jne 0x4b6'),
    ('seg_1B55_01.asm', '04A5', 'mov al, byte ptr [0xea6]'),
    ('seg_1B55_01.asm', '04A8', 'xor ah, ah'),
    ('seg_1B55_01.asm', '04AA', 'add ax, word ptr [0xea8]'),
    ('seg_1B55_01.asm', '04AE', 'dec ax'),
    ('seg_1B55_01.asm', '04AF', 'push ax'),
    ('seg_1B55_01.asm', '04B0', 'push bp'),
    ('seg_1B55_01.asm', '04B1', 'call 0x30c'),
    ('seg_1B55_01.asm', '04B4', 'jmp 0x4b9'),
    ('seg_1B55_01.asm', '04B6', 'jmp 0x3f1'),
    ('seg_1B55_01.asm', '04B9', 'leave'),
    ('seg_1B55_01.asm', '04BA', 'ret'),
    ('seg_232A_01.asm', '0555', 'enter 0x15a, 0'),
    ('seg_232A_01.asm', '0559', 'mov bx, ss'),
    ('seg_232A_01.asm', '055B', 'mov es, bx'),
    ('seg_232A_01.asm', '055D', 'mov bx, ds'),
    ('seg_232A_01.asm', '055F', 'cld'),
    ('seg_232A_01.asm', '0560', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0563', 'lds si, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0566', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0567', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '0569', 'jb 0x56d'),
    ('seg_232A_01.asm', '056B', 'mov al, 0x50'),
    ('seg_232A_01.asm', '056D', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '056E', 'xchg cx, ax'),
    ('seg_232A_01.asm', '056F', 'xor ch, ch'),
    ('seg_232A_01.asm', '0571', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0573', 'mov ds, bx'),
    ('seg_232A_01.asm', '0575', 'cmp byte ptr [bp - 0x51], 0x20'),
    ('seg_232A_01.asm', '0579', 'je 0x5a1'),
    ('seg_232A_01.asm', '057B', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '057F', 'push ss'),
    ('seg_232A_01.asm', '0580', 'push di'),
    ('seg_232A_01.asm', '0581', 'mov di, 0x548'),
    ('seg_232A_01.asm', '0584', 'push cs'),
    ('seg_232A_01.asm', '0585', 'push di'),
    ('seg_232A_01.asm', '0586', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '058B', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '058E', 'push ss'),
    ('seg_232A_01.asm', '058F', 'push di'),
    ('seg_232A_01.asm', '0590', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '0595', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0598', 'push ss'),
    ('seg_232A_01.asm', '0599', 'push di'),
    ('seg_232A_01.asm', '059A', 'push 0x50'),
    ('seg_232A_01.asm', '059C', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05A1', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '05A5', 'push ss'),
    ('seg_232A_01.asm', '05A6', 'push di'),
    ('seg_232A_01.asm', '05A7', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05AA', 'push ss'),
    ('seg_232A_01.asm', '05AB', 'push di'),
    ('seg_232A_01.asm', '05AC', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '05B1', 'mov di, 0x548'),
    ('seg_232A_01.asm', '05B4', 'push cs'),
    ('seg_232A_01.asm', '05B5', 'push di'),
    ('seg_232A_01.asm', '05B6', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '05BB', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05BE', 'push ss'),
    ('seg_232A_01.asm', '05BF', 'push di'),
    ('seg_232A_01.asm', '05C0', 'push 0x50'),
    ('seg_232A_01.asm', '05C2', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05C7', 'mov al, byte ptr [bp - 0x52]'),
    ('seg_232A_01.asm', '05CA', 'xor ah, ah'),
    ('seg_232A_01.asm', '05CC', 'mov word ptr [bp - 0x54], ax'),
    ('seg_232A_01.asm', '05CF', 'mov ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05D2', 'inc ax'),
    ('seg_232A_01.asm', '05D3', 'mov di, ax'),
    ('seg_232A_01.asm', '05D5', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '05D8', 'push ss'),
    ('seg_232A_01.asm', '05D9', 'push di'),
    ('seg_232A_01.asm', '05DA', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05DD', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05E0', 'push ax'),
    ('seg_232A_01.asm', '05E1', 'push 0xfe'),
    ('seg_232A_01.asm', '05E4', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '05E9', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05EC', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05EF', 'shr ax, 1'),
    ('seg_232A_01.asm', '05F1', 'inc ax'),
    ('seg_232A_01.asm', '05F2', 'mov word ptr [bp - 0x56], ax'),
    ('seg_232A_01.asm', '05F5', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '05F8', 'push ss'),
    ('seg_232A_01.asm', '05F9', 'push di'),
    ('seg_232A_01.asm', '05FA', 'mov di, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '05FD', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '0600', 'push ss'),
    ('seg_232A_01.asm', '0601', 'push di'),
    ('seg_232A_01.asm', '0602', 'push word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '0605', 'call far 24BC:01C2'),
    ('seg_232A_01.asm', '060A', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '060D', 'push ss'),
    ('seg_232A_01.asm', '060E', 'push di'),
    ('seg_232A_01.asm', '060F', 'mov ax, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '0612', 'dec ax'),
    ('seg_232A_01.asm', '0613', 'push ax'),
    ('seg_232A_01.asm', '0614', 'push 0xfe'),
    ('seg_232A_01.asm', '0617', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '061C', 'mov byte ptr [bp - 0x52], 0x50'),
    ('seg_232A_01.asm', '0620', 'mov di, 0x54a'),
    ('seg_232A_01.asm', '0623', 'push cs'),
    ('seg_232A_01.asm', '0624', 'push di'),
    ('seg_232A_01.asm', '0625', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0628', 'push ss'),
    ('seg_232A_01.asm', '0629', 'push di'),
    ('seg_232A_01.asm', '062A', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '062F', 'or ax, ax'),
    ('seg_232A_01.asm', '0631', 'jne 0x64d'),
    ('seg_232A_01.asm', '0633', 'mov al, byte ptr [0xa2a6]'),
    ('seg_232A_01.asm', '0636', 'push ax'),
    ('seg_232A_01.asm', '0637', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '063A', 'push ss'),
    ('seg_232A_01.asm', '063B', 'push di'),
    ('seg_232A_01.asm', '063C', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '063F', 'push ax'),
    ('seg_232A_01.asm', '0640', 'push 1'),
    ('seg_232A_01.asm', '0642', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0645', 'push es'),
    ('seg_232A_01.asm', '0646', 'push di'),
    ('seg_232A_01.asm', '0647', 'push cs'),
    ('seg_232A_01.asm', '0648', 'call 0x41b'),
    ('seg_232A_01.asm', '064B', 'jmp 0x663'),
    ('seg_232A_01.asm', '064D', 'push -0x7e'),
    ('seg_232A_01.asm', '064F', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0652', 'push ss'),
    ('seg_232A_01.asm', '0653', 'push di'),
    ('seg_232A_01.asm', '0654', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0657', 'push ax'),
    ('seg_232A_01.asm', '0658', 'push 1'),
    ('seg_232A_01.asm', '065A', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '065D', 'push es'),
    ('seg_232A_01.asm', '065E', 'push di'),
    ('seg_232A_01.asm', '065F', 'push cs'),
    ('seg_232A_01.asm', '0660', 'call 0x41b'),
    ('seg_232A_01.asm', '0663', 'mov di, 0x54d'),
    ('seg_232A_01.asm', '0666', 'push cs'),
    ('seg_232A_01.asm', '0667', 'push di'),
    ('seg_232A_01.asm', '0668', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '066B', 'push ss'),
    ('seg_232A_01.asm', '066C', 'push di'),
    ('seg_232A_01.asm', '066D', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '0672', 'mov word ptr [bp - 0x58], ax'),
    ('seg_232A_01.asm', '0675', 'cmp word ptr [bp - 0x58], 0'),
    ('seg_232A_01.asm', '0679', 'jne 0x67d'),
    ('seg_232A_01.asm', '067B', 'jmp 0x6d9'),
    ('seg_232A_01.asm', '067D', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '0680', 'add ax, 3'),
    ('seg_232A_01.asm', '0683', 'shl ax, 1'),
    ('seg_232A_01.asm', '0685', 'mov dx, ax'),
    ('seg_232A_01.asm', '0687', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '068A', 'xor ah, ah'),
    ('seg_232A_01.asm', '068C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0690', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0693', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0696', 'add di, ax'),
    ('seg_232A_01.asm', '0698', 'add di, dx'),
    ('seg_232A_01.asm', '069A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '069E', 'push es'),
    ('seg_232A_01.asm', '069F', 'push di'),
    ('seg_232A_01.asm', '06A0', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06A3', 'push ax'),
    ('seg_232A_01.asm', '06A4', 'push 1'),
    ('seg_232A_01.asm', '06A6', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06AB', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '06AE', 'add ax, 5'),
    ('seg_232A_01.asm', '06B1', 'shl ax, 1'),
    ('seg_232A_01.asm', '06B3', 'mov dx, ax'),
    ('seg_232A_01.asm', '06B5', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '06B8', 'xor ah, ah'),
    ('seg_232A_01.asm', '06BA', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '06BE', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '06C1', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '06C4', 'add di, ax'),
    ('seg_232A_01.asm', '06C6', 'add di, dx'),
    ('seg_232A_01.asm', '06C8', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '06CC', 'push es'),
    ('seg_232A_01.asm', '06CD', 'push di'),
    ('seg_232A_01.asm', '06CE', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06D1', 'push ax'),
    ('seg_232A_01.asm', '06D2', 'push 1'),
    ('seg_232A_01.asm', '06D4', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06D9', 'leave'),
    ('seg_232A_01.asm', '06DA', 'retf 0xa'),
    ('seg_232A_01.asm', '0203', 'push bp'),
    ('seg_232A_01.asm', '0204', 'mov bp, sp'),
    ('seg_232A_01.asm', '0206', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_01.asm', '0209', 'shl ax, 1'),
    ('seg_232A_01.asm', '020B', 'mov dx, ax'),
    ('seg_232A_01.asm', '020D', 'imul ax, word ptr [bp + 0xa], 0xa0'),
    ('seg_232A_01.asm', '0212', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '0216', 'add di, ax'),
    ('seg_232A_01.asm', '0218', 'add di, dx'),
    ('seg_232A_01.asm', '021A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '021E', 'push es'),
    ('seg_232A_01.asm', '021F', 'push di'),
    ('seg_232A_01.asm', '0220', 'push 0x70'),
    ('seg_232A_01.asm', '0222', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '0225', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '022A', 'leave'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
    ('seg_232A_01.asm', '041B', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '041F', 'mov bx, ss'),
    ('seg_232A_01.asm', '0421', 'mov es, bx'),
    ('seg_232A_01.asm', '0423', 'mov bx, ds'),
    ('seg_232A_01.asm', '0425', 'cld'),
    ('seg_232A_01.asm', '0426', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '042A', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '042D', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '042E', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '042F', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0430', 'xor ch, ch'),
    ('seg_232A_01.asm', '0432', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0434', 'mov ds, bx'),
    ('seg_232A_01.asm', '0436', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '0439', 'xor ah, ah'),
    ('seg_232A_01.asm', '043B', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '043E', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0441', 'xor ah, ah'),
    ('seg_232A_01.asm', '0443', 'shl ax, 1'),
    ('seg_232A_01.asm', '0445', 'mov dx, ax'),
    ('seg_232A_01.asm', '0447', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '044A', 'xor ah, ah'),
    ('seg_232A_01.asm', '044C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0450', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0453', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0456', 'add di, ax'),
    ('seg_232A_01.asm', '0458', 'add di, dx'),
    ('seg_232A_01.asm', '045A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '045E', 'push es'),
    ('seg_232A_01.asm', '045F', 'push di'),
    ('seg_232A_01.asm', '0460', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '0463', 'push ax'),
    ('seg_232A_01.asm', '0464', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0468', 'xor ah, ah'),
    ('seg_232A_01.asm', '046A', 'push ax'),
    ('seg_232A_01.asm', '046B', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '0470', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0474', 'push ss'),
    ('seg_232A_01.asm', '0475', 'push di'),
    ('seg_232A_01.asm', '0476', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0479', 'xor ah, ah'),
    ('seg_232A_01.asm', '047B', 'shl ax, 1'),
    ('seg_232A_01.asm', '047D', 'mov dx, ax'),
    ('seg_232A_01.asm', '047F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0482', 'xor ah, ah'),
    ('seg_232A_01.asm', '0484', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0488', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '048B', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '048E', 'add di, ax'),
    ('seg_232A_01.asm', '0490', 'add di, dx'),
    ('seg_232A_01.asm', '0492', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0496', 'push es'),
    ('seg_232A_01.asm', '0497', 'push di'),
    ('seg_232A_01.asm', '0498', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '049D', 'leave'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_232A_01.asm', '04A1', 'enter 2, 0'),
    ('seg_232A_01.asm', '04A5', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '04A8', 'mov byte ptr [bp - 2], al'),
    ('seg_232A_01.asm', '04AB', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '04AE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '04B1', 'ja 0x503'),
    ('seg_232A_01.asm', '04B3', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '04B6', 'jmp 0x4bb'),
    ('seg_232A_01.asm', '04B8', 'inc byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04BB', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04BE', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C0', 'shl ax, 1'),
    ('seg_232A_01.asm', '04C2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04C4', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04C7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C9', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '04CD', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '04D0', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '04D3', 'add di, ax'),
    ('seg_232A_01.asm', '04D5', 'add di, dx'),
    ('seg_232A_01.asm', '04D7', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '04DB', 'push es'),
    ('seg_232A_01.asm', '04DC', 'push di'),
    ('seg_232A_01.asm', '04DD', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04E0', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04E4', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '04E7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E9', 'sub ax, dx'),
    ('seg_232A_01.asm', '04EB', 'inc ax'),
    ('seg_232A_01.asm', '04EC', 'push ax'),
    ('seg_232A_01.asm', '04ED', 'mov ax, word ptr [0xdd64]'),
    ('seg_232A_01.asm', '04F0', 'shl ax, 8'),
    ('seg_232A_01.asm', '04F3', 'add ax, 0x20'),
    ('seg_232A_01.asm', '04F6', 'push ax'),
    ('seg_232A_01.asm', '04F7', 'push cs'),
    ('seg_232A_01.asm', '04F8', 'call 0x26c'),
    ('seg_232A_01.asm', '04FB', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04FE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '0501', 'jne 0x4b8'),
    ('seg_232A_01.asm', '0503', 'leave'),
    ('seg_232A_01.asm', '0504', 'retf 0xc'),
    ('seg_232A_01.asm', '052F', 'push bp'),
    ('seg_232A_01.asm', '0530', 'mov bp, sp'),
    ('seg_232A_01.asm', '0532', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0535', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0538', 'push es'),
    ('seg_232A_01.asm', '0539', 'push di'),
    ('seg_232A_01.asm', '053A', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '053D', 'push es'),
    ('seg_232A_01.asm', '053E', 'push di'),
    ('seg_232A_01.asm', '053F', 'call far 24BC:0000'),
    ('seg_232A_01.asm', '0544', 'leave'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_232A_02.asm', '099B', 'push bp'),
    ('seg_232A_02.asm', '099C', 'mov bp, sp'),
    ('seg_232A_02.asm', '099E', 'call far 24BC:0C17'),
    ('seg_232A_02.asm', '09A3', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09A8', 'jne 0x9b6'),
    ('seg_232A_02.asm', '09AA', 'push 1'),
    ('seg_232A_02.asm', '09AC', 'push 0x50'),
    ('seg_232A_02.asm', '09AE', 'push 1'),
    ('seg_232A_02.asm', '09B0', 'push 0x18'),
    ('seg_232A_02.asm', '09B2', 'push cs'),
    ('seg_232A_02.asm', '09B3', 'call 0x869'),
    ('seg_232A_02.asm', '09B6', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09BB', 'je 0x99e'),
    ('seg_232A_02.asm', '09BD', 'leave'),
    ('seg_232A_02.asm', '09BE', 'retf'),
    ('seg_232A_02.asm', '0FB6', 'push bp'),
    ('seg_232A_02.asm', '0FB7', 'mov bp, sp'),
    ('seg_232A_02.asm', '0FB9', 'mov al, byte ptr [bp + 8]'),
    ('seg_232A_02.asm', '0FBC', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FBF', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0FC3', 'mov byte ptr es:[di], al'),
    ('seg_232A_02.asm', '0FC6', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FC9', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FCC', 'les di, ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0FD0', 'mov word ptr es:[di], ax'),
    ('seg_232A_02.asm', '0FD3', 'leave'),
    ('seg_232A_02.asm', '0FD4', 'ret 6'),
    ('seg_232A_02.asm', '0FD7', 'enter 2, 0'),
    ('seg_232A_02.asm', '0FDB', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FDE', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0FE1', 'xor ah, ah'),
    ('seg_232A_02.asm', '0FE3', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '0FE6', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '0FE9', 'dec ax'),
    ('seg_232A_02.asm', '0FEA', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_02.asm', '0FED', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0FF0', 'cmp al, 6'),
    ('seg_232A_02.asm', '0FF2', 'jne 0x1034'),
    ('seg_232A_02.asm', '0FF4', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '0FF7', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FFA', 'jae 0x1031'),
    ('seg_232A_02.asm', '0FFC', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FFF', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1002', 'xor ah, ah'),
    ('seg_232A_02.asm', '1004', 'cmp ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1007', 'jne 0x101d'),
    ('seg_232A_02.asm', '1009', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '100C', 'xor ah, ah'),
    ('seg_232A_02.asm', '100E', 'push ax'),
    ('seg_232A_02.asm', '100F', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1012', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1015', 'inc ax'),
    ('seg_232A_02.asm', '1016', 'push ax'),
    ('seg_232A_02.asm', '1017', 'push bp'),
    ('seg_232A_02.asm', '1018', 'call 0xfb6'),
    ('seg_232A_02.asm', '101B', 'jmp 0x1031'),
    ('seg_232A_02.asm', '101D', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1020', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1023', 'xor ah, ah'),
    ('seg_232A_02.asm', '1025', 'inc ax'),
    ('seg_232A_02.asm', '1026', 'push ax'),
    ('seg_232A_02.asm', '1027', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '102A', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '102D', 'push bp'),
    ('seg_232A_02.asm', '102E', 'call 0xfb6'),
    ('seg_232A_02.asm', '1031', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1034', 'cmp al, 5'),
    ('seg_232A_02.asm', '1036', 'jne 0x1072'),
    ('seg_232A_02.asm', '1038', 'cmp word ptr [bp - 2], 1'),
    ('seg_232A_02.asm', '103C', 'jbe 0x106f'),
    ('seg_232A_02.asm', '103E', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1041', 'cmp byte ptr es:[di], 1'),
    ('seg_232A_02.asm', '1045', 'jne 0x105b'),
    ('seg_232A_02.asm', '1047', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '104A', 'xor ah, ah'),
    ('seg_232A_02.asm', '104C', 'push ax'),
    ('seg_232A_02.asm', '104D', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1050', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1053', 'dec ax'),
    ('seg_232A_02.asm', '1054', 'push ax'),
    ('seg_232A_02.asm', '1055', 'push bp'),
    ('seg_232A_02.asm', '1056', 'call 0xfb6'),
    ('seg_232A_02.asm', '1059', 'jmp 0x106f'),
    ('seg_232A_02.asm', '105B', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '105E', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1061', 'xor ah, ah'),
    ('seg_232A_02.asm', '1063', 'dec ax'),
    ('seg_232A_02.asm', '1064', 'push ax'),
    ('seg_232A_02.asm', '1065', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1068', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '106B', 'push bp'),
    ('seg_232A_02.asm', '106C', 'call 0xfb6'),
    ('seg_232A_02.asm', '106F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1072', 'cmp al, 0xb'),
    ('seg_232A_02.asm', '1074', 'jne 0x10c1'),
    ('seg_232A_02.asm', '1076', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1079', 'cmp word ptr es:[di], 1'),
    ('seg_232A_02.asm', '107D', 'jbe 0x10b2'),
    ('seg_232A_02.asm', '107F', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1082', 'inc ax'),
    ('seg_232A_02.asm', '1083', 'cmp ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1086', 'ja 0x10a1'),
    ('seg_232A_02.asm', '1088', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '108B', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '108E', 'xor ah, ah'),
    ('seg_232A_02.asm', '1090', 'push ax'),
    ('seg_232A_02.asm', '1091', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1094', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1097', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '109A', 'push ax'),
    ('seg_232A_02.asm', '109B', 'push bp'),
    ('seg_232A_02.asm', '109C', 'call 0xfb6'),
    ('seg_232A_02.asm', '109F', 'jmp 0x10b0'),
    ('seg_232A_02.asm', '10A1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10A4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10A7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10A9', 'push ax'),
    ('seg_232A_02.asm', '10AA', 'push 1'),
    ('seg_232A_02.asm', '10AC', 'push bp'),
    ('seg_232A_02.asm', '10AD', 'call 0xfb6'),
    ('seg_232A_02.asm', '10B0', 'jmp 0x10be'),
    ('seg_232A_02.asm', '10B2', 'push 1'),
    ('seg_232A_02.asm', '10B4', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10B7', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '10BA', 'push bp'),
    ('seg_232A_02.asm', '10BB', 'call 0xfb6'),
    ('seg_232A_02.asm', '10BE', 'jmp 0x1186'),
    ('seg_232A_02.asm', '10C1', 'cmp al, 0xc'),
    ('seg_232A_02.asm', '10C3', 'jne 0x1131'),
    ('seg_232A_02.asm', '10C5', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10C8', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10CB', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10CE', 'dec ax'),
    ('seg_232A_02.asm', '10CF', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10D2', 'jae 0x1111'),
    ('seg_232A_02.asm', '10D4', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10D7', 'shl ax, 1'),
    ('seg_232A_02.asm', '10D9', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10DC', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10DF', 'ja 0x10fa'),
    ('seg_232A_02.asm', '10E1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10E4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10E7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10E9', 'push ax'),
    ('seg_232A_02.asm', '10EA', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10ED', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10F0', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10F3', 'push ax'),
    ('seg_232A_02.asm', '10F4', 'push bp'),
    ('seg_232A_02.asm', '10F5', 'call 0xfb6'),
    ('seg_232A_02.asm', '10F8', 'jmp 0x110f'),
    ('seg_232A_02.asm', '10FA', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10FD', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1100', 'xor ah, ah'),
    ('seg_232A_02.asm', '1102', 'push ax'),
    ('seg_232A_02.asm', '1103', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1106', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1109', 'inc ax'),
    ('seg_232A_02.asm', '110A', 'push ax'),
    ('seg_232A_02.asm', '110B', 'push bp'),
    ('seg_232A_02.asm', '110C', 'call 0xfb6'),
    ('seg_232A_02.asm', '110F', 'jmp 0x112f'),
    ('seg_232A_02.asm', '1111', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1114', 'xor dx, dx'),
    ('seg_232A_02.asm', '1116', 'push dx'),
    ('seg_232A_02.asm', '1117', 'push ax'),
    ('seg_232A_02.asm', '1118', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '111B', 'xor dx, dx'),
    ('seg_232A_02.asm', '111D', 'push dx'),
    ('seg_232A_02.asm', '111E', 'push ax'),
    ('seg_232A_02.asm', '111F', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1124', 'push ax'),
    ('seg_232A_02.asm', '1125', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1128', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '112B', 'push bp'),
    ('seg_232A_02.asm', '112C', 'call 0xfb6'),
    ('seg_232A_02.asm', '112F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1131', 'cmp al, 9'),
    ('seg_232A_02.asm', '1133', 'jne 0x113f'),
    ('seg_232A_02.asm', '1135', 'push 1'),
    ('seg_232A_02.asm', '1137', 'push 1'),
    ('seg_232A_02.asm', '1139', 'push bp'),
    ('seg_232A_02.asm', '113A', 'call 0xfb6'),
    ('seg_232A_02.asm', '113D', 'jmp 0x1186'),
    ('seg_232A_02.asm', '113F', 'cmp al, 0xa'),
    ('seg_232A_02.asm', '1141', 'jne 0x1186'),
    ('seg_232A_02.asm', '1143', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1146', 'xor dx, dx'),
    ('seg_232A_02.asm', '1148', 'push dx'),
    ('seg_232A_02.asm', '1149', 'push ax'),
    ('seg_232A_02.asm', '114A', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '114D', 'xor dx, dx'),
    ('seg_232A_02.asm', '114F', 'push dx'),
    ('seg_232A_02.asm', '1150', 'push ax'),
    ('seg_232A_02.asm', '1151', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1156', 'push ax'),
    ('seg_232A_02.asm', '1157', 'push 0'),
    ('seg_232A_02.asm', '1159', 'push 1'),
    ('seg_232A_02.asm', '115B', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '115E', 'xor dx, dx'),
    ('seg_232A_02.asm', '1160', 'mov cx, ax'),
    ('seg_232A_02.asm', '1162', 'mov bx, dx'),
    ('seg_232A_02.asm', '1164', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1167', 'xor dx, dx'),
    ('seg_232A_02.asm', '1169', 'not dx'),
    ('seg_232A_02.asm', '116B', 'neg ax'),
    ('seg_232A_02.asm', '116D', 'sbb dx, -1'),
    ('seg_232A_02.asm', '1170', 'add ax, 1'),
    ('seg_232A_02.asm', '1173', 'adc dx, 0'),
    ('seg_232A_02.asm', '1176', 'add ax, cx'),
    ('seg_232A_02.asm', '1178', 'adc dx, bx'),
    ('seg_232A_02.asm', '117A', 'push dx'),
    ('seg_232A_02.asm', '117B', 'push ax'),
    ('seg_232A_02.asm', '117C', 'call far 24BC:04C0'),
    ('seg_232A_02.asm', '1181', 'push ax'),
    ('seg_232A_02.asm', '1182', 'push bp'),
    ('seg_232A_02.asm', '1183', 'call 0xfb6'),
    ('seg_232A_02.asm', '1186', 'leave'),
    ('seg_232A_02.asm', '1187', 'retf 0xc'),
    ('seg_26B8_01.asm', '0000', 'push bp'),
    ('seg_26B8_01.asm', '0001', 'mov bp, sp'),
    ('seg_26B8_01.asm', '0003', 'sub sp, 0x50'),
    ('seg_26B8_01.asm', '0006', 'push ds'),
    ('seg_26B8_01.asm', '0007', 'lds si, ptr [bp + 0xc]'),
    ('seg_26B8_01.asm', '000A', 'lea di, [bp - 0x50]'),
    ('seg_26B8_01.asm', '000D', 'push ss'),
    ('seg_26B8_01.asm', '000E', 'pop es'),
    ('seg_26B8_01.asm', '000F', 'cld'),
    ('seg_26B8_01.asm', '0010', 'lodsb al, byte ptr [si]'),
    ('seg_26B8_01.asm', '0011', 'cmp al, 0x4f'),
    ('seg_26B8_01.asm', '0013', 'jb 0x17'),
    ('seg_26B8_01.asm', '0015', 'mov al, 0x4f'),
    ('seg_26B8_01.asm', '0017', 'cwde'),
    ('seg_26B8_01.asm', '0018', 'xchg cx, ax'),
    ('seg_26B8_01.asm', '0019', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26B8_01.asm', '001B', 'xor al, al'),
    ('seg_26B8_01.asm', '001D', 'stosb byte ptr es:[di], al'),
    ('seg_26B8_01.asm', '001E', 'lds dx, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0021', 'mov ah, 0x1a'),
    ('seg_26B8_01.asm', '0023', 'int 0x21   ; INT 21h AH=1A set DTA'),
    ('seg_26B8_01.asm', '0025', 'lea dx, [bp - 0x50]'),
    ('seg_26B8_01.asm', '0028', 'push ss'),
    ('seg_26B8_01.asm', '0029', 'pop ds'),
    ('seg_26B8_01.asm', '002A', 'mov cx, word ptr [bp + 0xa]'),
    ('seg_26B8_01.asm', '002D', 'mov ah, 0x4e'),
    ('seg_26B8_01.asm', '002F', 'int 0x21   ; INT 21h AH=4E find first'),
    ('seg_26B8_01.asm', '0031', 'pop ds'),
    ('seg_26B8_01.asm', '0032', 'les di, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0035', 'call 0x58'),
    ('seg_26B8_01.asm', '0038', 'mov sp, bp'),
    ('seg_26B8_01.asm', '003A', 'pop bp'),
    ('seg_26B8_01.asm', '003B', 'retf 0xa'),
    ('seg_26B8_01.asm', '003E', 'push bp'),
    ('seg_26B8_01.asm', '003F', 'mov bp, sp'),
    ('seg_26B8_01.asm', '0041', 'push ds'),
    ('seg_26B8_01.asm', '0042', 'lds dx, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0045', 'mov ah, 0x1a'),
    ('seg_26B8_01.asm', '0047', 'int 0x21   ; INT 21h AH=1A set DTA'),
    ('seg_26B8_01.asm', '0049', 'pop ds'),
    ('seg_26B8_01.asm', '004A', 'mov ah, 0x4f'),
    ('seg_26B8_01.asm', '004C', 'int 0x21   ; INT 21h AH=4F find next'),
    ('seg_26B8_01.asm', '004E', 'les di, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0051', 'call 0x58'),
    ('seg_26B8_01.asm', '0054', 'pop bp'),
    ('seg_26B8_01.asm', '0055', 'retf 4'),
    ('seg_26B8_01.asm', '0058', 'jb 0x78'),
    ('seg_26B8_01.asm', '005A', 'add di, 0x1e'),
    ('seg_26B8_01.asm', '005D', 'push ds'),
    ('seg_26B8_01.asm', '005E', 'push es'),
    ('seg_26B8_01.asm', '005F', 'pop ds'),
    ('seg_26B8_01.asm', '0060', 'xor al, al'),
    ('seg_26B8_01.asm', '0062', 'mov cx, 0x100'),
    ('seg_26B8_01.asm', '0065', 'cld'),
    ('seg_26B8_01.asm', '0066', 'repne scasb al, byte ptr es:[di]'),
    ('seg_26B8_01.asm', '0068', 'not cl'),
    ('seg_26B8_01.asm', '006A', 'mov al, cl'),
    ('seg_26B8_01.asm', '006C', 'dec di'),
    ('seg_26B8_01.asm', '006D', 'mov si, di'),
    ('seg_26B8_01.asm', '006F', 'dec si'),
    ('seg_26B8_01.asm', '0070', 'std'),
    ('seg_26B8_01.asm', '0071', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26B8_01.asm', '0073', 'stosb byte ptr es:[di], al'),
    ('seg_26B8_01.asm', '0074', 'cld'),
    ('seg_26B8_01.asm', '0075', 'pop ds'),
    ('seg_26B8_01.asm', '0076', 'xor ax, ax'),
    ('seg_26B8_01.asm', '0078', 'mov word ptr [0xf924], ax'),
    ('seg_26B8_01.asm', '007B', 'ret'),
    ('seg_26C9_02.asm', '0A12', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0A14', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0A16', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0A1A', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0A1E', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0A22', 'cld'),
    ('seg_26C9_02.asm', '0A23', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0A25', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_26C9_02.asm', '0B53', 'cld'),
    ('seg_26C9_02.asm', '0B54', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B56', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B58', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0B5C', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B60', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B61', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B62', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B64', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B66', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B68', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B6A', 'retf 4'),
    ('seg_26C9_02.asm', '0B6D', 'cld'),
    ('seg_26C9_02.asm', '0B6E', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B70', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B72', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0B76', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0B7A', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B7E', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B7F', 'cmp al, cl'),
    ('seg_26C9_02.asm', '0B81', 'jbe 0xb85'),
    ('seg_26C9_02.asm', '0B83', 'mov al, cl'),
    ('seg_26C9_02.asm', '0B85', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B86', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B88', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B8A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B8C', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B8E', 'retf 0xa'),
    ('seg_26C9_02.asm', '0B91', 'cld'),
    ('seg_26C9_02.asm', '0B92', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B94', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B96', 'les di, ptr ss:[bx + 0xc]'),
    ('seg_26C9_02.asm', '0B9A', 'lds si, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0B9E', 'mov al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BA0', 'xor ah, ah'),
    ('seg_26C9_02.asm', '0BA2', 'mov cx, word ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0BA6', 'or cx, cx'),
    ('seg_26C9_02.asm', '0BA8', 'jg 0xbad'),
    ('seg_26C9_02.asm', '0BAA', 'mov cx, 1'),
    ('seg_26C9_02.asm', '0BAD', 'add si, cx'),
    ('seg_26C9_02.asm', '0BAF', 'sub ax, cx'),
    ('seg_26C9_02.asm', '0BB1', 'jb 0xbc6'),
    ('seg_26C9_02.asm', '0BB3', 'inc ax'),
    ('seg_26C9_02.asm', '0BB4', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BB8', 'or cx, cx'),
    ('seg_26C9_02.asm', '0BBA', 'jge 0xbbe'),
    ('seg_26C9_02.asm', '0BBC', 'xor cx, cx'),
    ('seg_26C9_02.asm', '0BBE', 'cmp ax, cx'),
    ('seg_26C9_02.asm', '0BC0', 'jbe 0xbc8'),
    ('seg_26C9_02.asm', '0BC2', 'mov ax, cx'),
    ('seg_26C9_02.asm', '0BC4', 'jmp 0xbc8'),
    ('seg_26C9_02.asm', '0BC6', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0BC8', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BC9', 'mov cx, ax'),
    ('seg_26C9_02.asm', '0BCB', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BCD', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BCF', 'retf 8'),
    ('seg_26C9_02.asm', '0BD2', 'cld'),
    ('seg_26C9_02.asm', '0BD3', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0BD5', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0BD7', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0BDB', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BDF', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0BE2', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0BE4', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BE5', 'add byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BE8', 'jae 0xbf2'),
    ('seg_26C9_02.asm', '0BEA', 'mov byte ptr es:[di], 0xff'),
    ('seg_26C9_02.asm', '0BEE', 'mov al, cl'),
    ('seg_26C9_02.asm', '0BF0', 'not al'),
    ('seg_26C9_02.asm', '0BF2', 'add di, cx'),
    ('seg_26C9_02.asm', '0BF4', 'inc di'),
    ('seg_26C9_02.asm', '0BF5', 'mov cl, al'),
    ('seg_26C9_02.asm', '0BF7', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BF9', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_26C9_02.asm', '0BFE', 'push bp'),
    ('seg_26C9_02.asm', '0BFF', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0C01', 'push ds'),
    ('seg_26C9_02.asm', '0C02', 'lds si, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C05', 'cld'),
    ('seg_26C9_02.asm', '0C06', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C07', 'or al, al'),
    ('seg_26C9_02.asm', '0C09', 'je 0xc37'),
    ('seg_26C9_02.asm', '0C0B', 'mov dl, al'),
    ('seg_26C9_02.asm', '0C0D', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0C0F', 'les di, ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C12', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C15', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0C17', 'sub cx, dx'),
    ('seg_26C9_02.asm', '0C19', 'jb 0xc37'),
    ('seg_26C9_02.asm', '0C1B', 'inc cx'),
    ('seg_26C9_02.asm', '0C1C', 'inc di'),
    ('seg_26C9_02.asm', '0C1D', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C1E', 'repne scasb al, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C20', 'jne 0xc37'),
    ('seg_26C9_02.asm', '0C22', 'mov ax, di'),
    ('seg_26C9_02.asm', '0C24', 'mov bx, cx'),
    ('seg_26C9_02.asm', '0C26', 'mov cx, dx'),
    ('seg_26C9_02.asm', '0C28', 'dec cx'),
    ('seg_26C9_02.asm', '0C29', 'repe cmpsb byte ptr [si], byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C2B', 'je 0xc3b'),
    ('seg_26C9_02.asm', '0C2D', 'mov di, ax'),
    ('seg_26C9_02.asm', '0C2F', 'mov cx, bx'),
    ('seg_26C9_02.asm', '0C31', 'mov si, word ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C34', 'inc si'),
    ('seg_26C9_02.asm', '0C35', 'jmp 0xc1d'),
    ('seg_26C9_02.asm', '0C37', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0C39', 'jmp 0xc3f'),
    ('seg_26C9_02.asm', '0C3B', 'dec ax'),
    ('seg_26C9_02.asm', '0C3C', 'sub ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C3F', 'pop ds'),
    ('seg_26C9_02.asm', '0C40', 'pop bp'),
    ('seg_26C9_02.asm', '0C41', 'retf 8'),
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
    ('seg_24BC_01.asm', '0222', 'push bp'),
    ('seg_24BC_01.asm', '0223', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0225', 'mov cx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0229', 'push cx'),
    ('seg_24BC_01.asm', '022A', 'shr cx, 1'),
    ('seg_24BC_01.asm', '022C', 'cld'),
    ('seg_24BC_01.asm', '022D', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0231', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0235', 'mov ah, al'),
    ('seg_24BC_01.asm', '0237', 'rep stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0239', 'pop cx'),
    ('seg_24BC_01.asm', '023A', 'and cx, 1'),
    ('seg_24BC_01.asm', '023D', 'rep stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '023F', 'leave'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
    ('seg_24BC_01.asm', '034B', 'push bp'),
    ('seg_24BC_01.asm', '034C', 'mov bp, sp'),
    ('seg_24BC_01.asm', '034E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0352', 'jbe 0x369'),
    ('seg_24BC_01.asm', '0354', 'push ds'),
    ('seg_24BC_01.asm', '0355', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0359', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '035D', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0361', 'cld'),
    ('seg_24BC_01.asm', '0362', 'jcxz 0x368'),
    ('seg_24BC_01.asm', '0364', 'inc di'),
    ('seg_24BC_01.asm', '0365', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0366', 'loop 0x364'),
    ('seg_24BC_01.asm', '0368', 'pop ds'),
    ('seg_24BC_01.asm', '0369', 'leave'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
    ('seg_24BC_01.asm', '0277', 'push bp'),
    ('seg_24BC_01.asm', '0278', 'mov bp, sp'),
    ('seg_24BC_01.asm', '027A', 'push ds'),
    ('seg_24BC_01.asm', '027B', 'lds si, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '027F', 'les di, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0283', 'cld'),
    ('seg_24BC_01.asm', '0284', 'xor cx, cx'),
    ('seg_24BC_01.asm', '0286', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0287', 'mov cl, al'),
    ('seg_24BC_01.asm', '0289', 'jcxz 0x28f'),
    ('seg_24BC_01.asm', '028B', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '028C', 'inc di'),
    ('seg_24BC_01.asm', '028D', 'loop 0x28b'),
    ('seg_24BC_01.asm', '028F', 'pop ds'),
    ('seg_24BC_01.asm', '0290', 'leave'),
    ('seg_24BC_01.asm', '0291', 'retf 8'),
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_1B55_01.asm', '0256', "db 01 2E ; .."),
    ('seg_1B55_01.asm', '0307', "pstr '.1-0'"),
    ('seg_1B55_01.asm', '0368', "pstr 'Looking for saved games...'"),
    ('seg_1B55_01.asm', '0383', "pstr '*.1-0'"),
    ('seg_1B55_01.asm', '0389', "pstr 'Cannot find any saved games'"),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for name, addr, text in DATA_LINES:
        lines = [' '.join(ln.split()) for ln in (T216.T189.CODE / name).read_text().splitlines() if ln.startswith(addr + ' ')]
        if lines != [addr + ' ' + text]:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model

SCREEN_ROWS, SCREEN_COLS = 25, 80
ROWS = T237.ROWS                                # 0494: 232A:0FD7(n, 9, ...): nine names to a window
MAX_FILES = T237.MAX_FILES                      # 02E8: the search stops at 40 files
NAME_COL, NAME_MAX = 27, 12                     # 044A: the column 0x1C (1-based) of the names; 029E: a name keeps 12 characters
FIRST_ROW = 14                                  # 040F: the counter starts at 0xE and is raised before each name
BAR_COL, BAR_WIDTH = 26, 18                     # 0468 ... 046C: 232A:0203(row, 0x1B, 0x12)
BAR_AT = 13                                     # 045F ... 0464: the row of the bar is DS:0EA6 + 0xE (1-based)
NAME_ATTR, BAR_ATTR = 0x1F, 0x70                # 043A, 0203
FIRST_SEL, FIRST_TOP = DS[0xEA6], DS[0xEA8]     # DS:0EA6, DS:0EA8: the first selection and the first listed file (the word's high byte DS:0EA9 is 0: the table is pinned)
MASK, EXTENSION = '*.1-0', '.1-0'               # cs:0383 (03BF ... 03C5), cs:0307 (032A ... 032F)
DOT = '.'                                       # cs:0256 (0277 ... 0282)
LEFT, UP, DOWN, RIGHT, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 7, 5, 6, 8, 9, 0xA, 0xB, 0xC, 2, 1
GAME_ON = re.compile(r'GAME NAME: (\S+)')
QUESTION = 'Do you want to load a saved game'


def saved_name(file_name):
    """1B55:0258: the file name up to the first point (26C9:0BFE finds it), at most 12 characters (26C9:0B6D)."""
    at = file_name.find(DOT) + 1                # 26C9:0BFE: the position of the point, 0 when there is none
    return (file_name[:at - 1] if at else '')[:NAME_MAX]


def find_saved(file_names):
    """1B55:02A9: the names the search finds, in the order DOS returns them, at most 40; `file_names` are the files the search gives."""
    return [saved_name(f) for f in file_names[:MAX_FILES]]


def file_of(name):
    """1B55:030C 0310 ... 032F: the name of the choice and the extension, the string 24BC:14EE then splits."""
    return name + EXTENSION


class SavedList:
    def __init__(self, names, sel=FIRST_SEL, top=FIRST_TOP):
        self.names = list(names)[:MAX_FILES]
        self.n = len(self.names)
        self.sel, self.top = sel, top

    def press(self, code):
        """1B55:03A5 0499 ... 04A3: the key moves the selection (232A:0FD7, F234); the code 2 ends the list; no other key does."""
        if code == RETURN:
            return True
        self.sel, self.top = T237.move(self.sel, self.top, self.n, code)
        return False

    def chosen(self):
        """04A5 ... 04AE: the file number sel + top - 1 (from 0), given to 030C."""
        return self.names[self.sel + self.top - 2]

    def window(self):
        """0414 ... 0459: the names drawn, from the first listed one, at most nine."""
        return [self.names[i - 1] for i in range(self.top, self.top + ROWS) if i <= self.n]


def layer(addr):
    """232A:052F: a stored screen: (the character, written) of each cell, the cells a stored screen does not write left as they are."""
    buf = bytearray(T216.CELLS)
    T216.decode_block(addr, buf)
    rows = T236.stored(addr)
    return [[(rows[r].ljust(SCREEN_COLS)[c], buf[r * 160 + c * 2] != 0) for c in range(SCREEN_COLS)] for r in range(SCREEN_ROWS)]


def screen(lst):
    """1B55:03F1 ... 0480: the title (DS:6AE8, drawn by 1B55:0CF2), then DS:8238 and DS:4366 over it, then the names; the bar is only an attribute."""
    cells = [[' '] * SCREEN_COLS for _ in range(SCREEN_ROWS)]
    for addr in (0x6AE8, 0x8238, 0x4366):
        for r, row in enumerate(layer(addr)):
            for c, (ch, written) in enumerate(row):
                if written:
                    cells[r][c] = ch
    for k, text in enumerate(lst.window()):
        for i, ch in enumerate(text):
            cells[FIRST_ROW + k][NAME_COL + i] = ch
    return [''.join(r).rstrip() for r in cells]


def highlighted(lst):
    """0203 over the row sel + 0xE (1-based): [the 0-based row, the text of the 18 cells]."""
    k = lst.sel - 1
    text = lst.window()[k] if k < len(lst.window()) else ''
    return [[BAR_AT + lst.sel, text]]


def is_list(lines):
    return len(lines) == SCREEN_ROWS and any('hit ◄┘ to select' in l for l in lines) and any(l.rstrip().endswith('saved game') for l in lines)


def apply_keys(lst, keys):
    done = False
    for name in keys:
        done = lst.press(T236.code_of(name))
        if done:
            break
    return done


def restored(steps, i):
    """The files the last restart before the step i restored: the saved games the search finds, in name order (the order the directory holds them is not recorded)."""
    names = None
    for _, st in steps[:i + 1]:
        if st.get('restart'):
            names = sorted(st['restart']['restored_files'])
    return names


def walk(steps):
    """One session: [{'screens': [(path, drawn, bar)], 'ended', 'chosen', 'game'}], the loaded games that show no list."""
    found, lst, current, direct = [], None, None, 0
    for i, (path, st) in enumerate(steps):
        lines = st['text'].split('\n')
        if is_list(lines):
            if lst is None:
                files = restored(steps, i)
                if not files:
                    continue
                lst = SavedList(find_saved(files))
                current = {'screens': []}
                found.append(current)
            elif apply_keys(lst, st['keys']):
                current['early'] = True
            current['screens'].append((path, screen(lst) == [l.rstrip() for l in lines], st.get('highlighted') == highlighted(lst)))
        elif lst is not None:
            current['ended'] = apply_keys(lst, st['keys'])
            current['chosen'] = lst.chosen()
            m = GAME_ON.search(st['text'])
            current['game'] = m.group(1) if m else None
            lst = None
        elif i and QUESTION in steps[i - 1][1]['text'] and st['keys'] == ['y']:
            direct += 1
    return found, direct


def invariants(sessions_):
    """(the counts, the failures) of the committed sessions: every list screen and its bar are the model's, the list ends on Return, and the game it loads is the file chosen."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        found, direct = walk(steps)
        c['loaded without a list'] += direct
        for lst in found:
            c['lists'] += 1
            for path, drawn, bar in lst['screens']:
                c['list screens'] += 1
                c['screens drawn'] += drawn
                c['bars right'] += bar
                if not drawn or not bar:
                    bad.append((path, drawn, bar))
            if lst.get('early') or not lst.get('ended'):
                bad.append((folder, 'not ended by Return'))
                continue
            if lst['game'] != lst['chosen']:
                bad.append((folder, 'game', lst['game'], lst['chosen']))
            else:
                c['games of the choice'] += 1
    return {k: v for k, v in sorted(c.items()) if v}, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T241 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T241 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(T236.sessions())
    if bad or not counts:
        raise SystemExit(f'T241 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T241 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T241 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T241', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
