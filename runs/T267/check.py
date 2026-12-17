#!/usr/bin/env python3
"""T267: ten decision and set-up helpers of the match engine (`0AB9:1A38`, `1BD6`, `1CEC`, `2DB4`, `3098`, `32DA`, `3399`, `3B21`, `3B5A`, `3D37`): the listing they are run from, the tables they read, the rule
the finding states (`model.py`) and the routines' machine code.

    python3 runs/T267/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the ten), the tables, the rule against the machine code on the
                                             named calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the value, the calls to the stubs, the records, the data segment)
    python3 runs/T267/check.py --record      write helpers-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't267_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'helpers-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1A38'): ('seg_0AB9_03.asm', '5b0e7afbfbd915992313ff16006ccfa24affc4dff776a34769f5705697523b7c', 10),
    ('0AB9', '1BD6'): ('seg_0AB9_03.asm', '258acf28b2014670ea34f6ea62bc5505ee7d1263ce42fd0ac52558d85ef2ccc0', 39),
    ('0AB9', '1CEC'): ('seg_0AB9_03.asm', '561698f09f828ae52e5594ab72603066d293f101b2914f256866c64c922aafba', 39),
    ('0AB9', '2DB4'): ('seg_0AB9_05.asm', 'e107cab8c97c9ebace2120b73ac8aaa5d1c097c7cbc52573ab3f9ea5bb2fcfc7', 68),
    ('0AB9', '3098'): ('seg_0AB9_05.asm', '3ab85fab2fc92429698120e83ad81e553db974cc9b0a82830be0104bbab9fcb4', 55),
    ('0AB9', '32DA'): ('seg_0AB9_06.asm', '4fc8450089038e1ed74096da961ef1fdce6711dac43c3668f8f7a6bb3dd8580a', 75),
    ('0AB9', '3399'): ('seg_0AB9_06.asm', 'f4c236021404d9bf589c332c40973252f45f8cec5c8b8bec018cf4c0dc266111', 54),
    ('0AB9', '3B21'): ('seg_0AB9_06.asm', '2e407966f317acaf44c60100710bd5cadec4884a620cd4787b5f1ebab07ccfa2', 22),
    ('0AB9', '3B5A'): ('seg_0AB9_06.asm', '61d38e41553c2001bfdd4f08ca6a511b8237e27d4023131d9e553036dbc1bb40', 50),
    ('0AB9', '3D37'): ('seg_0AB9_07.asm', 'a6b9139cedc0e70a9a0385914318171cec67ee3b9c8b6e64416e0c9a8295e14c', 23),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '19A0'): ('seg_0AB9_03.asm', 'e07a432638521ffcdcbdd9ba0dbfe854157f5d881bccb148485cf2bd7eea6576', 16),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '1F5E'): ('seg_0AB9_03.asm', 'fea060affc951bf8fb8c3d4621b4d77617e7aafe3217cda8e8772267d8687890', 29),
    ('0AB9', '2129'): ('seg_0AB9_04.asm', '5ae60f3d887fad65ce2b5ffb221956bd5731619f51690ae65a8dc5109824c9a1', 28),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the ten routines
    ('seg_0AB9_03.asm', '1A38', 'push bp'),
    ('seg_0AB9_03.asm', '1A39', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1A3B', 'mov di, 0xcf56'),
    ('seg_0AB9_03.asm', '1A3E', 'push ds'),
    ('seg_0AB9_03.asm', '1A3F', 'push di'),
    ('seg_0AB9_03.asm', '1A40', 'call far 1998:093F'),
    ('seg_0AB9_03.asm', '1A45', 'mov byte ptr [0xd0bc], 0'),
    ('seg_0AB9_03.asm', '1A4A', 'leave'),
    ('seg_0AB9_03.asm', '1A4B', 'ret'),
    ('seg_0AB9_03.asm', '1BD6', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1BDA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1BDD', 'push es'),
    ('seg_0AB9_03.asm', '1BDE', 'push di'),
    ('seg_0AB9_03.asm', '1BDF', 'push cs'),
    ('seg_0AB9_03.asm', '1BE0', 'call 0x1cbb'),
    ('seg_0AB9_03.asm', '1BE3', 'cwde'),
    ('seg_0AB9_03.asm', '1BE4', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1BE6', 'shl di, 1'),
    ('seg_0AB9_03.asm', '1BE8', 'push word ptr [di - 0x2ed6]'),
    ('seg_0AB9_03.asm', '1BEC', 'call far 232A:076D'),
    ('seg_0AB9_03.asm', '1BF1', 'cdq'),
    ('seg_0AB9_03.asm', '1BF2', 'push dx'),
    ('seg_0AB9_03.asm', '1BF3', 'push ax'),
    ('seg_0AB9_03.asm', '1BF4', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1BF7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1BFA', 'push es'),
    ('seg_0AB9_03.asm', '1BFB', 'push di'),
    ('seg_0AB9_03.asm', '1BFC', 'push cs'),
    ('seg_0AB9_03.asm', '1BFD', 'call 0x1ae2'),
    ('seg_0AB9_03.asm', '1C00', 'xor dx, dx'),
    ('seg_0AB9_03.asm', '1C02', 'pop cx'),
    ('seg_0AB9_03.asm', '1C03', 'pop bx'),
    ('seg_0AB9_03.asm', '1C04', 'cmp dx, bx'),
    ('seg_0AB9_03.asm', '1C06', 'jg 0x1c12'),
    ('seg_0AB9_03.asm', '1C08', 'jl 0x1c0e'),
    ('seg_0AB9_03.asm', '1C0A', 'cmp ax, cx'),
    ('seg_0AB9_03.asm', '1C0C', 'ja 0x1c12'),
    ('seg_0AB9_03.asm', '1C0E', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1C10', 'jmp 0x1c14'),
    ('seg_0AB9_03.asm', '1C12', 'mov al, 1'),
    ('seg_0AB9_03.asm', '1C14', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1C17', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1C1A', 'leave'),
    ('seg_0AB9_03.asm', '1C1B', 'retf 6'),
    ('seg_0AB9_03.asm', '1CEC', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1CF0', 'call 0x1cd6'),
    ('seg_0AB9_03.asm', '1CF3', 'or al, al'),
    ('seg_0AB9_03.asm', '1CF5', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1CF7', 'jne 0x1cfa'),
    ('seg_0AB9_03.asm', '1CF9', 'inc ax'),
    ('seg_0AB9_03.asm', '1CFA', 'cwde'),
    ('seg_0AB9_03.asm', '1CFB', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1CFD', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1D01', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D03', 'inc ax'),
    ('seg_0AB9_03.asm', '1D04', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1D07', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_03.asm', '1D0B', 'cwde'),
    ('seg_0AB9_03.asm', '1D0C', 'cdq'),
    ('seg_0AB9_03.asm', '1D0D', 'xor ax, dx'),
    ('seg_0AB9_03.asm', '1D0F', 'sub ax, dx'),
    ('seg_0AB9_03.asm', '1D11', 'mov cx, ax'),
    ('seg_0AB9_03.asm', '1D13', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1D16', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D18', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1D1B', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_03.asm', '1D1F', 'cwde'),
    ('seg_0AB9_03.asm', '1D20', 'cdq'),
    ('seg_0AB9_03.asm', '1D21', 'xor ax, dx'),
    ('seg_0AB9_03.asm', '1D23', 'sub ax, dx'),
    ('seg_0AB9_03.asm', '1D25', 'cmp ax, cx'),
    ('seg_0AB9_03.asm', '1D27', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1D29', 'jl 0x1d2c'),
    ('seg_0AB9_03.asm', '1D2B', 'inc ax'),
    ('seg_0AB9_03.asm', '1D2C', 'mov byte ptr [0xd1c9], al'),
    ('seg_0AB9_03.asm', '1D2F', 'mov al, byte ptr [0xd1c9]'),
    ('seg_0AB9_03.asm', '1D32', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1D35', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1D38', 'leave'),
    ('seg_0AB9_03.asm', '1D39', 'ret'),
    ('seg_0AB9_05.asm', '2DB4', 'enter 8, 0'),
    ('seg_0AB9_05.asm', '2DB8', 'call 0x1cd6'),
    ('seg_0AB9_05.asm', '2DBB', 'cwde'),
    ('seg_0AB9_05.asm', '2DBC', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2DBE', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '2DC2', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2DC4', 'add ax, 0xb'),
    ('seg_0AB9_05.asm', '2DC7', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_05.asm', '2DCA', 'call 0x1cd6'),
    ('seg_0AB9_05.asm', '2DCD', 'cwde'),
    ('seg_0AB9_05.asm', '2DCE', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2DD0', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '2DD4', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2DD6', 'inc ax'),
    ('seg_0AB9_05.asm', '2DD7', 'inc ax'),
    ('seg_0AB9_05.asm', '2DD8', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '2DDB', 'ja 0x2e4f'),
    ('seg_0AB9_05.asm', '2DDD', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2DE0', 'jmp 0x2de5'),
    ('seg_0AB9_05.asm', '2DE2', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2DE5', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_05.asm', '2DE9', 'add di, 0xccef'),
    ('seg_0AB9_05.asm', '2DED', 'push ds'),
    ('seg_0AB9_05.asm', '2DEE', 'pop es'),
    ('seg_0AB9_05.asm', '2DEF', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_05.asm', '2DF2', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_05.asm', '2DF5', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2DF9', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2DFB', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0AB9_05.asm', '2DFE', 'je 0x2e47'),
    ('seg_0AB9_05.asm', '2E00', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_05.asm', '2E04', 'call far 1B55:4F89'),
    ('seg_0AB9_05.asm', '2E09', 'or al, al'),
    ('seg_0AB9_05.asm', '2E0B', 'jne 0x2e47'),
    ('seg_0AB9_05.asm', '2E0D', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_05.asm', '2E10', 'push word ptr es:[di]'),
    ('seg_0AB9_05.asm', '2E13', 'push es'),
    ('seg_0AB9_05.asm', '2E14', 'push di'),
    ('seg_0AB9_05.asm', '2E15', 'push cs'),
    ('seg_0AB9_05.asm', '2E16', 'call 0x2129'),
    ('seg_0AB9_05.asm', '2E19', 'or al, al'),
    ('seg_0AB9_05.asm', '2E1B', 'je 0x2e47'),
    ('seg_0AB9_05.asm', '2E1D', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_05.asm', '2E20', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_05.asm', '2E23', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2E26', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_05.asm', '2E29', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_05.asm', '2E2C', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_05.asm', '2E30', 'shl ax, 3'),
    ('seg_0AB9_05.asm', '2E33', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_05.asm', '2E37', 'add di, ax'),
    ('seg_0AB9_05.asm', '2E39', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_05.asm', '2E3D', 'cmp al, 2'),
    ('seg_0AB9_05.asm', '2E3F', 'je 0x2e45'),
    ('seg_0AB9_05.asm', '2E41', 'cmp al, 0xc'),
    ('seg_0AB9_05.asm', '2E43', 'jne 0x2e47'),
    ('seg_0AB9_05.asm', '2E45', 'jmp 0x2e4f'),
    ('seg_0AB9_05.asm', '2E47', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2E4A', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '2E4D', 'jne 0x2de2'),
    ('seg_0AB9_05.asm', '2E4F', 'leave'),
    ('seg_0AB9_05.asm', '2E50', 'ret 6'),
    ('seg_0AB9_05.asm', '3098', 'enter 6, 0'),
    ('seg_0AB9_05.asm', '309C', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_05.asm', '309F', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '30A1', 'imul di, ax, 0x19'),
    ('seg_0AB9_05.asm', '30A4', 'add di, 0xccef'),
    ('seg_0AB9_05.asm', '30A8', 'push ds'),
    ('seg_0AB9_05.asm', '30A9', 'pop es'),
    ('seg_0AB9_05.asm', '30AA', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_05.asm', '30AD', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_05.asm', '30B0', 'push es'),
    ('seg_0AB9_05.asm', '30B1', 'push di'),
    ('seg_0AB9_05.asm', '30B2', 'push cs'),
    ('seg_0AB9_05.asm', '30B3', 'call 0x1f33'),
    ('seg_0AB9_05.asm', '30B6', 'or al, al'),
    ('seg_0AB9_05.asm', '30B8', 'jne 0x30f4'),
    ('seg_0AB9_05.asm', '30BA', 'call 0x1cd6'),
    ('seg_0AB9_05.asm', '30BD', 'or al, al'),
    ('seg_0AB9_05.asm', '30BF', 'mov al, 0'),
    ('seg_0AB9_05.asm', '30C1', 'jne 0x30c4'),
    ('seg_0AB9_05.asm', '30C3', 'inc ax'),
    ('seg_0AB9_05.asm', '30C4', 'cwde'),
    ('seg_0AB9_05.asm', '30C5', 'imul di, ax, 7'),
    ('seg_0AB9_05.asm', '30C8', 'mov al, byte ptr [di - 0x30d1]'),
    ('seg_0AB9_05.asm', '30CC', 'cwde'),
    ('seg_0AB9_05.asm', '30CD', 'cdq'),
    ('seg_0AB9_05.asm', '30CE', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '30D0', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '30D2', 'mov cx, ax'),
    ('seg_0AB9_05.asm', '30D4', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_05.asm', '30D7', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_05.asm', '30DB', 'cwde'),
    ('seg_0AB9_05.asm', '30DC', 'cdq'),
    ('seg_0AB9_05.asm', '30DD', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '30DF', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '30E1', 'cmp ax, cx'),
    ('seg_0AB9_05.asm', '30E3', 'jle 0x30f4'),
    ('seg_0AB9_05.asm', '30E5', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_05.asm', '30E9', 'cwde'),
    ('seg_0AB9_05.asm', '30EA', 'cdq'),
    ('seg_0AB9_05.asm', '30EB', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '30ED', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '30EF', 'cmp ax, 0x23'),
    ('seg_0AB9_05.asm', '30F2', 'jl 0x30f8'),
    ('seg_0AB9_05.asm', '30F4', 'mov al, 0'),
    ('seg_0AB9_05.asm', '30F6', 'jmp 0x30fa'),
    ('seg_0AB9_05.asm', '30F8', 'mov al, 1'),
    ('seg_0AB9_05.asm', '30FA', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '30FD', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '3100', 'leave'),
    ('seg_0AB9_05.asm', '3101', 'ret'),
    ('seg_0AB9_06.asm', '32DA', 'push bp'),
    ('seg_0AB9_06.asm', '32DB', 'mov bp, sp'),
    ('seg_0AB9_06.asm', '32DD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '32E0', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '32E4', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '32E7', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '32EB', 'add di, ax'),
    ('seg_0AB9_06.asm', '32ED', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_06.asm', '32F1', 'cmp al, 0'),
    ('seg_0AB9_06.asm', '32F3', 'jne 0x32ff'),
    ('seg_0AB9_06.asm', '32F5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '32F8', 'mov byte ptr es:[di + 0xc], 0'),
    ('seg_0AB9_06.asm', '32FD', 'jmp 0x3344'),
    ('seg_0AB9_06.asm', '32FF', 'cmp al, 0xd'),
    ('seg_0AB9_06.asm', '3301', 'jne 0x3333'),
    ('seg_0AB9_06.asm', '3303', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3306', 'cmp byte ptr es:[di + 0x13], 9'),
    ('seg_0AB9_06.asm', '330B', 'jne 0x3320'),
    ('seg_0AB9_06.asm', '330D', 'push 5'),
    ('seg_0AB9_06.asm', '330F', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '3314', 'sub ax, 3'),
    ('seg_0AB9_06.asm', '3317', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '331A', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_06.asm', '331E', 'jmp 0x3331'),
    ('seg_0AB9_06.asm', '3320', 'push 0xf'),
    ('seg_0AB9_06.asm', '3322', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '3327', 'sub ax, 8'),
    ('seg_0AB9_06.asm', '332A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '332D', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_06.asm', '3331', 'jmp 0x3344'),
    ('seg_0AB9_06.asm', '3333', 'push 5'),
    ('seg_0AB9_06.asm', '3335', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '333A', 'sub ax, 3'),
    ('seg_0AB9_06.asm', '333D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3340', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_06.asm', '3344', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3347', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_0AB9_06.asm', '334C', 'jge 0x335d'),
    ('seg_0AB9_06.asm', '334E', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_06.asm', '3352', 'cwde'),
    ('seg_0AB9_06.asm', '3353', 'cdq'),
    ('seg_0AB9_06.asm', '3354', 'mov cx, 2'),
    ('seg_0AB9_06.asm', '3357', 'idiv cx'),
    ('seg_0AB9_06.asm', '3359', 'sub byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_06.asm', '335D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3360', 'mov al, byte ptr es:[di + 0xd]'),
    ('seg_0AB9_06.asm', '3364', 'cwde'),
    ('seg_0AB9_06.asm', '3365', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3367', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_06.asm', '336B', 'cwde'),
    ('seg_0AB9_06.asm', '336C', 'add ax, dx'),
    ('seg_0AB9_06.asm', '336E', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_06.asm', '3372', 'mov al, byte ptr es:[di + 0xc]'),
    ('seg_0AB9_06.asm', '3376', 'cwde'),
    ('seg_0AB9_06.asm', '3377', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3379', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_06.asm', '337D', 'cwde'),
    ('seg_0AB9_06.asm', '337E', 'add ax, dx'),
    ('seg_0AB9_06.asm', '3380', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_06.asm', '3384', 'push word ptr es:[di + 8]'),
    ('seg_0AB9_06.asm', '3388', 'push es'),
    ('seg_0AB9_06.asm', '3389', 'push di'),
    ('seg_0AB9_06.asm', '338A', 'push cs'),
    ('seg_0AB9_06.asm', '338B', 'call 0x1f5e'),
    ('seg_0AB9_06.asm', '338E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3391', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_06.asm', '3395', 'leave'),
    ('seg_0AB9_06.asm', '3396', 'retf 4'),
    ('seg_0AB9_06.asm', '3399', 'enter 4, 0'),
    ('seg_0AB9_06.asm', '339D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '33A0', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_0AB9_06.asm', '33A4', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_06.asm', '33A7', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '33AB', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '33AE', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '33B2', 'add di, ax'),
    ('seg_0AB9_06.asm', '33B4', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_06.asm', '33B8', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '33BA', 'mov di, ax'),
    ('seg_0AB9_06.asm', '33BC', 'mov al, byte ptr [di + 0xa5a]'),
    ('seg_0AB9_06.asm', '33C0', 'add byte ptr [bp - 3], al'),
    ('seg_0AB9_06.asm', '33C3', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '33C6', 'cwde'),
    ('seg_0AB9_06.asm', '33C7', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '33C9', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_06.asm', '33CC', 'cwde'),
    ('seg_0AB9_06.asm', '33CD', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '33CF', 'cdq'),
    ('seg_0AB9_06.asm', '33D0', 'xor ax, dx'),
    ('seg_0AB9_06.asm', '33D2', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '33D4', 'cmp ax, 4'),
    ('seg_0AB9_06.asm', '33D7', 'jge 0x33fd'),
    ('seg_0AB9_06.asm', '33D9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '33DC', 'push es'),
    ('seg_0AB9_06.asm', '33DD', 'push di'),
    ('seg_0AB9_06.asm', '33DE', 'push cs'),
    ('seg_0AB9_06.asm', '33DF', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '33E2', 'cwde'),
    ('seg_0AB9_06.asm', '33E3', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '33E5', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_06.asm', '33E8', 'cwde'),
    ('seg_0AB9_06.asm', '33E9', 'mul dx'),
    ('seg_0AB9_06.asm', '33EB', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '33ED', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_06.asm', '33F0', 'cwde'),
    ('seg_0AB9_06.asm', '33F1', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '33F3', 'cdq'),
    ('seg_0AB9_06.asm', '33F4', 'xor ax, dx'),
    ('seg_0AB9_06.asm', '33F6', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '33F8', 'cmp ax, 9'),
    ('seg_0AB9_06.asm', '33FB', 'jl 0x3401'),
    ('seg_0AB9_06.asm', '33FD', 'mov al, 0'),
    ('seg_0AB9_06.asm', '33FF', 'jmp 0x3403'),
    ('seg_0AB9_06.asm', '3401', 'mov al, 1'),
    ('seg_0AB9_06.asm', '3403', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '3406', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '3409', 'leave'),
    ('seg_0AB9_06.asm', '340A', 'retf 6'),
    ('seg_0AB9_06.asm', '3B21', 'push bp'),
    ('seg_0AB9_06.asm', '3B22', 'mov bp, sp'),
    ('seg_0AB9_06.asm', '3B24', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B27', 'mov byte ptr es:[di + 0x13], 0xd'),
    ('seg_0AB9_06.asm', '3B2C', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_06.asm', '3B2F', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_06.asm', '3B33', 'call 0x19a0'),
    ('seg_0AB9_06.asm', '3B36', 'add ax, 4'),
    ('seg_0AB9_06.asm', '3B39', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B3C', 'mov byte ptr es:[di + 0x11], al'),
    ('seg_0AB9_06.asm', '3B40', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3B44', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3B46', 'push ax'),
    ('seg_0AB9_06.asm', '3B47', 'call 0'),
    ('seg_0AB9_06.asm', '3B4A', 'or al, al'),
    ('seg_0AB9_06.asm', '3B4C', 'je 0x3b56'),
    ('seg_0AB9_06.asm', '3B4E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B51', 'add byte ptr es:[di + 0x11], 0xa'),
    ('seg_0AB9_06.asm', '3B56', 'leave'),
    ('seg_0AB9_06.asm', '3B57', 'retf 4'),
    ('seg_0AB9_06.asm', '3B5A', 'enter 2, 0'),
    ('seg_0AB9_06.asm', '3B5E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B61', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '3B65', 'call far 1B55:4E0C'),
    ('seg_0AB9_06.asm', '3B6A', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3B6C', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3B6E', 'mov ax, 0x12'),
    ('seg_0AB9_06.asm', '3B71', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '3B73', 'push ax'),
    ('seg_0AB9_06.asm', '3B74', 'call far 24BC:0D1C'),
    ('seg_0AB9_06.asm', '3B79', 'or al, al'),
    ('seg_0AB9_06.asm', '3B7B', 'jne 0x3b8c'),
    ('seg_0AB9_06.asm', '3B7D', 'push 4'),
    ('seg_0AB9_06.asm', '3B7F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B82', 'push es'),
    ('seg_0AB9_06.asm', '3B83', 'push di'),
    ('seg_0AB9_06.asm', '3B84', 'push cs'),
    ('seg_0AB9_06.asm', '3B85', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3B88', 'or al, al'),
    ('seg_0AB9_06.asm', '3B8A', 'je 0x3bbf'),
    ('seg_0AB9_06.asm', '3B8C', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_06.asm', '3B8F', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3B91', 'imul di, ax, 0x19'),
    ('seg_0AB9_06.asm', '3B94', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_06.asm', '3B98', 'call far 1B55:4E0C'),
    ('seg_0AB9_06.asm', '3B9D', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3B9F', 'push ax'),
    ('seg_0AB9_06.asm', '3BA0', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '3BA5', 'push ax'),
    ('seg_0AB9_06.asm', '3BA6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3BA9', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '3BAD', 'call far 1B55:4E0C'),
    ('seg_0AB9_06.asm', '3BB2', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3BB4', 'push ax'),
    ('seg_0AB9_06.asm', '3BB5', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '3BBA', 'pop dx'),
    ('seg_0AB9_06.asm', '3BBB', 'cmp ax, dx'),
    ('seg_0AB9_06.asm', '3BBD', 'jg 0x3bc3'),
    ('seg_0AB9_06.asm', '3BBF', 'mov al, 0'),
    ('seg_0AB9_06.asm', '3BC1', 'jmp 0x3bc5'),
    ('seg_0AB9_06.asm', '3BC3', 'mov al, 1'),
    ('seg_0AB9_06.asm', '3BC5', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '3BC8', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '3BCB', 'leave'),
    ('seg_0AB9_06.asm', '3BCC', 'retf 4'),
    ('seg_0AB9_07.asm', '3D37', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '3D3B', 'call 0x1cd6'),
    ('seg_0AB9_07.asm', '3D3E', 'or al, al'),
    ('seg_0AB9_07.asm', '3D40', 'mov al, 0'),
    ('seg_0AB9_07.asm', '3D42', 'jne 0x3d45'),
    ('seg_0AB9_07.asm', '3D44', 'inc ax'),
    ('seg_0AB9_07.asm', '3D45', 'cwde'),
    ('seg_0AB9_07.asm', '3D46', 'mov di, ax'),
    ('seg_0AB9_07.asm', '3D48', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_07.asm', '3D4C', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3D4E', 'inc ax'),
    ('seg_0AB9_07.asm', '3D4F', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '3D52', 'cmp byte ptr [di - 0x32fe], 0xd'),
    ('seg_0AB9_07.asm', '3D57', 'mov al, 0'),
    ('seg_0AB9_07.asm', '3D59', 'jne 0x3d5c'),
    ('seg_0AB9_07.asm', '3D5B', 'inc ax'),
    ('seg_0AB9_07.asm', '3D5C', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_07.asm', '3D5F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '3D62', 'leave'),
    ('seg_0AB9_07.asm', '3D63', 'ret 2'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0A5A, 0x0A68)]      # DIRECTION, SLOT, POSITION
TABLES_SHA = '8b844941e441c1866829659169f3197e66ad887e5c5fd7bc33b9ca1ea36921a5'
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]
NAMES = list(ORACLE.ENTRIES)
ACT = MODEL.ACTORS
PROCEDURES = ('1A38', '2DB4', '32DA', '3B21')       # no value to compare (the high byte of AX is stale, and these routines return nothing)
STUBS = ('0D01', '0D1C', '4E0C', '4F89', '1AE2', '1A4C')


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
        problems.append('the tables at DS:A338, 0D56 and 0A5A changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.POSITION):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []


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


def world(actor_index=3, turn=0, turn_word=0, **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    """A record of 32 bytes (`b0`, `b1`, `b7`, `w0e` ...)."""
    return bytes(put(bytearray(32), 0, **fields))


def role_rows(**roles):
    """The 8-byte rows with the role (byte +6) of each given row: `r1=2` row 1 has the role 2."""
    rows = bytearray(ORACLE.ROWS_SIZE)
    for k, v in roles.items():
        rows[8 * int(k[1:]) + 6] = v
    return bytes(rows)


def random_case(rng):
    name = rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x1C, 0x22, 0x23, 0x24, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD200):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD09F] = rng.choice([0, 1, 11, 12, 13, 22, 23, rng.randrange(24), rng.randrange(256)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, 0xFFFF, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD072:0xD074] = rng.choice([0, 1, 0xFE, 0xFF, 0x100, 0xFFFF, rng.randrange(0x200)]).to_bytes(2, 'little')
    for i in range(0, 25):                                   # the records' index, scene index and row numbers (a word below 16)
        put(ds, ACT + 25 * i, w0e=rng.choice([rng.randrange(16), rng.randrange(256)]))
        if rng.random() < 0.8:
            put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]))
    for side in range(2):
        if rng.random() < 0.7:
            ds[0xD12A + 2 * side:0xD12C + 2 * side] = rng.choice([0, 1, 6, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]).to_bytes(2, 'little')
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    record[0x13] = rng.choice([9, 0xD, 0, rng.randrange(256)])
    record[0xD] = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    out = bytes(rng.randrange(256) for _ in range(16))
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 2, 0xC, 0xD, 1, 3, 13, rng.randrange(14)])
    record_state = rng.random() < 0.5
    if record_state:                                         # a record on the actor's slots, so that the loops reach the box test
        for i in range(0, 25):
            if rng.random() < 0.5:
                put(ds, ACT + 25 * i, b0=rng.choice([0, 1, 5, 6, 0xFB, 0xFA]), b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 0x30, 0x80]))
    args = []
    for kind in ORACLE.ENTRIES[name][2]:
        if kind == 'w':
            args.append(rng.choice([0, 1, 2, 3, 5, 12, 13, 22, rng.randrange(65536)]) if name != '3399' else
                        rng.choice([0, 0x0101, 0x0805, rng.randrange(65536), (rng.randrange(256) << 8) | rng.randrange(256)]))
    if name == '3399' and rng.random() < 0.7:               # near the thresholds of the two distances
        ahead = MODEL.s8((record[0xB] + ds[0xA5A + rows[8 * record[0xE] + 6]]) & 0xFF)
        d = MODEL.s8(MODEL.DIRECTION[(1 if record[7] < 12 else 0) ^ (1 if int.from_bytes(ds[0xD0AE:0xD0B0], 'little') > MODEL.s8(ds[0xD0AC]) else 0)])
        across = (MODEL.s8(record[0xA]) + rng.choice([-5, -4, -3, 0, 3, 4, 5])) & 0xFF
        along = (ahead * d + rng.choice([-10, -9, -8, 0, 8, 9, 10])) & 0xFF
        args = [(along << 8) | across]
    if name == '2DB4':
        args = [rng.choice([0, 1, 3, 5, 12, 13, 256, rng.randrange(25)])]
    script = {k: [rng.choice([0, 1, 2, 3, 5, 0x10, 0x100, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) if rng.random() < 0.5 else rng.randrange(20) for _ in range(14)] for k in STUBS}
    return name, args, bytes(record), out, ds, bytes(rows), script


HELPERS = []


def machine(name, args, rec_, out, ds, rows, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, out, ds, rows, script)


def compare(name, args, rec_, out, ds, rows, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the records, the data segment, the stack."""
    want = machine(name, args, rec_, out, ds, rows, script)
    try:
        value, calls, r2, o2, d2 = model.rule(name, args, rec_, out, ds, rows, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = None if value is None else want['ax'] & 0xFF
    if got != value or want['calls'] != calls or want['rec'] != r2 or want['out'] != o2 or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:6]
        return (f'{name} {args} record {rec_[:16].hex()}: the routine gives {got} (calls {want["calls"]}), the rule {value} (calls {calls}); '
                f'record {want["rec"] == r2} out {want["out"] == o2} data segment differs at {changed} stack {want["balanced"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


G = {}
NAMED = []          # (claim, routine, args, record, out, data segment, rows, script)


def named(claim, routine, args=(), record=None, out=bytes(16), ds=None, rows=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, out, world() if ds is None else ds,
                  role_rows() if rows is None else rows, script or {}))


