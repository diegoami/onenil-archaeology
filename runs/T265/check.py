#!/usr/bin/env python3
"""T265: the match engine's small geometry and side predicates (`0AB9:1C7E` ... `2304`): the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T265/check.py --check       the listing (digests of the routines, every instruction of the nineteen), the tables, the rule against the machine code on the named calls and on seeded
                                             random scene records, globals, tables and arguments (the value, the draws asked, the bytes written)
    python3 runs/T265/check.py --record      write geometry-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't265_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'geometry-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1C7E'): ('seg_0AB9_03.asm', 'f9b883311a4ce4afb9fd58cfc009b268496d13e0dbc28c67d1ad8ab256316411', 14),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1E4E'): ('seg_0AB9_03.asm', '7d20ee29c52ba2366f7ea542669077a45ddd99465efdb84fb063b71315d41a94', 19),
    ('0AB9', '1E71'): ('seg_0AB9_03.asm', '069125f78970616a47fc16dd817b8c3f29216eb3677f45f0cb56153cf7ef8394', 17),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F0C'): ('seg_0AB9_03.asm', '08204c9020c88afa8cf17230ff5424fa5cffa7863d4a5d91f46d44686b7461dc', 18),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '1F5E'): ('seg_0AB9_03.asm', 'fea060affc951bf8fb8c3d4621b4d77617e7aafe3217cda8e8772267d8687890', 29),
    ('0AB9', '1F99'): ('seg_0AB9_03.asm', '375fe379e27b4d6ca562a1d84ec2d7305629ff9041471d72cd8c3595ded8aa3a', 13),
    ('0AB9', '1FB6'): ('seg_0AB9_04.asm', 'a9301fc8cd7762b0b8cdb4db5009b117d448b8e5cf7d29137e696679fc024fa8', 13),
    ('0AB9', '1FD3'): ('seg_0AB9_04.asm', 'd25fb624b486bca3067bb428b56604cc57ad3771b9810687236b481a28ed0126', 49),
    ('0AB9', '2029'): ('seg_0AB9_04.asm', '5b56c5bc17d52a1ec3dca1e9b19f67fcbbf79c544c5e4d388ec0e37e2de4ef24', 49),
    ('0AB9', '207F'): ('seg_0AB9_04.asm', 'a9b6acceb665da0d0c105c27f9d7c6d87a8742d70955f1c1fa4e3c846ff8c0f5', 38),
    ('0AB9', '20C5'): ('seg_0AB9_04.asm', '7161e7b57001d4022b96c4cde02637926d58250d695fd85e1e9eff415611949d', 26),
    ('0AB9', '20F5'): ('seg_0AB9_04.asm', 'c701bf3fa03714262c845f29940797d7fe94dd0c25a3f12879f35d3fdfc2ad96', 28),
    ('0AB9', '2129'): ('seg_0AB9_04.asm', '5ae60f3d887fad65ce2b5ffb221956bd5731619f51690ae65a8dc5109824c9a1', 28),
    ('0AB9', '215D'): ('seg_0AB9_04.asm', 'b5ffe0e91ef72cb2500cdfeb0222c021a38a49f8af841cb0c0f0607b43ef7d22', 59),
    ('0AB9', '2304'): ('seg_0AB9_04.asm', '2a7ab299d6f9582bf7853e152a4599ba9f69af0566f66192af02179d98c9d24e', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of the nineteen routines
    ('seg_0AB9_03.asm', '1C7E', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1C82', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_03.asm', '1C87', 'jmp 0x1c8c'),
    ('seg_0AB9_03.asm', '1C89', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '1C8C', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_03.asm', '1C8F', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_03.asm', '1C93', 'mov byte ptr [di - 0x32fe], al'),
    ('seg_0AB9_03.asm', '1C97', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_03.asm', '1C9B', 'jne 0x1c89'),
    ('seg_0AB9_03.asm', '1C9D', 'leave'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_03.asm', '1CBB', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1CBF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1CC2', 'cmp byte ptr es:[di + 7], 0xc'),
    ('seg_0AB9_03.asm', '1CC7', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1CC9', 'jae 0x1ccc'),
    ('seg_0AB9_03.asm', '1CCB', 'inc ax'),
    ('seg_0AB9_03.asm', '1CCC', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1CCF', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1CD2', 'leave'),
    ('seg_0AB9_03.asm', '1CD3', 'retf 4'),
    ('seg_0AB9_03.asm', '1CD6', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1CDA', 'cmp byte ptr [0xd09f], 0xc'),
    ('seg_0AB9_03.asm', '1CDF', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1CE1', 'jae 0x1ce4'),
    ('seg_0AB9_03.asm', '1CE3', 'inc ax'),
    ('seg_0AB9_03.asm', '1CE4', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1CE7', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1CEA', 'leave'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_0AB9_03.asm', '1E4E', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1E52', 'call 0x1cd6'),
    ('seg_0AB9_03.asm', '1E55', 'push ax'),
    ('seg_0AB9_03.asm', '1E56', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1E59', 'push es'),
    ('seg_0AB9_03.asm', '1E5A', 'push di'),
    ('seg_0AB9_03.asm', '1E5B', 'push cs'),
    ('seg_0AB9_03.asm', '1E5C', 'call 0x1cbb'),
    ('seg_0AB9_03.asm', '1E5F', 'pop dx'),
    ('seg_0AB9_03.asm', '1E60', 'cmp al, dl'),
    ('seg_0AB9_03.asm', '1E62', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1E64', 'jne 0x1e67'),
    ('seg_0AB9_03.asm', '1E66', 'inc ax'),
    ('seg_0AB9_03.asm', '1E67', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1E6A', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1E6D', 'leave'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_03.asm', '1E71', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1E75', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1E78', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_03.asm', '1E7D', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_03.asm', '1E81', 'add di, ax'),
    ('seg_0AB9_03.asm', '1E83', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_03.asm', '1E87', 'cwde'),
    ('seg_0AB9_03.asm', '1E88', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1E8A', 'mov ax, 0x21'),
    ('seg_0AB9_03.asm', '1E8D', 'sub ax, dx'),
    ('seg_0AB9_03.asm', '1E8F', 'push ax'),
    ('seg_0AB9_03.asm', '1E90', 'call far 24BC:0D1C'),
    ('seg_0AB9_03.asm', '1E95', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1E98', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1E9B', 'leave'),
    ('seg_0AB9_03.asm', '1E9C', 'retf 4'),
    ('seg_0AB9_03.asm', '1ECC', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1ED0', 'mov al, byte ptr [0xd0ac]'),
    ('seg_0AB9_03.asm', '1ED3', 'cwde'),
    ('seg_0AB9_03.asm', '1ED4', 'cdq'),
    ('seg_0AB9_03.asm', '1ED5', 'mov cx, ax'),
    ('seg_0AB9_03.asm', '1ED7', 'mov bx, dx'),
    ('seg_0AB9_03.asm', '1ED9', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_03.asm', '1EDC', 'xor dx, dx'),
    ('seg_0AB9_03.asm', '1EDE', 'cmp dx, bx'),
    ('seg_0AB9_03.asm', '1EE0', 'jg 0x1eec'),
    ('seg_0AB9_03.asm', '1EE2', 'jl 0x1ee8'),
    ('seg_0AB9_03.asm', '1EE4', 'cmp ax, cx'),
    ('seg_0AB9_03.asm', '1EE6', 'ja 0x1eec'),
    ('seg_0AB9_03.asm', '1EE8', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1EEA', 'jmp 0x1eee'),
    ('seg_0AB9_03.asm', '1EEC', 'mov al, 1'),
    ('seg_0AB9_03.asm', '1EEE', 'push ax'),
    ('seg_0AB9_03.asm', '1EEF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1EF2', 'push es'),
    ('seg_0AB9_03.asm', '1EF3', 'push di'),
    ('seg_0AB9_03.asm', '1EF4', 'push cs'),
    ('seg_0AB9_03.asm', '1EF5', 'call 0x1cbb'),
    ('seg_0AB9_03.asm', '1EF8', 'pop dx'),
    ('seg_0AB9_03.asm', '1EF9', 'xor al, dl'),
    ('seg_0AB9_03.asm', '1EFB', 'cwde'),
    ('seg_0AB9_03.asm', '1EFC', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1EFE', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_03.asm', '1F02', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1F05', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1F08', 'leave'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
    ('seg_0AB9_03.asm', '1F0C', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1F10', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1F13', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1F16', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_03.asm', '1F1A', 'jne 0x1f23'),
    ('seg_0AB9_03.asm', '1F1C', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_03.asm', '1F21', 'je 0x1f27'),
    ('seg_0AB9_03.asm', '1F23', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1F25', 'jmp 0x1f29'),
    ('seg_0AB9_03.asm', '1F27', 'mov al, 1'),
    ('seg_0AB9_03.asm', '1F29', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1F2C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1F2F', 'leave'),
    ('seg_0AB9_03.asm', '1F30', 'retf 4'),
    ('seg_0AB9_03.asm', '1F33', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1F37', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1F3A', 'push es'),
    ('seg_0AB9_03.asm', '1F3B', 'push di'),
    ('seg_0AB9_03.asm', '1F3C', 'push cs'),
    ('seg_0AB9_03.asm', '1F3D', 'call 0x1ecc'),
    ('seg_0AB9_03.asm', '1F40', 'cwde'),
    ('seg_0AB9_03.asm', '1F41', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1F43', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1F46', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_03.asm', '1F4A', 'cwde'),
    ('seg_0AB9_03.asm', '1F4B', 'mul dx'),
    ('seg_0AB9_03.asm', '1F4D', 'or ax, ax'),
    ('seg_0AB9_03.asm', '1F4F', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1F51', 'jge 0x1f54'),
    ('seg_0AB9_03.asm', '1F53', 'inc ax'),
    ('seg_0AB9_03.asm', '1F54', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1F57', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1F5A', 'leave'),
    ('seg_0AB9_03.asm', '1F5B', 'retf 4'),
    ('seg_0AB9_03.asm', '1F5E', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1F62', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1F65', 'push es'),
    ('seg_0AB9_03.asm', '1F66', 'push di'),
    ('seg_0AB9_03.asm', '1F67', 'push cs'),
    ('seg_0AB9_03.asm', '1F68', 'call 0x1ecc'),
    ('seg_0AB9_03.asm', '1F6B', 'cwde'),
    ('seg_0AB9_03.asm', '1F6C', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1F6E', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_03.asm', '1F71', 'cwde'),
    ('seg_0AB9_03.asm', '1F72', 'mul dx'),
    ('seg_0AB9_03.asm', '1F74', 'mov byte ptr [bp + 0xb], al'),
    ('seg_0AB9_03.asm', '1F77', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1F7A', 'push es'),
    ('seg_0AB9_03.asm', '1F7B', 'push di'),
    ('seg_0AB9_03.asm', '1F7C', 'push cs'),
    ('seg_0AB9_03.asm', '1F7D', 'call 0x1ecc'),
    ('seg_0AB9_03.asm', '1F80', 'cwde'),
    ('seg_0AB9_03.asm', '1F81', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1F83', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1F86', 'cwde'),
    ('seg_0AB9_03.asm', '1F87', 'mul dx'),
    ('seg_0AB9_03.asm', '1F89', 'mov byte ptr [bp + 0xa], al'),
    ('seg_0AB9_03.asm', '1F8C', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1F8F', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_03.asm', '1F92', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '1F95', 'leave'),
    ('seg_0AB9_03.asm', '1F96', 'retf 6'),
    ('seg_0AB9_03.asm', '1F99', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1F9D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1FA0', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_03.asm', '1FA3', 'cmp ax, word ptr es:[di + 8]'),
    ('seg_0AB9_03.asm', '1FA7', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1FA9', 'jne 0x1fac'),
    ('seg_0AB9_03.asm', '1FAB', 'inc ax'),
    ('seg_0AB9_03.asm', '1FAC', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1FAF', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1FB2', 'leave'),
    ('seg_0AB9_03.asm', '1FB3', 'retf 4'),
    ('seg_0AB9_04.asm', '1FB6', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '1FBA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '1FBD', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_04.asm', '1FC0', 'cmp ax, word ptr [0xcf46]'),
    ('seg_0AB9_04.asm', '1FC4', 'mov al, 0'),
    ('seg_0AB9_04.asm', '1FC6', 'jne 0x1fc9'),
    ('seg_0AB9_04.asm', '1FC8', 'inc ax'),
    ('seg_0AB9_04.asm', '1FC9', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '1FCC', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '1FCF', 'leave'),
    ('seg_0AB9_04.asm', '1FD0', 'retf 4'),
    ('seg_0AB9_04.asm', '1FD3', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '1FD7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '1FDA', 'push es'),
    ('seg_0AB9_04.asm', '1FDB', 'push di'),
    ('seg_0AB9_04.asm', '1FDC', 'push cs'),
    ('seg_0AB9_04.asm', '1FDD', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '1FE0', 'cwde'),
    ('seg_0AB9_04.asm', '1FE1', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '1FE3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '1FE6', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '1FEA', 'cwde'),
    ('seg_0AB9_04.asm', '1FEB', 'mul dx'),
    ('seg_0AB9_04.asm', '1FED', 'cdq'),
    ('seg_0AB9_04.asm', '1FEE', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '1FF0', 'mov bx, dx'),
    ('seg_0AB9_04.asm', '1FF2', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '1FF5', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '1FF7', 'add ax, cx'),
    ('seg_0AB9_04.asm', '1FF9', 'adc dx, bx'),
    ('seg_0AB9_04.asm', '1FFB', 'push dx'),
    ('seg_0AB9_04.asm', '1FFC', 'push ax'),
    ('seg_0AB9_04.asm', '1FFD', 'push es'),
    ('seg_0AB9_04.asm', '1FFE', 'push di'),
    ('seg_0AB9_04.asm', '1FFF', 'push cs'),
    ('seg_0AB9_04.asm', '2000', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '2003', 'cwde'),
    ('seg_0AB9_04.asm', '2004', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2006', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_04.asm', '2009', 'cwde'),
    ('seg_0AB9_04.asm', '200A', 'mul dx'),
    ('seg_0AB9_04.asm', '200C', 'cdq'),
    ('seg_0AB9_04.asm', '200D', 'pop cx'),
    ('seg_0AB9_04.asm', '200E', 'pop bx'),
    ('seg_0AB9_04.asm', '200F', 'cmp dx, bx'),
    ('seg_0AB9_04.asm', '2011', 'jg 0x201d'),
    ('seg_0AB9_04.asm', '2013', 'jl 0x2019'),
    ('seg_0AB9_04.asm', '2015', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '2017', 'ja 0x201d'),
    ('seg_0AB9_04.asm', '2019', 'mov al, 0'),
    ('seg_0AB9_04.asm', '201B', 'jmp 0x201f'),
    ('seg_0AB9_04.asm', '201D', 'mov al, 1'),
    ('seg_0AB9_04.asm', '201F', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '2022', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2025', 'leave'),
    ('seg_0AB9_04.asm', '2026', 'retf 6'),
    ('seg_0AB9_04.asm', '2029', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '202D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2030', 'push es'),
    ('seg_0AB9_04.asm', '2031', 'push di'),
    ('seg_0AB9_04.asm', '2032', 'push cs'),
    ('seg_0AB9_04.asm', '2033', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '2036', 'cwde'),
    ('seg_0AB9_04.asm', '2037', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2039', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '203C', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '2040', 'cwde'),
    ('seg_0AB9_04.asm', '2041', 'mul dx'),
    ('seg_0AB9_04.asm', '2043', 'cdq'),
    ('seg_0AB9_04.asm', '2044', 'push dx'),
    ('seg_0AB9_04.asm', '2045', 'push ax'),
    ('seg_0AB9_04.asm', '2046', 'push es'),
    ('seg_0AB9_04.asm', '2047', 'push di'),
    ('seg_0AB9_04.asm', '2048', 'push cs'),
    ('seg_0AB9_04.asm', '2049', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '204C', 'cwde'),
    ('seg_0AB9_04.asm', '204D', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '204F', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_04.asm', '2052', 'cwde'),
    ('seg_0AB9_04.asm', '2053', 'mul dx'),
    ('seg_0AB9_04.asm', '2055', 'cdq'),
    ('seg_0AB9_04.asm', '2056', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2058', 'mov bx, dx'),
    ('seg_0AB9_04.asm', '205A', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '205D', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '205F', 'add ax, cx'),
    ('seg_0AB9_04.asm', '2061', 'adc dx, bx'),
    ('seg_0AB9_04.asm', '2063', 'pop cx'),
    ('seg_0AB9_04.asm', '2064', 'pop bx'),
    ('seg_0AB9_04.asm', '2065', 'cmp dx, bx'),
    ('seg_0AB9_04.asm', '2067', 'jl 0x2073'),
    ('seg_0AB9_04.asm', '2069', 'jg 0x206f'),
    ('seg_0AB9_04.asm', '206B', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '206D', 'jb 0x2073'),
    ('seg_0AB9_04.asm', '206F', 'mov al, 0'),
    ('seg_0AB9_04.asm', '2071', 'jmp 0x2075'),
    ('seg_0AB9_04.asm', '2073', 'mov al, 1'),
    ('seg_0AB9_04.asm', '2075', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '2078', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '207B', 'leave'),
    ('seg_0AB9_04.asm', '207C', 'retf 6'),
    ('seg_0AB9_04.asm', '207F', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '2083', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2086', 'push es'),
    ('seg_0AB9_04.asm', '2087', 'push di'),
    ('seg_0AB9_04.asm', '2088', 'push cs'),
    ('seg_0AB9_04.asm', '2089', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '208C', 'cwde'),
    ('seg_0AB9_04.asm', '208D', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '208F', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_04.asm', '2092', 'cwde'),
    ('seg_0AB9_04.asm', '2093', 'mul dx'),
    ('seg_0AB9_04.asm', '2095', 'or ax, ax'),
    ('seg_0AB9_04.asm', '2097', 'jge 0x20b5'),
    ('seg_0AB9_04.asm', '2099', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_04.asm', '209C', 'cwde'),
    ('seg_0AB9_04.asm', '209D', 'cdq'),
    ('seg_0AB9_04.asm', '209E', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '20A0', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '20A2', 'cmp ax, 0x21'),
    ('seg_0AB9_04.asm', '20A5', 'jl 0x20b5'),
    ('seg_0AB9_04.asm', '20A7', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '20AA', 'cwde'),
    ('seg_0AB9_04.asm', '20AB', 'cdq'),
    ('seg_0AB9_04.asm', '20AC', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '20AE', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '20B0', 'cmp ax, 2'),
    ('seg_0AB9_04.asm', '20B3', 'jle 0x20b9'),
    ('seg_0AB9_04.asm', '20B5', 'mov al, 0'),
    ('seg_0AB9_04.asm', '20B7', 'jmp 0x20bb'),
    ('seg_0AB9_04.asm', '20B9', 'mov al, 1'),
    ('seg_0AB9_04.asm', '20BB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '20BE', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '20C1', 'leave'),
    ('seg_0AB9_04.asm', '20C2', 'retf 6'),
    ('seg_0AB9_04.asm', '20C5', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '20C9', 'mov al, byte ptr [bp + 5]'),
    ('seg_0AB9_04.asm', '20CC', 'cwde'),
    ('seg_0AB9_04.asm', '20CD', 'cdq'),
    ('seg_0AB9_04.asm', '20CE', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '20D0', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '20D2', 'cmp ax, 0x19'),
    ('seg_0AB9_04.asm', '20D5', 'jl 0x20e5'),
    ('seg_0AB9_04.asm', '20D7', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_04.asm', '20DA', 'cwde'),
    ('seg_0AB9_04.asm', '20DB', 'cdq'),
    ('seg_0AB9_04.asm', '20DC', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '20DE', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '20E0', 'cmp ax, 5'),
    ('seg_0AB9_04.asm', '20E3', 'jle 0x20e9'),
    ('seg_0AB9_04.asm', '20E5', 'mov al, 0'),
    ('seg_0AB9_04.asm', '20E7', 'jmp 0x20eb'),
    ('seg_0AB9_04.asm', '20E9', 'mov al, 1'),
    ('seg_0AB9_04.asm', '20EB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '20EE', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '20F1', 'leave'),
    ('seg_0AB9_04.asm', '20F2', 'ret 2'),
    ('seg_0AB9_04.asm', '20F5', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '20F9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '20FC', 'push es'),
    ('seg_0AB9_04.asm', '20FD', 'push di'),
    ('seg_0AB9_04.asm', '20FE', 'push cs'),
    ('seg_0AB9_04.asm', '20FF', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '2102', 'cwde'),
    ('seg_0AB9_04.asm', '2103', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2105', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_04.asm', '2108', 'cwde'),
    ('seg_0AB9_04.asm', '2109', 'mul dx'),
    ('seg_0AB9_04.asm', '210B', 'or ax, ax'),
    ('seg_0AB9_04.asm', '210D', 'jge 0x2119'),
    ('seg_0AB9_04.asm', '210F', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '2112', 'call 0x20c5'),
    ('seg_0AB9_04.asm', '2115', 'or al, al'),
    ('seg_0AB9_04.asm', '2117', 'jne 0x211d'),
    ('seg_0AB9_04.asm', '2119', 'mov al, 0'),
    ('seg_0AB9_04.asm', '211B', 'jmp 0x211f'),
    ('seg_0AB9_04.asm', '211D', 'mov al, 1'),
    ('seg_0AB9_04.asm', '211F', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '2122', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2125', 'leave'),
    ('seg_0AB9_04.asm', '2126', 'retf 6'),
    ('seg_0AB9_04.asm', '2129', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '212D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2130', 'push es'),
    ('seg_0AB9_04.asm', '2131', 'push di'),
    ('seg_0AB9_04.asm', '2132', 'push cs'),
    ('seg_0AB9_04.asm', '2133', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '2136', 'cwde'),
    ('seg_0AB9_04.asm', '2137', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2139', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_04.asm', '213C', 'cwde'),
    ('seg_0AB9_04.asm', '213D', 'mul dx'),
    ('seg_0AB9_04.asm', '213F', 'or ax, ax'),
    ('seg_0AB9_04.asm', '2141', 'jle 0x214d'),
    ('seg_0AB9_04.asm', '2143', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '2146', 'call 0x20c5'),
    ('seg_0AB9_04.asm', '2149', 'or al, al'),
    ('seg_0AB9_04.asm', '214B', 'jne 0x2151'),
    ('seg_0AB9_04.asm', '214D', 'mov al, 0'),
    ('seg_0AB9_04.asm', '214F', 'jmp 0x2153'),
    ('seg_0AB9_04.asm', '2151', 'mov al, 1'),
    ('seg_0AB9_04.asm', '2153', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '2156', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2159', 'leave'),
    ('seg_0AB9_04.asm', '215A', 'retf 6'),
    ('seg_0AB9_04.asm', '215D', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '2161', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2164', 'push es'),
    ('seg_0AB9_04.asm', '2165', 'push di'),
    ('seg_0AB9_04.asm', '2166', 'push cs'),
    ('seg_0AB9_04.asm', '2167', 'call 0x1f33'),
    ('seg_0AB9_04.asm', '216A', 'or al, al'),
    ('seg_0AB9_04.asm', '216C', 'jne 0x21c7'),
    ('seg_0AB9_04.asm', '216E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2171', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_04.asm', '2175', 'shl ax, 3'),
    ('seg_0AB9_04.asm', '2178', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_04.asm', '217C', 'add di, ax'),
    ('seg_0AB9_04.asm', '217E', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_04.asm', '2182', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2184', 'add ax, 0xc'),
    ('seg_0AB9_04.asm', '2187', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2189', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '218C', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '2190', 'cwde'),
    ('seg_0AB9_04.asm', '2191', 'cdq'),
    ('seg_0AB9_04.asm', '2192', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2194', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2196', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '2198', 'jl 0x21c7'),
    ('seg_0AB9_04.asm', '219A', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '219E', 'cwde'),
    ('seg_0AB9_04.asm', '219F', 'cdq'),
    ('seg_0AB9_04.asm', '21A0', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '21A2', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '21A4', 'cmp ax, 0x1c'),
    ('seg_0AB9_04.asm', '21A7', 'mov al, 0'),
    ('seg_0AB9_04.asm', '21A9', 'jle 0x21ac'),
    ('seg_0AB9_04.asm', '21AB', 'inc ax'),
    ('seg_0AB9_04.asm', '21AC', 'cwde'),
    ('seg_0AB9_04.asm', '21AD', 'mov di, ax'),
    ('seg_0AB9_04.asm', '21AF', 'mov al, byte ptr [di + 0xa12]'),
    ('seg_0AB9_04.asm', '21B3', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '21B5', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '21B7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '21BA', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_04.asm', '21BD', 'cwde'),
    ('seg_0AB9_04.asm', '21BE', 'cdq'),
    ('seg_0AB9_04.asm', '21BF', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '21C1', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '21C3', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '21C5', 'jle 0x21cb'),
    ('seg_0AB9_04.asm', '21C7', 'mov al, 0'),
    ('seg_0AB9_04.asm', '21C9', 'jmp 0x21cd'),
    ('seg_0AB9_04.asm', '21CB', 'mov al, 1'),
    ('seg_0AB9_04.asm', '21CD', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '21D0', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '21D3', 'leave'),
    ('seg_0AB9_04.asm', '21D4', 'retf 4'),
    ('seg_0AB9_04.asm', '2304', 'enter 2, 0'),
    ('seg_0AB9_04.asm', '2308', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '230B', 'push es'),
    ('seg_0AB9_04.asm', '230C', 'push di'),
    ('seg_0AB9_04.asm', '230D', 'push cs'),
    ('seg_0AB9_04.asm', '230E', 'call 0x1cbb'),
    ('seg_0AB9_04.asm', '2311', 'cwde'),
    ('seg_0AB9_04.asm', '2312', 'mov di, ax'),
    ('seg_0AB9_04.asm', '2314', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_04.asm', '2318', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '231A', 'add ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '231D', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_04.asm', '2320', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2323', 'leave'),
    ('seg_0AB9_04.asm', '2324', 'retf 6'),
]
TABLES_SHA = 'd505b897aa01fd610d7dc7fe9ee76c35246ed1e1289798ac04bc1c45acb9b4ff'      # DS:A338, A339, 0D56, 0D57, 0A12, 0A13
FUZZ = [(1, 100), (2, 100), (3, 100)]
NAMES = list(ORACLE.ENTRIES)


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
    return b''.join(ORACLE.T256.data_bytes(lo, hi) for lo, hi in ORACLE.TABLES)


def table_problems(raw=None, model=MODEL):
    """The data tables the routines index against the model's constants."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the tables at DS:A338, 0D56 and 0A12 changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.LIMIT):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


