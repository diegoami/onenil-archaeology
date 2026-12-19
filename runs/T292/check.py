#!/usr/bin/env python3
"""T292: the match engine's event queue and scene set-up `0AB9:0F94`, `0F42`, `0E45`, `0D7E`, `4F95`, `0207`, `02D7`, `03BB`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T292/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the eight), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, teams and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment)
    python3 runs/T292/check.py --record      write queue-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't292_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'queue-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '0F94'): ('seg_0AB9_02.asm', 'b5f380f117989b0ec1c4aed961f4253647ac5a4f9c8d7aa68a730f1fc574801b', 47),
    ('0AB9', '0F42'): ('seg_0AB9_02.asm', '0fc54930f142d1f8eb9c654dcb16b107bec359dbe31139e1472b8257c736274e', 32),
    ('0AB9', '0E45'): ('seg_0AB9_02.asm', 'ba5b565382c1468a7989ca5d84f2731307141c5ff7dadecfb1dd5dead2a56aea', 99),
    ('0AB9', '0D7E'): ('seg_0AB9_02.asm', 'edf8cb99fb6871fcc56350431d2e362cf66ba77bb277f59023a278001151f0ba', 77),
    ('0AB9', '4F95'): ('seg_0AB9_08.asm', 'd0aa222e840061793cf583856adb20708de59cd2bcceb711af0e36fd1d707d6e', 102),
    ('0AB9', '0207'): ('seg_0AB9_01.asm', '9890dc5cce55b705ba7836dd3e1909f6fadfd7dc03794389c1355607ebc54bd5', 95),
    ('0AB9', '02D7'): ('seg_0AB9_01.asm', 'bb616278ef1cb2e41891e0689ba2278184e896ee8e79f87f95d54bc1715b8030', 48),
    ('0AB9', '03BB'): ('seg_0AB9_01.asm', '706f47e59b9e3bd6ec347ce654ba20a25404f32dcc033cb462b67d91401a3a71', 20),
    ('0AB9', '0143'): ('seg_0AB9_01.asm', 'ce3d83347e0707305c049ac3990c11a232f26cad8d6d95282fabb8a98d851233', 96),
    ('0AB9', '033E'): ('seg_0AB9_01.asm', 'ad72106417f29859ccab5ffb2f417c7a548f88fb70bac1575a6406abcf047d18', 53),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1CA1'): ('seg_0AB9_03.asm', '26401b0164497a58ed32437adf8946a1820406e2204dfff73112f56f0ea94103', 9),
    ('0AB9', '1D3A'): ('seg_0AB9_03.asm', 'fa477f9dc35287c5b39db454793c3b36a984a12b92218d222d01820031128541', 40),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F5E'): ('seg_0AB9_03.asm', 'fea060affc951bf8fb8c3d4621b4d77617e7aafe3217cda8e8772267d8687890', 29),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the eight routines
    ('seg_0AB9_02.asm', '0F94', 'enter 4, 0'),
    ('seg_0AB9_02.asm', '0F98', 'push bp'),
    ('seg_0AB9_02.asm', '0F99', 'call 0xf42'),
    ('seg_0AB9_02.asm', '0F9C', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_02.asm', '0F9F', 'push ax'),
    ('seg_0AB9_02.asm', '0FA0', 'push word ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '0FA3', 'push word ptr [bp + 6]'),
    ('seg_0AB9_02.asm', '0FA6', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0FA9', 'push ax'),
    ('seg_0AB9_02.asm', '0FAA', 'call 0xe45'),
    ('seg_0AB9_02.asm', '0FAD', 'or al, al'),
    ('seg_0AB9_02.asm', '0FAF', 'je 0xffc'),
    ('seg_0AB9_02.asm', '0FB1', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0FB4', 'add ax, 0xfffe'),
    ('seg_0AB9_02.asm', '0FB7', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '0FBA', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0FBD', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0FC0', 'jl 0xfee'),
    ('seg_0AB9_02.asm', '0FC2', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_02.asm', '0FC5', 'jmp 0xfca'),
    ('seg_0AB9_02.asm', '0FC7', 'dec word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0FCA', 'cmp word ptr [bp - 2], 0'),
    ('seg_0AB9_02.asm', '0FCE', 'jle 0xfe6'),
    ('seg_0AB9_02.asm', '0FD0', 'push word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0FD3', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0FD6', 'sub ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0FD9', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '0FDB', 'mov ax, 4'),
    ('seg_0AB9_02.asm', '0FDE', 'sub ax, dx'),
    ('seg_0AB9_02.asm', '0FE0', 'push ax'),
    ('seg_0AB9_02.asm', '0FE1', 'push 0x2a'),
    ('seg_0AB9_02.asm', '0FE3', 'call 0x9bd'),
    ('seg_0AB9_02.asm', '0FE6', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0FE9', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0FEC', 'jne 0xfc7'),
    ('seg_0AB9_02.asm', '0FEE', 'mov ax, word ptr [0xd08a]'),
    ('seg_0AB9_02.asm', '0FF1', 'mov dx, word ptr [0xd08c]'),
    ('seg_0AB9_02.asm', '0FF5', 'mov word ptr [0xd09a], ax'),
    ('seg_0AB9_02.asm', '0FF8', 'mov word ptr [0xd09c], dx'),
    ('seg_0AB9_02.asm', '0FFC', 'leave'),
    ('seg_0AB9_02.asm', '0FFD', 'ret 8'),
    ('seg_0AB9_02.asm', '0F42', 'enter 4, 0'),
    ('seg_0AB9_02.asm', '0F46', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0F49', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_0AB9_02.asm', '0F4D', 'cwde'),
    ('seg_0AB9_02.asm', '0F4E', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0F50', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '0F54', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '0F56', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0F59', 'add ax, word ptr ss:[di + 8]'),
    ('seg_0AB9_02.asm', '0F5D', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '0F60', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '0F64', 'push ds'),
    ('seg_0AB9_02.asm', '0F65', 'pop es'),
    ('seg_0AB9_02.asm', '0F66', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0F69', 'mov al, byte ptr ss:[di + 4]'),
    ('seg_0AB9_02.asm', '0F6D', 'cwde'),
    ('seg_0AB9_02.asm', '0F6E', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0F70', 'mov al, byte ptr [di + 0x97a]'),
    ('seg_0AB9_02.asm', '0F74', 'cwde'),
    ('seg_0AB9_02.asm', '0F75', 'mov cx, ax'),
    ('seg_0AB9_02.asm', '0F77', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0F7A', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_0AB9_02.asm', '0F7E', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '0F80', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '0F82', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_0AB9_02.asm', '0F86', 'cwde'),
    ('seg_0AB9_02.asm', '0F87', 'imul di, ax, 0x28'),
    ('seg_0AB9_02.asm', '0F8A', 'add di, dx'),
    ('seg_0AB9_02.asm', '0F8C', 'add word ptr [di - 0x2eba], cx'),
    ('seg_0AB9_02.asm', '0F90', 'leave'),
    ('seg_0AB9_02.asm', '0F91', 'ret 2'),
    ('seg_0AB9_02.asm', '0E45', 'enter 0xc, 0'),
    ('seg_0AB9_02.asm', '0E49', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_02.asm', '0E4D', 'cmp word ptr [0x380], 0'),
    ('seg_0AB9_02.asm', '0E52', 'je 0xe5f'),
    ('seg_0AB9_02.asm', '0E54', 'push bp'),
    ('seg_0AB9_02.asm', '0E55', 'call 0xd7e'),
    ('seg_0AB9_02.asm', '0E58', 'or al, al'),
    ('seg_0AB9_02.asm', '0E5A', 'jne 0xe5f'),
    ('seg_0AB9_02.asm', '0E5C', 'jmp 0xf3b'),
    ('seg_0AB9_02.asm', '0E5F', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_02.asm', '0E62', 'cwde'),
    ('seg_0AB9_02.asm', '0E63', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0E65', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0E67', 'inc word ptr [di - 0x2e40]'),
    ('seg_0AB9_02.asm', '0E6B', 'mov di, 0x380'),
    ('seg_0AB9_02.asm', '0E6E', 'push ds'),
    ('seg_0AB9_02.asm', '0E6F', 'push di'),
    ('seg_0AB9_02.asm', '0E70', 'push 1'),
    ('seg_0AB9_02.asm', '0E72', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0E75', 'push 1'),
    ('seg_0AB9_02.asm', '0E77', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0E7C', 'mov di, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0E80', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0E82', 'mov si, di'),
    ('seg_0AB9_02.asm', '0E84', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0E86', 'add di, si'),
    ('seg_0AB9_02.asm', '0E88', 'add di, 0xa52a'),
    ('seg_0AB9_02.asm', '0E8C', 'push ds'),
    ('seg_0AB9_02.asm', '0E8D', 'pop es'),
    ('seg_0AB9_02.asm', '0E8E', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_02.asm', '0E91', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_02.asm', '0E94', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_02.asm', '0E97', 'cwde'),
    ('seg_0AB9_02.asm', '0E98', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0E9A', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0E9C', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '0EA1', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '0EA5', 'add di, ax'),
    ('seg_0AB9_02.asm', '0EA7', 'add di, 0xffc2'),
    ('seg_0AB9_02.asm', '0EAB', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_02.asm', '0EAE', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_02.asm', '0EB1', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0EB4', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0EB7', 'mov byte ptr es:[di], al'),
    ('seg_0AB9_02.asm', '0EBA', 'cmp word ptr [bp + 8], 0'),
    ('seg_0AB9_02.asm', '0EBE', 'jbe 0xed7'),
    ('seg_0AB9_02.asm', '0EC0', 'mov ax, word ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '0EC3', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '0EC5', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '0EC8', 'add di, ax'),
    ('seg_0AB9_02.asm', '0ECA', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '0ECE', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0ED1', 'mov word ptr es:[di + 1], ax'),
    ('seg_0AB9_02.asm', '0ED5', 'jmp 0xee0'),
    ('seg_0AB9_02.asm', '0ED7', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0EDA', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '0EDC', 'mov word ptr es:[di + 1], ax'),
    ('seg_0AB9_02.asm', '0EE0', 'cmp word ptr [bp + 6], 0'),
    ('seg_0AB9_02.asm', '0EE4', 'jbe 0xefd'),
    ('seg_0AB9_02.asm', '0EE6', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_02.asm', '0EE9', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '0EEB', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '0EEE', 'add di, ax'),
    ('seg_0AB9_02.asm', '0EF0', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '0EF4', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0EF7', 'mov word ptr es:[di + 3], ax'),
    ('seg_0AB9_02.asm', '0EFB', 'jmp 0xf06'),
    ('seg_0AB9_02.asm', '0EFD', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0F00', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '0F02', 'mov word ptr es:[di + 3], ax'),
    ('seg_0AB9_02.asm', '0F06', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_02.asm', '0F09', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '0F0C', 'mov byte ptr es:[di + 5], al'),
    ('seg_0AB9_02.asm', '0F10', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0F13', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '0F16', 'lea di, [bp - 4]'),
    ('seg_0AB9_02.asm', '0F19', 'push ss'),
    ('seg_0AB9_02.asm', '0F1A', 'push di'),
    ('seg_0AB9_02.asm', '0F1B', 'push 1'),
    ('seg_0AB9_02.asm', '0F1D', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0F20', 'push 1'),
    ('seg_0AB9_02.asm', '0F22', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0F27', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0F2A', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0F2C', 'mov si, di'),
    ('seg_0AB9_02.asm', '0F2E', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0F30', 'add di, si'),
    ('seg_0AB9_02.asm', '0F32', 'mov byte ptr [di - 0x5ad6], 0xff'),
    ('seg_0AB9_02.asm', '0F37', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_02.asm', '0F3B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '0F3E', 'leave'),
    ('seg_0AB9_02.asm', '0F3F', 'ret 8'),
    ('seg_0AB9_02.asm', '0D7E', 'enter 0xe, 0'),
    ('seg_0AB9_02.asm', '0D82', 'mov di, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0D86', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0D88', 'mov si, di'),
    ('seg_0AB9_02.asm', '0D8A', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0D8C', 'add di, si'),
    ('seg_0AB9_02.asm', '0D8E', 'add di, 0xa52a'),
    ('seg_0AB9_02.asm', '0D92', 'push ds'),
    ('seg_0AB9_02.asm', '0D93', 'pop es'),
    ('seg_0AB9_02.asm', '0D94', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_02.asm', '0D97', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_02.asm', '0D9A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0D9D', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_0AB9_02.asm', '0DA1', 'cwde'),
    ('seg_0AB9_02.asm', '0DA2', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0DA4', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0DA6', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '0DAB', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '0DAF', 'add di, ax'),
    ('seg_0AB9_02.asm', '0DB1', 'add di, 0xffc2'),
    ('seg_0AB9_02.asm', '0DB5', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_02.asm', '0DB8', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_02.asm', '0DBB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0DBE', 'cmp word ptr ss:[di + 8], 0'),
    ('seg_0AB9_02.asm', '0DC3', 'jne 0xdcc'),
    ('seg_0AB9_02.asm', '0DC5', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '0DC7', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '0DCA', 'jmp 0xde1'),
    ('seg_0AB9_02.asm', '0DCC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0DCF', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_0AB9_02.asm', '0DD3', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '0DD5', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0DD8', 'add di, ax'),
    ('seg_0AB9_02.asm', '0DDA', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '0DDE', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '0DE1', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0DE4', 'cmp word ptr ss:[di + 6], 0'),
    ('seg_0AB9_02.asm', '0DE9', 'jne 0xdf2'),
    ('seg_0AB9_02.asm', '0DEB', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '0DED', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '0DF0', 'jmp 0xe07'),
    ('seg_0AB9_02.asm', '0DF2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0DF5', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_0AB9_02.asm', '0DF9', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '0DFB', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0DFE', 'add di, ax'),
    ('seg_0AB9_02.asm', '0E00', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '0E04', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '0E07', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0E0A', 'mov al, byte ptr ss:[di + 4]'),
    ('seg_0AB9_02.asm', '0E0E', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_02.asm', '0E11', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_02.asm', '0E14', 'jne 0xe39'),
    ('seg_0AB9_02.asm', '0E16', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0E19', 'cmp ax, word ptr es:[di + 1]'),
    ('seg_0AB9_02.asm', '0E1D', 'jne 0xe39'),
    ('seg_0AB9_02.asm', '0E1F', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0E22', 'cmp ax, word ptr es:[di + 3]'),
    ('seg_0AB9_02.asm', '0E26', 'jne 0xe39'),
    ('seg_0AB9_02.asm', '0E28', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0AB9_02.asm', '0E2C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '0E2F', 'cmp al, byte ptr ss:[di + 0xa]'),
    ('seg_0AB9_02.asm', '0E33', 'jne 0xe39'),
    ('seg_0AB9_02.asm', '0E35', 'mov al, 0'),
    ('seg_0AB9_02.asm', '0E37', 'jmp 0xe3b'),
    ('seg_0AB9_02.asm', '0E39', 'mov al, 1'),
    ('seg_0AB9_02.asm', '0E3B', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_02.asm', '0E3E', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '0E41', 'leave'),
    ('seg_0AB9_02.asm', '0E42', 'ret 2'),
    ('seg_0AB9_08.asm', '4F95', 'enter 4, 0'),
    ('seg_0AB9_08.asm', '4F99', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4F9C', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4F9E', 'push ax'),
    ('seg_0AB9_08.asm', '4F9F', 'call 0'),
    ('seg_0AB9_08.asm', '4FA2', 'or al, al'),
    ('seg_0AB9_08.asm', '4FA4', 'je 0x4fe9'),
    ('seg_0AB9_08.asm', '4FA6', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4FA9', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4FAB', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '4FAE', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '4FB2', 'push ds'),
    ('seg_0AB9_08.asm', '4FB3', 'pop es'),
    ('seg_0AB9_08.asm', '4FB4', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_08.asm', '4FB7', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_08.asm', '4FBA', 'push word ptr es:[di + 0xa]'),
    ('seg_0AB9_08.asm', '4FBE', 'push es'),
    ('seg_0AB9_08.asm', '4FBF', 'push di'),
    ('seg_0AB9_08.asm', '4FC0', 'push cs'),
    ('seg_0AB9_08.asm', '4FC1', 'call 0x1f5e'),
    ('seg_0AB9_08.asm', '4FC4', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '4FC7', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_08.asm', '4FCB', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4FCE', 'cwde'),
    ('seg_0AB9_08.asm', '4FCF', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4FD1', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_08.asm', '4FD5', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4FD7', 'push ax'),
    ('seg_0AB9_08.asm', '4FD8', 'push 0xa'),
    ('seg_0AB9_08.asm', '4FDA', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '4FDF', 'inc ax'),
    ('seg_0AB9_08.asm', '4FE0', 'pop dx'),
    ('seg_0AB9_08.asm', '4FE1', 'add ax, dx'),
    ('seg_0AB9_08.asm', '4FE3', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_08.asm', '4FE6', 'call 0x1d3a'),
    ('seg_0AB9_08.asm', '4FE9', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4FEC', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4FEE', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '4FF1', 'add di, 0xccef'),
    ('seg_0AB9_08.asm', '4FF5', 'push ds'),
    ('seg_0AB9_08.asm', '4FF6', 'pop es'),
    ('seg_0AB9_08.asm', '4FF7', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_08.asm', '4FFA', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_08.asm', '4FFD', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_08.asm', '5002', 'je 0x500d'),
    ('seg_0AB9_08.asm', '5004', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_08.asm', '5007', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_08.asm', '500B', 'jmp 0x5081'),
    ('seg_0AB9_08.asm', '500D', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '5012', 'or al, al'),
    ('seg_0AB9_08.asm', '5014', 'je 0x504e'),
    ('seg_0AB9_08.asm', '5016', 'push 0x19'),
    ('seg_0AB9_08.asm', '5018', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '501D', 'add ax, 0xa'),
    ('seg_0AB9_08.asm', '5020', 'push ax'),
    ('seg_0AB9_08.asm', '5021', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '5024', 'push es'),
    ('seg_0AB9_08.asm', '5025', 'push di'),
    ('seg_0AB9_08.asm', '5026', 'push cs'),
    ('seg_0AB9_08.asm', '5027', 'call 0x1ecc'),
    ('seg_0AB9_08.asm', '502A', 'cwde'),
    ('seg_0AB9_08.asm', '502B', 'pop dx'),
    ('seg_0AB9_08.asm', '502C', 'mul dx'),
    ('seg_0AB9_08.asm', '502E', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '5031', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_08.asm', '5035', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '503A', 'cwde'),
    ('seg_0AB9_08.asm', '503B', 'mov di, ax'),
    ('seg_0AB9_08.asm', '503D', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_08.asm', '5041', 'cwde'),
    ('seg_0AB9_08.asm', '5042', 'imul ax, ax, 7'),
    ('seg_0AB9_08.asm', '5045', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '5048', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_08.asm', '504C', 'jmp 0x5081'),
    ('seg_0AB9_08.asm', '504E', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '5051', 'push es'),
    ('seg_0AB9_08.asm', '5052', 'push di'),
    ('seg_0AB9_08.asm', '5053', 'push cs'),
    ('seg_0AB9_08.asm', '5054', 'call 0x1ecc'),
    ('seg_0AB9_08.asm', '5057', 'cwde'),
    ('seg_0AB9_08.asm', '5058', 'imul ax, ax, 0x24'),
    ('seg_0AB9_08.asm', '505B', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '505E', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_08.asm', '5062', 'push 5'),
    ('seg_0AB9_08.asm', '5064', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '5069', 'push ax'),
    ('seg_0AB9_08.asm', '506A', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '506F', 'cwde'),
    ('seg_0AB9_08.asm', '5070', 'mov di, ax'),
    ('seg_0AB9_08.asm', '5072', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_08.asm', '5076', 'cwde'),
    ('seg_0AB9_08.asm', '5077', 'pop dx'),
    ('seg_0AB9_08.asm', '5078', 'mul dx'),
    ('seg_0AB9_08.asm', '507A', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '507D', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_08.asm', '5081', 'leave'),
    ('seg_0AB9_08.asm', '5082', 'ret'),
    ('seg_0AB9_01.asm', '0207', 'enter 2, 0'),
    ('seg_0AB9_01.asm', '020B', 'les di, ptr [0xd0c0]'),
    ('seg_0AB9_01.asm', '020F', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_01.asm', '0212', 'cmp al, 0'),
    ('seg_0AB9_01.asm', '0214', 'jne 0x230'),
    ('seg_0AB9_01.asm', '0216', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_01.asm', '0219', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_01.asm', '021D', 'push word ptr es:[di]'),
    ('seg_0AB9_01.asm', '0220', 'push word ptr es:[di + 2]'),
    ('seg_0AB9_01.asm', '0224', 'push es'),
    ('seg_0AB9_01.asm', '0225', 'push di'),
    ('seg_0AB9_01.asm', '0226', 'push cs'),
    ('seg_0AB9_01.asm', '0227', 'call 0x143'),
    ('seg_0AB9_01.asm', '022A', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_01.asm', '022D', 'jmp 0x2d0'),
    ('seg_0AB9_01.asm', '0230', 'cmp al, 1'),
    ('seg_0AB9_01.asm', '0232', 'jne 0x25a'),
    ('seg_0AB9_01.asm', '0234', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_01.asm', '0237', 'imul di, word ptr ss:[di - 2], 0x19'),
    ('seg_0AB9_01.asm', '023C', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_01.asm', '0240', 'shl ax, 3'),
    ('seg_0AB9_01.asm', '0243', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_01.asm', '0247', 'add di, ax'),
    ('seg_0AB9_01.asm', '0249', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_01.asm', '024D', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '024F', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0251', 'mov al, byte ptr [di - 0x78ea]'),
    ('seg_0AB9_01.asm', '0255', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_01.asm', '0258', 'jmp 0x2d0'),
    ('seg_0AB9_01.asm', '025A', 'cmp al, 2'),
    ('seg_0AB9_01.asm', '025C', 'jne 0x299'),
    ('seg_0AB9_01.asm', '025E', 'mov al, byte ptr [0xd0ac]'),
    ('seg_0AB9_01.asm', '0261', 'cwde'),
    ('seg_0AB9_01.asm', '0262', 'cdq'),
    ('seg_0AB9_01.asm', '0263', 'mov cx, ax'),
    ('seg_0AB9_01.asm', '0265', 'mov bx, dx'),
    ('seg_0AB9_01.asm', '0267', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_01.asm', '026A', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '026C', 'cmp dx, bx'),
    ('seg_0AB9_01.asm', '026E', 'jg 0x27a'),
    ('seg_0AB9_01.asm', '0270', 'jl 0x276'),
    ('seg_0AB9_01.asm', '0272', 'cmp ax, cx'),
    ('seg_0AB9_01.asm', '0274', 'ja 0x27a'),
    ('seg_0AB9_01.asm', '0276', 'mov al, 0'),
    ('seg_0AB9_01.asm', '0278', 'jmp 0x27c'),
    ('seg_0AB9_01.asm', '027A', 'mov al, 1'),
    ('seg_0AB9_01.asm', '027C', 'mov dl, al'),
    ('seg_0AB9_01.asm', '027E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_01.asm', '0281', 'cmp word ptr ss:[di - 2], 0xc'),
    ('seg_0AB9_01.asm', '0286', 'mov al, 0'),
    ('seg_0AB9_01.asm', '0288', 'jae 0x28b'),
    ('seg_0AB9_01.asm', '028A', 'inc ax'),
    ('seg_0AB9_01.asm', '028B', 'xor al, dl'),
    ('seg_0AB9_01.asm', '028D', 'cwde'),
    ('seg_0AB9_01.asm', '028E', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0290', 'mov al, byte ptr [di + 0x96e]'),
    ('seg_0AB9_01.asm', '0294', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_01.asm', '0297', 'jmp 0x2d0'),
    ('seg_0AB9_01.asm', '0299', 'cmp al, 3'),
    ('seg_0AB9_01.asm', '029B', 'jne 0x2b6'),
    ('seg_0AB9_01.asm', '029D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_01.asm', '02A0', 'cmp word ptr ss:[di - 2], 0xc'),
    ('seg_0AB9_01.asm', '02A5', 'mov al, 0'),
    ('seg_0AB9_01.asm', '02A7', 'jae 0x2aa'),
    ('seg_0AB9_01.asm', '02A9', 'inc ax'),
    ('seg_0AB9_01.asm', '02AA', 'cwde'),
    ('seg_0AB9_01.asm', '02AB', 'mov di, ax'),
    ('seg_0AB9_01.asm', '02AD', 'mov al, byte ptr [di + 0x96c]'),
    ('seg_0AB9_01.asm', '02B1', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_01.asm', '02B4', 'jmp 0x2d0'),
    ('seg_0AB9_01.asm', '02B6', 'cmp al, 4'),
    ('seg_0AB9_01.asm', '02B8', 'jne 0x2d0'),
    ('seg_0AB9_01.asm', '02BA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_01.asm', '02BD', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_0AB9_01.asm', '02C1', 'dec ax'),
    ('seg_0AB9_01.asm', '02C2', 'xor dx, dx'),
    ('seg_0AB9_01.asm', '02C4', 'mov cx, 0xb'),
    ('seg_0AB9_01.asm', '02C7', 'div cx'),
    ('seg_0AB9_01.asm', '02C9', 'xchg dx, ax'),
    ('seg_0AB9_01.asm', '02CA', 'add ax, 0x2f'),
    ('seg_0AB9_01.asm', '02CD', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_01.asm', '02D0', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_01.asm', '02D3', 'leave'),
    ('seg_0AB9_01.asm', '02D4', 'ret 2'),
    ('seg_0AB9_01.asm', '02D7', 'enter 2, 0'),
    ('seg_0AB9_01.asm', '02DB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '02DE', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_01.asm', '02E2', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '02E4', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_01.asm', '02E7', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_01.asm', '02EB', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '02ED', 'push ax'),
    ('seg_0AB9_01.asm', '02EE', 'call 0'),
    ('seg_0AB9_01.asm', '02F1', 'or al, al'),
    ('seg_0AB9_01.asm', '02F3', 'je 0x314'),
    ('seg_0AB9_01.asm', '02F5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '02F8', 'push es'),
    ('seg_0AB9_01.asm', '02F9', 'push di'),
    ('seg_0AB9_01.asm', '02FA', 'push cs'),
    ('seg_0AB9_01.asm', '02FB', 'call 0x1cbb'),
    ('seg_0AB9_01.asm', '02FE', 'cwde'),
    ('seg_0AB9_01.asm', '02FF', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0301', 'mov al, byte ptr [di - 0x2f36]'),
    ('seg_0AB9_01.asm', '0305', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0307', 'shl ax, 8'),
    ('seg_0AB9_01.asm', '030A', 'inc ax'),
    ('seg_0AB9_01.asm', '030B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '030E', 'mov word ptr es:[di + 4], ax'),
    ('seg_0AB9_01.asm', '0312', 'jmp 0x33a'),
    ('seg_0AB9_01.asm', '0314', 'push bp'),
    ('seg_0AB9_01.asm', '0315', 'call 0x207'),
    ('seg_0AB9_01.asm', '0318', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '031A', 'push ax'),
    ('seg_0AB9_01.asm', '031B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '031E', 'push es'),
    ('seg_0AB9_01.asm', '031F', 'push di'),
    ('seg_0AB9_01.asm', '0320', 'push cs'),
    ('seg_0AB9_01.asm', '0321', 'call 0x1cbb'),
    ('seg_0AB9_01.asm', '0324', 'cwde'),
    ('seg_0AB9_01.asm', '0325', 'mov di, ax'),
    ('seg_0AB9_01.asm', '0327', 'mov al, byte ptr [di - 0x2f38]'),
    ('seg_0AB9_01.asm', '032B', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '032D', 'shl ax, 8'),
    ('seg_0AB9_01.asm', '0330', 'pop dx'),
    ('seg_0AB9_01.asm', '0331', 'add ax, dx'),
    ('seg_0AB9_01.asm', '0333', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '0336', 'mov word ptr es:[di + 4], ax'),
    ('seg_0AB9_01.asm', '033A', 'leave'),
    ('seg_0AB9_01.asm', '033B', 'retf 4'),
    ('seg_0AB9_01.asm', '03BB', 'enter 2, 0'),
    ('seg_0AB9_01.asm', '03BF', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_01.asm', '03C4', 'jmp 0x3c9'),
    ('seg_0AB9_01.asm', '03C6', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_01.asm', '03C9', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_01.asm', '03CD', 'add di, 0xccef'),
    ('seg_0AB9_01.asm', '03D1', 'push ds'),
    ('seg_0AB9_01.asm', '03D2', 'push di'),
    ('seg_0AB9_01.asm', '03D3', 'push cs'),
    ('seg_0AB9_01.asm', '03D4', 'call 0x2d7'),
    ('seg_0AB9_01.asm', '03D7', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_01.asm', '03DB', 'jne 0x3c6'),
    ('seg_0AB9_01.asm', '03DD', 'call 0x33e'),
    ('seg_0AB9_01.asm', '03E0', 'leave'),
    ('seg_0AB9_01.asm', '03E1', 'ret'),
    ('seg_0AB9_01.asm', '03E2', '03E2                  db 01 20   ; .'),
]
TABLE_RANGES = [(0x0D56, 0x0D58), (0xA338, 0xA33A), (0x08FA, 0x09FA), (0x8716, 0x8816)]      # SLOT, DIRECTION, the weights and the mode tables (DS:097A + code, 096A ...), the roles' table
TABLES_SHA = 'ae12e46a28089463d0a8bf97a85b6793bcf57ff7288bf145a36e40987ffa384e'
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
        problems.append('the tables at DS:0D56, A338, 08FA ... 09F9 and 8716 ... changed')
    if list(raw[:4]) != list(model.SLOT) + list(model.DIRECTION):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {'0E45': 0xFF, '0D7E': 0xFF, '0207': 0xFF}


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


def world(actor_index=3, **fields):
    """A data segment: the actor `DS:D09F`; other bytes by address (`D0AC=1`, the key is the whole address)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD6E2:0xD6E8] = bytes([3, 0, 1, 0, 2, 0])      # the team numbers of the sides -1, 0, 1 (a team record is 62 bytes: the harness holds twelve)
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    return bytes(put(bytearray(32), 0, **fields))


