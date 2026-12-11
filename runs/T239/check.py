#!/usr/bin/env python3
"""T239: the opening question of the game (1B55:0CF2 with 232A:06E5, 0555, 0795, 0098; the title DS:6AE8): the message row, the accepted keys and the branch, against the committed sessions.

    python3 runs/T239/check.py --check       the listing and the tables (committed); the committed sessions: every question screen is the model's drawing, and the answer keys lead where the model says
    python3 runs/T239/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F236 cites are present (the question, the message row, the wait for a key and the string routines they call) and the tables it reads (the title DS:6AE8, the key set DS:A2CA, the attributes DS:A2A6).
2. The sessions (committed step records under runs/T42, T43, T44, 80 x 25 text): every screen that shows the question is the title with the model's 25th row; the answer that follows (n or y) leads to the name prompt, or to the saved games.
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
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xa2ca, 32): '4da1d1fe2acf5c1c8ca092f90bc6499247e3611b666a3b0eb4c7679fa243cca7',      # the set of the keys the question accepts (232A:0795)
    (0xa2a6, 2): '2951615453d56a659e6f6cb95bc9619d035fd2045b35d89c7b7bfe5d9ebe3b58',      # the attributes of the message row and of its letters (232A:0555)
    (0x6ae8, 297): '7846051309fd7dca22b218a2fa1f8aff89c59af645e330ce690b6bab6b89047f',      # the stored title screen (1B55:0CF2)
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_02.asm', '0CF2', 'enter 4, 0'),
    ('seg_1B55_02.asm', '0CF6', 'mov di, 0x6ae8'),
    ('seg_1B55_02.asm', '0CF9', 'push ds'),
    ('seg_1B55_02.asm', '0CFA', 'push di'),
    ('seg_1B55_02.asm', '0CFB', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0CFE', 'push ds'),
    ('seg_1B55_02.asm', '0CFF', 'push di'),
    ('seg_1B55_02.asm', '0D00', 'call far 232A:052F'),
    ('seg_1B55_02.asm', '0D05', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_02.asm', '0D09', 'push es'),
    ('seg_1B55_02.asm', '0D0A', 'push di'),
    ('seg_1B55_02.asm', '0D0B', 'les di, ptr [0xdd58]'),
    ('seg_1B55_02.asm', '0D0F', 'push es'),
    ('seg_1B55_02.asm', '0D10', 'push di'),
    ('seg_1B55_02.asm', '0D11', 'push 0xfa0'),
    ('seg_1B55_02.asm', '0D14', 'call far 26C9:0A12'),
    ('seg_1B55_02.asm', '0D19', 'mov di, 0xc99'),
    ('seg_1B55_02.asm', '0D1C', 'push cs'),
    ('seg_1B55_02.asm', '0D1D', 'push di'),
    ('seg_1B55_02.asm', '0D1E', 'call far 232A:06E5'),
    ('seg_1B55_02.asm', '0D23', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0D26', 'mov al, 0'),
    ('seg_1B55_02.asm', '0D28', 'or al, al'),
    ('seg_1B55_02.asm', '0D2A', 'je 0xd32'),
    ('seg_1B55_02.asm', '0D2C', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D30', 'jne 0xd36'),
    ('seg_1B55_02.asm', '0D32', 'mov al, 0'),
    ('seg_1B55_02.asm', '0D34', 'jmp 0xd38'),
    ('seg_1B55_02.asm', '0D36', 'mov al, 1'),
    ('seg_1B55_02.asm', '0D38', 'push ax'),
    ('seg_1B55_02.asm', '0D39', 'mov di, 0xcba'),
    ('seg_1B55_02.asm', '0D3C', 'push cs'),
    ('seg_1B55_02.asm', '0D3D', 'push di'),
    ('seg_1B55_02.asm', '0D3E', 'call far 232A:0098'),
    ('seg_1B55_02.asm', '0D43', 'or al, al'),
    ('seg_1B55_02.asm', '0D45', 'je 0xd4b'),
    ('seg_1B55_02.asm', '0D47', 'mov byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D4B', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D4F', 'jne 0xd5c'),
    ('seg_1B55_02.asm', '0D51', 'call 0xae5'),
    ('seg_1B55_02.asm', '0D54', 'push 1'),
    ('seg_1B55_02.asm', '0D56', 'push cs'),
    ('seg_1B55_02.asm', '0D57', 'call 0x730'),
    ('seg_1B55_02.asm', '0D5A', 'jmp 0xd90'),
    ('seg_1B55_02.asm', '0D5C', 'push 1'),
    ('seg_1B55_02.asm', '0D5E', 'push 1'),
    ('seg_1B55_02.asm', '0D60', 'push cs'),
    ('seg_1B55_02.asm', '0D61', 'call 0xc3a'),
    ('seg_1B55_02.asm', '0D64', 'or al, al'),
    ('seg_1B55_02.asm', '0D66', 'jne 0xd73'),
    ('seg_1B55_02.asm', '0D68', 'push 1'),
    ('seg_1B55_02.asm', '0D6A', 'call far 232A:1194'),
    ('seg_1B55_02.asm', '0D6F', 'or al, al'),
    ('seg_1B55_02.asm', '0D71', 'jne 0xd5c'),
    ('seg_1B55_02.asm', '0D73', 'push 0'),
    ('seg_1B55_02.asm', '0D75', 'push cs'),
    ('seg_1B55_02.asm', '0D76', 'call 0x730'),
    ('seg_1B55_02.asm', '0D79', 'push 1'),
    ('seg_1B55_02.asm', '0D7B', 'push 0'),
    ('seg_1B55_02.asm', '0D7D', 'push cs'),
    ('seg_1B55_02.asm', '0D7E', 'call 0xc3a'),
    ('seg_1B55_02.asm', '0D81', 'or al, al'),
    ('seg_1B55_02.asm', '0D83', 'jne 0xd90'),
    ('seg_1B55_02.asm', '0D85', 'push 1'),
    ('seg_1B55_02.asm', '0D87', 'call far 232A:1194'),
    ('seg_1B55_02.asm', '0D8C', 'or al, al'),
    ('seg_1B55_02.asm', '0D8E', 'jne 0xd79'),
    ('seg_1B55_02.asm', '0D90', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D94', 'jne 0xd99'),
    ('seg_1B55_02.asm', '0D96', 'call 0xba1'),
    ('seg_1B55_02.asm', '0D99', 'mov al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '0098', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '009C', 'mov bx, ss'),
    ('seg_232A_01.asm', '009E', 'mov es, bx'),
    ('seg_232A_01.asm', '00A0', 'mov bx, ds'),
    ('seg_232A_01.asm', '00A2', 'cld'),
    ('seg_232A_01.asm', '00A3', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00A6', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00A9', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '00AA', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '00AC', 'jb 0xb0'),
    ('seg_232A_01.asm', '00AE', 'mov al, 0x50'),
    ('seg_232A_01.asm', '00B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '00B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '00B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '00B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '00B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00BB', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '00BE', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_232A_01.asm', '00C2', 'je 0xce'),
    ('seg_232A_01.asm', '00C4', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00C7', 'push ss'),
    ('seg_232A_01.asm', '00C8', 'push di'),
    ('seg_232A_01.asm', '00C9', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '00CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '00D1', 'leave'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
    ('seg_232A_01.asm', '06E5', 'enter 0x152, 0'),
    ('seg_232A_01.asm', '06E9', 'mov bx, ss'),
    ('seg_232A_01.asm', '06EB', 'mov es, bx'),
    ('seg_232A_01.asm', '06ED', 'mov bx, ds'),
    ('seg_232A_01.asm', '06EF', 'cld'),
    ('seg_232A_01.asm', '06F0', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '06F3', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '06F6', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '06F7', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '06F9', 'jb 0x6fd'),
    ('seg_232A_01.asm', '06FB', 'mov al, 0x50'),
    ('seg_232A_01.asm', '06FD', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '06FE', 'xchg cx, ax'),
    ('seg_232A_01.asm', '06FF', 'xor ch, ch'),
    ('seg_232A_01.asm', '0701', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0703', 'mov ds, bx'),
    ('seg_232A_01.asm', '0705', 'call far 24BC:0568'),
    ('seg_232A_01.asm', '070A', 'lea di, [bp - 0x152]'),
    ('seg_232A_01.asm', '070E', 'push ss'),
    ('seg_232A_01.asm', '070F', 'push di'),
    ('seg_232A_01.asm', '0710', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0713', 'push ss'),
    ('seg_232A_01.asm', '0714', 'push di'),
    ('seg_232A_01.asm', '0715', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '071A', 'mov di, 0x6dd'),
    ('seg_232A_01.asm', '071D', 'push cs'),
    ('seg_232A_01.asm', '071E', 'push di'),
    ('seg_232A_01.asm', '071F', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '0724', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0727', 'push ss'),
    ('seg_232A_01.asm', '0728', 'push di'),
    ('seg_232A_01.asm', '0729', 'push 0x50'),
    ('seg_232A_01.asm', '072B', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '0730', 'push 0x19'),
    ('seg_232A_01.asm', '0732', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0735', 'push ss'),
    ('seg_232A_01.asm', '0736', 'push di'),
    ('seg_232A_01.asm', '0737', 'mov di, 0xdd58'),
    ('seg_232A_01.asm', '073A', 'push ds'),
    ('seg_232A_01.asm', '073B', 'push di'),
    ('seg_232A_01.asm', '073C', 'push cs'),
    ('seg_232A_01.asm', '073D', 'call 0x555'),
    ('seg_232A_01.asm', '0740', 'mov di, 0xa2ca'),
    ('seg_232A_01.asm', '0743', 'push ds'),
    ('seg_232A_01.asm', '0744', 'push di'),
    ('seg_232A_01.asm', '0745', 'push cs'),
    ('seg_232A_01.asm', '0746', 'call 0x795'),
    ('seg_232A_01.asm', '0749', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_01.asm', '074C', 'push ax'),
    ('seg_232A_01.asm', '074D', 'call far 26C9:1986'),
    ('seg_232A_01.asm', '0752', 'cmp al, 0x59'),
    ('seg_232A_01.asm', '0754', 'mov al, 0'),
    ('seg_232A_01.asm', '0756', 'jne 0x759'),
    ('seg_232A_01.asm', '0758', 'inc ax'),
    ('seg_232A_01.asm', '0759', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '075C', 'call far 24BC:0598'),
    ('seg_232A_01.asm', '0761', 'mov byte ptr [0xde88], 0'),
    ('seg_232A_01.asm', '0766', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '0769', 'leave'),
    ('seg_232A_01.asm', '076A', 'retf 4'),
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
    ('seg_232A_01.asm', '0795', 'enter 0x20, 0'),
    ('seg_232A_01.asm', '0799', 'mov bx, ss'),
    ('seg_232A_01.asm', '079B', 'mov es, bx'),
    ('seg_232A_01.asm', '079D', 'mov bx, ds'),
    ('seg_232A_01.asm', '079F', 'cld'),
    ('seg_232A_01.asm', '07A0', 'lea di, [bp - 0x20]'),
    ('seg_232A_01.asm', '07A3', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '07A6', 'mov cx, 0x20'),
    ('seg_232A_01.asm', '07A9', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '07AB', 'mov ds, bx'),
    ('seg_232A_01.asm', '07AD', 'push cs'),
    ('seg_232A_01.asm', '07AE', 'call 0x99b'),
    ('seg_232A_01.asm', '07B1', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_01.asm', '07B4', 'mov ah, 1'),
    ('seg_232A_01.asm', '07B6', 'mov dx, 0x20'),
    ('seg_232A_01.asm', '07B9', 'call far 26C9:0E1F'),
    ('seg_232A_01.asm', '07BE', 'mov di, dx'),
    ('seg_232A_01.asm', '07C0', 'test byte ptr [bp + di - 0x20], al'),
    ('seg_232A_01.asm', '07C3', 'je 0x7ad'),
    ('seg_232A_01.asm', '07C5', 'leave'),
    ('seg_232A_01.asm', '07C6', 'retf 4'),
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
    ('seg_26C9_02.asm', '0E1F', 'mov ch, al'),
    ('seg_26C9_02.asm', '0E21', 'mov cl, 3'),
    ('seg_26C9_02.asm', '0E23', 'shr ch, cl'),
    ('seg_26C9_02.asm', '0E25', 'sub ch, dh'),
    ('seg_26C9_02.asm', '0E27', 'jb 0xe3a'),
    ('seg_26C9_02.asm', '0E29', 'cmp ch, dl'),
    ('seg_26C9_02.asm', '0E2B', 'jae 0xe3a'),
    ('seg_26C9_02.asm', '0E2D', 'mov dl, ch'),
    ('seg_26C9_02.asm', '0E2F', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0E31', 'and al, 7'),
    ('seg_26C9_02.asm', '0E33', 'mov cl, al'),
    ('seg_26C9_02.asm', '0E35', 'mov al, ah'),
    ('seg_26C9_02.asm', '0E37', 'rol al, cl'),
    ('seg_26C9_02.asm', '0E39', 'retf'),
    ('seg_26C9_02.asm', '0E3A', 'cdq'),
    ('seg_26C9_02.asm', '0E3B', 'xchg dx, ax'),
    ('seg_26C9_02.asm', '0E3C', 'xor dx, dx'),
    ('seg_26C9_02.asm', '0E3E', 'retf'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_24BC_01.asm', '0568', 'push bp'),
    ('seg_24BC_01.asm', '0569', 'mov bp, sp'),
    ('seg_24BC_01.asm', '056B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '0570', 'je 0x596'),
    ('seg_24BC_01.asm', '0572', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '0577', 'jne 0x596'),
    ('seg_24BC_01.asm', '0579', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '057C', 'shl ax, 1'),
    ('seg_24BC_01.asm', '057E', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '0582', 'add di, ax'),
    ('seg_24BC_01.asm', '0584', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '0588', 'push es'),
    ('seg_24BC_01.asm', '0589', 'push di'),
    ('seg_24BC_01.asm', '058A', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '058D', 'push ds'),
    ('seg_24BC_01.asm', '058E', 'push di'),
    ('seg_24BC_01.asm', '058F', 'push 0xa0'),
    ('seg_24BC_01.asm', '0592', 'push cs'),
    ('seg_24BC_01.asm', '0593', 'call 0x1c2'),
    ('seg_24BC_01.asm', '0596', 'leave'),
    ('seg_24BC_01.asm', '0597', 'retf'),
    ('seg_24BC_01.asm', '0598', 'push bp'),
    ('seg_24BC_01.asm', '0599', 'mov bp, sp'),
    ('seg_24BC_01.asm', '059B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '05A0', 'je 0x5c6'),
    ('seg_24BC_01.asm', '05A2', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '05A7', 'jne 0x5c6'),
    ('seg_24BC_01.asm', '05A9', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '05AC', 'push ds'),
    ('seg_24BC_01.asm', '05AD', 'push di'),
    ('seg_24BC_01.asm', '05AE', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '05B1', 'shl ax, 1'),
    ('seg_24BC_01.asm', '05B3', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '05B7', 'add di, ax'),
    ('seg_24BC_01.asm', '05B9', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '05BD', 'push es'),
    ('seg_24BC_01.asm', '05BE', 'push di'),
    ('seg_24BC_01.asm', '05BF', 'push 0xa0'),
    ('seg_24BC_01.asm', '05C2', 'push cs'),
    ('seg_24BC_01.asm', '05C3', 'call 0x1c2'),
    ('seg_24BC_01.asm', '05C6', 'leave'),
    ('seg_24BC_01.asm', '05C7', 'retf'),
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
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_1B55_02.asm', '0C99', "pstr 'Do you want to load a saved game'"),
    ('seg_1B55_02.asm', '0CBA', "pstr 'To load a saved game you must purchase the full version'"),
    ('seg_232A_01.asm', '0548', "db 01 20 02 2E 2E ; . ..."),
    ('seg_232A_01.asm', '054D', "pstr '? (Y/N)'"),
    ('seg_232A_01.asm', '06DD', "pstr '? (Y/N)'"),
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
ROW = 24                                        # 06FD ... 073D: 232A:0555(.., row 0x19, ..): the 0-based row of the message
LINE = 0x50                                     # 06F9 ... 06FB, 0699 ... : the width of the row, and the longest string the routines keep
FILL = '■'                                      # 05E1, 0614: the byte 0xFE
QUESTION = 'Do you want to load a saved game'    # 1B55:0D19 ... 0D1E: the string at cs:0C99
SUFFIX = '? (Y/N)'                              # 071A ... 0724: the string at cs:06DD
BLANK, DOTS = ' ', '..'                         # cs:0548 (0575 ... 05B6) and cs:054A (0620 ... 062F)
LETTERS = SUFFIX                                # cs:054D (0663 ... 066D)
ROW_ATTR, BLINK_ATTR, LETTER_ATTR = DS[0xA2A6], 0x82, DS[0xA2A7]     # 0633, 064D, 06A0: the attributes of the row, of a row with '..', of the two letters
YES = 0x59                                      # 0752: 'Y' after 26C9:1986
KEYS = bytes(DS[0xA2CA + i] for i in range(32))  # 0740 ... 0746: the set 232A:0795 waits for
ESCAPE = 1
NAME_PROMPT = 'Please enter name of new game'   # the first line of F233's prompt: T236 recognises it in the 25th row


def clip(s):
    """26C9:0B6D(s, 0x50): the string kept to 80 characters."""
    return s[:LINE]


def padded(msg):
    """232A:0555 0575 ... 05C2: a blank in front unless the message starts with one, a blank behind."""
    if msg[:1] != BLANK:
        msg = clip(BLANK + msg)
    return clip(msg + BLANK)


def row_text(msg):
    """0555 05C7 ... 061C: the message centred in a row of 80 cells, filled with the byte 0xFE on both sides (the move at 05F5 copes with the overlap: 24BC:01C2)."""
    msg = padded(msg)
    n = len(msg)
    pos = ((LINE - n) >> 1) + 1
    return FILL * (pos - 1) + msg + FILL * (LINE - n - pos + 1)


def attributes(line):
    """0555 0620 ... 06D4: the row's attribute (0x82 when it holds '..'), then the attribute of the two letters of the first '? (Y/N)' (the cells 2 and 4 after the first character of it): [(the 0-based cell, the attribute)]."""
    cells = [(c, BLINK_ATTR if DOTS in line else ROW_ATTR) for c in range(len(line))]
    at = line.find(LETTERS)
    if at >= 0:
        for c in (at + 3, at + 5):
            cells[c] = (c, LETTER_ATTR)
    return cells


