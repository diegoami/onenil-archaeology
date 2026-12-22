#!/usr/bin/env python3
"""T377: the match engine's human selection screen `0AB9:7EF0`: the listing it is run from (with the runtime's string routines, block move and clamp), the rule (`model.py`) and the routine's machine code.

    python3 runs/T377/check.py --check       the listing (digests of the routine, the runtime routines it runs, every instruction of `7EF0`), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the calls to the stubs, the data segment, the four buffers, the parent's frame, the stack)
    python3 runs/T377/check.py --record      write selection-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't377_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'selection-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '7EF0'): ('seg_0AB9_13.asm', '5a81560a233d0990b5ec9d115a56b2fe33231b8adfa604ea60284ef0769e8f80', 349),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
    ('26C9', '0A12'): ('seg_26C9_02.asm', 'f9169e2b5cd5030a089fabfda3b6bef5d17f77b231d807f2b6cc37249ee99d65', 10),
    ('26C9', '0C6F'): ('seg_26C9_02.asm', 'b3e8697086031abf291296a9ffbe60bbb0f62f1c59b72596b66abf605bbd57b4', 9),
    ('26C9', '0BFE'): ('seg_26C9_02.asm', '999c347b1f0858275eea453fc310aa89bb8f8a79cd61c3809d4c73f56d05473e', 43),
    ('26C9', '0B53'): ('seg_26C9_02.asm', 'ded06905e65fb7e3b080b0103a84eef2e4b8586fc7accea19204524756f4d191', 13),
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),
    ('26C9', '0B6D'): ('seg_26C9_02.asm', 'bdd4c4329c47440d084d23df54e6fe57bea3636f2d59f009125c5d8432b9ff5c', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_13.asm', '7EF0', 'enter 0x20a, 0'),
    ('seg_0AB9_13.asm', '7EF4', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '7EF7', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '7EFB', 'cwde'),
    ('seg_0AB9_13.asm', '7EFC', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7EFE', 'shl di, 1'),
    ('seg_0AB9_13.asm', '7F00', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_13.asm', '7F05', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_13.asm', '7F09', 'add di, ax'),
    ('seg_0AB9_13.asm', '7F0B', 'add di, 0xffc2'),
    ('seg_0AB9_13.asm', '7F0F', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_13.asm', '7F12', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_13.asm', '7F15', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_13.asm', '7F19', 'push es'),
    ('seg_0AB9_13.asm', '7F1A', 'push di'),
    ('seg_0AB9_13.asm', '7F1B', 'les di, ptr [0xd096]'),
    ('seg_0AB9_13.asm', '7F1F', 'push es'),
    ('seg_0AB9_13.asm', '7F20', 'push di'),
    ('seg_0AB9_13.asm', '7F21', 'push 0xfa0'),
    ('seg_0AB9_13.asm', '7F24', 'call far 26C9:0A12'),
    ('seg_0AB9_13.asm', '7F29', 'mov al, byte ptr [0x9a2a]'),
    ('seg_0AB9_13.asm', '7F2C', 'mov byte ptr [bp - 6], al'),
    ('seg_0AB9_13.asm', '7F2F', 'mov byte ptr [0x9a2a], 1'),
    ('seg_0AB9_13.asm', '7F34', 'mov byte ptr [bp - 5], 1'),
    ('seg_0AB9_13.asm', '7F38', 'mov word ptr [bp - 4], 0xb'),
    ('seg_0AB9_13.asm', '7F3D', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '7F42', 'jmp 0x7f47'),
    ('seg_0AB9_13.asm', '7F44', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7F47', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7F4A', 'shl ax, 1'),
    ('seg_0AB9_13.asm', '7F4C', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_13.asm', '7F4F', 'add di, ax'),
    ('seg_0AB9_13.asm', '7F51', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_13.asm', '7F55', 'call far 1B55:4F89'),
    ('seg_0AB9_13.asm', '7F5A', 'or al, al'),
    ('seg_0AB9_13.asm', '7F5C', 'je 0x7f61'),
    ('seg_0AB9_13.asm', '7F5E', 'dec word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '7F61', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_13.asm', '7F65', 'jne 0x7f44'),
    ('seg_0AB9_13.asm', '7F67', 'mov di, 0x1c6e'),
    ('seg_0AB9_13.asm', '7F6A', 'push ds'),
    ('seg_0AB9_13.asm', '7F6B', 'push di'),
    ('seg_0AB9_13.asm', '7F6C', 'mov di, 0xdd5c'),
    ('seg_0AB9_13.asm', '7F6F', 'push ds'),
    ('seg_0AB9_13.asm', '7F70', 'push di'),
    ('seg_0AB9_13.asm', '7F71', 'call far 232A:052F'),
    ('seg_0AB9_13.asm', '7F76', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '7F79', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '7F7D', 'cwde'),
    ('seg_0AB9_13.asm', '7F7E', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7F80', 'shl di, 1'),
    ('seg_0AB9_13.asm', '7F82', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_13.asm', '7F86', 'call far 1B55:0EA2'),
    ('seg_0AB9_13.asm', '7F8B', 'push ax'),
    ('seg_0AB9_13.asm', '7F8C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '7F8F', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '7F93', 'cwde'),
    ('seg_0AB9_13.asm', '7F94', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7F96', 'shl di, 1'),
    ('seg_0AB9_13.asm', '7F98', 'mov ax, word ptr [di - 0x291c]'),
    ('seg_0AB9_13.asm', '7F9C', 'shl ax, 4'),
    ('seg_0AB9_13.asm', '7F9F', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_13.asm', '7FA3', 'add di, ax'),
    ('seg_0AB9_13.asm', '7FA5', 'add di, 0xfff0'),
    ('seg_0AB9_13.asm', '7FA9', 'push es'),
    ('seg_0AB9_13.asm', '7FAA', 'push di'),
    ('seg_0AB9_13.asm', '7FAB', 'push 0x19'),
    ('seg_0AB9_13.asm', '7FAD', 'push 1'),
    ('seg_0AB9_13.asm', '7FAF', 'mov di, 0xdd5c'),
    ('seg_0AB9_13.asm', '7FB2', 'push ds'),
    ('seg_0AB9_13.asm', '7FB3', 'push di'),
    ('seg_0AB9_13.asm', '7FB4', 'call far 232A:041B'),
    ('seg_0AB9_13.asm', '7FB9', 'mov di, 0x1b5c'),
    ('seg_0AB9_13.asm', '7FBC', 'push ds'),
    ('seg_0AB9_13.asm', '7FBD', 'push di'),
    ('seg_0AB9_13.asm', '7FBE', 'mov di, 0xdd5c'),
    ('seg_0AB9_13.asm', '7FC1', 'push ds'),
    ('seg_0AB9_13.asm', '7FC2', 'push di'),
    ('seg_0AB9_13.asm', '7FC3', 'call far 232A:052F'),
    ('seg_0AB9_13.asm', '7FC8', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_13.asm', '7FCB', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7FCD', 'shl ax, 1'),
    ('seg_0AB9_13.asm', '7FCF', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_13.asm', '7FD2', 'add di, ax'),
    ('seg_0AB9_13.asm', '7FD4', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_13.asm', '7FD8', 'push cs'),
    ('seg_0AB9_13.asm', '7FD9', 'call 0x95b3'),
    ('seg_0AB9_13.asm', '7FDC', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '7FE1', 'jmp 0x7fe6'),
    ('seg_0AB9_13.asm', '7FE3', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7FE6', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_13.asm', '7FEA', 'push ss'),
    ('seg_0AB9_13.asm', '7FEB', 'push di'),
    ('seg_0AB9_13.asm', '7FEC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '7FEF', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '7FF3', 'cwde'),
    ('seg_0AB9_13.asm', '7FF4', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7FF6', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7FFA', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7FFC', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7FFF', 'push ax'),
    ('seg_0AB9_13.asm', '8000', 'call far 26C9:0C6F'),
    ('seg_0AB9_13.asm', '8005', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8008', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '800C', 'cwde'),
    ('seg_0AB9_13.asm', '800D', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8010', 'add di, ax'),
    ('seg_0AB9_13.asm', '8012', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '8016', 'push ss'),
    ('seg_0AB9_13.asm', '8017', 'push di'),
    ('seg_0AB9_13.asm', '8018', 'call far 26C9:0BFE'),
    ('seg_0AB9_13.asm', '801D', 'or ax, ax'),
    ('seg_0AB9_13.asm', '801F', 'jne 0x803b'),
    ('seg_0AB9_13.asm', '8021', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '8024', 'shl ax, 1'),
    ('seg_0AB9_13.asm', '8026', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_13.asm', '8029', 'add di, ax'),
    ('seg_0AB9_13.asm', '802B', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_13.asm', '802F', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '8032', 'inc ax'),
    ('seg_0AB9_13.asm', '8033', 'push ax'),
    ('seg_0AB9_13.asm', '8034', 'push 0x3c'),
    ('seg_0AB9_13.asm', '8036', 'call far 1B55:1FF1'),
    ('seg_0AB9_13.asm', '803B', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_13.asm', '803F', 'jne 0x7fe3'),
    ('seg_0AB9_13.asm', '8041', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_13.asm', '8044', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '8046', 'inc ax'),
    ('seg_0AB9_13.asm', '8047', 'push ax'),
    ('seg_0AB9_13.asm', '8048', 'push 0x3b'),
    ('seg_0AB9_13.asm', '804A', 'push 0xe'),
    ('seg_0AB9_13.asm', '804C', 'call far 232A:0203'),
    ('seg_0AB9_13.asm', '8051', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8054', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8058', 'cwde'),
    ('seg_0AB9_13.asm', '8059', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '805C', 'add di, ax'),
    ('seg_0AB9_13.asm', '805E', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '8062', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '8064', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0AB9_13.asm', '8067', 'mov ax, 1'),
    ('seg_0AB9_13.asm', '806A', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_13.asm', '806D', 'ja 0x80b2'),
    ('seg_0AB9_13.asm', '806F', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_13.asm', '8072', 'jmp 0x8077'),
    ('seg_0AB9_13.asm', '8074', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '8077', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '807A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '807D', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8081', 'cwde'),
    ('seg_0AB9_13.asm', '8082', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8085', 'add di, ax'),
    ('seg_0AB9_13.asm', '8087', 'add di, dx'),
    ('seg_0AB9_13.asm', '8089', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '808D', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '808F', 'imul di, ax, 0x19'),
    ('seg_0AB9_13.asm', '8092', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '8096', 'push ds'),
    ('seg_0AB9_13.asm', '8097', 'pop es'),
    ('seg_0AB9_13.asm', '8098', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_13.asm', '809C', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '809F', 'add ax, 0xd'),
    ('seg_0AB9_13.asm', '80A2', 'push ax'),
    ('seg_0AB9_13.asm', '80A3', 'push 0x3c'),
    ('seg_0AB9_13.asm', '80A5', 'call far 1B55:1FF1'),
    ('seg_0AB9_13.asm', '80AA', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '80AD', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_13.asm', '80B0', 'jne 0x8074'),
    ('seg_0AB9_13.asm', '80B2', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_13.asm', '80B6', 'push es'),
    ('seg_0AB9_13.asm', '80B7', 'push di'),
    ('seg_0AB9_13.asm', '80B8', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_13.asm', '80BC', 'push es'),
    ('seg_0AB9_13.asm', '80BD', 'push di'),
    ('seg_0AB9_13.asm', '80BE', 'push 0xfa0'),
    ('seg_0AB9_13.asm', '80C1', 'call far 26C9:0A12'),
    ('seg_0AB9_13.asm', '80C6', 'call far 232A:099B'),
    ('seg_0AB9_13.asm', '80CB', 'lea di, [bp - 5]'),
    ('seg_0AB9_13.asm', '80CE', 'push ss'),
    ('seg_0AB9_13.asm', '80CF', 'push di'),
    ('seg_0AB9_13.asm', '80D0', 'push 0xb'),
    ('seg_0AB9_13.asm', '80D2', 'call far 232A:0EC4'),
    ('seg_0AB9_13.asm', '80D7', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_13.asm', '80DB', 'push ss'),
    ('seg_0AB9_13.asm', '80DC', 'push di'),
    ('seg_0AB9_13.asm', '80DD', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '80E0', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '80E4', 'cwde'),
    ('seg_0AB9_13.asm', '80E5', 'mov di, ax'),
    ('seg_0AB9_13.asm', '80E7', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '80EB', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '80ED', 'mov dx, ax'),
    ('seg_0AB9_13.asm', '80EF', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_13.asm', '80F2', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '80F4', 'add ax, dx'),
    ('seg_0AB9_13.asm', '80F6', 'push ax'),
    ('seg_0AB9_13.asm', '80F7', 'call far 26C9:0C6F'),
    ('seg_0AB9_13.asm', '80FC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '80FF', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8103', 'cwde'),
    ('seg_0AB9_13.asm', '8104', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8107', 'add di, ax'),
    ('seg_0AB9_13.asm', '8109', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '810D', 'push ss'),
    ('seg_0AB9_13.asm', '810E', 'push di'),
    ('seg_0AB9_13.asm', '810F', 'call far 26C9:0BFE'),
    ('seg_0AB9_13.asm', '8114', 'or ax, ax'),
    ('seg_0AB9_13.asm', '8116', 'jg 0x8131'),
    ('seg_0AB9_13.asm', '8118', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_13.asm', '811B', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '811D', 'shl ax, 1'),
    ('seg_0AB9_13.asm', '811F', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_13.asm', '8122', 'add di, ax'),
    ('seg_0AB9_13.asm', '8124', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_13.asm', '8128', 'call far 1B55:4F89'),
    ('seg_0AB9_13.asm', '812D', 'or al, al'),
    ('seg_0AB9_13.asm', '812F', 'je 0x8154'),
    ('seg_0AB9_13.asm', '8131', 'lea di, [bp - 5]'),
    ('seg_0AB9_13.asm', '8134', 'push ss'),
    ('seg_0AB9_13.asm', '8135', 'push di'),
    ('seg_0AB9_13.asm', '8136', 'push 1'),
    ('seg_0AB9_13.asm', '8138', 'push 0xb'),
    ('seg_0AB9_13.asm', '813A', 'cmp byte ptr [0xde88], 6'),
    ('seg_0AB9_13.asm', '813F', 'mov al, 0'),
    ('seg_0AB9_13.asm', '8141', 'jne 0x8144'),
    ('seg_0AB9_13.asm', '8143', 'inc ax'),
    ('seg_0AB9_13.asm', '8144', 'cwde'),
    ('seg_0AB9_13.asm', '8145', 'mov di, ax'),
    ('seg_0AB9_13.asm', '8147', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_13.asm', '814B', 'cwde'),
    ('seg_0AB9_13.asm', '814C', 'push ax'),
    ('seg_0AB9_13.asm', '814D', 'call far 24BC:048C'),
    ('seg_0AB9_13.asm', '8152', 'jmp 0x80d7'),
    ('seg_0AB9_13.asm', '8154', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_13.asm', '8159', 'jne 0x81c6'),
    ('seg_0AB9_13.asm', '815B', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_13.asm', '815F', 'push ss'),
    ('seg_0AB9_13.asm', '8160', 'push di'),
    ('seg_0AB9_13.asm', '8161', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8164', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8168', 'cwde'),
    ('seg_0AB9_13.asm', '8169', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '816C', 'add di, ax'),
    ('seg_0AB9_13.asm', '816E', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '8172', 'push ss'),
    ('seg_0AB9_13.asm', '8173', 'push di'),
    ('seg_0AB9_13.asm', '8174', 'call far 26C9:0B53'),
    ('seg_0AB9_13.asm', '8179', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_13.asm', '817D', 'push ss'),
    ('seg_0AB9_13.asm', '817E', 'push di'),
    ('seg_0AB9_13.asm', '817F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8182', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8186', 'cwde'),
    ('seg_0AB9_13.asm', '8187', 'mov di, ax'),
    ('seg_0AB9_13.asm', '8189', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '818D', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '818F', 'mov dx, ax'),
    ('seg_0AB9_13.asm', '8191', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_13.asm', '8194', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '8196', 'add ax, dx'),
    ('seg_0AB9_13.asm', '8198', 'push ax'),
    ('seg_0AB9_13.asm', '8199', 'call far 26C9:0C6F'),
    ('seg_0AB9_13.asm', '819E', 'call far 26C9:0BD2'),
    ('seg_0AB9_13.asm', '81A3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '81A6', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '81AA', 'cwde'),
    ('seg_0AB9_13.asm', '81AB', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '81AE', 'add di, ax'),
    ('seg_0AB9_13.asm', '81B0', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '81B4', 'push ss'),
    ('seg_0AB9_13.asm', '81B5', 'push di'),
    ('seg_0AB9_13.asm', '81B6', 'push 0xb'),
    ('seg_0AB9_13.asm', '81B8', 'call far 26C9:0B6D'),
    ('seg_0AB9_13.asm', '81BD', 'push 6'),
    ('seg_0AB9_13.asm', '81BF', 'call far 232A:0783'),
    ('seg_0AB9_13.asm', '81C4', 'jmp 0x8208'),
    ('seg_0AB9_13.asm', '81C6', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_13.asm', '81CB', 'jne 0x81dc'),
    ('seg_0AB9_13.asm', '81CD', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_13.asm', '81D2', 'mov al, 0'),
    ('seg_0AB9_13.asm', '81D4', 'jne 0x81d7'),
    ('seg_0AB9_13.asm', '81D6', 'inc ax'),
    ('seg_0AB9_13.asm', '81D7', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_13.asm', '81DA', 'jmp 0x8208'),
    ('seg_0AB9_13.asm', '81DC', 'cmp byte ptr [0xde88], 1'),
    ('seg_0AB9_13.asm', '81E1', 'jne 0x8208'),
    ('seg_0AB9_13.asm', '81E3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '81E6', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '81EA', 'cwde'),
    ('seg_0AB9_13.asm', '81EB', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '81EE', 'add di, ax'),
    ('seg_0AB9_13.asm', '81F0', 'cmp byte ptr ss:[di - 0x1a], 0'),
    ('seg_0AB9_13.asm', '81F5', 'jbe 0x8208'),
    ('seg_0AB9_13.asm', '81F7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '81FA', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '81FE', 'cwde'),
    ('seg_0AB9_13.asm', '81FF', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8202', 'add di, ax'),
    ('seg_0AB9_13.asm', '8204', 'dec byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '8208', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '820B', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '820F', 'cwde'),
    ('seg_0AB9_13.asm', '8210', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8213', 'add di, ax'),
    ('seg_0AB9_13.asm', '8215', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '8219', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '821B', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '821E', 'je 0x8223'),
    ('seg_0AB9_13.asm', '8220', 'jmp 0x7fb9'),
    ('seg_0AB9_13.asm', '8223', 'les di, ptr [0xd096]'),
    ('seg_0AB9_13.asm', '8227', 'push es'),
    ('seg_0AB9_13.asm', '8228', 'push di'),
    ('seg_0AB9_13.asm', '8229', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_13.asm', '822D', 'push es'),
    ('seg_0AB9_13.asm', '822E', 'push di'),
    ('seg_0AB9_13.asm', '822F', 'push 0xfa0'),
    ('seg_0AB9_13.asm', '8232', 'call far 26C9:0A12'),
    ('seg_0AB9_13.asm', '8237', 'mov al, byte ptr [bp - 6]'),
    ('seg_0AB9_13.asm', '823A', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_13.asm', '823D', 'call far 24BC:0C58'),
    ('seg_0AB9_13.asm', '8242', 'or al, al'),
    ('seg_0AB9_13.asm', '8244', 'je 0x824d'),
    ('seg_0AB9_13.asm', '8246', 'call far 232A:099B'),
    ('seg_0AB9_13.asm', '824B', 'jmp 0x823d'),
    ('seg_0AB9_13.asm', '824D', 'mov byte ptr [0xde88], 0'),
    ('seg_0AB9_13.asm', '8252', 'leave'),
    ('seg_0AB9_13.asm', '8253', 'ret 2'),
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


BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, maps, rows, frame, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, maps, rows, frame, script)


def compare(name, args, ds, maps, rows, frame, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the four buffers, the parent's frame, the stack."""
    want = machine(name, args, ds, maps, rows, frame, script)
    try:
        calls, d2, m2, f2 = model.rule(name, list(args), ds, maps, rows, frame, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['exhausted']:
        return f'{name}{args}: the script was exhausted (a case the checker should not hold)'
    if want['calls'] != calls or want['ds'] != d2 or want['maps'] != m2 or want['frame'] != f2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} buffers {want["maps"] == m2} frame {want["frame"] == f2} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