def team_bytes(rng=None, wanted=None):
    """The team records: 12 records of 62 bytes; the words of a record random (or the given words in the slots of team 1)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    if rng is not None:
        for i in range(0, len(raw), 2):
            raw[i:i + 2] = rng.choice([0, 1, 5, 0x77, 0x1234, rng.randrange(65536)]).to_bytes(2, 'little')
    for i, w in enumerate(wanted or []):
        raw[2 * i:2 * i + 2] = w.to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0xB, 0xC, 0x10, 0x13, 0x16, 0x22, 0x7F, 0x80, 0xE6, 0xFB, 0xFD, 0xFF]
    for a in range(0xCC00, 0xD400):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0A0] = rng.choice([0, 0, 3, 11, 12, 13, 22])
    ds[0xD074] = rng.choice([0, 0, 1])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b6=rng.choice([0, 1, 1, rng.randrange(256)]), b7=rng.choice([i, i, 1, 11, 12, 13, 22, rng.randrange(25)]), w0e=rng.randrange(16),
            w0=rng.choice([0x0101, 0x0100, 0x0001, 0, rng.randrange(65536)]), w2=rng.choice([0x0101, 0x0100, 0x0001, 0, rng.randrange(65536)]), wa=rng.choice([0, 0x0101, 0x7F7F, rng.randrange(65536)]))
    for side in (0, 1):
        ds[0xD6E4 + 2 * side:0xD6E4 + 2 * side + 2] = rng.choice([1, 2, 3, rng.randrange(1, 13)]).to_bytes(2, 'little')
    ds[0xD6E2:0xD6E4] = rng.choice([1, 2, 3, rng.randrange(1, 13)]).to_bytes(2, 'little')
    count = rng.choice([0, 1, 2, 3, 5, 0x6A2, 0x6A3, 0x6A4, rng.randrange(0, 0x6A5)])
    ds[0x380:0x382] = count.to_bytes(2, 'little')
    for i in range(0xA52A + 6 * max(count - 3, 0), min(0xA52A + 6 * (count + 3), ACT)):
        ds[i] = rng.choice(small)
    raw = bytearray(team_bytes(rng))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[6] = rng.choice([0, 1, 1, rng.randrange(256)])
    record[7] = rng.randrange(0, 25)
    put(record, 0, w0=rng.choice([0x0101, 0x0100, 0x0001, 0, rng.randrange(65536)]), w2=rng.choice([0x0101, 0x0100, 0x0001, 0, rng.randrange(65536)]), wa=rng.choice([0, 0x0101, 0x7F7F, rng.randrange(65536)]))
    rows = bytes(rng.choice([0, 1, 2, 3, 5, 7, 0xB, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    mode = rng.choice([0, 1, 2, 3, 4])
    table2 = bytes([mode]) + bytes(rng.randrange(256) for _ in range(ORACLE.TABLE2_SIZE - 1))
    script = {'4F89': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(rng.randrange(0, 30))], '0D3F': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(6)],
              '0D01': [rng.choice([0, 1, 2, 3, 4, 5, 9, 0x18, rng.randrange(0x19)]) for _ in range(6)]}
    side = rng.choice([0, 1, 0xFF, 0x100, 0x101, 0x201])
    w8 = rng.choice([0, 1, 2, 5, 11, 0x1F, rng.randrange(32)])
    w6 = rng.choice([0, 1, 2, 5, 11, 0x1F, rng.randrange(32)])
    code = rng.choice([0, 1, 5, 0x20, 0x2B, 0x7F, 0x80, 0xFF, 0x142, rng.randrange(65536)])
    if rng.random() < 0.4 and name in ('0F94', '0E45', '0D7E') and count:                  # the new event equal to the last record: the duplicate
        at_n = 0xA52A + 6 * count
        s = side & 0xFF
        t = int.from_bytes(ds[0xD6E4 + 2 * (s - 256 if s > 127 else s):0xD6E4 + 2 * (s - 256 if s > 127 else s) + 2], 'little')
        def team_word(w):
            return 0 if w == 0 else int.from_bytes(raw[(t * 62 - 62 + 2 * w - 2) % len(raw):(t * 62 - 62 + 2 * w - 2) % len(raw) + 2].ljust(2, b'\0'), 'little')
        ds[at_n] = code & 0xFF
        ds[at_n + 1:at_n + 3] = team_word(w8).to_bytes(2, 'little')
        ds[at_n + 3:at_n + 5] = team_word(w6).to_bytes(2, 'little')
        ds[at_n + 5] = s
    if name in ('0F94', '0E45'):
        args = [side, w8, w6, code]
    elif name in ('0F42', '0D7E'):
        args = [code, w6, w8, side]
    elif name == '0207':
        args = [rng.randrange(0, 25)]
    else:
        args = []
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), rows, bytes(raw), table2, script


HELPERS = []


def machine(name, args, rec_, ds, rows, teams, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, b'', teams, script, b'', b'', table2)


def compare(name, args, rec_, ds, rows, teams, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, teams, table2, script)
    try:
        value, calls, r2, d2 = model.rule(name, args, rec_, ds, rows, teams, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['ax'] & VALUE_MASK[name] if name in VALUE_MASK else None
    if got != value or want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; '
                f'record {want["rec"][:32] == r2.ljust(32, bytes(1))[:32]} data segment differs at {changed} stack {want["balanced"]}')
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


NAMED = []          # (claim, routine, args, record, data segment, rows, teams, table2, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, teams=None, table2=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(ORACLE.TEAMS_SIZE) if teams is None else teams, bytes(ORACLE.TABLE2_SIZE) if table2 is None else table2, script or {}))


def mode(m):
    return bytes([m]) + bytes(ORACLE.TABLE2_SIZE - 1)


QUEUED = world(3)
put(QUEUED, 0x380, w0=5)
put(QUEUED, 0xA52A + 30, b0=0x20, w1=0x77, w3=0x88, b5=1)
TEAM = team_bytes(wanted=[0, 0x77, 0x88, 0x99])
named('0F42: the weight of the code is added to the word of the side and the player', '0F42', [0x20, 0, 2, 1])
named('0D7E: an empty queue is not a duplicate (1)', '0D7E', [0x20, 3, 2, 1], ds=world(3), teams=TEAM)
named('0D7E: the last record equal to the event: 0', '0D7E', [0x20, 3, 2, 1], ds=QUEUED, teams=TEAM)
named('0D7E: the last record with another code: 1', '0D7E', [0x21, 3, 2, 1], ds=QUEUED, teams=TEAM)
named('0E45: the first event: the count, the record, the end mark', '0E45', [1, 2, 3, 0x20], ds=world(3), teams=TEAM)
named('0E45: a duplicate is refused (0)', '0E45', [1, 2, 3, 0x20], ds=QUEUED, teams=TEAM)
named('0E45: the count wraps past 0x6A4', '0E45', [1, 0, 0, 0x20], ds=put(world(3), 0x380, w0=0x6A4), teams=TEAM)
named('0F94: the weight, the record and the three calls of 09BD', '0F94', [1, 2, 3, 0x20], ds=world(3), teams=TEAM)
named('0F94: a duplicate: only the weight', '0F94', [1, 2, 3, 0x20], ds=QUEUED, teams=TEAM)
named('4F95: a goalkeeper actor: his aim, a new actor of the side, the draws', '4F95', ds=world(1), script={'0D01': [4, 7, 5], '4F89': [0], '0D3F': [1, 0]})
named('4F95: D074 set: the aim is the position', '4F95', ds=world(3, D074=1))
named('4F95: the draw of one: the long aim', '4F95', ds=world(3), script={'0D3F': [1, 1], '0D01': [6]})
named('4F95: the draw of zero: the short aim', '4F95', ds=world(3), script={'0D3F': [0, 1], '0D01': [3]})
for m in range(5):
    named(f'0207: the mode {m}', '0207', [3 if m != 4 else 13], record=rec(b7=3, b6=0), ds=put(world(3, D0AC=1), ACT + 25 * 3, w0e=2), rows=bytes([0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 7, 0]) * 8, table2=mode(m))
named('02D7: a goalkeeper (scene index 1): the high byte of the side and 1', '02D7', record=rec(b7=1), ds=world(3, D0CA=7, D0C8=9))
named('02D7: another scene index: the high byte and the value of 0207', '02D7', record=rec(b7=5), ds=world(3, D0CA=7, D0C8=9), table2=mode(3))
named('03BB: the 22 records, then 033E', '03BB', ds=world(3, D0CA=7, D0C8=9), table2=mode(3))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(450)]
    for _ in range(300):                                                                      # the queue's duplicate test: an empty queue whose record 0 equals the event; the same event on another side byte
        name, args, record, ds, rows, teams, table2, script = random_case(rng, rng.choice(['0F94', '0E45', '0D7E']))
        ds = bytearray(ds)
        side, w8, w6, code = (args[0], args[1], args[2], args[3]) if name != '0D7E' else (args[3], args[2], args[1], args[0])
        if rng.random() < 0.5:
            w8 = w6 = 0
        args = [side, w8, w6, code] if name != '0D7E' else [code, w6, w8, side]
        for at_n in (0xA52A, 0xA52A + 6 * int.from_bytes(ds[0x380:0x382], 'little')):
            s = side & 0xFF
            t = int.from_bytes(ds[0xD6E4 + 2 * (s - 256 if s > 127 else s):0xD6E4 + 2 * (s - 256 if s > 127 else s) + 2], 'little')
            def team_word(w):
                return 0 if w == 0 else int.from_bytes(teams[(t * 62 - 62 + 2 * w - 2) % len(teams):(t * 62 - 62 + 2 * w - 2) % len(teams) + 2].ljust(2, b'\0'), 'little')
            ds[at_n] = code & 0xFF
            ds[at_n + 1:at_n + 3] = team_word(w8).to_bytes(2, 'little')
            ds[at_n + 3:at_n + 5] = team_word(w6).to_bytes(2, 'little')
            ds[at_n + 5] = s if rng.random() < 0.6 else (s + 1) & 0xFF
        ds[0x380:0x382] = rng.choice([0, 0, 1, 2]).to_bytes(2, 'little')
        cases.append((name, args, record, bytes(ds), rows, teams, table2, script))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, teams, table2, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, teams, table2, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, teams, table2, script in NAMED:
        want = machine(routine, args, record, ds, rows, teams, table2, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & VALUE_MASK[routine] if routine in VALUE_MASK else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T292', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:0F94, 0F42, 0E45, 0D7E, 4F95, 0207, 02D7 and 03BB run as machine code from the listing bytes', 'cases': out}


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
    print(f'T292 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