def question_row(msg=QUESTION):
    """232A:06E5: the message with '? (Y/N)' appended, drawn by 0555."""
    return row_text(clip(msg + SUFFIX))


def accepted(code):
    """232A:0795, 26C9:0E1F: a key ends the wait when its bit is in the set of 32 bytes."""
    return bool(KEYS[code >> 3] >> (code & 7) & 1)


def upper(code):
    """26C9:1986: a letter a ... z in capitals."""
    return code - 0x20 if 0x61 <= code <= 0x7A else code


def answer(code):
    """232A:06E5 0749 ... 0759: 1 for Y or y, 0 for every other key of the set; None for a key that does not end the wait."""
    if not accepted(code):
        return None
    return 1 if upper(code) == YES else 0


def branch(yes):
    """1B55:0CF2 0D2C ... 0D4B (the purchase message 232A:0098 is called with the flag 0 and leaves the answer): 'new' asks the name, the season and the players; 'load' goes to the saved games."""
    return 'load' if yes else 'new'


def template_rows():
    return [r.ljust(SCREEN_COLS) for r in T236.stored(0x6AE8)]


def screen(msg=QUESTION):
    """1B55:0CF6 ... 0D14 and 232A:06E5: the title (DS:6AE8) with the question on the 25th row."""
    rows = [r.rstrip() for r in template_rows()]
    rows[ROW] = question_row(msg).rstrip()
    return rows


