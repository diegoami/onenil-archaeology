#!/usr/bin/env python3
"""T398: the bid screen's price path `01EF:0B1F` (the club's asking price and the default bid) with the price routines `070C`, `485D`, `49D7`, `265B`, `342F` and the library's `0A2A`, `0A67`, `04C0`, `04FA`, all
run as the listings have them: the listings, the rule against the record.

    python3 runs/T398/check.py --check       the listings (digests of the ten routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the four tables, the answers of the draw), the record
    python3 runs/T398/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't398_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('01EF', '0B1F'): ('seg_01EF_01.asm', 'ea3187fa87553405724dbf26981558c6d6a90865c17b612f300ae9dbf3cacaf2', 188),
    ('01EF', '070C'): ('seg_01EF_01.asm', 'aca812b8f54498fa8e5513a4b17c064e4f6742d33db20b6e3767eece00a54ebd', 66),
    ('1B55', '49D7'): ('seg_1B55_07.asm', '2df1227c1b4d534cff01e8de34910ad0f30155f21f82d480d75d1382ecf8baaf', 36),
    ('1B55', '485D'): ('seg_1B55_07.asm', '4cbdc79fcf63350f6c6399a2ecccb92ecd9fa81871d235ead90df0d41cbe1b17', 146),
    ('1B55', '265B'): ('seg_1B55_04.asm', '719c8ad98c106daf5cff810216647ad6b326f8524aa980b8b143387809ab1d7a', 36),
    ('06E8', '342F'): ('seg_06E8_05.asm', '96cf62d911e2e16e7926fc7b33e0a28e8d3a7bc321a65bb1b7fc4d2281476fa0', 23),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
    ('26C9', '0A67'): ('seg_26C9_02.asm', '94a7ef4165d590d0174e6e96ec2a7c393006272bc9209df50b06791509905ba7', 97),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),
}
CITED = [   # (file, address, the listing's text): every instruction of the routines and the `ret` of each routine that is replaced by a stub
    ('seg_01EF_01.asm', '0B1F', 'enter 0x10, 0'),
    ('seg_01EF_01.asm', '0B23', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B26', 'shl ax, 3'),
    ('seg_01EF_01.asm', '0B29', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '0B2D', 'add di, ax'),
    ('seg_01EF_01.asm', '0B2F', 'mov word ptr [bp - 0x10], di'),
    ('seg_01EF_01.asm', '0B32', 'mov word ptr [bp - 0xe], es'),
    ('seg_01EF_01.asm', '0B35', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0B39', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B3D', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B3F', 'mov di, ax'),
    ('seg_01EF_01.asm', '0B41', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0B45', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B47', 'push ax'),
    ('seg_01EF_01.asm', '0B48', 'call far 1B55:265B'),
    ('seg_01EF_01.asm', '0B4D', 'mov dx, ax'),
    ('seg_01EF_01.asm', '0B4F', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B52', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B56', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B58', 'add ax, 0xffb0'),
    ('seg_01EF_01.asm', '0B5B', 'cmp ax, dx'),
    ('seg_01EF_01.asm', '0B5D', 'jge 0xb91'),
    ('seg_01EF_01.asm', '0B5F', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B63', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B65', 'mov word ptr [bp - 0xc], ax'),
    ('seg_01EF_01.asm', '0B68', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B6B', 'call far 1B55:49D7'),
    ('seg_01EF_01.asm', '0B70', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B73', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '0B77', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B7A', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '0B7F', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0B82', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '0B85', 'mov al, byte ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0B88', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B8B', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '0B8F', 'jmp 0xbb0'),
    ('seg_01EF_01.asm', '0B91', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B94', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0B98', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B9C', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B9E', 'mov di, ax'),
    ('seg_01EF_01.asm', '0BA0', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0BA4', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0BA6', 'push ax'),
    ('seg_01EF_01.asm', '0BA7', 'call 0x70c'),
    ('seg_01EF_01.asm', '0BAA', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0BAD', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '0BB0', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BB3', 'lea di, [bp - 4]'),
    ('seg_01EF_01.asm', '0BB6', 'push ss'),
    ('seg_01EF_01.asm', '0BB7', 'push di'),
    ('seg_01EF_01.asm', '0BB8', 'call far 06E8:342F'),
    ('seg_01EF_01.asm', '0BBD', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BC0', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '0BC5', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0BC8', 'mov word ptr [bp - 6], dx'),
    ('seg_01EF_01.asm', '0BCB', 'mov byte ptr [0x9a2a], 0'),
    ('seg_01EF_01.asm', '0BD0', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BD3', 'call far 0AB9:95B3'),
    ('seg_01EF_01.asm', '0BD8', 'mov di, 0x145e'),
    ('seg_01EF_01.asm', '0BDB', 'push ds'),
    ('seg_01EF_01.asm', '0BDC', 'push di'),
    ('seg_01EF_01.asm', '0BDD', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0BE0', 'push ds'),
    ('seg_01EF_01.asm', '0BE1', 'push di'),
    ('seg_01EF_01.asm', '0BE2', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0BE7', 'mov byte ptr [bp - 9], 0'),
    ('seg_01EF_01.asm', '0BEB', 'cmp byte ptr [bp - 9], 0'),
    ('seg_01EF_01.asm', '0BEF', 'je 0xbf4'),
    ('seg_01EF_01.asm', '0BF1', 'jmp 0xcfe'),
    ('seg_01EF_01.asm', '0BF4', 'mov di, 0x1862'),
    ('seg_01EF_01.asm', '0BF7', 'push ds'),
    ('seg_01EF_01.asm', '0BF8', 'push di'),
    ('seg_01EF_01.asm', '0BF9', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0BFC', 'push ds'),
    ('seg_01EF_01.asm', '0BFD', 'push di'),
    ('seg_01EF_01.asm', '0BFE', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C03', 'mov di, 0x1746'),
    ('seg_01EF_01.asm', '0C06', 'push ds'),
    ('seg_01EF_01.asm', '0C07', 'push di'),
    ('seg_01EF_01.asm', '0C08', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0C0B', 'push ds'),
    ('seg_01EF_01.asm', '0C0C', 'push di'),
    ('seg_01EF_01.asm', '0C0D', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C12', 'mov word ptr [0xdd64], 0x70'),
    ('seg_01EF_01.asm', '0C18', 'push word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0C1B', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0C1E', 'push 0xc'),
    ('seg_01EF_01.asm', '0C20', 'push 0x4c'),
    ('seg_01EF_01.asm', '0C22', 'call far 1B55:101E'),
    ('seg_01EF_01.asm', '0C27', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_01.asm', '0C2B', 'push es'),
    ('seg_01EF_01.asm', '0C2C', 'push di'),
    ('seg_01EF_01.asm', '0C2D', 'les di, ptr [0xdd58]'),
    ('seg_01EF_01.asm', '0C31', 'push es'),
    ('seg_01EF_01.asm', '0C32', 'push di'),
    ('seg_01EF_01.asm', '0C33', 'push 0xfa0'),
    ('seg_01EF_01.asm', '0C36', 'call far 26C9:0A12'),
    ('seg_01EF_01.asm', '0C3B', 'call far 232A:099B'),
    ('seg_01EF_01.asm', '0C40', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_01.asm', '0C45', 'jne 0xc4a'),
    ('seg_01EF_01.asm', '0C47', 'jmp 0xcfe'),
    ('seg_01EF_01.asm', '0C4A', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_01.asm', '0C4D', 'cmp al, 5'),
    ('seg_01EF_01.asm', '0C4F', 'jb 0xcb0'),
    ('seg_01EF_01.asm', '0C51', 'cmp al, 0xc'),
    ('seg_01EF_01.asm', '0C53', 'ja 0xcb0'),
    ('seg_01EF_01.asm', '0C55', 'mov di, 0x145e'),
    ('seg_01EF_01.asm', '0C58', 'push ds'),
    ('seg_01EF_01.asm', '0C59', 'push di'),
    ('seg_01EF_01.asm', '0C5A', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0C5D', 'push ds'),
    ('seg_01EF_01.asm', '0C5E', 'push di'),
    ('seg_01EF_01.asm', '0C5F', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C64', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_01.asm', '0C67', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0C69', 'mov di, ax'),
    ('seg_01EF_01.asm', '0C6B', 'shl di, 2'),
    ('seg_01EF_01.asm', '0C6E', 'mov ax, word ptr [di + 0xec]'),
    ('seg_01EF_01.asm', '0C72', 'mov dx, word ptr [di + 0xee]'),
    ('seg_01EF_01.asm', '0C76', 'add word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0C79', 'adc word ptr [bp - 6], dx'),
    ('seg_01EF_01.asm', '0C7C', 'cmp word ptr [bp - 6], 0x5f5'),
    ('seg_01EF_01.asm', '0C81', 'jg 0xc8c'),
    ('seg_01EF_01.asm', '0C83', 'jl 0xc98'),
    ('seg_01EF_01.asm', '0C85', 'cmp word ptr [bp - 8], 0xe0ff'),
    ('seg_01EF_01.asm', '0C8A', 'jbe 0xc98'),
    ('seg_01EF_01.asm', '0C8C', 'mov word ptr [bp - 8], 0xe0ff'),
    ('seg_01EF_01.asm', '0C91', 'mov word ptr [bp - 6], 0x5f5'),
    ('seg_01EF_01.asm', '0C96', 'jmp 0xcae'),
    ('seg_01EF_01.asm', '0C98', 'cmp word ptr [bp - 6], 0'),
    ('seg_01EF_01.asm', '0C9C', 'jl 0xca6'),
    ('seg_01EF_01.asm', '0C9E', 'jg 0xcae'),
    ('seg_01EF_01.asm', '0CA0', 'cmp word ptr [bp - 8], 0'),
    ('seg_01EF_01.asm', '0CA4', 'jae 0xcae'),
    ('seg_01EF_01.asm', '0CA6', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0CA8', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0CAB', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '0CAE', 'jmp 0xccc'),
    ('seg_01EF_01.asm', '0CB0', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_01.asm', '0CB5', 'jne 0xccc'),
    ('seg_01EF_01.asm', '0CB7', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_01EF_01.asm', '0CBC', 'mov al, 0'),
    ('seg_01EF_01.asm', '0CBE', 'jne 0xcc1'),
    ('seg_01EF_01.asm', '0CC0', 'inc ax'),
    ('seg_01EF_01.asm', '0CC1', 'mov byte ptr [0x9a2a], al'),
    ('seg_01EF_01.asm', '0CC4', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0CC7', 'call far 0AB9:95B3'),
    ('seg_01EF_01.asm', '0CCC', 'cmp byte ptr [0xde88], 2'),
    ('seg_01EF_01.asm', '0CD1', 'je 0xcd6'),
    ('seg_01EF_01.asm', '0CD3', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CD6', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0CDA', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0CDE', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0CE0', 'push ax'),
    ('seg_01EF_01.asm', '0CE1', 'push word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0CE4', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0CE7', 'call far 1B55:3875'),
    ('seg_01EF_01.asm', '0CEC', 'or al, al'),
    ('seg_01EF_01.asm', '0CEE', 'je 0xcf3'),
    ('seg_01EF_01.asm', '0CF0', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CF3', 'push bp'),
    ('seg_01EF_01.asm', '0CF4', 'call 0x7cc'),
    ('seg_01EF_01.asm', '0CF7', 'or al, al'),
    ('seg_01EF_01.asm', '0CF9', 'jne 0xcfe'),
    ('seg_01EF_01.asm', '0CFB', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CFE', 'leave'),
    ('seg_01EF_01.asm', '0CFF', 'ret 2'),
    ('seg_01EF_01.asm', '070C', 'enter 0x10, 0'),
    ('seg_01EF_01.asm', '0710', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '0713', 'shl ax, 3'),
    ('seg_01EF_01.asm', '0716', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '071A', 'add di, ax'),
    ('seg_01EF_01.asm', '071C', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_01.asm', '071F', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_01.asm', '0722', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_01EF_01.asm', '0726', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '072A', 'add di, ax'),
    ('seg_01EF_01.asm', '072C', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '0730', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0733', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0737', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0739', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '073C', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0740', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0742', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0745', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0748', 'call far 1B55:265B'),
    ('seg_01EF_01.asm', '074D', 'cdq'),
    ('seg_01EF_01.asm', '074E', 'push dx'),
    ('seg_01EF_01.asm', '074F', 'push ax'),
    ('seg_01EF_01.asm', '0750', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0753', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0757', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0759', 'add ax, 0xffb0'),
    ('seg_01EF_01.asm', '075C', 'cdq'),
    ('seg_01EF_01.asm', '075D', 'mov cx, ax'),
    ('seg_01EF_01.asm', '075F', 'mov bx, dx'),
    ('seg_01EF_01.asm', '0761', 'mov ax, word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0764', 'xor dx, dx'),
    ('seg_01EF_01.asm', '0766', 'add ax, cx'),
    ('seg_01EF_01.asm', '0768', 'adc dx, bx'),
    ('seg_01EF_01.asm', '076A', 'pop cx'),
    ('seg_01EF_01.asm', '076B', 'pop bx'),
    ('seg_01EF_01.asm', '076C', 'sub ax, cx'),
    ('seg_01EF_01.asm', '076E', 'sbb dx, bx'),
    ('seg_01EF_01.asm', '0770', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0773', 'push 0'),
    ('seg_01EF_01.asm', '0775', 'push 0xff'),
    ('seg_01EF_01.asm', '0778', 'mov ax, word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '077B', 'xor dx, dx'),
    ('seg_01EF_01.asm', '077D', 'push dx'),
    ('seg_01EF_01.asm', '077E', 'push ax'),
    ('seg_01EF_01.asm', '077F', 'call far 24BC:04FA'),
    ('seg_01EF_01.asm', '0784', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0787', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '078B', 'push word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '078E', 'call far 1B55:49D7'),
    ('seg_01EF_01.asm', '0793', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0796', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '079A', 'push word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '079D', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '07A2', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '07A5', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '07A8', 'mov al, byte ptr [bp - 6]'),
    ('seg_01EF_01.asm', '07AB', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '07AE', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '07B2', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '07B5', 'mov dx, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '07B8', 'leave'),
    ('seg_01EF_01.asm', '07B9', 'ret 4'),
    ('seg_1B55_07.asm', '49D7', 'enter 8, 0'),
    ('seg_1B55_07.asm', '49DB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '49DE', 'shl ax, 3'),
    ('seg_1B55_07.asm', '49E1', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_07.asm', '49E5', 'add di, ax'),
    ('seg_1B55_07.asm', '49E7', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_07.asm', '49EA', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_07.asm', '49ED', 'push 6'),
    ('seg_1B55_07.asm', '49EF', 'call far 232A:076D'),
    ('seg_1B55_07.asm', '49F4', 'push ax'),
    ('seg_1B55_07.asm', '49F5', 'push 6'),
    ('seg_1B55_07.asm', '49F7', 'call far 232A:076D'),
    ('seg_1B55_07.asm', '49FC', 'neg ax'),
    ('seg_1B55_07.asm', '49FE', 'mov dx, ax'),
    ('seg_1B55_07.asm', '4A00', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4A03', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_07.asm', '4A07', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4A09', 'add ax, dx'),
    ('seg_1B55_07.asm', '4A0B', 'pop dx'),
    ('seg_1B55_07.asm', '4A0C', 'add ax, dx'),
    ('seg_1B55_07.asm', '4A0E', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4A11', 'cmp word ptr [bp - 4], 0xff'),
    ('seg_1B55_07.asm', '4A16', 'jle 0x4a1f'),
    ('seg_1B55_07.asm', '4A18', 'mov word ptr [bp - 4], 0xff'),
    ('seg_1B55_07.asm', '4A1D', 'jmp 0x4a2a'),
    ('seg_1B55_07.asm', '4A1F', 'cmp word ptr [bp - 4], 4'),
    ('seg_1B55_07.asm', '4A23', 'jge 0x4a2a'),
    ('seg_1B55_07.asm', '4A25', 'mov word ptr [bp - 4], 4'),
    ('seg_1B55_07.asm', '4A2A', 'mov al, byte ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4A2D', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_07.asm', '4A30', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_07.asm', '4A33', 'leave'),
    ('seg_1B55_07.asm', '4A34', 'retf 2'),
    ('seg_1B55_07.asm', '485D', 'enter 0x1a, 0'),
    ('seg_1B55_07.asm', '4861', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4864', 'shl ax, 3'),
    ('seg_1B55_07.asm', '4867', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_07.asm', '486B', 'add di, ax'),
    ('seg_1B55_07.asm', '486D', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_07.asm', '4870', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_07.asm', '4873', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_07.asm', '4877', 'les di, ptr [0xd7be]'),
    ('seg_1B55_07.asm', '487B', 'add di, ax'),
    ('seg_1B55_07.asm', '487D', 'mov word ptr [bp - 0x16], di'),
    ('seg_1B55_07.asm', '4880', 'mov word ptr [bp - 0x14], es'),
    ('seg_1B55_07.asm', '4883', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '4886', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '488B', 'mov al, 0'),
    ('seg_1B55_07.asm', '488D', 'jne 0x4890'),
    ('seg_1B55_07.asm', '488F', 'inc ax'),
    ('seg_1B55_07.asm', '4890', 'cwde'),
    ('seg_1B55_07.asm', '4891', 'mov di, ax'),
    ('seg_1B55_07.asm', '4893', 'mov al, byte ptr [di + 0x1284]'),
    ('seg_1B55_07.asm', '4897', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '489A', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '489E', 'jae 0x48d8'),
    ('seg_1B55_07.asm', '48A0', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '48A5', 'mov al, 0'),
    ('seg_1B55_07.asm', '48A7', 'jne 0x48aa'),
    ('seg_1B55_07.asm', '48A9', 'inc ax'),
    ('seg_1B55_07.asm', '48AA', 'cwde'),
    ('seg_1B55_07.asm', '48AB', 'mov di, ax'),
    ('seg_1B55_07.asm', '48AD', 'mov al, byte ptr [di + 0x1284]'),
    ('seg_1B55_07.asm', '48B1', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48B3', 'mov dx, ax'),
    ('seg_1B55_07.asm', '48B5', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '48B8', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '48BC', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48BE', 'sub ax, dx'),
    ('seg_1B55_07.asm', '48C0', 'mov dx, ax'),
    ('seg_1B55_07.asm', '48C2', 'mov ax, 0x10'),
    ('seg_1B55_07.asm', '48C5', 'sub ax, dx'),
    ('seg_1B55_07.asm', '48C7', 'cdq'),
    ('seg_1B55_07.asm', '48C8', 'push dx'),
    ('seg_1B55_07.asm', '48C9', 'push ax'),
    ('seg_1B55_07.asm', '48CA', 'push 0'),
    ('seg_1B55_07.asm', '48CC', 'push 0'),
    ('seg_1B55_07.asm', '48CE', 'call far 24BC:04C0'),
    ('seg_1B55_07.asm', '48D3', 'mov word ptr [bp - 0xe], ax'),
    ('seg_1B55_07.asm', '48D6', 'jmp 0x48dd'),
    ('seg_1B55_07.asm', '48D8', 'mov word ptr [bp - 0xe], 0x10'),
    ('seg_1B55_07.asm', '48DD', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '48E0', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_07.asm', '48E4', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48E6', 'xor dx, dx'),
    ('seg_1B55_07.asm', '48E8', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '48EB', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '48EE', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '48F1', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48F3', 'imul ax, ax, 0x3e'),
    ('seg_1B55_07.asm', '48F6', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '48FA', 'add di, ax'),
    ('seg_1B55_07.asm', '48FC', 'mov al, byte ptr es:[di - 7]'),
    ('seg_1B55_07.asm', '4900', 'cwde'),
    ('seg_1B55_07.asm', '4901', 'mov di, ax'),
    ('seg_1B55_07.asm', '4903', 'mov al, byte ptr [di + 0x1274]'),
    ('seg_1B55_07.asm', '4907', 'cwde'),
    ('seg_1B55_07.asm', '4908', 'cdq'),
    ('seg_1B55_07.asm', '4909', 'add word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '490C', 'adc word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '490F', 'cmp word ptr [bp - 0xa], 0'),
    ('seg_1B55_07.asm', '4913', 'jl 0x491d'),
    ('seg_1B55_07.asm', '4915', 'jg 0x4925'),
    ('seg_1B55_07.asm', '4917', 'cmp word ptr [bp - 0xc], 0'),
    ('seg_1B55_07.asm', '491B', 'jae 0x4925'),
    ('seg_1B55_07.asm', '491D', 'xor ax, ax'),
    ('seg_1B55_07.asm', '491F', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '4922', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_07.asm', '4925', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '4928', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '492B', 'xor ah, ah'),
    ('seg_1B55_07.asm', '492D', 'imul ax, ax, 0x3e'),
    ('seg_1B55_07.asm', '4930', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '4934', 'add di, ax'),
    ('seg_1B55_07.asm', '4936', 'add di, 0xffc2'),
    ('seg_1B55_07.asm', '493A', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '493D', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '4942', 'je 0x496e'),
    ('seg_1B55_07.asm', '4944', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '4948', 'xor ah, ah'),
    ('seg_1B55_07.asm', '494A', 'inc ax'),
    ('seg_1B55_07.asm', '494B', 'inc ax'),
    ('seg_1B55_07.asm', '494C', 'mov dx, ax'),
    ('seg_1B55_07.asm', '494E', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '4952', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4954', 'cmp ax, dx'),
    ('seg_1B55_07.asm', '4956', 'jg 0x496e'),
    ('seg_1B55_07.asm', '4958', 'les di, ptr [bp - 0x16]'),
    ('seg_1B55_07.asm', '495B', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '495F', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4961', 'mov cx, 0xa'),
    ('seg_1B55_07.asm', '4964', 'div cx'),
    ('seg_1B55_07.asm', '4966', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4968', 'add word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '496B', 'adc word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '496E', 'push 0'),
    ('seg_1B55_07.asm', '4970', 'push 0x100'),
    ('seg_1B55_07.asm', '4973', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4976', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4978', 'mov cx, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '497B', 'mov bx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '497E', 'call far 26C9:0A2A'),
    ('seg_1B55_07.asm', '4983', 'mov cx, 0x10'),
    ('seg_1B55_07.asm', '4986', 'xor bx, bx'),
    ('seg_1B55_07.asm', '4988', 'call far 26C9:0A67'),
    ('seg_1B55_07.asm', '498D', 'push dx'),
    ('seg_1B55_07.asm', '498E', 'push ax'),
    ('seg_1B55_07.asm', '498F', 'call far 24BC:04FA'),
    ('seg_1B55_07.asm', '4994', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '4997', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '499A', 'mov di, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '499D', 'shl di, 1'),
    ('seg_1B55_07.asm', '499F', 'mov ax, word ptr [di - 0x67d8]'),
    ('seg_1B55_07.asm', '49A3', 'xor dx, dx'),
    ('seg_1B55_07.asm', '49A5', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '49A8', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '49AB', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '49AE', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '49B1', 'mov cx, 0x3e8'),
    ('seg_1B55_07.asm', '49B4', 'xor bx, bx'),
    ('seg_1B55_07.asm', '49B6', 'call far 26C9:0A2A'),
    ('seg_1B55_07.asm', '49BB', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '49BE', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '49C1', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '49C4', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '49C7', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '49CA', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_07.asm', '49CD', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '49D0', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '49D3', 'leave'),
    ('seg_1B55_07.asm', '49D4', 'retf 2'),
    ('seg_1B55_04.asm', '265B', 'enter 8, 0'),
    ('seg_1B55_04.asm', '265F', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_04.asm', '2663', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '2667', 'add di, ax'),
    ('seg_1B55_04.asm', '2669', 'add di, 0xffc2'),
    ('seg_1B55_04.asm', '266D', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_04.asm', '2670', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_04.asm', '2673', 'cmp byte ptr es:[di + 0x36], 0'),
    ('seg_1B55_04.asm', '2678', 'jne 0x2691'),
    ('seg_1B55_04.asm', '267A', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_04.asm', '267D', 'shl ax, 3'),
    ('seg_1B55_04.asm', '2680', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_04.asm', '2684', 'add di, ax'),
    ('seg_1B55_04.asm', '2686', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_04.asm', '268A', 'xor ah, ah'),
    ('seg_1B55_04.asm', '268C', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '268F', 'jmp 0x269d'),
    ('seg_1B55_04.asm', '2691', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '2694', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_1B55_04.asm', '2698', 'xor ah, ah'),
    ('seg_1B55_04.asm', '269A', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '269D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '26A0', 'mov al, byte ptr es:[di + 0x33]'),
    ('seg_1B55_04.asm', '26A4', 'xor ah, ah'),
    ('seg_1B55_04.asm', '26A6', 'mov dx, ax'),
    ('seg_1B55_04.asm', '26A8', 'mov ax, 0xb1'),
    ('seg_1B55_04.asm', '26AB', 'sub ax, dx'),
    ('seg_1B55_04.asm', '26AD', 'add ax, 0x10'),
    ('seg_1B55_04.asm', '26B0', 'sub ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '26B3', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_04.asm', '26B6', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '26B9', 'leave'),
    ('seg_1B55_04.asm', '26BA', 'retf 2'),
    ('seg_06E8_05.asm', '342F', 'push bp'),
    ('seg_06E8_05.asm', '3430', 'mov bp, sp'),
    ('seg_06E8_05.asm', '3432', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_06E8_05.asm', '3436', 'les di, ptr [0xd7be]'),
    ('seg_06E8_05.asm', '343A', 'add di, ax'),
    ('seg_06E8_05.asm', '343C', 'cmp byte ptr es:[di + 0xd], 0'),
    ('seg_06E8_05.asm', '3441', 'jne 0x346b'),
    ('seg_06E8_05.asm', '3443', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3446', 'mov ax, word ptr es:[di]'),
    ('seg_06E8_05.asm', '3449', 'mov dx, word ptr es:[di + 2]'),
    ('seg_06E8_05.asm', '344D', 'mov cx, 4'),
    ('seg_06E8_05.asm', '3450', 'xor bx, bx'),
    ('seg_06E8_05.asm', '3452', 'call far 26C9:0A2A'),
    ('seg_06E8_05.asm', '3457', 'mov cx, 3'),
    ('seg_06E8_05.asm', '345A', 'xor bx, bx'),
    ('seg_06E8_05.asm', '345C', 'call far 26C9:0A67'),
    ('seg_06E8_05.asm', '3461', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3464', 'mov word ptr es:[di], ax'),
    ('seg_06E8_05.asm', '3467', 'mov word ptr es:[di + 2], dx'),
    ('seg_06E8_05.asm', '346B', 'leave'),
    ('seg_06E8_05.asm', '346C', 'retf 6'),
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
    ('seg_26C9_02.asm', '0A67', 'cmp byte ptr [0xa52a], 2'),
    ('seg_26C9_02.asm', '0A6C', 'jb 0xa95'),
    ('seg_26C9_02.asm', '0A6E', 'shl eax, 0x10'),
    ('seg_26C9_02.asm', '0A72', 'shrd eax, edx, 0x10'),
    ('seg_26C9_02.asm', '0A77', 'shl ecx, 0x10'),
    ('seg_26C9_02.asm', '0A7B', 'shrd ecx, ebx, 0x10'),
    ('seg_26C9_02.asm', '0A80', 'je 0xae0'),
    ('seg_26C9_02.asm', '0A82', 'cdq'),
    ('seg_26C9_02.asm', '0A84', 'idiv ecx'),
    ('seg_26C9_02.asm', '0A87', 'mov ecx, edx'),
    ('seg_26C9_02.asm', '0A8A', 'shld edx, eax, 0x10'),
    ('seg_26C9_02.asm', '0A8F', 'shld ebx, ecx, 0x10'),
    ('seg_26C9_02.asm', '0A94', 'retf'),
    ('seg_26C9_02.asm', '0A95', 'push bp'),
    ('seg_26C9_02.asm', '0A96', 'xor bp, bp'),
    ('seg_26C9_02.asm', '0A98', 'or dx, dx'),
    ('seg_26C9_02.asm', '0A9A', 'jns 0xaa4'),
    ('seg_26C9_02.asm', '0A9C', 'inc bp'),
    ('seg_26C9_02.asm', '0A9D', 'neg ax'),
    ('seg_26C9_02.asm', '0A9F', 'adc dx, 0'),
    ('seg_26C9_02.asm', '0AA2', 'neg dx'),
    ('seg_26C9_02.asm', '0AA4', 'or bx, bx'),
    ('seg_26C9_02.asm', '0AA6', 'je 0xae6'),
    ('seg_26C9_02.asm', '0AA8', 'jns 0xab5'),
    ('seg_26C9_02.asm', '0AAA', 'inc bp'),
    ('seg_26C9_02.asm', '0AAB', 'inc bp'),
    ('seg_26C9_02.asm', '0AAC', 'neg cx'),
    ('seg_26C9_02.asm', '0AAE', 'adc bx, 0'),
    ('seg_26C9_02.asm', '0AB1', 'neg bx'),
    ('seg_26C9_02.asm', '0AB3', 'je 0xae8'),
    ('seg_26C9_02.asm', '0AB5', 'push bp'),
    ('seg_26C9_02.asm', '0AB6', 'mov si, cx'),
    ('seg_26C9_02.asm', '0AB8', 'mov di, bx'),
    ('seg_26C9_02.asm', '0ABA', 'xor bx, bx'),
    ('seg_26C9_02.asm', '0ABC', 'mov cx, dx'),
    ('seg_26C9_02.asm', '0ABE', 'mov dx, ax'),
    ('seg_26C9_02.asm', '0AC0', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0AC2', 'mov bp, 0x10'),
    ('seg_26C9_02.asm', '0AC5', 'shl ax, 1'),
    ('seg_26C9_02.asm', '0AC7', 'rcl dx, 1'),
    ('seg_26C9_02.asm', '0AC9', 'rcl cx, 1'),
    ('seg_26C9_02.asm', '0ACB', 'rcl bx, 1'),
    ('seg_26C9_02.asm', '0ACD', 'inc ax'),
    ('seg_26C9_02.asm', '0ACE', 'sub cx, si'),
    ('seg_26C9_02.asm', '0AD0', 'sbb bx, di'),
    ('seg_26C9_02.asm', '0AD2', 'jae 0xad9'),
    ('seg_26C9_02.asm', '0AD4', 'dec ax'),
    ('seg_26C9_02.asm', '0AD5', 'add cx, si'),
    ('seg_26C9_02.asm', '0AD7', 'adc bx, di'),
    ('seg_26C9_02.asm', '0AD9', 'dec bp'),
    ('seg_26C9_02.asm', '0ADA', 'jne 0xac5'),
    ('seg_26C9_02.asm', '0ADC', 'pop bp'),
    ('seg_26C9_02.asm', '0ADD', 'jmp 0xaf5'),
    ('seg_26C9_02.asm', '0ADF', 'pop bp'),
    ('seg_26C9_02.asm', '0AE0', 'mov ax, 0xc8'),
    ('seg_26C9_02.asm', '0AE3', 'jmp 0x10f'),
    ('seg_26C9_02.asm', '0AE6', 'jcxz 0xadf'),
    ('seg_26C9_02.asm', '0AE8', 'xchg bx, ax'),
    ('seg_26C9_02.asm', '0AE9', 'xchg dx, ax'),
    ('seg_26C9_02.asm', '0AEA', 'div cx'),
    ('seg_26C9_02.asm', '0AEC', 'xchg bx, ax'),
    ('seg_26C9_02.asm', '0AED', 'div cx'),
    ('seg_26C9_02.asm', '0AEF', 'mov cx, dx'),
    ('seg_26C9_02.asm', '0AF1', 'mov dx, bx'),
    ('seg_26C9_02.asm', '0AF3', 'xor bx, bx'),
    ('seg_26C9_02.asm', '0AF5', 'shr bp, 1'),
    ('seg_26C9_02.asm', '0AF7', 'jae 0xb01'),
    ('seg_26C9_02.asm', '0AF9', 'neg cx'),
    ('seg_26C9_02.asm', '0AFB', 'adc bx, 0'),
    ('seg_26C9_02.asm', '0AFE', 'neg bx'),
    ('seg_26C9_02.asm', '0B00', 'inc bp'),
    ('seg_26C9_02.asm', '0B01', 'dec bp'),
    ('seg_26C9_02.asm', '0B02', 'jne 0xb0b'),
    ('seg_26C9_02.asm', '0B04', 'neg ax'),
    ('seg_26C9_02.asm', '0B06', 'adc dx, 0'),
    ('seg_26C9_02.asm', '0B09', 'neg dx'),
    ('seg_26C9_02.asm', '0B0B', 'pop bp'),
    ('seg_26C9_02.asm', '0B0C', 'retf'),
    ('seg_24BC_01.asm', '04C0', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04C4', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04C7', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04CA', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04CD', 'jg 0x4d6'),
    ('seg_24BC_01.asm', '04CF', 'jl 0x4e4'),
    ('seg_24BC_01.asm', '04D1', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04D4', 'jbe 0x4e4'),
    ('seg_24BC_01.asm', '04D6', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04D9', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04DC', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04DF', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04E2', 'jmp 0x4f0'),
    ('seg_24BC_01.asm', '04E4', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04E7', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04EA', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04ED', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04F0', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '04F3', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04F6', 'leave'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_24BC_01.asm', '04FA', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04FE', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0501', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0504', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0507', 'jg 0x510'),
    ('seg_24BC_01.asm', '0509', 'jl 0x51e'),
    ('seg_24BC_01.asm', '050B', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '050E', 'jbe 0x51e'),
    ('seg_24BC_01.asm', '0510', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0513', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0516', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0519', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '051C', 'jmp 0x52a'),
    ('seg_24BC_01.asm', '051E', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0521', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0524', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0527', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '052A', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '052D', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '0530', 'leave'),
    ('seg_24BC_01.asm', '0531', 'retf 8'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_0AB9_15.asm', '95CE', 'retf 2'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_1B55_02.asm', '10AA', 'retf 8'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_232A_02.asm', '09BE', 'retf'),
    ('seg_1B55_06.asm', '38C7', 'retf 6'),
    ('seg_01EF_01.asm', '0B1C', 'ret 2'),
]

FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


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


ROWS8, ROWS15, CLUBS, REC = ORACLE.ROWS8_SEG, ORACLE.ROWS15_SEG, ORACLE.CLUBS_SEG, ORACLE.REC_SEG
KEY = {'099B': [[(0xDE88, 1)]]}      # the key reader leaves the key 1: the screen's loop ends at once


def random_case(rng):
    """(routine, args, regions, tables, rets, effects)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    regions[0xA528][2] = rng.choice([0, 2])                              # DS:A52A: the library's 286 or 386 path
    for k in range(0x1274 - 0x11F0, 0x1274 - 0x11F0 + 16):                # DS:1274 ...: the club table's signed levels
        regions[0x11F0][k] = rng.choice([0, 1, 2, 5, 0xFF, 0xFB, rng.randrange(256)])
    for k in (0x1284, 0x1285):
        regions[0x11F0][k - 0x11F0] = rng.choice([0, 1, 5, 9, 0x10, rng.randrange(256)])
    for k in range(0, 0x210, 2):                                          # DS:9828 ...: the price words
        v = rng.choice([0, 1, 100, 0x7FFF, 0xFFFF, rng.randrange(0x10000)])
        regions[0x9820][k], regions[0x9820][k + 1] = v & 0xFF, v >> 8
    player = rng.choice([1, 2, 0x1FF, rng.randrange(1, 0x200)])
    rows8 = bytearray(rng.choice([0, 1, 5, rng.randrange(256)]) for _ in range(0x2000))
    rows8[8 * player:8 * player + 8] = bytes([rng.randrange(1, 0x40), rng.choice([0, 3, 9, 0x10, rng.randrange(256)]), rng.choice([0, 3, rng.randrange(256)]), rng.randrange(256),
                                               rng.choice([0, 4, 0x50, 0x60, 0xA0, 0xFF, rng.randrange(256)]), rng.randrange(256), rng.randrange(256), rng.choice([0, 0, 1, rng.randrange(256)])])
    rows15 = bytearray(rng.choice([0, 1, rng.randrange(256)]) for _ in range(0x2000))
    rows15[15 * player + 0xD] = rng.choice([0, 0, 1, 5])
    clubs = bytearray(rng.randrange(256) for _ in range(0x2000))
    for club in range(0, 0x41):
        row = 62 * club
        for k in (0, 1):
            if row - 0x3E + k >= 0:
                clubs[row - 0x3E + k] = rng.randrange(0x40) if k == 0 else rng.choice([0, 1])
        if row - 0x3E + 0x36 >= 0:
            clubs[row - 0x3E + 0x36] = rng.choice([0, 0, 1, 0x20, rng.randrange(256)])
    rec = bytearray(rng.randrange(256) for _ in range(0x100))
    rec[4] = rng.randrange(0x30)
    regions[0xDCB0][9 + rec[4]] = rng.randrange(1, 0x40)                  # the human club DS:[DCB9 + rec[4]]
    rets = {'076D': [rng.randrange(6) for _ in range(2)]}
    tables = {ROWS8: bytes(rows8), ROWS15: bytes(rows15), CLUBS: bytes(clubs), REC: bytes(rec)}
    return '0B1F', [player], {lo: bytes(raw) for lo, raw in regions.items()}, tables, rets, KEY