def word_count(name):
    far = ORACLE.ENTRIES[name][1] and name not in ('1C7E', '20C5')
    return (ORACLE.ENTRIES[name][2] - (4 if far else 0)) // 2


def random_case(rng):
    name = rng.choice(NAMES)
    record = bytearray(rng.choice([0, 1, 2, 5, 0x20, 0x21, 0x7F, 0x80, 0xFF, rng.randrange(256)]) for _ in range(32))
    record[7] = rng.choice([0, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE] = rng.randrange(0, 3)
    record[0xF] = 0
    g = {'D09F': rng.choice([0, 11, 12, rng.randrange(256)]), 'D0AC': rng.choice([0, 1, 0x7F, 0x80, 0xFF, rng.randrange(256)]),
         'D0AE': rng.choice([0, 1, 5, 0x7F, 0xFF, 0x100, 0xFFFF, rng.randrange(65536)]), 'CF46': rng.choice([0, rng.randrange(65536)]),
         'CF53': rng.choice([0, 1])}
    if rng.random() < 0.3:
        record[8:10] = record[0:2]                     # the equal words of `1F99`
    if rng.random() < 0.3:
        g['CF46'] = record[0] + 256 * record[1]        # the word of `1FB6`
    if rng.random() < 0.3:
        g['D09F'] = record[7]                          # the actor of `1F0C`
    table_a = bytes(rng.randrange(256) for _ in range(64))
    table_b = bytes(rng.randrange(256) for _ in range(64))
    args = [rng.choice([0, 1, 0x20, 0x2105, 0xFF, 0x1900, 0x2102, 0x0521, rng.randrange(65536)]) for _ in range(word_count(name))]
    if rng.random() < 0.6:                              # near the thresholds the routines compare with
        edge = [0, 1, 2, 3, 4, 5, 6, 24, 25, 26, 32, 33, 34, 0x1B, 0x1C, 0x1D, 127, 128]
        signed = lambda: rng.choice(edge) * rng.choice([1, -1]) & 0xFF
        if name in ('207F', '20C5', '20F5', '2129'):
            args = [(signed() << 8) + signed()]
        elif name == '215D':
            record[0xE] = rng.randrange(0, 4)
            table_a = bytes(rng.randrange(0, 17) if i % 8 == 6 else rng.randrange(256) for i in range(64))
            reach = table_a[(record[0xE] * 8 + 6) & 0xFFFF] + 12
            record[1] = rng.choice([reach - 1, reach, reach + 1, 0x1C, 0x1D, 0x1B, 0x1C + reach]) * rng.choice([1, -1]) & 0xFF
            record[0] = rng.choice([1, 2, 3, 4, 5]) * rng.choice([1, -1]) & 0xFF
        elif name in ('1FD3', '2029'):
            args = [rng.choice([0, 1, 5, 20, 100, 0xFFFF, rng.randrange(256)])]
            g['CF46'] = rng.randrange(256) << 8
            record[1] = signed()
        elif name == '1E71':
            return name, args, bytes(record), g, table_a, table_b, [rng.choice([0, 1, 0x100, 0x1FF, 0xFF01])]
    return name, args, bytes(record), g, table_a, table_b, [rng.randrange(2)]


GEOMETRY = []


def machine(name, args, record, g, table_a, table_b, draws):
    if not GEOMETRY:
        GEOMETRY.append(ORACLE.Geometry())
    return GEOMETRY[0].run(name, args, record, globals_={**g, 'D7BA': 0, 'D7BE': 0}, table_a=table_a, table_b=table_b, draws=draws)


def region(raw):
    """The nonzero bytes of the region `DS:CD02 ... ` as {offset: byte}."""
    return {i: b for i, b in enumerate(raw) if b}


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls: the value, the draws asked, the bytes `1C7E` wrote, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED + EXTRA] + boundary_cases()
    problems = []
    for name, args, record, g, table_a, table_b, draws in cases:
        want = machine(name, args, record, g, table_a, table_b, draws)
        try:
            value, asked, wrote = model.rule(name, args, record, g, table_a, table_b, draws)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        got = want.get('ax', 0) if name in model.WORD else want.get('ax', 0) & 0xFF
        if name == '1C7E':
            got, value = (region(want['cd02']) if 'cd02' in want else None), {k: v for k, v in wrote.items() if v}
        if 'error' in want or got != value or want['draws'] != asked or not want['balanced']:
            problems.append(f'{name} {args} record {record[:16].hex()}: the routine gives {got} (draws {want.get("draws")}), the rule {value} (draws {asked})')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