def is_question(lines):
    return len(lines) == SCREEN_ROWS and QUESTION in lines[ROW]


def decide(keys):
    """The first key of the steps' keys that ends the wait: the answer, or None."""
    for name in keys:
        got = answer(T236.code_of(name))
        if got is not None:
            return got
    return None


def reached(text):
    """What the screen after the answer is: 'name' (the prompt of F233), 'list' (the list of saved games), 'menu' (the main menu), None."""
    lines = text.split('\n')
    if len(lines) == SCREEN_ROWS and lines[ROW].startswith(NAME_PROMPT):
        return 'name'
    if 'use ↓↑ to move' in text and 'saved game' in text:
        return 'list'
    if '║ NEXT PLAYER' in text or '║ PLAY NEXT GAME' in text:
        return 'menu'
    return None


def invariants(sessions_):
    """(the counts, the failures) of the committed sessions: every screen that shows the question is the model's, and the answer leads where the branch says."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        for i, (path, st) in enumerate(steps):
            lines = st['text'].split('\n')
            if not is_question(lines):
                continue
            c['questions'] += 1
            if screen() == [l.rstrip() for l in lines]:
                c['questions drawn'] += 1
            else:
                bad.append((path, 'drawn'))
            if i + 1 >= len(steps):
                c['questions unanswered'] += 1
                continue
            nxt = steps[i + 1][1]
            yes = decide(nxt['keys'])
            if yes is None:
                bad.append((path, 'no answer', nxt['keys']))
                continue
            c['answered ' + ('yes' if yes else 'no')] += 1
            seen = reached(nxt['text'])
            if branch(yes) == 'new':
                if seen == 'name':
                    c['name prompts after no'] += 1
                else:
                    bad.append((path, 'no', seen))
            elif seen in ('list', 'menu'):
                c['saved games after yes: ' + seen] += 1
            else:
                bad.append((path, 'yes', seen))
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T239 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T239 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(T236.sessions())
    if bad or not counts:
        raise SystemExit(f'T239 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T239 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T239 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T239', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