named('1A38 clears the byte D0BC and has the record writer 093F fill the far pointer DS:CF56', '1A38', ds=world(**{'D0BC': 7}))
named('1BD6: a rating above the draw is 1', '1BD6', [5], rec(b7=2), ds=put(world(), 0xD12A, w00=100), script={'0D01': [10], '1AE2': [11]})
named('1BD6: a rating equal to the draw is 0', '1BD6', [5], rec(b7=2), ds=put(world(), 0xD12A, w00=100), script={'0D01': [10], '1AE2': [10]})
named('1BD6: the first side draws below the word D12A + 2 (the second side below D12A)', '1BD6', [5], rec(b7=14), ds=put(world(), 0xD12A, w00=100, w02=7), script={'0D01': [10], '1AE2': [10]})
named('1BD6: a draw of 0x8000 or more is always beaten', '1BD6', [5], rec(b7=2), ds=put(world(), 0xD12A, w00=0x8000), script={'0D01': [0x8000], '1AE2': [0xFFFF]})
named('1CEC: the actor at least as far as the opposing first player (second side first)', '1CEC', ds=actor(actor(world(3), 3, b1=0x20), 12, b1=0x20))
named('1CEC: the actor nearer than the opposing first player is 0 (the sign is not read)', '1CEC', ds=actor(actor(world(3), 3, b1=0x1F), 12, b1=0xE0))
named('1CEC: an actor on the second side is compared with record 1', '1CEC', ds=actor(actor(world(14), 14, b1=0xE0), 1, b1=0x1F))
named('3D37: the opposing first player is in the state 13', '3D37', [9], ds=actor(world(3), 12, b13=0xD))
named('3D37: another state is 0', '3D37', [9], ds=actor(world(3), 12, b13=0xC))
named('3D37: for an actor of the second side the first side is read', '3D37', [9], ds=actor(actor(world(14), 1, b13=0xD), 12, b13=0))
named('3098: an actor not behind and between the line and 35 is 1', '3098', ds=put(actor(world(3), 3, b7=3, b1=0x10), 0xCF2F, b00=5))
named('3098: an actor behind (the direction times the byte +1 negative) is 0', '3098', ds=put(actor(world(3), 3, b7=3, b1=0xF0), 0xCF2F, b00=5))
named('3098: an actor on the line is 0 (the line is compared with at most)', '3098', ds=put(actor(world(3), 3, b7=3, b1=5), 0xCF2F, b00=5))
named('3098: 35 or further is 0', '3098', ds=put(actor(world(3), 3, b7=3, b1=0x23), 0xCF2F, b00=5))
named('3098: an actor of the second side reads the second line', '3098', ds=put(actor(world(14), 14, b7=14, b1=0xF0), 0xCF36, b00=5))
named('32DA: the role 0 has no sideways step', '32DA', record=rec(b7=2, b0a=10, b0b=20, b0d=5), rows=role_rows(r0=0), script={})
named('32DA: the role 13 with the state 9 draws five', '32DA', record=rec(b7=2, b13=9, b0a=10, b0b=20, b0d=5), rows=role_rows(r0=0xD), script={'0D01': [4]})
named('32DA: the role 13 in another state draws fifteen', '32DA', record=rec(b7=2, b13=1, b0a=10, b0b=20, b0d=5), rows=role_rows(r0=0xD), script={'0D01': [14]})
named('32DA: another role draws five and a small +0xD takes half of +0xA off', '32DA', record=rec(b7=2, b0a=10, b0b=20, b0d=1), rows=role_rows(r0=5), script={'0D01': [4]})
named('32DA: the direction turns the second side', '32DA', record=rec(b7=14, b0a=10, b0b=20, b0d=5), rows=role_rows(r0=5), script={'0D01': [4]})
named('3399: the point within 4 across and 9 along of the record', '3399', [0x0A06], rec(b0a=5, b0b=3, b7=2), rows=role_rows(r0=3))
named('3399: 4 across is too far', '3399', [0x0A09], rec(b0a=5, b0b=3, b7=2), rows=role_rows(r0=3))
named('3399: the role adds its table byte to the record\'s along', '3399', [0x0E05], rec(b0a=5, b0b=3, b7=2), rows=role_rows(r0=5))
named('3B21: a keeper waits 14 + the cycle byte; the cycle byte wraps from 0xFF to 1', '3B21', record=rec(b0=7, b1=9, b7=1), ds=put(put(world(), 0xD072, w0=0xFF), 0xCF71, b00=3, b0ff=6))
named('3B21: an outfield player waits 4 + the cycle byte', '3B21', record=rec(b0=7, b1=9, b7=5), ds=put(put(world(), 0xD072, w0=2), 0xCF71, b02=9))
named('3B21: the keeper of the second side', '3B21', record=rec(b7=12), ds=put(put(world(), 0xD072, w0=0), 0xCF71, b00=0xF8))
named('3B5A: a draw of one beats the reach test: the actor\'s draw is then compared', '3B5A', record=rec(w0e=1), script={'0D1C': [1], '4E0C': [3, 4, 5], '0D01': [2, 3]})
named('3B5A: no draw and the test 1A4C says no is 0', '3B5A', record=rec(w0e=1), script={'0D1C': [0], '1A4C': [0], '4E0C': [3]})
named('3B5A: no draw but the test 1A4C says yes compares the draws', '3B5A', record=rec(w0e=1), script={'0D1C': [0], '1A4C': [1], '4E0C': [3, 4, 5], '0D01': [1, 3]})
named('3B5A: equal draws are 0', '3B5A', record=rec(w0e=1), script={'0D1C': [1], '4E0C': [3, 4, 5], '0D01': [2, 2]})
named('2DB4: the first candidate that is on the box is written', '2DB4', [99], out=bytes([1] * 16), ds=actor(world(3), 2, b0=1, b1=0x19, b7=2), rows=role_rows(r0=5), script={'4F89': [0]})
named('2DB4: a candidate whose role is 2 ends the search', '2DB4', [99], ds=actor(actor(world(3), 2, b0=1, b1=0x19, b7=2), 3, b0=2, b1=0x1A, b7=3), rows=role_rows(r0=2), script={'4F89': [0, 0]})
named('2DB4: a candidate the roster check rejects is skipped', '2DB4', [99], ds=actor(world(3), 2, b0=1, b1=0x19, b7=2), rows=role_rows(r0=5), script={'4F89': [1] * 10})
named('2DB4: the excluded scene index is skipped', '2DB4', [2], ds=actor(world(3), 2, b0=1, b1=0x19, b7=2), rows=role_rows(r0=5), script={'4F89': [0] * 10})
named('2DB4: the second side searches the records 13 to 22', '2DB4', [99], ds=actor(world(14), 13, b0=1, b1=0xE7, b7=13), rows=role_rows(r0=5), script={'4F89': [0] * 10})


