#!/usr/bin/env python3
"""T286: the match engine's line tile set-up and phase start `0AB9:033E`, `0143`, `770E`, `6935`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T286/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the four), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, maps and scripts and on the boundary calls (the value of `0143`, the calls to the stubs, the record, the data segment, both maps)
    python3 runs/T286/check.py --record      write phase-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't286_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'phase-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '033E'): ('seg_0AB9_01.asm', 'ad72106417f29859ccab5ffb2f417c7a548f88fb70bac1575a6406abcf047d18', 53),
    ('0AB9', '0143'): ('seg_0AB9_01.asm', 'ce3d83347e0707305c049ac3990c11a232f26cad8d6d95282fabb8a98d851233', 96),
    ('0AB9', '770E'): ('seg_0AB9_12.asm', '6373adb0ae27adb9be2be8f142ba61c4827e4bc401a007764051782df5700475', 175),
    ('0AB9', '6935'): ('seg_0AB9_11.asm', '2f5b9500d68f4fbde4b0f62255269783faa9b49a6d51d4d0de94a4c69abac460', 51),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1A38'): ('seg_0AB9_03.asm', '5b0e7afbfbd915992313ff16006ccfa24affc4dff776a34769f5705697523b7c', 10),
    ('1998', '084B'): ('seg_1998_01.asm', '208999a813dac125251716010d442de685dc1540fc4d47961ab1a686cb4f985e', 26),
    ('1998', '087B'): ('seg_1998_01.asm', 'ba21eae75af1cd80f8d73536d673a241bcef91c3e77b67f24e36b5726c57b41e', 69),
    ('26C9', '0E1F'): ('seg_26C9_02.asm', 'b2193e0f7b945046a756e3ed43c4b9863208c0f99e08eefd5e10ee778f69a431', 45),
    ('24BC', '0402'): ('seg_24BC_01.asm', '916c6dbc107d804303f51203ab7adc323f602fadbc108b192ba9b77c51d76497', 19),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines
    ('seg_0AB9_01.asm', '033E', 'enter 2, 0'),
    ('seg_0AB9_01.asm', '0342', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_01.asm', '0346', 'jmp 0x34b'),
    ('seg_0AB9_01.asm', '0348', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_01.asm', '034B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_01.asm', '034E', 'cwde'),
    ('seg_0AB9_01.asm', '034F', 'imul di, ax, 7'),
    ('seg_0AB9_01.asm', '0352', 'push word ptr [di - 0x30d2]'),
    ('seg_0AB9_01.asm', '0356', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_01.asm', '0359', 'cwde'),
    ('seg_0AB9_01.asm', '035A', 'imul di, ax, 7'),
    ('seg_0AB9_01.asm', '035D', 'push word ptr [di - 0x30d0]'),
    ('seg_0AB9_01.asm', '0361', 'call 0x1cd6'),
    ('seg_0AB9_01.asm', '0364', 'cwde'),
    ('seg_0AB9_01.asm', '0365', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0367', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_01.asm', '036B', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '036D', 'inc ax'),
    ('seg_0AB9_01.asm', '036E', 'imul di, ax, 0x19'),
    ('seg_0AB9_01.asm', '0371', 'add di, 0xccef'),
    ('seg_0AB9_01.asm', '0375', 'push ds'),
    ('seg_0AB9_01.asm', '0376', 'push di'),
    ('seg_0AB9_01.asm', '0377', 'push cs'),
    ('seg_0AB9_01.asm', '0378', 'call 0x143'),
    ('seg_0AB9_01.asm', '037B', 'add ax, 0x500'),
    ('seg_0AB9_01.asm', '037E', 'mov dx, ax'),
    ('seg_0AB9_01.asm', '0380', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_01.asm', '0383', 'cwde'),
    ('seg_0AB9_01.asm', '0384', 'imul di, ax, 7'),
    ('seg_0AB9_01.asm', '0387', 'mov word ptr [di - 0x30ce], dx'),
    ('seg_0AB9_01.asm', '038B', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_01.asm', '038F', 'jne 0x348'),
    ('seg_0AB9_01.asm', '0391', 'push word ptr [0xcf3c]'),
    ('seg_0AB9_01.asm', '0395', 'push word ptr [0xcf3e]'),
    ('seg_0AB9_01.asm', '0399', 'call 0x1cd6'),
    ('seg_0AB9_01.asm', '039C', 'cwde'),
    ('seg_0AB9_01.asm', '039D', 'mov di, ax'),
    ('seg_0AB9_01.asm', '039F', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_01.asm', '03A3', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '03A5', 'inc ax'),
    ('seg_0AB9_01.asm', '03A6', 'imul di, ax, 0x19'),
    ('seg_0AB9_01.asm', '03A9', 'add di, 0xccef'),
    ('seg_0AB9_01.asm', '03AD', 'push ds'),
    ('seg_0AB9_01.asm', '03AE', 'push di'),
    ('seg_0AB9_01.asm', '03AF', 'push cs'),
    ('seg_0AB9_01.asm', '03B0', 'call 0x143'),
    ('seg_0AB9_01.asm', '03B3', 'add ax, 0x500'),
    ('seg_0AB9_01.asm', '03B6', 'mov word ptr [0xcf40], ax'),
    ('seg_0AB9_01.asm', '03B9', 'leave'),
    ('seg_0AB9_01.asm', '03BA', 'ret'),
    ('seg_0AB9_01.asm', '0143', 'enter 6, 0'),
    ('seg_0AB9_01.asm', '0147', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '014A', 'push es'),
    ('seg_0AB9_01.asm', '014B', 'push di'),
    ('seg_0AB9_01.asm', '014C', 'push cs'),
    ('seg_0AB9_01.asm', '014D', 'call 0x1ecc'),
    ('seg_0AB9_01.asm', '0150', 'cmp al, 0xff'),
    ('seg_0AB9_01.asm', '0152', 'mov al, 0'),
    ('seg_0AB9_01.asm', '0154', 'jne 0x157'),
    ('seg_0AB9_01.asm', '0156', 'inc ax'),
    ('seg_0AB9_01.asm', '0157', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_01.asm', '015A', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_01.asm', '015D', 'cwde'),
    ('seg_0AB9_01.asm', '015E', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0160', 'mov al, byte ptr [di + 0x96a]'),
    ('seg_0AB9_01.asm', '0164', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0166', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_01.asm', '0169', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_01.asm', '016C', 'cmp al, byte ptr [bp + 0xd]'),
    ('seg_0AB9_01.asm', '016F', 'je 0x1ba'),
    ('seg_0AB9_01.asm', '0171', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '0174', 'push es'),
    ('seg_0AB9_01.asm', '0175', 'push di'),
    ('seg_0AB9_01.asm', '0176', 'push cs'),
    ('seg_0AB9_01.asm', '0177', 'call 0x1ecc'),
    ('seg_0AB9_01.asm', '017A', 'cwde'),
    ('seg_0AB9_01.asm', '017B', 'mov dx, ax'),
    ('seg_0AB9_01.asm', '017D', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_01.asm', '0180', 'cwde'),
    ('seg_0AB9_01.asm', '0181', 'mul dx'),
    ('seg_0AB9_01.asm', '0183', 'push ax'),
    ('seg_0AB9_01.asm', '0184', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '0187', 'push es'),
    ('seg_0AB9_01.asm', '0188', 'push di'),
    ('seg_0AB9_01.asm', '0189', 'push cs'),
    ('seg_0AB9_01.asm', '018A', 'call 0x1ecc'),
    ('seg_0AB9_01.asm', '018D', 'cwde'),
    ('seg_0AB9_01.asm', '018E', 'mov dx, ax'),
    ('seg_0AB9_01.asm', '0190', 'mov al, byte ptr [bp + 0xd]'),
    ('seg_0AB9_01.asm', '0193', 'cwde'),
    ('seg_0AB9_01.asm', '0194', 'mul dx'),
    ('seg_0AB9_01.asm', '0196', 'pop dx'),
    ('seg_0AB9_01.asm', '0197', 'cmp ax, dx'),
    ('seg_0AB9_01.asm', '0199', 'mov al, 0'),
    ('seg_0AB9_01.asm', '019B', 'jle 0x19e'),
    ('seg_0AB9_01.asm', '019D', 'inc ax'),
    ('seg_0AB9_01.asm', '019E', 'cmp al, byte ptr [bp - 3]'),
    ('seg_0AB9_01.asm', '01A1', 'mov al, 0'),
    ('seg_0AB9_01.asm', '01A3', 'jne 0x1a6'),
    ('seg_0AB9_01.asm', '01A5', 'inc ax'),
    ('seg_0AB9_01.asm', '01A6', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_01.asm', '01A9', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_01.asm', '01AC', 'cwde'),
    ('seg_0AB9_01.asm', '01AD', 'mov di, ax'),
    ('seg_0AB9_01.asm', '01AF', 'mov al, byte ptr [di + 0x96a]'),
    ('seg_0AB9_01.asm', '01B3', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '01B5', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_01.asm', '01B8', 'jmp 0x1cc'),
    ('seg_0AB9_01.asm', '01BA', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_01.asm', '01BD', 'cmp al, byte ptr [bp + 0xc]'),
    ('seg_0AB9_01.asm', '01C0', 'je 0x1cc'),
    ('seg_0AB9_01.asm', '01C2', 'mov al, byte ptr [0x96b]'),
    ('seg_0AB9_01.asm', '01C5', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '01C7', 'inc ax'),
    ('seg_0AB9_01.asm', '01C8', 'inc ax'),
    ('seg_0AB9_01.asm', '01C9', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_01.asm', '01CC', 'add word ptr [bp - 6], 6'),
    ('seg_0AB9_01.asm', '01D0', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '01D3', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_01.asm', '01D7', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '01D9', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_01.asm', '01DC', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_01.asm', '01DF', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_01.asm', '01E2', 'cmp al, byte ptr [bp + 0xc]'),
    ('seg_0AB9_01.asm', '01E5', 'jne 0x1ef'),
    ('seg_0AB9_01.asm', '01E7', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_0AB9_01.asm', '01EA', 'cmp al, byte ptr [bp + 0xd]'),
    ('seg_0AB9_01.asm', '01ED', 'je 0x200'),
    ('seg_0AB9_01.asm', '01EF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '01F2', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_01.asm', '01F7', 'mov al, 0'),
    ('seg_0AB9_01.asm', '01F9', 'jne 0x1fc'),
    ('seg_0AB9_01.asm', '01FB', 'inc ax'),
    ('seg_0AB9_01.asm', '01FC', 'mov byte ptr es:[di + 6], al'),
    ('seg_0AB9_01.asm', '0200', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_01.asm', '0203', 'leave'),
    ('seg_0AB9_01.asm', '0204', 'retf 8'),
    ('seg_0AB9_12.asm', '770E', 'push bp'),
    ('seg_0AB9_12.asm', '770F', 'mov bp, sp'),
    ('seg_0AB9_12.asm', '7711', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_0AB9_12.asm', '7715', 'je 0x7793'),
    ('seg_0AB9_12.asm', '7717', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '771A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '771D', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_12.asm', '7721', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_12.asm', '7724', 'cwde'),
    ('seg_0AB9_12.asm', '7725', 'inc ax'),
    ('seg_0AB9_12.asm', '7726', 'mov byte ptr es:[di + 7], al'),
    ('seg_0AB9_12.asm', '772A', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '772E', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7732', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7734', 'jle 0x7737'),
    ('seg_0AB9_12.asm', '7736', 'inc ax'),
    ('seg_0AB9_12.asm', '7737', 'cwde'),
    ('seg_0AB9_12.asm', '7738', 'mov di, ax'),
    ('seg_0AB9_12.asm', '773A', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_12.asm', '773E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7741', 'add byte ptr es:[di + 1], al'),
    ('seg_0AB9_12.asm', '7745', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7749', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '774C', 'mov al, 0'),
    ('seg_0AB9_12.asm', '774E', 'jle 0x7751'),
    ('seg_0AB9_12.asm', '7750', 'inc ax'),
    ('seg_0AB9_12.asm', '7751', 'cwde'),
    ('seg_0AB9_12.asm', '7752', 'mov di, ax'),
    ('seg_0AB9_12.asm', '7754', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_12.asm', '7758', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '775B', 'add byte ptr es:[di], al'),
    ('seg_0AB9_12.asm', '775E', 'call 0x33e'),
    ('seg_0AB9_12.asm', '7761', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7764', 'push es'),
    ('seg_0AB9_12.asm', '7765', 'push di'),
    ('seg_0AB9_12.asm', '7766', 'call far 1998:087B'),
    ('seg_0AB9_12.asm', '776B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '776E', 'mov cx, word ptr es:[di + 4]'),
    ('seg_0AB9_12.asm', '7772', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7776', 'cwde'),
    ('seg_0AB9_12.asm', '7777', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '7779', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '777B', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '777E', 'cwde'),
    ('seg_0AB9_12.asm', '777F', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '7783', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_12.asm', '7787', 'add di, ax'),
    ('seg_0AB9_12.asm', '7789', 'add di, dx'),
    ('seg_0AB9_12.asm', '778B', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_0AB9_12.asm', '7790', 'jmp 0x78a8'),
    ('seg_0AB9_12.asm', '7793', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_12.asm', '7798', 'jle 0x77bd'),
    ('seg_0AB9_12.asm', '779A', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '779D', 'cwde'),
    ('seg_0AB9_12.asm', '779E', 'inc ax'),
    ('seg_0AB9_12.asm', '779F', 'cdq'),
    ('seg_0AB9_12.asm', '77A0', 'push dx'),
    ('seg_0AB9_12.asm', '77A1', 'push ax'),
    ('seg_0AB9_12.asm', '77A2', 'push 2'),
    ('seg_0AB9_12.asm', '77A4', 'call far 232A:076D'),
    ('seg_0AB9_12.asm', '77A9', 'add ax, 0x1e'),
    ('seg_0AB9_12.asm', '77AC', 'cdq'),
    ('seg_0AB9_12.asm', '77AD', 'push dx'),
    ('seg_0AB9_12.asm', '77AE', 'push ax'),
    ('seg_0AB9_12.asm', '77AF', 'call far 24BC:04FA'),
    ('seg_0AB9_12.asm', '77B4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '77B7', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_12.asm', '77BB', 'jmp 0x77e2'),
    ('seg_0AB9_12.asm', '77BD', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '77C0', 'cwde'),
    ('seg_0AB9_12.asm', '77C1', 'dec ax'),
    ('seg_0AB9_12.asm', '77C2', 'cdq'),
    ('seg_0AB9_12.asm', '77C3', 'push dx'),
    ('seg_0AB9_12.asm', '77C4', 'push ax'),
    ('seg_0AB9_12.asm', '77C5', 'push 2'),
    ('seg_0AB9_12.asm', '77C7', 'call far 232A:076D'),
    ('seg_0AB9_12.asm', '77CC', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '77CE', 'mov ax, 0xffe2'),
    ('seg_0AB9_12.asm', '77D1', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '77D3', 'cdq'),
    ('seg_0AB9_12.asm', '77D4', 'push dx'),
    ('seg_0AB9_12.asm', '77D5', 'push ax'),
    ('seg_0AB9_12.asm', '77D6', 'call far 24BC:04C0'),
    ('seg_0AB9_12.asm', '77DB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '77DE', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_12.asm', '77E2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '77E5', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '77E9', 'cwde'),
    ('seg_0AB9_12.asm', '77EA', 'cdq'),
    ('seg_0AB9_12.asm', '77EB', 'mov cx, 4'),
    ('seg_0AB9_12.asm', '77EE', 'idiv cx'),
    ('seg_0AB9_12.asm', '77F0', 'inc ax'),
    ('seg_0AB9_12.asm', '77F1', 'mov byte ptr es:[di + 7], al'),
    ('seg_0AB9_12.asm', '77F5', 'add di, 7'),
    ('seg_0AB9_12.asm', '77F9', 'push es'),
    ('seg_0AB9_12.asm', '77FA', 'push di'),
    ('seg_0AB9_12.asm', '77FB', 'push -5'),
    ('seg_0AB9_12.asm', '77FD', 'push 5'),
    ('seg_0AB9_12.asm', '77FF', 'call far 24BC:0402'),
    ('seg_0AB9_12.asm', '7804', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7807', 'mov ax, word ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '780B', 'cmp ax, word ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '780F', 'jne 0x7814'),
    ('seg_0AB9_12.asm', '7811', 'jmp 0x789b'),
    ('seg_0AB9_12.asm', '7814', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '7818', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '781C', 'je 0x7839'),
    ('seg_0AB9_12.asm', '781E', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '7822', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7826', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7828', 'jle 0x782b'),
    ('seg_0AB9_12.asm', '782A', 'inc ax'),
    ('seg_0AB9_12.asm', '782B', 'cwde'),
    ('seg_0AB9_12.asm', '782C', 'mov di, ax'),
    ('seg_0AB9_12.asm', '782E', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_12.asm', '7832', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7835', 'add byte ptr es:[di + 1], al'),
    ('seg_0AB9_12.asm', '7839', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '783C', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7840', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '7843', 'je 0x785e'),
    ('seg_0AB9_12.asm', '7845', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7849', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '784C', 'mov al, 0'),
    ('seg_0AB9_12.asm', '784E', 'jle 0x7851'),
    ('seg_0AB9_12.asm', '7850', 'inc ax'),
    ('seg_0AB9_12.asm', '7851', 'cwde'),
    ('seg_0AB9_12.asm', '7852', 'mov di, ax'),
    ('seg_0AB9_12.asm', '7854', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_12.asm', '7858', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '785B', 'add byte ptr es:[di], al'),
    ('seg_0AB9_12.asm', '785E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7861', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7865', 'cwde'),
    ('seg_0AB9_12.asm', '7866', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '7868', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '786A', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '786D', 'cwde'),
    ('seg_0AB9_12.asm', '786E', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '7872', 'les di, ptr [0xd092]'),
    ('seg_0AB9_12.asm', '7876', 'add di, ax'),
    ('seg_0AB9_12.asm', '7878', 'add di, dx'),
    ('seg_0AB9_12.asm', '787A', 'mov al, byte ptr es:[di + 0x90e]'),
    ('seg_0AB9_12.asm', '787F', 'mov ah, 1'),
    ('seg_0AB9_12.asm', '7881', 'mov dx, 0x20'),
    ('seg_0AB9_12.asm', '7884', 'call far 26C9:0E1F'),
    ('seg_0AB9_12.asm', '7889', 'mov di, dx'),
    ('seg_0AB9_12.asm', '788B', 'test byte ptr [di + 0xd36], al'),
    ('seg_0AB9_12.asm', '788F', 'je 0x789b'),
    ('seg_0AB9_12.asm', '7891', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7894', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '7898', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_12.asm', '789B', 'call 0x33e'),
    ('seg_0AB9_12.asm', '789E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '78A1', 'push es'),
    ('seg_0AB9_12.asm', '78A2', 'push di'),
    ('seg_0AB9_12.asm', '78A3', 'call far 1998:087B'),
    ('seg_0AB9_12.asm', '78A8', 'leave'),
    ('seg_0AB9_12.asm', '78A9', 'retf 6'),
    ('seg_0AB9_11.asm', '6935', 'enter 2, 0'),
    ('seg_0AB9_11.asm', '6939', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_11.asm', '693E', 'push 4'),
    ('seg_0AB9_11.asm', '6940', 'call far 1998:01E0'),
    ('seg_0AB9_11.asm', '6945', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_11.asm', '694A', 'jmp 0x694f'),
    ('seg_0AB9_11.asm', '694C', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '694F', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_11.asm', '6952', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6954', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6957', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '695B', 'push ds'),
    ('seg_0AB9_11.asm', '695C', 'push di'),
    ('seg_0AB9_11.asm', '695D', 'push cs'),
    ('seg_0AB9_11.asm', '695E', 'call 0x6e28'),
    ('seg_0AB9_11.asm', '6961', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_11.asm', '6965', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_11.asm', '6969', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '696B', 'shl ax, 2'),
    ('seg_0AB9_11.asm', '696E', 'push ax'),
    ('seg_0AB9_11.asm', '696F', 'call far 1998:00D6'),
    ('seg_0AB9_11.asm', '6974', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '6977', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6979', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '697C', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6980', 'push ds'),
    ('seg_0AB9_11.asm', '6981', 'push di'),
    ('seg_0AB9_11.asm', '6982', 'push cs'),
    ('seg_0AB9_11.asm', '6983', 'call 0x6e28'),
    ('seg_0AB9_11.asm', '6986', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_11.asm', '698A', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_11.asm', '698E', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6990', 'shl ax, 2'),
    ('seg_0AB9_11.asm', '6993', 'push ax'),
    ('seg_0AB9_11.asm', '6994', 'call far 1998:00D6'),
    ('seg_0AB9_11.asm', '6999', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '699C', 'push ax'),
    ('seg_0AB9_11.asm', '699D', 'mov di, 0xcf3c'),
    ('seg_0AB9_11.asm', '69A0', 'push ds'),
    ('seg_0AB9_11.asm', '69A1', 'push di'),
    ('seg_0AB9_11.asm', '69A2', 'push cs'),
    ('seg_0AB9_11.asm', '69A3', 'call 0x770e'),
    ('seg_0AB9_11.asm', '69A6', 'cmp word ptr [bp - 2], 0xa'),
    ('seg_0AB9_11.asm', '69AA', 'jne 0x694c'),
    ('seg_0AB9_11.asm', '69AC', 'call 0x1a38'),
    ('seg_0AB9_11.asm', '69AF', 'mov byte ptr [0xd09e], 0'),
    ('seg_0AB9_11.asm', '69B4', 'leave'),
    ('seg_0AB9_11.asm', '69B5', 'ret 2'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0D36, 0x0D56), (0x096A, 0x096C)]      # DIRECTION, SLOT, BLOCKED, SPRITE_BASE
TABLES_SHA = '5a945b601b68f298767f1b6c75f187288980cd2c4f4cd922a71248dcb2e6f27c'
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
        problems.append('the tables at DS:A338, 0D56, 0D36 and 096A changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.BLOCKED) + list(model.SPRITE_BASE):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
MAP_SIZE = ORACLE.MAP_SIZE
VALUE_ROUTINES = ('0143',)


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w4=300` a word at +4 (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def world(actor_index=3, turn=0, turn_word=0, y=0, x=0, **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads, the bytes `CF47` and `CF46`; other bytes by address (`D0B8=1`, the key is the whole address)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    ds[0xCF47] = y & 0xFF
    ds[0xCF46] = x & 0xFF
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    return bytes(put(bytearray(32), 0, **fields))


def cells(**at):
    """A map of 64 KiB with the cells given as `r<row>c<col>=(tile byte, kind byte)` (`m` for a minus)."""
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
    ds[0xD0A0] = rng.choice([0, 0, 3, 14, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46] = rng.choice([0, 1, 2, 3, 0xFB, 0xFF, 0x25, 0xDB, rng.randrange(256)])
    ds[0xCF47] = rng.choice([0, 1, 2, 5, 0x0A, 0x14, 0xF0, 0xE6, 0xFB, 0xFF, 8, rng.randrange(256)])
    ds[0xD074] = rng.choice([0, 0, 1])
    ds[0xD0BC] = rng.choice([0, 1])
    cellbytes = [0, 1, 2, 3, 5, 6, 7, 8, 9, 0xF8, 0xF7, 0xFB, 0xFE, 0xFF]
    for side in range(2):
        put(ds, MODEL.LINE_RECORDS + 7 * side, b0=rng.choice(cellbytes), b1=rng.choice(cellbytes), b2=rng.choice(cellbytes), b3=rng.choice(cellbytes), w4=rng.randrange(65536))
    put(ds, MODEL.LINE_AT, b0=rng.choice(cellbytes), b1=rng.choice(cellbytes), b2=rng.choice(cellbytes), b3=rng.choice(cellbytes), b7=rng.choice(cellbytes), b8=rng.choice(cellbytes))
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b6=rng.choice([0, 1, 1, rng.randrange(256)]), b7=rng.choice([i, i, 1, 12, rng.randrange(25)]))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[6] = rng.choice([0, 1, 1, rng.randrange(256)])
    record[7] = rng.choice([0, 1, 2, 3, 5, 11, 12, 13, 22, rng.randrange(256)])
    rows = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    map_a = random_map(rng) if name in ('770E', '6935') else bytes(MAP_SIZE)
    map_b = random_map(rng) if name in ('770E', '6935') else bytes(MAP_SIZE)
    table2 = bytes(rng.choice([0, 1, 2, 3, 0x40, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.TABLE2_SIZE))
    script = {'0D01': [rng.choice([0, 1, 2, 3, 4]) for _ in range(12)] + [1] * 40}
    if name == '0143':
        args = [rng.choice([0, 0x0101, 0x0100, 1, rng.randrange(65536)]), rng.choice([0, 0x0101, 0x0001, 0x0100, rng.randrange(65536)])]
    elif name == '770E':
        args = [rng.choice([0, 1, 0x100, 0x101])]
    elif name == '6935':
        args = [rng.choice([0, 1, 0x100, 0x101])]
    else:
        args = []
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), rows, map_a, map_b, table2, script


HELPERS = []


def machine(name, args, rec_, ds, rows, map_a, map_b, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, b'', b'', script, map_a, map_b, table2)


def compare(name, args, rec_, ds, rows, map_a, map_b, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the two maps, the stack."""
    want = machine(name, args, rec_, ds, rows, map_a, map_b, table2, script)
    try:
        value, calls, r2, d2, a2, b2 = model.rule(name, args, rec_, ds, rows, map_a, map_b, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['ax'] if name in VALUE_ROUTINES else None
    if got != value or want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or want['map_a'] != a2 or want['map_b'] != b2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; record {want["rec"][:32] == r2.ljust(32, bytes(1))[:32]} '
                f'data segment differs at {changed} maps {want["map_a"] == a2} {want["map_b"] == b2} stack {want["balanced"]}')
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
                break
    return problems


