#!/usr/bin/env python3
"""T246: why the seasonal history viewer returns to the current game (F241, F240): `DS:D731` lies inside the 82-byte path record `DS:D6EC`, which `1B55:7A5D` and `1B55:7991` put back.

    python3 runs/T246/check.py --check                       the listing; the model of the record; the committed runs of the original
    python3 runs/T246/check.py --record <run1 dir> <run2 dir>   write viewer-files-r0001.json from two runs of runs/T246/run.py (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F242 cites are present: the path splitter's two stores into the record (`24BC:14EE`), the move and string-store
   routines, the load by name (`1B55:7A5D`), the seasonal save (`1B55:7991`), the path of the saved-games list (`1B55:030C`), the save loop and the viewer's frame.
2. The model: the record is one block of memory (the directory string at +0, the name at +0x45, the full path after it), so putting 82 bytes back puts the name back.
3. The runs (`viewer-files-r0001.json`): the files of the game directory at every step of two runs of the original, and the screens.
Records hold digests, counts and decoded values (rules 13, 14); the screenshots of the rendered screens are the exception earlier tasks made.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T243 = _load(243)
T244 = _load(244)
T245 = _load(245)
SAVE = T244.SAVE
RECORD = HERE / 'viewer-files-r0001.json'
LISTING = T244.T216.T189.listing
CITED = [   # (file, address, the listing's text)
    ('seg_24BC_03.asm', '14EE', 'enter 0x2a6, 0'),
    ('seg_24BC_03.asm', '14FC', 'lds si, ptr [bp + 0xa]'),
    ('seg_24BC_03.asm', '14FF', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_03.asm', '1742', 'lea di, [bp - 0xa6]'),
    ('seg_24BC_03.asm', '1746', 'push ss'),
    ('seg_24BC_03.asm', '1747', 'push di'),
    ('seg_24BC_03.asm', '1748', 'les di, ptr [bp + 6]'),
    ('seg_24BC_03.asm', '174B', 'push es'),
    ('seg_24BC_03.asm', '174C', 'push di'),
    ('seg_24BC_03.asm', '174D', 'push 0x44'),
    ('seg_24BC_03.asm', '174F', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '1756', 'mov di, 0xe080'),
    ('seg_24BC_03.asm', '1759', 'push ds'),
    ('seg_24BC_03.asm', '175A', 'push di'),
    ('seg_24BC_03.asm', '175B', 'les di, ptr [bp + 6]'),
    ('seg_24BC_03.asm', '175E', 'push es'),
    ('seg_24BC_03.asm', '175F', 'push di'),
    ('seg_24BC_03.asm', '1760', 'push 0x44'),
    ('seg_24BC_03.asm', '1762', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '18DE', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '18E1', 'push ss'),
    ('seg_24BC_03.asm', '18E2', 'push di'),
    ('seg_24BC_03.asm', '18E3', 'les di, ptr [bp + 6]'),
    ('seg_24BC_03.asm', '18E6', 'add di, 0x45'),
    ('seg_24BC_03.asm', '18EA', 'push es'),
    ('seg_24BC_03.asm', '18EB', 'push di'),
    ('seg_24BC_03.asm', '18EC', 'push 0xc'),
    ('seg_24BC_03.asm', '18EE', 'call far 26C9:0B6D'),
    ('seg_24BC_03.asm', '18F3', 'leave'),
    ('seg_24BC_03.asm', '18F4', 'retf 8'),
    ('seg_26C9_02.asm', '0A12', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0A14', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0A16', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0A1A', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0A1E', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0A22', 'cld'),
    ('seg_26C9_02.asm', '0A23', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0A25', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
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
    ('seg_1B55_12.asm', '7991', 'enter 0x2a8, 0'),
    ('seg_1B55_12.asm', '7995', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_12.asm', '7999', 'mov word ptr [bp - 0xa8], di'),
    ('seg_1B55_12.asm', '799D', 'mov word ptr [bp - 0xa6], es'),
    ('seg_1B55_12.asm', '79A1', 'dec byte ptr es:[di]'),
    ('seg_1B55_12.asm', '79A4', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '79A7', 'push ds'),
    ('seg_1B55_12.asm', '79A8', 'push di'),
    ('seg_1B55_12.asm', '79A9', 'lea di, [bp - 0xa4]'),
    ('seg_1B55_12.asm', '79AD', 'push ss'),
    ('seg_1B55_12.asm', '79AE', 'push di'),
    ('seg_1B55_12.asm', '79AF', 'push 0x50'),
    ('seg_1B55_12.asm', '79B1', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '79B6', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '79B9', 'push ds'),
    ('seg_1B55_12.asm', '79BA', 'push di'),
    ('seg_1B55_12.asm', '79BB', 'lea di, [bp - 0x52]'),
    ('seg_1B55_12.asm', '79BE', 'push ss'),
    ('seg_1B55_12.asm', '79BF', 'push di'),
    ('seg_1B55_12.asm', '79C0', 'push 0x52'),
    ('seg_1B55_12.asm', '79C2', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '79C7', 'lea di, [bp - 0x1a8]'),
    ('seg_1B55_12.asm', '79CB', 'push ss'),
    ('seg_1B55_12.asm', '79CC', 'push di'),
    ('seg_1B55_12.asm', '79CD', 'push cs'),
    ('seg_1B55_12.asm', '79CE', 'call 0x795a'),
    ('seg_1B55_12.asm', '79D1', 'mov di, 0x798f'),
    ('seg_1B55_12.asm', '79D4', 'push cs'),
    ('seg_1B55_12.asm', '79D5', 'push di'),
    ('seg_1B55_12.asm', '79D6', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '79DB', 'lea di, [bp - 0x2a8]'),
    ('seg_1B55_12.asm', '79DF', 'push ss'),
    ('seg_1B55_12.asm', '79E0', 'push di'),
    ('seg_1B55_12.asm', '79E1', 'les di, ptr [bp - 0xa8]'),
    ('seg_1B55_12.asm', '79E5', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_12.asm', '79E9', 'xor ah, ah'),
    ('seg_1B55_12.asm', '79EB', 'add ax, word ptr [0xdcda]'),
    ('seg_1B55_12.asm', '79EF', 'dec ax'),
    ('seg_1B55_12.asm', '79F0', 'push ax'),
    ('seg_1B55_12.asm', '79F1', 'push cs'),
    ('seg_1B55_12.asm', '79F2', 'call 0xc1'),
    ('seg_1B55_12.asm', '79F5', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '79FA', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '79FD', 'push ds'),
    ('seg_1B55_12.asm', '79FE', 'push di'),
    ('seg_1B55_12.asm', '79FF', 'push 0xc'),
    ('seg_1B55_12.asm', '7A01', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A06', 'lea di, [bp - 0x1a8]'),
    ('seg_1B55_12.asm', '7A0A', 'push ss'),
    ('seg_1B55_12.asm', '7A0B', 'push di'),
    ('seg_1B55_12.asm', '7A0C', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A0F', 'push ds'),
    ('seg_1B55_12.asm', '7A10', 'push di'),
    ('seg_1B55_12.asm', '7A11', 'call far 26C9:0B53'),
    ('seg_1B55_12.asm', '7A16', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7A19', 'push ds'),
    ('seg_1B55_12.asm', '7A1A', 'push di'),
    ('seg_1B55_12.asm', '7A1B', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '7A20', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A23', 'push ds'),
    ('seg_1B55_12.asm', '7A24', 'push di'),
    ('seg_1B55_12.asm', '7A25', 'push 0x50'),
    ('seg_1B55_12.asm', '7A27', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A2C', 'push cs'),
    ('seg_1B55_12.asm', '7A2D', 'call 0xde2'),
    ('seg_1B55_12.asm', '7A30', 'lea di, [bp - 0x52]'),
    ('seg_1B55_12.asm', '7A33', 'push ss'),
    ('seg_1B55_12.asm', '7A34', 'push di'),
    ('seg_1B55_12.asm', '7A35', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A38', 'push ds'),
    ('seg_1B55_12.asm', '7A39', 'push di'),
    ('seg_1B55_12.asm', '7A3A', 'push 0x52'),
    ('seg_1B55_12.asm', '7A3C', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7A41', 'lea di, [bp - 0xa4]'),
    ('seg_1B55_12.asm', '7A45', 'push ss'),
    ('seg_1B55_12.asm', '7A46', 'push di'),
    ('seg_1B55_12.asm', '7A47', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A4A', 'push ds'),
    ('seg_1B55_12.asm', '7A4B', 'push di'),
    ('seg_1B55_12.asm', '7A4C', 'push 0x50'),
    ('seg_1B55_12.asm', '7A4E', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A53', 'les di, ptr [bp - 0xa8]'),
    ('seg_1B55_12.asm', '7A57', 'mov byte ptr es:[di], 0x3a'),
    ('seg_1B55_12.asm', '7A5B', 'leave'),
    ('seg_1B55_12.asm', '7A5C', 'retf'),
    ('seg_1B55_12.asm', '7A5D', 'enter 0x1b6, 0'),
    ('seg_1B55_12.asm', '7A61', 'mov bx, ss'),
    ('seg_1B55_12.asm', '7A63', 'mov es, bx'),
    ('seg_1B55_12.asm', '7A65', 'mov bx, ds'),
    ('seg_1B55_12.asm', '7A67', 'cld'),
    ('seg_1B55_12.asm', '7A68', 'lea di, [bp - 0xe]'),
    ('seg_1B55_12.asm', '7A6B', 'lds si, ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7A6E', 'lodsb al, byte ptr [si]'),
    ('seg_1B55_12.asm', '7A6F', 'cmp al, 0xc'),
    ('seg_1B55_12.asm', '7A71', 'jb 0x7a75'),
    ('seg_1B55_12.asm', '7A73', 'mov al, 0xc'),
    ('seg_1B55_12.asm', '7A75', 'stosb byte ptr es:[di], al'),
    ('seg_1B55_12.asm', '7A76', 'xchg cx, ax'),
    ('seg_1B55_12.asm', '7A77', 'xor ch, ch'),
    ('seg_1B55_12.asm', '7A79', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_1B55_12.asm', '7A7B', 'mov ds, bx'),
    ('seg_1B55_12.asm', '7A7D', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_12.asm', '7A81', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A84', 'push ds'),
    ('seg_1B55_12.asm', '7A85', 'push di'),
    ('seg_1B55_12.asm', '7A86', 'lea di, [bp - 0xb2]'),
    ('seg_1B55_12.asm', '7A8A', 'push ss'),
    ('seg_1B55_12.asm', '7A8B', 'push di'),
    ('seg_1B55_12.asm', '7A8C', 'push 0x50'),
    ('seg_1B55_12.asm', '7A8E', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A93', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A96', 'push ds'),
    ('seg_1B55_12.asm', '7A97', 'push di'),
    ('seg_1B55_12.asm', '7A98', 'lea di, [bp - 0x60]'),
    ('seg_1B55_12.asm', '7A9B', 'push ss'),
    ('seg_1B55_12.asm', '7A9C', 'push di'),
    ('seg_1B55_12.asm', '7A9D', 'push 0x52'),
    ('seg_1B55_12.asm', '7A9F', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7AA4', 'lea di, [bp - 0xe]'),
    ('seg_1B55_12.asm', '7AA7', 'push ss'),
    ('seg_1B55_12.asm', '7AA8', 'push di'),
    ('seg_1B55_12.asm', '7AA9', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7AAC', 'push ds'),
    ('seg_1B55_12.asm', '7AAD', 'push di'),
    ('seg_1B55_12.asm', '7AAE', 'push 0xc'),
    ('seg_1B55_12.asm', '7AB0', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7AB5', 'lea di, [bp - 0x1b6]'),
    ('seg_1B55_12.asm', '7AB9', 'push ss'),
    ('seg_1B55_12.asm', '7ABA', 'push di'),
    ('seg_1B55_12.asm', '7ABB', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7ABE', 'push ds'),
    ('seg_1B55_12.asm', '7ABF', 'push di'),
    ('seg_1B55_12.asm', '7AC0', 'call far 26C9:0B53'),
    ('seg_1B55_12.asm', '7AC5', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7AC8', 'push ds'),
    ('seg_1B55_12.asm', '7AC9', 'push di'),
    ('seg_1B55_12.asm', '7ACA', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '7ACF', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7AD2', 'push ds'),
    ('seg_1B55_12.asm', '7AD3', 'push di'),
    ('seg_1B55_12.asm', '7AD4', 'push 0x50'),
    ('seg_1B55_12.asm', '7AD6', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7ADB', 'push 1'),
    ('seg_1B55_12.asm', '7ADD', 'push 0'),
    ('seg_1B55_12.asm', '7ADF', 'push cs'),
    ('seg_1B55_12.asm', '7AE0', 'call 0xc3a'),
    ('seg_1B55_12.asm', '7AE3', 'or al, al'),
    ('seg_1B55_12.asm', '7AE5', 'jne 0x7af2'),
    ('seg_1B55_12.asm', '7AE7', 'push 0'),
    ('seg_1B55_12.asm', '7AE9', 'call far 232A:1194'),
    ('seg_1B55_12.asm', '7AEE', 'or al, al'),
    ('seg_1B55_12.asm', '7AF0', 'jne 0x7adb'),
    ('seg_1B55_12.asm', '7AF2', 'lea di, [bp - 0x60]'),
    ('seg_1B55_12.asm', '7AF5', 'push ss'),
    ('seg_1B55_12.asm', '7AF6', 'push di'),
    ('seg_1B55_12.asm', '7AF7', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7AFA', 'push ds'),
    ('seg_1B55_12.asm', '7AFB', 'push di'),
    ('seg_1B55_12.asm', '7AFC', 'push 0x52'),
    ('seg_1B55_12.asm', '7AFE', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7B03', 'lea di, [bp - 0xb2]'),
    ('seg_1B55_12.asm', '7B07', 'push ss'),
    ('seg_1B55_12.asm', '7B08', 'push di'),
    ('seg_1B55_12.asm', '7B09', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7B0C', 'push ds'),
    ('seg_1B55_12.asm', '7B0D', 'push di'),
    ('seg_1B55_12.asm', '7B0E', 'push 0x50'),
    ('seg_1B55_12.asm', '7B10', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7B15', 'leave'),
    ('seg_1B55_12.asm', '7B16', 'retf 4'),
    ('seg_1B55_01.asm', '030C', 'enter 0x100, 0'),
    ('seg_1B55_01.asm', '0310', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0314', 'push ss'),
    ('seg_1B55_01.asm', '0315', 'push di'),
    ('seg_1B55_01.asm', '0316', 'imul ax, word ptr [bp + 6], 0xd'),
    ('seg_1B55_01.asm', '031A', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '031D', 'add di, ax'),
    ('seg_1B55_01.asm', '031F', 'add di, 0xfda9'),
    ('seg_1B55_01.asm', '0323', 'push ss'),
    ('seg_1B55_01.asm', '0324', 'push di'),
    ('seg_1B55_01.asm', '0325', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '032A', 'mov di, 0x307'),
    ('seg_1B55_01.asm', '032D', 'push cs'),
    ('seg_1B55_01.asm', '032E', 'push di'),
    ('seg_1B55_01.asm', '032F', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0334', 'mov di, 0xd6ec'),
    ('seg_1B55_01.asm', '0337', 'push ds'),
    ('seg_1B55_01.asm', '0338', 'push di'),
    ('seg_1B55_01.asm', '0339', 'call far 24BC:14EE'),
    ('seg_1B55_01.asm', '033E', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0342', 'push ss'),
    ('seg_1B55_01.asm', '0343', 'push di'),
    ('seg_1B55_01.asm', '0344', 'mov di, 0xd6ec'),
    ('seg_1B55_01.asm', '0347', 'push ds'),
    ('seg_1B55_01.asm', '0348', 'push di'),
    ('seg_1B55_01.asm', '0349', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '034E', 'mov di, 0xd731'),
    ('seg_1B55_01.asm', '0351', 'push ds'),
    ('seg_1B55_01.asm', '0352', 'push di'),
    ('seg_1B55_01.asm', '0353', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0358', 'mov di, 0xd73e'),
    ('seg_1B55_01.asm', '035B', 'push ds'),
    ('seg_1B55_01.asm', '035C', 'push di'),
    ('seg_1B55_01.asm', '035D', 'push 0x50'),
    ('seg_1B55_01.asm', '035F', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0364', 'leave'),
    ('seg_1B55_01.asm', '0365', 'ret 4'),
    ('seg_1B55_02.asm', '0DE2', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0DE6', 'push 0'),
    ('seg_1B55_02.asm', '0DE8', 'push 0'),
    ('seg_1B55_02.asm', '0DEA', 'push cs'),
    ('seg_1B55_02.asm', '0DEB', 'call 0xc3a'),
    ('seg_1B55_02.asm', '0DEE', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0DF1', 'cmp byte ptr [bp - 1], 0'),
    ('seg_1B55_02.asm', '0DF5', 'jne 0xe02'),
    ('seg_1B55_02.asm', '0DF7', 'push 0'),
    ('seg_1B55_02.asm', '0DF9', 'call far 232A:1194'),
    ('seg_1B55_02.asm', '0DFE', 'or al, al'),
    ('seg_1B55_02.asm', '0E00', 'jne 0xde6'),
    ('seg_1B55_02.asm', '0E02', 'leave'),
    ('seg_1B55_02.asm', '0E03', 'retf'),
    ('seg_0006_02.asm', '1529', 'call far 1B55:0DE2'),
    ('seg_0006_02.asm', '152E', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '1532', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '1536', 'mov byte ptr [bp - 0xf], al'),
    ('seg_0006_02.asm', '1539', 'lea di, [bp - 0xe]'),
    ('seg_0006_02.asm', '153C', 'push ss'),
    ('seg_0006_02.asm', '153D', 'push di'),
    ('seg_0006_02.asm', '153E', 'call far 1B55:7A5D'),
    ('seg_0006_02.asm', '1543', 'mov al, byte ptr [bp - 0xf]'),
    ('seg_0006_02.asm', '1546', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '154A', 'mov byte ptr es:[di + 4], al'),
    ('seg_0006_02.asm', '154E', 'mov byte ptr [0x8606], 1'),
    ('seg_0006_02.asm', '1690', 'mov byte ptr [0xde88], 0'),
    ('seg_0006_02.asm', '1695', 'mov byte ptr [0xde8a], 0'),
    ('seg_0006_02.asm', '169A', 'call far 24BC:1054'),
    ('seg_0006_02.asm', '169F', 'mov di, 0xd731'),
    ('seg_0006_02.asm', '16A2', 'push ds'),
    ('seg_0006_02.asm', '16A3', 'push di'),
    ('seg_0006_02.asm', '16A4', 'call far 1B55:7A5D'),
    ('seg_0006_02.asm', '16A9', 'call far 24BC:1054'),
    ('seg_0006_02.asm', '16AE', 'mov byte ptr [0x8606], 0'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


# ---------------------------------------------------------------- the model: the record is one block of memory
PATH_RECORD, NAME_STRING, FILE_STRING = 0xD6EC, 0xD731, 0xD73E      # the data segment's addresses (1B55:7A93, 7AA9, 7A81)
NAME_AT, FILE_AT = NAME_STRING - PATH_RECORD, FILE_STRING - PATH_RECORD      # 0x45, 0x52
DIR_MAX, NAME_MAX, FILE_MAX = 0x44, 12, 0x50                    # 24BC:174D, 18EC (the splitter's stores), 7AAE, 7A8C ... 7AD4
RECORD_BYTES = 0x52                                             # 7A9D (push 0x52, the move of 26C9:0A12)
IMAGE_BYTES = FILE_AT + FILE_MAX + 1                            # the record, then the string DS:D73E


def get(mem, at, limit):
    """A Pascal string of the memory: the length byte (cut at the limit) and the characters."""
    return bytes(mem[at + 1:at + 1 + min(mem[at], limit)]).decode('latin-1')


def put(mem, at, text, limit):
    """26C9:0B6D: the string stored at `at`, cut to the limit: the length byte and the characters (the bytes after them are not touched)."""
    text = text[:limit]
    mem[at] = len(text)
    mem[at + 1:at + 1 + len(text)] = text.encode('latin-1')


def splitter(mem, path):
    """24BC:14EE(path, record) as far as the layout goes: the directory string (up to 0x44 characters) is stored at the record's start (1748 ... 174F, 175B ... 1762)
    and the name part (up to 12) at +0x45 (18E3 ... 18EE). The expansion of the path (drive, dots, upper case) is not modelled."""
    cut = path.rfind('\\') + 1
    put(mem, 0, path[:cut], DIR_MAX)
    put(mem, NAME_AT, path[cut:], NAME_MAX)


def joined(mem):
    """The full path of the record: the directory and the name (7AB5 ... 7AD6, 033E ... 035F), cut to 0x50."""
    return (get(mem, 0, DIR_MAX) + get(mem, NAME_AT, NAME_MAX))[:FILE_MAX]


def game(path):
    """A memory image in which `path` is the game's file, as 1B55:030C leaves it (the splitter, then DS:D73E := the directory and the name)."""
    mem = bytearray(IMAGE_BYTES)
    splitter(mem, path)
    put(mem, FILE_AT, joined(mem), FILE_MAX)
    return mem


