#!/usr/bin/env python3
"""T289: the match engine's event helpers and set-up leaves `0AB9:1A18`, `1D89`, `1DB7`, `1DE2`, `1E28`, `2CB4`, `1D3A`, `1C1E`, `577F`, `4B14`, `5267`: the listing they are run from, the table they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T289/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the eleven), the table, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, teams and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment)
    python3 runs/T289/check.py --record      write leaves-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't289_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'leaves-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1A18'): ('seg_0AB9_03.asm', 'afdd7e5b002a53535d04fe2281c9f0c655da740c952507a661f6911da1b77047', 13),
    ('0AB9', '1D89'): ('seg_0AB9_03.asm', 'c7df8985bd176a237205698a03331f17ff3d28cf0ee9133c8c8f833309627b88', 22),
    ('0AB9', '1DB7'): ('seg_0AB9_03.asm', '99cbef1b4f2363be649629fdadbfff26ddeb14dc07bffe78aa7d58ab6d59288f', 22),
    ('0AB9', '1DE2'): ('seg_0AB9_03.asm', 'c0f57727dc547ee4c564c34b5f670fe49a8b14ce8498eff33b1bd13c6d7b52f8', 26),
    ('0AB9', '1E28'): ('seg_0AB9_03.asm', 'd3f1dc0cc4a541557d68fba4fa973f1580ebc8eb17b21bf9741b3614afb4cbfc', 22),
    ('0AB9', '2CB4'): ('seg_0AB9_05.asm', 'cb667627a72d50451ffefbb7f427e0b682196faabec4e0e5cba41969f1ade891', 12),
    ('0AB9', '1D3A'): ('seg_0AB9_03.asm', 'fa477f9dc35287c5b39db454793c3b36a984a12b92218d222d01820031128541', 40),
    ('0AB9', '1C1E'): ('seg_0AB9_03.asm', '07c1f8a38be9503461c0ee5a898d198ef91e48b2219efc57fc1e6b4f744d5adb', 44),
    ('0AB9', '577F'): ('seg_0AB9_09.asm', 'bbe796436814042b3e19ab78905d4851e99cf5c0fab630e8f95ec5a706a03af6', 39),
    ('0AB9', '4B14'): ('seg_0AB9_08.asm', '276718a50a1ab224fcd897d52c3b4242f4e072c39e405ad6b342212633dcdcc1', 26),
    ('0AB9', '5267'): ('seg_0AB9_09.asm', '4f900cc2e100ebc041e050f371f510ecc7e772cebf1a5ab96af94e85dcef2fb0', 35),
    ('0AB9', '1CA1'): ('seg_0AB9_03.asm', '26401b0164497a58ed32437adf8946a1820406e2204dfff73112f56f0ea94103', 9),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1E4E'): ('seg_0AB9_03.asm', '7d20ee29c52ba2366f7ea542669077a45ddd99465efdb84fb063b71315d41a94', 19),
    ('0AB9', '1E9F'): ('seg_0AB9_03.asm', '2b7be0e32a1ca9fe4831edcf13cfe57be63851c60d019abdb117a1d847a78157', 18),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '6F6E'): ('seg_0AB9_12.asm', 'eeffe88c26ce65eee1e6289a7a5b6632ae249e661a1b80a2ff988c608468a761', 14),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
}
CITED = [   # (file, address, the listing's text): every instruction of the eleven routines
    ('seg_0AB9_03.asm', '1A18', 'push bp'),
    ('seg_0AB9_03.asm', '1A19', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1A1B', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_03.asm', '1A1F', 'je 0x1a29'),
    ('seg_0AB9_03.asm', '1A21', 'mov word ptr [0xcf5a], 0xeaf'),
    ('seg_0AB9_03.asm', '1A27', 'jmp 0x1a2f'),
    ('seg_0AB9_03.asm', '1A29', 'mov word ptr [0xcf5a], 0xeae'),
    ('seg_0AB9_03.asm', '1A2F', 'mov byte ptr [0xd0bc], 1'),
    ('seg_0AB9_03.asm', '1A34', 'leave'),
    ('seg_0AB9_03.asm', '1A35', 'ret 2'),
    ('seg_0AB9_03.asm', '1D89', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1D8D', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_03.asm', '1D92', 'jbe 0x1dad'),
    ('seg_0AB9_03.asm', '1D94', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_03.asm', '1D97', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D99', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1D9C', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '1DA0', 'push ds'),
    ('seg_0AB9_03.asm', '1DA1', 'push di'),
    ('seg_0AB9_03.asm', '1DA2', 'push cs'),
    ('seg_0AB9_03.asm', '1DA3', 'call 0x1e9f'),
    ('seg_0AB9_03.asm', '1DA6', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1DA8', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_03.asm', '1DAB', 'jmp 0x1db2'),
    ('seg_0AB9_03.asm', '1DAD', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '1DAF', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_03.asm', '1DB2', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '1DB5', 'leave'),
    ('seg_0AB9_03.asm', '1DB6', 'ret'),
    ('seg_0AB9_03.asm', '1DB7', 'push bp'),
    ('seg_0AB9_03.asm', '1DB8', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1DBA', 'call 0x1cd6'),
    ('seg_0AB9_03.asm', '1DBD', 'push ax'),
    ('seg_0AB9_03.asm', '1DBE', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1DC1', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1DC3', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1DC6', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '1DCA', 'push ds'),
    ('seg_0AB9_03.asm', '1DCB', 'push di'),
    ('seg_0AB9_03.asm', '1DCC', 'push cs'),
    ('seg_0AB9_03.asm', '1DCD', 'call 0x1e9f'),
    ('seg_0AB9_03.asm', '1DD0', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1DD2', 'push ax'),
    ('seg_0AB9_03.asm', '1DD3', 'call 0x1d89'),
    ('seg_0AB9_03.asm', '1DD6', 'push ax'),
    ('seg_0AB9_03.asm', '1DD7', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_03.asm', '1DDA', 'push ax'),
    ('seg_0AB9_03.asm', '1DDB', 'call 0xf94'),
    ('seg_0AB9_03.asm', '1DDE', 'leave'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_03.asm', '1DE2', 'push bp'),
    ('seg_0AB9_03.asm', '1DE3', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1DE5', 'cmp byte ptr [0xd0a0], 0xc'),
    ('seg_0AB9_03.asm', '1DEA', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1DEC', 'jae 0x1def'),
    ('seg_0AB9_03.asm', '1DEE', 'inc ax'),
    ('seg_0AB9_03.asm', '1DEF', 'push ax'),
    ('seg_0AB9_03.asm', '1DF0', 'call 0x1d89'),
    ('seg_0AB9_03.asm', '1DF3', 'push ax'),
    ('seg_0AB9_03.asm', '1DF4', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1DF7', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1DF9', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1DFC', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '1E00', 'push ds'),
    ('seg_0AB9_03.asm', '1E01', 'push di'),
    ('seg_0AB9_03.asm', '1E02', 'push cs'),
    ('seg_0AB9_03.asm', '1E03', 'call 0x1e9f'),
    ('seg_0AB9_03.asm', '1E06', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1E08', 'push ax'),
    ('seg_0AB9_03.asm', '1E09', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_03.asm', '1E0C', 'push ax'),
    ('seg_0AB9_03.asm', '1E0D', 'call 0xf94'),
    ('seg_0AB9_03.asm', '1E10', 'leave'),
    ('seg_0AB9_03.asm', '1E11', 'ret 2'),
    ('seg_0AB9_03.asm', '1E28', 'push bp'),
    ('seg_0AB9_03.asm', '1E29', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1E2B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1E2E', 'push es'),
    ('seg_0AB9_03.asm', '1E2F', 'push di'),
    ('seg_0AB9_03.asm', '1E30', 'push cs'),
    ('seg_0AB9_03.asm', '1E31', 'call 0x1cbb'),
    ('seg_0AB9_03.asm', '1E34', 'push ax'),
    ('seg_0AB9_03.asm', '1E35', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1E38', 'push es'),
    ('seg_0AB9_03.asm', '1E39', 'push di'),
    ('seg_0AB9_03.asm', '1E3A', 'push cs'),
    ('seg_0AB9_03.asm', '1E3B', 'call 0x1e9f'),
    ('seg_0AB9_03.asm', '1E3E', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1E40', 'push ax'),
    ('seg_0AB9_03.asm', '1E41', 'push 0'),
    ('seg_0AB9_03.asm', '1E43', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1E46', 'push ax'),
    ('seg_0AB9_03.asm', '1E47', 'call 0xf94'),
    ('seg_0AB9_03.asm', '1E4A', 'leave'),
    ('seg_0AB9_03.asm', '1E4B', 'retf 6'),
    ('seg_0AB9_05.asm', '2CB4', 'push bp'),
    ('seg_0AB9_05.asm', '2CB5', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2CB7', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_05.asm', '2CBC', 'jne 0x2cc9'),
    ('seg_0AB9_05.asm', '2CBE', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_05.asm', '2CC1', 'cwde'),
    ('seg_0AB9_05.asm', '2CC2', 'imul di, ax, 0xa'),
    ('seg_0AB9_05.asm', '2CC5', 'inc byte ptr [di - 0x2f2a]'),
    ('seg_0AB9_05.asm', '2CC9', 'leave'),
    ('seg_0AB9_05.asm', '2CCA', 'ret 2'),
    ('seg_0AB9_03.asm', '1D3A', 'push bp'),
    ('seg_0AB9_03.asm', '1D3B', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1D3D', 'cmp byte ptr [0xd09f], 0'),
    ('seg_0AB9_03.asm', '1D42', 'jbe 0x1d87'),
    ('seg_0AB9_03.asm', '1D44', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1D47', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D49', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1D4C', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '1D50', 'push ds'),
    ('seg_0AB9_03.asm', '1D51', 'push di'),
    ('seg_0AB9_03.asm', '1D52', 'push cs'),
    ('seg_0AB9_03.asm', '1D53', 'call 0x1ca1'),
    ('seg_0AB9_03.asm', '1D56', 'or al, al'),
    ('seg_0AB9_03.asm', '1D58', 'je 0x1d87'),
    ('seg_0AB9_03.asm', '1D5A', 'mov di, 0xd09f'),
    ('seg_0AB9_03.asm', '1D5D', 'push ds'),
    ('seg_0AB9_03.asm', '1D5E', 'push di'),
    ('seg_0AB9_03.asm', '1D5F', 'call 0x1cd6'),
    ('seg_0AB9_03.asm', '1D62', 'cwde'),
    ('seg_0AB9_03.asm', '1D63', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1D65', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1D69', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D6B', 'inc ax'),
    ('seg_0AB9_03.asm', '1D6C', 'inc ax'),
    ('seg_0AB9_03.asm', '1D6D', 'push ax'),
    ('seg_0AB9_03.asm', '1D6E', 'call 0x1cd6'),
    ('seg_0AB9_03.asm', '1D71', 'cwde'),
    ('seg_0AB9_03.asm', '1D72', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1D74', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1D78', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1D7A', 'add ax, 0xb'),
    ('seg_0AB9_03.asm', '1D7D', 'push ax'),
    ('seg_0AB9_03.asm', '1D7E', 'push 1'),
    ('seg_0AB9_03.asm', '1D80', 'call far 24BC:048C'),
    ('seg_0AB9_03.asm', '1D85', 'jmp 0x1d44'),
    ('seg_0AB9_03.asm', '1D87', 'leave'),
    ('seg_0AB9_03.asm', '1D88', 'ret'),
    ('seg_0AB9_03.asm', '1C1E', 'enter 0xa, 0'),
    ('seg_0AB9_03.asm', '1C22', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '1C24', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_03.asm', '1C27', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_03.asm', '1C2C', 'jmp 0x1c31'),
    ('seg_0AB9_03.asm', '1C2E', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1C31', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_03.asm', '1C35', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '1C39', 'push ds'),
    ('seg_0AB9_03.asm', '1C3A', 'pop es'),
    ('seg_0AB9_03.asm', '1C3B', 'mov al, byte ptr es:[di + 0x13]'),
    ('seg_0AB9_03.asm', '1C3F', 'cmp al, byte ptr [bp + 4]'),
    ('seg_0AB9_03.asm', '1C42', 'je 0x1c62'),
    ('seg_0AB9_03.asm', '1C44', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1C47', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1C49', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1C4C', 'je 0x1c62'),
    ('seg_0AB9_03.asm', '1C4E', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_03.asm', '1C51', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1C53', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1C56', 'je 0x1c62'),
    ('seg_0AB9_03.asm', '1C58', 'push es'),
    ('seg_0AB9_03.asm', '1C59', 'push di'),
    ('seg_0AB9_03.asm', '1C5A', 'push cs'),
    ('seg_0AB9_03.asm', '1C5B', 'call 0x1ca1'),
    ('seg_0AB9_03.asm', '1C5E', 'or al, al'),
    ('seg_0AB9_03.asm', '1C60', 'je 0x1c65'),
    ('seg_0AB9_03.asm', '1C62', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1C65', 'cmp word ptr [bp - 4], 0x16'),
    ('seg_0AB9_03.asm', '1C69', 'jne 0x1c2e'),
    ('seg_0AB9_03.asm', '1C6B', 'cmp word ptr [bp - 6], 0x16'),
    ('seg_0AB9_03.asm', '1C6F', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1C71', 'jne 0x1c74'),
    ('seg_0AB9_03.asm', '1C73', 'inc ax'),
    ('seg_0AB9_03.asm', '1C74', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1C77', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1C7A', 'leave'),
    ('seg_0AB9_03.asm', '1C7B', 'ret 2'),
    ('seg_0AB9_09.asm', '577F', 'enter 8, 0'),
    ('seg_0AB9_09.asm', '5783', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '5786', 'cwde'),
    ('seg_0AB9_09.asm', '5787', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5789', 'shl di, 1'),
    ('seg_0AB9_09.asm', '578B', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_09.asm', '5790', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_09.asm', '5794', 'add di, ax'),
    ('seg_0AB9_09.asm', '5796', 'add di, 0xffc2'),
    ('seg_0AB9_09.asm', '579A', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_09.asm', '579D', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_09.asm', '57A0', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_09.asm', '57A5', 'cmp word ptr [bp - 4], 0xc'),
    ('seg_0AB9_09.asm', '57A9', 'jae 0x57d6'),
    ('seg_0AB9_09.asm', '57AB', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '57AE', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '57B0', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '57B2', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_09.asm', '57B5', 'cwde'),
    ('seg_0AB9_09.asm', '57B6', 'imul di, ax, 0xa'),
    ('seg_0AB9_09.asm', '57B9', 'add di, dx'),
    ('seg_0AB9_09.asm', '57BB', 'mov dx, word ptr [di - 0x30a4]'),
    ('seg_0AB9_09.asm', '57BF', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '57C2', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '57C4', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '57C7', 'add di, ax'),
    ('seg_0AB9_09.asm', '57C9', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_09.asm', '57CD', 'cmp ax, dx'),
    ('seg_0AB9_09.asm', '57CF', 'je 0x57d6'),
    ('seg_0AB9_09.asm', '57D1', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '57D4', 'jmp 0x57a5'),
    ('seg_0AB9_09.asm', '57D6', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '57D9', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_09.asm', '57DC', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '57DF', 'leave'),
    ('seg_0AB9_09.asm', '57E0', 'ret 4'),
    ('seg_0AB9_08.asm', '4B14', 'push bp'),
    ('seg_0AB9_08.asm', '4B15', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '4B17', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4B1A', 'push es'),
    ('seg_0AB9_08.asm', '4B1B', 'push di'),
    ('seg_0AB9_08.asm', '4B1C', 'push cs'),
    ('seg_0AB9_08.asm', '4B1D', 'call 0x6f6e'),
    ('seg_0AB9_08.asm', '4B20', 'push 0x20'),
    ('seg_0AB9_08.asm', '4B22', 'call 0x1db7'),
    ('seg_0AB9_08.asm', '4B25', 'call 0x21d7'),
    ('seg_0AB9_08.asm', '4B28', 'mov byte ptr [0xd1c8], 1'),
    ('seg_0AB9_08.asm', '4B2D', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4B30', 'cwde'),
    ('seg_0AB9_08.asm', '4B31', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4B33', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_08.asm', '4B37', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4B39', 'push ax'),
    ('seg_0AB9_08.asm', '4B3A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4B3D', 'push es'),
    ('seg_0AB9_08.asm', '4B3E', 'push di'),
    ('seg_0AB9_08.asm', '4B3F', 'push cs'),
    ('seg_0AB9_08.asm', '4B40', 'call 0x293a'),
    ('seg_0AB9_08.asm', '4B43', 'mov byte ptr [0xd1c8], 0'),
    ('seg_0AB9_08.asm', '4B48', 'leave'),
    ('seg_0AB9_08.asm', '4B49', 'retf 4'),
    ('seg_0AB9_09.asm', '5267', 'enter 6, 0'),
    ('seg_0AB9_09.asm', '526B', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_09.asm', '5270', 'jmp 0x5275'),
    ('seg_0AB9_09.asm', '5272', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '5275', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_09.asm', '5279', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '527D', 'push ds'),
    ('seg_0AB9_09.asm', '527E', 'pop es'),
    ('seg_0AB9_09.asm', '527F', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_09.asm', '5282', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_09.asm', '5285', 'push es'),
    ('seg_0AB9_09.asm', '5286', 'push di'),
    ('seg_0AB9_09.asm', '5287', 'push cs'),
    ('seg_0AB9_09.asm', '5288', 'call 0x1e4e'),
    ('seg_0AB9_09.asm', '528B', 'or al, al'),
    ('seg_0AB9_09.asm', '528D', 'je 0x52a3'),
    ('seg_0AB9_09.asm', '528F', 'push word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '5292', 'call 0'),
    ('seg_0AB9_09.asm', '5295', 'or al, al'),
    ('seg_0AB9_09.asm', '5297', 'jne 0x52a3'),
    ('seg_0AB9_09.asm', '5299', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_09.asm', '529C', 'mov byte ptr es:[di + 0x13], 6'),
    ('seg_0AB9_09.asm', '52A1', 'jmp 0x52ab'),
    ('seg_0AB9_09.asm', '52A3', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_09.asm', '52A6', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_09.asm', '52AB', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_09.asm', '52AF', 'jne 0x5272'),
    ('seg_0AB9_09.asm', '52B1', 'call 0x4f95'),
    ('seg_0AB9_09.asm', '52B4', 'leave'),
    ('seg_0AB9_09.asm', '52B5', 'ret'),
]
TABLE_RANGES = [(0x0D56, 0x0D58)]      # SLOT
TABLES_SHA = 'cbe2268747c9c8072c7f9926f2288f270637dc55bb9d14d3368361d5e47d25be'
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
        problems.append('the table at DS:0D56 changed')
    if list(raw) != list(model.SLOT):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {'1D89': 0xFFFF, '577F': 0xFFFF, '1C1E': 0xFF}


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


def world(actor_index=3, secondary=0, **fields):
    """A data segment: the actor `DS:D09F`, the secondary `D0A0`; other bytes by address (`D0B9=1`, the key is the whole address)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0A0] = secondary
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
    ds[0xD09F] = rng.choice([0, 1, 3, 11, 12, 13, 22, rng.randrange(1, 23), rng.randrange(256)])
    ds[0xD0A0] = rng.choice([0, 0, 3, 11, 12, 13, 22, rng.randrange(256)])
    ds[0xD0B9] = rng.choice([0, 0, 1])
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 11, 12, 13, 22, rng.randrange(256)]), b13=rng.choice([0, 6, 7, 9, 0xB, 0xD, rng.randrange(256)]), w0e=rng.randrange(16))
    teams = rng.choice([1, 2, 3, 12, rng.randrange(1, 13)])
    for side in (0, 1, 0xFF):
        ds[0xD6E4 + 2 * (side if side < 2 else -1):0xD6E4 + 2 * (side if side < 2 else -1) + 2] = rng.choice([1, 2, 3, teams]).to_bytes(2, 'little')
    raw = bytearray(team_bytes(rng))
    # the player words the search looks for: the slot words of the sides, drawn from the team words so that a match is found
    for side in (0, 1):
        for k in range(0, 6):
            if rng.random() < 0.6:
                t = int.from_bytes(ds[0xD6E4 + 2 * side:0xD6E4 + 2 * side + 2], 'little')
                j = rng.randrange(0, 11)
                word = int.from_bytes(raw[(t * 62 - 62 + 2 * j) % len(raw):(t * 62 - 62 + 2 * j) % len(raw) + 2].ljust(2, b'\0'), 'little')
                ds[0xCF5C + 10 * side + 2 * k:0xCF5C + 10 * side + 2 * k + 2] = word.to_bytes(2, 'little')
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 2, 3, 5, 11, 12, 13, 22, rng.randrange(256)])
    rows = bytes(ORACLE.ROWS_SIZE)
    answers = [rng.choice([0, 1, 0x100, 0x101, 0xFF01]) for _ in range(rng.randrange(0, 30))]
    script = {'4F89': answers}
    if name == '1A18':
        args = [rng.choice([0, 1, 0x100, 0x101, 0xFF, 0x80, rng.randrange(65536)])]
    elif name in ('1DB7', '1DE2', '1E28', '1C1E'):
        args = [rng.choice([0, 0x20, 0x2B, 0xB, 0x13, 0x42, 0xFF, rng.randrange(65536)])]
    elif name == '2CB4':
        args = [rng.choice([0, 1, 2, 5, 0xFF, 0x80, 0x7F, rng.randrange(65536)])]
    elif name == '577F':
        args = [rng.choice([0, 1, 0xFF, 0x100, 0x101]), rng.choice([2, 3, 4, 5, 0, 1])]
    else:
        args = []
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), rows, bytes(raw), script