SCENE = []


def machine(name, args, regions, tables, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, tables, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return (want['regions'] != got['regions'] or int.from_bytes(want['frame'][12:16], 'little') != got['price'] or int.from_bytes(want['frame'][8:12], 'little') != got['bid']
            or want['calls'] != got['calls'] or not want['balanced'])


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub = model.Machine.stub
    if not getattr(stub, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub(self, *args)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the call to the routine outside the batch with its word, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, tables, rets, effects in cases:
        want = machine(name, args, regions, tables, rets, effects)
        try:
            got = model.rule(args[0], regions, tables, rets, effects)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


def table(items, size=0x2000):
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


CLUB, MINE = 5, 7             # the club the player belongs to and the human club (the named calls)


def N(claim, player=3, b=None, w=None, r8=None, r15=None, clubrows=None, rec4=1, rets=None, a52a=2):
    """The named call: `player`'s 8-byte row `r8` {offset: byte}, 15-byte row `r15`, the club rows `clubrows` {offset in the club table: byte}, `b` / `w` the data windows' bytes / words."""
    bytes_ = {0xDCB9 + rec4: MINE, 0xA52A: a52a, **(b or {})}
    rows8 = table({8 * player + k: v for k, v in {0: CLUB, 1: 9, 2: 5, 4: 0x60, 7: 1, **(r8 or {})}.items()})
    rows15 = table({15 * player + k: v for k, v in (r15 or {}).items()})
    clubs = table(clubrows or {})
    rec = table({4: rec4}, 0x100)
    return (claim, '0B1F', [player], state(bytes_, {**{0x9828 + 2 * k: 997 * k + 1 & 0xFFFF for k in range(0x101)}, **(w or {})}), {ROWS8: rows8, ROWS15: rows15, CLUBS: clubs, REC: rec}, rets or {'076D': [2, 3]}, KEY)


NAMED = [   # (claim, routine, args, regions, tables, rets, effects)
    N('0B1F: the player\'s byte +4 well above the human club\'s place plus 0x50: the price is 070C\'s (the club formula), the default bid 485D\'s unscaled', r8={4: 0xA0}, b={0xDCB9: 0}, clubrows={62 * MINE - 0x3E + 0x33: 0xB0, 62 * MINE - 0x3E + 0x36: 0x20}),
    N('0B1F: the byte +4 below it: the price is 485D with the byte +4 replaced by 49D7\'s draw (two draws of 6: the first added, the second subtracted)', r8={4: 0x30}, rets={'076D': [5, 1]}),
    N('0B1F: 342F scales the price by 4/3 when the 15-byte row\'s byte +0xD is 0', r15={0xD: 0}, r8={4: 0x30}, rets={'076D': [0, 0]}),
    N('0B1F: a non-zero byte +0xD leaves the price unscaled', r15={0xD: 1}, r8={4: 0x30}, rets={'076D': [0, 0]}),
    N('0B1F: 265B takes the club row\'s byte +0x36 when it is not 0, else the byte +5 of the 8-byte row of the club row\'s word +0', clubrows={62 * MINE - 0x3E: 4, 62 * MINE - 0x3E + 0x33: 0x30}),
    N('0B1F: the library\'s 286 path (DS:A52A below 2) gives the same prices', a52a=0, r8={4: 0x30}),
]


def B(**kw):
    kw['r8'] = {1: 0, **kw.get('r8', {})}          # the byte +1 not above DS:1284: E = 0x10, so a step of S is a step of the index
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for level in (0x4F, 0x50, 0x51, 0x60, 0xA0, 0xFF, 0x00, 0x04):
        for place in (0, 0x10, 0x20, 0x30, 0xB0):
            for cpu in (0, 2):
                cases.append(B(r8={4: level}, a52a=cpu, clubrows={62 * MINE - 0x3E + 0x33: 0xB1 - place + 0x10, 62 * MINE - 0x3E + 0x36: 0x10}, rets={'076D': [1, 3]}))
    for first, second in ((0, 0), (5, 0), (0, 5), (5, 5), (3, 2)):
        for level in (4, 5, 9, 0xFA, 0xFF):
            cases.append(B(r8={4: level}, rets={'076D': [first, second]}))
    for b7 in (0, 1):
        for b1, b2 in ((9, 5), (9, 7), (9, 8), (9, 9), (0, 0), (0x20, 0x1E)):
            cases.append(B(r8={1: b1, 2: b2, 7: b7}, r15={2: 0x64, 3: 0x01}, b={0x1284: 3, 0x1285: 4}, rets={'076D': [1, 1]}))
    cases.append(B(r8={4: 0x30}, rets={'076D': [2]}))          # the second draw's answer is out: 0
    for index_word in (0, 1, 0xFF, 0x100):
        cases.append(B(w={0x9828 + 2 * index_word: 0x1234, 0x9828: 7}, r8={4: 0x30}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, tables, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, tables, rets, effects)
        got = model.rule(args[0], regions, tables, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, tables, rets, effects in NAMED:
        out = machine(name, args, regions, tables, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'price': int.from_bytes(out['frame'][12:16], 'little'), 'bid': int.from_bytes(out['frame'][8:12], 'little'),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T398', 'what': 'the effects of the routine 0AB9:8663, 9FD0 and A8A0 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T398 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
