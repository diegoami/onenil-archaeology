#!/usr/bin/env python3
"""T283: the match engine's line records and position walk `0AB9:6D83`, `6F6E`, `759A`, `75E5`, `760C`, `6F98`, `70D5`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and
the routines' machine code.

    python3 runs/T283/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the seven), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, rows, maps and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment, both maps)
    python3 runs/T283/check.py --record      write walk-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't283_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'walk-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6D83'): ('seg_0AB9_11.asm', '6e62b57d144e81811df77f73afa8c952cb6cf6b049061cee215aab9a794dee99', 26),
    ('0AB9', '6F6E'): ('seg_0AB9_12.asm', 'eeffe88c26ce65eee1e6289a7a5b6632ae249e661a1b80a2ff988c608468a761', 14),
    ('0AB9', '759A'): ('seg_0AB9_12.asm', 'c3d247821233a245497dca2db14a8b5c625853f3613d9104a7fb82577fb4f46a', 31),
    ('0AB9', '75E5'): ('seg_0AB9_12.asm', 'e46d5c34284f43679d9b58e81920b3f4a1ee06664233f3ed06b22d7a44e6c2c7', 17),
    ('0AB9', '760C'): ('seg_0AB9_12.asm', 'a14b0909dd929718b645843694c26fe580b4b8ef7300f629c68f0a0b8cdd5dea', 111),
    ('0AB9', '6F98'): ('seg_0AB9_12.asm', '275f1d64be0f89b25fe1d55b34b9ecba747f7e4e0e4e415b13613dab01403c48', 117),
    ('0AB9', '70D5'): ('seg_0AB9_12.asm', 'f973798aaef7d5b75f6e6175a0d0661004bc37fb0cf1009a4bd064126e44d66f', 227),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F99'): ('seg_0AB9_03.asm', '375fe379e27b4d6ca562a1d84ec2d7305629ff9041471d72cd8c3595ded8aa3a', 13),
    ('1998', '084B'): ('seg_1998_01.asm', '208999a813dac125251716010d442de685dc1540fc4d47961ab1a686cb4f985e', 26),
    ('1998', '087B'): ('seg_1998_01.asm', 'ba21eae75af1cd80f8d73536d673a241bcef91c3e77b67f24e36b5726c57b41e', 69),
    ('1998', '09A3'): ('seg_1998_02.asm', '9b879ca70eb7a10655dd59a3c43ebc774c7743c5c7dd41a8e59c69f9d42e8d8b', 32),
    ('26C9', '0E1F'): ('seg_26C9_02.asm', 'b2193e0f7b945046a756e3ed43c4b9863208c0f99e08eefd5e10ee778f69a431', 45),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the seven routines
    ('seg_0AB9_11.asm', '6D83', 'enter 2, 0'),
    ('seg_0AB9_11.asm', '6D87', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_11.asm', '6D8B', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_11.asm', '6D90', 'je 0x6dbb'),
    ('seg_0AB9_11.asm', '6D92', 'call 0x1cd6'),
    ('seg_0AB9_11.asm', '6D95', 'push ax'),
    ('seg_0AB9_11.asm', '6D96', 'mov al, byte ptr [0xd0a1]'),
    ('seg_0AB9_11.asm', '6D99', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6D9B', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6D9E', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6DA2', 'push ds'),
    ('seg_0AB9_11.asm', '6DA3', 'push di'),
    ('seg_0AB9_11.asm', '6DA4', 'push cs'),
    ('seg_0AB9_11.asm', '6DA5', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '6DA8', 'pop dx'),
    ('seg_0AB9_11.asm', '6DA9', 'cmp al, dl'),
    ('seg_0AB9_11.asm', '6DAB', 'je 0x6dbb'),
    ('seg_0AB9_11.asm', '6DAD', 'push 0x42'),
    ('seg_0AB9_11.asm', '6DAF', 'call 0x1e14'),
    ('seg_0AB9_11.asm', '6DB2', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_11.asm', '6DB7', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_11.asm', '6DBB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6DBE', 'leave'),
    ('seg_0AB9_11.asm', '6DBF', 'ret'),
    ('seg_0AB9_12.asm', '6F6E', 'push bp'),
    ('seg_0AB9_12.asm', '6F6F', 'mov bp, sp'),
    ('seg_0AB9_12.asm', '6F71', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6F74', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '6F78', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_12.asm', '6F7B', 'xor ax, ax'),
    ('seg_0AB9_12.asm', '6F7D', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_12.asm', '6F80', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_12.asm', '6F85', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_12.asm', '6F8A', 'mov byte ptr [0xcf54], 0'),
    ('seg_0AB9_12.asm', '6F8F', 'mov byte ptr [0xd0bb], 0'),
    ('seg_0AB9_12.asm', '6F94', 'leave'),
    ('seg_0AB9_12.asm', '6F95', 'retf 4'),
    ('seg_0AB9_12.asm', '759A', 'enter 4, 0'),
    ('seg_0AB9_12.asm', '759E', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '75A1', 'cwde'),
    ('seg_0AB9_12.asm', '75A2', 'imul di, ax, 7'),
    ('seg_0AB9_12.asm', '75A5', 'add di, 0xcf2e'),
    ('seg_0AB9_12.asm', '75A9', 'push ds'),
    ('seg_0AB9_12.asm', '75AA', 'pop es'),
    ('seg_0AB9_12.asm', '75AB', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_12.asm', '75AE', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_12.asm', '75B1', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '75B4', 'cwde'),
    ('seg_0AB9_12.asm', '75B5', 'mov di, ax'),
    ('seg_0AB9_12.asm', '75B7', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_12.asm', '75BB', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '75BD', 'inc ax'),
    ('seg_0AB9_12.asm', '75BE', 'imul di, ax, 0x19'),
    ('seg_0AB9_12.asm', '75C1', 'add di, 0xccef'),
    ('seg_0AB9_12.asm', '75C5', 'push ds'),
    ('seg_0AB9_12.asm', '75C6', 'push di'),
    ('seg_0AB9_12.asm', '75C7', 'push cs'),
    ('seg_0AB9_12.asm', '75C8', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '75CB', 'cwde'),
    ('seg_0AB9_12.asm', '75CC', 'shl ax, 3'),
    ('seg_0AB9_12.asm', '75CF', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_12.asm', '75D2', 'mov byte ptr es:[di], al'),
    ('seg_0AB9_12.asm', '75D5', 'mov byte ptr es:[di + 1], 0'),
    ('seg_0AB9_12.asm', '75DA', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '75DD', 'mov word ptr es:[di + 2], ax'),
    ('seg_0AB9_12.asm', '75E1', 'leave'),
    ('seg_0AB9_12.asm', '75E2', 'ret 4'),
    ('seg_0AB9_12.asm', '75E5', 'push bp'),
    ('seg_0AB9_12.asm', '75E6', 'mov bp, sp'),
    ('seg_0AB9_12.asm', '75E8', 'push 1'),
    ('seg_0AB9_12.asm', '75EA', 'push bp'),
    ('seg_0AB9_12.asm', '75EB', 'call 0x759a'),
    ('seg_0AB9_12.asm', '75EE', 'push 0'),
    ('seg_0AB9_12.asm', '75F0', 'push bp'),
    ('seg_0AB9_12.asm', '75F1', 'call 0x759a'),
    ('seg_0AB9_12.asm', '75F4', 'mov byte ptr [0xcf3d], 0'),
    ('seg_0AB9_12.asm', '75F9', 'mov byte ptr [0xcf3c], 1'),
    ('seg_0AB9_12.asm', '75FE', 'mov ax, word ptr [0xcf3c]'),
    ('seg_0AB9_12.asm', '7601', 'mov word ptr [0xcf3e], ax'),
    ('seg_0AB9_12.asm', '7604', 'mov ax, word ptr [0xcf3c]'),
    ('seg_0AB9_12.asm', '7607', 'mov word ptr [0xcf43], ax'),
    ('seg_0AB9_12.asm', '760A', 'leave'),
    ('seg_0AB9_12.asm', '760B', 'ret'),
    ('seg_0AB9_12.asm', '760C', 'enter 0xc, 0'),
    ('seg_0AB9_12.asm', '7610', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_12.asm', '7614', 'jmp 0x7619'),
    ('seg_0AB9_12.asm', '7616', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '7619', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '761C', 'cwde'),
    ('seg_0AB9_12.asm', '761D', 'imul di, ax, 7'),
    ('seg_0AB9_12.asm', '7620', 'add di, 0xcf2e'),
    ('seg_0AB9_12.asm', '7624', 'push ds'),
    ('seg_0AB9_12.asm', '7625', 'pop es'),
    ('seg_0AB9_12.asm', '7626', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_12.asm', '7629', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_12.asm', '762C', 'mov byte ptr es:[di + 1], 0'),
    ('seg_0AB9_12.asm', '7631', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '7634', 'cwde'),
    ('seg_0AB9_12.asm', '7635', 'mov di, ax'),
    ('seg_0AB9_12.asm', '7637', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_12.asm', '763B', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '763D', 'inc ax'),
    ('seg_0AB9_12.asm', '763E', 'imul di, ax, 0x19'),
    ('seg_0AB9_12.asm', '7641', 'add di, 0xccef'),
    ('seg_0AB9_12.asm', '7645', 'push ds'),
    ('seg_0AB9_12.asm', '7646', 'push di'),
    ('seg_0AB9_12.asm', '7647', 'push cs'),
    ('seg_0AB9_12.asm', '7648', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '764B', 'cwde'),
    ('seg_0AB9_12.asm', '764C', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_12.asm', '764F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '7652', 'cwde'),
    ('seg_0AB9_12.asm', '7653', 'mov di, ax'),
    ('seg_0AB9_12.asm', '7655', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_12.asm', '7659', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '765B', 'add ax, 0xb'),
    ('seg_0AB9_12.asm', '765E', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0AB9_12.asm', '7661', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '7664', 'cwde'),
    ('seg_0AB9_12.asm', '7665', 'mov di, ax'),
    ('seg_0AB9_12.asm', '7667', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_12.asm', '766B', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '766D', 'inc ax'),
    ('seg_0AB9_12.asm', '766E', 'inc ax'),
    ('seg_0AB9_12.asm', '766F', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_12.asm', '7672', 'jg 0x76b1'),
    ('seg_0AB9_12.asm', '7674', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_12.asm', '7677', 'jmp 0x767c'),
    ('seg_0AB9_12.asm', '7679', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_12.asm', '767C', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_12.asm', '767F', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7683', 'cwde'),
    ('seg_0AB9_12.asm', '7684', 'mov cx, ax'),
    ('seg_0AB9_12.asm', '7686', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_12.asm', '768A', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_12.asm', '768E', 'cwde'),
    ('seg_0AB9_12.asm', '768F', 'mul word ptr [bp - 6]'),
    ('seg_0AB9_12.asm', '7692', 'cmp ax, cx'),
    ('seg_0AB9_12.asm', '7694', 'jge 0x76a9'),
    ('seg_0AB9_12.asm', '7696', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_12.asm', '769A', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_12.asm', '769E', 'cwde'),
    ('seg_0AB9_12.asm', '769F', 'mul word ptr [bp - 6]'),
    ('seg_0AB9_12.asm', '76A2', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_12.asm', '76A5', 'mov byte ptr es:[di + 1], al'),
    ('seg_0AB9_12.asm', '76A9', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_12.asm', '76AC', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_12.asm', '76AF', 'jne 0x7679'),
    ('seg_0AB9_12.asm', '76B1', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_12.asm', '76B4', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '76B8', 'cwde'),
    ('seg_0AB9_12.asm', '76B9', 'mul word ptr [bp - 6]'),
    ('seg_0AB9_12.asm', '76BC', 'mov byte ptr es:[di + 1], al'),
    ('seg_0AB9_12.asm', '76C0', 'push es'),
    ('seg_0AB9_12.asm', '76C1', 'push di'),
    ('seg_0AB9_12.asm', '76C2', 'call far 1998:087B'),
    ('seg_0AB9_12.asm', '76C7', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_12.asm', '76CA', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_12.asm', '76CF', 'mov al, 0'),
    ('seg_0AB9_12.asm', '76D1', 'jle 0x76d4'),
    ('seg_0AB9_12.asm', '76D3', 'inc ax'),
    ('seg_0AB9_12.asm', '76D4', 'mov dl, al'),
    ('seg_0AB9_12.asm', '76D6', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_12.asm', '76DB', 'mov al, 0'),
    ('seg_0AB9_12.asm', '76DD', 'jle 0x76e0'),
    ('seg_0AB9_12.asm', '76DF', 'inc ax'),
    ('seg_0AB9_12.asm', '76E0', 'cmp al, dl'),
    ('seg_0AB9_12.asm', '76E2', 'jne 0x7703'),
    ('seg_0AB9_12.asm', '76E4', 'cmp byte ptr [0xd0bc], 0'),
    ('seg_0AB9_12.asm', '76E9', 'je 0x7703'),
    ('seg_0AB9_12.asm', '76EB', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_12.asm', '76F0', 'je 0x7703'),
    ('seg_0AB9_12.asm', '76F2', 'push word ptr [0xcf5a]'),
    ('seg_0AB9_12.asm', '76F6', 'push word ptr es:[di]'),
    ('seg_0AB9_12.asm', '76F9', 'mov di, 0xcf56'),
    ('seg_0AB9_12.asm', '76FC', 'push ds'),
    ('seg_0AB9_12.asm', '76FD', 'push di'),
    ('seg_0AB9_12.asm', '76FE', 'call far 1998:09A3'),
    ('seg_0AB9_12.asm', '7703', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_12.asm', '7707', 'je 0x770c'),
    ('seg_0AB9_12.asm', '7709', 'jmp 0x7616'),
    ('seg_0AB9_12.asm', '770C', 'leave'),
    ('seg_0AB9_12.asm', '770D', 'ret'),
    ('seg_0AB9_12.asm', '6F98', 'enter 2, 0'),
    ('seg_0AB9_12.asm', '6F9C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '6F9F', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '6FA3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '6FA7', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '6FAB', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_12.asm', '6FAE', 'mov al, byte ptr es:[di + 0x10]'),
    ('seg_0AB9_12.asm', '6FB2', 'cmp al, 1'),
    ('seg_0AB9_12.asm', '6FB4', 'jne 0x6fbb'),
    ('seg_0AB9_12.asm', '6FB6', 'dec byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '6FB9', 'jmp 0x6ff7'),
    ('seg_0AB9_12.asm', '6FBB', 'cmp al, 2'),
    ('seg_0AB9_12.asm', '6FBD', 'jne 0x6fcf'),
    ('seg_0AB9_12.asm', '6FBF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '6FC2', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '6FC6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '6FCA', 'inc byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '6FCD', 'jmp 0x6ff7'),
    ('seg_0AB9_12.asm', '6FCF', 'cmp al, 3'),
    ('seg_0AB9_12.asm', '6FD1', 'jne 0x6fe4'),
    ('seg_0AB9_12.asm', '6FD3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '6FD6', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '6FDA', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '6FDE', 'dec byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '6FE2', 'jmp 0x6ff7'),
    ('seg_0AB9_12.asm', '6FE4', 'cmp al, 4'),
    ('seg_0AB9_12.asm', '6FE6', 'jne 0x6ff7'),
    ('seg_0AB9_12.asm', '6FE8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '6FEB', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '6FEF', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '6FF3', 'inc byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '6FF7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '6FFA', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '6FFE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7002', 'cmp byte ptr es:[di + 0x10], 5'),
    ('seg_0AB9_12.asm', '7007', 'jne 0x700c'),
    ('seg_0AB9_12.asm', '7009', 'jmp 0x70c9'),
    ('seg_0AB9_12.asm', '700C', 'push word ptr es:[di]'),
    ('seg_0AB9_12.asm', '700F', 'call far 1998:084B'),
    ('seg_0AB9_12.asm', '7014', 'or al, al'),
    ('seg_0AB9_12.asm', '7016', 'jne 0x701b'),
    ('seg_0AB9_12.asm', '7018', 'jmp 0x70c5'),
    ('seg_0AB9_12.asm', '701B', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_12.asm', '7020', 'jne 0x7025'),
    ('seg_0AB9_12.asm', '7022', 'jmp 0x70c9'),
    ('seg_0AB9_12.asm', '7025', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7028', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '702C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7030', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7034', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_12.asm', '7038', 'jne 0x703d'),
    ('seg_0AB9_12.asm', '703A', 'jmp 0x70c9'),
    ('seg_0AB9_12.asm', '703D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7041', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '7045', 'jne 0x704a'),
    ('seg_0AB9_12.asm', '7047', 'jmp 0x70c9'),
    ('seg_0AB9_12.asm', '704A', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_12.asm', '704E', 'shl ax, 3'),
    ('seg_0AB9_12.asm', '7051', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_12.asm', '7055', 'add di, ax'),
    ('seg_0AB9_12.asm', '7057', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_12.asm', '705C', 'je 0x70c9'),
    ('seg_0AB9_12.asm', '705E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7061', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '7065', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7069', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '706D', 'cwde'),
    ('seg_0AB9_12.asm', '706E', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '7070', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '7072', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '7075', 'cwde'),
    ('seg_0AB9_12.asm', '7076', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '707A', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_12.asm', '707E', 'add di, ax'),
    ('seg_0AB9_12.asm', '7080', 'add di, dx'),
    ('seg_0AB9_12.asm', '7082', 'cmp byte ptr es:[di + 0x90f], 5'),
    ('seg_0AB9_12.asm', '7088', 'je 0x70c9'),
    ('seg_0AB9_12.asm', '708A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '708D', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_12.asm', '7091', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7095', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7099', 'cwde'),
    ('seg_0AB9_12.asm', '709A', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '709C', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '709E', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '70A1', 'cwde'),
    ('seg_0AB9_12.asm', '70A2', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '70A6', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_12.asm', '70AA', 'add di, ax'),
    ('seg_0AB9_12.asm', '70AC', 'add di, dx'),
    ('seg_0AB9_12.asm', '70AE', 'mov al, byte ptr es:[di + 0x90e]'),
    ('seg_0AB9_12.asm', '70B3', 'mov ah, 1'),
    ('seg_0AB9_12.asm', '70B5', 'mov dx, 0x20'),
    ('seg_0AB9_12.asm', '70B8', 'call far 26C9:0E1F'),
    ('seg_0AB9_12.asm', '70BD', 'mov di, dx'),
    ('seg_0AB9_12.asm', '70BF', 'test byte ptr [di + 0xd36], al'),
    ('seg_0AB9_12.asm', '70C3', 'je 0x70c9'),
    ('seg_0AB9_12.asm', '70C5', 'mov al, 0'),
    ('seg_0AB9_12.asm', '70C7', 'jmp 0x70cb'),
    ('seg_0AB9_12.asm', '70C9', 'mov al, 1'),
    ('seg_0AB9_12.asm', '70CB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_12.asm', '70CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '70D1', 'leave'),
    ('seg_0AB9_12.asm', '70D2', 'ret 2'),
    ('seg_0AB9_12.asm', '70D5', 'enter 2, 0'),
    ('seg_0AB9_12.asm', '70D9', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_12.asm', '70DE', 'je 0x7116'),
    ('seg_0AB9_12.asm', '70E0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '70E3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '70E7', 'push es'),
    ('seg_0AB9_12.asm', '70E8', 'push di'),
    ('seg_0AB9_12.asm', '70E9', 'push cs'),
    ('seg_0AB9_12.asm', '70EA', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '70ED', 'cwde'),
    ('seg_0AB9_12.asm', '70EE', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '70F0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '70F3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '70F7', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '70FB', 'cwde'),
    ('seg_0AB9_12.asm', '70FC', 'mul dx'),
    ('seg_0AB9_12.asm', '70FE', 'push ax'),
    ('seg_0AB9_12.asm', '70FF', 'push es'),
    ('seg_0AB9_12.asm', '7100', 'push di'),
    ('seg_0AB9_12.asm', '7101', 'push cs'),
    ('seg_0AB9_12.asm', '7102', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '7105', 'cwde'),
    ('seg_0AB9_12.asm', '7106', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '7108', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '710B', 'cwde'),
    ('seg_0AB9_12.asm', '710C', 'mul dx'),
    ('seg_0AB9_12.asm', '710E', 'pop dx'),
    ('seg_0AB9_12.asm', '710F', 'cmp ax, dx'),
    ('seg_0AB9_12.asm', '7111', 'jle 0x7116'),
    ('seg_0AB9_12.asm', '7113', 'jmp 0x71de'),
    ('seg_0AB9_12.asm', '7116', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7119', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '711D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7121', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '7125', 'jne 0x712a'),
    ('seg_0AB9_12.asm', '7127', 'jmp 0x71de'),
    ('seg_0AB9_12.asm', '712A', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '712E', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_12.asm', '7132', 'jne 0x7137'),
    ('seg_0AB9_12.asm', '7134', 'jmp 0x71de'),
    ('seg_0AB9_12.asm', '7137', 'push es'),
    ('seg_0AB9_12.asm', '7138', 'push di'),
    ('seg_0AB9_12.asm', '7139', 'push cs'),
    ('seg_0AB9_12.asm', '713A', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '713D', 'or al, al'),
    ('seg_0AB9_12.asm', '713F', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7141', 'jle 0x7144'),
    ('seg_0AB9_12.asm', '7143', 'inc ax'),
    ('seg_0AB9_12.asm', '7144', 'mov dl, al'),
    ('seg_0AB9_12.asm', '7146', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7149', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '714D', 'cmp byte ptr es:[di + 9], 0'),
    ('seg_0AB9_12.asm', '7152', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7154', 'jle 0x7157'),
    ('seg_0AB9_12.asm', '7156', 'inc ax'),
    ('seg_0AB9_12.asm', '7157', 'cmp al, dl'),
    ('seg_0AB9_12.asm', '7159', 'je 0x715e'),
    ('seg_0AB9_12.asm', '715B', 'jmp 0x71de'),
    ('seg_0AB9_12.asm', '715E', 'push es'),
    ('seg_0AB9_12.asm', '715F', 'push di'),
    ('seg_0AB9_12.asm', '7160', 'push cs'),
    ('seg_0AB9_12.asm', '7161', 'call 0x1cbb'),
    ('seg_0AB9_12.asm', '7164', 'or al, al'),
    ('seg_0AB9_12.asm', '7166', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7168', 'jne 0x716b'),
    ('seg_0AB9_12.asm', '716A', 'inc ax'),
    ('seg_0AB9_12.asm', '716B', 'cwde'),
    ('seg_0AB9_12.asm', '716C', 'imul di, ax, 7'),
    ('seg_0AB9_12.asm', '716F', 'mov al, byte ptr [di - 0x30d1]'),
    ('seg_0AB9_12.asm', '7173', 'cwde'),
    ('seg_0AB9_12.asm', '7174', 'cdq'),
    ('seg_0AB9_12.asm', '7175', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '7177', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '7179', 'mov cx, ax'),
    ('seg_0AB9_12.asm', '717B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '717E', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7182', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_12.asm', '7186', 'cwde'),
    ('seg_0AB9_12.asm', '7187', 'cdq'),
    ('seg_0AB9_12.asm', '7188', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '718A', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '718C', 'cmp ax, cx'),
    ('seg_0AB9_12.asm', '718E', 'jl 0x71de'),
    ('seg_0AB9_12.asm', '7190', 'mov al, byte ptr es:[di + 0x13]'),
    ('seg_0AB9_12.asm', '7194', 'cmp al, 5'),
    ('seg_0AB9_12.asm', '7196', 'je 0x71a4'),
    ('seg_0AB9_12.asm', '7198', 'cmp al, 7'),
    ('seg_0AB9_12.asm', '719A', 'jb 0x71de'),
    ('seg_0AB9_12.asm', '719C', 'cmp al, 8'),
    ('seg_0AB9_12.asm', '719E', 'jbe 0x71a4'),
    ('seg_0AB9_12.asm', '71A0', 'cmp al, 0xb'),
    ('seg_0AB9_12.asm', '71A2', 'jne 0x71de'),
    ('seg_0AB9_12.asm', '71A4', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '71A7', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '71AB', 'push es'),
    ('seg_0AB9_12.asm', '71AC', 'push di'),
    ('seg_0AB9_12.asm', '71AD', 'push cs'),
    ('seg_0AB9_12.asm', '71AE', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '71B1', 'cwde'),
    ('seg_0AB9_12.asm', '71B2', 'push ax'),
    ('seg_0AB9_12.asm', '71B3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '71B6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '71BA', 'push es'),
    ('seg_0AB9_12.asm', '71BB', 'push di'),
    ('seg_0AB9_12.asm', '71BC', 'push cs'),
    ('seg_0AB9_12.asm', '71BD', 'call 0x1cbb'),
    ('seg_0AB9_12.asm', '71C0', 'or al, al'),
    ('seg_0AB9_12.asm', '71C2', 'mov al, 0'),
    ('seg_0AB9_12.asm', '71C4', 'jne 0x71c7'),
    ('seg_0AB9_12.asm', '71C6', 'inc ax'),
    ('seg_0AB9_12.asm', '71C7', 'cwde'),
    ('seg_0AB9_12.asm', '71C8', 'imul di, ax, 7'),
    ('seg_0AB9_12.asm', '71CB', 'mov al, byte ptr [di - 0x30d1]'),
    ('seg_0AB9_12.asm', '71CF', 'cwde'),
    ('seg_0AB9_12.asm', '71D0', 'pop dx'),
    ('seg_0AB9_12.asm', '71D1', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '71D3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '71D6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '71DA', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_12.asm', '71DE', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '71E1', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '71E5', 'mov ax, word ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '71E9', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_12.asm', '71EC', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '71EF', 'sub byte ptr [bp - 2], al'),
    ('seg_0AB9_12.asm', '71F2', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '71F6', 'sub byte ptr [bp - 1], al'),
    ('seg_0AB9_12.asm', '71F9', 'push es'),
    ('seg_0AB9_12.asm', '71FA', 'push di'),
    ('seg_0AB9_12.asm', '71FB', 'push cs'),
    ('seg_0AB9_12.asm', '71FC', 'call 0x1f99'),
    ('seg_0AB9_12.asm', '71FF', 'or al, al'),
    ('seg_0AB9_12.asm', '7201', 'je 0x7212'),
    ('seg_0AB9_12.asm', '7203', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7206', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '720A', 'mov byte ptr es:[di + 0x10], 5'),
    ('seg_0AB9_12.asm', '720F', 'jmp 0x729b'),
    ('seg_0AB9_12.asm', '7212', 'call far 24BC:0D3F'),
    ('seg_0AB9_12.asm', '7217', 'or al, al'),
    ('seg_0AB9_12.asm', '7219', 'je 0x725c'),
    ('seg_0AB9_12.asm', '721B', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_12.asm', '721E', 'cwde'),
    ('seg_0AB9_12.asm', '721F', 'cdq'),
    ('seg_0AB9_12.asm', '7220', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '7222', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '7224', 'or ax, ax'),
    ('seg_0AB9_12.asm', '7226', 'jle 0x7241'),
    ('seg_0AB9_12.asm', '7228', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_12.asm', '722C', 'mov al, 0'),
    ('seg_0AB9_12.asm', '722E', 'jle 0x7231'),
    ('seg_0AB9_12.asm', '7230', 'inc ax'),
    ('seg_0AB9_12.asm', '7231', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '7233', 'inc ax'),
    ('seg_0AB9_12.asm', '7234', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7237', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '723B', 'mov byte ptr es:[di + 0x10], al'),
    ('seg_0AB9_12.asm', '723F', 'jmp 0x725a'),
    ('seg_0AB9_12.asm', '7241', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_12.asm', '7245', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7247', 'jle 0x724a'),
    ('seg_0AB9_12.asm', '7249', 'inc ax'),
    ('seg_0AB9_12.asm', '724A', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '724C', 'add ax, 3'),
    ('seg_0AB9_12.asm', '724F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7252', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7256', 'mov byte ptr es:[di + 0x10], al'),
    ('seg_0AB9_12.asm', '725A', 'jmp 0x729b'),
    ('seg_0AB9_12.asm', '725C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '725F', 'cwde'),
    ('seg_0AB9_12.asm', '7260', 'cdq'),
    ('seg_0AB9_12.asm', '7261', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '7263', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '7265', 'or ax, ax'),
    ('seg_0AB9_12.asm', '7267', 'jle 0x7284'),
    ('seg_0AB9_12.asm', '7269', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_12.asm', '726D', 'mov al, 0'),
    ('seg_0AB9_12.asm', '726F', 'jle 0x7272'),
    ('seg_0AB9_12.asm', '7271', 'inc ax'),
    ('seg_0AB9_12.asm', '7272', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '7274', 'add ax, 3'),
    ('seg_0AB9_12.asm', '7277', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '727A', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '727E', 'mov byte ptr es:[di + 0x10], al'),
    ('seg_0AB9_12.asm', '7282', 'jmp 0x729b'),
    ('seg_0AB9_12.asm', '7284', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_12.asm', '7288', 'mov al, 0'),
    ('seg_0AB9_12.asm', '728A', 'jle 0x728d'),
    ('seg_0AB9_12.asm', '728C', 'inc ax'),
    ('seg_0AB9_12.asm', '728D', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '728F', 'inc ax'),
    ('seg_0AB9_12.asm', '7290', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '7293', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '7297', 'mov byte ptr es:[di + 0x10], al'),
    ('seg_0AB9_12.asm', '729B', 'push bp'),
    ('seg_0AB9_12.asm', '729C', 'call 0x6f98'),
    ('seg_0AB9_12.asm', '729F', 'or al, al'),
    ('seg_0AB9_12.asm', '72A1', 'jne 0x72b7'),
    ('seg_0AB9_12.asm', '72A3', 'push 5'),
    ('seg_0AB9_12.asm', '72A5', 'call far 232A:076D'),
    ('seg_0AB9_12.asm', '72AA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_12.asm', '72AD', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_12.asm', '72B1', 'mov byte ptr es:[di + 0x10], al'),
    ('seg_0AB9_12.asm', '72B5', 'jmp 0x729b'),
    ('seg_0AB9_12.asm', '72B7', 'leave'),
    ('seg_0AB9_12.asm', '72B8', 'ret 2'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0D36, 0x0D56)]      # DIRECTION, SLOT, BLOCKED
TABLES_SHA = 'fc92b52418f0f68b8d06a2ad16c49a3e092ab25d6f384e022dc02f6c0e8605a5'
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]
NAMES = list(ORACLE.ENTRIES)
ACT = MODEL.ACTORS
FL = ORACLE.FRAME_LOW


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


def tables():
    return b''.join(ORACLE.T256.data_bytes(lo, hi) for lo, hi in TABLE_RANGES)


def table_problems(raw=None, model=MODEL):
    """The data tables the routines index against the model's constants."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the tables at DS:A338, 0D56 and 0D36 changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.BLOCKED):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