PLAYERS = 0xCCEF
SELECT, FLAG, KEY = 0xD56, 0x9A2A, 0xDE88


def case(side=0, club=2, letters=(), put=None, rows=None, other=None, script=None, base_char=0):
    """A call: `letters` the slots picked so far (the string of the side), `rows` the eleven words of the club's row, `script` {stub: [answers]} (a long default after what is given)."""
    ds = base_ds()
    ds[SELECT + side] = base_char
    ds[0xD6E4 + 2 * side], ds[0xD6E5 + 2 * side] = club & 0xFF, club >> 8
    ds[0xA338], ds[0xA339] = 1, 0xFF
    ds[KEY], ds[KEY + 1] = 0x55, 0xAA                  # the key byte and its neighbour start non-zero: the routine writes the first and clears it at the end
    for at, v in (put or {}).items():
        ds[at] = v
    frame = bytearray(ORACLE.FRAME_SIZE)
    frame[1] = side
    s = ORACLE.FRAME_LO - 0x1A + 12 * side
    frame[s] = len(letters)
    frame[s + 1:s + 1 + len(letters)] = bytes(letters)
    other = other or {}
    for at, v in other.items():
        frame[at] = v
    row = bytearray(ORACLE.ROWS_SIZE)
    first = (club * 0x3E - 0x3E)
    for k, w in enumerate(rows or [0x0101 * (k + 1) for k in range(11)]):
        row[first + 2 * k:first + 2 * k + 2] = (w & 0xFFFF).to_bytes(2, 'little')
    maps = [bytes(range(256)) * 16, bytes(ORACLE.MAP_SIZE), bytes(reversed(range(256))) * 16, bytes([7]) * ORACLE.MAP_SIZE]
    return '7EF0', (), bytes(ds), maps, bytes(row), bytes(frame), {k: list(v) for k, v in (script or {}).items()}


