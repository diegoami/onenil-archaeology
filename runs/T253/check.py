#!/usr/bin/env python3
"""T253: the DOS layer's call (26B8:00A7), number text (24BC:0802 with 26C9:190A), drive question (24BC:0784) and report table (24BC:0E82), and the `File access denied` bars of a read-only drive with the retry question (232A:1194) run to its end (F249).

    python3 runs/T253/check.py --check            the listing (committed); the record of the runs (the bottom row after each key, digests) against the model
    python3 runs/T253/check.py --record DIR DIR2  write readonly-r0001.json from the two runs (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions of the DOS call (`26B8:00A7` -> `00B2`, Turbo Pascal's MsDos/Intr), the number text (`0802`, `190A`, `1827`, `0B6D`), the drive question
(`0784`), the report (`0E82-0EB9`, `0EE2-0F20`, `0FA8-0FD3`), the two start-up reads (`232A:0008`, `005E`) and the retry question (`232A:1194`); the report's table is read from the listing's strings.
2. The model: `intr_registers` (the record's order), `str_long` (Str(n:w, s) with a maximum length), `error_text(code)`, `drive_answer(key)`, `retry_answer(key)`.
3. The runs (runs/T253/run.py: the game folder mounted read-only): the bottom row after each key and a screenshot; every text is the model's.
Records hold the bottom row's text, the keys and digests (rule 13, 14); the screenshots are rendered screens (committed).
"""
import argparse
import ast
import functools
import hashlib
import importlib.util
import itertools
import json
import re
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    """A task's checker, loaded once per process (a test run that loads it for its own tests shares it)."""
    key = f't{task}_check'
    if path is None and key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if path is None:
        sys.modules[key] = mod
    return mod


