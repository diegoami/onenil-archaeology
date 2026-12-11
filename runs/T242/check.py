#!/usr/bin/env python3
"""T242: the save (F7) and quit (F10) commands of the main menu and the saved-game transfer (0006:1C8F; 1B55:0DE2, 0E40, 0C3A, 091D with 08D9; 232A:1194): the commands, the questions, the retry, the blocks and the two passes of a load, against the committed sessions.

    python3 runs/T242/check.py --check       the listing and the tables (committed); the block sequence of the listing is tools/data/save.py's; the committed sessions: the screens of F10 and of its n, the menu after F7, the file F7 saves and the game the next load gives back
    python3 runs/T242/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F239 cites are present, and the tables it reads (the names of the transfer DS:0EAE ... 0EC4, the key table DS:A33F, the set of the questions' keys DS:A2CA, the attributes DS:A2A6).
2. The sessions (committed step records under runs/T*/session-r*): every step that presses F7 or F10, the restart records that list the saved files, and the menu the next load shows.
Records hold counts (rule 13, 14).
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T234 = _load(234)
T236 = _load(236)
T239 = _load(239)
SAVE = _load(0, ROOT / 'tools/data/save.py')
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xeae, 23): 'c52cfeaa5fa0880474dfdc4f1daedb4355e5f4b76a8f5c8600571fd33ada5392',      # the names Saving and Loading of the transfer message and the flag DS:0EC4 (1B55:091D)
    (0xa33f, 172): '8fdf9a935a13fb3428e83a468a5d64a3510fb218530a98d5a7caf2491262566c',      # the key table: two planes of 86 codes (232A, F211)
    (0xa2ca, 32): '4da1d1fe2acf5c1c8ca092f90bc6499247e3611b666a3b0eb4c7679fa243cca7',      # the set of the keys the questions accept (232A:0795)
    (0xa2a6, 2): '2951615453d56a659e6f6cb95bc9619d035fd2045b35d89c7b7bfe5d9ebe3b58',      # the attributes of the message row and of its letters (232A:0555)
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_01.asm', '08D9', 'push bp'),
    ('seg_1B55_01.asm', '08DA', 'mov bp, sp'),
    ('seg_1B55_01.asm', '08DC', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '08DF', 'cmp byte ptr ss:[di + 4], 0'),
    ('seg_1B55_01.asm', '08E4', 'je 0x8f5'),
    ('seg_1B55_01.asm', '08E6', 'les di, ptr [bp + 8]'),
    ('seg_1B55_01.asm', '08E9', 'push es'),
    ('seg_1B55_01.asm', '08EA', 'push di'),
    ('seg_1B55_01.asm', '08EB', 'push word ptr [bp + 6]'),
    ('seg_1B55_01.asm', '08EE', 'call far 232A:1208'),
    ('seg_1B55_01.asm', '08F3', 'jmp 0x913'),
    ('seg_1B55_01.asm', '08F5', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '08F8', 'cmp byte ptr ss:[di - 2], 0'),
    ('seg_1B55_01.asm', '08FD', 'je 0x913'),
    ('seg_1B55_01.asm', '08FF', 'les di, ptr [bp + 8]'),
    ('seg_1B55_01.asm', '0902', 'push es'),
    ('seg_1B55_01.asm', '0903', 'push di'),
    ('seg_1B55_01.asm', '0904', 'push word ptr [bp + 6]'),
    ('seg_1B55_01.asm', '0907', 'call far 232A:11E3'),
    ('seg_1B55_01.asm', '090C', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '090F', 'mov byte ptr ss:[di - 2], al'),
    ('seg_1B55_01.asm', '0913', 'leave'),
    ('seg_1B55_01.asm', '0914', 'ret 8'),
    ('seg_1B55_01.asm', '091D', 'enter 0x104, 0'),
    ('seg_1B55_01.asm', '0921', 'mov byte ptr [bp - 1], 1'),
    ('seg_1B55_01.asm', '0925', 'mov byte ptr [bp - 2], 1'),
    ('seg_1B55_01.asm', '0929', 'push 0x19'),
    ('seg_1B55_01.asm', '092B', 'lea di, [bp - 0x104]'),
    ('seg_1B55_01.asm', '092F', 'push ss'),
    ('seg_1B55_01.asm', '0930', 'push di'),
    ('seg_1B55_01.asm', '0931', 'mov al, byte ptr [bp + 4]'),
    ('seg_1B55_01.asm', '0934', 'cwde'),
    ('seg_1B55_01.asm', '0935', 'imul di, ax, 0xb'),
    ('seg_1B55_01.asm', '0938', 'add di, 0xeae'),
    ('seg_1B55_01.asm', '093C', 'push ds'),
    ('seg_1B55_01.asm', '093D', 'push di'),
    ('seg_1B55_01.asm', '093E', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '0943', 'mov di, 0x917'),
    ('seg_1B55_01.asm', '0946', 'push cs'),
    ('seg_1B55_01.asm', '0947', 'push di'),
    ('seg_1B55_01.asm', '0948', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '094D', 'mov di, 0xdd58'),
    ('seg_1B55_01.asm', '0950', 'push ds'),
    ('seg_1B55_01.asm', '0951', 'push di'),
    ('seg_1B55_01.asm', '0952', 'call far 232A:0555'),
    ('seg_1B55_01.asm', '0957', 'mov di, 0xdcd8'),
    ('seg_1B55_01.asm', '095A', 'push ds'),
    ('seg_1B55_01.asm', '095B', 'push di'),
    ('seg_1B55_01.asm', '095C', 'push 1'),
    ('seg_1B55_01.asm', '095E', 'push bp'),
    ('seg_1B55_01.asm', '095F', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0962', 'mov di, 0xdcda'),
    ('seg_1B55_01.asm', '0965', 'push ds'),
    ('seg_1B55_01.asm', '0966', 'push di'),
    ('seg_1B55_01.asm', '0967', 'push 2'),
    ('seg_1B55_01.asm', '0969', 'push bp'),
    ('seg_1B55_01.asm', '096A', 'call 0x8d9'),
    ('seg_1B55_01.asm', '096D', 'cmp byte ptr [0xec4], 0'),
    ('seg_1B55_01.asm', '0972', 'je 0x987'),
    ('seg_1B55_01.asm', '0974', 'cmp byte ptr [bp + 4], 0'),
    ('seg_1B55_01.asm', '0978', 'je 0x987'),
    ('seg_1B55_01.asm', '097A', 'mov byte ptr [0xec4], 0'),
    ('seg_1B55_01.asm', '097F', 'call far 24BC:1054'),
    ('seg_1B55_01.asm', '0984', 'jmp 0xad7'),
    ('seg_1B55_01.asm', '0987', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_01.asm', '098B', 'push es'),
    ('seg_1B55_01.asm', '098C', 'push di'),
    ('seg_1B55_01.asm', '098D', 'push 0x7a88'),
    ('seg_1B55_01.asm', '0990', 'push bp'),
    ('seg_1B55_01.asm', '0991', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0994', 'les di, ptr [0xd7be]'),
    ('seg_1B55_01.asm', '0998', 'push es'),
    ('seg_1B55_01.asm', '0999', 'push di'),
    ('seg_1B55_01.asm', '099A', 'push 0xe5bf'),
    ('seg_1B55_01.asm', '099D', 'push bp'),
    ('seg_1B55_01.asm', '099E', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09A1', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_01.asm', '09A5', 'push es'),
    ('seg_1B55_01.asm', '09A6', 'push di'),
    ('seg_1B55_01.asm', '09A7', 'push 0x2aa0'),
    ('seg_1B55_01.asm', '09AA', 'push bp'),
    ('seg_1B55_01.asm', '09AB', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09AE', 'les di, ptr [0xd7c6]'),
    ('seg_1B55_01.asm', '09B2', 'push es'),
    ('seg_1B55_01.asm', '09B3', 'push di'),
    ('seg_1B55_01.asm', '09B4', 'push 0x840'),
    ('seg_1B55_01.asm', '09B7', 'push bp'),
    ('seg_1B55_01.asm', '09B8', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09BB', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_01.asm', '09BF', 'push es'),
    ('seg_1B55_01.asm', '09C0', 'push di'),
    ('seg_1B55_01.asm', '09C1', 'push 0x77a0'),
    ('seg_1B55_01.asm', '09C4', 'push bp'),
    ('seg_1B55_01.asm', '09C5', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09C8', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_01.asm', '09CC', 'push es'),
    ('seg_1B55_01.asm', '09CD', 'push di'),
    ('seg_1B55_01.asm', '09CE', 'push 0x27e0'),
    ('seg_1B55_01.asm', '09D1', 'push bp'),
    ('seg_1B55_01.asm', '09D2', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09D5', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_01.asm', '09D9', 'push es'),
    ('seg_1B55_01.asm', '09DA', 'push di'),
    ('seg_1B55_01.asm', '09DB', 'push 0xf7'),
    ('seg_1B55_01.asm', '09DE', 'push bp'),
    ('seg_1B55_01.asm', '09DF', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09E2', 'mov di, 0xd7d6'),
    ('seg_1B55_01.asm', '09E5', 'push ds'),
    ('seg_1B55_01.asm', '09E6', 'push di'),
    ('seg_1B55_01.asm', '09E7', 'push 0xb0'),
    ('seg_1B55_01.asm', '09EA', 'push bp'),
    ('seg_1B55_01.asm', '09EB', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09EE', 'mov di, 0xdca6'),
    ('seg_1B55_01.asm', '09F1', 'push ds'),
    ('seg_1B55_01.asm', '09F2', 'push di'),
    ('seg_1B55_01.asm', '09F3', 'push 8'),
    ('seg_1B55_01.asm', '09F5', 'push bp'),
    ('seg_1B55_01.asm', '09F6', 'call 0x8d9'),
    ('seg_1B55_01.asm', '09F9', 'mov di, 0xdcae'),
    ('seg_1B55_01.asm', '09FC', 'push ds'),
    ('seg_1B55_01.asm', '09FD', 'push di'),
    ('seg_1B55_01.asm', '09FE', 'push 8'),
    ('seg_1B55_01.asm', '0A00', 'push bp'),
    ('seg_1B55_01.asm', '0A01', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A04', 'les di, ptr [0xdcb6]'),
    ('seg_1B55_01.asm', '0A08', 'push es'),
    ('seg_1B55_01.asm', '0A09', 'push di'),
    ('seg_1B55_01.asm', '0A0A', 'push 0x60'),
    ('seg_1B55_01.asm', '0A0C', 'push bp'),
    ('seg_1B55_01.asm', '0A0D', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A10', 'mov di, 0xdcba'),
    ('seg_1B55_01.asm', '0A13', 'push ds'),
    ('seg_1B55_01.asm', '0A14', 'push di'),
    ('seg_1B55_01.asm', '0A15', 'push 2'),
    ('seg_1B55_01.asm', '0A17', 'push bp'),
    ('seg_1B55_01.asm', '0A18', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A1B', 'les di, ptr [0xde84]'),
    ('seg_1B55_01.asm', '0A1F', 'push es'),
    ('seg_1B55_01.asm', '0A20', 'push di'),
    ('seg_1B55_01.asm', '0A21', 'push 2'),
    ('seg_1B55_01.asm', '0A23', 'push bp'),
    ('seg_1B55_01.asm', '0A24', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A27', 'les di, ptr [0xdcbc]'),
    ('seg_1B55_01.asm', '0A2B', 'push es'),
    ('seg_1B55_01.asm', '0A2C', 'push di'),
    ('seg_1B55_01.asm', '0A2D', 'push 0x6ea'),
    ('seg_1B55_01.asm', '0A30', 'push bp'),
    ('seg_1B55_01.asm', '0A31', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A34', 'les di, ptr [0xdcc0]'),
    ('seg_1B55_01.asm', '0A38', 'push es'),
    ('seg_1B55_01.asm', '0A39', 'push di'),
    ('seg_1B55_01.asm', '0A3A', 'push 0x1fa0'),
    ('seg_1B55_01.asm', '0A3D', 'push bp'),
    ('seg_1B55_01.asm', '0A3E', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A41', 'les di, ptr [0xdcc4]'),
    ('seg_1B55_01.asm', '0A45', 'push es'),
    ('seg_1B55_01.asm', '0A46', 'push di'),
    ('seg_1B55_01.asm', '0A47', 'push 0xbc'),
    ('seg_1B55_01.asm', '0A4A', 'push bp'),
    ('seg_1B55_01.asm', '0A4B', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A4E', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_01.asm', '0A52', 'push es'),
    ('seg_1B55_01.asm', '0A53', 'push di'),
    ('seg_1B55_01.asm', '0A54', 'push 0xfa4'),
    ('seg_1B55_01.asm', '0A57', 'push bp'),
    ('seg_1B55_01.asm', '0A58', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A5B', 'les di, ptr [0xdcd4]'),
    ('seg_1B55_01.asm', '0A5F', 'push es'),
    ('seg_1B55_01.asm', '0A60', 'push di'),
    ('seg_1B55_01.asm', '0A61', 'push 0x3e9'),
    ('seg_1B55_01.asm', '0A64', 'push bp'),
    ('seg_1B55_01.asm', '0A65', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A68', 'les di, ptr [0xdccc]'),
    ('seg_1B55_01.asm', '0A6C', 'push es'),
    ('seg_1B55_01.asm', '0A6D', 'push di'),
    ('seg_1B55_01.asm', '0A6E', 'push 0x2b03'),
    ('seg_1B55_01.asm', '0A71', 'push bp'),
    ('seg_1B55_01.asm', '0A72', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A75', 'les di, ptr [0xdcd0]'),
    ('seg_1B55_01.asm', '0A79', 'push es'),
    ('seg_1B55_01.asm', '0A7A', 'push di'),
    ('seg_1B55_01.asm', '0A7B', 'push 0x3e9'),
    ('seg_1B55_01.asm', '0A7E', 'push bp'),
    ('seg_1B55_01.asm', '0A7F', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A82', 'les di, ptr [0xd7aa]'),
    ('seg_1B55_01.asm', '0A86', 'push es'),
    ('seg_1B55_01.asm', '0A87', 'push di'),
    ('seg_1B55_01.asm', '0A88', 'push 0xf51'),
    ('seg_1B55_01.asm', '0A8B', 'push bp'),
    ('seg_1B55_01.asm', '0A8C', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A8F', 'mov di, 0xd936'),
    ('seg_1B55_01.asm', '0A92', 'push ds'),
    ('seg_1B55_01.asm', '0A93', 'push di'),
    ('seg_1B55_01.asm', '0A94', 'push 0xb0'),
    ('seg_1B55_01.asm', '0A97', 'push bp'),
    ('seg_1B55_01.asm', '0A98', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0A9B', 'mov di, 0xd9e6'),
    ('seg_1B55_01.asm', '0A9E', 'push ds'),
    ('seg_1B55_01.asm', '0A9F', 'push di'),
    ('seg_1B55_01.asm', '0AA0', 'push 0xb0'),
    ('seg_1B55_01.asm', '0AA3', 'push bp'),
    ('seg_1B55_01.asm', '0AA4', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0AA7', 'les di, ptr [0xdcdc]'),
    ('seg_1B55_01.asm', '0AAB', 'push es'),
    ('seg_1B55_01.asm', '0AAC', 'push di'),
    ('seg_1B55_01.asm', '0AAD', 'push 0x1d0'),
    ('seg_1B55_01.asm', '0AB0', 'push bp'),
    ('seg_1B55_01.asm', '0AB1', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0AB4', 'mov di, 0xdce0'),
    ('seg_1B55_01.asm', '0AB7', 'push ds'),
    ('seg_1B55_01.asm', '0AB8', 'push di'),
    ('seg_1B55_01.asm', '0AB9', 'push 1'),
    ('seg_1B55_01.asm', '0ABB', 'push bp'),
    ('seg_1B55_01.asm', '0ABC', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0ABF', 'les di, ptr [0xdce2]'),
    ('seg_1B55_01.asm', '0AC3', 'push es'),
    ('seg_1B55_01.asm', '0AC4', 'push di'),
    ('seg_1B55_01.asm', '0AC5', 'push 0x4674'),
    ('seg_1B55_01.asm', '0AC8', 'push bp'),
    ('seg_1B55_01.asm', '0AC9', 'call 0x8d9'),
    ('seg_1B55_01.asm', '0ACC', 'call far 24BC:1054'),
    ('seg_1B55_01.asm', '0AD1', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_01.asm', '0AD4', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_01.asm', '0AD7', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_01.asm', '0ADA', 'leave'),
    ('seg_1B55_01.asm', '0ADB', 'ret 2'),
    ('seg_1B55_02.asm', '0C3A', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0C3E', 'cmp byte ptr [bp + 6], 0'),
    ('seg_1B55_02.asm', '0C42', 'je 0xc47'),
    ('seg_1B55_02.asm', '0C44', 'call 0x3a5'),
    ('seg_1B55_02.asm', '0C47', 'mov byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0C4B', 'cmp byte ptr [0xde8a], 1'),
    ('seg_1B55_02.asm', '0C50', 'jne 0xc5a'),
    ('seg_1B55_02.asm', '0C52', 'mov word ptr [0xdf02], 0xff'),
    ('seg_1B55_02.asm', '0C58', 'jmp 0xc7c'),
    ('seg_1B55_02.asm', '0C5A', 'cmp byte ptr [bp + 8], 0'),
    ('seg_1B55_02.asm', '0C5E', 'je 0xc6f'),
    ('seg_1B55_02.asm', '0C60', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0C63', 'push ds'),
    ('seg_1B55_02.asm', '0C64', 'push di'),
    ('seg_1B55_02.asm', '0C65', 'call far 232A:1250'),
    ('seg_1B55_02.asm', '0C6A', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C6D', 'jmp 0xc7c'),
    ('seg_1B55_02.asm', '0C6F', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0C72', 'push ds'),
    ('seg_1B55_02.asm', '0C73', 'push di'),
    ('seg_1B55_02.asm', '0C74', 'call far 232A:121C'),
    ('seg_1B55_02.asm', '0C79', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C7C', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0C80', 'je 0xc8c'),
    ('seg_1B55_02.asm', '0C82', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0C85', 'push ax'),
    ('seg_1B55_02.asm', '0C86', 'call 0x91d'),
    ('seg_1B55_02.asm', '0C89', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C8C', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0C8F', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0C92', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_02.asm', '0C95', 'leave'),
    ('seg_1B55_02.asm', '0C96', 'retf 4'),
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
    ('seg_1B55_02.asm', '0E40', 'push bp'),
    ('seg_1B55_02.asm', '0E41', 'mov bp, sp'),
    ('seg_1B55_02.asm', '0E43', 'mov di, 0xe04'),
    ('seg_1B55_02.asm', '0E46', 'push cs'),
    ('seg_1B55_02.asm', '0E47', 'push di'),
    ('seg_1B55_02.asm', '0E48', 'call far 232A:06E5'),
    ('seg_1B55_02.asm', '0E4D', 'or al, al'),
    ('seg_1B55_02.asm', '0E4F', 'jne 0xe53'),
    ('seg_1B55_02.asm', '0E51', 'jmp 0xe78'),
    ('seg_1B55_02.asm', '0E53', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_02.asm', '0E57', 'cmp byte ptr es:[di + 0xf4], 0'),
    ('seg_1B55_02.asm', '0E5D', 'jne 0xe6d'),
    ('seg_1B55_02.asm', '0E5F', 'mov di, 0xe22'),
    ('seg_1B55_02.asm', '0E62', 'push cs'),
    ('seg_1B55_02.asm', '0E63', 'push di'),
    ('seg_1B55_02.asm', '0E64', 'call far 232A:06E5'),
    ('seg_1B55_02.asm', '0E69', 'or al, al'),
    ('seg_1B55_02.asm', '0E6B', 'je 0xe71'),
    ('seg_1B55_02.asm', '0E6D', 'push cs'),
    ('seg_1B55_02.asm', '0E6E', 'call 0xde2'),
    ('seg_1B55_02.asm', '0E71', 'xor ax, ax'),
    ('seg_1B55_02.asm', '0E73', 'call far 26C9:0116'),
    ('seg_1B55_02.asm', '0E78', 'leave'),
    ('seg_1B55_02.asm', '0E79', 'retf'),
    ('seg_0006_03.asm', '1B60', 'mov di, 0x45e6'),
    ('seg_0006_03.asm', '1B63', 'push ds'),
    ('seg_0006_03.asm', '1B64', 'push di'),
    ('seg_0006_03.asm', '1B65', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '1B68', 'push ds'),
    ('seg_0006_03.asm', '1B69', 'push di'),
    ('seg_0006_03.asm', '1B6A', 'call far 232A:052F'),
    ('seg_0006_03.asm', '1C55', 'mov di, 0xe0'),
    ('seg_0006_03.asm', '1C58', 'push ds'),
    ('seg_0006_03.asm', '1C59', 'push di'),
    ('seg_0006_03.asm', '1C5A', 'push 0x12'),
    ('seg_0006_03.asm', '1C5C', 'call far 232A:0F8B'),
    ('seg_0006_03.asm', '1C61', 'cmp byte ptr [0xde88], 0x20'),
    ('seg_0006_03.asm', '1C66', 'jne 0x1c72'),
    ('seg_0006_03.asm', '1C68', 'mov byte ptr [0xe0], 3'),
    ('seg_0006_03.asm', '1C6D', 'mov byte ptr [0xde88], 2'),
    ('seg_0006_03.asm', '1C72', 'cmp byte ptr [0xe0], 2'),
    ('seg_0006_03.asm', '1C77', 'jne 0x1c8f'),
    ('seg_0006_03.asm', '1C79', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1C7C', 'cmp byte ptr es:[di + 4], 2'),
    ('seg_0006_03.asm', '1C81', 'je 0x1c8f'),
    ('seg_0006_03.asm', '1C83', 'mov al, byte ptr [0xde88]'),
    ('seg_0006_03.asm', '1C86', 'push ax'),
    ('seg_0006_03.asm', '1C87', 'call far 232A:0783'),
    ('seg_0006_03.asm', '1C8C', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1C8F', 'cmp byte ptr [0xde88], 0xd2'),
    ('seg_0006_03.asm', '1C94', 'jne 0x1c9e'),
    ('seg_0006_03.asm', '1C96', 'call far 1B55:0E40'),
    ('seg_0006_03.asm', '1C9B', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1C9E', 'cmp byte ptr [0xde88], 0xcf'),
    ('seg_0006_03.asm', '1CA3', 'jne 0x1cad'),
    ('seg_0006_03.asm', '1CA5', 'call far 1B55:0DE2'),
    ('seg_0006_03.asm', '1CAA', 'jmp 0x1e7d'),
    ('seg_0006_03.asm', '1E7D', 'jmp 0x1b60'),
    ('seg_232A_01.asm', '0555', 'enter 0x15a, 0'),
    ('seg_232A_01.asm', '0559', 'mov bx, ss'),
    ('seg_232A_01.asm', '055B', 'mov es, bx'),
    ('seg_232A_01.asm', '055D', 'mov bx, ds'),
    ('seg_232A_01.asm', '055F', 'cld'),
    ('seg_232A_01.asm', '0560', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0563', 'lds si, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0566', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0567', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '0569', 'jb 0x56d'),
    ('seg_232A_01.asm', '056B', 'mov al, 0x50'),
    ('seg_232A_01.asm', '056D', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '056E', 'xchg cx, ax'),
    ('seg_232A_01.asm', '056F', 'xor ch, ch'),
    ('seg_232A_01.asm', '0571', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0573', 'mov ds, bx'),
    ('seg_232A_01.asm', '0575', 'cmp byte ptr [bp - 0x51], 0x20'),
    ('seg_232A_01.asm', '0579', 'je 0x5a1'),
    ('seg_232A_01.asm', '057B', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '057F', 'push ss'),
    ('seg_232A_01.asm', '0580', 'push di'),
    ('seg_232A_01.asm', '0581', 'mov di, 0x548'),
    ('seg_232A_01.asm', '0584', 'push cs'),
    ('seg_232A_01.asm', '0585', 'push di'),
    ('seg_232A_01.asm', '0586', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '058B', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '058E', 'push ss'),
    ('seg_232A_01.asm', '058F', 'push di'),
    ('seg_232A_01.asm', '0590', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '0595', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0598', 'push ss'),
    ('seg_232A_01.asm', '0599', 'push di'),
    ('seg_232A_01.asm', '059A', 'push 0x50'),
    ('seg_232A_01.asm', '059C', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05A1', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '05A5', 'push ss'),
    ('seg_232A_01.asm', '05A6', 'push di'),
    ('seg_232A_01.asm', '05A7', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05AA', 'push ss'),
    ('seg_232A_01.asm', '05AB', 'push di'),
    ('seg_232A_01.asm', '05AC', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '05B1', 'mov di, 0x548'),
    ('seg_232A_01.asm', '05B4', 'push cs'),
    ('seg_232A_01.asm', '05B5', 'push di'),
    ('seg_232A_01.asm', '05B6', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '05BB', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05BE', 'push ss'),
    ('seg_232A_01.asm', '05BF', 'push di'),
    ('seg_232A_01.asm', '05C0', 'push 0x50'),
    ('seg_232A_01.asm', '05C2', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05C7', 'mov al, byte ptr [bp - 0x52]'),
    ('seg_232A_01.asm', '05CA', 'xor ah, ah'),
    ('seg_232A_01.asm', '05CC', 'mov word ptr [bp - 0x54], ax'),
    ('seg_232A_01.asm', '05CF', 'mov ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05D2', 'inc ax'),
    ('seg_232A_01.asm', '05D3', 'mov di, ax'),
    ('seg_232A_01.asm', '05D5', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '05D8', 'push ss'),
    ('seg_232A_01.asm', '05D9', 'push di'),
    ('seg_232A_01.asm', '05DA', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05DD', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05E0', 'push ax'),
    ('seg_232A_01.asm', '05E1', 'push 0xfe'),
    ('seg_232A_01.asm', '05E4', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '05E9', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05EC', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05EF', 'shr ax, 1'),
    ('seg_232A_01.asm', '05F1', 'inc ax'),
    ('seg_232A_01.asm', '05F2', 'mov word ptr [bp - 0x56], ax'),
    ('seg_232A_01.asm', '05F5', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '05F8', 'push ss'),
    ('seg_232A_01.asm', '05F9', 'push di'),
    ('seg_232A_01.asm', '05FA', 'mov di, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '05FD', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '0600', 'push ss'),
    ('seg_232A_01.asm', '0601', 'push di'),
    ('seg_232A_01.asm', '0602', 'push word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '0605', 'call far 24BC:01C2'),
    ('seg_232A_01.asm', '060A', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '060D', 'push ss'),
    ('seg_232A_01.asm', '060E', 'push di'),
    ('seg_232A_01.asm', '060F', 'mov ax, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '0612', 'dec ax'),
    ('seg_232A_01.asm', '0613', 'push ax'),
    ('seg_232A_01.asm', '0614', 'push 0xfe'),
    ('seg_232A_01.asm', '0617', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '061C', 'mov byte ptr [bp - 0x52], 0x50'),
    ('seg_232A_01.asm', '0620', 'mov di, 0x54a'),
    ('seg_232A_01.asm', '0623', 'push cs'),
    ('seg_232A_01.asm', '0624', 'push di'),
    ('seg_232A_01.asm', '0625', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0628', 'push ss'),
    ('seg_232A_01.asm', '0629', 'push di'),
    ('seg_232A_01.asm', '062A', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '062F', 'or ax, ax'),
    ('seg_232A_01.asm', '0631', 'jne 0x64d'),
    ('seg_232A_01.asm', '0633', 'mov al, byte ptr [0xa2a6]'),
    ('seg_232A_01.asm', '0636', 'push ax'),
    ('seg_232A_01.asm', '0637', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '063A', 'push ss'),
    ('seg_232A_01.asm', '063B', 'push di'),
    ('seg_232A_01.asm', '063C', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '063F', 'push ax'),
    ('seg_232A_01.asm', '0640', 'push 1'),
    ('seg_232A_01.asm', '0642', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0645', 'push es'),
    ('seg_232A_01.asm', '0646', 'push di'),
    ('seg_232A_01.asm', '0647', 'push cs'),
    ('seg_232A_01.asm', '0648', 'call 0x41b'),
    ('seg_232A_01.asm', '064B', 'jmp 0x663'),
    ('seg_232A_01.asm', '064D', 'push -0x7e'),
    ('seg_232A_01.asm', '064F', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0652', 'push ss'),
    ('seg_232A_01.asm', '0653', 'push di'),
    ('seg_232A_01.asm', '0654', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0657', 'push ax'),
    ('seg_232A_01.asm', '0658', 'push 1'),
    ('seg_232A_01.asm', '065A', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '065D', 'push es'),
    ('seg_232A_01.asm', '065E', 'push di'),
    ('seg_232A_01.asm', '065F', 'push cs'),
    ('seg_232A_01.asm', '0660', 'call 0x41b'),
    ('seg_232A_01.asm', '0663', 'mov di, 0x54d'),
    ('seg_232A_01.asm', '0666', 'push cs'),
    ('seg_232A_01.asm', '0667', 'push di'),
    ('seg_232A_01.asm', '0668', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '066B', 'push ss'),
    ('seg_232A_01.asm', '066C', 'push di'),
    ('seg_232A_01.asm', '066D', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '0672', 'mov word ptr [bp - 0x58], ax'),
    ('seg_232A_01.asm', '0675', 'cmp word ptr [bp - 0x58], 0'),
    ('seg_232A_01.asm', '0679', 'jne 0x67d'),
    ('seg_232A_01.asm', '067B', 'jmp 0x6d9'),
    ('seg_232A_01.asm', '067D', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '0680', 'add ax, 3'),
    ('seg_232A_01.asm', '0683', 'shl ax, 1'),
    ('seg_232A_01.asm', '0685', 'mov dx, ax'),
    ('seg_232A_01.asm', '0687', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '068A', 'xor ah, ah'),
    ('seg_232A_01.asm', '068C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0690', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0693', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0696', 'add di, ax'),
    ('seg_232A_01.asm', '0698', 'add di, dx'),
    ('seg_232A_01.asm', '069A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '069E', 'push es'),
    ('seg_232A_01.asm', '069F', 'push di'),
    ('seg_232A_01.asm', '06A0', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06A3', 'push ax'),
    ('seg_232A_01.asm', '06A4', 'push 1'),
    ('seg_232A_01.asm', '06A6', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06AB', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '06AE', 'add ax, 5'),
    ('seg_232A_01.asm', '06B1', 'shl ax, 1'),
    ('seg_232A_01.asm', '06B3', 'mov dx, ax'),
    ('seg_232A_01.asm', '06B5', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '06B8', 'xor ah, ah'),
    ('seg_232A_01.asm', '06BA', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '06BE', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '06C1', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '06C4', 'add di, ax'),
    ('seg_232A_01.asm', '06C6', 'add di, dx'),
    ('seg_232A_01.asm', '06C8', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '06CC', 'push es'),
    ('seg_232A_01.asm', '06CD', 'push di'),
    ('seg_232A_01.asm', '06CE', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06D1', 'push ax'),
    ('seg_232A_01.asm', '06D2', 'push 1'),
    ('seg_232A_01.asm', '06D4', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06D9', 'leave'),
    ('seg_232A_01.asm', '06DA', 'retf 0xa'),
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
    ('seg_232A_01.asm', '0795', 'enter 0x20, 0'),
    ('seg_232A_01.asm', '0799', 'mov bx, ss'),
    ('seg_232A_01.asm', '079B', 'mov es, bx'),
    ('seg_232A_01.asm', '079D', 'mov bx, ds'),
    ('seg_232A_01.asm', '079F', 'cld'),
    ('seg_232A_01.asm', '07A0', 'lea di, [bp - 0x20]'),
    ('seg_232A_01.asm', '07A3', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '07A6', 'mov cx, 0x20'),
    ('seg_232A_01.asm', '07A9', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '07AB', 'mov ds, bx'),
    ('seg_232A_01.asm', '07AD', 'push cs'),
    ('seg_232A_01.asm', '07AE', 'call 0x99b'),
    ('seg_232A_01.asm', '07B1', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_01.asm', '07B4', 'mov ah, 1'),
    ('seg_232A_01.asm', '07B6', 'mov dx, 0x20'),
    ('seg_232A_01.asm', '07B9', 'call far 26C9:0E1F'),
    ('seg_232A_01.asm', '07BE', 'mov di, dx'),
    ('seg_232A_01.asm', '07C0', 'test byte ptr [bp + di - 0x20], al'),
    ('seg_232A_01.asm', '07C3', 'je 0x7ad'),
    ('seg_232A_01.asm', '07C5', 'leave'),
    ('seg_232A_01.asm', '07C6', 'retf 4'),
    ('seg_232A_01.asm', '041B', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '041F', 'mov bx, ss'),
    ('seg_232A_01.asm', '0421', 'mov es, bx'),
    ('seg_232A_01.asm', '0423', 'mov bx, ds'),
    ('seg_232A_01.asm', '0425', 'cld'),
    ('seg_232A_01.asm', '0426', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '042A', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '042D', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '042E', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '042F', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0430', 'xor ch, ch'),
    ('seg_232A_01.asm', '0432', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0434', 'mov ds, bx'),
    ('seg_232A_01.asm', '0436', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '0439', 'xor ah, ah'),
    ('seg_232A_01.asm', '043B', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '043E', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0441', 'xor ah, ah'),
    ('seg_232A_01.asm', '0443', 'shl ax, 1'),
    ('seg_232A_01.asm', '0445', 'mov dx, ax'),
    ('seg_232A_01.asm', '0447', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '044A', 'xor ah, ah'),
    ('seg_232A_01.asm', '044C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0450', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0453', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0456', 'add di, ax'),
    ('seg_232A_01.asm', '0458', 'add di, dx'),
    ('seg_232A_01.asm', '045A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '045E', 'push es'),
    ('seg_232A_01.asm', '045F', 'push di'),
    ('seg_232A_01.asm', '0460', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '0463', 'push ax'),
    ('seg_232A_01.asm', '0464', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0468', 'xor ah, ah'),
    ('seg_232A_01.asm', '046A', 'push ax'),
    ('seg_232A_01.asm', '046B', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '0470', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0474', 'push ss'),
    ('seg_232A_01.asm', '0475', 'push di'),
    ('seg_232A_01.asm', '0476', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0479', 'xor ah, ah'),
    ('seg_232A_01.asm', '047B', 'shl ax, 1'),
    ('seg_232A_01.asm', '047D', 'mov dx, ax'),
    ('seg_232A_01.asm', '047F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0482', 'xor ah, ah'),
    ('seg_232A_01.asm', '0484', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0488', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '048B', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '048E', 'add di, ax'),
    ('seg_232A_01.asm', '0490', 'add di, dx'),
    ('seg_232A_01.asm', '0492', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0496', 'push es'),
    ('seg_232A_01.asm', '0497', 'push di'),
    ('seg_232A_01.asm', '0498', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '049D', 'leave'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_232A_01.asm', '04A1', 'enter 2, 0'),
    ('seg_232A_01.asm', '04A5', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '04A8', 'mov byte ptr [bp - 2], al'),
    ('seg_232A_01.asm', '04AB', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '04AE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '04B1', 'ja 0x503'),
    ('seg_232A_01.asm', '04B3', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '04B6', 'jmp 0x4bb'),
    ('seg_232A_01.asm', '04B8', 'inc byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04BB', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04BE', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C0', 'shl ax, 1'),
    ('seg_232A_01.asm', '04C2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04C4', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04C7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C9', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '04CD', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '04D0', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '04D3', 'add di, ax'),
    ('seg_232A_01.asm', '04D5', 'add di, dx'),
    ('seg_232A_01.asm', '04D7', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '04DB', 'push es'),
    ('seg_232A_01.asm', '04DC', 'push di'),
    ('seg_232A_01.asm', '04DD', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04E0', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04E4', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '04E7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E9', 'sub ax, dx'),
    ('seg_232A_01.asm', '04EB', 'inc ax'),
    ('seg_232A_01.asm', '04EC', 'push ax'),
    ('seg_232A_01.asm', '04ED', 'mov ax, word ptr [0xdd64]'),
    ('seg_232A_01.asm', '04F0', 'shl ax, 8'),
    ('seg_232A_01.asm', '04F3', 'add ax, 0x20'),
    ('seg_232A_01.asm', '04F6', 'push ax'),
    ('seg_232A_01.asm', '04F7', 'push cs'),
    ('seg_232A_01.asm', '04F8', 'call 0x26c'),
    ('seg_232A_01.asm', '04FB', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04FE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '0501', 'jne 0x4b8'),
    ('seg_232A_01.asm', '0503', 'leave'),
    ('seg_232A_01.asm', '0504', 'retf 0xc'),
    ('seg_232A_02.asm', '099B', 'push bp'),
    ('seg_232A_02.asm', '099C', 'mov bp, sp'),
    ('seg_232A_02.asm', '099E', 'call far 24BC:0C17'),
    ('seg_232A_02.asm', '09A3', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09A8', 'jne 0x9b6'),
    ('seg_232A_02.asm', '09AA', 'push 1'),
    ('seg_232A_02.asm', '09AC', 'push 0x50'),
    ('seg_232A_02.asm', '09AE', 'push 1'),
    ('seg_232A_02.asm', '09B0', 'push 0x18'),
    ('seg_232A_02.asm', '09B2', 'push cs'),
    ('seg_232A_02.asm', '09B3', 'call 0x869'),
    ('seg_232A_02.asm', '09B6', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09BB', 'je 0x99e'),
    ('seg_232A_02.asm', '09BD', 'leave'),
    ('seg_232A_02.asm', '09BE', 'retf'),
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
    ('seg_232A_02.asm', '11D6', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11D8', 'mov byte ptr [bp - 1], 0'),
    ('seg_232A_02.asm', '11DC', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '11DF', 'leave'),
    ('seg_232A_02.asm', '11E0', 'retf 2'),
    ('seg_232A_02.asm', '11E3', 'enter 2, 0'),
    ('seg_232A_02.asm', '11E7', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '11EA', 'push es'),
    ('seg_232A_02.asm', '11EB', 'push di'),
    ('seg_232A_02.asm', '11EC', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '11EF', 'call far 24BC:116A'),
    ('seg_232A_02.asm', '11F4', 'cmp word ptr [0xdf02], 0'),
    ('seg_232A_02.asm', '11F9', 'mov al, 0'),
    ('seg_232A_02.asm', '11FB', 'jne 0x11fe'),
    ('seg_232A_02.asm', '11FD', 'inc ax'),
    ('seg_232A_02.asm', '11FE', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '1201', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '1204', 'leave'),
    ('seg_232A_02.asm', '1205', 'retf 6'),
    ('seg_232A_02.asm', '1208', 'push bp'),
    ('seg_232A_02.asm', '1209', 'mov bp, sp'),
    ('seg_232A_02.asm', '120B', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '120E', 'push es'),
    ('seg_232A_02.asm', '120F', 'push di'),
    ('seg_232A_02.asm', '1210', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1213', 'call far 24BC:11E1'),
    ('seg_232A_02.asm', '1218', 'leave'),
    ('seg_232A_02.asm', '1219', 'retf 6'),
    ('seg_232A_02.asm', '121C', 'enter 0x52, 0'),
    ('seg_232A_02.asm', '1220', 'mov bx, ss'),
    ('seg_232A_02.asm', '1222', 'mov es, bx'),
    ('seg_232A_02.asm', '1224', 'mov bx, ds'),
    ('seg_232A_02.asm', '1226', 'cld'),
    ('seg_232A_02.asm', '1227', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '122A', 'lds si, ptr [bp + 6]'),
    ('seg_232A_02.asm', '122D', 'lodsb al, byte ptr [si]'),
    ('seg_232A_02.asm', '122E', 'cmp al, 0x50'),
    ('seg_232A_02.asm', '1230', 'jb 0x1234'),
    ('seg_232A_02.asm', '1232', 'mov al, 0x50'),
    ('seg_232A_02.asm', '1234', 'stosb byte ptr es:[di], al'),
    ('seg_232A_02.asm', '1235', 'xchg cx, ax'),
    ('seg_232A_02.asm', '1236', 'xor ch, ch'),
    ('seg_232A_02.asm', '1238', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_02.asm', '123A', 'mov ds, bx'),
    ('seg_232A_02.asm', '123C', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '123F', 'push ss'),
    ('seg_232A_02.asm', '1240', 'push di'),
    ('seg_232A_02.asm', '1241', 'call far 24BC:1304'),
    ('seg_232A_02.asm', '1246', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '1249', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '124C', 'leave'),
    ('seg_232A_02.asm', '124D', 'retf 4'),
    ('seg_232A_02.asm', '1250', 'enter 0x52, 0'),
    ('seg_232A_02.asm', '1254', 'mov bx, ss'),
    ('seg_232A_02.asm', '1256', 'mov es, bx'),
    ('seg_232A_02.asm', '1258', 'mov bx, ds'),
    ('seg_232A_02.asm', '125A', 'cld'),
    ('seg_232A_02.asm', '125B', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '125E', 'lds si, ptr [bp + 6]'),
    ('seg_232A_02.asm', '1261', 'lodsb al, byte ptr [si]'),
    ('seg_232A_02.asm', '1262', 'cmp al, 0x50'),
    ('seg_232A_02.asm', '1264', 'jb 0x1268'),
    ('seg_232A_02.asm', '1266', 'mov al, 0x50'),
    ('seg_232A_02.asm', '1268', 'stosb byte ptr es:[di], al'),
    ('seg_232A_02.asm', '1269', 'xchg cx, ax'),
    ('seg_232A_02.asm', '126A', 'xor ch, ch'),
    ('seg_232A_02.asm', '126C', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_02.asm', '126E', 'mov ds, bx'),
    ('seg_232A_02.asm', '1270', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '1273', 'push ss'),
    ('seg_232A_02.asm', '1274', 'push di'),
    ('seg_232A_02.asm', '1275', 'call far 24BC:1341'),
    ('seg_232A_02.asm', '127A', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '127D', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '1280', 'leave'),
    ('seg_232A_02.asm', '1281', 'retf 4'),
    ('seg_26C9_02.asm', '0B53', 'cld'),
    ('seg_26C9_02.asm', '0B54', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B56', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B58', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0B5C', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B60', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B61', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B62', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B64', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B66', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B68', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B6A', 'retf 4'),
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
    ('seg_26C9_02.asm', '0BD2', 'cld'),
    ('seg_26C9_02.asm', '0BD3', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0BD5', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0BD7', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0BDB', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BDF', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0BE2', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0BE4', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BE5', 'add byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BE8', 'jae 0xbf2'),
    ('seg_26C9_02.asm', '0BEA', 'mov byte ptr es:[di], 0xff'),
    ('seg_26C9_02.asm', '0BEE', 'mov al, cl'),
    ('seg_26C9_02.asm', '0BF0', 'not al'),
    ('seg_26C9_02.asm', '0BF2', 'add di, cx'),
    ('seg_26C9_02.asm', '0BF4', 'inc di'),
    ('seg_26C9_02.asm', '0BF5', 'mov cl, al'),
    ('seg_26C9_02.asm', '0BF7', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BF9', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_26C9_02.asm', '0BFE', 'push bp'),
    ('seg_26C9_02.asm', '0BFF', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0C01', 'push ds'),
    ('seg_26C9_02.asm', '0C02', 'lds si, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C05', 'cld'),
    ('seg_26C9_02.asm', '0C06', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C07', 'or al, al'),
    ('seg_26C9_02.asm', '0C09', 'je 0xc37'),
    ('seg_26C9_02.asm', '0C0B', 'mov dl, al'),
    ('seg_26C9_02.asm', '0C0D', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0C0F', 'les di, ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C12', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C15', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0C17', 'sub cx, dx'),
    ('seg_26C9_02.asm', '0C19', 'jb 0xc37'),
    ('seg_26C9_02.asm', '0C1B', 'inc cx'),
    ('seg_26C9_02.asm', '0C1C', 'inc di'),
    ('seg_26C9_02.asm', '0C1D', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C1E', 'repne scasb al, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C20', 'jne 0xc37'),
    ('seg_26C9_02.asm', '0C22', 'mov ax, di'),
    ('seg_26C9_02.asm', '0C24', 'mov bx, cx'),
    ('seg_26C9_02.asm', '0C26', 'mov cx, dx'),
    ('seg_26C9_02.asm', '0C28', 'dec cx'),
    ('seg_26C9_02.asm', '0C29', 'repe cmpsb byte ptr [si], byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C2B', 'je 0xc3b'),
    ('seg_26C9_02.asm', '0C2D', 'mov di, ax'),
    ('seg_26C9_02.asm', '0C2F', 'mov cx, bx'),
    ('seg_26C9_02.asm', '0C31', 'mov si, word ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C34', 'inc si'),
    ('seg_26C9_02.asm', '0C35', 'jmp 0xc1d'),
    ('seg_26C9_02.asm', '0C37', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0C39', 'jmp 0xc3f'),
    ('seg_26C9_02.asm', '0C3B', 'dec ax'),
    ('seg_26C9_02.asm', '0C3C', 'sub ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C3F', 'pop ds'),
    ('seg_26C9_02.asm', '0C40', 'pop bp'),
    ('seg_26C9_02.asm', '0C41', 'retf 8'),
    ('seg_26C9_02.asm', '0E1F', 'mov ch, al'),
    ('seg_26C9_02.asm', '0E21', 'mov cl, 3'),
    ('seg_26C9_02.asm', '0E23', 'shr ch, cl'),
    ('seg_26C9_02.asm', '0E25', 'sub ch, dh'),
    ('seg_26C9_02.asm', '0E27', 'jb 0xe3a'),
    ('seg_26C9_02.asm', '0E29', 'cmp ch, dl'),
    ('seg_26C9_02.asm', '0E2B', 'jae 0xe3a'),
    ('seg_26C9_02.asm', '0E2D', 'mov dl, ch'),
    ('seg_26C9_02.asm', '0E2F', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0E31', 'and al, 7'),
    ('seg_26C9_02.asm', '0E33', 'mov cl, al'),
    ('seg_26C9_02.asm', '0E35', 'mov al, ah'),
    ('seg_26C9_02.asm', '0E37', 'rol al, cl'),
    ('seg_26C9_02.asm', '0E39', 'retf'),
    ('seg_26C9_02.asm', '0E3A', 'cdq'),
    ('seg_26C9_02.asm', '0E3B', 'xchg dx, ax'),
    ('seg_26C9_02.asm', '0E3C', 'xor dx, dx'),
    ('seg_26C9_02.asm', '0E3E', 'retf'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_24BC_01.asm', '01C2', 'push bp'),
    ('seg_24BC_01.asm', '01C3', 'mov bp, sp'),
    ('seg_24BC_01.asm', '01C5', 'push ds'),
    ('seg_24BC_01.asm', '01C6', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '01CA', 'les di, ptr [bp + 8]'),
    ('seg_24BC_01.asm', '01CE', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01D2', 'mov dx, 0'),
    ('seg_24BC_01.asm', '01D5', 'mov bx, 2'),
    ('seg_24BC_01.asm', '01D8', 'div bx'),
    ('seg_24BC_01.asm', '01DA', 'mov cx, ax'),
    ('seg_24BC_01.asm', '01DC', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01E0', 'cld'),
    ('seg_24BC_01.asm', '01E1', 'cmp si, di'),
    ('seg_24BC_01.asm', '01E3', 'ja 0x1f6'),
    ('seg_24BC_01.asm', '01E5', 'std'),
    ('seg_24BC_01.asm', '01E6', 'add si, ax'),
    ('seg_24BC_01.asm', '01E8', 'dec si'),
    ('seg_24BC_01.asm', '01E9', 'add di, ax'),
    ('seg_24BC_01.asm', '01EB', 'dec di'),
    ('seg_24BC_01.asm', '01EC', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01EF', 'je 0x1f2'),
    ('seg_24BC_01.asm', '01F1', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01F2', 'dec si'),
    ('seg_24BC_01.asm', '01F3', 'dec di'),
    ('seg_24BC_01.asm', '01F4', 'jmp 0x1fc'),
    ('seg_24BC_01.asm', '01F6', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01F9', 'je 0x1fc'),
    ('seg_24BC_01.asm', '01FB', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01FC', 'rep movsw word ptr es:[di], word ptr [si]'),
    ('seg_24BC_01.asm', '01FE', 'pop ds'),
    ('seg_24BC_01.asm', '01FF', 'leave'),
    ('seg_24BC_01.asm', '0200', 'retf 0xa'),
    ('seg_24BC_01.asm', '0222', 'push bp'),
    ('seg_24BC_01.asm', '0223', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0225', 'mov cx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0229', 'push cx'),
    ('seg_24BC_01.asm', '022A', 'shr cx, 1'),
    ('seg_24BC_01.asm', '022C', 'cld'),
    ('seg_24BC_01.asm', '022D', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0231', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0235', 'mov ah, al'),
    ('seg_24BC_01.asm', '0237', 'rep stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0239', 'pop cx'),
    ('seg_24BC_01.asm', '023A', 'and cx, 1'),
    ('seg_24BC_01.asm', '023D', 'rep stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '023F', 'leave'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
    ('seg_24BC_01.asm', '034B', 'push bp'),
    ('seg_24BC_01.asm', '034C', 'mov bp, sp'),
    ('seg_24BC_01.asm', '034E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0352', 'jbe 0x369'),
    ('seg_24BC_01.asm', '0354', 'push ds'),
    ('seg_24BC_01.asm', '0355', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0359', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '035D', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0361', 'cld'),
    ('seg_24BC_01.asm', '0362', 'jcxz 0x368'),
    ('seg_24BC_01.asm', '0364', 'inc di'),
    ('seg_24BC_01.asm', '0365', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0366', 'loop 0x364'),
    ('seg_24BC_01.asm', '0368', 'pop ds'),
    ('seg_24BC_01.asm', '0369', 'leave'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
    ('seg_24BC_01.asm', '0568', 'push bp'),
    ('seg_24BC_01.asm', '0569', 'mov bp, sp'),
    ('seg_24BC_01.asm', '056B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '0570', 'je 0x596'),
    ('seg_24BC_01.asm', '0572', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '0577', 'jne 0x596'),
    ('seg_24BC_01.asm', '0579', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '057C', 'shl ax, 1'),
    ('seg_24BC_01.asm', '057E', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '0582', 'add di, ax'),
    ('seg_24BC_01.asm', '0584', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '0588', 'push es'),
    ('seg_24BC_01.asm', '0589', 'push di'),
    ('seg_24BC_01.asm', '058A', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '058D', 'push ds'),
    ('seg_24BC_01.asm', '058E', 'push di'),
    ('seg_24BC_01.asm', '058F', 'push 0xa0'),
    ('seg_24BC_01.asm', '0592', 'push cs'),
    ('seg_24BC_01.asm', '0593', 'call 0x1c2'),
    ('seg_24BC_01.asm', '0596', 'leave'),
    ('seg_24BC_01.asm', '0597', 'retf'),
    ('seg_24BC_01.asm', '0598', 'push bp'),
    ('seg_24BC_01.asm', '0599', 'mov bp, sp'),
    ('seg_24BC_01.asm', '059B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '05A0', 'je 0x5c6'),
    ('seg_24BC_01.asm', '05A2', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '05A7', 'jne 0x5c6'),
    ('seg_24BC_01.asm', '05A9', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '05AC', 'push ds'),
    ('seg_24BC_01.asm', '05AD', 'push di'),
    ('seg_24BC_01.asm', '05AE', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '05B1', 'shl ax, 1'),
    ('seg_24BC_01.asm', '05B3', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '05B7', 'add di, ax'),
    ('seg_24BC_01.asm', '05B9', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '05BD', 'push es'),
    ('seg_24BC_01.asm', '05BE', 'push di'),
    ('seg_24BC_01.asm', '05BF', 'push 0xa0'),
    ('seg_24BC_01.asm', '05C2', 'push cs'),
    ('seg_24BC_01.asm', '05C3', 'call 0x1c2'),
    ('seg_24BC_01.asm', '05C6', 'leave'),
    ('seg_24BC_01.asm', '05C7', 'retf'),
    ('seg_24BC_02.asm', '1054', 'enter 0x14, 0'),
    ('seg_24BC_02.asm', '1058', 'cmp word ptr [0xdf04], 0'),
    ('seg_24BC_02.asm', '105D', 'jne 0x1061'),
    ('seg_24BC_02.asm', '105F', 'jmp 0x1075'),
    ('seg_24BC_02.asm', '1061', 'mov ax, word ptr [0xdf04]'),
    ('seg_24BC_02.asm', '1064', 'mov word ptr [bp - 0x12], ax'),
    ('seg_24BC_02.asm', '1067', 'mov byte ptr [bp - 0x13], 0x3e'),
    ('seg_24BC_02.asm', '106B', 'lea di, [bp - 0x14]'),
    ('seg_24BC_02.asm', '106E', 'push ss'),
    ('seg_24BC_02.asm', '106F', 'push di'),
    ('seg_24BC_02.asm', '1070', 'call far 26B8:00A7'),
    ('seg_24BC_02.asm', '1075', 'leave'),
    ('seg_24BC_02.asm', '1076', 'retf'),
    ('seg_24BC_02.asm', '116A', 'enter 0x14, 0'),
    ('seg_24BC_02.asm', '116E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_02.asm', '1172', 'je 0x117b'),
    ('seg_24BC_02.asm', '1174', 'cmp word ptr [0xdf04], 0'),
    ('seg_24BC_02.asm', '1179', 'jne 0x117d'),
    ('seg_24BC_02.asm', '117B', 'jmp 0x11dd'),
    ('seg_24BC_02.asm', '117D', 'les di, ptr [bp + 8]'),
    ('seg_24BC_02.asm', '1180', 'mov ax, es'),
    ('seg_24BC_02.asm', '1182', 'mov word ptr [bp - 6], ax'),
    ('seg_24BC_02.asm', '1185', 'mov ax, di'),
    ('seg_24BC_02.asm', '1187', 'mov word ptr [bp - 0xe], ax'),
    ('seg_24BC_02.asm', '118A', 'mov byte ptr [bp - 0x13], 0x40'),
    ('seg_24BC_02.asm', '118E', 'mov ax, word ptr [0xdf04]'),
    ('seg_24BC_02.asm', '1191', 'mov word ptr [bp - 0x12], ax'),
    ('seg_24BC_02.asm', '1194', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '1197', 'mov word ptr [bp - 0x10], ax'),
    ('seg_24BC_02.asm', '119A', 'lea di, [bp - 0x14]'),
    ('seg_24BC_02.asm', '119D', 'push ss'),
    ('seg_24BC_02.asm', '119E', 'push di'),
    ('seg_24BC_02.asm', '119F', 'call far 26B8:00A7'),
    ('seg_24BC_02.asm', '11A4', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '11A7', 'and ax, 1'),
    ('seg_24BC_02.asm', '11AA', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '11AD', 'jne 0x11b7'),
    ('seg_24BC_02.asm', '11AF', 'mov ax, word ptr [bp - 0x14]'),
    ('seg_24BC_02.asm', '11B2', 'mov word ptr [0xdf02], ax'),
    ('seg_24BC_02.asm', '11B5', 'jmp 0x11cc'),
    ('seg_24BC_02.asm', '11B7', 'mov ax, word ptr [bp - 0x14]'),
    ('seg_24BC_02.asm', '11BA', 'cmp ax, word ptr [bp - 0x10]'),
    ('seg_24BC_02.asm', '11BD', 'je 0x11cc'),
    ('seg_24BC_02.asm', '11BF', 'cmp word ptr [0xdf04], 4'),
    ('seg_24BC_02.asm', '11C4', 'je 0x11cc'),
    ('seg_24BC_02.asm', '11C6', 'mov word ptr [0xdf02], 0x25'),
    ('seg_24BC_02.asm', '11CC', 'mov di, 0x1168'),
    ('seg_24BC_02.asm', '11CF', 'push cs'),
    ('seg_24BC_02.asm', '11D0', 'push di'),
    ('seg_24BC_02.asm', '11D1', 'mov di, 0xa43d'),
    ('seg_24BC_02.asm', '11D4', 'push ds'),
    ('seg_24BC_02.asm', '11D5', 'push di'),
    ('seg_24BC_02.asm', '11D6', 'push 0xc'),
    ('seg_24BC_02.asm', '11D8', 'call far 26C9:0B6D'),
    ('seg_24BC_02.asm', '11DD', 'leave'),
    ('seg_24BC_02.asm', '11DE', 'retf 6'),
    ('seg_24BC_02.asm', '11E1', 'enter 0x14, 0'),
    ('seg_24BC_02.asm', '11E5', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_02.asm', '11E9', 'je 0x11f2'),
    ('seg_24BC_02.asm', '11EB', 'cmp word ptr [0xdf04], 0'),
    ('seg_24BC_02.asm', '11F0', 'jne 0x11f4'),
    ('seg_24BC_02.asm', '11F2', 'jmp 0x1246'),
    ('seg_24BC_02.asm', '11F4', 'les di, ptr [bp + 8]'),
    ('seg_24BC_02.asm', '11F7', 'mov ax, es'),
    ('seg_24BC_02.asm', '11F9', 'mov word ptr [bp - 6], ax'),
    ('seg_24BC_02.asm', '11FC', 'mov ax, di'),
    ('seg_24BC_02.asm', '11FE', 'mov word ptr [bp - 0xe], ax'),
    ('seg_24BC_02.asm', '1201', 'mov byte ptr [bp - 0x13], 0x3f'),
    ('seg_24BC_02.asm', '1205', 'mov ax, word ptr [0xdf04]'),
    ('seg_24BC_02.asm', '1208', 'mov word ptr [bp - 0x12], ax'),
    ('seg_24BC_02.asm', '120B', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '120E', 'mov word ptr [bp - 0x10], ax'),
    ('seg_24BC_02.asm', '1211', 'lea di, [bp - 0x14]'),
    ('seg_24BC_02.asm', '1214', 'push ss'),
    ('seg_24BC_02.asm', '1215', 'push di'),
    ('seg_24BC_02.asm', '1216', 'call far 26B8:00A7'),
    ('seg_24BC_02.asm', '121B', 'mov ax, word ptr [bp - 0x10]'),
    ('seg_24BC_02.asm', '121E', 'mov word ptr [0xdf00], ax'),
    ('seg_24BC_02.asm', '1221', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '1224', 'and ax, 1'),
    ('seg_24BC_02.asm', '1227', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '122A', 'jne 0x1232'),
    ('seg_24BC_02.asm', '122C', 'mov ax, word ptr [bp - 0x14]'),
    ('seg_24BC_02.asm', '122F', 'mov word ptr [0xdf02], ax'),
    ('seg_24BC_02.asm', '1232', 'cmp word ptr [bp - 0x14], 0'),
    ('seg_24BC_02.asm', '1236', 'je 0x1246'),
    ('seg_24BC_02.asm', '1238', 'mov ax, word ptr [bp - 0x14]'),
    ('seg_24BC_02.asm', '123B', 'cmp ax, word ptr [bp - 0x10]'),
    ('seg_24BC_02.asm', '123E', 'jae 0x1246'),
    ('seg_24BC_02.asm', '1240', 'mov ax, word ptr [bp - 0x14]'),
    ('seg_24BC_02.asm', '1243', 'mov word ptr [0xdf00], ax'),
    ('seg_24BC_02.asm', '1246', 'leave'),
    ('seg_24BC_02.asm', '1247', 'retf 6'),
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_1B55_01.asm', '0917', "pstr '.....'"),
    ('seg_1B55_02.asm', '0E04', "pstr 'Are you sure you want to quit'"),
    ('seg_1B55_02.asm', '0E22', "pstr 'Do you want to save this game'"),
    ('seg_232A_02.asm', '118A', "pstr 'try again'"),
    ('seg_232A_01.asm', '0548', "db 01 20 02 2E 2E ; . ..."),
    ('seg_232A_01.asm', '054D', "pstr '? (Y/N)'"),
    ('seg_232A_01.asm', '06DD', "pstr '? (Y/N)'"),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for name, addr, text in DATA_LINES:
        lines = [' '.join(ln.split()) for ln in (T216.T189.CODE / name).read_text().splitlines() if ln.startswith(addr + ' ')]
        if lines != [addr + ' ' + text]:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model

SCREEN_ROWS, SCREEN_COLS = 25, 80
ROW = T239.ROW                                  # 06FD ... 073D: the 0-based row of the one-row messages
SAVE_KEY, QUIT_KEY = 0xCF, 0xD2                 # 1CA1 (cmp [DS:DE88], 0xCF) and 1C8F (cmp [DS:DE88], 0xD2): the codes of the loop's keys
SCANS = {'F7': 0x41, 'F10': 0x44}               # the keyboard's scan codes of the two keys
QUIT_TEXT, SAVE_TEXT, RETRY_TEXT = 'Are you sure you want to quit', 'Do you want to save this game', 'try again'     # cs:0E04, cs:0E22, cs:118A
DOTS = '.....'                                  # cs:0917 (0943 ... 0948)
AUTO_SAVE = 0xF4                                # 0E57: the byte +0xF4 of the week-state record [DS:D7D2]: Auto save game (F229)
NO_ERROR, ABORT = 0, 0xFF                       # DS:DF02: 11A5 (no error), 11AE and 0C52 (no question)
FIRST_PASS = DS[0xEC4]                          # 096D: the flag DS:0EC4 the first pass of a load finds set
NAMES_AT, NAME_STEP = 0xEAE, 11                 # 092B ... 0938: the names at DS:0EAE, 11 bytes each
GAME_ON = re.compile(r'GAME NAME: (\S+)')
EXTENSION = '.1-0'                              # F238: cs:0307


def pstr(addr):
    return bytes(DS[addr + 1 + i] for i in range(DS[addr])).decode('latin-1')


TEXTS = [pstr(NAMES_AT + NAME_STEP * k) for k in (0, 1)]         # 0931 ... 0938: the name of the flag: 0 Saving, 1 Loading


def listing_blocks():
    """091D: the destination and the size of each call of the helper 08D9, read from the cited instructions: [(destination, size)] and the number of calls before the test of DS:0EC4."""
    seq = [(a, t) for f, a, t in CITED if f == 'seg_1B55_01.asm']
    test = next(k for k, (a, t) in enumerate(seq) if t == 'cmp byte ptr [0xec4], 0')
    blocks = []
    for k, (a, t) in enumerate(seq):
        if t != 'call 0x8d9':
            continue
        op = seq[k - 5][1]
        if op.startswith('les di, ptr ['):
            dest = '[DS:' + op[len('les di, ptr [0x'):-1].upper() + ']'
        else:
            dest = 'DS:' + op[len('mov di, 0x'):].upper()
        blocks.append((dest, int(seq[k - 2][1][len('push '):], 0)))
    return blocks, sum(1 for a, t in seq[:test] if t == 'call 0x8d9')


BLOCKS, HEADER = listing_blocks()


def key_code(name, shift=False):
    """The code DS:DE88 gets for a key: the table of the key reader (T236: [DS:A33F + 0x56 * plane + scan code])."""
    return T236.KEYTAB[T236.PLANE * shift + SCANS[name]]


def code_of(name):
    return key_code(name) if name in SCANS else T236.code_of(name)


def command(code):
    """0006:1C8F ... 1CAA: what the menu loop does with the key code it got: 'quit' (1B55:0E40), 'save' (1B55:0DE2) or None (another command)."""
    if code == QUIT_KEY:
        return 'quit'
    if code == SAVE_KEY:
        return 'save'
    return None


def quit_events(sure, auto, save_it):
    """1B55:0E40: the events in order. `sure` answers the quit question, `auto` is the byte +0xF4 of the week-state record, `save_it` answers the save question."""
    events = [('ask', QUIT_TEXT)]
    if not sure:
        return events
    if not auto:
        events.append(('ask', SAVE_TEXT))
        if not save_it:
            return events + ['halt']
    return events + ['save', 'halt']


def retry(err, flag, again):
    """232A:1194(flag) with the error word err: (what it does, whether it asks): 'again', 'give up' or 'halt' (the program ends)."""
    if err == NO_ERROR:
        return 'give up', False
    asked = err != ABORT
    if asked and again:
        return 'again', True
    return ('halt' if flag else 'give up'), asked


def transfer(read, first_pass, fail_at=None):
    """1B55:091D(read): (the blocks moved in order, the result, the flag DS:0EC4 afterwards). A write stops at the first block that fails (08D9: the flag [bp - 2]); the first pass of a load keeps two blocks."""
    moved, ok = [], 1
    for k, block in enumerate(BLOCKS):
        if read or ok:
            moved.append(block)
            if not read and fail_at == k:
                ok = 0
        if read and first_pass and k + 1 == HEADER:
            return moved, 1, 0
    return moved, ok, first_pass


def message(read):
    """091D 0921 ... 0952: the text of the row: the name of the flag and five points."""
    return TEXTS[int(read)] + DOTS


def message_row(read):
    """232A:0555 over that text: the row and its attribute (the blinking one: the text holds '..')."""
    row = T239.row_text(message(read))
    return row, {attr for _, attr in T239.attributes(row)}


def file_step(existing, listed, de8a, opens, first_pass, fail_at=None):
    """1B55:0C3A(existing, listed): (the events, the value, the flag DS:0EC4 afterwards, the error word the routine sets itself or None)."""
    events = ['list'] if listed else []
    if de8a == 1:
        return events, 0, first_pass, ABORT
    events.append('open' if existing else 'create')
    if not opens:
        return events, 0, first_pass, None
    moved, ok, first_pass = transfer(existing, first_pass, fail_at)
    return events + [moved], ok, first_pass, None


def save_loop(tries):
    """1B55:0DE2: 0C3A(0, 0) until it gives a value or 1194(0) does not ask again. `tries` are the (value, error word, answer) of the attempts: (the attempts made, how it ended)."""
    for n, (value, err, again) in enumerate(tries, 1):
        if value:
            return n, 'saved'
        end = retry(err, 0, again)[0]
        if end != 'again':
            return n, end
    raise IndexError('no more attempts')


def load_passes():
    """1B55:0CF2 0D5C ... 0D8E: the two calls 0C3A(1, 1) and 0C3A(1, 0) of a load (the loader 0730 runs between them): the blocks each one reads."""
    ev1, v1, ec4, _ = file_step(True, True, 0, True, FIRST_PASS)
    ev2, v2, ec4, _ = file_step(True, False, 0, True, ec4)
    return ev1, ev2, (v1, v2, ec4)


# ---------------------------------------------------------------- the committed sessions

def all_sessions():
    """[(the session's folder, [(the step's path, the step)])] of every committed session with steps."""
    out = []
    for d in sorted((ROOT / 'runs').glob('T*/session-r*')):
        steps = []
        for f in sorted(d.glob('step-*.json')):
            steps.append((f.relative_to(ROOT).as_posix(), json.loads(f.read_text(errors='replace'))))
        if steps:
            out.append((d.relative_to(ROOT).as_posix(), steps))
    return out


def rows_of(st):
    return [r.rstrip() for r in st['text'].split('\n')]


def is_menu(lines):
    return len(lines) == SCREEN_ROWS and GAME_ON.search(lines[1]) is not None


def game_of(lines):
    return GAME_ON.search(lines[1]).group(1)


def money_of(lines):
    for line, below in zip(lines, lines[1:]):
        if 'MONEY' in line:
            m = re.match(r'├ ([\d,]+) ', below)
            return m and m.group(1)
    return None


def quit_screen(menu):
    """1B55:0E40 0E43 ... 0E48 over the menu: the 25th row is the question."""
    return menu[:ROW] + [T239.question_row(QUIT_TEXT).rstrip()]


def invariants(sessions_):
    """(the counts, the failures) of the committed sessions: F10 asks the question over the menu and n gives the menu back, F7 leaves the menu as it was, and the file F7 saves is the one the next load gives back."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        pending = None
        for i, (path, st) in enumerate(steps):
            lines = rows_of(st)
            if pending and st.get('restart') and 'file' not in pending:
                pending['file'] = pending['name'] + EXTENSION in st['restart']['saved_files']
                c['files saved by F7' if pending['file'] else 'F7 file missing'] += pending['file']
                if not pending['file']:
                    bad.append((path, 'F7 file missing', pending['name']))
            elif pending and 'file' in pending and is_menu(lines):
                if game_of(lines) == pending['name']:
                    if money_of(lines) == pending['money']:
                        c['reloads equal to the F7 game'] += 1
                    else:
                        bad.append((path, 'money', pending['money'], money_of(lines)))
                else:
                    c['reloads of another file'] += 1
                pending = None
            if st['keys'] not in (['F7'], ['F10']) or not i:
                continue
            before = rows_of(steps[i - 1][1])
            if st['keys'] == ['F7']:
                menu = is_menu(before)
                c['F7 on the menu' if menu else 'F7 elsewhere'] += 1
                if lines == before:
                    c['screens unchanged by F7' if menu else 'F7 elsewhere unchanged'] += 1
                else:
                    bad.append((path, 'F7 changed the screen'))
                if menu:
                    pending = {'name': game_of(before), 'money': money_of(before)}
                continue
            if not is_menu(before):
                bad.append((path, 'F10 off the menu'))
                continue
            c['F10 questions'] += 1
            if lines == quit_screen(before):
                c['questions drawn'] += 1
            else:
                bad.append((path, 'question drawn'))
            if i + 1 < len(steps):
                answer = T239.decide(steps[i + 1][1]['keys'])
                if answer == 0 and rows_of(steps[i + 1][1]) == before:
                    c['n gives the menu back'] += 1
                else:
                    bad.append((path, 'answer', steps[i + 1][1]['keys']))
    return {k: v for k, v in sorted(c.items()) if v}, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if BLOCKS != SAVE.BLOCKS or sum(s for _, s in BLOCKS) != SAVE.SIZE:
        errs.append('the blocks of 091D are not those of tools/data/save.py')
    if errs:
        raise SystemExit('T242 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T242 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} tables, {len(BLOCKS)} blocks of {SAVE.SIZE} bytes')
    counts, bad = invariants(all_sessions())
    if bad or not counts:
        raise SystemExit(f'T242 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T242 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T242 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T242', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