def keys(*pairs, tail=()):
    """The menu answers: (key, selection) pairs, then `tail`."""
    return [k | s << 8 for k, s in pairs] + list(tail)


QUIET = {'4F89': [0] * 60, '0EA2': [0x1234] * 4, '0C58': [0] * 4}


def valid(c):
    try:
        MODEL.rule(*c)
    except Exception:
        return False
    return True


def random_case(rng, name=None):
    for _ in range(200):
        side = rng.choice([0, 1])
        club = rng.choice([2, 3, 5, 31])
        base_char = rng.choice([0, 1, 5, 0x40, 0xF5, 0xFA])
        letters = [(base_char + rng.randrange(1, 12)) & 0xFF if rng.random() < 0.6 else rng.randrange(256) for _ in range(rng.choice([0, 0, 1, 2, 4, 8, 10, 11]))]
        rows = [rng.choice([0, 1, 0x100, 0x1FF, rng.randrange(0x10000)]) for _ in range(11)]
        deltas = (rng.choice([1, 1, 1, 0xFF, 2, 0xFE, 5, 0x80, 0]), rng.choice([1, 0xFF, 2, 0xFE, 0, 0x7F]))
        put = {0xA338: deltas[0], 0xA339: deltas[1], FLAG: rng.choice([0, 1, 7]), 0xD1CB: rng.randrange(256), KEY: rng.randrange(256), KEY + 1: rng.randrange(256)}
        for k in range(25):                                             # the player records the picked slots point at
            put[PLAYERS + (letters[k % len(letters)] if letters else k) * 0x19 + 0xE] = rng.randrange(256)
            put[PLAYERS + (letters[k % len(letters)] if letters else k) * 0x19 + 0xF] = rng.randrange(256)
        n = 80
        script = {
            '4F89': [rng.choice([0, 0, 0, 1, 0x100, 0x1FF, 0xFF, 0x80]) for _ in range(n)],
            '0EA2': [rng.randrange(0x10000) for _ in range(2)],
            '0C58': [rng.choice([0, 0, 1, 0x100, 0x101]) for _ in range(n)],
            '0EC4': [rng.choice([2, 2, 2, 2, 1, 1, 0xD, 6, 3, 0, 0x102, 0x10D, 0x206, 0xFF]) | rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 11, 0, 12, 0xFF]) << 8 for _ in range(n)],
        }
        c = case(side, club, letters, put, rows, {k: rng.randrange(256) for k in (0, 2, 3, 4, 5, 30, 31, 35)}, script, base_char)
        if valid(c):
            return c
    raise RuntimeError('no valid random case')