def load_by_name(mem, name):
    """1B55:7A5D(name): the string DS:D73E and the 82 bytes of the record are kept (7A81 ... 7A9F); the name (at most 12) is stored at +0x45 (7AA4 ... 7AB0);
    DS:D73E is the record's directory and that name (7AB5 ... 7AD6); the load opens the file DS:D73E names (7ADB, 0C3A); then the 82 bytes and the string are put back (7AF2 ... 7B10).
    Returns the path the load opened."""
    kept_file, kept_record = get(mem, FILE_AT, FILE_MAX), bytes(mem[:RECORD_BYTES])
    put(mem, NAME_AT, name, NAME_MAX)
    put(mem, FILE_AT, joined(mem), FILE_MAX)
    opened = get(mem, FILE_AT, FILE_MAX)
    mem[:RECORD_BYTES] = kept_record
    put(mem, FILE_AT, kept_file, FILE_MAX)
    return opened


def seasonal_save(mem, year):
    """1B55:7991: the string DS:D73E and the record are kept (79B1 ... 79C2); the name is the one of F240 (79C7 ... 7A01: stored at +0x45); DS:D73E is the directory and the name (7A06 ... 7A27);
    the save loop writes that file (7A2D, 0DE2); the record and the string are put back (7A30 ... 7A4E). Returns the file written."""
    kept_file, kept_record = get(mem, FILE_AT, FILE_MAX), bytes(mem[:RECORD_BYTES])
    put(mem, NAME_AT, T243.seasonal_name(get(mem, NAME_AT, NAME_MAX), year), NAME_MAX)
    put(mem, FILE_AT, joined(mem), FILE_MAX)
    written = get(mem, FILE_AT, FILE_MAX)
    mem[:RECORD_BYTES] = kept_record
    put(mem, FILE_AT, kept_file, FILE_MAX)
    return written