T189 = _load(189)
LISTING = T189.listing
DS = T189.DS
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'readonly-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_26B8_01.asm', '00A7', 'pop si'),
    ('seg_26B8_01.asm', '00A8', 'pop dx'),
    ('seg_26B8_01.asm', '00A9', 'pop cx'),
    ('seg_26B8_01.asm', '00AA', 'pop bx'),
    ('seg_26B8_01.asm', '00AB', 'mov al, 0x21'),
    ('seg_26B8_01.asm', '00AD', 'push ax'),
    ('seg_26B8_01.asm', '00AE', 'push bx'),
    ('seg_26B8_01.asm', '00AF', 'push cx'),
    ('seg_26B8_01.asm', '00B0', 'push dx'),
    ('seg_26B8_01.asm', '00B1', 'push si'),
    ('seg_26B8_01.asm', '00B2', 'push bp'),
    ('seg_26B8_01.asm', '00B3', 'push ds'),
    ('seg_26B8_01.asm', '00B4', 'mov bp, sp'),
    ('seg_26B8_01.asm', '00B6', 'push word ptr cs:[0xe1]'),
    ('seg_26B8_01.asm', '00BB', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_26B8_01.asm', '00BE', 'mov byte ptr cs:[0xe2], al'),
    ('seg_26B8_01.asm', '00C2', 'lds si, ptr [bp + 8]'),
    ('seg_26B8_01.asm', '00C5', 'cld'),
    ('seg_26B8_01.asm', '00C6', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00C7', 'push ax'),
    ('seg_26B8_01.asm', '00C8', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00C9', 'mov bx, ax'),
    ('seg_26B8_01.asm', '00CB', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00CC', 'mov cx, ax'),
    ('seg_26B8_01.asm', '00CE', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00CF', 'mov dx, ax'),
    ('seg_26B8_01.asm', '00D1', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00D2', 'mov bp, ax'),
    ('seg_26B8_01.asm', '00D4', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00D5', 'push ax'),
    ('seg_26B8_01.asm', '00D6', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00D7', 'mov di, ax'),
    ('seg_26B8_01.asm', '00D9', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00DA', 'push ax'),
    ('seg_26B8_01.asm', '00DB', 'lodsw ax, word ptr [si]'),
    ('seg_26B8_01.asm', '00DC', 'mov es, ax'),
    ('seg_26B8_01.asm', '00DE', 'pop ds'),
    ('seg_26B8_01.asm', '00DF', 'pop si'),
    ('seg_26B8_01.asm', '00E0', 'pop ax'),
    ('seg_26B8_01.asm', '00E1', 'int 0'),
    ('seg_26B8_01.asm', '00E3', 'pushf'),
    ('seg_26B8_01.asm', '00E4', 'push es'),
    ('seg_26B8_01.asm', '00E5', 'push di'),
    ('seg_26B8_01.asm', '00E6', 'push bp'),
    ('seg_26B8_01.asm', '00E7', 'mov bp, sp'),
    ('seg_26B8_01.asm', '00E9', 'les di, ptr [bp + 0x12]'),
    ('seg_26B8_01.asm', '00EC', 'cld'),
    ('seg_26B8_01.asm', '00ED', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00EE', 'mov ax, bx'),
    ('seg_26B8_01.asm', '00F0', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00F1', 'mov ax, cx'),
    ('seg_26B8_01.asm', '00F3', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00F4', 'mov ax, dx'),
    ('seg_26B8_01.asm', '00F6', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00F7', 'pop ax'),
    ('seg_26B8_01.asm', '00F8', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00F9', 'mov ax, si'),
    ('seg_26B8_01.asm', '00FB', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00FC', 'pop ax'),
    ('seg_26B8_01.asm', '00FD', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '00FE', 'mov ax, ds'),
    ('seg_26B8_01.asm', '0100', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '0101', 'pop ax'),
    ('seg_26B8_01.asm', '0102', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '0103', 'pop ax'),
    ('seg_26B8_01.asm', '0104', 'stosw word ptr es:[di], ax'),
    ('seg_26B8_01.asm', '0105', 'pop word ptr cs:[0xe1]'),
    ('seg_26B8_01.asm', '010A', 'pop ds'),
    ('seg_26B8_01.asm', '010B', 'pop bp'),
    ('seg_26B8_01.asm', '010C', 'retf 6'),
    ('seg_24BC_01.asm', '0784', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '0788', 'mov bx, ss'),
    ('seg_24BC_01.asm', '078A', 'mov es, bx'),
    ('seg_24BC_01.asm', '078C', 'mov bx, ds'),
    ('seg_24BC_01.asm', '078E', 'cld'),
    ('seg_24BC_01.asm', '078F', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0792', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0795', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0796', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '0798', 'jb 0x79c'),
    ('seg_24BC_01.asm', '079A', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '079C', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '079D', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '079E', 'xor ch, ch'),
    ('seg_24BC_01.asm', '07A0', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '07A2', 'mov ds, bx'),
    ('seg_24BC_01.asm', '07A4', 'push cs'),
    ('seg_24BC_01.asm', '07A5', 'call 0x568'),
    ('seg_24BC_01.asm', '07A8', 'mov al, byte ptr [0xa335]'),
    ('seg_24BC_01.asm', '07AB', 'push ax'),
    ('seg_24BC_01.asm', '07AC', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '07B0', 'push ss'),
    ('seg_24BC_01.asm', '07B1', 'push di'),
    ('seg_24BC_01.asm', '07B2', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '07B5', 'push ss'),
    ('seg_24BC_01.asm', '07B6', 'push di'),
    ('seg_24BC_01.asm', '07B7', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '07BC', 'mov di, 0x77c'),
    ('seg_24BC_01.asm', '07BF', 'push cs'),
    ('seg_24BC_01.asm', '07C0', 'push di'),
    ('seg_24BC_01.asm', '07C1', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '07C6', 'call 0x5c8'),
    ('seg_24BC_01.asm', '07C9', 'push cs'),
    ('seg_24BC_01.asm', '07CA', 'call 0xc17'),
    ('seg_24BC_01.asm', '07CD', 'mov al, byte ptr [0xde88]'),
    ('seg_24BC_01.asm', '07D0', 'cmp al, 1'),
    ('seg_24BC_01.asm', '07D2', 'je 0x7e4'),
    ('seg_24BC_01.asm', '07D4', 'cmp al, 0x4e'),
    ('seg_24BC_01.asm', '07D6', 'je 0x7e4'),
    ('seg_24BC_01.asm', '07D8', 'cmp al, 0x59'),
    ('seg_24BC_01.asm', '07DA', 'je 0x7e4'),
    ('seg_24BC_01.asm', '07DC', 'cmp al, 0x6e'),
    ('seg_24BC_01.asm', '07DE', 'je 0x7e4'),
    ('seg_24BC_01.asm', '07E0', 'cmp al, 0x79'),
    ('seg_24BC_01.asm', '07E2', 'jne 0x7c9'),
    ('seg_24BC_01.asm', '07E4', 'mov al, byte ptr [0xde88]'),
    ('seg_24BC_01.asm', '07E7', 'push ax'),
    ('seg_24BC_01.asm', '07E8', 'call far 26C9:1986'),
    ('seg_24BC_01.asm', '07ED', 'cmp al, 0x59'),
    ('seg_24BC_01.asm', '07EF', 'mov al, 0'),
    ('seg_24BC_01.asm', '07F1', 'jne 0x7f4'),
    ('seg_24BC_01.asm', '07F3', 'inc ax'),
    ('seg_24BC_01.asm', '07F4', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_01.asm', '07F7', 'push cs'),
    ('seg_24BC_01.asm', '07F8', 'call 0x598'),
    ('seg_24BC_01.asm', '07FB', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_01.asm', '07FE', 'leave'),
    ('seg_24BC_01.asm', '07FF', 'retf 4'),
    ('seg_24BC_01.asm', '0802', 'enter 0x10, 0'),
    ('seg_24BC_01.asm', '0806', 'push word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0809', 'push word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '080C', 'push 0'),
    ('seg_24BC_01.asm', '080E', 'lea di, [bp - 0x10]'),
    ('seg_24BC_01.asm', '0811', 'push ss'),
    ('seg_24BC_01.asm', '0812', 'push di'),
    ('seg_24BC_01.asm', '0813', 'push 0xf'),
    ('seg_24BC_01.asm', '0815', 'call far 26C9:190A'),
    ('seg_24BC_01.asm', '081A', 'lea di, [bp - 0x10]'),
    ('seg_24BC_01.asm', '081D', 'push ss'),
    ('seg_24BC_01.asm', '081E', 'push di'),
    ('seg_24BC_01.asm', '081F', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0822', 'push es'),
    ('seg_24BC_01.asm', '0823', 'push di'),
    ('seg_24BC_01.asm', '0824', 'push 0xf'),
    ('seg_24BC_01.asm', '0826', 'call far 26C9:0B6D'),
    ('seg_24BC_01.asm', '082B', 'leave'),
    ('seg_24BC_01.asm', '082C', 'retf 4'),
    ('seg_24BC_01.asm', '05C8', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '05CC', 'mov bx, ss'),
    ('seg_24BC_01.asm', '05CE', 'mov es, bx'),
    ('seg_24BC_01.asm', '05D0', 'mov bx, ds'),
    ('seg_24BC_01.asm', '05D2', 'cld'),
    ('seg_24BC_01.asm', '05D3', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '05D6', 'lds si, ptr [bp + 4]'),
    ('seg_24BC_01.asm', '05D9', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '05DA', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '05DC', 'jb 0x5e0'),
    ('seg_24BC_01.asm', '05DE', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '05E0', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '05E1', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '05E2', 'xor ch, ch'),
    ('seg_24BC_01.asm', '05E4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '05E6', 'mov ds, bx'),
    ('seg_24BC_01.asm', '05E8', 'cmp byte ptr [0xe0de], 0'),
    ('seg_24BC_01.asm', '05ED', 'je 0x612'),
    ('seg_24BC_01.asm', '05EF', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '05F3', 'push ss'),
    ('seg_24BC_01.asm', '05F4', 'push di'),
    ('seg_24BC_01.asm', '05F5', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '05F8', 'push ss'),
    ('seg_24BC_01.asm', '05F9', 'push di'),
    ('seg_24BC_01.asm', '05FA', 'mov al, byte ptr [0xe0dc]'),
    ('seg_24BC_01.asm', '05FD', 'push ax'),
    ('seg_24BC_01.asm', '05FE', 'push cs'),
    ('seg_24BC_01.asm', '05FF', 'call 0x98'),
    ('seg_24BC_01.asm', '0602', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0605', 'xor ah, ah'),
    ('seg_24BC_01.asm', '0607', 'push ax'),
    ('seg_24BC_01.asm', '0608', 'push word ptr [0xde82]'),
    ('seg_24BC_01.asm', '060C', 'push cs'),
    ('seg_24BC_01.asm', '060D', 'call 0x2b2'),
    ('seg_24BC_01.asm', '0610', 'jmp 0x633'),
    ('seg_24BC_01.asm', '0612', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0616', 'push ss'),
    ('seg_24BC_01.asm', '0617', 'push di'),
    ('seg_24BC_01.asm', '0618', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '061B', 'push ss'),
    ('seg_24BC_01.asm', '061C', 'push di'),
    ('seg_24BC_01.asm', '061D', 'mov al, byte ptr [0xe0dc]'),
    ('seg_24BC_01.asm', '0620', 'push ax'),
    ('seg_24BC_01.asm', '0621', 'push cs'),
    ('seg_24BC_01.asm', '0622', 'call 0xe4'),
    ('seg_24BC_01.asm', '0625', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0628', 'xor ah, ah'),
    ('seg_24BC_01.asm', '062A', 'push ax'),
    ('seg_24BC_01.asm', '062B', 'push word ptr [0xde82]'),
    ('seg_24BC_01.asm', '062F', 'push cs'),
    ('seg_24BC_01.asm', '0630', 'call 0x2b2'),
    ('seg_24BC_01.asm', '0633', 'leave'),
    ('seg_24BC_01.asm', '0634', 'ret 6'),
    ('seg_26C9_03.asm', '190A', 'push bp'),
    ('seg_26C9_03.asm', '190B', 'mov bp, sp'),
    ('seg_26C9_03.asm', '190D', 'sub sp, 0x20'),
    ('seg_26C9_03.asm', '1910', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_26C9_03.asm', '1913', 'mov dx, word ptr [bp + 0x10]'),
    ('seg_26C9_03.asm', '1916', 'lea di, [bp]'),
    ('seg_26C9_03.asm', '1919', 'push ss'),
    ('seg_26C9_03.asm', '191A', 'pop es'),
    ('seg_26C9_03.asm', '191B', 'call 0x1827'),
    ('seg_26C9_03.asm', '191E', 'push ds'),
    ('seg_26C9_03.asm', '191F', 'mov si, di'),
    ('seg_26C9_03.asm', '1921', 'push ss'),
    ('seg_26C9_03.asm', '1922', 'pop ds'),
    ('seg_26C9_03.asm', '1923', 'les di, ptr [bp + 8]'),
    ('seg_26C9_03.asm', '1926', 'mov dx, word ptr [bp + 6]'),
    ('seg_26C9_03.asm', '1929', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_26C9_03.asm', '192C', 'cmp ax, dx'),
    ('seg_26C9_03.asm', '192E', 'jle 0x1932'),
    ('seg_26C9_03.asm', '1930', 'mov ax, dx'),
    ('seg_26C9_03.asm', '1932', 'cmp cx, dx'),
    ('seg_26C9_03.asm', '1934', 'jle 0x1938'),
    ('seg_26C9_03.asm', '1936', 'mov cx, dx'),
    ('seg_26C9_03.asm', '1938', 'cmp ax, cx'),
    ('seg_26C9_03.asm', '193A', 'jge 0x193e'),
    ('seg_26C9_03.asm', '193C', 'mov ax, cx'),
    ('seg_26C9_03.asm', '193E', 'cld'),
    ('seg_26C9_03.asm', '193F', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_03.asm', '1940', 'sub ax, cx'),
    ('seg_26C9_03.asm', '1942', 'je 0x194c'),
    ('seg_26C9_03.asm', '1944', 'push cx'),
    ('seg_26C9_03.asm', '1945', 'mov cx, ax'),
    ('seg_26C9_03.asm', '1947', 'mov al, 0x20'),
    ('seg_26C9_03.asm', '1949', 'rep stosb byte ptr es:[di], al'),
    ('seg_26C9_03.asm', '194B', 'pop cx'),
    ('seg_26C9_03.asm', '194C', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_03.asm', '194E', 'pop ds'),
    ('seg_26C9_03.asm', '194F', 'mov sp, bp'),
    ('seg_26C9_03.asm', '1951', 'pop bp'),
    ('seg_26C9_03.asm', '1952', 'retf 0xc'),
    ('seg_26C9_03.asm', '1827', 'mov cx, di'),
    ('seg_26C9_03.asm', '1829', 'mov si, 0xa'),
    ('seg_26C9_03.asm', '182C', 'mov bx, dx'),
    ('seg_26C9_03.asm', '182E', 'or bx, bx'),
    ('seg_26C9_03.asm', '1830', 'jns 0x1843'),
    ('seg_26C9_03.asm', '1832', 'neg bx'),
    ('seg_26C9_03.asm', '1834', 'neg ax'),
    ('seg_26C9_03.asm', '1836', 'sbb bx, 0'),
    ('seg_26C9_03.asm', '1839', 'call 0x1843'),
    ('seg_26C9_03.asm', '183C', 'dec di'),
    ('seg_26C9_03.asm', '183D', 'mov byte ptr es:[di], 0x2d'),
    ('seg_26C9_03.asm', '1841', 'inc cx'),
    ('seg_26C9_03.asm', '1842', 'ret'),
    ('seg_26C9_03.asm', '1843', 'xor dx, dx'),
    ('seg_26C9_03.asm', '1845', 'xchg bx, ax'),
    ('seg_26C9_03.asm', '1846', 'div si'),
    ('seg_26C9_03.asm', '1848', 'xchg bx, ax'),
    ('seg_26C9_03.asm', '1849', 'div si'),
    ('seg_26C9_03.asm', '184B', 'add dl, 0x30'),
    ('seg_26C9_03.asm', '184E', 'cmp dl, 0x3a'),
    ('seg_26C9_03.asm', '1851', 'jb 0x1856'),
    ('seg_26C9_03.asm', '1853', 'add dl, 7'),
    ('seg_26C9_03.asm', '1856', 'dec di'),
    ('seg_26C9_03.asm', '1857', 'mov byte ptr es:[di], dl'),
    ('seg_26C9_03.asm', '185A', 'mov dx, ax'),
    ('seg_26C9_03.asm', '185C', 'or dx, bx'),
    ('seg_26C9_03.asm', '185E', 'jne 0x1843'),
    ('seg_26C9_03.asm', '1860', 'sub cx, di'),
    ('seg_26C9_03.asm', '1862', 'ret'),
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
    ('seg_24BC_02.asm', '0E82', 'enter 0x252, 0'),
    ('seg_24BC_02.asm', '0E86', 'mov bx, ss'),
    ('seg_24BC_02.asm', '0E88', 'mov es, bx'),
    ('seg_24BC_02.asm', '0E8A', 'mov bx, ds'),
    ('seg_24BC_02.asm', '0E8C', 'cld'),
    ('seg_24BC_02.asm', '0E8D', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '0E90', 'lds si, ptr [bp + 8]'),
    ('seg_24BC_02.asm', '0E93', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_02.asm', '0E94', 'cmp al, 0x50'),
    ('seg_24BC_02.asm', '0E96', 'jb 0xe9a'),
    ('seg_24BC_02.asm', '0E98', 'mov al, 0x50'),
    ('seg_24BC_02.asm', '0E9A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_02.asm', '0E9B', 'xchg cx, ax'),
    ('seg_24BC_02.asm', '0E9C', 'xor ch, ch'),
    ('seg_24BC_02.asm', '0E9E', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_02.asm', '0EA0', 'mov ds, bx'),
    ('seg_24BC_02.asm', '0EA2', 'cmp byte ptr [0xa3f1], 0'),
    ('seg_24BC_02.asm', '0EA7', 'jne 0xeac'),
    ('seg_24BC_02.asm', '0EA9', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EAC', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '0EAF', 'cmp ax, 0'),
    ('seg_24BC_02.asm', '0EB2', 'je 0xeb9'),
    ('seg_24BC_02.asm', '0EB4', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '0EB7', 'jne 0xebc'),
    ('seg_24BC_02.asm', '0EB9', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EE2', 'cmp ax, 3'),
    ('seg_24BC_02.asm', '0EE5', 'jne 0xef3'),
    ('seg_24BC_02.asm', '0EE7', 'mov di, 0xd92'),
    ('seg_24BC_02.asm', '0EEA', 'push cs'),
    ('seg_24BC_02.asm', '0EEB', 'push di'),
    ('seg_24BC_02.asm', '0EEC', 'push cs'),
    ('seg_24BC_02.asm', '0EED', 'call 0x66f'),
    ('seg_24BC_02.asm', '0EF0', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EF3', 'cmp ax, 5'),
    ('seg_24BC_02.asm', '0EF6', 'jne 0xf04'),
    ('seg_24BC_02.asm', '0EF8', 'mov di, 0xda1'),
    ('seg_24BC_02.asm', '0EFB', 'push cs'),
    ('seg_24BC_02.asm', '0EFC', 'push di'),
    ('seg_24BC_02.asm', '0EFD', 'push cs'),
    ('seg_24BC_02.asm', '0EFE', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F01', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F04', 'cmp ax, 8'),
    ('seg_24BC_02.asm', '0F07', 'jne 0xf15'),
    ('seg_24BC_02.asm', '0F09', 'mov di, 0xdb4'),
    ('seg_24BC_02.asm', '0F0C', 'push cs'),
    ('seg_24BC_02.asm', '0F0D', 'push di'),
    ('seg_24BC_02.asm', '0F0E', 'push cs'),
    ('seg_24BC_02.asm', '0F0F', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F12', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F15', 'cmp ax, 0x25'),
    ('seg_24BC_02.asm', '0F18', 'jne 0xf26'),
    ('seg_24BC_02.asm', '0F1A', 'mov di, 0xdc6'),
    ('seg_24BC_02.asm', '0F1D', 'push cs'),
    ('seg_24BC_02.asm', '0F1E', 'push di'),
    ('seg_24BC_02.asm', '0F1F', 'push cs'),
    ('seg_24BC_02.asm', '0F20', 'call 0x66f'),
    ('seg_24BC_02.asm', '0FA8', 'lea di, [bp - 0x252]'),
    ('seg_24BC_02.asm', '0FAC', 'push ss'),
    ('seg_24BC_02.asm', '0FAD', 'push di'),
    ('seg_24BC_02.asm', '0FAE', 'mov di, 0xe77'),
    ('seg_24BC_02.asm', '0FB1', 'push cs'),
    ('seg_24BC_02.asm', '0FB2', 'push di'),
    ('seg_24BC_02.asm', '0FB3', 'call far 26C9:0B53'),
    ('seg_24BC_02.asm', '0FB8', 'lea di, [bp - 0x152]'),
    ('seg_24BC_02.asm', '0FBC', 'push ss'),
    ('seg_24BC_02.asm', '0FBD', 'push di'),
    ('seg_24BC_02.asm', '0FBE', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '0FC1', 'xor dx, dx'),
    ('seg_24BC_02.asm', '0FC3', 'push dx'),
    ('seg_24BC_02.asm', '0FC4', 'push ax'),
    ('seg_24BC_02.asm', '0FC5', 'push cs'),
    ('seg_24BC_02.asm', '0FC6', 'call 0x802'),
    ('seg_24BC_02.asm', '0FC9', 'call far 26C9:0BD2'),
    ('seg_24BC_02.asm', '0FCE', 'push cs'),
    ('seg_24BC_02.asm', '0FCF', 'call 0x66f'),
    ('seg_24BC_02.asm', '0FD2', 'leave'),
    ('seg_24BC_02.asm', '0FD3', 'retf 6'),
    ('seg_232A_01.asm', '0008', 'enter 0x1014, 0'),
    ('seg_232A_01.asm', '000C', 'mov di, 0'),
    ('seg_232A_01.asm', '000F', 'push cs'),
    ('seg_232A_01.asm', '0010', 'push di'),
    ('seg_232A_01.asm', '0011', 'lea di, [bp - 0x1014]'),
    ('seg_232A_01.asm', '0015', 'push ss'),
    ('seg_232A_01.asm', '0016', 'push di'),
    ('seg_232A_01.asm', '0017', 'push 0x1000'),
    ('seg_232A_01.asm', '001A', 'push cs'),
    ('seg_232A_01.asm', '001B', 'call 0x1284'),
    ('seg_232A_01.asm', '001E', 'or al, al'),
    ('seg_232A_01.asm', '0020', 'je 0x54'),
    ('seg_232A_01.asm', '0022', 'mov byte ptr [bp - 0x13], 0x11'),
    ('seg_232A_01.asm', '0026', 'mov byte ptr [bp - 0x14], 0'),
    ('seg_232A_01.asm', '002A', 'mov ax, ss'),
    ('seg_232A_01.asm', '002C', 'mov word ptr [bp - 4], ax'),
    ('seg_232A_01.asm', '002F', 'lea ax, [bp - 0x1014]'),
    ('seg_232A_01.asm', '0033', 'mov word ptr [bp - 0xc], ax'),
    ('seg_232A_01.asm', '0036', 'mov word ptr [bp - 0x10], 0x100'),
    ('seg_232A_01.asm', '003B', 'xor ax, ax'),
    ('seg_232A_01.asm', '003D', 'mov word ptr [bp - 0xe], ax'),
    ('seg_232A_01.asm', '0040', 'mov byte ptr [bp - 0x12], 0'),
    ('seg_232A_01.asm', '0044', 'mov byte ptr [bp - 0x11], 0x10'),
    ('seg_232A_01.asm', '0048', 'push 0x10'),
    ('seg_232A_01.asm', '004A', 'lea di, [bp - 0x14]'),
    ('seg_232A_01.asm', '004D', 'push ss'),
    ('seg_232A_01.asm', '004E', 'push di'),
    ('seg_232A_01.asm', '004F', 'call far 26B8:00B2'),
    ('seg_232A_01.asm', '0054', 'leave'),
    ('seg_232A_01.asm', '0055', 'ret'),
    ('seg_232A_01.asm', '005E', 'enter 0x300, 0'),
    ('seg_232A_01.asm', '0062', 'mov di, 0x56'),
    ('seg_232A_01.asm', '0065', 'push cs'),
    ('seg_232A_01.asm', '0066', 'push di'),
    ('seg_232A_01.asm', '0067', 'lea di, [bp - 0x300]'),
    ('seg_232A_01.asm', '006B', 'push ss'),
    ('seg_232A_01.asm', '006C', 'push di'),
    ('seg_232A_01.asm', '006D', 'push 0x300'),
    ('seg_232A_01.asm', '0070', 'push cs'),
    ('seg_232A_01.asm', '0071', 'call 0x1284'),
    ('seg_232A_01.asm', '0074', 'or al, al'),
    ('seg_232A_01.asm', '0076', 'je 0x83'),
    ('seg_232A_01.asm', '0078', 'lea di, [bp - 0x2fd]'),
    ('seg_232A_01.asm', '007C', 'push ss'),
    ('seg_232A_01.asm', '007D', 'push di'),
    ('seg_232A_01.asm', '007E', 'call far 24BC:1AD5'),
    ('seg_232A_01.asm', '0083', 'leave'),
    ('seg_232A_01.asm', '0084', 'ret'),
    ('seg_232A_02.asm', '1194', 'enter 2, 0'),
    ('seg_232A_02.asm', '1198', 'cmp word ptr [0xdf02], 0'),
    ('seg_232A_02.asm', '119D', 'mov al, 0'),
    ('seg_232A_02.asm', '119F', 'je 0x11a2'),
    ('seg_232A_02.asm', '11A1', 'inc ax'),
    ('seg_232A_02.asm', '11A2', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '11A5', 'cmp word ptr [0xdf02], 0'),
    ('seg_232A_02.asm', '11AA', 'jne 0x11ae'),
    ('seg_232A_02.asm', '11AC', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11AE', 'cmp word ptr [0xdf02], 0xff'),
    ('seg_232A_02.asm', '11B4', 'je 0x11c9'),
    ('seg_232A_02.asm', '11B6', 'mov di, 0x118a'),
    ('seg_232A_02.asm', '11B9', 'push cs'),
    ('seg_232A_02.asm', '11BA', 'push di'),
    ('seg_232A_02.asm', '11BB', 'push cs'),
    ('seg_232A_02.asm', '11BC', 'call 0x6e5'),
    ('seg_232A_02.asm', '11BF', 'or al, al'),
    ('seg_232A_02.asm', '11C1', 'je 0x11c9'),
    ('seg_232A_02.asm', '11C3', 'mov byte ptr [bp - 1], 1'),
    ('seg_232A_02.asm', '11C7', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11C9', 'cmp byte ptr [bp + 6], 0'),
    ('seg_232A_02.asm', '11CD', 'je 0x11d8'),
    ('seg_232A_02.asm', '11CF', 'xor ax, ax'),
    ('seg_232A_02.asm', '11D1', 'call far 26C9:0116'),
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
    ('seg_0000_01.asm', '000F', 'call far 232A:12C0'),
    ('seg_232A_02.asm', '12C0', 'push bp'),
    ('seg_232A_02.asm', '12C1', 'mov bp, sp'),
    ('seg_232A_02.asm', '12C3', 'mov ax, word ptr [0xde1e]'),
    ('seg_232A_02.asm', '12C6', 'mov dx, word ptr [0xde20]'),
    ('seg_232A_02.asm', '12CA', 'mov word ptr [0xdd58], ax'),
    ('seg_232A_02.asm', '12CD', 'mov word ptr [0xdd5a], dx'),
    ('seg_232A_02.asm', '12D1', 'mov ax, word ptr [0xde22]'),
    ('seg_232A_02.asm', '12D4', 'mov dx, word ptr [0xde24]'),
    ('seg_232A_02.asm', '12D8', 'mov word ptr [0xdd5c], ax'),
    ('seg_232A_02.asm', '12DB', 'mov word ptr [0xdd5e], dx'),
    ('seg_232A_02.asm', '12DF', 'mov di, 0xdd60'),
    ('seg_232A_02.asm', '12E2', 'push ds'),
    ('seg_232A_02.asm', '12E3', 'push di'),
    ('seg_232A_02.asm', '12E4', 'push 0xfa0'),
    ('seg_232A_02.asm', '12E7', 'call far 24BC:1485'),
    ('seg_232A_02.asm', '12EC', 'call 8'),
    ('seg_232A_02.asm', '12EF', 'call 0x5e'),
    ('seg_232A_02.asm', '12F2', 'leave'),
    ('seg_232A_02.asm', '12F3', 'retf'),
    ('seg_232A_02.asm', '1284', 'enter 0x52, 0'),
    ('seg_232A_02.asm', '1288', 'mov bx, ss'),
    ('seg_232A_02.asm', '128A', 'mov es, bx'),
    ('seg_232A_02.asm', '128C', 'mov bx, ds'),
    ('seg_232A_02.asm', '128E', 'cld'),
    ('seg_232A_02.asm', '128F', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '1292', 'lds si, ptr [bp + 0xc]'),
    ('seg_232A_02.asm', '1295', 'lodsb al, byte ptr [si]'),
    ('seg_232A_02.asm', '1296', 'cmp al, 0x50'),
    ('seg_232A_02.asm', '1298', 'jb 0x129c'),
    ('seg_232A_02.asm', '129A', 'mov al, 0x50'),
    ('seg_232A_02.asm', '129C', 'stosb byte ptr es:[di], al'),
    ('seg_232A_02.asm', '129D', 'xchg cx, ax'),
    ('seg_232A_02.asm', '129E', 'xor ch, ch'),
    ('seg_232A_02.asm', '12A0', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_02.asm', '12A2', 'mov ds, bx'),
    ('seg_232A_02.asm', '12A4', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '12A7', 'push ss'),
    ('seg_232A_02.asm', '12A8', 'push di'),
    ('seg_232A_02.asm', '12A9', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '12AC', 'push es'),
    ('seg_232A_02.asm', '12AD', 'push di'),
    ('seg_232A_02.asm', '12AE', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '12B1', 'call far 24BC:1389'),
    ('seg_232A_02.asm', '12B6', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '12B9', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '12BC', 'leave'),
    ('seg_232A_02.asm', '12BD', 'retf 0xa'),
    ('seg_24BC_03.asm', '1389', 'enter 0x152, 0'),
    ('seg_24BC_03.asm', '138D', 'mov bx, ss'),
    ('seg_24BC_03.asm', '138F', 'mov es, bx'),
    ('seg_24BC_03.asm', '1391', 'mov bx, ds'),
    ('seg_24BC_03.asm', '1393', 'cld'),
    ('seg_24BC_03.asm', '1394', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '1397', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_03.asm', '139A', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_03.asm', '139B', 'cmp al, 0x50'),
    ('seg_24BC_03.asm', '139D', 'jb 0x13a1'),
    ('seg_24BC_03.asm', '139F', 'mov al, 0x50'),
    ('seg_24BC_03.asm', '13A1', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_03.asm', '13A2', 'xchg cx, ax'),
    ('seg_24BC_03.asm', '13A3', 'xor ch, ch'),
    ('seg_24BC_03.asm', '13A5', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_03.asm', '13A7', 'mov ds, bx'),
    ('seg_24BC_03.asm', '13A9', 'mov byte ptr [bp - 1], 0'),
    ('seg_24BC_03.asm', '13AD', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '13B0', 'push ss'),
    ('seg_24BC_03.asm', '13B1', 'push di'),
    ('seg_24BC_03.asm', '13B2', 'push cs'),
    ('seg_24BC_03.asm', '13B3', 'call 0x1341'),
    ('seg_24BC_03.asm', '13B6', 'or al, al'),
    ('seg_24BC_03.asm', '13B8', 'je 0x13f3'),
    ('seg_24BC_03.asm', '1341', 'enter 0x52, 0'),
    ('seg_24BC_03.asm', '1345', 'mov bx, ss'),
    ('seg_24BC_03.asm', '1347', 'mov es, bx'),
    ('seg_24BC_03.asm', '1349', 'mov bx, ds'),
    ('seg_24BC_03.asm', '134B', 'cld'),
    ('seg_24BC_03.asm', '134C', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '134F', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_03.asm', '1352', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_03.asm', '1353', 'cmp al, 0x50'),
    ('seg_24BC_03.asm', '1355', 'jb 0x1359'),
    ('seg_24BC_03.asm', '1357', 'mov al, 0x50'),
    ('seg_24BC_03.asm', '1359', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_03.asm', '135A', 'xchg cx, ax'),
    ('seg_24BC_03.asm', '135B', 'xor ch, ch'),
    ('seg_24BC_03.asm', '135D', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_03.asm', '135F', 'mov ds, bx'),
    ('seg_24BC_03.asm', '1361', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '1364', 'push ss'),
    ('seg_24BC_03.asm', '1365', 'push di'),
    ('seg_24BC_03.asm', '1366', 'push 0x3d02'),
    ('seg_24BC_03.asm', '1369', 'call 0x10a4'),
    ('seg_24BC_03.asm', '136C', 'cmp word ptr [0xdf02], 0'),
    ('seg_24BC_03.asm', '1371', 'mov al, 0'),
    ('seg_24BC_03.asm', '1373', 'jne 0x1376'),
    ('seg_24BC_03.asm', '1375', 'inc ax'),
    ('seg_24BC_03.asm', '1376', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_03.asm', '1379', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_03.asm', '137C', 'leave'),
    ('seg_24BC_03.asm', '137D', 'retf 4'),
]

LINE = re.compile(r'^([0-9A-F]{4}) +((?:[0-9A-F]{2} )*) *(.*)$')
REGISTERS = ['ax', 'bx', 'cx', 'dx', 'bp', 'si', 'di', 'ds', 'es', 'flags']    # 26B8:00C6-00DC (the loads) and 00ED-0104 (the stores): the record of `Intr`/`MsDos`
INT_DOS, INT_AT = 0x21, 0xE2                                                   # 26B8:00AB (mov al, 0x21) and 00BE-00C1 (mov cs:[0xe2], al: the operand of the `int` at 00E1)
DRIVE_ATTRIBUTE = 14                                                           # DS:A335 (07A8: mov al, [0xa335]; the attribute pushed for 05C8)
MAX_TEXT = 0x50                                                                # 0E82 cuts a name and 0066F a text to 0x50 characters
SILENT_CODES, NOT_FOUND = (0, 1), 2


def raw_lines(name):
    """Every line of a listing, data too: address -> text."""
    out = {}
    for ln in (CODE / name).read_text().splitlines():
        m = LINE.match(ln)
        if m:
            out[m.group(1)] = m.group(3).strip()
    return out


def pstr(name, addr):
    text = raw_lines(name).get(addr, '')
    m = re.fullmatch(r"pstr (.*)", text)
    return ast.literal_eval(m.group(1)) if m else None      # (both quote forms: the generator writes `%r`; T516)


def report_table():
    """The table of 24BC:0E82 read from the listing: up to the `lea` of the `Dos error` path, the string that `mov di, A` names before each `call 0x66f` (the report's bar) goes with the `cmp ax, N` before it."""
    code, table, want, addr = LISTING('seg_24BC_02.asm'), {}, None, None
    for a in sorted(code):
        t = code[a]
        if t == 'lea di, [bp - 0x252]':
            break
        m = re.fullmatch(r'cmp ax, (0x[0-9a-f]+|\d+)', t)
        if m:
            want = int(m.group(1), 0)
        m = re.fullmatch(r'mov di, (0x[0-9a-f]+)', t)
        if m:
            addr = f'{int(m.group(1), 16):04X}'
        if t == 'call 0x66f':
            assert want not in table
            table[want] = pstr('seg_24BC_02.asm', addr)
    return table


TABLE = {3: 'Path not found', 5: 'File access denied', 8: 'Not enough memory', 0x25: 'Write error', 0x64: 'Disk read error - read beyond end of file', 0x65: 'Disk is full',
         0x96: 'Disk is write-protected', 0x98: 'Device not ready', 0x99: 'Unknown command', 0x9C: 'Disk seek error', 0xA0: 'Device write fault', 0xA1: 'Device read fault'}
TEXTS = {0x0D87: ' not found', 0x0E77: 'Dos error ', 0x1080: 'Drive not ready : Retry disk access'}
OTHER_TEXTS = {('seg_232A_02.asm', '118A'): 'try again', ('seg_24BC_01.asm', '077C'): '? (Y/N)', ('seg_232A_01.asm', '0000'): '1-0.tfn', ('seg_232A_01.asm', '0056'): '1-0.pal'}
STARTUP_READS = ['1-0.tfn', '1-0.pal']                                          # 232A:12C0 calls the font's loader (12EC: call 8) and then the palette's (12EF: call 0x5e)


def listing_errors():
    errs, cache = [], {}
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for addr, text in TEXTS.items():
        if pstr('seg_24BC_02.asm', f'{addr:04X}') != text:
            errs.append(f'seg_24BC_02.asm {addr:04X}: {text}')
    for (name, addr), text in OTHER_TEXTS.items():
        if pstr(name, addr) != text:
            errs.append(f'{name} {addr}: {text}')
    if report_table() != {**TABLE, NOT_FOUND: TEXTS[0x0D87]}:
        errs.append('the report table')
    if DS.get(0xA335) != DRIVE_ATTRIBUTE:
        errs.append('DS:A335')
    if startup_reads() != STARTUP_READS:
        errs.append('the start-up reads')
    return errs


def startup_reads():
    """The files the game reads at its start, in order (0000:000F -> 232A:12C0 -> 12EC and 12EF): the loaders `232A:0008` (the name at `cs:0000`) and `232A:005E` (`cs:0056`), each through `232A:1284`
    (12B1: call 24BC:1389 -> 13B3: call 1341 -> 1366: push 0x3d02, DOS open for read and write)."""
    code = LISTING('seg_232A_02.asm')
    names = {0x0008: pstr('seg_232A_01.asm', '0000'), 0x005E: pstr('seg_232A_01.asm', '0056')}
    return [names[int(code[a].split()[1], 0)] for a in ('12EC', '12EF')]


def str_long(value, width, maxlen):
    """26C9:190A (`Str(value:width, s)` with a string of maximum length `maxlen`): 1827 makes the digits (a `-` first when the value is negative), the length is the larger of the width and of the digits'
    length, each cut to `maxlen` (192C-1938), the string is the spaces then the first digits' characters (193E-194C)."""
    digits = ('-' if value < 0 else '') + str(abs(value))
    count = min(len(digits), maxlen)
    total = max(min(width, maxlen), count)
    return ' ' * (total - count) + digits[:count]


WIDTH = int(LISTING('seg_24BC_01.asm')['080C'].split()[1], 0)           # 0802: push 0 (the width of `Str(n:0, s)`)
STRING_MAX = int(LISTING('seg_24BC_01.asm')['0813'].split()[1], 0)      # 0802: push 0xf (the string's maximum length)


def number_text(code):
    """24BC:0802(longint, var s): `Str(n:0, tmp)` then the string assigned to a string of 15 (0B6D)."""
    return str_long(code, WIDTH, STRING_MAX)[:STRING_MAX]


def error_text(code, name='', report_flag=True):
    """24BC:0E82(name, code) (F243): nothing when the flag DS:A3F1 is 0 (0EA2-0EA9) or for the codes 0 and 1 (0EAC-0EB9); `<name> not found` for 2 (the name cut to 0x50);
    the table's text for the listed codes; `Dos error <n>` for any other (0FA8-0FCF: `cs:0E77` and the number's text of 0802)."""
    if not report_flag or code in SILENT_CODES:
        return None
    if code == NOT_FOUND:
        return name[:MAX_TEXT] + TEXTS[0x0D87]
    if code in TABLE:
        return TABLE[code]
    return TEXTS[0x0E77] + number_text(code)


def bar_row(code, name=''):
    """24BC:066F (F243): `ERROR: ` and the text, cut to 0x50 characters (the screen's row is that text, centred)."""
    text = error_text(code, name)
    return None if text is None else ('ERROR: ' + text)[:MAX_TEXT]


def question_row(message):
    """232A:06E5 (F236): the question's row is the message, `? (Y/N)`, between spaces and the filler `■` to the 80 cells, the smaller share on the left."""
    body = f' {message}? (Y/N) '
    left = (80 - len(body)) // 2
    return '■' * left + body + '■' * (80 - len(body) - left)


def drive_row(message):
    """24BC:0784 (0784-07C6): the message cut to 0x50, then `? (Y/N)` (`cs:077C`, 0BD2), drawn by 05C8 (cut to 0x50, centred) in the attribute `DS:A335` (14) - not the red bar's."""
    return (message[:MAX_TEXT] + OTHER_TEXTS[('seg_24BC_01.asm', '077C')])[:MAX_TEXT]


def drive_answer(key):
    """24BC:0784 (07C9-07F4): a key is read until it is Escape (1), `N`, `Y`, `n` or `y` (07D0-07E2); the answer is 1 when the upper-cased key is `Y` (07E8-07F3), else 0."""
    if key not in (1, 0x4E, 0x59, 0x6E, 0x79):
        return None
    return 1 if key in (0x59, 0x79) else 0


def retry_answer(key, flag):
    """232A:1194 (F239 item 6): `y` tries again (1); `n` gives 0 when `flag` is 0 and ends the program when it is not (26C9:0116)."""
    if key == 'y':
        return 'again'
    return 'end' if flag else 0


# ---------------------------------------------------------------- the runs

KEYS = [None, 'space', 'space', 'y', 'space', 'y', 'space']          # the keys of the steps: the launch (no key), then the keys pressed
NAMES = ['00-bar-1', '01-bar-2', '02-title', '03-load-bar', '04-question', '05-retry-bar', '06-question-again']
SCREENS = [0, 0, 1, 2, 3, 2, 3]                                       # the screen each step shows: the two start-up bars, the title, the load's bar and the retry's, the question and the question again
CODE_DENIED = 5                                                     # DOS error 5: an open for read and write (3Dh, mode 2, F243) on a read-only drive


def expected_rows():
    bar, ask = bar_row(CODE_DENIED), question_row('try again')
    return [bar, bar, question_row('Do you want to load a saved game'), bar, ask, bar, ask]


SCREEN_SIZE = (720, 400)                             # the emulator's capture of the 80 x 25 text screen: width, height
CELL_W, CELL_H, BPP = 9, 16, 3                      # the screen is 720 x 400 of 3-byte pixels: 80 columns of 9 pixels, 25 rows of 16


@functools.lru_cache(maxsize=None)
def png_rows(data):
    """The pixel rows of a PNG of 8-bit colour type 2 without interlace: a list of bytes per row (the screenshots of the emulator are of this kind)."""
    pos, idat, ihdr = 8, b'', None
    while pos < len(data):
        n, kind = struct.unpack('>I4s', data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + n]
        if kind == b'IHDR':
            ihdr = struct.unpack('>IIBBBBB', chunk)
        elif kind == b'IDAT':
            idat += chunk
        pos += 12 + n
    width, height, depth, colour, _compression, _filter, interlace = ihdr
    if (depth, colour, interlace) != (8, 2, 0):
        raise ValueError('png')
    raw, stride, rows, prev, at = zlib.decompress(idat), width * BPP, [], bytearray(width * BPP), 0
    for _y in range(height):
        mode, line = raw[at], bytearray(raw[at + 1:at + 1 + stride])
        at += 1 + stride
        for x in range(stride):
            a = line[x - BPP] if x >= BPP else 0
            b = prev[x]
            c = prev[x - BPP] if x >= BPP else 0
            if mode == 1:
                line[x] = (line[x] + a) & 255
            elif mode == 2:
                line[x] = (line[x] + b) & 255
            elif mode == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif mode == 4:
                p = a + b - c
                distance = (abs(p - a), abs(p - b), abs(p - c))
                line[x] = (line[x] + (a, b, c)[min(range(3), key=distance.__getitem__)]) & 255
        rows.append(bytes(line))
        prev = line
    return rows


def png_size(data):
    """(width, height) from the PNG's IHDR."""
    return struct.unpack('>II', data[16:24])


def differing_cells(png_a, png_b):
    """The (row, column) cells whose pixels differ between two screenshots of the same size."""
    ra, rb = png_rows(png_a), png_rows(png_b)
    if len(ra) != len(rb) or any(len(x) != len(y) for x, y in zip(ra, rb)):
        return None
    cells = set()
    for y, (la, lb) in enumerate(zip(ra, rb)):
        for px, (u, v) in enumerate(zip(struct.iter_unpack('3B', la), struct.iter_unpack('3B', lb))):
            if u != v:
                cells.add((y // CELL_H, px // CELL_W))
    return cells


def blink_cells(row):
    """The cells of the key letters `Y/N` of a question's row: they blink, so two screenshots of the same screen may differ there and nowhere else."""
    if '(Y/N)' not in row:
        return set()
    return {(24, row.index('(Y/N)') + 1 + k) for k in range(3)}


def run_errors(rec, directory):
    errs = []
    if sorted(rec['runs']) != ['run1', 'run2']:
        return ['the runs']
    a, b = rec['runs']['run1'], rec['runs']['run2']
    strip = lambda r: {**r, 'steps': [{k: v for k, v in s.items() if k != 'sha256'} for s in r['steps']]}
    if strip(a) != strip(b):
        errs.append('the two runs differ')
    for name, run in rec['runs'].items():
        steps = run['steps']
        if [s['key'] for s in steps] != KEYS or [s['shot'] for s in steps] != NAMES:
            errs.append(f'{name}: the steps')
            continue
        for n, (s, row) in enumerate(zip(steps, expected_rows())):
            if s['bottom'] != row:
                errs.append(f'{name} step {n}: the bottom row')
        if run['last_key'] != 'n' or run['ended_with_code_0'] is not True:
            errs.append(f'{name}: the end')
    for name in ('run1', 'run2'):
        for shot, s in zip(NAMES, rec['runs'][name]['steps']):
            png = directory / name / f'{shot}.png'
            if not png.exists() or hashlib.sha256(png.read_bytes()).hexdigest() != s['sha256']:
                errs.append(f'{name}/{shot}.png: digest')
    for name in ('run1', 'run2'):
        for shot in NAMES:
            if png_size((directory / name / f'{shot}.png').read_bytes()) != SCREEN_SIZE:
                errs.append(f'{name}/{shot}.png: the size')
    if errs:
        return errs
    rows = expected_rows()

    def cells_between(x, y):
        return differing_cells((directory / x[0] / f'{x[1]}.png').read_bytes(), (directory / y[0] / f'{y[1]}.png').read_bytes())

    for n, shot in enumerate(NAMES):                      # a screen of the first run and of the second: the same but for the blinking letters of a question
        cells = cells_between(('run1', shot), ('run2', shot))
        if cells is None or not cells <= blink_cells(rows[n]):
            errs.append(f"{shot}: the two runs' screens differ outside the blinking letters")
    for i, j in itertools.combinations(range(len(NAMES)), 2):         # which steps show the same screen (SCREENS) and which do not
        cells = cells_between(('run1', NAMES[i]), ('run1', NAMES[j]))
        if cells is None:
            errs.append(f'{NAMES[i]} and {NAMES[j]}: the screens cannot be compared')
        elif SCREENS[i] == SCREENS[j]:
            if not cells <= blink_cells(rows[i]):
                errs.append(f'{NAMES[i]} and {NAMES[j]}: the screens should be the same')
        elif not cells:
            errs.append(f'{NAMES[i]} and {NAMES[j]}: the screens should differ')
    return errs


def make_record(run1, run2):
    runs = {}
    for name, d in (('run1', Path(run1)), ('run2', Path(run2))):
        runs[name] = json.loads((d / 'files.json').read_text())
    return {'task': 'T253', 'runs': runs}


def record_errors(rec, directory=HERE / 'run-r0001'):
    if rec.get('task') != 'T253':
        return ['task']
    return run_errors(rec, directory)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T253 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T253 listing ok: {len(CITED)} cited instructions, {len(TEXTS) + len(OTHER_TEXTS)} strings, the report table of {len(report_table())} entries')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if not RECORD.exists():
        raise SystemExit(f'T253 FAILED: {RECORD.name} is missing')
    errs = record_errors(json.loads(RECORD.read_text()))
    if errs:
        raise SystemExit('T253 FAILED:\n  ' + '\n  '.join(errs[:40]))
    print('T253 run ok: on a read-only drive the bars, the question and the end are the model\'s; two runs')
    return 0


if __name__ == '__main__':
    sys.exit(main())