NAMED = []          # (claim, routine, args, ds, maps, rows, frame, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('7EF0: the first picked slot: the rows are asked (4F89) for each of the eleven players, the goal is 11 less the taken ones; the buffers copied; the first key 2 appends the letter and 0783(6); the key 1 deletes; the loop ends when the length is the goal',
      *case(letters=(), script={'4F89': [0] * 11 + [0] * 20, '0EA2': [9], '0C58': [0], '0EC4': keys((2, 1), (2, 2), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (2, 8), (2, 9), (2, 10), (2, 11))}))
named('7EF0: a taken player lowers the goal; a key 0xD toggles DS:9A2A; the selection steps on over a picked or a taken slot (the step from DS:A338, DS:A339 when the key is 6)',
      *case(letters=(3,), base_char=0, rows=[0x101 * (k + 1) for k in range(11)], script={'4F89': [1] + [0] * 10 + [0, 0, 1, 0, 0, 0] + [0] * 40, '0EA2': [9], '0C58': [0], '0EC4': keys((0xD, 3), (6, 3), (2, 5), (1, 4), (2, 6), (2, 7), (2, 8), (2, 9), (2, 10), (2, 11), (2, 2), (2, 1), (2, 3), (2, 4), (2, 5), (2, 6), (2, 7), (2, 8))}))