def viewer(mem, name):
    """0006:14E2 on a seasonal file that exists: 0DE2 writes the current game (the file DS:D73E names, 1529); 7A5D(name) loads the seasonal file (153E); the menu runs;
    7A5D(DS:D731) loads again (169F ... 16A4). Returns (the file the first call writes, the one the first load opens, the one the final load opens)."""
    saved = get(mem, FILE_AT, FILE_MAX)
    seasonal = load_by_name(mem, name)
    final = load_by_name(mem, get(mem, NAME_AT, NAME_MAX))
    return saved, seasonal, final


def layout_errors():
    """The addresses of the data segment make the record: the name is at +0x45 (the splitter's store), the path string follows the record at +0x52, and 0x45 + 13 = 0x52."""
    errs = []
    if (NAME_AT, FILE_AT) != (0x45, 0x52):
        errs.append('addresses')
    if NAME_AT + 1 + NAME_MAX != RECORD_BYTES or DIR_MAX + 1 != NAME_AT:
        errs.append('record layout')
    return errs


# ---------------------------------------------------------------- the runs
SIZE = SAVE.SIZE
WEEK_AT = T245.CRAFTED_WEEK[0]
SEASON_AT = WEEK_AT + 1                          # byte 1 of the week-state record: the season number (F240 item 4)
GAME_FILE, SEASONAL_FILE = 'SAVE1.1-0', 'SAVE1.95'
CRAFTED_SHA = '867648962cc4c1ff3c4a294fb25bb1d054d087763af08c165b6a31c617f275c4'     # runs/T245/viewer-r0001.json
SHOTS = T245.SHOTS
T245_SHOTS = {n: v['sha256'] for n, v in json.loads(T245.RECORD.read_text())['shots'].items()}      # the four screens of T245's run
WIDTH, HEIGHT = 720, 400                         # the emulator's screenshot of the 80 x 25 text screen
CELL = (16, 9)                                   # its text cell: 25 rows of 16 pixels, 80 columns of 9
LABEL_CELLS = {(8, 13), (8, 16)}                 # the season label `1995/96` -> `1996/97`: the digits 5 -> 6 and 6 -> 7 on the 9th row


