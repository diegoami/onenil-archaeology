#!/usr/bin/env python3
"""T272: eleven per-record routines of the match engine (`0AB9:561E`, `56EE`, `5728`, `5B52`, `5BC2`, `5C48`, `5CA1`, `5D1F`, `5DA3`, `5E09`, `5EB3`): the listing they are run from, the rule against the
machine code, the record.

    python3 runs/T272/check.py --check       the listing (digests of the routines, every instruction of the eleven and the `ret` of the stubbed callees), the rule against the machine code on the
                                             named calls and on seeded random states (the scene record, the data windows, the calls to the routines outside the batch, the stack)
    python3 runs/T272/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't272_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '561E'): ('seg_0AB9_09.asm', 'd9340a94d9bda75167b92c943821e7aa1aea0baed6d96f2880a7971e84706146', 81),
    ('0AB9', '56EE'): ('seg_0AB9_09.asm', 'de5fbea531bc6ce91f52f1c6794705fde5920ea0b4d9dda44227d187e71ff21c', 28),
    ('0AB9', '5728'): ('seg_0AB9_09.asm', 'bfe2158b8764f07a6fd0e0e4045e57787315c22885af3e664bce0a3b21b001b2', 38),
    ('0AB9', '5B52'): ('seg_0AB9_10.asm', '23f9e61b9223081abc4661a3f566c84c4d2fee24856c25d9dab159d0cf296c59', 49),
    ('0AB9', '5BC2'): ('seg_0AB9_10.asm', 'b1a8b4b923d3d1ee958161a4d1d6a1c16c7f34d7c91b62007eb5a079811fc161', 64),
    ('0AB9', '5C48'): ('seg_0AB9_10.asm', '64cc589282006dfa58188d80d8131f2796d8d2f055c83ab46692c74091389e5c', 38),
    ('0AB9', '5CA1'): ('seg_0AB9_10.asm', 'fe901505a09f662043501ef9e6e795ca252d1ea39410f9ef1eea0044083c910f', 19),
    ('0AB9', '5D1F'): ('seg_0AB9_10.asm', 'cd16b12e2b2aa2f482ebea5f1c6339a4dab67e6943deac38725a49cdcf61ce87', 57),
    ('0AB9', '5DA3'): ('seg_0AB9_10.asm', '03d1cf9b53de72e4357195df610bfe5403521101064415364be428f0b2fd7e45', 50),
    ('0AB9', '5E09'): ('seg_0AB9_10.asm', '16dbc817039abfbb9cd11e2c99c5fb17dcb7757463de4e9a778a6e9922279bfc', 73),
    ('0AB9', '5EB3'): ('seg_0AB9_10.asm', 'd5f0a9ae605cebee227d4e281f306a08fe2bdd0ec05fa4d19a9ead78e5eaacd9', 113),
}
CITED = [   # (file, address, the listing's text): every instruction of the eleven routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_09.asm', '561E', 'push bp'),
    ('seg_0AB9_09.asm', '561F', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '5621', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5624', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_0AB9_09.asm', '5628', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '562C', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_09.asm', '5630', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '5633', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_09.asm', '5637', 'add di, ax'),
    ('seg_0AB9_09.asm', '5639', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_09.asm', '563D', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '563F', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5641', 'mov al, byte ptr [di + 0xaaa]'),
    ('seg_0AB9_09.asm', '5645', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5648', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_09.asm', '564C', 'mov al, byte ptr es:[di + 0xd]'),
    ('seg_0AB9_09.asm', '5650', 'add byte ptr es:[di + 9], al'),
    ('seg_0AB9_09.asm', '5654', 'push word ptr es:[di + 8]'),
    ('seg_0AB9_09.asm', '5658', 'push es'),
    ('seg_0AB9_09.asm', '5659', 'push di'),
    ('seg_0AB9_09.asm', '565A', 'push cs'),
    ('seg_0AB9_09.asm', '565B', 'call 0x1f5e'),
    ('seg_0AB9_09.asm', '565E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5661', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '5665', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '5668', 'cwde'),
    ('seg_0AB9_09.asm', '5669', 'mov di, ax'),
    ('seg_0AB9_09.asm', '566B', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_09.asm', '566F', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5671', 'add ax, 0xb'),
    ('seg_0AB9_09.asm', '5674', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '5676', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5679', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_09.asm', '567D', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '567F', 'cmp ax, dx'),
    ('seg_0AB9_09.asm', '5681', 'jne 0x5694'),
    ('seg_0AB9_09.asm', '5683', 'push word ptr [0xaba]'),
    ('seg_0AB9_09.asm', '5687', 'push es'),
    ('seg_0AB9_09.asm', '5688', 'push di'),
    ('seg_0AB9_09.asm', '5689', 'push cs'),
    ('seg_0AB9_09.asm', '568A', 'call 0x1f5e'),
    ('seg_0AB9_09.asm', '568D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5690', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '5694', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '5697', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '569A', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_09.asm', '569E', 'jne 0x56b1'),
    ('seg_0AB9_09.asm', '56A0', 'push word ptr [0xab8]'),
    ('seg_0AB9_09.asm', '56A4', 'push es'),
    ('seg_0AB9_09.asm', '56A5', 'push di'),
    ('seg_0AB9_09.asm', '56A6', 'push cs'),
    ('seg_0AB9_09.asm', '56A7', 'call 0x1f5e'),
    ('seg_0AB9_09.asm', '56AA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '56AD', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '56B1', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '56B6', 'jne 0x56ea'),
    ('seg_0AB9_09.asm', '56B8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '56BB', 'push es'),
    ('seg_0AB9_09.asm', '56BC', 'push di'),
    ('seg_0AB9_09.asm', '56BD', 'push cs'),
    ('seg_0AB9_09.asm', '56BE', 'call 0x1f99'),
    ('seg_0AB9_09.asm', '56C1', 'or al, al'),
    ('seg_0AB9_09.asm', '56C3', 'je 0x56ea'),
    ('seg_0AB9_09.asm', '56C5', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '56C8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '56CB', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_09.asm', '56CF', 'jne 0x56e2'),
    ('seg_0AB9_09.asm', '56D1', 'mov byte ptr es:[di + 0x13], 2'),
    ('seg_0AB9_09.asm', '56D6', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_09.asm', '56DB', 'push 0x31'),
    ('seg_0AB9_09.asm', '56DD', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '56E0', 'jmp 0x56ea'),
    ('seg_0AB9_09.asm', '56E2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '56E5', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_09.asm', '56EA', 'leave'),
    ('seg_0AB9_09.asm', '56EB', 'retf 4'),
    ('seg_0AB9_09.asm', '56EE', 'push bp'),
    ('seg_0AB9_09.asm', '56EF', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '56F1', 'push 0'),
    ('seg_0AB9_09.asm', '56F3', 'call 0x1c1e'),
    ('seg_0AB9_09.asm', '56F6', 'or al, al'),
    ('seg_0AB9_09.asm', '56F8', 'je 0x5724'),
    ('seg_0AB9_09.asm', '56FA', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_09.asm', '56FF', 'push word ptr [0xabc]'),
    ('seg_0AB9_09.asm', '5703', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5706', 'push es'),
    ('seg_0AB9_09.asm', '5707', 'push di'),
    ('seg_0AB9_09.asm', '5708', 'push cs'),
    ('seg_0AB9_09.asm', '5709', 'call 0x1f5e'),
    ('seg_0AB9_09.asm', '570C', 'push ax'),
    ('seg_0AB9_09.asm', '570D', 'push 6'),
    ('seg_0AB9_09.asm', '570F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5712', 'push es'),
    ('seg_0AB9_09.asm', '5713', 'push di'),
    ('seg_0AB9_09.asm', '5714', 'push cs'),
    ('seg_0AB9_09.asm', '5715', 'call 0x2625'),
    ('seg_0AB9_09.asm', '5718', 'push 5'),
    ('seg_0AB9_09.asm', '571A', 'call 0x1c7e'),
    ('seg_0AB9_09.asm', '571D', 'push 2'),
    ('seg_0AB9_09.asm', '571F', 'call far 1998:01E0'),
    ('seg_0AB9_09.asm', '5724', 'leave'),
    ('seg_0AB9_09.asm', '5725', 'retf 4'),
    ('seg_0AB9_09.asm', '5728', 'push bp'),
    ('seg_0AB9_09.asm', '5729', 'mov bp, sp'),
    ('seg_0AB9_09.asm', '572B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '572E', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_09.asm', '5731', 'cmp ax, word ptr [0xd32]'),
    ('seg_0AB9_09.asm', '5735', 'je 0x5749'),
    ('seg_0AB9_09.asm', '5737', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_09.asm', '573A', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_09.asm', '573E', 'je 0x5749'),
    ('seg_0AB9_09.asm', '5740', 'mov ax, word ptr [0xd30]'),
    ('seg_0AB9_09.asm', '5743', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '5747', 'jmp 0x5753'),
    ('seg_0AB9_09.asm', '5749', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '574C', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_09.asm', '574F', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '5753', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5756', 'push es'),
    ('seg_0AB9_09.asm', '5757', 'push di'),
    ('seg_0AB9_09.asm', '5758', 'push cs'),
    ('seg_0AB9_09.asm', '5759', 'call 0x1f99'),
    ('seg_0AB9_09.asm', '575C', 'or al, al'),
    ('seg_0AB9_09.asm', '575E', 'je 0x577b'),
    ('seg_0AB9_09.asm', '5760', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5763', 'mov byte ptr es:[di + 0x13], 4'),
    ('seg_0AB9_09.asm', '5768', 'mov ax, word ptr [0xd32]'),
    ('seg_0AB9_09.asm', '576B', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_09.asm', '576E', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_09.asm', '5771', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_09.asm', '5775', 'push es'),
    ('seg_0AB9_09.asm', '5776', 'push di'),
    ('seg_0AB9_09.asm', '5777', 'push cs'),
    ('seg_0AB9_09.asm', '5778', 'call 0x6e28'),
    ('seg_0AB9_09.asm', '577B', 'leave'),
    ('seg_0AB9_09.asm', '577C', 'retf 4'),
    ('seg_0AB9_10.asm', '5B52', 'push bp'),
    ('seg_0AB9_10.asm', '5B53', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5B55', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5B58', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5B5C', 'push es'),
    ('seg_0AB9_10.asm', '5B5D', 'push di'),
    ('seg_0AB9_10.asm', '5B5E', 'push cs'),
    ('seg_0AB9_10.asm', '5B5F', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5B62', 'or al, al'),
    ('seg_0AB9_10.asm', '5B64', 'je 0x5bbe'),
    ('seg_0AB9_10.asm', '5B66', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_10.asm', '5B6B', 'je 0x5b98'),
    ('seg_0AB9_10.asm', '5B6D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5B70', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5B74', 'push es'),
    ('seg_0AB9_10.asm', '5B75', 'push di'),
    ('seg_0AB9_10.asm', '5B76', 'push cs'),
    ('seg_0AB9_10.asm', '5B77', 'call 0x1cbb'),
    ('seg_0AB9_10.asm', '5B7A', 'cwde'),
    ('seg_0AB9_10.asm', '5B7B', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5B7D', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_10.asm', '5B81', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5B83', 'push ax'),
    ('seg_0AB9_10.asm', '5B84', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5B87', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5B8B', 'push es'),
    ('seg_0AB9_10.asm', '5B8C', 'push di'),
    ('seg_0AB9_10.asm', '5B8D', 'push cs'),
    ('seg_0AB9_10.asm', '5B8E', 'call 0x2c3d'),
    ('seg_0AB9_10.asm', '5B91', 'push 5'),
    ('seg_0AB9_10.asm', '5B93', 'call 0x1c7e'),
    ('seg_0AB9_10.asm', '5B96', 'jmp 0x5bbe'),
    ('seg_0AB9_10.asm', '5B98', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5B9B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5B9F', 'cmp byte ptr es:[di + 0x11], 0'),
    ('seg_0AB9_10.asm', '5BA4', 'jbe 0x5bac'),
    ('seg_0AB9_10.asm', '5BA6', 'dec byte ptr es:[di + 0x11]'),
    ('seg_0AB9_10.asm', '5BAA', 'jmp 0x5bbe'),
    ('seg_0AB9_10.asm', '5BAC', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_10.asm', '5BB1', 'push 0x2a'),
    ('seg_0AB9_10.asm', '5BB3', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5BB6', 'mov byte ptr [0xd0b6], 1'),
    ('seg_0AB9_10.asm', '5BBB', 'call 0x1a38'),
    ('seg_0AB9_10.asm', '5BBE', 'leave'),
    ('seg_0AB9_10.asm', '5BBF', 'ret 2'),
    ('seg_0AB9_10.asm', '5BC2', 'push bp'),
    ('seg_0AB9_10.asm', '5BC3', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5BC5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5BC8', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5BCC', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5BD0', 'jne 0x5bd8'),
    ('seg_0AB9_10.asm', '5BD2', 'push bp'),
    ('seg_0AB9_10.asm', '5BD3', 'call 0x5b52'),
    ('seg_0AB9_10.asm', '5BD6', 'jmp 0x5c44'),
    ('seg_0AB9_10.asm', '5BD8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5BDB', 'push es'),
    ('seg_0AB9_10.asm', '5BDC', 'push di'),
    ('seg_0AB9_10.asm', '5BDD', 'push cs'),
    ('seg_0AB9_10.asm', '5BDE', 'call 0x1cbb'),
    ('seg_0AB9_10.asm', '5BE1', 'cwde'),
    ('seg_0AB9_10.asm', '5BE2', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5BE4', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_10.asm', '5BE8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5BEB', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5BEF', 'jne 0x5c3b'),
    ('seg_0AB9_10.asm', '5BF1', 'call far 24BC:0D3F'),
    ('seg_0AB9_10.asm', '5BF6', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5BF8', 'push ax'),
    ('seg_0AB9_10.asm', '5BF9', 'call far 24BC:0D3F'),
    ('seg_0AB9_10.asm', '5BFE', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5C00', 'mov bx, ax'),
    ('seg_0AB9_10.asm', '5C02', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_10.asm', '5C05', 'cwde'),
    ('seg_0AB9_10.asm', '5C06', 'cdq'),
    ('seg_0AB9_10.asm', '5C07', 'mov cx, 2'),
    ('seg_0AB9_10.asm', '5C0A', 'idiv cx'),
    ('seg_0AB9_10.asm', '5C0C', 'add ax, bx'),
    ('seg_0AB9_10.asm', '5C0E', 'pop dx'),
    ('seg_0AB9_10.asm', '5C0F', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '5C11', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5C14', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_10.asm', '5C18', 'push es'),
    ('seg_0AB9_10.asm', '5C19', 'push di'),
    ('seg_0AB9_10.asm', '5C1A', 'push cs'),
    ('seg_0AB9_10.asm', '5C1B', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '5C1E', 'cwde'),
    ('seg_0AB9_10.asm', '5C1F', 'push ax'),
    ('seg_0AB9_10.asm', '5C20', 'push 4'),
    ('seg_0AB9_10.asm', '5C22', 'call far 232A:076D'),
    ('seg_0AB9_10.asm', '5C27', 'pop dx'),
    ('seg_0AB9_10.asm', '5C28', 'mul dx'),
    ('seg_0AB9_10.asm', '5C2A', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '5C2C', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_10.asm', '5C2F', 'cwde'),
    ('seg_0AB9_10.asm', '5C30', 'add ax, dx'),
    ('seg_0AB9_10.asm', '5C32', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5C35', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '5C39', 'jmp 0x5c44'),
    ('seg_0AB9_10.asm', '5C3B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5C3E', 'push es'),
    ('seg_0AB9_10.asm', '5C3F', 'push di'),
    ('seg_0AB9_10.asm', '5C40', 'push cs'),
    ('seg_0AB9_10.asm', '5C41', 'call 0x3977'),
    ('seg_0AB9_10.asm', '5C44', 'leave'),
    ('seg_0AB9_10.asm', '5C45', 'retf 4'),
    ('seg_0AB9_10.asm', '5C48', 'push bp'),
    ('seg_0AB9_10.asm', '5C49', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5C4B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5C4E', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5C52', 'push es'),
    ('seg_0AB9_10.asm', '5C53', 'push di'),
    ('seg_0AB9_10.asm', '5C54', 'push cs'),
    ('seg_0AB9_10.asm', '5C55', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5C58', 'or al, al'),
    ('seg_0AB9_10.asm', '5C5A', 'je 0x5c9d'),
    ('seg_0AB9_10.asm', '5C5C', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_10.asm', '5C61', 'je 0x5c77'),
    ('seg_0AB9_10.asm', '5C63', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5C66', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5C6A', 'push es'),
    ('seg_0AB9_10.asm', '5C6B', 'push di'),
    ('seg_0AB9_10.asm', '5C6C', 'push cs'),
    ('seg_0AB9_10.asm', '5C6D', 'call 0x2e53'),
    ('seg_0AB9_10.asm', '5C70', 'push 5'),
    ('seg_0AB9_10.asm', '5C72', 'call 0x1c7e'),
    ('seg_0AB9_10.asm', '5C75', 'jmp 0x5c9d'),
    ('seg_0AB9_10.asm', '5C77', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5C7A', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5C7E', 'cmp byte ptr es:[di + 0x11], 0'),
    ('seg_0AB9_10.asm', '5C83', 'jbe 0x5c8b'),
    ('seg_0AB9_10.asm', '5C85', 'dec byte ptr es:[di + 0x11]'),
    ('seg_0AB9_10.asm', '5C89', 'jmp 0x5c9d'),
    ('seg_0AB9_10.asm', '5C8B', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_10.asm', '5C90', 'push 0x2c'),
    ('seg_0AB9_10.asm', '5C92', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5C95', 'mov byte ptr [0xd0b6], 1'),
    ('seg_0AB9_10.asm', '5C9A', 'call 0x1a38'),
    ('seg_0AB9_10.asm', '5C9D', 'leave'),
    ('seg_0AB9_10.asm', '5C9E', 'ret 2'),
    ('seg_0AB9_10.asm', '5CA1', 'push bp'),
    ('seg_0AB9_10.asm', '5CA2', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5CA4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5CA7', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5CAB', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5CAF', 'jne 0x5cb7'),
    ('seg_0AB9_10.asm', '5CB1', 'push bp'),
    ('seg_0AB9_10.asm', '5CB2', 'call 0x5c48'),
    ('seg_0AB9_10.asm', '5CB5', 'jmp 0x5cc0'),
    ('seg_0AB9_10.asm', '5CB7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5CBA', 'push es'),
    ('seg_0AB9_10.asm', '5CBB', 'push di'),
    ('seg_0AB9_10.asm', '5CBC', 'push cs'),
    ('seg_0AB9_10.asm', '5CBD', 'call 0x3977'),
    ('seg_0AB9_10.asm', '5CC0', 'leave'),
    ('seg_0AB9_10.asm', '5CC1', 'retf 4'),
    ('seg_0AB9_10.asm', '5D1F', 'push bp'),
    ('seg_0AB9_10.asm', '5D20', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5D22', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D25', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5D29', 'push es'),
    ('seg_0AB9_10.asm', '5D2A', 'push di'),
    ('seg_0AB9_10.asm', '5D2B', 'push cs'),
    ('seg_0AB9_10.asm', '5D2C', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5D2F', 'or al, al'),
    ('seg_0AB9_10.asm', '5D31', 'je 0x5d9f'),
    ('seg_0AB9_10.asm', '5D33', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D36', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5D3A', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_10.asm', '5D3D', 'cmp ax, word ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '5D41', 'jne 0x5d8a'),
    ('seg_0AB9_10.asm', '5D43', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_10.asm', '5D48', 'je 0x5d57'),
    ('seg_0AB9_10.asm', '5D4A', 'push es'),
    ('seg_0AB9_10.asm', '5D4B', 'push di'),
    ('seg_0AB9_10.asm', '5D4C', 'push cs'),
    ('seg_0AB9_10.asm', '5D4D', 'call 0x2bc6'),
    ('seg_0AB9_10.asm', '5D50', 'push 5'),
    ('seg_0AB9_10.asm', '5D52', 'call 0x1c7e'),
    ('seg_0AB9_10.asm', '5D55', 'jmp 0x5d88'),
    ('seg_0AB9_10.asm', '5D57', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D5A', 'push di'),
    ('seg_0AB9_10.asm', '5D5B', 'call 0x5cc4'),
    ('seg_0AB9_10.asm', '5D5E', 'or al, al'),
    ('seg_0AB9_10.asm', '5D60', 'je 0x5d88'),
    ('seg_0AB9_10.asm', '5D62', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D65', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5D69', 'push es'),
    ('seg_0AB9_10.asm', '5D6A', 'push di'),
    ('seg_0AB9_10.asm', '5D6B', 'push cs'),
    ('seg_0AB9_10.asm', '5D6C', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '5D6F', 'cwde'),
    ('seg_0AB9_10.asm', '5D70', 'imul ax, ax, -0x25'),
    ('seg_0AB9_10.asm', '5D73', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D76', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5D7A', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '5D7E', 'push 0x2e'),
    ('seg_0AB9_10.asm', '5D80', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5D83', 'mov byte ptr [0xd0b6], 1'),
    ('seg_0AB9_10.asm', '5D88', 'jmp 0x5d9f'),
    ('seg_0AB9_10.asm', '5D8A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5D8D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5D91', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5D95', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_10.asm', '5D98', 'mov ax, word ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '5D9B', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5D9F', 'leave'),
    ('seg_0AB9_10.asm', '5DA0', 'ret 2'),
    ('seg_0AB9_10.asm', '5DA3', 'push bp'),
    ('seg_0AB9_10.asm', '5DA4', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5DA6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DA9', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5DAD', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5DB1', 'jne 0x5db9'),
    ('seg_0AB9_10.asm', '5DB3', 'push bp'),
    ('seg_0AB9_10.asm', '5DB4', 'call 0x5d1f'),
    ('seg_0AB9_10.asm', '5DB7', 'jmp 0x5e05'),
    ('seg_0AB9_10.asm', '5DB9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DBC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5DC0', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5DC2', 'push ax'),
    ('seg_0AB9_10.asm', '5DC3', 'call 0'),
    ('seg_0AB9_10.asm', '5DC6', 'or al, al'),
    ('seg_0AB9_10.asm', '5DC8', 'je 0x5dd5'),
    ('seg_0AB9_10.asm', '5DCA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DCD', 'push es'),
    ('seg_0AB9_10.asm', '5DCE', 'push di'),
    ('seg_0AB9_10.asm', '5DCF', 'push cs'),
    ('seg_0AB9_10.asm', '5DD0', 'call 0x32da'),
    ('seg_0AB9_10.asm', '5DD3', 'jmp 0x5e05'),
    ('seg_0AB9_10.asm', '5DD5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DD8', 'push word ptr es:[di]'),
    ('seg_0AB9_10.asm', '5DDB', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5DDE', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5DE0', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5DE3', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '5DE7', 'push ds'),
    ('seg_0AB9_10.asm', '5DE8', 'push di'),
    ('seg_0AB9_10.asm', '5DE9', 'push cs'),
    ('seg_0AB9_10.asm', '5DEA', 'call 0x20f5'),
    ('seg_0AB9_10.asm', '5DED', 'or al, al'),
    ('seg_0AB9_10.asm', '5DEF', 'je 0x5dfc'),
    ('seg_0AB9_10.asm', '5DF1', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DF4', 'xor ax, ax'),
    ('seg_0AB9_10.asm', '5DF6', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5DFA', 'jmp 0x5e05'),
    ('seg_0AB9_10.asm', '5DFC', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5DFF', 'push es'),
    ('seg_0AB9_10.asm', '5E00', 'push di'),
    ('seg_0AB9_10.asm', '5E01', 'push cs'),
    ('seg_0AB9_10.asm', '5E02', 'call 0x3977'),
    ('seg_0AB9_10.asm', '5E05', 'leave'),
    ('seg_0AB9_10.asm', '5E06', 'retf 4'),
    ('seg_0AB9_10.asm', '5E09', 'push bp'),
    ('seg_0AB9_10.asm', '5E0A', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5E0C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5E0F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5E13', 'push es'),
    ('seg_0AB9_10.asm', '5E14', 'push di'),
    ('seg_0AB9_10.asm', '5E15', 'push cs'),
    ('seg_0AB9_10.asm', '5E16', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5E19', 'or al, al'),
    ('seg_0AB9_10.asm', '5E1B', 'jne 0x5e20'),
    ('seg_0AB9_10.asm', '5E1D', 'jmp 0x5eaf'),
    ('seg_0AB9_10.asm', '5E20', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5E23', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5E27', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_10.asm', '5E2A', 'cmp ax, word ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '5E2E', 'jne 0x5e87'),
    ('seg_0AB9_10.asm', '5E30', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_10.asm', '5E35', 'je 0x5e48'),
    ('seg_0AB9_10.asm', '5E37', 'push 0x11'),
    ('seg_0AB9_10.asm', '5E39', 'push 3'),
    ('seg_0AB9_10.asm', '5E3B', 'push es'),
    ('seg_0AB9_10.asm', '5E3C', 'push di'),
    ('seg_0AB9_10.asm', '5E3D', 'push cs'),
    ('seg_0AB9_10.asm', '5E3E', 'call 0x2ccd'),
    ('seg_0AB9_10.asm', '5E41', 'push 5'),
    ('seg_0AB9_10.asm', '5E43', 'call 0x1c7e'),
    ('seg_0AB9_10.asm', '5E46', 'jmp 0x5e85'),
    ('seg_0AB9_10.asm', '5E48', 'push 0'),
    ('seg_0AB9_10.asm', '5E4A', 'call 0x1c1e'),
    ('seg_0AB9_10.asm', '5E4D', 'or al, al'),
    ('seg_0AB9_10.asm', '5E4F', 'je 0x5e85'),
    ('seg_0AB9_10.asm', '5E51', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5E54', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5E58', 'push es'),
    ('seg_0AB9_10.asm', '5E59', 'push di'),
    ('seg_0AB9_10.asm', '5E5A', 'push cs'),
    ('seg_0AB9_10.asm', '5E5B', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '5E5E', 'cwde'),
    ('seg_0AB9_10.asm', '5E5F', 'imul ax, ax, 0x18'),
    ('seg_0AB9_10.asm', '5E62', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5E65', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5E69', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '5E6D', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_10.asm', '5E72', 'je 0x5e7b'),
    ('seg_0AB9_10.asm', '5E74', 'push 0x3c'),
    ('seg_0AB9_10.asm', '5E76', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5E79', 'jmp 0x5e80'),
    ('seg_0AB9_10.asm', '5E7B', 'push 0x2f'),
    ('seg_0AB9_10.asm', '5E7D', 'call 0x1db7'),
    ('seg_0AB9_10.asm', '5E80', 'mov byte ptr [0xd0b6], 1'),
    ('seg_0AB9_10.asm', '5E85', 'jmp 0x5eaf'),
    ('seg_0AB9_10.asm', '5E87', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_10.asm', '5E8B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_10.asm', '5E8F', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5E91', 'shl ax, 2'),
    ('seg_0AB9_10.asm', '5E94', 'push ax'),
    ('seg_0AB9_10.asm', '5E95', 'call far 1998:00D6'),
    ('seg_0AB9_10.asm', '5E9A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_10.asm', '5E9D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_10.asm', '5EA1', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5EA5', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_10.asm', '5EA8', 'mov ax, word ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '5EAB', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5EAF', 'leave'),
    ('seg_0AB9_10.asm', '5EB0', 'ret 2'),
    ('seg_0AB9_10.asm', '5EB3', 'push bp'),
    ('seg_0AB9_10.asm', '5EB4', 'mov bp, sp'),
    ('seg_0AB9_10.asm', '5EB6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5EB9', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5EBD', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5EC1', 'jne 0x5eca'),
    ('seg_0AB9_10.asm', '5EC3', 'push bp'),
    ('seg_0AB9_10.asm', '5EC4', 'call 0x5e09'),
    ('seg_0AB9_10.asm', '5EC7', 'jmp 0x5fa7'),
    ('seg_0AB9_10.asm', '5ECA', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_10.asm', '5ECF', 'jne 0x5f46'),
    ('seg_0AB9_10.asm', '5ED1', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5ED4', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5ED8', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5EDA', 'push ax'),
    ('seg_0AB9_10.asm', '5EDB', 'call 0'),
    ('seg_0AB9_10.asm', '5EDE', 'or al, al'),
    ('seg_0AB9_10.asm', '5EE0', 'je 0x5ef8'),
    ('seg_0AB9_10.asm', '5EE2', 'push word ptr [0xae6]'),
    ('seg_0AB9_10.asm', '5EE6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5EE9', 'push es'),
    ('seg_0AB9_10.asm', '5EEA', 'push di'),
    ('seg_0AB9_10.asm', '5EEB', 'push cs'),
    ('seg_0AB9_10.asm', '5EEC', 'call 0x1f5e'),
    ('seg_0AB9_10.asm', '5EEF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5EF2', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5EF6', 'jmp 0x5f44'),
    ('seg_0AB9_10.asm', '5EF8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5EFB', 'push es'),
    ('seg_0AB9_10.asm', '5EFC', 'push di'),
    ('seg_0AB9_10.asm', '5EFD', 'push cs'),
    ('seg_0AB9_10.asm', '5EFE', 'call 0x1e9f'),
    ('seg_0AB9_10.asm', '5F01', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5F03', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '5F05', 'push ax'),
    ('seg_0AB9_10.asm', '5F06', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F09', 'push es'),
    ('seg_0AB9_10.asm', '5F0A', 'push di'),
    ('seg_0AB9_10.asm', '5F0B', 'push cs'),
    ('seg_0AB9_10.asm', '5F0C', 'call 0x1e4e'),
    ('seg_0AB9_10.asm', '5F0F', 'cwde'),
    ('seg_0AB9_10.asm', '5F10', 'imul di, ax, 0x14'),
    ('seg_0AB9_10.asm', '5F13', 'pop ax'),
    ('seg_0AB9_10.asm', '5F14', 'add di, ax'),
    ('seg_0AB9_10.asm', '5F16', 'mov ax, word ptr [di + 0xaba]'),
    ('seg_0AB9_10.asm', '5F1A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F1D', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5F21', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '5F24', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5F26', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '5F29', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '5F2D', 'push ds'),
    ('seg_0AB9_10.asm', '5F2E', 'push di'),
    ('seg_0AB9_10.asm', '5F2F', 'push cs'),
    ('seg_0AB9_10.asm', '5F30', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '5F33', 'cwde'),
    ('seg_0AB9_10.asm', '5F34', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '5F36', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F39', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_10.asm', '5F3D', 'cwde'),
    ('seg_0AB9_10.asm', '5F3E', 'mul dx'),
    ('seg_0AB9_10.asm', '5F40', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '5F44', 'jmp 0x5f92'),
    ('seg_0AB9_10.asm', '5F46', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F49', 'push es'),
    ('seg_0AB9_10.asm', '5F4A', 'push di'),
    ('seg_0AB9_10.asm', '5F4B', 'push cs'),
    ('seg_0AB9_10.asm', '5F4C', 'call 0x1e4e'),
    ('seg_0AB9_10.asm', '5F4F', 'or al, al'),
    ('seg_0AB9_10.asm', '5F51', 'jne 0x5f7a'),
    ('seg_0AB9_10.asm', '5F53', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F56', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5F5A', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5F5C', 'push ax'),
    ('seg_0AB9_10.asm', '5F5D', 'call 0'),
    ('seg_0AB9_10.asm', '5F60', 'or al, al'),
    ('seg_0AB9_10.asm', '5F62', 'je 0x5f7a'),
    ('seg_0AB9_10.asm', '5F64', 'push word ptr [0xae6]'),
    ('seg_0AB9_10.asm', '5F68', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F6B', 'push es'),
    ('seg_0AB9_10.asm', '5F6C', 'push di'),
    ('seg_0AB9_10.asm', '5F6D', 'push cs'),
    ('seg_0AB9_10.asm', '5F6E', 'call 0x1f5e'),
    ('seg_0AB9_10.asm', '5F71', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F74', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5F78', 'jmp 0x5f92'),
    ('seg_0AB9_10.asm', '5F7A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F7D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '5F81', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '5F83', 'mov di, ax'),
    ('seg_0AB9_10.asm', '5F85', 'shl di, 1'),
    ('seg_0AB9_10.asm', '5F87', 'mov ax, word ptr [di + 0xae6]'),
    ('seg_0AB9_10.asm', '5F8B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F8E', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '5F92', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5F95', 'push es'),
    ('seg_0AB9_10.asm', '5F96', 'push di'),
    ('seg_0AB9_10.asm', '5F97', 'push cs'),
    ('seg_0AB9_10.asm', '5F98', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '5F9B', 'or al, al'),
    ('seg_0AB9_10.asm', '5F9D', 'je 0x5fa7'),
    ('seg_0AB9_10.asm', '5F9F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '5FA2', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_10.asm', '5FA7', 'leave'),
    ('seg_0AB9_10.asm', '5FA8', 'retf 4'),
    ('seg_0AB9_03.asm', '1FB3', 'retf 4'),
    ('seg_0AB9_03.asm', '1CD3', 'retf 4'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
    ('seg_0AB9_03.asm', '1F96', 'retf 6'),
    ('seg_0AB9_03.asm', '1EC9', 'retf 4'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_03.asm', '1C7B', 'ret 2'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_03.asm', '1A4B', 'ret'),
    ('seg_0AB9_01.asm', '001D', 'ret 2'),
    ('seg_0AB9_05.asm', '2C81', 'retf 6'),
    ('seg_0AB9_05.asm', '2ED1', 'retf 4'),
    ('seg_0AB9_05.asm', '2C3A', 'retf 4'),
    ('seg_0AB9_06.asm', '3B1E', 'retf 4'),
    ('seg_0AB9_06.asm', '3396', 'retf 4'),
    ('seg_0AB9_04.asm', '2126', 'retf 6'),
    ('seg_0AB9_05.asm', '2DB1', 'retf 8'),
    ('seg_0AB9_04.asm', '2937', 'retf 8'),
    ('seg_0AB9_12.asm', '6F6B', 'retf 4'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_0AB9_10.asm', '5D1C', 'ret 2'),
    ('seg_1998_01.asm', '00FD', 'retf 2'),
    ('seg_1998_01.asm', '0228', 'retf 2'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
]
FUZZ = [(1, 150), (2, 150), (3, 150)]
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
    small = lambda: rng.choice([0, 1, 2, 3, 7, 8, 12, 21, 22, rng.randrange(0, 38)])
    put(0xD0A4, small())
    put(0xD0A5, small())
    put(0xD56, rng.choice([0, 5, 6, 12]))
    put(0xD57, rng.choice([0, 5, 6, 12]))
    put(0xD09F, small())
    put(0xD0B6, rng.choice([0, 1]))
    put(0xD0B9, rng.choice([0, 0, 1, 0xFF]))
    for a in (0xCF46, 0xCF47):
        put(a, rng.choice([0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFF, rng.randrange(256)]))
    point = rng.choice([0, 0x1234, rng.randrange(65536)])
    putw(0xD0A8, point)
    d2e, d32 = rng.randrange(65536), rng.randrange(65536)
    putw(0xD2E, d2e)
    putw(0xD32, d32)
    actor = regions[0xCF40][0xD09F - 0xCF40]
    record = bytearray(rng.randrange(256) for _ in range(32))
    side = lambda a: regions[0xCF40][a - 0xCF40]
    record[7] = rng.choice([actor, actor, side(0xD0A4), side(0xD0A5), (regions[0x0A90][0xD56 - 0xA90] + 0xB) & 0xFF, (regions[0x0A90][0xD57 - 0xA90] + 0xB) & 0xFF, rng.randrange(256)])
    record[0:2] = rng.choice([point, d2e, d32, rng.randrange(65536)]).to_bytes(2, 'little')
    record[0x11] = rng.choice([0, 1, 2, 255])
    record[0xE:0x10] = rng.randrange(0x80).to_bytes(2, 'little')
    rows = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    bank = bytes(rng.randrange(256) for _ in range(ORACLE.BANK_SIZE))
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(40)] for k in ORACLE.STUBS}
    for k, choices in (('1CBB', [0, 1, 0, 1, 2, 0xFF, 0xFE]), ('1CD6', [0, 1, 0, 1, 2, 0xFF, 0xFE]), ('1E4E', [0, 0, 1, 2, 0xFF, 0xFE]), ('1F99', [0, 1, 1]), ('1C1E', [0, 1, 1]),
                       ('0000', [0, 0, 1]), ('5CC4', [0, 1])):
        rets[k] = [rng.choice(choices) + ah() for _ in range(40)]
    rets['1F5E'] = [rng.randrange(65536) for _ in range(40)]
    return name, {lo: bytes(raw) for lo, raw in regions.items()}, bytes(record), rows, bank, rets, rng.randrange(65536)


SCENE = []


def machine(name, regions, record, rows, bank, rets, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, regions, record, rows, bank, rets, ax0)


def differs(want, got):
    return 'error' in want or want['regions'] != got['regions'] or want['record'] != got['record'] or want['calls'] != got['calls'] or not want['balanced']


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
ROWS = bytes([0] * 22 + [3] + [0] * 100)       # the row of index 2 (8 bytes each): byte +6 is 3
T = {0xD09F: 3, 0xD0A4: 7, 0xD0A5: 8, 0xD56: 5, 0xD57: 6, 0xAAD: 5}
TW = {0xD0A8: 0x1234, 0xD32: 0x2222, 0xD2E: 0x3333, 0xD30: 0x4444, 0xAB8: 0x0A0B, 0xABA: 0x0C0D, 0xABC: 0x0E0F, 0xAE6: 0x1011}      # the ready state: actor 3, sides' actors 7 and 8, slots 5 and 6


def W(b=None, w=None):
    return state({**T, **(b or {})}, {**TW, **(w or {})})


def N(claim, name, record, regions=None, rows=ROWS, bank=bytes(16), rets=NO, ax0=0xBEEF):
    return (claim, name, W() if regions is None else regions, record, rows, bank, rets, ax0)


NAMED = [   # (claim, routine, regions, record, rows, bank, rets, ax0)
    N('561E: word +8 takes word +0xA, byte +0xD the table 0AAA[byte +6 of the row of word +0xE], byte +9 grows by it, and 1F5E(word +8) answers the new word +8', '561E',
      rec(b7=1, w0xA=0x0102, w0xE=2, b9=7), rets={'1F5E': [0x5566], '1CD6': [1]}),
    N('561E: the record of the side\'s slot + 11 is given the word 0ABA', '561E', rec(b7=0x11, w0xE=2), rets={'1F5E': [0x1111, 0x2222], '1CD6': [1]}),
    N('561E: the actor\'s own record is given the word 0AB8', '561E', rec(b7=3, w0xE=2), rets={'1F5E': [0x1111, 0x3333], '1CD6': [1]}),
    N('561E: the actor\'s record, when 1F99 says so, gets byte +0x13 = 2, CF53 = 0 and 1DB7(0x31)', '561E', rec(b7=3, w0xE=2, b13=9), regions=W(b={0xCF53: 1}), rets={'1F99': [1], '1CD6': [1]}),
    N('561E: another record gets byte +0x13 = 0', '561E', rec(b7=4, w0xE=2, b13=9), rets={'1F99': [1], '1CD6': [1]}),
    N('561E: while D0B9 is set no flag is touched', '561E', rec(b7=3, w0xE=2, b13=9), regions=W(b={0xD0B9: 1}), rets={'1F99': [1], '1CD6': [1]}),
    N('56EE: when 1C1E(0) says so: target 0, 2625(1F5E(word 0ABC), 6), 1C7E(5), 01E0(2)', '56EE', rec(), regions=W(b={0xD0A0: 9}), rets={'1C1E': [1], '1F5E': [0x7788]}),
    N('56EE: otherwise nothing', '56EE', rec(), regions=W(b={0xD0A0: 9}), rets={'1C1E': [0]}),
    N('5728: a record at the word D32 aims at itself (word +8 := word +0)', '5728', rec(w0=0x2222)),
    N('5728: a record at the word D2E does too', '5728', rec(w0=0x3333)),
    N('5728: any other record aims at the word D30', '5728', rec(w0=0x5555)),
    N('5728: when 1F99 says so: byte +0x13 = 4, word +0 := D32, word +8 := it, and 6E28 is called', '5728', rec(w0=0x5555), rets={'1F99': [1]}),
    N('5B52: not for a record 1F99 refuses', '5B52', rec(b11=3), rets={'1F99': [0]}),
    N('5B52: with the flag D0B6 set: 2C3D(the side\'s actor), 1C7E(5)', '5B52', rec(b11=3), regions=W(b={0xD0B6: 1}), rets={'1F99': [1], '1CBB': [1]}),
    N('5B52: without the flag a positive countdown (byte +0x11) is lowered', '5B52', rec(b11=3), rets={'1F99': [1]}),
    N('5B52: at 0 the flag is raised: CF53 = 0, 1DB7(0x2A), 1A38', '5B52', rec(), regions=W(b={0xCF53: 1}), rets={'1F99': [1]}),
    N('5BC2: the actor\'s own record goes through 5B52', '5BC2', rec(b7=3), rets={'1F99': [0]}),
    N('5BC2: the record of the side\'s actor gets a random offset in bytes +8, +9', '5BC2', rec(b7=7), regions=W(b={0xCF46: 0x06, 0xCF47: 3}), rets={'1CBB': [0], '0D3F': [1, 0], '1ECC': [2], '076D': [3]}),
    N('5BC2: another record is handed to 3977', '5BC2', rec(b7=9), rets={'1CBB': [0]}),
    N('5C48: with the flag set: 2E53, 1C7E(5)', '5C48', rec(b11=3), regions=W(b={0xD0B6: 1}), rets={'1F99': [1]}),
    N('5C48: the countdown is lowered, then at 0 CF53 = 0, 1DB7(0x2C), flag, 1A38', '5C48', rec(), regions=W(b={0xCF53: 1}), rets={'1F99': [1]}),
    N('5CA1: the actor\'s own record goes through 5C48', '5CA1', rec(b7=3, b11=2), rets={'1F99': [1]}),
    N('5CA1: another record is handed to 3977', '5CA1', rec(b7=4)),
    N('5D1F: a record at the point with the flag set: 2BC6, 1C7E(5)', '5D1F', rec(w0=0x1234), regions=W(b={0xD0B6: 1}), rets={'1F99': [1]}),
    N('5D1F: with 5CC4 and no flag: byte +9 = -37 times 1ECC, 1DB7(0x2E), the flag', '5D1F', rec(w0=0x1234), rets={'1F99': [1], '5CC4': [1], '1ECC': [2]}),
    N('5D1F: with 5CC4 saying no nothing is done', '5D1F', rec(w0=0x1234), rets={'1F99': [1], '5CC4': [0]}),
    N('5D1F: a record elsewhere: target := byte +7, word +8 := the point', '5D1F', rec(w0=0x4321, b7=9), rets={'1F99': [1]}),
    N('5DA3: the actor\'s record goes through 5D1F', '5DA3', rec(b7=3, w0=0x1234), rets={'1F99': [0]}),
    N('5DA3: a record 0000 names goes to 32DA', '5DA3', rec(b7=9), rets={'0000': [1]}),
    N('5DA3: otherwise 20F5 decides: a hit zeroes word +8', '5DA3', rec(b7=9, w0=0x4321, w8=0x7777), rets={'0000': [0], '20F5': [1]}),
    N('5DA3: no hit: 3977', '5DA3', rec(b7=9), rets={'0000': [0], '20F5': [0]}),
    N('5E09: a record at the point with the flag set: 2CCD(0x11, 3), 1C7E(5)', '5E09', rec(w0=0x1234), regions=W(b={0xD0B6: 1}), rets={'1F99': [1]}),
    N('5E09: with 1C1E and no flag: byte +9 = 24 times 1ECC, 1DB7(0x2F), the flag', '5E09', rec(w0=0x1234), rets={'1F99': [1], '1C1E': [1], '1ECC': [2]}),
    N('5E09: with D0B9 set the code is 0x3C', '5E09', rec(w0=0x1234), regions=W(b={0xD0B9: 1}), rets={'1F99': [1], '1C1E': [1], '1ECC': [2]}),
    N('5E09: a record elsewhere: 00D6(4 times the bank\'s byte +2), target, word +8', '5E09', rec(w0=0x4321, b7=9), bank=bytes([0, 0, 5] + [0] * 13), rets={'1F99': [1]}),
    N('5EB3: the actor\'s record goes through 5E09', '5EB3', rec(b7=3), rets={'1F99': [0]}),
    N('5EB3: a record 0000 names takes 1F5E(word 0AE6)', '5EB3', rec(b7=9, b9=2), rets={'0000': [1], '1F5E': [0x6677], '1F99': [0]}),
    N('5EB3: otherwise word +8 comes from the table 0ABA[20 * 1E4E + 2 * 1E9F] and byte +9 is multiplied by 1ECC', '5EB3', rec(b7=9, b9=3),
      rets={'0000': [0], '1E9F': [2], '1E4E': [1], '1ECC': [4], '1F99': [0]}),
    N('5EB3: with D0B9 set and 1E4E = 0 and 0000 true: 1F5E', '5EB3', rec(b7=9), regions=W(b={0xD0B9: 1}), rets={'1E4E': [0], '0000': [1], '1F5E': [0x6677], '1F99': [0]}),
    N('5EB3: with D0B9 set otherwise the word 0AE6[byte +7]', '5EB3', rec(b7=9), regions=W(b={0xD0B9: 1}, w={0xAE6 + 18: 0x4242}), rets={'1E4E': [1], '1F99': [0]}),
    N('5EB3: byte +0x13 is cleared when 1F99 says so', '5EB3', rec(b7=9, b13=5), rets={'0000': [1], '1F99': [1]}),
]


def B(name, record, regions=None, rows=ROWS, bank=bytes(16), rets=NO):
    return N('b', name, record, regions, rows, bank, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for flag in (0, 1):
        for count in (0, 1, 2, 0xFF):
            for name in ('5B52', '5C48'):
                for answer in (0, 1, 0x100, 0x1FF):
                    cases.append(B(name, rec(b11=count), W(b={0xD0B6: flag}), rets={'1F99': [answer], '1CBB': [1]}))
    for pointers in (0, 1, 2, 3, 0x7F, 0x80, 0xFD, 0xFE, 0xFF):
        for first, second in ((0, 0), (1, 0), (0, 1), (1, 1), (0x101, 0x100)):
            for r in (1, 0xFF, 2):
                for product in (0, 1, 0x100, 0xFFFF):
                    cases.append(B('5BC2', rec(b7=7, b8=9, b9=9), W(b={0xCF46: pointers, 0xCF47: 0x80}), rets={'1CBB': [0], '0D3F': [first, second], '1ECC': [r], '076D': [product]}))
    for side in (0, 1, 2, 0xFF, 0x100):
        for b7 in (3, 7, 8, 9):
            cases.append(B('5BC2', rec(b7=b7), rets={'1CBB': [side], '1F99': [1]}))
            cases.append(B('5CA1', rec(b7=b7, b11=1), rets={'1CBB': [side], '1F99': [1]}))
    for point in (0x1234, 0x1235, 0x1334, 0x1200):
        for flag in (0, 1):
            for answer in (0, 1, 0x100):
                for name, extra in (('5D1F', '5CC4'), ('5E09', '1C1E')):
                    cases.append(B(name, rec(w0=point, b7=9), W(b={0xD0B6: flag}), rets={'1F99': [1], extra: [answer], '1ECC': [0xFE]}))
                cases.append(B('5D1F', rec(w0=point), W(b={0xD0B6: flag}), rets={'1F99': [answer], '5CC4': [1]}))
    for free in (0, 1, 0xFF):
        cases.append(B('5E09', rec(w0=0x1234), W(b={0xD0B9: free}), rets={'1F99': [1], '1C1E': [1], '1ECC': [0x81]}))
    for z in (0, 1, 0x100, 0x1FF):
        for hit in (0, 1, 0x100):
            for b7 in (3, 9):
                cases.append(B('5DA3', rec(b7=b7, w0=0x4321, w8=0x7777), rets={'0000': [z], '20F5': [hit], '1F99': [0]}))
    for free in (0, 1):
        for same in (0, 1, 0x100, 0xFF):
            for kind in (0, 1, 0x100, 0xFF):
                for k in (0, 1, 2, 0xFF):
                    for count in (0, 1, 2):
                        cases.append(B('5EB3', rec(b7=9, b9=0x81), W(b={0xD0B9: free}), rets={'0000': [same], '1E4E': [kind], '1E9F': [k], '1ECC': [0xFE, 3], '1F5E': [0xBEEF], '1F99': [count]}))
    for slot in (0, 5, 6, 0xFF):
        for b7 in (0x0A, 0x0B, 0x10, 0x11, 0x12, 3, 7):
            for side in (0, 1):
                cases.append(B('561E', rec(b7=b7, w0xE=2, b9=0xFF), W(b={0xD56: slot, 0xD57: slot, 0xD09F: 3}), rets={'1CD6': [side], '1F5E': [0x1111, 0x2222, 0x3333], '1F99': [1]}))
    for flag in (0, 1, 0x100, 0xFF):
        for free in (0, 1):
            for b7 in (3, 4):
                cases.append(B('561E', rec(b7=b7, w0xE=2, b13=9), W(b={0xD0B9: free}), rets={'1F99': [flag], '1CD6': [1]}))
    for row in (0, 1, 2, 3, 0x7F):
        cases.append(B('561E', rec(b7=1, w0xA=0x0102, w0xE=row, b9=0xF0), rows=bytes(range(256)) * 4, rets={'1F5E': [0x5566, 0, 0], '1CD6': [0]}))
    for answer in (0, 1, 0x100, 0x200):
        cases.append(B('56EE', rec(), W(b={0xD0A0: 9}), rets={'1C1E': [answer], '1F5E': [0x7788]}))
    for w0 in (0x2222, 0x3333, 0x2223, 0x2322, 0x3334, 0x5555):
        for answer in (0, 1, 0x100):
            cases.append(B('5728', rec(w0=w0, b13=5), rets={'1F99': [answer]}))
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
    return {'task': 'T272', 'what': 'the effects of the routines 0AB9:561E ... 5EB3 run as machine code from the listing bytes (the scene record after, digests of the data windows, the calls to the stubbed routines)', 'cases': cases}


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
    print(f'T272 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