named('7EF0: side 1 uses the second string and DS:D57; the end clears DS:DE88 and drains the key poll with 099B',
      *case(side=1, club=3, letters=(1, 2), base_char=0x10, script={'4F89': [0] * 40, '0EA2': [1], '0C58': [1, 1, 0], '0EC4': keys(*[(2, k) for k in range(1, 12)])}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for side in (0, 1):                                     # the string full (11) and empty, the goal at its ends
        for n in (0, 1, 10, 11):
            for taken in (0, 1, 5, 11):
                letters = [(5 + k) & 0xFF for k in range(1, n + 1)]
                rows = [0x100 * (k + 1) for k in range(11)]
                script = {'4F89': [1 if k < taken else 0 for k in range(11)] + [0] * 60, '0EA2': [7], '0C58': [0], '0EC4': keys(*([(1, 1)] * 11 + [(2, 11)] * 11 + [(2, 3)] * 11 + [(1, 4)] * 11))}
                c = case(side=side, club=4, letters=letters, put={0xA338: 1, 0xA339: 0xFF}, rows=rows, script=script, base_char=5)
                if valid(c):
                    cases.append(c)
    for step in (1, 0xFF, 2, 0xFE, 0, 12, 0xF4, 0x80):         # the clamp steps and its wrap at the ends: the first free slot after the taken ones
        for k in (0, 1, 2):
            letters = [(5 + j) & 0xFF for j in range(1, 11, 2)]
            script = {'4F89': [0] * 11 + [1, 0, 1, 0, 0] + [0] * 40, '0EA2': [7], '0C58': [0], '0EC4': keys((6, 1 + k), (2, 11), (2, 1), (2, 3), (2, 5), (2, 9), (2, 7), (2, 2), (2, 4), (2, 6), (2, 8), (2, 10), (2, 11))}
            c = case(letters=letters, put={0xA338: step, 0xA339: step ^ 0xFF}, script=script, base_char=5, club=2)
            if valid(c):
                cases.append(c)
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, *c in (NAMED if named_ is None else named_):
        p = compare(*c, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, name, args, ds, maps, rows, frame, script in NAMED:
        want = machine(name, args, ds, maps, rows, frame, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'frame_changed': changed(frame, want['frame']),
                    'buffers_changed': [changed(a, b) for a, b in zip(maps, want['maps'])], 'balanced': want['balanced']})
    return {'task': 'T377', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:7EF0 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["data_changed"]}, the routine gives {new["calls"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T377 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