def rec(**fields):
    """A scene record of 32 bytes with the given fields (`b0`, `b1`, `b7`, `w8`, `we`)."""
    raw = bytearray(32)
    for k, v in fields.items():
        if k[0] == 'b':
            raw[int(k[1:], 16)] = v & 0xFF
        else:
            raw[int(k[1:], 16):int(k[1:], 16) + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return bytes(raw)


G = {'D09F': 3, 'D0AC': 0, 'D0AE': 0, 'CF46': 0, 'CF53': 0}
TA = bytes([0, 0, 0, 0, 0, 0, 10, 0]) * 8
TB = bytes(range(0, 120))
NAMED = [   # (name, routine, args, record, globals, table_a, table_b, draws)
    ('the side: scene index below 12', '1CBB', [], rec(b7=11), G, TA, TB, []),
    ('the side: scene index 12 and above', '1CBB', [], rec(b7=12), G, TA, TB, []),
    ('the actor D09F below 12', '1CD6', [], rec(), G, TA, TB, []),
    ('the actor D09F 12 or above', '1CD6', [], rec(), {**G, 'D09F': 12}, TA, TB, []),
    ('the record and the actor on the same side', '1E4E', [], rec(b7=2), G, TA, TB, []),
    ('the record and the actor on different sides', '1E4E', [], rec(b7=14), G, TA, TB, []),
    ('1C7E sets the byte of the 22 records', '1C7E', [0x5A], rec(), G, TA, TB, []),
    ('the draw of a player: size 0x21 less the byte +8 of its row', '1E71', [], rec(we=1), G, TA, TB, [1]),
    ('the direction of a side before the ball passes the line', '1ECC', [], rec(b7=2), G, TA, TB, []),
    ('the direction of a side after the ball passes the line', '1ECC', [], rec(b7=2), {**G, 'D0AE': 5}, TA, TB, []),
    ('the direction with a negative signed byte D0AC', '1ECC', [], rec(b7=2), {**G, 'D0AC': 0xF0, 'D0AE': 0}, TA, TB, []),
    ('the actor is the record and the flag CF53 is 0', '1F0C', [], rec(b7=3), G, TA, TB, []),
    ('the actor is the record but CF53 is not 0', '1F0C', [], rec(b7=3), {**G, 'CF53': 1}, TA, TB, []),
    ('the record is behind (the direction times the byte +1 negative)', '1F33', [], rec(b7=2, b1=0xF0), G, TA, TB, []),
    ('the point is turned with the direction', '1F5E', [0x0305], rec(b7=20), G, TA, TB, []),
    ('the words +0 and +8 equal', '1F99', [], rec(w0=300, w8=300), G, TA, TB, []),
    ('the word +0 is CF46', '1FB6', [], rec(w0=300), {**G, 'CF46': 300}, TA, TB, []),
    ('the word +0 is not CF46', '1FB6', [], rec(w0=300), {**G, 'CF46': 301}, TA, TB, []),
    ('the reach is shorter than the distance (1FD3)', '1FD3', [100], rec(b7=2, b1=5), {**G, 'CF46': 20 << 8}, TA, TB, []),
    ('the reach is longer than the distance (2029)', '2029', [100], rec(b7=2, b1=5), {**G, 'CF46': 20 << 8}, TA, TB, []),
    ('a point beyond 33 along and within 2 across, against the direction (207F)', '207F', [0xDF01], rec(b7=2), G, TA, TB, []),
    ('a point in the box: 25 along and 5 across (20C5)', '20C5', [0x1905], rec(), G, TA, TB, []),
    ('a point in the box, against the direction (20F5)', '20F5', [0xE702], rec(b7=2), G, TA, TB, []),
    ('a point in the box, along the direction (2129)', '2129', [0x1902], rec(b7=2), G, TA, TB, []),
    ('the near limit applies to a small distance (215D)', '215D', [], rec(b7=2, b0=2, b1=0x20), G, TA, TB, []),
    ('the far limit applies beyond 28 (215D)', '215D', [], rec(b7=2, b0=4, b1=0x1D), G, TA, TB, []),
    ('the slot base of a side plus the offset (2304)', '2304', [5], rec(b7=2), G, TA, TB, []),
    ('the slot base of the other side (2304)', '2304', [5], rec(b7=14), G, TA, TB, []),
]
EXTRA = [   # more calls checked with the rest but not kept in the record (it is immutable): boundaries
    ('the draw answer is a word: only its low byte is the result', '1E71', [], rec(we=1), G, TA, TB, [0x100]),
    ('the draw answer 0x1FF has the low byte 0xFF', '1E71', [], rec(we=1), G, TA, TB, [0x1FF]),
    ('the draw size is 0x21 less the signed byte', '1E71', [], rec(we=2), G, TA, bytes([0] * 38 + [0xF0] + [0] * 80), [1]),
]


def boundary_cases():
    """The thresholds of the point tests and of `215D`, each side of them, for both directions (the scene index 2 and 14)."""
    cases = []
    for name in ('207F', '20C5', '20F5', '2129'):
        for along in (0, 24, 25, 26, 32, 33, 34):
            for across in (0, 1, 2, 3, 5, 6):
                for sign_a, sign_c in ((1, 1), (-1, 1), (1, -1)):
                    for index in (2, 14):
                        if name == '20C5' and index == 14:
                            continue
                        point = ((sign_a * along & 0xFF) << 8) + (sign_c * across & 0xFF)
                        cases.append((name, [point], rec(b7=index), G, TA, TB, [0]))
    table = b''.join(bytes([0, 0, 0, 0, 0, 0, 1 + 4 * row, 0]) for row in range(4))      # the rows' byte +6: the reach is 13, 17, 21, 25
    for index in (2, 14):
        for row in range(4):
            for along in (12 + 4 * row, 13 + 4 * row, 14 + 4 * row, 27, 28, 29):
                for across in (1, 2, 3, 4, 5):
                    for sign in (1, -1):
                        cases.append(('215D', [], rec(b7=index, b0=across, b1=sign * along, we=row), G, table, TB, [0]))
    for index in (2, 14):                                       # `1F33`: a byte +1 of 0 is not behind
        for ahead in (-1, 0, 1):
            cases.append(('1F33', [], rec(b7=index, b1=ahead), G, TA, TB, [0]))
    for name in ('1FD3', '2029'):                               # the equalities of the reach and the distance
        for index in (2, 14):
            for ahead in (-3, 0, 3):
                for high in (-3, 0, 3):
                    for w in range(0, 9):
                        cases.append((name, [w], rec(b7=index, b1=ahead), {**G, 'CF46': (high & 0xFF) << 8}, TA, TB, [0]))
    return [c for c in cases]


def named_problems(named=None, model=MODEL):
    problems = []
    for name, routine, args, record, g, table_a, table_b, draws in (NAMED if named is None else named):
        want = machine(routine, args, record, g, table_a, table_b, draws)
        value, asked, wrote = model.rule(routine, args, record, g, table_a, table_b, draws)
        got = want['ax'] if routine in model.WORD else want['ax'] & 0xFF
        if routine == '1C7E':
            got, value = region(want['cd02']), {k: v for k, v in wrote.items() if v}
        if got != value or want['draws'] != asked:
            problems.append(f'{name}: the routine gives {got}, the rule {value}')
    return problems


def build_record():
    rows = []
    for name, routine, args, record, g, table_a, table_b, draws in NAMED:
        out = machine(routine, args, record, g, table_a, table_b, draws)
        rows.append({'claim': name, 'routine': routine, 'args': args, 'value': (sorted(region(out['cd02']).items()) if routine == '1C7E' else out['ax'] if routine in MODEL.WORD else out['ax'] & 0xFF),
                     'draws': out['draws'], 'balanced': out['balanced']})
    return {'task': 'T265', 'what': 'the values of the routines 0AB9:1C7E ... 2304 run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]}, the routine gives {new["value"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T265 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
