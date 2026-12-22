#!/usr/bin/env python3
"""T489: the 14 routines of the Turbo Pascal screen unit `245A` (the run-time's Crt unit) and `245A:0000` (the halt they end in), run as machine code with the BIOS interrupts scripted: the listing they are run from, the rules
(`model.py`) and the routines' machine code.

    python3 runs/T489/check.py --check       the listing (digests of the routines, every instruction), the rules against the machine code on the named calls, on seeded random states and on the boundary calls
                                             (the registers, the interrupts and stubs called with their registers, the data segment, the regions, the stack)
    python3 runs/T489/check.py --record      write crt-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't489_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'crt-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
BIG = ('003B: the longest count', '003B: one more read')            # the two named calls of millions of reads: run by `named_problems` and the record only
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('245A', '0000'): ('seg_245A_01.asm', '1cc540ffdec1048e852a338ffa3871195b97dab71892235c3cdb38b34fa07ff0', 7),
    ('245A', '000D'): ('seg_245A_01.asm', 'b12ad1d7b95d6403814749a89dc97e280a9b3e2c79fc823f994cbf08226345a0', 24),
    ('245A', '003B'): ('seg_245A_01.asm', '7e451c3e4d64a8453061948181c2b42d978509370113cf21e291052d962293a6', 47),
    ('245A', '00A3'): ('seg_245A_01.asm', '9e0ca2895e2fa408947afe4d9659ebc6916ad3a227ca71c0f55e1a7a53239158', 33),
    ('245A', '00F0'): ('seg_245A_01.asm', 'd17cf1729d7a3213a1d2e88dcd2dd8e0d45b3c75ea62a6a6a56ba60c00e254e5', 36),
    ('245A', '014E'): ('seg_245A_01.asm', '935846342efa685171b1b7d58b889c4a89900259e9774a0d2a55e443fc134af2', 42),
    ('245A', '02C6'): ('seg_245A_01.asm', 'd67f082f10d326d8918fe4c1868f4d8fc24836a03c2f5e87ad6a43b81859bb1b', 14),
    ('245A', '031A'): ('seg_245A_01.asm', '6f6a955d682b6ad23a65b12480ae64aea264d9f8492c2bb5073d0cc237006283', 16),
    ('245A', '033C'): ('seg_245A_01.asm', '61fbb2cae20d87a54f8a77ada9a9e11c2dc535c0d79813f6354b8cc5726f8382', 19),
    ('245A', '039F'): ('seg_245A_01.asm', 'd2110d04b4e018aba8585fade5c0ea3703ab6fab15c0730bdae54c3266d5bb37', 88),
    ('245A', '0482'): ('seg_245A_01.asm', 'a1ccdb4b1869696f4b7d616a7e50eca20e678c26a59e097f22a2787da92421cf', 4),
    ('245A', '0489'): ('seg_245A_01.asm', 'd882def96d5e63eef1d4d10f6997436705b74b2962eadb64d286bc7428548891', 49),
    ('245A', '04E2'): ('seg_245A_01.asm', '69da28a7a3348a737de135fc5643fe673847e26068d1a2ff8655dfdbfa19082d', 16),
    ('245A', '0503'): ('seg_245A_01.asm', 'd0d2a5ccd2122cd930269c90da9a0c30c91c5dc79b71b93c40528ba8689cacb2', 4),
    ('245A', '050A'): ('seg_245A_01.asm', 'ff4fb686d40f824fe0796db9290e45e137ed30ef022625b726d710b844d8b12b', 22),
    ('245A', '0614'): ('seg_245A_01.asm', '98327c0eff475adf1fa863334ba7a40b820c9c48152a517c0febe05fa5a717e9', 13),
}
CITED = [   # (file, address, the listing's text): every instruction of the 16 routines
    ('seg_245A_01.asm', '0000', 'push bp'),
    ('seg_245A_01.asm', '0001', 'mov bp, sp'),
    ('seg_245A_01.asm', '0003', 'mov ax, 0xff'),
    ('seg_245A_01.asm', '0006', 'call far 26C9:0116'),
    ('seg_245A_01.asm', '000B', 'pop bp'),
    ('seg_245A_01.asm', '000C', 'ret'),
    ('seg_245A_01.asm', '000D', 'push bp'),
    ('seg_245A_01.asm', '000E', 'mov bp, sp'),
    ('seg_245A_01.asm', '0010', 'call 0x3b'),
    ('seg_245A_01.asm', '0013', 'mov di, 0xf926'),
    ('seg_245A_01.asm', '0016', 'push ds'),
    ('seg_245A_01.asm', '0017', 'push di'),
    ('seg_245A_01.asm', '0018', 'push cs'),
    ('seg_245A_01.asm', '0019', 'call 0x33c'),
    ('seg_245A_01.asm', '001C', 'mov di, 0xf926'),
    ('seg_245A_01.asm', '001F', 'push ds'),
    ('seg_245A_01.asm', '0020', 'push di'),
    ('seg_245A_01.asm', '0021', 'call far 26C9:056C'),
    ('seg_245A_01.asm', '0026', 'mov di, 0xfa26'),
    ('seg_245A_01.asm', '0029', 'push ds'),
    ('seg_245A_01.asm', '002A', 'push di'),
    ('seg_245A_01.asm', '002B', 'push cs'),
    ('seg_245A_01.asm', '002C', 'call 0x33c'),
    ('seg_245A_01.asm', '002F', 'mov di, 0xfa26'),
    ('seg_245A_01.asm', '0032', 'push ds'),
    ('seg_245A_01.asm', '0033', 'push di'),
    ('seg_245A_01.asm', '0034', 'call far 26C9:0571'),
    ('seg_245A_01.asm', '0039', 'pop bp'),
    ('seg_245A_01.asm', '003A', 'retf'),
    ('seg_245A_01.asm', '003B', 'mov ah, 0xf'),
    ('seg_245A_01.asm', '003D', 'call 0x614'),
    ('seg_245A_01.asm', '0040', 'cmp al, 7'),
    ('seg_245A_01.asm', '0042', 'je 0x4e'),
    ('seg_245A_01.asm', '0044', 'cmp al, 3'),
    ('seg_245A_01.asm', '0046', 'jbe 0x4e'),
    ('seg_245A_01.asm', '0048', 'mov ax, 3'),
    ('seg_245A_01.asm', '004B', 'call 0xa3'),
    ('seg_245A_01.asm', '004E', 'call 0xf0'),
    ('seg_245A_01.asm', '0051', 'mov ah, 8'),
    ('seg_245A_01.asm', '0053', 'xor bh, bh'),
    ('seg_245A_01.asm', '0055', 'call 0x614'),
    ('seg_245A_01.asm', '0058', 'mov al, ah'),
    ('seg_245A_01.asm', '005A', 'and al, 0x7f'),
    ('seg_245A_01.asm', '005C', 'mov byte ptr [0xde16], al'),
    ('seg_245A_01.asm', '005F', 'mov byte ptr [0xde0c], al'),
    ('seg_245A_01.asm', '0062', 'xor ax, ax'),
    ('seg_245A_01.asm', '0064', 'mov byte ptr [0xde07], al'),
    ('seg_245A_01.asm', '0067', 'mov byte ptr [0xde17], al'),
    ('seg_245A_01.asm', '006A', 'mov byte ptr [0xde18], al'),
    ('seg_245A_01.asm', '006D', 'inc ax'),
    ('seg_245A_01.asm', '006E', 'mov byte ptr [0xde06], al'),
    ('seg_245A_01.asm', '0071', 'mov es, word ptr [0xa522]'),
    ('seg_245A_01.asm', '0075', 'mov di, 0x6c'),
    ('seg_245A_01.asm', '0078', 'mov bl, byte ptr es:[di]'),
    ('seg_245A_01.asm', '007B', 'cmp bl, byte ptr es:[di]'),
    ('seg_245A_01.asm', '007E', 'je 0x7b'),
    ('seg_245A_01.asm', '0080', 'mov bl, byte ptr es:[di]'),
    ('seg_245A_01.asm', '0083', 'mov ax, 0xffe4'),
    ('seg_245A_01.asm', '0086', 'cdq'),
    ('seg_245A_01.asm', '0087', 'call 0x2c6'),
    ('seg_245A_01.asm', '008A', 'not ax'),
    ('seg_245A_01.asm', '008C', 'not dx'),
    ('seg_245A_01.asm', '008E', 'mov cx, 0x37'),
    ('seg_245A_01.asm', '0091', 'div cx'),
    ('seg_245A_01.asm', '0093', 'mov word ptr [0xde12], ax'),
    ('seg_245A_01.asm', '0096', 'push ds'),
    ('seg_245A_01.asm', '0097', 'push cs'),
    ('seg_245A_01.asm', '0098', 'pop ds'),
    ('seg_245A_01.asm', '0099', 'mov dx, 0x138'),
    ('seg_245A_01.asm', '009C', 'mov ax, 0x251b'),
    ('seg_245A_01.asm', '009F', 'int 0x21   ; INT 21h AH=25 set interrupt vector'),
    ('seg_245A_01.asm', '00A1', 'pop ds'),
    ('seg_245A_01.asm', '00A2', 'ret'),
    ('seg_245A_01.asm', '00A3', 'mov es, word ptr [0xa522]'),
    ('seg_245A_01.asm', '00A7', 'and byte ptr es:[0x87], 0xfe'),
    ('seg_245A_01.asm', '00AD', 'cmp al, 7'),
    ('seg_245A_01.asm', '00AF', 'je 0xb7'),
    ('seg_245A_01.asm', '00B1', 'cmp al, 4'),
    ('seg_245A_01.asm', '00B3', 'jb 0xb7'),
    ('seg_245A_01.asm', '00B5', 'mov al, 3'),
    ('seg_245A_01.asm', '00B7', 'push ax'),
    ('seg_245A_01.asm', '00B8', 'mov ah, 0'),
    ('seg_245A_01.asm', '00BA', 'call 0x614'),
    ('seg_245A_01.asm', '00BD', 'pop ax'),
    ('seg_245A_01.asm', '00BE', 'or ah, ah'),
    ('seg_245A_01.asm', '00C0', 'je 0xef'),
    ('seg_245A_01.asm', '00C2', 'mov ax, 0x1112'),
    ('seg_245A_01.asm', '00C5', 'mov bl, 0'),
    ('seg_245A_01.asm', '00C7', 'call 0x614'),
    ('seg_245A_01.asm', '00CA', 'mov ax, 0x1130'),
    ('seg_245A_01.asm', '00CD', 'mov bh, 0'),
    ('seg_245A_01.asm', '00CF', 'mov dl, 0'),
    ('seg_245A_01.asm', '00D1', 'call 0x614'),
    ('seg_245A_01.asm', '00D4', 'cmp dl, 0x2a'),
    ('seg_245A_01.asm', '00D7', 'jne 0xef'),
    ('seg_245A_01.asm', '00D9', 'or byte ptr es:[0x87], 1'),
    ('seg_245A_01.asm', '00DF', 'mov ax, 0x100'),
    ('seg_245A_01.asm', '00E2', 'mov cx, 0x600'),
    ('seg_245A_01.asm', '00E5', 'call 0x614'),
    ('seg_245A_01.asm', '00E8', 'mov ah, 0x12'),
    ('seg_245A_01.asm', '00EA', 'mov bl, 0x20'),
    ('seg_245A_01.asm', '00EC', 'call 0x614'),
    ('seg_245A_01.asm', '00EF', 'ret'),
    ('seg_245A_01.asm', '00F0', 'mov ah, 0xf'),
    ('seg_245A_01.asm', '00F2', 'call 0x614'),
    ('seg_245A_01.asm', '00F5', 'push ax'),
    ('seg_245A_01.asm', '00F6', 'mov ax, 0x1130'),
    ('seg_245A_01.asm', '00F9', 'mov bh, 0'),
    ('seg_245A_01.asm', '00FB', 'mov dl, 0'),
    ('seg_245A_01.asm', '00FD', 'call 0x614'),
    ('seg_245A_01.asm', '0100', 'pop ax'),
    ('seg_245A_01.asm', '0101', 'mov cl, 0'),
    ('seg_245A_01.asm', '0103', 'or dl, dl'),
    ('seg_245A_01.asm', '0105', 'jne 0x10f'),
    ('seg_245A_01.asm', '0107', 'mov dl, 0x18'),
    ('seg_245A_01.asm', '0109', 'cmp al, 3'),
    ('seg_245A_01.asm', '010B', 'ja 0x10f'),
    ('seg_245A_01.asm', '010D', 'mov cl, 1'),
    ('seg_245A_01.asm', '010F', 'mov dh, dl'),
    ('seg_245A_01.asm', '0111', 'mov dl, ah'),
    ('seg_245A_01.asm', '0113', 'dec dl'),
    ('seg_245A_01.asm', '0115', 'mov ah, 0'),
    ('seg_245A_01.asm', '0117', 'cmp dh, 0x18'),
    ('seg_245A_01.asm', '011A', 'jbe 0x11e'),
    ('seg_245A_01.asm', '011C', 'mov ah, 1'),
    ('seg_245A_01.asm', '011E', 'mov word ptr [0xde0a], ax'),
    ('seg_245A_01.asm', '0121', 'mov word ptr [0xde14], dx'),
    ('seg_245A_01.asm', '0125', 'mov byte ptr [0xde09], cl'),
    ('seg_245A_01.asm', '0129', 'mov byte ptr [0xde08], 1'),
    ('seg_245A_01.asm', '012E', 'xor ax, ax'),
    ('seg_245A_01.asm', '0130', 'mov word ptr [0xde0e], ax'),
    ('seg_245A_01.asm', '0133', 'mov word ptr [0xde10], dx'),
    ('seg_245A_01.asm', '0137', 'ret'),
    ('seg_245A_01.asm', '014E', 'cmp byte ptr [0xde18], 0'),
    ('seg_245A_01.asm', '0153', 'jne 0x156'),
    ('seg_245A_01.asm', '0155', 'ret'),
    ('seg_245A_01.asm', '0156', 'mov byte ptr [0xde18], 0'),
    ('seg_245A_01.asm', '015B', 'mov ah, 1'),
    ('seg_245A_01.asm', '015D', 'int 0x16'),
    ('seg_245A_01.asm', '015F', 'je 0x167'),
    ('seg_245A_01.asm', '0161', 'mov ah, 0'),
    ('seg_245A_01.asm', '0163', 'int 0x16'),
    ('seg_245A_01.asm', '0165', 'jmp 0x15b'),
    ('seg_245A_01.asm', '0167', 'mov al, 0x5e'),
    ('seg_245A_01.asm', '0169', 'call 0x489'),
    ('seg_245A_01.asm', '016C', 'mov al, 0x43'),
    ('seg_245A_01.asm', '016E', 'call 0x489'),
    ('seg_245A_01.asm', '0171', 'call 0x482'),
    ('seg_245A_01.asm', '0174', 'jmp 0'),
    ('seg_245A_01.asm', '02C6', 'sub ax, 1'),
    ('seg_245A_01.asm', '02C9', 'sbb dx, 0'),
    ('seg_245A_01.asm', '02CC', 'jb 0x2d3'),
    ('seg_245A_01.asm', '02CE', 'cmp bl, byte ptr es:[di]'),
    ('seg_245A_01.asm', '02D1', 'je 0x2c6'),
    ('seg_245A_01.asm', '02D3', 'ret'),
    ('seg_245A_01.asm', '031A', 'mov al, byte ptr [0xde17]'),
    ('seg_245A_01.asm', '031D', 'mov byte ptr [0xde17], 0'),
    ('seg_245A_01.asm', '0322', 'or al, al'),
    ('seg_245A_01.asm', '0324', 'jne 0x338'),
    ('seg_245A_01.asm', '0326', 'xor ah, ah'),
    ('seg_245A_01.asm', '0328', 'int 0x16'),
    ('seg_245A_01.asm', '032A', 'or al, al'),
    ('seg_245A_01.asm', '032C', 'jne 0x338'),
    ('seg_245A_01.asm', '032E', 'mov byte ptr [0xde17], ah'),
    ('seg_245A_01.asm', '0332', 'or ah, ah'),
    ('seg_245A_01.asm', '0334', 'jne 0x338'),
    ('seg_245A_01.asm', '0336', 'mov al, 3'),
    ('seg_245A_01.asm', '0338', 'call 0x14e'),
    ('seg_245A_01.asm', '033B', 'retf'),
    ('seg_245A_01.asm', '033C', 'mov bx, sp'),
    ('seg_245A_01.asm', '033E', 'push ds'),
    ('seg_245A_01.asm', '033F', 'lds di, ptr ss:[bx + 4]'),
    ('seg_245A_01.asm', '0343', 'mov word ptr [di + 2], 0xd7b0'),
    ('seg_245A_01.asm', '0348', 'mov word ptr [di + 4], 0x80'),
    ('seg_245A_01.asm', '034D', 'lea ax, [di + 0x80]'),
    ('seg_245A_01.asm', '0351', 'mov word ptr [di + 0xc], ax'),
    ('seg_245A_01.asm', '0354', 'mov word ptr [di + 0xe], ds'),
    ('seg_245A_01.asm', '0357', 'mov word ptr [di + 0x10], 0x367'),
    ('seg_245A_01.asm', '035C', 'mov word ptr [di + 0x12], cs'),
    ('seg_245A_01.asm', '035F', 'mov byte ptr [di + 0x30], 0'),
    ('seg_245A_01.asm', '0363', 'pop ds'),
    ('seg_245A_01.asm', '0364', 'retf 4'),
    ('seg_245A_01.asm', '039F', 'push bp'),
    ('seg_245A_01.asm', '03A0', 'mov bp, sp'),
    ('seg_245A_01.asm', '03A2', 'les di, ptr [bp + 6]'),
    ('seg_245A_01.asm', '03A5', 'mov dx, word ptr es:[di + 4]'),
    ('seg_245A_01.asm', '03A9', 'dec dx'),
    ('seg_245A_01.asm', '03AA', 'dec dx'),
    ('seg_245A_01.asm', '03AB', 'mov si, word ptr es:[di + 8]'),
    ('seg_245A_01.asm', '03AF', 'les di, ptr es:[di + 0xc]'),
    ('seg_245A_01.asm', '03B3', 'xor bx, bx'),
    ('seg_245A_01.asm', '03B5', 'mov byte ptr [0xde17], 0'),
    ('seg_245A_01.asm', '03BA', 'push cs'),
    ('seg_245A_01.asm', '03BB', 'call 0x31a'),
    ('seg_245A_01.asm', '03BE', 'mov cx, 1'),
    ('seg_245A_01.asm', '03C1', 'cmp al, 8'),
    ('seg_245A_01.asm', '03C3', 'je 0x3f9'),
    ('seg_245A_01.asm', '03C5', 'cmp al, 0x13'),
    ('seg_245A_01.asm', '03C7', 'je 0x3f9'),
    ('seg_245A_01.asm', '03C9', 'cmp al, 4'),
    ('seg_245A_01.asm', '03CB', 'je 0x411'),
    ('seg_245A_01.asm', '03CD', 'dec cx'),
    ('seg_245A_01.asm', '03CE', 'cmp al, 0x1b'),
    ('seg_245A_01.asm', '03D0', 'je 0x3f9'),
    ('seg_245A_01.asm', '03D2', 'cmp al, 1'),
    ('seg_245A_01.asm', '03D4', 'je 0x3f9'),
    ('seg_245A_01.asm', '03D6', 'cmp al, 6'),
    ('seg_245A_01.asm', '03D8', 'je 0x411'),
    ('seg_245A_01.asm', '03DA', 'cmp al, 0x1a'),
    ('seg_245A_01.asm', '03DC', 'je 0x424'),
    ('seg_245A_01.asm', '03DE', 'cmp al, 0xd'),
    ('seg_245A_01.asm', '03E0', 'je 0x431'),
    ('seg_245A_01.asm', '03E2', 'cmp al, 0x20'),
    ('seg_245A_01.asm', '03E4', 'jb 0x3b5'),
    ('seg_245A_01.asm', '03E6', 'cmp bx, dx'),
    ('seg_245A_01.asm', '03E8', 'je 0x3b5'),
    ('seg_245A_01.asm', '03EA', 'mov byte ptr es:[bx + di], al'),
    ('seg_245A_01.asm', '03ED', 'inc bx'),
    ('seg_245A_01.asm', '03EE', 'call 0x489'),
    ('seg_245A_01.asm', '03F1', 'cmp bx, si'),
    ('seg_245A_01.asm', '03F3', 'jbe 0x3b5'),
    ('seg_245A_01.asm', '03F5', 'mov si, bx'),
    ('seg_245A_01.asm', '03F7', 'jmp 0x3b5'),
    ('seg_245A_01.asm', '03F9', 'or bx, bx'),
    ('seg_245A_01.asm', '03FB', 'je 0x3b5'),
    ('seg_245A_01.asm', '03FD', 'mov al, 8'),
    ('seg_245A_01.asm', '03FF', 'call 0x489'),
    ('seg_245A_01.asm', '0402', 'mov al, 0x20'),
    ('seg_245A_01.asm', '0404', 'call 0x489'),
    ('seg_245A_01.asm', '0407', 'mov al, 8'),
    ('seg_245A_01.asm', '0409', 'call 0x489'),
    ('seg_245A_01.asm', '040C', 'dec bx'),
    ('seg_245A_01.asm', '040D', 'loop 0x3f9'),
    ('seg_245A_01.asm', '040F', 'jmp 0x3b5'),
    ('seg_245A_01.asm', '0411', 'cmp bx, si'),
    ('seg_245A_01.asm', '0413', 'je 0x3b5'),
    ('seg_245A_01.asm', '0415', 'mov al, byte ptr es:[bx + di]'),
    ('seg_245A_01.asm', '0418', 'cmp al, 0x20'),
    ('seg_245A_01.asm', '041A', 'jb 0x3b5'),
    ('seg_245A_01.asm', '041C', 'call 0x489'),
    ('seg_245A_01.asm', '041F', 'inc bx'),
    ('seg_245A_01.asm', '0420', 'loop 0x411'),
    ('seg_245A_01.asm', '0422', 'jmp 0x3b5'),
    ('seg_245A_01.asm', '0424', 'cmp byte ptr [0xde07], 0'),
    ('seg_245A_01.asm', '0429', 'je 0x3b5'),
    ('seg_245A_01.asm', '042B', 'mov byte ptr es:[bx + di], al'),
    ('seg_245A_01.asm', '042E', 'inc bx'),
    ('seg_245A_01.asm', '042F', 'jmp 0x43b'),
    ('seg_245A_01.asm', '0431', 'call 0x482'),
    ('seg_245A_01.asm', '0434', 'mov word ptr es:[bx + di], 0xa0d'),
    ('seg_245A_01.asm', '0439', 'inc bx'),
    ('seg_245A_01.asm', '043A', 'inc bx'),
    ('seg_245A_01.asm', '043B', 'les di, ptr [bp + 6]'),
    ('seg_245A_01.asm', '043E', 'xor ax, ax'),
    ('seg_245A_01.asm', '0440', 'mov word ptr es:[di + 8], ax'),
    ('seg_245A_01.asm', '0444', 'mov word ptr es:[di + 0xa], bx'),
    ('seg_245A_01.asm', '0448', 'pop bp'),
    ('seg_245A_01.asm', '0449', 'retf 4'),
    ('seg_245A_01.asm', '0482', 'mov al, 0xd'),
    ('seg_245A_01.asm', '0484', 'call 0x489'),
    ('seg_245A_01.asm', '0487', 'mov al, 0xa'),
    ('seg_245A_01.asm', '0489', 'push bx'),
    ('seg_245A_01.asm', '048A', 'push cx'),
    ('seg_245A_01.asm', '048B', 'push dx'),
    ('seg_245A_01.asm', '048C', 'push es'),
    ('seg_245A_01.asm', '048D', 'push ax'),
    ('seg_245A_01.asm', '048E', 'call 0x503'),
    ('seg_245A_01.asm', '0491', 'pop ax'),
    ('seg_245A_01.asm', '0492', 'cmp al, 7'),
    ('seg_245A_01.asm', '0494', 'je 0x4c0'),
    ('seg_245A_01.asm', '0496', 'cmp al, 8'),
    ('seg_245A_01.asm', '0498', 'je 0x4c7'),
    ('seg_245A_01.asm', '049A', 'cmp al, 0xd'),
    ('seg_245A_01.asm', '049C', 'je 0x4d1'),
    ('seg_245A_01.asm', '049E', 'cmp al, 0xa'),
    ('seg_245A_01.asm', '04A0', 'je 0x4d7'),
    ('seg_245A_01.asm', '04A2', 'mov ah, 9'),
    ('seg_245A_01.asm', '04A4', 'mov bl, byte ptr [0xde0c]'),
    ('seg_245A_01.asm', '04A8', 'xor bh, bh'),
    ('seg_245A_01.asm', '04AA', 'mov cx, 1'),
    ('seg_245A_01.asm', '04AD', 'push dx'),
    ('seg_245A_01.asm', '04AE', 'call 0x614'),
    ('seg_245A_01.asm', '04B1', 'pop dx'),
    ('seg_245A_01.asm', '04B2', 'inc dl'),
    ('seg_245A_01.asm', '04B4', 'cmp dl, byte ptr [0xde10]'),
    ('seg_245A_01.asm', '04B8', 'jbe 0x4da'),
    ('seg_245A_01.asm', '04BA', 'mov dl, byte ptr [0xde0e]'),
    ('seg_245A_01.asm', '04BE', 'jmp 0x4d7'),
    ('seg_245A_01.asm', '04C0', 'mov ah, 0xe'),
    ('seg_245A_01.asm', '04C2', 'call 0x614'),
    ('seg_245A_01.asm', '04C5', 'jmp 0x4da'),
    ('seg_245A_01.asm', '04C7', 'cmp dl, byte ptr [0xde0e]'),
    ('seg_245A_01.asm', '04CB', 'je 0x4da'),
    ('seg_245A_01.asm', '04CD', 'dec dl'),
    ('seg_245A_01.asm', '04CF', 'jmp 0x4da'),
    ('seg_245A_01.asm', '04D1', 'mov dl, byte ptr [0xde0e]'),
    ('seg_245A_01.asm', '04D5', 'jmp 0x4da'),
    ('seg_245A_01.asm', '04D7', 'call 0x4e2'),
    ('seg_245A_01.asm', '04DA', 'call 0x50a'),
    ('seg_245A_01.asm', '04DD', 'pop es'),
    ('seg_245A_01.asm', '04DE', 'pop dx'),
    ('seg_245A_01.asm', '04DF', 'pop cx'),
    ('seg_245A_01.asm', '04E0', 'pop bx'),
    ('seg_245A_01.asm', '04E1', 'ret'),
    ('seg_245A_01.asm', '04E2', 'inc dh'),
    ('seg_245A_01.asm', '04E4', 'cmp dh, byte ptr [0xde11]'),
    ('seg_245A_01.asm', '04E8', 'jbe 0x502'),
    ('seg_245A_01.asm', '04EA', 'dec dh'),
    ('seg_245A_01.asm', '04EC', 'push cx'),
    ('seg_245A_01.asm', '04ED', 'push dx'),
    ('seg_245A_01.asm', '04EE', 'mov ax, 0x601'),
    ('seg_245A_01.asm', '04F1', 'mov bh, byte ptr [0xde0c]'),
    ('seg_245A_01.asm', '04F5', 'mov cx, word ptr [0xde0e]'),
    ('seg_245A_01.asm', '04F9', 'mov dx, word ptr [0xde10]'),
    ('seg_245A_01.asm', '04FD', 'call 0x614'),
    ('seg_245A_01.asm', '0500', 'pop dx'),
    ('seg_245A_01.asm', '0501', 'pop cx'),
    ('seg_245A_01.asm', '0502', 'ret'),
    ('seg_245A_01.asm', '0503', 'mov ah, 3'),
    ('seg_245A_01.asm', '0505', 'xor bh, bh'),
    ('seg_245A_01.asm', '0507', 'jmp 0x614'),
    ('seg_245A_01.asm', '050A', 'mov ah, 2'),
    ('seg_245A_01.asm', '050C', 'xor bh, bh'),
    ('seg_245A_01.asm', '050E', 'jmp 0x614'),
    ('seg_245A_01.asm', '0614', 'push si'),
    ('seg_245A_01.asm', '0615', 'push di'),
    ('seg_245A_01.asm', '0616', 'push bp'),
    ('seg_245A_01.asm', '0617', 'push es'),
    ('seg_245A_01.asm', '0618', 'int 0x10'),
    ('seg_245A_01.asm', '061A', 'pop es'),
    ('seg_245A_01.asm', '061B', 'pop bp'),
    ('seg_245A_01.asm', '061C', 'pop di'),
    ('seg_245A_01.asm', '061D', 'pop si'),
    ('seg_245A_01.asm', '061E', 'ret'),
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
    """The data segment as the listing's data holds it, with the BIOS segment word `DS:A522` = 0x40 and the 80 x 25 window `DE0C` = 7 attribute, `DE0E` = 0, `DE10` = 79, `DE11` = 24."""
    if not BASE:
        ds = bytearray(ORACLE.initial_data())
        ds[0xA522:0xA524] = (0x40).to_bytes(2, 'little')
        ds[0xDE0C] = 7
        ds[0xDE0E:0xDE10] = bytes(2)
        ds[0xDE10], ds[0xDE11] = 79, 24
        BASE.append(bytes(ds))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, regs, args, ds, regions, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, regs, list(args), ds, regions, script)


