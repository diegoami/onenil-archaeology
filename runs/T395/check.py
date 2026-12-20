#!/usr/bin/env python3
"""T395: the match-message routine `0AB9:0577` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`message_oracle.py`) with what
is another routine's stubbed (the runtime's string routines of `26C9` run for real).""" 
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't395_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('message_oracle')
MODEL = _load('model')
RECORD = HERE / 'message-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines); the string routines of 26C9 run for real
    ('0AB9', '0577'): ('seg_0AB9_01.asm', 'a8f1aa2f97dcf5663e4595670c5ea2bdf7021b5713dcac2a693d250eda69063e', 450),
    ('26C9', '0B53'): ('seg_26C9_02.asm', 'ded06905e65fb7e3b080b0103a84eef2e4b8586fc7accea19204524756f4d191', 13),
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),
    ('26C9', '0B6D'): ('seg_26C9_02.asm', 'bdd4c4329c47440d084d23df54e6fe57bea3636f2d59f009125c5d8432b9ff5c', 18),
    ('26C9', '0B91'): ('seg_26C9_02.asm', '757fe86ee002235cb014022fe132b8ff26d77564e4cd872c825c1c2ca760ad31', 34),
    ('26C9', '0C81'): ('seg_26C9_02.asm', '349cdfccfcc5b00dda924a9afa537d5ce3840a04471a9fbb45158ded778269b3', 12),
}
CITED = [   # (file, address, the listing's text): every instruction of 0577
    ('seg_0AB9_01.asm', '0577', 'enter 0x40a, 0'),
    ('seg_0AB9_01.asm', '057B', 'call far 24BC:126D'),
    ('seg_0AB9_01.asm', '0580', 'or al, al'),
    ('seg_0AB9_01.asm', '0582', 'jne 0x595'),
    ('seg_0AB9_01.asm', '0584', 'mov di, 0x502'),
    ('seg_0AB9_01.asm', '0587', 'push cs'),
    ('seg_0AB9_01.asm', '0588', 'push di'),
    ('seg_0AB9_01.asm', '0589', 'call far 232A:06E5'),
    ('seg_0AB9_01.asm', '058E', 'or al, al'),
    ('seg_0AB9_01.asm', '0590', 'jne 0x595'),
    ('seg_0AB9_01.asm', '0592', 'jmp 0x9b9'),
    ('seg_0AB9_01.asm', '0595', 'push 0x19'),
    ('seg_0AB9_01.asm', '0597', 'mov di, 0x52c'),
    ('seg_0AB9_01.asm', '059A', 'push cs'),
    ('seg_0AB9_01.asm', '059B', 'push di'),
    ('seg_0AB9_01.asm', '059C', 'mov di, 0xdd58'),
    ('seg_0AB9_01.asm', '059F', 'push ds'),
    ('seg_0AB9_01.asm', '05A0', 'push di'),
    ('seg_0AB9_01.asm', '05A1', 'call far 232A:0555'),
    ('seg_0AB9_01.asm', '05A6', 'xor ax, ax'),
    ('seg_0AB9_01.asm', '05A8', 'mov word ptr [0xdf02], ax'),
    ('seg_0AB9_01.asm', '05AB', 'mov ax, word ptr [0xdf04]'),
    ('seg_0AB9_01.asm', '05AE', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_01.asm', '05B1', 'mov word ptr [0xdf04], 4'),
    ('seg_0AB9_01.asm', '05B7', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '05BA', 'push ds'),
    ('seg_0AB9_01.asm', '05BB', 'push di'),
    ('seg_0AB9_01.asm', '05BC', 'push 2'),
    ('seg_0AB9_01.asm', '05BE', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '05C3', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '05C6', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_01.asm', '05CA', 'push ss'),
    ('seg_0AB9_01.asm', '05CB', 'push di'),
    ('seg_0AB9_01.asm', '05CC', 'mov ax, word ptr [0xd6e6]'),
    ('seg_0AB9_01.asm', '05CF', 'shl ax, 4'),
    ('seg_0AB9_01.asm', '05D2', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_01.asm', '05D6', 'add di, ax'),
    ('seg_0AB9_01.asm', '05D8', 'add di, 0xfff0'),
    ('seg_0AB9_01.asm', '05DC', 'push es'),
    ('seg_0AB9_01.asm', '05DD', 'push di'),
    ('seg_0AB9_01.asm', '05DE', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '05E3', 'mov di, 0x53a'),
    ('seg_0AB9_01.asm', '05E6', 'push cs'),
    ('seg_0AB9_01.asm', '05E7', 'push di'),
    ('seg_0AB9_01.asm', '05E8', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '05ED', 'mov ax, word ptr [0xd6e4]'),
    ('seg_0AB9_01.asm', '05F0', 'shl ax, 4'),
    ('seg_0AB9_01.asm', '05F3', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_01.asm', '05F7', 'add di, ax'),
    ('seg_0AB9_01.asm', '05F9', 'add di, 0xfff0'),
    ('seg_0AB9_01.asm', '05FD', 'push es'),
    ('seg_0AB9_01.asm', '05FE', 'push di'),
    ('seg_0AB9_01.asm', '05FF', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0604', 'lea di, [bp - 0x30a]'),
    ('seg_0AB9_01.asm', '0608', 'push ss'),
    ('seg_0AB9_01.asm', '0609', 'push di'),
    ('seg_0AB9_01.asm', '060A', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '060D', 'push ds'),
    ('seg_0AB9_01.asm', '060E', 'push di'),
    ('seg_0AB9_01.asm', '060F', 'push 2'),
    ('seg_0AB9_01.asm', '0611', 'call far 26C9:0C81'),
    ('seg_0AB9_01.asm', '0616', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '061B', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '061F', 'push ss'),
    ('seg_0AB9_01.asm', '0620', 'push di'),
    ('seg_0AB9_01.asm', '0621', 'push 0x80'),
    ('seg_0AB9_01.asm', '0624', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0629', 'lea di, [bp - 0x87]'),
    ('seg_0AB9_01.asm', '062D', 'push ss'),
    ('seg_0AB9_01.asm', '062E', 'push di'),
    ('seg_0AB9_01.asm', '062F', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '0633', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0635', 'push ax'),
    ('seg_0AB9_01.asm', '0636', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '063B', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '063E', 'lea di, [bp - 0x30a]'),
    ('seg_0AB9_01.asm', '0642', 'push ss'),
    ('seg_0AB9_01.asm', '0643', 'push di'),
    ('seg_0AB9_01.asm', '0644', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_01.asm', '0648', 'push ss'),
    ('seg_0AB9_01.asm', '0649', 'push di'),
    ('seg_0AB9_01.asm', '064A', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_01.asm', '064E', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_01.asm', '0651', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0653', 'mov si, ax'),
    ('seg_0AB9_01.asm', '0655', 'shl ax, 1'),
    ('seg_0AB9_01.asm', '0657', 'add ax, si'),
    ('seg_0AB9_01.asm', '0659', 'mov dx, ax'),
    ('seg_0AB9_01.asm', '065B', 'imul ax, word ptr [0xd6e6], 0xae'),
    ('seg_0AB9_01.asm', '0661', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_01.asm', '0665', 'add di, ax'),
    ('seg_0AB9_01.asm', '0667', 'add di, dx'),
    ('seg_0AB9_01.asm', '0669', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_0AB9_01.asm', '066E', 'push ax'),
    ('seg_0AB9_01.asm', '066F', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_01.asm', '0673', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_01.asm', '0676', 'push ax'),
    ('seg_0AB9_01.asm', '0677', 'call far 1B55:142B'),
    ('seg_0AB9_01.asm', '067C', 'call far 24BC:005A'),
    ('seg_0AB9_01.asm', '0681', 'lea di, [bp - 0x40a]'),
    ('seg_0AB9_01.asm', '0685', 'push ss'),
    ('seg_0AB9_01.asm', '0686', 'push di'),
    ('seg_0AB9_01.asm', '0687', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '068A', 'push ds'),
    ('seg_0AB9_01.asm', '068B', 'push di'),
    ('seg_0AB9_01.asm', '068C', 'push 2'),
    ('seg_0AB9_01.asm', '068E', 'call far 26C9:0C81'),
    ('seg_0AB9_01.asm', '0693', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0698', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '069C', 'push ss'),
    ('seg_0AB9_01.asm', '069D', 'push di'),
    ('seg_0AB9_01.asm', '069E', 'push 0x80'),
    ('seg_0AB9_01.asm', '06A1', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '06A6', 'lea di, [bp - 0x87]'),
    ('seg_0AB9_01.asm', '06AA', 'push ss'),
    ('seg_0AB9_01.asm', '06AB', 'push di'),
    ('seg_0AB9_01.asm', '06AC', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '06B0', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '06B2', 'push ax'),
    ('seg_0AB9_01.asm', '06B3', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '06B8', 'or al, al'),
    ('seg_0AB9_01.asm', '06BA', 'je 0x6cc'),
    ('seg_0AB9_01.asm', '06BC', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '06BF', 'push ds'),
    ('seg_0AB9_01.asm', '06C0', 'push di'),
    ('seg_0AB9_01.asm', '06C1', 'push 2'),
    ('seg_0AB9_01.asm', '06C3', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '06C8', 'or al, al'),
    ('seg_0AB9_01.asm', '06CA', 'jne 0x6d0'),
    ('seg_0AB9_01.asm', '06CC', 'mov al, 0'),
    ('seg_0AB9_01.asm', '06CE', 'jmp 0x6d2'),
    ('seg_0AB9_01.asm', '06D0', 'mov al, 1'),
    ('seg_0AB9_01.asm', '06D2', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '06D5', 'mov byte ptr [bp - 0x88], 0'),
    ('seg_0AB9_01.asm', '06DA', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_01.asm', '06DD', 'mov word ptr [bp - 0x10c], ax'),
    ('seg_0AB9_01.asm', '06E1', 'mov ax, 1'),
    ('seg_0AB9_01.asm', '06E4', 'cmp ax, word ptr [bp - 0x10c]'),
    ('seg_0AB9_01.asm', '06E8', 'jbe 0x6ed'),
    ('seg_0AB9_01.asm', '06EA', 'jmp 0x8bd'),
    ('seg_0AB9_01.asm', '06ED', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_01.asm', '06F0', 'jmp 0x6f5'),
    ('seg_0AB9_01.asm', '06F2', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '06F5', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '06F8', 'shl di, 1'),
    ('seg_0AB9_01.asm', '06FA', 'mov si, di'),
    ('seg_0AB9_01.asm', '06FC', 'shl di, 1'),
    ('seg_0AB9_01.asm', '06FE', 'add di, si'),
    ('seg_0AB9_01.asm', '0700', 'add di, 0xa52a'),
    ('seg_0AB9_01.asm', '0704', 'push ds'),
    ('seg_0AB9_01.asm', '0705', 'pop es'),
    ('seg_0AB9_01.asm', '0706', 'cmp byte ptr es:[di], 0xff'),
    ('seg_0AB9_01.asm', '070A', 'jne 0x714'),
    ('seg_0AB9_01.asm', '070C', 'mov word ptr [bp - 4], 0x6a4'),
    ('seg_0AB9_01.asm', '0711', 'jmp 0x8b1'),
    ('seg_0AB9_01.asm', '0714', 'lea di, [bp - 0x310]'),
    ('seg_0AB9_01.asm', '0718', 'push ss'),
    ('seg_0AB9_01.asm', '0719', 'push di'),
    ('seg_0AB9_01.asm', '071A', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '071E', 'push ss'),
    ('seg_0AB9_01.asm', '071F', 'push di'),
    ('seg_0AB9_01.asm', '0720', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '0725', 'lea di, [bp - 0x210]'),
    ('seg_0AB9_01.asm', '0729', 'push ss'),
    ('seg_0AB9_01.asm', '072A', 'push di'),
    ('seg_0AB9_01.asm', '072B', 'push word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '072E', 'push bp'),
    ('seg_0AB9_01.asm', '072F', 'call 0x3e4'),
    ('seg_0AB9_01.asm', '0732', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0737', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '073B', 'push ss'),
    ('seg_0AB9_01.asm', '073C', 'push di'),
    ('seg_0AB9_01.asm', '073D', 'push 0x80'),
    ('seg_0AB9_01.asm', '0740', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0745', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_01.asm', '0748', 'cdq'),
    ('seg_0AB9_01.asm', '0749', 'mov cx, ax'),
    ('seg_0AB9_01.asm', '074B', 'mov bx, dx'),
    ('seg_0AB9_01.asm', '074D', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '0750', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '0752', 'cmp dx, bx'),
    ('seg_0AB9_01.asm', '0754', 'jl 0x75c'),
    ('seg_0AB9_01.asm', '0756', 'jg 0x785'),
    ('seg_0AB9_01.asm', '0758', 'cmp ax, cx'),
    ('seg_0AB9_01.asm', '075A', 'jae 0x785'),
    ('seg_0AB9_01.asm', '075C', 'lea di, [bp - 0x210]'),
    ('seg_0AB9_01.asm', '0760', 'push ss'),
    ('seg_0AB9_01.asm', '0761', 'push di'),
    ('seg_0AB9_01.asm', '0762', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '0766', 'push ss'),
    ('seg_0AB9_01.asm', '0767', 'push di'),
    ('seg_0AB9_01.asm', '0768', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '076D', 'mov di, 0x543'),
    ('seg_0AB9_01.asm', '0770', 'push cs'),
    ('seg_0AB9_01.asm', '0771', 'push di'),
    ('seg_0AB9_01.asm', '0772', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0777', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '077B', 'push ss'),
    ('seg_0AB9_01.asm', '077C', 'push di'),
    ('seg_0AB9_01.asm', '077D', 'push 0x80'),
    ('seg_0AB9_01.asm', '0780', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0785', 'cmp byte ptr [bp - 0x88], 0x48'),
    ('seg_0AB9_01.asm', '078A', 'jae 0x78f'),
    ('seg_0AB9_01.asm', '078C', 'jmp 0x84b'),
    ('seg_0AB9_01.asm', '078F', 'mov byte ptr [bp - 5], 0x48'),
    ('seg_0AB9_01.asm', '0793', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_01.asm', '0796', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0798', 'mov di, ax'),
    ('seg_0AB9_01.asm', '079A', 'cmp byte ptr [bp + di - 0x88], 0x20'),
    ('seg_0AB9_01.asm', '079F', 'je 0x7a6'),
    ('seg_0AB9_01.asm', '07A1', 'dec byte ptr [bp - 5]'),
    ('seg_0AB9_01.asm', '07A4', 'jmp 0x793'),
    ('seg_0AB9_01.asm', '07A6', 'lea di, [bp - 0x210]'),
    ('seg_0AB9_01.asm', '07AA', 'push ss'),
    ('seg_0AB9_01.asm', '07AB', 'push di'),
    ('seg_0AB9_01.asm', '07AC', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '07B0', 'push ss'),
    ('seg_0AB9_01.asm', '07B1', 'push di'),
    ('seg_0AB9_01.asm', '07B2', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_01.asm', '07B5', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '07B7', 'inc ax'),
    ('seg_0AB9_01.asm', '07B8', 'push ax'),
    ('seg_0AB9_01.asm', '07B9', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_01.asm', '07BC', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '07BE', 'mov dx, ax'),
    ('seg_0AB9_01.asm', '07C0', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '07C4', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '07C6', 'sub ax, dx'),
    ('seg_0AB9_01.asm', '07C8', 'push ax'),
    ('seg_0AB9_01.asm', '07C9', 'call far 26C9:0B91'),
    ('seg_0AB9_01.asm', '07CE', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_01.asm', '07D2', 'push ss'),
    ('seg_0AB9_01.asm', '07D3', 'push di'),
    ('seg_0AB9_01.asm', '07D4', 'push 0x80'),
    ('seg_0AB9_01.asm', '07D7', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '07DC', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_01.asm', '07DF', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '07E1', 'dec ax'),
    ('seg_0AB9_01.asm', '07E2', 'mov byte ptr [bp - 0x88], al'),
    ('seg_0AB9_01.asm', '07E6', 'lea di, [bp - 0x310]'),
    ('seg_0AB9_01.asm', '07EA', 'push ss'),
    ('seg_0AB9_01.asm', '07EB', 'push di'),
    ('seg_0AB9_01.asm', '07EC', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '07F0', 'push ss'),
    ('seg_0AB9_01.asm', '07F1', 'push di'),
    ('seg_0AB9_01.asm', '07F2', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '07F7', 'lea di, [bp - 0x210]'),
    ('seg_0AB9_01.asm', '07FB', 'push ss'),
    ('seg_0AB9_01.asm', '07FC', 'push di'),
    ('seg_0AB9_01.asm', '07FD', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '0800', 'push ds'),
    ('seg_0AB9_01.asm', '0801', 'push di'),
    ('seg_0AB9_01.asm', '0802', 'push 2'),
    ('seg_0AB9_01.asm', '0804', 'call far 26C9:0C81'),
    ('seg_0AB9_01.asm', '0809', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '080E', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '0812', 'push ss'),
    ('seg_0AB9_01.asm', '0813', 'push di'),
    ('seg_0AB9_01.asm', '0814', 'push 0x80'),
    ('seg_0AB9_01.asm', '0817', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '081C', 'cmp byte ptr [bp - 6], 0'),
    ('seg_0AB9_01.asm', '0820', 'je 0x837'),
    ('seg_0AB9_01.asm', '0822', 'lea di, [bp - 0x87]'),
    ('seg_0AB9_01.asm', '0826', 'push ss'),
    ('seg_0AB9_01.asm', '0827', 'push di'),
    ('seg_0AB9_01.asm', '0828', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '082C', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '082E', 'push ax'),
    ('seg_0AB9_01.asm', '082F', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '0834', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '0837', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_01.asm', '083B', 'push ss'),
    ('seg_0AB9_01.asm', '083C', 'push di'),
    ('seg_0AB9_01.asm', '083D', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '0841', 'push ss'),
    ('seg_0AB9_01.asm', '0842', 'push di'),
    ('seg_0AB9_01.asm', '0843', 'push 0x80'),
    ('seg_0AB9_01.asm', '0846', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '084B', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_01.asm', '084E', 'cdq'),
    ('seg_0AB9_01.asm', '084F', 'mov cx, ax'),
    ('seg_0AB9_01.asm', '0851', 'mov bx, dx'),
    ('seg_0AB9_01.asm', '0853', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '0856', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '0858', 'cmp dx, bx'),
    ('seg_0AB9_01.asm', '085A', 'jne 0x8b1'),
    ('seg_0AB9_01.asm', '085C', 'cmp ax, cx'),
    ('seg_0AB9_01.asm', '085E', 'jne 0x8b1'),
    ('seg_0AB9_01.asm', '0860', 'lea di, [bp - 0x310]'),
    ('seg_0AB9_01.asm', '0864', 'push ss'),
    ('seg_0AB9_01.asm', '0865', 'push di'),
    ('seg_0AB9_01.asm', '0866', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '086A', 'push ss'),
    ('seg_0AB9_01.asm', '086B', 'push di'),
    ('seg_0AB9_01.asm', '086C', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '0871', 'lea di, [bp - 0x210]'),
    ('seg_0AB9_01.asm', '0875', 'push ss'),
    ('seg_0AB9_01.asm', '0876', 'push di'),
    ('seg_0AB9_01.asm', '0877', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '087A', 'push ds'),
    ('seg_0AB9_01.asm', '087B', 'push di'),
    ('seg_0AB9_01.asm', '087C', 'push 2'),
    ('seg_0AB9_01.asm', '087E', 'call far 26C9:0C81'),
    ('seg_0AB9_01.asm', '0883', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0888', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '088C', 'push ss'),
    ('seg_0AB9_01.asm', '088D', 'push di'),
    ('seg_0AB9_01.asm', '088E', 'push 0x80'),
    ('seg_0AB9_01.asm', '0891', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0896', 'cmp byte ptr [bp - 6], 0'),
    ('seg_0AB9_01.asm', '089A', 'je 0x8b1'),
    ('seg_0AB9_01.asm', '089C', 'lea di, [bp - 0x87]'),
    ('seg_0AB9_01.asm', '08A0', 'push ss'),
    ('seg_0AB9_01.asm', '08A1', 'push di'),
    ('seg_0AB9_01.asm', '08A2', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '08A6', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '08A8', 'push ax'),
    ('seg_0AB9_01.asm', '08A9', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '08AE', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '08B1', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_01.asm', '08B4', 'cmp ax, word ptr [bp - 0x10c]'),
    ('seg_0AB9_01.asm', '08B8', 'je 0x8bd'),
    ('seg_0AB9_01.asm', '08BA', 'jmp 0x6f2'),
    ('seg_0AB9_01.asm', '08BD', 'cmp byte ptr [bp - 6], 0'),
    ('seg_0AB9_01.asm', '08C1', 'je 0x8d2'),
    ('seg_0AB9_01.asm', '08C3', 'mov di, 0x970'),
    ('seg_0AB9_01.asm', '08C6', 'push ds'),
    ('seg_0AB9_01.asm', '08C7', 'push di'),
    ('seg_0AB9_01.asm', '08C8', 'push 2'),
    ('seg_0AB9_01.asm', '08CA', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '08CF', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '08D2', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_01.asm', '08D6', 'push ss'),
    ('seg_0AB9_01.asm', '08D7', 'push di'),
    ('seg_0AB9_01.asm', '08D8', 'mov di, 0x547'),
    ('seg_0AB9_01.asm', '08DB', 'push cs'),
    ('seg_0AB9_01.asm', '08DC', 'push di'),
    ('seg_0AB9_01.asm', '08DD', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '08E2', 'mov ax, word ptr [0xd6e6]'),
    ('seg_0AB9_01.asm', '08E5', 'shl ax, 4'),
    ('seg_0AB9_01.asm', '08E8', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_01.asm', '08EC', 'add di, ax'),
    ('seg_0AB9_01.asm', '08EE', 'add di, 0xfff0'),
    ('seg_0AB9_01.asm', '08F2', 'push es'),
    ('seg_0AB9_01.asm', '08F3', 'push di'),
    ('seg_0AB9_01.asm', '08F4', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '08F9', 'mov di, 0x555'),
    ('seg_0AB9_01.asm', '08FC', 'push cs'),
    ('seg_0AB9_01.asm', '08FD', 'push di'),
    ('seg_0AB9_01.asm', '08FE', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0903', 'lea di, [bp - 0x30a]'),
    ('seg_0AB9_01.asm', '0907', 'push ss'),
    ('seg_0AB9_01.asm', '0908', 'push di'),
    ('seg_0AB9_01.asm', '0909', 'mov al, byte ptr [0xd0c5]'),
    ('seg_0AB9_01.asm', '090C', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '090E', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '0910', 'push dx'),
    ('seg_0AB9_01.asm', '0911', 'push ax'),
    ('seg_0AB9_01.asm', '0912', 'call far 232A:07C9'),
    ('seg_0AB9_01.asm', '0917', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '091C', 'mov di, 0x555'),
    ('seg_0AB9_01.asm', '091F', 'push cs'),
    ('seg_0AB9_01.asm', '0920', 'push di'),
    ('seg_0AB9_01.asm', '0921', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0926', 'mov ax, word ptr [0xd6e4]'),
    ('seg_0AB9_01.asm', '0929', 'shl ax, 4'),
    ('seg_0AB9_01.asm', '092C', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_01.asm', '0930', 'add di, ax'),
    ('seg_0AB9_01.asm', '0932', 'add di, 0xfff0'),
    ('seg_0AB9_01.asm', '0936', 'push es'),
    ('seg_0AB9_01.asm', '0937', 'push di'),
    ('seg_0AB9_01.asm', '0938', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '093D', 'mov di, 0x555'),
    ('seg_0AB9_01.asm', '0940', 'push cs'),
    ('seg_0AB9_01.asm', '0941', 'push di'),
    ('seg_0AB9_01.asm', '0942', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0947', 'lea di, [bp - 0x40a]'),
    ('seg_0AB9_01.asm', '094B', 'push ss'),
    ('seg_0AB9_01.asm', '094C', 'push di'),
    ('seg_0AB9_01.asm', '094D', 'mov al, byte ptr [0xd0c4]'),
    ('seg_0AB9_01.asm', '0950', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0952', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '0954', 'push dx'),
    ('seg_0AB9_01.asm', '0955', 'push ax'),
    ('seg_0AB9_01.asm', '0956', 'call far 232A:07C9'),
    ('seg_0AB9_01.asm', '095B', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0960', 'lea di, [bp - 0x88]'),
    ('seg_0AB9_01.asm', '0964', 'push ss'),
    ('seg_0AB9_01.asm', '0965', 'push di'),
    ('seg_0AB9_01.asm', '0966', 'push 0x80'),
    ('seg_0AB9_01.asm', '0969', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '096E', 'cmp byte ptr [bp - 6], 0'),
    ('seg_0AB9_01.asm', '0972', 'je 0x9a3'),
    ('seg_0AB9_01.asm', '0974', 'lea di, [bp - 0x87]'),
    ('seg_0AB9_01.asm', '0978', 'push ss'),
    ('seg_0AB9_01.asm', '0979', 'push di'),
    ('seg_0AB9_01.asm', '097A', 'mov al, byte ptr [bp - 0x88]'),
    ('seg_0AB9_01.asm', '097E', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0980', 'push ax'),
    ('seg_0AB9_01.asm', '0981', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '0986', 'or al, al'),
    ('seg_0AB9_01.asm', '0988', 'je 0x99a'),
    ('seg_0AB9_01.asm', '098A', 'mov di, 0x972'),
    ('seg_0AB9_01.asm', '098D', 'push ds'),
    ('seg_0AB9_01.asm', '098E', 'push di'),
    ('seg_0AB9_01.asm', '098F', 'push 1'),
    ('seg_0AB9_01.asm', '0991', 'call far 232A:11E3'),
    ('seg_0AB9_01.asm', '0996', 'or al, al'),
    ('seg_0AB9_01.asm', '0998', 'jne 0x99e'),
    ('seg_0AB9_01.asm', '099A', 'mov al, 0'),
    ('seg_0AB9_01.asm', '099C', 'jmp 0x9a0'),
    ('seg_0AB9_01.asm', '099E', 'mov al, 1'),
    ('seg_0AB9_01.asm', '09A0', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_01.asm', '09A3', 'cmp byte ptr [bp - 6], 0'),
    ('seg_0AB9_01.asm', '09A7', 'jne 0x9b3'),
    ('seg_0AB9_01.asm', '09A9', 'mov di, 0x557'),
    ('seg_0AB9_01.asm', '09AC', 'push cs'),
    ('seg_0AB9_01.asm', '09AD', 'push di'),
    ('seg_0AB9_01.asm', '09AE', 'call far 24BC:0702'),
    ('seg_0AB9_01.asm', '09B3', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_01.asm', '09B6', 'mov word ptr [0xdf04], ax'),
    ('seg_0AB9_01.asm', '09B9', 'leave'),
    ('seg_0AB9_01.asm', '09BA', 'ret'),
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


CALL_SITES = {
    '0577': ('call 0x(?:577|10577|ffff0577)\\b', [('seg_0AB9_21.asm', 'E1D1')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems



FUZZ = [(1, 200)]
DATA = ORACLE.data()
MASK = (0xD7B2, 0xD7D6)            # the segment's record pointers, which the oracle writes
FILL = 0x00
WORDS = [b'ab', b'cde', b'fghij', b'kl', b'mnopqr', b'st', b'uvwxyz', b'hello', b'x', b'against']


class Code:
    """The code segment's committed bytes (the string constants `cs:0x502 ...`)."""

    def get(self, at):
        return ORACLE.image()[0x0AB9 * 16 + at]


MODEL.configure(ORACLE.SS_SEG, ORACLE.DS_SEG, 0x0AB9)


def pascal(text):
    return bytes([len(text)]) + text


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def sentence(rng, low, high):
    out = b''
    while len(out) < rng.randrange(low, high):
        out += rng.choice(WORDS) + b' '
    return out[:-1] if rng.random() < 0.5 else out


def case(rng):
    names = b''.join(pascal(sentence(rng, 3, 14)[:15]).ljust(16, b'\0') for _ in range(180))
    table = bytes(rng.randrange(256) for _ in range(0xAE * 180 + 0x100))
    limit = rng.choice([1, 2, 3, 4, 6])
    sentinel = rng.random() < 0.3
    entries = bytearray()
    for i in range(0, 10):
        entries += bytes([rng.choice([0, 1, 2, 7])]) + bytes(5)
    if sentinel:
        limit = 0x6A4
        k = rng.randrange(1, 5)
        entries = bytes(entries)
        entries = entries[:6 * k] + bytes([0xFF]) + entries[6 * k + 1:]
        table_entries = bytes(entries)
    else:
        table_entries = bytes(entries)
        for i in range(1, limit + 1):
            assert table_entries[6 * i] != 0xFF
    ds = {0x380: limit.to_bytes(2, 'little'), 0xA52A: table_entries, 0xD6E6: bytes([rng.randrange(1, 9), 0]), 0xD6E4: bytes([rng.randrange(1, 9), 0]),
          0xD0C5: bytes([rng.randrange(256)]), 0xD0C4: bytes([rng.randrange(256)]), 0xDF02: bytes([5, 5]), 0xDF04: bytes([rng.randrange(256), rng.randrange(256)]),
          0x970: bytes([0x0D, 0x0A, 0x41, 0x42])}
    state = {'p8': {}, 'p15': {}, 'clubs': {}, 'names': names, 'table': table, 'game': bytes([rng.randrange(256)]) + bytes(0x3F), 'ds': ds,
             'stack': {0xF000: bytes([FILL]) * 0xFF0}}
    lines = [sentence(rng, 2, 90) for _ in range(12)]
    values = {'ok126d': [rng.choice([0, 1, 1])], 'ok06e5': [rng.choice([0, 1])], 'ok11e3': [rng.choice([0, 1, 1, 1, 2, 0x100]) for _ in range(80)],
              'line': lines, 'num': [str(rng.randrange(0, 255)).encode() for _ in range(2)]}
    return state, {}, values


_MACHINE = {}


def run_machine(state, args, values):
    return ORACLE.message(state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, bp, model=MODEL):
    return model.message(state, image(state), Code(), {k: list(x) for k, x in values.items()}, bp, FILL)


def machine_events(events):
    out = []
    for name, w, bp, frame, df in events:
        if name == 'f142b':
            w = (w[0] & 0xFF, w[1] & 0xFF)                       # the pushed bytes' high halves are what AH held
        out.append((name, tuple(w), frame, df))
    return out


def model_events(events):
    out = []
    for name, w, bp, frame, df in events:
        out.append((name, tuple((x & 0xFF) for x in w) if name == 'f142b' else tuple(w), frame, df))
    return out


def problems_of(state, args, values, model=MODEL, label='', out=None):
    out = run_machine(state, args, values) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    bp = out['events'][0][2]
    try:
        events, mem = run_model(state, args, values, bp, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got, want = machine_events(out['events']), model_events(events)
    if [(n, w, d) for n, w, f, d in got] != [(n, w, d) for n, w, f, d in want]:
        problems.append(f'{label}: calls {[(n, w, d) for n, w, f, d in got][:5]}... != model {[(n, w, d) for n, w, f, d in want][:5]}...')
    else:
        for k, ((n, w, f, d), (n2, w2, f2, d2)) in enumerate(zip(got, want)):
            if f != f2:
                at = [i for i in range(len(f)) if f[i] != f2[i]][0]
                problems.append(f'{label}: the frame at call {k} ({n}) differs at {at - MODEL.FRAME:+#x}: {f[at]:#x}, the model says {f2[at]:#x}')
                break
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        if not given and n not in _MACHINE:                      # the machine code's run does not depend on the model: it is made once
            _MACHINE[n] = run_machine(state, args, values)
        problems += problems_of(state, args, values, model, f'case {n}', None if given else _MACHINE[n])
    return problems


def named(**kw):
    """A hand-made state: the list of `kw['limit']` entries, every `1B..` answer `kw['ok']`."""
    state, args, values = case(random.Random(1))
    state['ds'][0x380] = (kw.get('limit', 2)).to_bytes(2, 'little')
    state['ds'][0xA52A] = bytes([1, 0, 0, 0, 0, 0]) * 10
    values['ok126d'] = [kw.get('first', 1)]
    values['ok06e5'] = [kw.get('second', 1)]
    values['ok11e3'] = [kw.get('ok', 1)] * 80
    values['line'] = [kw.get('text', b'a b')] * 12
    return state, args, values


CLAIMS = [      # (name, the arguments of `named`, the calls by name in order)
    ('neither check passes: nothing else happens', {'first': 0, 'second': 0}, ['ok126d', 'ok06e5']),
    ('the first check passing opens the window and builds the lines (limit 2)', {'first': 1, 'limit': 2},
     ['ok126d', 'f0555', 'ok11e3', 'ok11e3', 'f142b', 'f005a', 'ok11e3', 'ok11e3', 'line', 'line', 'ok11e3', 'ok11e3', 'num', 'num', 'ok11e3', 'ok11e3']),
    ('the second check alone also opens it', {'first': 0, 'second': 1, 'limit': 1},
     ['ok126d', 'ok06e5', 'f0555', 'ok11e3', 'ok11e3', 'f142b', 'f005a', 'ok11e3', 'ok11e3', 'line', 'ok11e3', 'ok11e3', 'num', 'num', 'ok11e3', 'ok11e3']),
    ('every check failing ends with the alert 0702', {'ok': 0, 'limit': 1},
     ['ok126d', 'f0555', 'ok11e3', 'ok11e3', 'f142b', 'f005a', 'ok11e3', 'line', 'num', 'num', 'f0702']),
    ('a line of 0x48 characters or more is cut at its last space and the rest carried to the next line', {'limit': 1, 'text': b'abcd efgh ijkl mnop qrst uvwx yzab cdef ghij klmn opqr stuv wxyz abcd efgh'},
     ['ok126d', 'f0555', 'ok11e3', 'ok11e3', 'f142b', 'f005a', 'ok11e3', 'ok11e3', 'line', 'ok11e3', 'ok11e3', 'ok11e3', 'num', 'num', 'ok11e3', 'ok11e3']),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, names in CLAIMS:
        state, args, values = named(**kw)
        out = run_machine(state, args, values)
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events = run_model(state, args, values, out['events'][0][2], model)[0]
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    hist = {'alert 0702': 0, 'refused at once': 0, 'trimmed lines': 0, 'sentinel list': 0}
    for state, args, values in cases:
        out = run_machine(state, args, values)
        names = [e[0] for e in out['events']]
        hist['alert 0702'] += int(names[-1] == 'f0702')
        hist['refused at once'] += int(names == ['ok126d', 'ok06e5'])
        hist['sentinel list'] += int(int.from_bytes(state['ds'][0x380], 'little') == 0x6A4)
        hist['trimmed lines'] += int(names.count('ok11e3') > 6)
    return {'schema': 'message/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T395 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T395 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