HELPERS = []


def machine(name, args, rec_, ds, rows, teams, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, b'', teams, script)


def compare(name, args, rec_, ds, rows, teams, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, teams, script)
    try:
        value, calls, r2, d2 = model.rule(name, args, rec_, ds, rows, teams, script)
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


NAMED = []          # (claim, routine, args, record, data segment, rows, teams, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, teams=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(ORACLE.TEAMS_SIZE) if teams is None else teams, script or {}))


named('1A18: the flag set: the tile word 0xEAF, the reset flag', '1A18', [1])
named('1A18: the flag clear (the high byte is not read): 0xEAE', '1A18', [0x100])
named('1D89: no secondary: 0', '1D89', ds=world(3, 0))
named('1D89: the secondary on the first side: its scene index less 11 or itself', '1D89', ds=actor(world(3, 5), 5, b7=14))
named('1DB7: the event code with the secondary, the actor\'s slot and its side', '1DB7', [0x2B], ds=actor(actor(world(14, 5), 14, b7=14), 5, b7=7))
named('1DE2: the flag is 1 below the second side', '1DE2', [0x32], ds=actor(world(3, 5), 5, b7=7))
named('1E28: the record\'s slot and side, a zero between', '1E28', [0xB], record=rec(b7=15))
named('2CB4: raises the counter of the side (D0B9 clear)', '2CB4', [1])
named('2CB4: nothing with D0B9 set', '2CB4', [1], ds=world(3, D0B9=1))
named('1D3A: the loop steps the actor within the slots of its side until 4F89 says no', '1D3A', ds=world(5), script={'4F89': [1, 1, 0]})
named('1D3A: the wrap past the last slot of the first side', '1D3A', ds=world(11), script={'4F89': [1, 0]})
named('1C1E: every record is counted: 1', '1C1E', [6], ds=world(3), script={'4F89': [1] * 22})
named('1C1E: one record is not: 0', '1C1E', [6], ds=world(3), script={'4F89': [1] * 21 + [0]})
named('577F: the slot of the player in the team', '577F', [0, 2], ds=put(world(3, D6E4=1), 0xCF5C, w4=0x77), teams=team_bytes(wanted=[0, 0, 0, 0x77]))
named('4B14: the new phase: 6F6E, 1DB7(0x20), 21D7, 293A with the taker', '4B14', record=rec(b7=7))
named('5267: the set code on the actor\'s side, but not for a goalkeeper', '5267', ds=world(3))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(450)]
    for secondary in (0, 1, 2, 11, 12):                                                      # the secondary and the records' scene indexes
        for _ in range(60):
            name, args, record, ds, rows, teams, script = random_case(rng, rng.choice(['1D89', '1DB7', '1DE2']))
            ds = bytearray(ds)
            ds[0xD0A0] = secondary
            for i in range(0, 4):
                ds[ACT + 25 * i + 7] = rng.choice([0, 1, 2, 5, 11, 12, 13, 14, 22])
            cases.append((name, args, record, bytes(ds), rows, teams, script))
    for _ in range(300):                                                                      # `1C1E`: the cases where every record counts (22), or all but one
        name, args, record, ds, rows, teams, script = random_case(rng, '1C1E')
        code = args[0] & 0xFF
        ds = bytearray(ds)
        for i in range(1, 23):
            if rng.random() < 0.5:
                ds[ACT + 25 * i + 0x13] = code
        answers = [1 + 0x100 * rng.randrange(2)] * 30
        if rng.random() < 0.5:
            answers[rng.randrange(0, 22)] = rng.choice([0, 0x100])
        cases.append((name, args, record, bytes(ds), rows, teams, {'4F89': answers}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, teams, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, teams, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, teams, script in NAMED:
        want = machine(routine, args, record, ds, rows, teams, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & VALUE_MASK[routine] if routine in VALUE_MASK else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T289', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:1A18, 1D89, 1DB7, 1DE2, 1E28, 2CB4, 1D3A, 1C1E, 577F, 4B14 and 5267 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T289 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the table, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