def boundary_cases():
    """The thresholds, each side of them: the loops and compares of every routine."""
    cases = []
    for turn_word in (0, 9):                                                      # the direction before and after the ball passes the line
        for actor_index in (3, 14):
            for idx in (3, 14):
                for near, far_ in ((0x1F, 0x20), (0x20, 0x20), (0x21, 0x20), (0xE0, 0x20), (0x80, 0x7F), (0, 0)):
                    ds = actor(actor(world(actor_index, 0, turn_word), idx, b1=near, b7=idx), 12 if actor_index < 12 else 1, b1=far_)
                    ds[0xD09F] = idx
                    cases.append(('1CEC', [], rec(), bytes(16), ds, role_rows(), {}))
                    cases.append(('3098', [], rec(), bytes(16), put(ds, 0xCF2F, b00=0x20, b07=0xE0), role_rows(), {}))
                    for line in (0x1F, 0x20, 0x21):
                        for y in (near, 0x22, 0x23, 0x24, 0xDD, 0xDE, 0xDF):
                            d2 = put(actor(ds, idx, b1=y), 0xCF2F, b00=line, b07=line)
                            cases.append(('3098', [], rec(), bytes(16), d2, role_rows(), {}))
    for state in (0xC, 0xD, 0xE):
        for actor_index in (3, 14):
            cases.append(('3D37', [7], rec(), bytes(16), actor(actor(world(actor_index), 12, b13=state), 1, b13=state ^ 1), role_rows(), {}))
    for r in (0, 1, 0x7FFF, 0x8000, 0xFFFF):
        for rating in (0, r - 1 & 0xFFFF, r, r + 1 & 0xFFFF, 0xFFFF):
            for index in (2, 14):
                cases.append(('1BD6', [3], rec(b7=index), bytes(16), put(world(), 0xD12A, w00=r, w02=r), role_rows(), {'0D01': [r], '1AE2': [rating]}))
    for role in range(0, 14):
        for ahead in (0, 1, 0x80, 0xF0):
            for index, turn_word in ((2, 0), (14, 0), (2, 9)):
                for across_delta in (0, 3, 4, -3, -4):
                    for along_delta in (0, 8, 9, -8, -9):
                        base_rec = rec(b0a=0x10, b0b=ahead, b7=index)
                        ds = world(3, 0, turn_word)
                        d = MODEL.s8(MODEL.DIRECTION[(1 if index < 12 else 0) ^ (1 if turn_word > 0 else 0)])
                        want_along = MODEL.s8((ahead + MODEL.POSITION[role]) & 0xFF) * d
                        point = (((want_along + along_delta) & 0xFF) << 8) | ((0x10 + across_delta) & 0xFF)
                        cases.append(('3399', [point], base_rec, bytes(16), ds, role_rows(r0=role), {}))
    for cycle in (0, 1, 0xFE, 0xFF, 0x100, 0xFFFF):
        for index in (0, 1, 12, 2, 13):
            cases.append(('3B21', [], rec(b0=1, b1=2, b7=index, b0x11=0), bytes(16), put(world(), 0xD072, w0=cycle), role_rows(), {}))
    for role in (0, 0xD, 1):
        for state in (9, 0xD):
            for d_byte in (0, 1, 2, 3, 0x80, 0xFF, 0xFE):
                for a_byte in (0, 1, 2, 3, 0x7F, 0x80, 0xFF, 0xFD):
                    for index in (2, 14):
                        cases.append(('32DA', [], rec(b0a=a_byte, b0b=5, b0d=d_byte, b7=index, b13=state), bytes(16), world(3, 0, 0), role_rows(r0=role), {'0D01': [4]}))
    for quick in (0, 1, 0x100):
        for test in (0, 1, 0x100):
            for first, second in ((0, 0), (1, 2), (2, 1), (2, 2), (0x8000, 1), (1, 0x8000), (0xFFFF, 0), (0, 0xFFFF)):
                cases.append(('3B5A', [], rec(w0e=2), bytes(16), world(5), role_rows(), {'0D1C': [quick], '1A4C': [test], '4E0C': [3, 0x105, 0x106], '0D01': [first, second]}))
    for index, other in ((3, 3), (14, 14), (3, 5)):
        for role in (0, 2, 0xC, 5):
            for along, across in ((0x19, 5), (0x18, 5), (0x19, 6), (0x1A, 1)):
                for rejected in (0, 1):
                    ds = world(index)
                    base_i = 0 if index < 12 else 11
                    for i in (base_i + 2, base_i + 3, base_i + 11):
                        sign = 1 if i < 12 else -1                               # the first side faces +1, the second -1
                        actor(ds, i, b0=across, b1=(sign * along) & 0xFF, b7=i, w0e=i - base_i)
                    cases.append(('2DB4', [other], rec(), bytes(16), ds, role_rows(**{f'r{i}': role for i in range(0, 16)}), {'4F89': [rejected, 0, 0]}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, out, ds, rows, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, out, ds, rows, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    rows = []
    for claim, routine, args, record, out, ds, rows_, script in NAMED:
        want = machine(routine, args, record, out, ds, rows_, script)
        rows.append({'claim': claim, 'routine': routine, 'args': args, 'value': None if routine in PROCEDURES else want['ax'] & 0xFF,
                     'calls': want['calls'], 'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'out_changed': changed(out, want['out']),
                     'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T267', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:1A38 ... 3D37 run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]} {old["calls"]}, the routine gives {new["value"]} {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T267 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