def pixels(png):
    """The rows of an 8-bit RGB PNG of the emulator's size."""
    i, idat = 8, b''
    while i < len(png):
        n, kind = struct.unpack('>I4s', png[i:i + 8])
        if kind == b'IHDR' and struct.unpack('>IIBB', png[i + 8:i + 18]) != (WIDTH, HEIGHT, 8, 2):
            return None
        if kind == b'IDAT':
            idat += png[i + 8:i + 8 + n]
        i += 12 + n
    stride = WIDTH * 3
    raw, rows, prev = zlib.decompress(idat), [], bytearray(stride)
    for y in range(HEIGHT):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a, b, c = line[x - 3] if x >= 3 else 0, prev[x], prev[x - 3] if x >= 3 else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                best = min(pa, pb, pc)                  # the Paeth predictor: the first of a, b, c nearest to a + b - c
                line[x] = (line[x] + (a if pa == best else b if pb == best else c)) & 255
        rows.append(line)
        prev = line
    return rows


def differing_cells(a, b):
    """The (row, column) text cells in which two screenshots differ."""
    pa, pb = pixels(a), pixels(b)
    return {(y // CELL[0], x // CELL[1]) for y in range(HEIGHT) for x in range(WIDTH) if pa[y][3 * x:3 * x + 3] != pb[y][3 * x:3 * x + 3]}


def rewrites(steps, name):
    """The tags of the steps at which the file's change time moved (the game wrote it, or the run edited it) and the file's first step."""
    out, last = [], None
    for st in steps:
        f = st['files'].get(name)
        if f and last is not None and f['ctime_ns'] != last:
            out.append(st['tag'])
        last = f['ctime_ns'] if f else last
    return out


def first_step(steps, name):
    return next((i for i, st in enumerate(steps) if name in st['files']), None)


def run_errors(run, edited_png=None, control_png=None):
    """What a run of runs/T246/run.py must show. `run` is its record entry."""
    errs, steps = [], run['steps']
    tags = [st['tag'] for st in steps]
    first = steps[0]['files'].get(GAME_FILE)
    if not first or (first['sha256'], first['bytes'], first['week'], first['season']) != (CRAFTED_SHA, SIZE, 0x39, 1):
        errs.append('the first step is not the crafted save')
    n = first_step(steps, SEASONAL_FILE)
    if n is None or n == 0:
        return errs + ['the seasonal file does not appear after the start']
    seasonal = steps[n]['files'][SEASONAL_FILE]
    if (seasonal['bytes'], seasonal['week'], seasonal['season']) != (SIZE, 0x39, 1):
        errs.append('the seasonal file is not the game a week back (F240)')
    if rewrites(steps, SEASONAL_FILE):
        errs.append('the seasonal file is written again')
    at_list = tags.index('list')
    opened = [t for t in rewrites(steps, GAME_FILE) if t != 'edited']
    if len(opened) != 2 or tags.index(opened[0]) >= at_list or opened[1] != tags[at_list + 1]:
        errs.append('the game file is not written once before the list and once when the viewer opens')
    else:
        before, after = steps[at_list]['files'][GAME_FILE], steps[at_list + 1]['files'][GAME_FILE]
        if (before['sha256'], before['week'], before['season']) != (after['sha256'], 0, 2):
            errs.append('the current game written when the viewer opens is not the game that was on disk (week 0, season 2)')
    if run['names'] != {'D731': GAME_FILE, 'D73E': 'C:\\' + GAME_FILE, 'D6EC': 'C:\\'}:
        errs.append('the names before the list are not the game'"'"'s')
    edit = run['edit_season_byte']
    if edit is None:
        if tags.count('edited') or run['shots'] != T245_SHOTS:
            errs.append('the control run differs from the one of T245')
        return errs
    k = tags.index('edited') if 'edited' in tags else None
    if k is None or k != tags.index('viewer') + 1:
        return errs + ['the edit is not right after the viewer opened']
    was, now = steps[tags.index('viewer')]['files'][GAME_FILE], steps[k]['files'][GAME_FILE]
    if (now['bytes'], now['week'], now['season']) != (SIZE, 0, edit) or now['sha256'] == was['sha256']:
        errs.append('the edit is not the season byte alone')
    if [t for t in rewrites(steps, GAME_FILE) if tags.index(t) > k]:
        errs.append('the game wrote its file after the edit')
    shots = run['shots']
    if [shots[s] for s in SHOTS[:3]] != [T245_SHOTS[s] for s in SHOTS[:3]] or shots[SHOTS[3]] == T245_SHOTS[SHOTS[3]]:
        errs.append('the screens before the last are not the control'"'"'s, or the last one is')
    if edited_png is not None and hashlib.sha256(edited_png).hexdigest() != shots[SHOTS[3]]:
        errs.append('the committed last screenshot is not the record'"'"'s')
    elif edited_png is not None and control_png is not None and differing_cells(control_png, edited_png) != LABEL_CELLS:
        errs.append('the last screen differs from the control'"'"'s in more than the season label'"'"'s two digits')
    return errs


def record_errors(record):
    errs = []
    if sorted(record['runs']) != ['run-r0001', 'run-r0002']:
        return ['the runs listed are not the control and the edited run']
    if record['crafted_save_sha256'] != CRAFTED_SHA:
        errs.append('crafted save')
    edited = (HERE / 'run-r0002' / SHOTS[3]).read_bytes()
    control = (ROOT / 'runs/T245/run-r0001' / SHOTS[3]).read_bytes()
    for name, png in (('run-r0001', None), ('run-r0002', edited)):
        errs += [f'{name}: {e}' for e in run_errors(record['runs'][name], png, control if png else None)]
    if record['runs']['run-r0001']['edit_season_byte'] is not None or record['runs']['run-r0002']['edit_season_byte'] != 3:
        errs.append('the runs are not the control and the one edited to season 3')
    return errs


def make_record(run1, run2):
    runs = {}
    for name, d in (('run-r0001', run1), ('run-r0002', run2)):
        raw = json.loads((Path(d) / 'files.json').read_text())
        runs[name] = {'edit_season_byte': raw['edit_season_byte'], 'names': raw['before'],
                      'shots': {s: hashlib.sha256((Path(d) / s).read_bytes()).hexdigest() for s in SHOTS},
                      'steps': [{'tag': t, 'files': {n: {k: v[k] for k in ('sha256', 'bytes', 'ctime_ns')} | {'week': v['week_byte'], 'season': v['season_byte']} for n, v in f.items()}}
                                for t, f in raw['files'].items()]}
    return {'task': 'T246', 'crafted_save_sha256': json.loads((Path(run1) / 'files.json').read_text())['crafted_save_sha256'],
            'emulator': 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T246/run.py', 'runs': runs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors() + layout_errors()
    if errs:
        raise SystemExit('T246 FAILED (listing or layout):\n  ' + '\n  '.join(errs))
    print(f'T246 listing ok: {len(CITED)} cited instructions; the path record is {RECORD_BYTES} bytes with the name at +{NAME_AT:#x}')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T246 FAILED:\n  ' + '\n  '.join(errs))
        print('T246 runs ok: the viewer saves the current game, loads the seasonal file and reloads the current one from disk (the edited season shows)')


if __name__ == '__main__':
    sys.exit(main())