def compare(name, regs, args, ds, regions, script, model=MODEL):
    """The problem the rule has on a call, or None: the registers, the interrupts and stubs called (with their registers), the data segment, the regions, the stack, the carry of 02C6."""
    want = machine(name, regs, args, ds, regions, script)
    full = {'ax': 0xBEEF, 'bx': 0xB0B0, 'cx': 0xC1C1, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'bp': 0xE000, 'es': ORACLE.DS_SEG, **regs}
    try:
        got = model.rule(name, full, list(args), ds, regions, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want or 'error' in got:
        if want.get('error') == 'script ran out' or got.get('error') == 'script exhausted':
            return f'{name}{args}: the script ran out ({want.get("error")}, {got.get("error")})'
        if 'error' in want and 'error' in got and (got['error'] == 'divide') == (want['error'] == 'divide error'):
            return None
        return f'{name}{args}: the routine gives {want.get("error", "a result")}, the rule {got.get("error", "a result")}'
    if want['exhausted']:
        return f'{name}{args}: the script ran out'
    bad = [k for k in ORACLE.REGS if want['regs'][k] != got['regs'][k]]
    if bad or want['calls'] != got['calls'] or want['popped'] != got['popped'] or want['ds'] != bytearray(got['ds']) or want['regions'] != got['regions'] or (name == '02C6' and want['regs']['flags'] & 1 != got['cf']):
        return (f'{name}{args}: registers differ {[(k, want["regs"][k], got["regs"][k]) for k in bad]}; calls {want["calls"] == got["calls"]} popped {want["popped"]} {got["popped"]} data {want["ds"] == bytearray(got["ds"])} '
                f'regions {want["regions"] == got["regions"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED if not n[0].startswith(BIG)] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

def make(name, regs=None, args=(), put=None, records=None, bios=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, dict(regs or {}), tuple(args), bytes(ds), {'records': bytes(records or b''), 'bios': bytes(bios or b'')}, {k: [dict(d) if isinstance(d, dict) else d for d in v] for k, v in (script or {}).items()}


def screen_script(rng, n=60, rows=(0, 24), columns=(0, 79)):
    """Answers of the video BIOS: the cursor (dx) near the window's edges, the other registers random."""
    out = []
    for _ in range(n):
        d = {'dx': rng.choice([0, 1, 0x4E, 0x4F, 0x50, 0x1800, 0x1801, 0x184F, 0x1850, rng.randrange(0x10000)]) if rng.random() < 0.8 else rng.randrange(0x10000)}
        if rng.random() < 0.5:
            d['ax'] = rng.randrange(0x10000)
        if rng.random() < 0.3:
            d['bx'] = rng.randrange(0x10000)
        if rng.random() < 0.2:
            d['cx'] = rng.randrange(0x10000)
        if rng.random() < 0.1:
            d.update({k: rng.randrange(0x10000) for k in ('si', 'di', 'bp', 'es')})
        out.append(d)
    return out


def window_put(rng):
    return {0xDE0C: rng.choice([7, 0x1F, rng.randrange(256)]), 0xDE0E: rng.choice([0, 0, 1, 5]), 0xDE0F: rng.choice([0, 0, 1]), 0xDE10: rng.choice([79, 40, 0x4E, 5, 0xFF]), 0xDE11: rng.choice([24, 24, 0, 9, 0xFF]),
            0xDE17: rng.choice([0, 0, 0x48]), 0xDE18: rng.choice([0, 0, 1]), 0xDE07: rng.choice([0, 1])}


def random_regs(rng):
    return {k: rng.choice([0, 1, 0xFF, 0x100, 0xFFFF, rng.randrange(0x10000)]) for k in ('ax', 'bx', 'cx', 'dx') if rng.random() < 0.7}


def key_script(rng, keys, extra=400):
    return {'16': [{'ax': k} for k in keys], '10': screen_script(rng, extra)}


def record_with(size, buffer=0x100, length=0, offset=0x40):
    records = bytearray(0x400)
    records[offset + 4:offset + 6] = size.to_bytes(2, 'little')
    records[offset + 8:offset + 10] = length.to_bytes(2, 'little')
    records[offset + 0xC:offset + 0xE] = buffer.to_bytes(2, 'little')
    records[offset + 0xE:offset + 0x10] = (0x6000).to_bytes(2, 'little')
    return records


def random_case(rng, name=None):
    name = name or rng.choice(['0614', '0503', '050A', '04E2', '0489', '0489', '0482', '014E', '031A', '00F0', '00A3', '003B', '02C6', '033C', '000D', '039F', '039F', '0000'])
    put = window_put(rng)
    regs = random_regs(rng)
    if name in ('0614', '0503', '050A'):
        return make(name, regs, put=put, script={'10': screen_script(rng, 1)})
    if name == '04E2':
        return make(name, {**regs, 'dx': rng.choice([0x1800, 0x1700, 0x0000, 0x18FF, 0xFF00, rng.randrange(0x10000)])}, put=put, script={'10': screen_script(rng, 1)})
    if name in ('0489', '0482'):
        regs['ax'] = (rng.randrange(256) << 8) | rng.choice([7, 8, 0xD, 0xA, 0x20, 0x41, 0x7F, 0xFF, rng.randrange(256)])
        return make(name, regs, put=put, script={'10': screen_script(rng, 8)})
    if name == '014E':
        script = {'16': [], '10': screen_script(rng, 40)}
        for _ in range(rng.randrange(0, 4)):
            script['16'] += [{'zf': 0}, {'ax': rng.randrange(0x10000)}]
        script['16'] += [{'zf': 1}]
        return make(name, regs, put=put, script=script)
    if name == '031A':
        script = {'16': [{'ax': rng.choice([0x1E61, 0x4800, 0x0000, 0x0100, 0x3B00, rng.randrange(0x10000)])}], '10': screen_script(rng, 40)}
        script['16'] += [{'zf': 1}] * 3
        return make(name, regs, put=put, script=script)
    if name == '00F0':
        return make(name, regs, put=put, script={'10': [{'ax': rng.choice([0x5003, 0x2801, 0x5007, 0x2807, 0x5004, rng.randrange(0x10000)])}, {'dx': rng.choice([0, 0x18, 0x19, 0x17, 0x2A, 0x31, rng.randrange(256)])}]})
    if name == '00A3':
        bios = bytearray(0x100)
        bios[0x87] = rng.randrange(256)
        regs['ax'] = (rng.choice([0, 1, 0, 0x12]) << 8) | rng.choice([0, 1, 3, 4, 7, 8, 0x13, rng.randrange(256)])
        return make(name, regs, put=put, bios=bios, script={'10': [{} , {'ax': rng.randrange(0x10000)}, {'dx': rng.choice([0x2A, 0x2A, 0x18, rng.randrange(256)])}, {}, {}]})
    if name in ('003B', '000D'):
        first = rng.randrange(256)
        ticks = [first, first] + [first] * rng.choice([0, 1, 5]) + [(first + 1) & 0xFF] + [(first + 1) & 0xFF] * rng.choice([1, 3, 50, 400, 3000]) + [(first + 2) & 0xFF]
        script = {'10': [{'ax': rng.choice([0x5003, 0x5007, 0x5002, 0x2805, 0x5004, 0x5006, rng.randrange(0x10000)])}, {'ax': rng.choice([0x5003, 0x5003, 0x5007])}, {'dx': rng.choice([0x18, 0x2A, 0])}, {'ax': rng.randrange(0x10000)}] + screen_script(rng, 4),
                  'tick': ticks, '21': [{'ax': rng.randrange(0x10000)}]}
        return make(name, regs, [] , put=put, script=script)
    if name == '02C6':
        first = rng.randrange(256)
        return make(name, {**regs, 'ax': rng.choice([0, 1, 5, 0xFFE4, rng.randrange(0x10000)]), 'dx': rng.choice([0, 0xFFFF, rng.randrange(0x10000)]), 'di': 0x6C, 'es': 0x40, 'bx': rng.choice([first, rng.randrange(256)])}, put=put,
                    script={'tick': [first] * rng.choice([0, 1, 2, 30]) + [(first + rng.randrange(1, 256)) & 0xFF]})
    if name == '033C':
        segment = rng.choice([ORACLE.DS_SEG, 0x6000])
        offset = rng.choice([0xF926, 0xFA26, 0x20, 0x300, rng.randrange(0x300)]) if segment == ORACLE.DS_SEG else rng.randrange(0x300)
        return make(name, regs, [segment, offset if segment == 0x6000 or offset >= 0xF000 else offset], put=put, records=rng.randbytes(0x400))
    if name == '0000':
        return make(name, regs, put=put)
    # 039F: a line editor
    size = rng.choice([2, 3, 4, 8, 0x20, 0x82])
    length = rng.choice([0, 0, 1, size - 2 if size > 2 else 0, rng.randrange(0x40)])
    keys = []
    for _ in range(rng.randrange(1, 14)):
        keys.append(rng.choice([0x1E61, 0x3062, 0x2E63, 0x0E08, 0x0008, 0x1F13, 0x0004, 0x0006, 0x011B, 0x0001, 0x0020, 0x1C0D & 0xFF0F | 0x1C00, 0x0000, 0x4800, 0x3B00, rng.randrange(0x10000)]))
    keys += rng.choice([[0x1C0D], [0x1C0D], [0x2C1A, 0x1C0D]])
    return make(name, regs, [0x6000, 0x40], put={**put, 0xDE07: rng.choice([0, 1, 1]), 0xDE18: 0}, records=bytes(record_with(size, 0x100, length)), script=key_script(rng, keys) | {'16': [{'ax': k} for k in keys]})


NAMED = []          # (claim, routine, regs, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


TICK_SLOW = [10, 10, 11] + [11] * 300 + [12]


def ticks(n):
    return [10, 10, 11] + [11] * n + [12]


named("0614(): int 10h with the registers as they are; SI, DI, BP and ES are kept whatever the BIOS leaves", *make('0614', {'ax': 0x0E41, 'bx': 7, 'cx': 1, 'dx': 2}, script={'10': [{'ax': 0x1111, 'bx': 2, 'cx': 3, 'dx': 4, 'si': 9, 'di': 8, 'bp': 7, 'es': 6}]}))
named("0503(): the cursor: AH = 3, BH = 0 (BL and AL kept), int 10h; the answer in CX (shape) and DX (row, column)", *make('0503', {'ax': 0x0077, 'bx': 0xAB12}, script={'10': [{'ax': 0, 'cx': 0x0607, 'dx': 0x0510}]}))
named("050A(DX): set the cursor: AH = 2, BH = 0, int 10h", *make('050A', {'dx': 0x0A0B}, script={'10': [{}]}))
named("04E2(DX): the next line: DH + 1; past the window's last row (DS:DE11) the window scrolls one line up (int 10h AX = 0x601, BH = the attribute DS:DE0C, CX = the window's top left DE0E, DX = its bottom right DE10) and DH stays", *make('04E2', {'dx': 0x1800, 'cx': 0x1234}, script={'10': [{}]}))
named("04E2: inside the window nothing is called", *make('04E2', {'dx': 0x0300}))
named("0489(AL): a printable character: the cursor (int 10h AH = 3), the character with the attribute (AH = 9, BL = DS:DE0C, CX = 1), the cursor one column on (AH = 2)", *make('0489', {'ax': 0x0041}, script={'10': [{'dx': 0x0500}, {}, {}]}))
named("0489: past the window's right edge the cursor goes to the left edge of the next line", *make('0489', {'ax': 0x0041}, script={'10': [{'dx': 0x054F}, {}, {}, {}]}))
named("0489: 7 (bell) is a teletype call (AH = 0Eh); 8 (backspace) goes one column left but not past the left edge; 0Dh goes to the left edge; 0Ah is the next line (04E2)", *make('0489', {'ax': 0x0007}, script={'10': [{'dx': 0x0500}, {}, {}]}))
named("0489: backspace", *make('0489', {'ax': 0x0008}, script={'10': [{'dx': 0x0505}, {}]}))
named("0489: backspace at the left edge", *make('0489', {'ax': 0x0008}, script={'10': [{'dx': 0x0500}, {}]}))
named("0489: carriage return", *make('0489', {'ax': 0x000D}, script={'10': [{'dx': 0x0510}, {}]}))
named("0489: line feed at the last row scrolls", *make('0489', {'ax': 0x000A}, script={'10': [{'dx': 0x1805}, {}, {}]}))
named("0482(): carriage return and line feed (two 0489 calls)", *make('0482', script={'10': [{'dx': 0x0510}, {}, {}, {'dx': 0x0600}, {}]}))
named("0000(): the run-time's halt with AX = 0xFF (the stub returns)", *make('0000'))
named("014E(): with the break flag DS:DE18 clear nothing happens", *make('014E'))
named("014E(): with the break flag set: the flag cleared, the keyboard buffer read empty (int 16h AH = 1 until the zero flag, AH = 0 for each key), then `^C` and a new line are written and the run-time halts with 0xFF", *make('014E', put={0xDE18: 1}, script={'16': [{'zf': 0}, {'ax': 0x1E61}, {'zf': 1}], '10': [{'dx': 0x0500}] * 20}))
named("031A(): ReadKey: the pending extended code DS:DE17 first, else int 16h AH = 0; a zero AL keeps the scan code in DE17 and gives AL = 0 (or 3 for a zero scan code too); then 014E", *make('031A', script={'16': [{'ax': 0x1E61}]}))
named("031A: an extended key (AL = 0)", *make('031A', script={'16': [{'ax': 0x4800}]}))
named("031A: a pending extended code is given first, without a BIOS call", *make('031A', put={0xDE17: 0x48}))
named("031A: AL = 0 and AH = 0 gives 3 (Ctrl-Break)", *make('031A', script={'16': [{'ax': 0x0000}]}))
named("00F0(): the window from the video mode (int 10h AH = 0Fh: AL the mode, AH the columns) and the character height query (AX = 0x1130): DS:DE0A, DE14, DE09, DE08 = 1, the window DE0E = 0 and DE10 = (columns - 1, rows - 1; 24 when the query gives 0)", *make('00F0', script={'10': [{'ax': 0x5003}, {'dx': 0x0018}]}))
named("00F0: a query that gives 0 rows: 24 and DE09 = 1 for a text mode", *make('00F0', script={'10': [{'ax': 0x2807}, {'dx': 0x0000}]}))
named("00A3(mode): set the video mode (int 10h AH = 0; modes above 3 other than 7 become 3); the BIOS video byte 0040:0087 bit 0 cleared; with AH non-zero on entry: the 8x8 font (AX = 0x1112), the height query (0x1130) and, for 43 rows (DL = 0x2A), the cursor emulation bit and the cursor shape and the alternate select", *make('00A3', {'ax': 0x0107}, bios=bytes([0] * 0x87 + [0xFF] + [0] * 0x78), script={'10': [{}, {}, {'dx': 0x2A}, {}, {}]}))
named("00A3: AH = 0 on entry: the mode only", *make('00A3', {'ax': 0x0003}, script={'10': [{}]}))
named("02C6(DX:AX, BL, ES:DI): count DX:AX down by one while the timer byte equals BL; the carry is set when the count passes zero or BL is below the byte", *make('02C6', {'ax': 0xFFE4, 'dx': 0xFFFF, 'bx': 5, 'di': 0x6C, 'es': 0x40}, script={'tick': [5, 5, 5, 6]}))
named("02C6: the count runs out first (carry set, the byte unchanged)", *make('02C6', {'ax': 2, 'dx': 0, 'bx': 5, 'di': 0x6C, 'es': 0x40}, script={'tick': [5, 5, 5, 5]}))
named("003B(): the Crt unit's start: the video mode (set to 3 when it is above 3 and not 7), the window (00F0), the attribute DS:DE16 = DE0C = (the attribute at the cursor) & 0x7F, the flags DE07, DE17, DE18 = 0, DE06 = 1; waits for the timer byte to change, counts how long it stays (02C6 from 0xFFFFFFE4) and divides the inverted count by 55 into the delay count DS:DE12; sets interrupt vector 1Bh to cs:0138", *make('003B', script={'10': [{'ax': 0x5003}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': ticks(3000), '21': [{}]}))
named("003B: mode 4 (graphics) is set to 3 as well", *make('003B', script={'10': [{'ax': 0x5004}, {}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': ticks(3000), '21': [{}]}))
named("003B: a mode above 3: set to 3 first", *make('003B', script={'10': [{'ax': 0x5005}, {}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': ticks(3000), '21': [{}]}))
named("003B: a fast machine: the count is so small that the division overflows (the run-time's error 200)", *make('003B', script={'10': [{'ax': 0x5003}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': ticks(2), '21': [{}]}))
named("033C(record): AssignCrt: the record gets the mode 0xD7B0, the buffer size 0x80, the buffer at record + 0x80, the open routine cs:0367 (the unit's segment) and a zero byte at +0x30; AX = record + 0x80, BX = SP; `retf 4`", *make('033C', args=[ORACLE.DS_SEG, 0xF926]))
named("000D(): the unit's initialisation: 003B, then the records DS:F926 (Input) and DS:FA26 (Output) assigned by 033C and opened by 26C9:056C and 26C9:0571", *make('000D', script={'10': [{'ax': 0x5003}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': ticks(3000), '21': [{}]}))
named("039F(record): the line editor of ReadLn: keys from 031A; printable characters stored and echoed up to the buffer size - 2; Backspace and ^S erase one (echo 8, 0x20, 8); Esc and ^A erase the line; ^D copies one character of the old line, ^F the rest; Return echoes a new line and stores 0Dh 0Ah; ^Z stores itself and ends when DS:DE07 is set; the position goes to the record's +0xA and +8 is zeroed; `retf 4`",
      *make('039F', args=[0x6000, 0x40], records=bytes(record_with(0x20)), script={'16': [{'ax': k} for k in (0x1E61, 0x3062, 0x2E63, 0x1C0D)], '10': [{'dx': 0x0500}] * 60}))
named("039F: Backspace erases", *make('039F', args=[0x6000, 0x40], records=bytes(record_with(0x20)), script={'16': [{'ax': k} for k in (0x1E61, 0x3062, 0x0E08, 0x2E63, 0x1C0D)], '10': [{'dx': 0x0500}] * 60}))
named("039F: Esc erases the whole line", *make('039F', args=[0x6000, 0x40], records=bytes(record_with(0x20)), script={'16': [{'ax': k} for k in (0x1E61, 0x3062, 0x011B, 0x2E63, 0x1C0D)], '10': [{'dx': 0x0500}] * 80}))
named("039F: ^D and ^F take the old line back", *make('039F', args=[0x6000, 0x40], records=bytes(record_with(0x20, length=4)), script={'16': [{'ax': k} for k in (0x0004, 0x0006, 0x1C0D)], '10': [{'dx': 0x0500}] * 60}))
named("039F: the buffer size limits the line", *make('039F', args=[0x6000, 0x40], records=bytes(record_with(4)), script={'16': [{'ax': k} for k in (0x1E61, 0x3062, 0x2E63, 0x1C0D)], '10': [{'dx': 0x0500}] * 60}))
named("039F: ^Z ends the line only when DS:DE07 is set", *make('039F', args=[0x6000, 0x40], put={0xDE07: 1}, records=bytes(record_with(0x20)), script={'16': [{'ax': k} for k in (0x1E61, 0x2C1A)], '10': [{'dx': 0x0500}] * 60}))


def counted(k):
    """A timer that stays on its byte for `k` reads of the delay loop (run-length coded)."""
    return {'10': [{'ax': 0x5003}, {'ax': 0x5003}, {'dx': 0x18}, {'ax': 0x0700}], 'tick': [10, 10, 11, (11, k), 12], '21': [{}]}


named("003B: the longest count the division takes: 3,604,452 reads of the delay loop give the quotient 0xFFFF", *make('003B', script=counted(3604452)))
named("003B: one more read and the quotient is 0x10000: the division overflows (the run-time's error 200)", *make('003B', script=counted(3604453)))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [make('003B', script=counted(k)) for k in list(range(1, 130)) + [219, 220, 221, 274, 275, 276, 55 * 256 - 28, 55 * 256 - 27, 55 * 256 - 26]]
    cases += [random_case(rng) for _ in range(500)]
    for name in ('0489', '0482', '04E2', '031A', '014E', '00A3', '00F0', '003B', '02C6', '033C', '039F'):
        cases += [random_case(rng, name) for _ in range(25)]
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
    for claim, name, regs, args, ds, regions, script in NAMED:
        want = machine(name, regs, args, ds, regions, script)
        if 'error' in want:
            out.append({'claim': claim, 'routine': name, 'error': want['error']})
            continue
        out.append({'claim': claim, 'routine': name, 'regs': {k: want['regs'][k] for k in ORACLE.REGS}, 'popped': want['popped'], 'calls': [list(c[:-1]) + [list(c[-1])] if c and isinstance(c[-1], tuple) else list(c) for c in want['calls']],
                    'data_changed': changed(ds, want['ds']), 'regions_changed': {k: changed(regions.get(k, b'').ljust(len(v), b'\0'), v) for k, v in want['regions'].items() if v != regions.get(k, b'').ljust(len(v), b'\0')}})
    return {'task': 'T489', 'what': 'the registers, the interrupts and stub calls (with their registers) and the bytes written by the 16 routines of 245A run as machine code from the listing bytes, the BIOS answers scripted', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"][:60]}: {str(old.get("calls", old))[:80]}, the routine gives {str(new.get("calls", new))[:80]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:700])
    if problems:
        return 1
    print(f'T489 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
        RECORD.write_text(json.dumps(build_record(), separators=(',', ':')) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