NAMED = []          # (claim, routine, args, record, data segment, rows, map a, map b, table2, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, map_a=None, map_b=None, table2=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(MAP_SIZE) if map_a is None else map_a, bytes(MAP_SIZE) if map_b is None else map_b, bytes(ORACLE.TABLE2_SIZE) if table2 is None else table2, script or {}))


named('0143: the record facing forward, no move: the base plus 6', '0143', [0, 0], record=rec(b7=3, b6=0))
named('0143: a move in x only: the base +2 and the toggle', '0143', [0x0001, 0x0000], record=rec(b7=3, b6=0))
named('0143: a move in y', '0143', [0x0100, 0x0000], record=rec(b7=3, b6=1))
named('033E: the three tiles from the actor of the slot', '033E', ds=world(3))
named('770E: flag set: the line follows CF46/CF47', '770E', [1], ds=world(3, y=5, x=2), map_a=cells(), map_b=cells())
named('770E: flag clear: draws random(2)', '770E', [0], ds=world(3, y=5, x=2), script={'0D01': [1]})
named('770E: flag clear, y below 0', '770E', [0], ds=world(3, y=0xFB, x=2), script={'0D01': [1]})
named('6935: ten rounds', '6935', [0], ds=world(3, y=5, x=2), script={'0D01': [1] * 10}, table2=bytes([0, 0, 3]) + bytes(253))


def scenario_case(rng, name):
    return random_case(rng, name)


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [scenario_case(rng, name) for _ in range(800)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, map_a, map_b, table2, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, map_a, map_b, table2, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, map_a, map_b, table2, script in NAMED:
        want = machine(routine, args, record, ds, rows, map_a, map_b, table2, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] if routine in VALUE_ROUTINES else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'map_a_changed': changed(map_a, want['map_a']),
                    'map_b_changed': changed(map_b, want['map_b']), 'balanced': want['balanced']})
    return {'task': 'T286', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:033E, 0143, 770E and 6935 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T286 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