MAP_SIZE = ORACLE.MAP_SIZE


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w0e=300` a word at +0xE (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def line(ds, side, **fields):
    """The line record `DS:CF2E + 7 side`."""
    return put(ds, MODEL.LINE_RECORDS + MODEL.LINE_STRIDE * side, **fields)


def world(actor_index=3, turn=0, turn_word=0, y=0, **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads, the byte `CF47`; other bytes by their hex offset (`D0B8=1`, the key is the whole address)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    ds[0xCF47] = y & 0xFF
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    """A record of 32 bytes (`b0`, `b1`, `b7`, `w0e` ...)."""
    return bytes(put(bytearray(32), 0, **fields))


def role_rows(**roles):
    """The 8-byte rows with the role (byte +6) of each given row."""
    rows = bytearray(ORACLE.ROWS_SIZE)
    for k, v in roles.items():
        rows[8 * int(k[1:]) + 6] = v
    return bytes(rows)


def cells(**at):
    """A map of 64 KiB with the cells given as `r<row>c<col>=(tile byte, kind byte)`, rows and columns signed (`m` for a minus: `rm1c2`)."""
    raw = bytearray(MAP_SIZE)
    for key, (tile, kind) in at.items():
        row, col = key[1:].split('c')
        row, col = int(row.replace('m', '-')), int(col.replace('m', '-'))
        spot = (row * 0xA0 + col * 2 + 0x90E) & 0xFFFF
        raw[spot], raw[spot + 1] = tile, kind
    return bytes(raw)


def random_map(rng):
    pool = [0, 1, 2, 3, 5, 6, 7, 8, 0x10, 0x40, 0x80, 0xFF, 0xCF, 0xEA, 0xEF, 0xFE]
    return bytes(rng.choices(pool, k=MAP_SIZE))


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x14, 0x1A, 0x22, 0x24, 0x7F, 0x80, 0xE6, 0xF8, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD400):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xA52A] = rng.choice([0, 1, 2, 3])
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF47] = rng.choice([0, 1, 5, 0x0A, 0x14, 0xF0, 0xE6, 0xFB])
    ds[0xCF53] = rng.choice([0, 1])
    ds[0xD0B8] = rng.choice([0, 1, 1])
    ds[0xD0A0] = rng.choice([0, 0, 3, 22, 255])
    ds[0xD0A1] = rng.choice([0, 0, 2, 5, 14])
    ds[0xD0BC] = rng.choice([0, 1, 1])
    ds[0xD074] = rng.choice([0, 0, 1])
    ds[0xCF2F], ds[0xCF36] = rng.choice([0, 5, 0x22]), rng.choice([0, 5, 0x22])
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]), w0e=rng.randrange(16))
        if rng.random() < 0.6:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0xE7, 0xE6, 0, 1, 0xFF, 0x10, 0x05, 0xF0]), b0=rng.choice([0, 1, 5, 0xFB, 0x11]))
    cellbytes = [0, 1, 2, 3, 5, 6, 7, 8, 9, 0xF8, 0xF7, 0xFB, 0xFE, 0xFF]
    for side in range(2):                                                                 # the line records and the entity record of `09A3`: cells within the maps
        put(ds, MODEL.LINE_RECORDS + 7 * side, b0=rng.choice(cellbytes), b1=rng.choice(cellbytes), b2=rng.choice(cellbytes), b3=rng.choice(cellbytes), w4=rng.choice([0xEAE, 0xF07, 0xCFE, rng.randrange(65536)]))
    put(ds, 0xCF56, b0=rng.choice(cellbytes), b1=rng.choice(cellbytes), b2=rng.choice(cellbytes), b3=rng.choice(cellbytes), w4=rng.choice([0xEAE, 0xF07, 0xCFE, rng.randrange(65536)]))
    ds[0xCF5A:0xCF5C] = rng.choice([0xEAE, 0xF07, 0xCFE, rng.randrange(65536)]).to_bytes(2, 'little')
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 2, 3, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    record[0x10] = rng.choice([0, 1, 2, 3, 4, 5, 5, rng.randrange(256)])
    record[0x13] = rng.choice([5, 6, 7, 8, 9, 0xA, 0xB, 0xC, 0xD, 0, rng.randrange(256)])
    for k in (0, 1, 2, 3):
        record[k] = rng.choice([0, 1, 2, 7, 8, 9, 0x24, 0x25, 0x26, 0xF8, 0xF7, 0xDB, 0xDA, 0xFF, 0xFE])
    record[8:10] = rng.choice([bytes(record[0:2]), bytes(record[2:4]), bytes([rng.choice(cellbytes), rng.choice(cellbytes)])])
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 0, 1, 2, 3, 5, 7, 0xB, rng.randrange(14)])
    map_a = random_map(rng) if name in ('6F98', '70D5', '760C') else bytes(MAP_SIZE)
    map_b = random_map(rng) if name == '760C' else bytes(MAP_SIZE)
    script = {'0D3F': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(4)], '0D01': [rng.choice([0, 1, 2, 3, 4]) for _ in range(rng.randrange(6))] + [5] * 40, '1E14': []}
    args = [rng.choice([0, 1]), rng.choice([0, 0x1234])] if name == '759A' else []
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), bytes(rows), map_a, map_b, script


HELPERS = []


def machine(name, args, rec_, ds, rows, map_a, map_b, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, b'', b'', script, map_a, map_b)


def compare(name, args, rec_, ds, rows, map_a, map_b, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the two maps, the stack."""
    want = machine(name, args, rec_, ds, rows, map_a, map_b, script)
    try:
        value, calls, r2, d2, a2, b2 = model.rule(name, args, rec_, ds, rows, map_a, map_b, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['ax'] & 0xFF if name in ('6D83', '6F98') else None
    if got != value or want['calls'] != calls or want['rec'] != r2 or want['ds'] != d2 or want['map_a'] != a2 or want['map_b'] != b2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; record {want["rec"] == r2} data segment differs at {changed} '
                f'maps {want["map_a"] == a2} {want["map_b"] == b2} stack {want["balanced"]}')
    return None


def default_cases():
    """The random, named and boundary calls, one at a time: each holds copies of the data segment and the maps, and all of them at once are about 3 GB (F554)."""
    for seed, count in FUZZ:
        rng = random.Random(seed)
        for _ in range(count):
            yield random_case(rng)
    yield from (named[1:] for named in NAMED)
    yield from iter_boundary_cases()


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = default_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NAMED = []          # (claim, routine, args, record, data segment, rows, map a, map b, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, map_a=None, map_b=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, role_rows() if rows is None else rows,
                  bytes(MAP_SIZE) if map_a is None else map_a, bytes(MAP_SIZE) if map_b is None else map_b, script or {}))


STOP = {'0D01': [5] * 20, '0D3F': [0, 0]}
named('6D83: nothing chosen: 0', '6D83', ds=world(3, D0A1=0))
named('6D83: the chosen mate on the actor\'s side: 0 and he stays chosen', '6D83', ds=actor(world(3, D0A1=4), 4, b7=4))
named('6D83: the chosen mate on the other side: 1E14(0x42), D0A1 := 0, 1', '6D83', ds=actor(world(3, D0A1=14), 14, b7=14))
named('6F6E: resets the globals and takes the scene index', '6F6E', record=rec(b7=7), ds=world(3, CF53=1, CF54=1, D0A0=9, D0BB=4, CF51=7, CF52=1))
named('759A: the line record of the side 1: the direction times 8, +1 := 0, the old word := the new', '759A', [1, 0], ds=actor(world(3), 1, b7=1))
named('759A: the side 0 and a turned direction', '759A', [0, 0], ds=actor(world(3, turn_word=9), 12, b7=12))
named('75E5: both lines, then the words CF3C, CF3E and CF43 are 1', '75E5', ds=actor(actor(world(3), 1, b7=1), 12, b7=12))
named('760C: the lines take the position of the furthest player times the direction, the tile moves on the map', '760C', ds=actor(actor(world(3, D0BC=1, y=5), 12, b1=9, b7=12), 3, b1=4, b7=3), map_a=cells(), map_b=cells())
named('6F98: the code 5 ends the walk at once (1)', '6F98', record=rec(b0=3, b1=3, b2=3, b3=3, b10=5, b7=2))
named('6F98: a step out of the grid is refused (0)', '6F98', record=rec(b2=8, b3=2, b10=2, b7=2), ds=world(3, D0B8=1))
named('6F98: D0B8 clear: accepted', '6F98', record=rec(b2=1, b3=1, b10=2, b7=2), ds=world(3, D0B8=0))
named('6F98: a free cell (kind 5) is accepted', '6F98', record=rec(b2=1, b3=1, b10=2, b7=2, w0e=0), ds=world(3, D0B8=1), rows=role_rows(r0=5), map_a=cells(r2c1=(0x10, 5)))
named('6F98: a blocked tile is refused', '6F98', record=rec(b2=1, b3=1, b10=2, b7=2, w0e=0), ds=world(3, D0B8=1), rows=role_rows(r0=5), map_a=cells(r2c1=(0x01, 1)))
named('6F98: a clear tile is accepted', '6F98', record=rec(b2=1, b3=1, b10=2, b7=2, w0e=0), ds=world(3, D0B8=1), rows=role_rows(r0=5), map_a=cells(r2c1=(0x00, 1)))
named('70D5: the record already on its target: the code 5, accepted at once', '70D5', record=rec(b7=2, b0=3, b1=3, b2=3, b3=3, b8=3, b9=3), script=STOP)
named('70D5: a target in x: the direction code from the sign of dx, redrawn until 6F98 accepts', '70D5', record=rec(b7=2, b0=3, b1=3, b2=3, b3=3, b8=9, b9=3), ds=world(3, D0B8=1), rows=role_rows(r0=5),
      map_a=cells(r3c3=(0x01, 1), r4c3=(0x00, 1)), script={'0D3F': [1], '0D01': [3, 5, 5]})
named('70D5: the other draw takes the y direction first', '70D5', record=rec(b7=2, b0=3, b1=3, b2=3, b3=3, b8=9, b9=9), script={'0D3F': [0], '0D01': [5, 5]})


def scenario_case(rng, name):
    """A structured call: the record's cells near the bounds, the maps' tiles and kinds, the draws."""
    return random_case(rng, name)


def iter_boundary_cases():
    """The thresholds: the grid bounds, the tile bits, the direction codes and the line each side."""
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(1500):
            yield scenario_case(rng, name)
    for start in (0, 1):                                                                         # 760C: a line whose byte +1 ends 0 (no slot ahead) or has either sign, against the sign of CF47
        for spot_y in (0, 1, 0xFF):
            for slot_b1 in (0, 1, 0xFF, 5):
                for turn_word in (0, 9):
                    ds = world(3, y=spot_y, turn_word=turn_word, D0BC=start, D074=0)
                    for j in range(0, 25):
                        actor(ds, j, b7=j, b1=slot_b1)
                    yield '760C', [], rec(), ds, role_rows(), cells(), cells(), {}
    bits = [0x00, 0x01, 0x02, 0x06, 0x03, 0x10, 0xFF, 0x07, 0x08]
    for code in (0, 1, 2, 3, 4, 5):                                                              # 6F98: the step, the bounds (|row| 8, |col| 37) and the tile bits
        for b2, b3 in ((8, 0), (7, 0), (9, 0), (0xF8, 0), (0xF7, 0), (0, 0x25), (0, 0x24), (0, 0x26), (0, 0xDB), (0, 0xDA), (1, 1)):
            for wide in (0, 1):
                for tile in bits:
                    for kind in (1, 5):
                        for role in (0, 5):
                            record = rec(b2=b2, b3=b3, b10=code, b7=2, w0e=0)
                            new_row = (b2 + (-1 if code == 1 else 1 if code == 2 else 0)) & 0xFF
                            new_col = (b3 + (-1 if code == 3 else 1 if code == 4 else 0)) & 0xFF
                            srow = new_row - 256 if new_row > 127 else new_row
                            scol = new_col - 256 if new_col > 127 else new_col
                            ds = world(3, D0B8=wide)
                            yield ('6F98', [], record, ds, role_rows(r0=role), cells(**{f"r{str(srow).replace('-', 'm')}c{str(scol).replace('-', 'm')}": (tile, kind)}), bytes(MAP_SIZE), {})


def boundary_cases():
    return list(iter_boundary_cases())


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, map_a, map_b, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, map_a, map_b, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, map_a, map_b, script in NAMED:
        want = machine(routine, args, record, ds, rows, map_a, map_b, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & 0xFF if routine in ('6D83', '6F98') else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'map_a_changed': changed(map_a, want['map_a']),
                    'map_b_changed': changed(map_b, want['map_b']), 'balanced': want['balanced']})
    return {'task': 'T283', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:6D83, 6F6E, 759A, 75E5, 760C, 6F98 and 70D5 run as machine code from the listing bytes', 'cases': out}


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
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T283 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
