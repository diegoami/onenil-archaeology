#!/usr/bin/env python3
"""T216: the PLAYER DETAILS panel's lower half (0AB9:8D6F rows 13 ... 24 with 8B0B, 8A62, 4C4A and 1998:0B9E): the instruction rows, the games, goals and average, the flags column and the rating (F213).

    python3 runs/T216/check.py --check       the listing, the tables, the strings and the decoded blocks (committed); the six players of T50 through the model from their decoded records (committed); the committed panels' own invariants; then (with .cache) the saves
    python3 runs/T216/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F213 cites are present, with the strings and bytes they print.
2. The tables (committed, static data dump): the instruction words DS:8608 ..., the keeper's words DS:0B70 and 0B90, the marking words DS:0B5A, the rating index table DS:938E, and the stored screens DS:6734 (the panel), DS:3EB0 (the divider), DS:1D38 and DS:6358 (the match's boxes).
3. The decoder (24BC:0000, run-length coded screen blocks, rows of 160 bytes): DS:6734 decodes to the template of T50's step 29 (rows 1 ... 24, 54 columns); DS:3EB0 is the one-row divider ├ ─ ... ┤ at row 16, column 37.
4. The six players (committed, panel-r0001.json: their decoded records and club bytes): the model writes rows 13 ... 24 over the decoded template; the result is the text of T50's six details panels, character for character.
5. The committed panels (150 distinct, T04 to T126): the panel's own cells agree with the rules everywhere (the average from the games and goals, the keeper's words and parentheses from the position, the ticks from the rating's "Can't play", the injured tick from the energy word) and only the cells the model writes differ from the template.
6. The saves (private, .cache; rule 14): the supplied save's records of the six players are the ones the record holds; the model on the committed panels against the ten saves, field by field.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T215 = _load(215)
T203 = _load(203)
T189, T193, T197 = T215.T189, T215.T193, T215.T197
DS = T189.DS
RECORD = HERE / 'panel-r0001.json'
T50 = ROOT / 'runs/T50/session-r0001'
CODE = ROOT / 'static/1-0-exe/code'
COLS = 54                      # the panel's width: the scout's list stands to its right
TABLE_SHAS = {
    (0x8608, 128): '058944fd1b9268cbdb7467a6cd11079f21681031823a46da4712f6e2017735df',
    (0xB70, 64): '4e97c20b73d4cf188735688940b47c75835d77f23a0ec01fc89a83e1d9299861',
    (0xB5A, 22): '16007de5a116805e96e927d473c7e7549500479e34eab84d09e68f72e69df789',
    (0x938E, 17): '233d96366e1703886f98465d9f12c51a27663fda6fd82740c28126d74326f52a',
    (0x93C2, 10): 'efdcba446ab680f14c0c1df82959dba8a45ae626016cdbd1701e54ec0bc24e23',
    (0x6734, 655): '1cd4533a58d7cd43ab30b182b0d231640b60fd9f6467bfdd2a490475c8a140e3',
    (0x3EB0, 11): '4d43546bc558bb8c2ebcf8738ad56535fbf555015ce8f0e339675fe699c3ffa7',
    (0x1D38, 38): 'b4fa6b1882e302d777805243650b0ed5a36d97b17057c9cf4031f7c37255065e',
    (0x6358, 23): 'aba0933e27bca89c2bd043a637c00a993b42d748d0d0e71318a03f32adf7814c',
}
TEXTS = [   # (file, address, the string of the pstr)
    ('seg_0AB9_14.asm', '8A02', 'Protect zone'),
    ('seg_0AB9_14.asm', '8A53', 'Protect zone'),
    ('seg_1B55_07.asm', '4C2D', "Can't play"),
    ('seg_1B55_07.asm', '4C38', 'too young to tell'),
]
BYTES = [   # (file, address, the db bytes)
    ('seg_0AB9_14.asm', '8B09', '01 50'),                      # "P"
    ('seg_0AB9_14.asm', '8A60', '01 50'),
    ('seg_0AB9_14.asm', '8D69', '01 28 01 29 01 FB'),          # "(", ")", the tick
    ('seg_1998_02.asm', '0B9A', '01 28 01 29'),                # "(", ")"
    ('seg_1B55_08.asm', '5632', '01 2E'),                      # "."
]

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_14.asm', '911A', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '911E', 'push ss'),
    ('seg_0AB9_14.asm', '911F', 'push di'),
    ('seg_0AB9_14.asm', '9120', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9123', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_14.asm', '9127', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9129', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '912B', 'push dx'),
    ('seg_0AB9_14.asm', '912C', 'push ax'),
    ('seg_0AB9_14.asm', '912D', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '9132', 'push 0x14'),
    ('seg_0AB9_14.asm', '9134', 'push 0x13'),
    ('seg_0AB9_14.asm', '9136', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9139', 'push ds'),
    ('seg_0AB9_14.asm', '913A', 'push di'),
    ('seg_0AB9_14.asm', '913B', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '9140', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '9144', 'push ss'),
    ('seg_0AB9_14.asm', '9145', 'push di'),
    ('seg_0AB9_14.asm', '9146', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9149', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_14.asm', '914C', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '914E', 'push dx'),
    ('seg_0AB9_14.asm', '914F', 'push ax'),
    ('seg_0AB9_14.asm', '9150', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '9155', 'push 0x15'),
    ('seg_0AB9_14.asm', '9157', 'push 0x13'),
    ('seg_0AB9_14.asm', '9159', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '915C', 'push ds'),
    ('seg_0AB9_14.asm', '915D', 'push di'),
    ('seg_0AB9_14.asm', '915E', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '9163', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '9166', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_14.asm', '916B', 'je 0x9170'),
    ('seg_0AB9_14.asm', '916D', 'jmp 0x91fa'),
    ('seg_0AB9_14.asm', '9170', 'lea di, [bp - 0x20c]'),
    ('seg_0AB9_14.asm', '9174', 'push ss'),
    ('seg_0AB9_14.asm', '9175', 'push di'),
    ('seg_0AB9_14.asm', '9176', 'mov di, 0x8d69'),
    ('seg_0AB9_14.asm', '9179', 'push cs'),
    ('seg_0AB9_14.asm', '917A', 'push di'),
    ('seg_0AB9_14.asm', '917B', 'call far 26C9:0B53'),
    ('seg_0AB9_14.asm', '9180', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '9184', 'push ss'),
    ('seg_0AB9_14.asm', '9185', 'push di'),
    ('seg_0AB9_14.asm', '9186', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9189', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0AB9_14.asm', '918D', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '918F', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '9191', 'push dx'),
    ('seg_0AB9_14.asm', '9192', 'push ax'),
    ('seg_0AB9_14.asm', '9193', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '9198', 'call far 26C9:0BD2'),
    ('seg_0AB9_14.asm', '919D', 'mov di, 0x8d6b'),
    ('seg_0AB9_14.asm', '91A0', 'push cs'),
    ('seg_0AB9_14.asm', '91A1', 'push di'),
    ('seg_0AB9_14.asm', '91A2', 'call far 26C9:0BD2'),
    ('seg_0AB9_14.asm', '91A7', 'push 0x14'),
    ('seg_0AB9_14.asm', '91A9', 'push 0x1b'),
    ('seg_0AB9_14.asm', '91AB', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '91AE', 'push ds'),
    ('seg_0AB9_14.asm', '91AF', 'push di'),
    ('seg_0AB9_14.asm', '91B0', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '91B5', 'lea di, [bp - 0x20c]'),
    ('seg_0AB9_14.asm', '91B9', 'push ss'),
    ('seg_0AB9_14.asm', '91BA', 'push di'),
    ('seg_0AB9_14.asm', '91BB', 'mov di, 0x8d69'),
    ('seg_0AB9_14.asm', '91BE', 'push cs'),
    ('seg_0AB9_14.asm', '91BF', 'push di'),
    ('seg_0AB9_14.asm', '91C0', 'call far 26C9:0B53'),
    ('seg_0AB9_14.asm', '91C5', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '91C9', 'push ss'),
    ('seg_0AB9_14.asm', '91CA', 'push di'),
    ('seg_0AB9_14.asm', '91CB', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '91CE', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '91D2', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '91D4', 'push dx'),
    ('seg_0AB9_14.asm', '91D5', 'push ax'),
    ('seg_0AB9_14.asm', '91D6', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '91DB', 'call far 26C9:0BD2'),
    ('seg_0AB9_14.asm', '91E0', 'mov di, 0x8d6b'),
    ('seg_0AB9_14.asm', '91E3', 'push cs'),
    ('seg_0AB9_14.asm', '91E4', 'push di'),
    ('seg_0AB9_14.asm', '91E5', 'call far 26C9:0BD2'),
    ('seg_0AB9_14.asm', '91EA', 'push 0x15'),
    ('seg_0AB9_14.asm', '91EC', 'push 0x1b'),
    ('seg_0AB9_14.asm', '91EE', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '91F1', 'push ds'),
    ('seg_0AB9_14.asm', '91F2', 'push di'),
    ('seg_0AB9_14.asm', '91F3', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '91F8', 'jmp 0x9244'),
    ('seg_0AB9_14.asm', '91FA', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '91FE', 'push ss'),
    ('seg_0AB9_14.asm', '91FF', 'push di'),
    ('seg_0AB9_14.asm', '9200', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9203', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0AB9_14.asm', '9207', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9209', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '920B', 'push dx'),
    ('seg_0AB9_14.asm', '920C', 'push ax'),
    ('seg_0AB9_14.asm', '920D', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '9212', 'push 0x14'),
    ('seg_0AB9_14.asm', '9214', 'push 0x1b'),
    ('seg_0AB9_14.asm', '9216', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9219', 'push ds'),
    ('seg_0AB9_14.asm', '921A', 'push di'),
    ('seg_0AB9_14.asm', '921B', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '9220', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '9224', 'push ss'),
    ('seg_0AB9_14.asm', '9225', 'push di'),
    ('seg_0AB9_14.asm', '9226', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9229', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '922D', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '922F', 'push dx'),
    ('seg_0AB9_14.asm', '9230', 'push ax'),
    ('seg_0AB9_14.asm', '9231', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '9236', 'push 0x15'),
    ('seg_0AB9_14.asm', '9238', 'push 0x1b'),
    ('seg_0AB9_14.asm', '923A', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '923D', 'push ds'),
    ('seg_0AB9_14.asm', '923E', 'push di'),
    ('seg_0AB9_14.asm', '923F', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '9244', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '9247', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '924B', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '924D', 'push ax'),
    ('seg_0AB9_14.asm', '924E', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9251', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0AB9_14.asm', '9255', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9257', 'push ax'),
    ('seg_0AB9_14.asm', '9258', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_14.asm', '925C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '925E', 'push ax'),
    ('seg_0AB9_14.asm', '925F', 'push 0x14'),
    ('seg_0AB9_14.asm', '9261', 'push 0x22'),
    ('seg_0AB9_14.asm', '9263', 'call far 1998:0B9E'),
    ('seg_0AB9_14.asm', '9268', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '926B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '926F', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9271', 'push ax'),
    ('seg_0AB9_14.asm', '9272', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9275', 'push word ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '9279', 'push word ptr es:[di]'),
    ('seg_0AB9_14.asm', '927C', 'push 0x15'),
    ('seg_0AB9_14.asm', '927E', 'push 0x22'),
    ('seg_0AB9_14.asm', '9280', 'call far 1998:0B9E'),
    ('seg_0AB9_14.asm', '9285', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9288', 'push 0x17'),
    ('seg_0AB9_14.asm', '928A', 'push 0xa'),
    ('seg_0AB9_14.asm', '928C', 'call far 1B55:4C4A'),
    ('seg_0AB9_14.asm', '9301', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9304', 'call 0x8b0b'),
    ('seg_0AB9_14.asm', '9389', 'mov word ptr [0xdd64], 0xe'),
    ('seg_0AB9_14.asm', '938F', 'push 4'),
    ('seg_0AB9_14.asm', '9391', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9394', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '9398', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '939A', 'push ax'),
    ('seg_0AB9_14.asm', '939B', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '93A0', 'or al, al'),
    ('seg_0AB9_14.asm', '93A2', 'je 0x93b7'),
    ('seg_0AB9_14.asm', '93A4', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '93A7', 'push cs'),
    ('seg_0AB9_14.asm', '93A8', 'push di'),
    ('seg_0AB9_14.asm', '93A9', 'push 0xe'),
    ('seg_0AB9_14.asm', '93AB', 'push 0x35'),
    ('seg_0AB9_14.asm', '93AD', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '93B0', 'push ds'),
    ('seg_0AB9_14.asm', '93B1', 'push di'),
    ('seg_0AB9_14.asm', '93B2', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '93B7', 'push 8'),
    ('seg_0AB9_14.asm', '93B9', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '93BC', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '93C0', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '93C2', 'push ax'),
    ('seg_0AB9_14.asm', '93C3', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '93C8', 'or al, al'),
    ('seg_0AB9_14.asm', '93CA', 'je 0x93df'),
    ('seg_0AB9_14.asm', '93CC', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '93CF', 'push cs'),
    ('seg_0AB9_14.asm', '93D0', 'push di'),
    ('seg_0AB9_14.asm', '93D1', 'push 0xf'),
    ('seg_0AB9_14.asm', '93D3', 'push 0x35'),
    ('seg_0AB9_14.asm', '93D5', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '93D8', 'push ds'),
    ('seg_0AB9_14.asm', '93D9', 'push di'),
    ('seg_0AB9_14.asm', '93DA', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '93DF', 'push 2'),
    ('seg_0AB9_14.asm', '93E1', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '93E4', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '93E8', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '93EA', 'push ax'),
    ('seg_0AB9_14.asm', '93EB', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '93F0', 'or al, al'),
    ('seg_0AB9_14.asm', '93F2', 'je 0x9407'),
    ('seg_0AB9_14.asm', '93F4', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '93F7', 'push cs'),
    ('seg_0AB9_14.asm', '93F8', 'push di'),
    ('seg_0AB9_14.asm', '93F9', 'push 0x10'),
    ('seg_0AB9_14.asm', '93FB', 'push 0x35'),
    ('seg_0AB9_14.asm', '93FD', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9400', 'push ds'),
    ('seg_0AB9_14.asm', '9401', 'push di'),
    ('seg_0AB9_14.asm', '9402', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '9407', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '940A', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_14.asm', '940F', 'jne 0x9424'),
    ('seg_0AB9_14.asm', '9411', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '9414', 'push cs'),
    ('seg_0AB9_14.asm', '9415', 'push di'),
    ('seg_0AB9_14.asm', '9416', 'push 0x11'),
    ('seg_0AB9_14.asm', '9418', 'push 0x35'),
    ('seg_0AB9_14.asm', '941A', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '941D', 'push ds'),
    ('seg_0AB9_14.asm', '941E', 'push di'),
    ('seg_0AB9_14.asm', '941F', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '9424', 'push 3'),
    ('seg_0AB9_14.asm', '9426', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9429', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '942D', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '942F', 'push ax'),
    ('seg_0AB9_14.asm', '9430', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '9435', 'or al, al'),
    ('seg_0AB9_14.asm', '9437', 'je 0x944c'),
    ('seg_0AB9_14.asm', '9439', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '943C', 'push cs'),
    ('seg_0AB9_14.asm', '943D', 'push di'),
    ('seg_0AB9_14.asm', '943E', 'push 0x13'),
    ('seg_0AB9_14.asm', '9440', 'push 0x35'),
    ('seg_0AB9_14.asm', '9442', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9445', 'push ds'),
    ('seg_0AB9_14.asm', '9446', 'push di'),
    ('seg_0AB9_14.asm', '9447', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '944C', 'push 5'),
    ('seg_0AB9_14.asm', '944E', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9451', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '9455', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9457', 'push ax'),
    ('seg_0AB9_14.asm', '9458', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '945D', 'or al, al'),
    ('seg_0AB9_14.asm', '945F', 'je 0x9474'),
    ('seg_0AB9_14.asm', '9461', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '9464', 'push cs'),
    ('seg_0AB9_14.asm', '9465', 'push di'),
    ('seg_0AB9_14.asm', '9466', 'push 0x14'),
    ('seg_0AB9_14.asm', '9468', 'push 0x35'),
    ('seg_0AB9_14.asm', '946A', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '946D', 'push ds'),
    ('seg_0AB9_14.asm', '946E', 'push di'),
    ('seg_0AB9_14.asm', '946F', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '9474', 'push 6'),
    ('seg_0AB9_14.asm', '9476', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9479', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '947D', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '947F', 'push ax'),
    ('seg_0AB9_14.asm', '9480', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '9485', 'or al, al'),
    ('seg_0AB9_14.asm', '9487', 'je 0x949c'),
    ('seg_0AB9_14.asm', '9489', 'mov di, 0x8d6d'),
    ('seg_0AB9_14.asm', '948C', 'push cs'),
    ('seg_0AB9_14.asm', '948D', 'push di'),
    ('seg_0AB9_14.asm', '948E', 'push 0x15'),
    ('seg_0AB9_14.asm', '9490', 'push 0x35'),
    ('seg_0AB9_14.asm', '9492', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9495', 'push ds'),
    ('seg_0AB9_14.asm', '9496', 'push di'),
    ('seg_0AB9_14.asm', '9497', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '949C', 'push 1'),
    ('seg_0AB9_14.asm', '949E', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '94A1', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '94A5', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '94A7', 'push ax'),
    ('seg_0AB9_14.asm', '94A8', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '94AD', 'or al, al'),
    ('seg_0AB9_14.asm', '94AF', 'jne 0x94c0'),
    ('seg_0AB9_14.asm', '94B1', 'mov di, 0x3eb0'),
    ('seg_0AB9_14.asm', '94B4', 'push ds'),
    ('seg_0AB9_14.asm', '94B5', 'push di'),
    ('seg_0AB9_14.asm', '94B6', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '94B9', 'push ds'),
    ('seg_0AB9_14.asm', '94BA', 'push di'),
    ('seg_0AB9_14.asm', '94BB', 'call far 232A:052F'),
    ('seg_0AB9_14.asm', '94C0', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_14.asm', '94C5', 'jne 0x94ca'),
    ('seg_0AB9_14.asm', '94C7', 'jmp 0x95af'),
    ('seg_0AB9_14.asm', '94CA', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '94CD', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '94D0', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '94D4', 'add di, ax'),
    ('seg_0AB9_14.asm', '94D6', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '94D9', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '94DB', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '94DF', 'mov al, 0'),
    ('seg_0AB9_14.asm', '94E1', 'jne 0x94e4'),
    ('seg_0AB9_14.asm', '94E3', 'inc ax'),
    ('seg_0AB9_14.asm', '94E4', 'cwde'),
    ('seg_0AB9_14.asm', '94E5', 'imul di, ax, 0xa'),
    ('seg_0AB9_14.asm', '94E8', 'mov ax, word ptr [di - 0x30a2]'),
    ('seg_0AB9_14.asm', '94EC', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '94EF', 'jne 0x9500'),
    ('seg_0AB9_14.asm', '94F1', 'mov di, 0x1d38'),
    ('seg_0AB9_14.asm', '94F4', 'push ds'),
    ('seg_0AB9_14.asm', '94F5', 'push di'),
    ('seg_0AB9_14.asm', '94F6', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '94F9', 'push ds'),
    ('seg_0AB9_14.asm', '94FA', 'push di'),
    ('seg_0AB9_14.asm', '94FB', 'call far 232A:052F'),
    ('seg_0AB9_14.asm', '9500', 'cmp byte ptr [0xd075], 0'),
    ('seg_0AB9_14.asm', '9505', 'je 0x950a'),
    ('seg_0AB9_14.asm', '9507', 'jmp 0x95af'),
    ('seg_0AB9_14.asm', '950A', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '950D', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9510', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '9513', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '9517', 'add di, ax'),
    ('seg_0AB9_14.asm', '9519', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '951C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '951E', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_14.asm', '9521', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '9525', 'add di, ax'),
    ('seg_0AB9_14.asm', '9527', 'add di, 0xffc2'),
    ('seg_0AB9_14.asm', '952B', 'push es'),
    ('seg_0AB9_14.asm', '952C', 'push di'),
    ('seg_0AB9_14.asm', '952D', 'call far 1B55:5C6E'),
    ('seg_0AB9_14.asm', '9532', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_14.asm', '9535', 'cmp word ptr [bp - 4], 0xc'),
    ('seg_0AB9_14.asm', '9539', 'jb 0x9557'),
    ('seg_0AB9_14.asm', '953B', 'push 3'),
    ('seg_0AB9_14.asm', '953D', 'imul ax, word ptr [bp + 4], 0xf'),
    ('seg_0AB9_14.asm', '9541', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_14.asm', '9545', 'add di, ax'),
    ('seg_0AB9_14.asm', '9547', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '954B', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '954D', 'push ax'),
    ('seg_0AB9_14.asm', '954E', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '9553', 'or al, al'),
    ('seg_0AB9_14.asm', '9555', 'je 0x95af'),
    ('seg_0AB9_14.asm', '9557', 'mov di, 0x6358'),
    ('seg_0AB9_14.asm', '955A', 'push ds'),
    ('seg_0AB9_14.asm', '955B', 'push di'),
    ('seg_0AB9_14.asm', '955C', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '955F', 'push ds'),
    ('seg_0AB9_14.asm', '9560', 'push di'),
    ('seg_0AB9_14.asm', '9561', 'call far 232A:052F'),
    ('seg_0AB9_14.asm', '9566', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '9569', 'shl ax, 1'),
    ('seg_0AB9_14.asm', '956B', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '956D', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9570', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '9573', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '9577', 'add di, ax'),
    ('seg_0AB9_14.asm', '9579', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '957C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '957E', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '9582', 'mov al, 0'),
    ('seg_0AB9_14.asm', '9584', 'jne 0x9587'),
    ('seg_0AB9_14.asm', '9586', 'inc ax'),
    ('seg_0AB9_14.asm', '9587', 'cwde'),
    ('seg_0AB9_14.asm', '9588', 'imul di, ax, 0x28'),
    ('seg_0AB9_14.asm', '958B', 'add di, dx'),
    ('seg_0AB9_14.asm', '958D', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_14.asm', '9591', 'sub ax, 0x37'),
    ('seg_0AB9_14.asm', '9594', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_14.asm', '9597', 'cmp word ptr [bp - 2], 0x1388'),
    ('seg_0AB9_14.asm', '959C', 'jle 0x95a3'),
    ('seg_0AB9_14.asm', '959E', 'sub word ptr [bp - 2], 0x2710'),
    ('seg_0AB9_14.asm', '95A3', 'push word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '95A6', 'push 0x17'),
    ('seg_0AB9_14.asm', '95A8', 'push 0x29'),
    ('seg_0AB9_14.asm', '95AA', 'call far 1B55:4D0C'),
    ('seg_0AB9_14.asm', '95AF', 'leave'),
    ('seg_0AB9_14.asm', '95B0', 'ret 2'),
    ('seg_0AB9_14.asm', '8973', 'enter 0xa, 0'),
    ('seg_0AB9_14.asm', '8977', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '897A', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '897D', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8981', 'add di, ax'),
    ('seg_0AB9_14.asm', '8983', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '8986', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8988', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_14.asm', '898B', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '898F', 'add di, ax'),
    ('seg_0AB9_14.asm', '8991', 'add di, 0xffc2'),
    ('seg_0AB9_14.asm', '8995', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_14.asm', '8998', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_14.asm', '899B', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '899D', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_14.asm', '89A0', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_14.asm', '89A5', 'jmp 0x89aa'),
    ('seg_0AB9_14.asm', '89A7', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '89AA', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '89AD', 'shl ax, 1'),
    ('seg_0AB9_14.asm', '89AF', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_14.asm', '89B2', 'add di, ax'),
    ('seg_0AB9_14.asm', '89B4', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_14.asm', '89B8', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '89BB', 'jne 0x89c3'),
    ('seg_0AB9_14.asm', '89BD', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '89C0', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_14.asm', '89C3', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_14.asm', '89C7', 'jne 0x89a7'),
    ('seg_0AB9_14.asm', '89C9', 'cmp word ptr [bp - 6], 0'),
    ('seg_0AB9_14.asm', '89CD', 'je 0x89f5'),
    ('seg_0AB9_14.asm', '89CF', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '89D2', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '89D5', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '89D9', 'add di, ax'),
    ('seg_0AB9_14.asm', '89DB', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '89DE', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '89E0', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '89E4', 'mov al, 0'),
    ('seg_0AB9_14.asm', '89E6', 'jne 0x89e9'),
    ('seg_0AB9_14.asm', '89E8', 'inc ax'),
    ('seg_0AB9_14.asm', '89E9', 'cwde'),
    ('seg_0AB9_14.asm', '89EA', 'mov di, ax'),
    ('seg_0AB9_14.asm', '89EC', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_14.asm', '89F0', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '89F2', 'add word ptr [bp - 6], ax'),
    ('seg_0AB9_14.asm', '89F5', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_14.asm', '89F8', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_14.asm', '89FB', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '89FE', 'leave'),
    ('seg_0AB9_14.asm', '89FF', 'ret 2'),
    ('seg_0AB9_14.asm', '8A0F', 'push bp'),
    ('seg_0AB9_14.asm', '8A10', 'mov bp, sp'),
    ('seg_0AB9_14.asm', '8A12', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_14.asm', '8A17', 'je 0x8a34'),
    ('seg_0AB9_14.asm', '8A19', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0AB9_14.asm', '8A1D', 'je 0x8a34'),
    ('seg_0AB9_14.asm', '8A1F', 'mov di, 0x8a02'),
    ('seg_0AB9_14.asm', '8A22', 'push cs'),
    ('seg_0AB9_14.asm', '8A23', 'push di'),
    ('seg_0AB9_14.asm', '8A24', 'push 0x12'),
    ('seg_0AB9_14.asm', '8A26', 'push 0x13'),
    ('seg_0AB9_14.asm', '8A28', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8A2B', 'push ds'),
    ('seg_0AB9_14.asm', '8A2C', 'push di'),
    ('seg_0AB9_14.asm', '8A2D', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8A32', 'jmp 0x8a4f'),
    ('seg_0AB9_14.asm', '8A34', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8A37', 'cwde'),
    ('seg_0AB9_14.asm', '8A38', 'imul di, ax, 0xb'),
    ('seg_0AB9_14.asm', '8A3B', 'add di, 0xb5a'),
    ('seg_0AB9_14.asm', '8A3F', 'push ds'),
    ('seg_0AB9_14.asm', '8A40', 'push di'),
    ('seg_0AB9_14.asm', '8A41', 'push 0x12'),
    ('seg_0AB9_14.asm', '8A43', 'push 0x13'),
    ('seg_0AB9_14.asm', '8A45', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8A48', 'push ds'),
    ('seg_0AB9_14.asm', '8A49', 'push di'),
    ('seg_0AB9_14.asm', '8A4A', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8A4F', 'leave'),
    ('seg_0AB9_14.asm', '8A50', 'ret 4'),
    ('seg_0AB9_14.asm', '8A62', 'enter 8, 0'),
    ('seg_0AB9_14.asm', '8A66', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8A69', 'imul ax, word ptr ss:[di + 4], 0xf'),
    ('seg_0AB9_14.asm', '8A6E', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_14.asm', '8A72', 'add di, ax'),
    ('seg_0AB9_14.asm', '8A74', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_14.asm', '8A77', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_14.asm', '8A7A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8A7D', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_0AB9_14.asm', '8A81', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8A84', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8A88', 'add di, ax'),
    ('seg_0AB9_14.asm', '8A8A', 'cmp byte ptr es:[di + 6], 2'),
    ('seg_0AB9_14.asm', '8A8F', 'jae 0x8a93'),
    ('seg_0AB9_14.asm', '8A91', 'jmp 0x8b05'),
    ('seg_0AB9_14.asm', '8A93', 'push 7'),
    ('seg_0AB9_14.asm', '8A95', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '8A98', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '8A9C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8A9E', 'push ax'),
    ('seg_0AB9_14.asm', '8A9F', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8AA4', 'or al, al'),
    ('seg_0AB9_14.asm', '8AA6', 'je 0x8ad0'),
    ('seg_0AB9_14.asm', '8AA8', 'mov di, 0x8a53'),
    ('seg_0AB9_14.asm', '8AAB', 'push cs'),
    ('seg_0AB9_14.asm', '8AAC', 'push di'),
    ('seg_0AB9_14.asm', '8AAD', 'push 0x12'),
    ('seg_0AB9_14.asm', '8AAF', 'push 0x13'),
    ('seg_0AB9_14.asm', '8AB1', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8AB4', 'push ds'),
    ('seg_0AB9_14.asm', '8AB5', 'push di'),
    ('seg_0AB9_14.asm', '8AB6', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8ABB', 'mov di, 0x8a60'),
    ('seg_0AB9_14.asm', '8ABE', 'push cs'),
    ('seg_0AB9_14.asm', '8ABF', 'push di'),
    ('seg_0AB9_14.asm', '8AC0', 'push 0x12'),
    ('seg_0AB9_14.asm', '8AC2', 'push 0x23'),
    ('seg_0AB9_14.asm', '8AC4', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8AC7', 'push ds'),
    ('seg_0AB9_14.asm', '8AC8', 'push di'),
    ('seg_0AB9_14.asm', '8AC9', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8ACE', 'jmp 0x8b05'),
    ('seg_0AB9_14.asm', '8AD0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8AD3', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_0AB9_14.asm', '8AD7', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8ADA', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8ADE', 'add di, ax'),
    ('seg_0AB9_14.asm', '8AE0', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '8AE3', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8AE5', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_14.asm', '8AE8', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '8AEC', 'add di, ax'),
    ('seg_0AB9_14.asm', '8AEE', 'add di, 0xffc2'),
    ('seg_0AB9_14.asm', '8AF2', 'push 8'),
    ('seg_0AB9_14.asm', '8AF4', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_14.asm', '8AF8', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8AFA', 'push ax'),
    ('seg_0AB9_14.asm', '8AFB', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8B00', 'push ax'),
    ('seg_0AB9_14.asm', '8B01', 'push bp'),
    ('seg_0AB9_14.asm', '8B02', 'call 0x8a0f'),
    ('seg_0AB9_14.asm', '8B05', 'leave'),
    ('seg_0AB9_14.asm', '8B06', 'ret 2'),
    ('seg_0AB9_14.asm', '8B0B', 'enter 0x20e, 0'),
    ('seg_0AB9_14.asm', '8B0F', 'imul ax, word ptr [bp + 4], 0xf'),
    ('seg_0AB9_14.asm', '8B13', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_14.asm', '8B17', 'add di, ax'),
    ('seg_0AB9_14.asm', '8B19', 'mov word ptr [bp - 0x10a], di'),
    ('seg_0AB9_14.asm', '8B1D', 'mov word ptr [bp - 0x108], es'),
    ('seg_0AB9_14.asm', '8B21', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8B24', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8B27', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8B2B', 'add di, ax'),
    ('seg_0AB9_14.asm', '8B2D', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_14.asm', '8B32', 'jne 0x8b69'),
    ('seg_0AB9_14.asm', '8B34', 'mov di, 0x8608'),
    ('seg_0AB9_14.asm', '8B37', 'push ds'),
    ('seg_0AB9_14.asm', '8B38', 'push di'),
    ('seg_0AB9_14.asm', '8B39', 'lea di, [bp - 0x106]'),
    ('seg_0AB9_14.asm', '8B3D', 'push ss'),
    ('seg_0AB9_14.asm', '8B3E', 'push di'),
    ('seg_0AB9_14.asm', '8B3F', 'push 0x100'),
    ('seg_0AB9_14.asm', '8B42', 'call far 24BC:01C2'),
    ('seg_0AB9_14.asm', '8B47', 'mov di, 0xb70'),
    ('seg_0AB9_14.asm', '8B4A', 'push ds'),
    ('seg_0AB9_14.asm', '8B4B', 'push di'),
    ('seg_0AB9_14.asm', '8B4C', 'mov di, 0x8608'),
    ('seg_0AB9_14.asm', '8B4F', 'push ds'),
    ('seg_0AB9_14.asm', '8B50', 'push di'),
    ('seg_0AB9_14.asm', '8B51', 'push 0x20'),
    ('seg_0AB9_14.asm', '8B53', 'call far 24BC:01C2'),
    ('seg_0AB9_14.asm', '8B58', 'mov di, 0xb90'),
    ('seg_0AB9_14.asm', '8B5B', 'push ds'),
    ('seg_0AB9_14.asm', '8B5C', 'push di'),
    ('seg_0AB9_14.asm', '8B5D', 'mov di, 0x8648'),
    ('seg_0AB9_14.asm', '8B60', 'push ds'),
    ('seg_0AB9_14.asm', '8B61', 'push di'),
    ('seg_0AB9_14.asm', '8B62', 'push 0x20'),
    ('seg_0AB9_14.asm', '8B64', 'call far 24BC:01C2'),
    ('seg_0AB9_14.asm', '8B69', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_14.asm', '8B6E', 'jmp 0x8b73'),
    ('seg_0AB9_14.asm', '8B70', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8B73', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8B76', 'add ax, 4'),
    ('seg_0AB9_14.asm', '8B79', 'push ax'),
    ('seg_0AB9_14.asm', '8B7A', 'les di, ptr [bp - 0x10a]'),
    ('seg_0AB9_14.asm', '8B7E', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_14.asm', '8B82', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8B84', 'push ax'),
    ('seg_0AB9_14.asm', '8B85', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8B8A', 'or al, al'),
    ('seg_0AB9_14.asm', '8B8C', 'je 0x8be0'),
    ('seg_0AB9_14.asm', '8B8E', 'push word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8B91', 'les di, ptr [bp - 0x10a]'),
    ('seg_0AB9_14.asm', '8B95', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_14.asm', '8B99', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8B9B', 'push ax'),
    ('seg_0AB9_14.asm', '8B9C', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8BA1', 'cwde'),
    ('seg_0AB9_14.asm', '8BA2', 'shl ax, 4'),
    ('seg_0AB9_14.asm', '8BA5', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8BA8', 'shl di, 5'),
    ('seg_0AB9_14.asm', '8BAB', 'add di, ax'),
    ('seg_0AB9_14.asm', '8BAD', 'add di, 0x85e8'),
    ('seg_0AB9_14.asm', '8BB1', 'push ds'),
    ('seg_0AB9_14.asm', '8BB2', 'push di'),
    ('seg_0AB9_14.asm', '8BB3', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8BB6', 'add ax, 0xd'),
    ('seg_0AB9_14.asm', '8BB9', 'push ax'),
    ('seg_0AB9_14.asm', '8BBA', 'push 0x13'),
    ('seg_0AB9_14.asm', '8BBC', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8BBF', 'push ds'),
    ('seg_0AB9_14.asm', '8BC0', 'push di'),
    ('seg_0AB9_14.asm', '8BC1', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8BC6', 'mov di, 0x8b09'),
    ('seg_0AB9_14.asm', '8BC9', 'push cs'),
    ('seg_0AB9_14.asm', '8BCA', 'push di'),
    ('seg_0AB9_14.asm', '8BCB', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8BCE', 'add ax, 0xd'),
    ('seg_0AB9_14.asm', '8BD1', 'push ax'),
    ('seg_0AB9_14.asm', '8BD2', 'push 0x23'),
    ('seg_0AB9_14.asm', '8BD4', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8BD7', 'push ds'),
    ('seg_0AB9_14.asm', '8BD8', 'push di'),
    ('seg_0AB9_14.asm', '8BD9', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8BDE', 'jmp 0x8c32'),
    ('seg_0AB9_14.asm', '8BE0', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8BE3', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8BE6', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8BEA', 'add di, ax'),
    ('seg_0AB9_14.asm', '8BEC', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '8BEF', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8BF1', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_14.asm', '8BF4', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '8BF8', 'add di, ax'),
    ('seg_0AB9_14.asm', '8BFA', 'add di, 0xffc2'),
    ('seg_0AB9_14.asm', '8BFE', 'push word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8C01', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_14.asm', '8C05', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8C07', 'push ax'),
    ('seg_0AB9_14.asm', '8C08', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8C0D', 'cwde'),
    ('seg_0AB9_14.asm', '8C0E', 'shl ax, 4'),
    ('seg_0AB9_14.asm', '8C11', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8C14', 'shl di, 5'),
    ('seg_0AB9_14.asm', '8C17', 'add di, ax'),
    ('seg_0AB9_14.asm', '8C19', 'add di, 0x85e8'),
    ('seg_0AB9_14.asm', '8C1D', 'push ds'),
    ('seg_0AB9_14.asm', '8C1E', 'push di'),
    ('seg_0AB9_14.asm', '8C1F', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8C22', 'add ax, 0xd'),
    ('seg_0AB9_14.asm', '8C25', 'push ax'),
    ('seg_0AB9_14.asm', '8C26', 'push 0x13'),
    ('seg_0AB9_14.asm', '8C28', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8C2B', 'push ds'),
    ('seg_0AB9_14.asm', '8C2C', 'push di'),
    ('seg_0AB9_14.asm', '8C2D', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8C32', 'cmp word ptr [bp - 2], 4'),
    ('seg_0AB9_14.asm', '8C36', 'je 0x8c3b'),
    ('seg_0AB9_14.asm', '8C38', 'jmp 0x8b70'),
    ('seg_0AB9_14.asm', '8C3B', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '8C3D', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_14.asm', '8C40', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_14.asm', '8C45', 'jne 0x8c4e'),
    ('seg_0AB9_14.asm', '8C47', 'push bp'),
    ('seg_0AB9_14.asm', '8C48', 'call 0x8a62'),
    ('seg_0AB9_14.asm', '8C4B', 'jmp 0x8d2a'),
    ('seg_0AB9_14.asm', '8C4E', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8C51', 'call 0x8973'),
    ('seg_0AB9_14.asm', '8C54', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_14.asm', '8C57', 'cmp word ptr [bp - 6], 0'),
    ('seg_0AB9_14.asm', '8C5B', 'je 0x8c68'),
    ('seg_0AB9_14.asm', '8C5D', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_14.asm', '8C61', 'cmp word ptr [di - 0x32fd], 0'),
    ('seg_0AB9_14.asm', '8C66', 'jne 0x8c6f'),
    ('seg_0AB9_14.asm', '8C68', 'push bp'),
    ('seg_0AB9_14.asm', '8C69', 'call 0x8a62'),
    ('seg_0AB9_14.asm', '8C6C', 'jmp 0x8d2a'),
    ('seg_0AB9_14.asm', '8C6F', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_14.asm', '8C73', 'add di, 0xccef'),
    ('seg_0AB9_14.asm', '8C77', 'push ds'),
    ('seg_0AB9_14.asm', '8C78', 'pop es'),
    ('seg_0AB9_14.asm', '8C79', 'mov word ptr [bp - 0x10e], di'),
    ('seg_0AB9_14.asm', '8C7D', 'mov word ptr [bp - 0x10c], es'),
    ('seg_0AB9_14.asm', '8C81', 'mov ax, word ptr [0xdd64]'),
    ('seg_0AB9_14.asm', '8C84', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_14.asm', '8C87', 'push word ptr es:[di + 0x14]'),
    ('seg_0AB9_14.asm', '8C8B', 'mov ax, word ptr es:[di + 0x14]'),
    ('seg_0AB9_14.asm', '8C8F', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8C92', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8C96', 'add di, ax'),
    ('seg_0AB9_14.asm', '8C98', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '8C9C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8C9E', 'push ax'),
    ('seg_0AB9_14.asm', '8C9F', 'call far 1B55:724A'),
    ('seg_0AB9_14.asm', '8CA4', 'push ax'),
    ('seg_0AB9_14.asm', '8CA5', 'lea di, [bp - 0x20e]'),
    ('seg_0AB9_14.asm', '8CA9', 'push ss'),
    ('seg_0AB9_14.asm', '8CAA', 'push di'),
    ('seg_0AB9_14.asm', '8CAB', 'les di, ptr [bp - 0x10e]'),
    ('seg_0AB9_14.asm', '8CAF', 'push word ptr es:[di + 0x14]'),
    ('seg_0AB9_14.asm', '8CB3', 'call far 1B55:44DC'),
    ('seg_0AB9_14.asm', '8CB8', 'push 0x12'),
    ('seg_0AB9_14.asm', '8CBA', 'push 0x13'),
    ('seg_0AB9_14.asm', '8CBC', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8CBF', 'push ds'),
    ('seg_0AB9_14.asm', '8CC0', 'push di'),
    ('seg_0AB9_14.asm', '8CC1', 'call far 232A:041B'),
    ('seg_0AB9_14.asm', '8CC6', 'lea di, [bp - 0x20e]'),
    ('seg_0AB9_14.asm', '8CCA', 'push ss'),
    ('seg_0AB9_14.asm', '8CCB', 'push di'),
    ('seg_0AB9_14.asm', '8CCC', 'les di, ptr [bp - 0x10e]'),
    ('seg_0AB9_14.asm', '8CD0', 'mov ax, word ptr es:[di + 0x14]'),
    ('seg_0AB9_14.asm', '8CD4', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8CD7', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8CDB', 'add di, ax'),
    ('seg_0AB9_14.asm', '8CDD', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '8CE1', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8CE3', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8CE5', 'mov al, byte ptr [di - 0x78ea]'),
    ('seg_0AB9_14.asm', '8CE9', 'push ax'),
    ('seg_0AB9_14.asm', '8CEA', 'call far 26C9:0C6F'),
    ('seg_0AB9_14.asm', '8CEF', 'push 0x12'),
    ('seg_0AB9_14.asm', '8CF1', 'push 0x21'),
    ('seg_0AB9_14.asm', '8CF3', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8CF6', 'push ds'),
    ('seg_0AB9_14.asm', '8CF7', 'push di'),
    ('seg_0AB9_14.asm', '8CF8', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8CFD', 'push 7'),
    ('seg_0AB9_14.asm', '8CFF', 'les di, ptr [bp - 0x10a]'),
    ('seg_0AB9_14.asm', '8D03', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_14.asm', '8D07', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8D09', 'push ax'),
    ('seg_0AB9_14.asm', '8D0A', 'call far 24BC:0259'),
    ('seg_0AB9_14.asm', '8D0F', 'or al, al'),
    ('seg_0AB9_14.asm', '8D11', 'je 0x8d2a'),
    ('seg_0AB9_14.asm', '8D13', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '8D16', 'push ax'),
    ('seg_0AB9_14.asm', '8D17', 'mov di, 0x8b09'),
    ('seg_0AB9_14.asm', '8D1A', 'push cs'),
    ('seg_0AB9_14.asm', '8D1B', 'push di'),
    ('seg_0AB9_14.asm', '8D1C', 'push 0x12'),
    ('seg_0AB9_14.asm', '8D1E', 'push 0x23'),
    ('seg_0AB9_14.asm', '8D20', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8D23', 'push ds'),
    ('seg_0AB9_14.asm', '8D24', 'push di'),
    ('seg_0AB9_14.asm', '8D25', 'call far 232A:041B'),
    ('seg_0AB9_14.asm', '8D2A', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8D2D', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8D30', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8D34', 'add di, ax'),
    ('seg_0AB9_14.asm', '8D36', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_14.asm', '8D3B', 'jne 0x8d50'),
    ('seg_0AB9_14.asm', '8D3D', 'lea di, [bp - 0x106]'),
    ('seg_0AB9_14.asm', '8D41', 'push ss'),
    ('seg_0AB9_14.asm', '8D42', 'push di'),
    ('seg_0AB9_14.asm', '8D43', 'mov di, 0x8608'),
    ('seg_0AB9_14.asm', '8D46', 'push ds'),
    ('seg_0AB9_14.asm', '8D47', 'push di'),
    ('seg_0AB9_14.asm', '8D48', 'push 0x100'),
    ('seg_0AB9_14.asm', '8D4B', 'call far 24BC:01C2'),
    ('seg_0AB9_14.asm', '8D50', 'leave'),
    ('seg_0AB9_14.asm', '8D51', 'ret 2'),
    ('seg_1B55_08.asm', '4C4A', 'enter 2, 0'),
    ('seg_1B55_08.asm', '4C4E', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C51', 'push 1'),
    ('seg_1B55_08.asm', '4C53', 'push cs'),
    ('seg_1B55_08.asm', '4C54', 'call 0x4b4a'),
    ('seg_1B55_08.asm', '4C57', 'shr ax, 4'),
    ('seg_1B55_08.asm', '4C5A', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '4C5D', 'cmp word ptr [bp - 2], 0x10'),
    ('seg_1B55_08.asm', '4C61', 'jbe 0x4c68'),
    ('seg_1B55_08.asm', '4C63', 'mov word ptr [bp - 2], 0x10'),
    ('seg_1B55_08.asm', '4C68', 'cmp word ptr [bp - 2], 0'),
    ('seg_1B55_08.asm', '4C6C', 'jne 0x4c92'),
    ('seg_1B55_08.asm', '4C6E', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C71', 'push cs'),
    ('seg_1B55_08.asm', '4C72', 'call 0x4f89'),
    ('seg_1B55_08.asm', '4C75', 'or al, al'),
    ('seg_1B55_08.asm', '4C77', 'je 0x4c92'),
    ('seg_1B55_08.asm', '4C79', 'mov di, 0x4c2d'),
    ('seg_1B55_08.asm', '4C7C', 'push cs'),
    ('seg_1B55_08.asm', '4C7D', 'push di'),
    ('seg_1B55_08.asm', '4C7E', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4C81', 'push ax'),
    ('seg_1B55_08.asm', '4C82', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4C85', 'push ax'),
    ('seg_1B55_08.asm', '4C86', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4C89', 'push ds'),
    ('seg_1B55_08.asm', '4C8A', 'push di'),
    ('seg_1B55_08.asm', '4C8B', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4C90', 'jmp 0x4d08'),
    ('seg_1B55_08.asm', '4C92', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C95', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4C98', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4C9C', 'add di, ax'),
    ('seg_1B55_08.asm', '4C9E', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_08.asm', '4CA3', 'jae 0x4cbe'),
    ('seg_1B55_08.asm', '4CA5', 'mov di, 0x4c38'),
    ('seg_1B55_08.asm', '4CA8', 'push cs'),
    ('seg_1B55_08.asm', '4CA9', 'push di'),
    ('seg_1B55_08.asm', '4CAA', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4CAD', 'push ax'),
    ('seg_1B55_08.asm', '4CAE', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CB1', 'push ax'),
    ('seg_1B55_08.asm', '4CB2', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4CB5', 'push ds'),
    ('seg_1B55_08.asm', '4CB6', 'push di'),
    ('seg_1B55_08.asm', '4CB7', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4CBC', 'jmp 0x4d08'),
    ('seg_1B55_08.asm', '4CBE', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4CC1', 'mov al, byte ptr [di - 0x6c72]'),
    ('seg_1B55_08.asm', '4CC5', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4CC7', 'mov di, ax'),
    ('seg_1B55_08.asm', '4CC9', 'shl di, 4'),
    ('seg_1B55_08.asm', '4CCC', 'add di, 0x8a0c'),
    ('seg_1B55_08.asm', '4CD0', 'push ds'),
    ('seg_1B55_08.asm', '4CD1', 'push di'),
    ('seg_1B55_08.asm', '4CD2', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4CD5', 'push ax'),
    ('seg_1B55_08.asm', '4CD6', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CD9', 'push ax'),
    ('seg_1B55_08.asm', '4CDA', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4CDD', 'push ds'),
    ('seg_1B55_08.asm', '4CDE', 'push di'),
    ('seg_1B55_08.asm', '4CDF', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4CE4', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CE7', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4CE9', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4CEB', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_1B55_08.asm', '4CF0', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_08.asm', '4CF4', 'add di, ax'),
    ('seg_1B55_08.asm', '4CF6', 'add di, dx'),
    ('seg_1B55_08.asm', '4CF8', 'add di, 0xff5e'),
    ('seg_1B55_08.asm', '4CFC', 'push es'),
    ('seg_1B55_08.asm', '4CFD', 'push di'),
    ('seg_1B55_08.asm', '4CFE', 'push 0x70'),
    ('seg_1B55_08.asm', '4D00', 'push word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4D03', 'call far 24BC:034B'),
    ('seg_1B55_08.asm', '4D08', 'leave'),
    ('seg_1B55_08.asm', '4D09', 'retf 6'),
    ('seg_1B55_08.asm', '4D0C', 'enter 2, 0'),
    ('seg_1B55_08.asm', '4D10', 'cmp word ptr [bp + 0xa], -0x32'),
    ('seg_1B55_08.asm', '4D14', 'jge 0x4d1d'),
    ('seg_1B55_08.asm', '4D16', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_08.asm', '4D1B', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D1D', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_1B55_08.asm', '4D21', 'jge 0x4d2a'),
    ('seg_1B55_08.asm', '4D23', 'mov word ptr [bp - 2], 2'),
    ('seg_1B55_08.asm', '4D28', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D2A', 'cmp word ptr [bp + 0xa], 0x14'),
    ('seg_1B55_08.asm', '4D2E', 'jge 0x4d37'),
    ('seg_1B55_08.asm', '4D30', 'mov word ptr [bp - 2], 3'),
    ('seg_1B55_08.asm', '4D35', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D37', 'cmp word ptr [bp + 0xa], 0x28'),
    ('seg_1B55_08.asm', '4D3B', 'jge 0x4d44'),
    ('seg_1B55_08.asm', '4D3D', 'mov word ptr [bp - 2], 4'),
    ('seg_1B55_08.asm', '4D42', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D44', 'cmp word ptr [bp + 0xa], 0x50'),
    ('seg_1B55_08.asm', '4D48', 'jge 0x4d51'),
    ('seg_1B55_08.asm', '4D4A', 'mov word ptr [bp - 2], 5'),
    ('seg_1B55_08.asm', '4D4F', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D51', 'cmp word ptr [bp + 0xa], 0x96'),
    ('seg_1B55_08.asm', '4D56', 'jge 0x4d5f'),
    ('seg_1B55_08.asm', '4D58', 'mov word ptr [bp - 2], 6'),
    ('seg_1B55_08.asm', '4D5D', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D5F', 'cmp word ptr [bp + 0xa], 0x12c'),
    ('seg_1B55_08.asm', '4D64', 'jge 0x4d6d'),
    ('seg_1B55_08.asm', '4D66', 'mov word ptr [bp - 2], 7'),
    ('seg_1B55_08.asm', '4D6B', 'jmp 0x4d72'),
    ('seg_1B55_08.asm', '4D6D', 'mov word ptr [bp - 2], 8'),
    ('seg_1B55_08.asm', '4D72', 'push 6'),
    ('seg_1B55_08.asm', '4D74', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4D77', 'mov al, byte ptr [di + 0x1287]'),
    ('seg_1B55_08.asm', '4D7B', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4D7D', 'mov di, ax'),
    ('seg_1B55_08.asm', '4D7F', 'shl di, 4'),
    ('seg_1B55_08.asm', '4D82', 'add di, 0x8a0c'),
    ('seg_1B55_08.asm', '4D86', 'push ds'),
    ('seg_1B55_08.asm', '4D87', 'push di'),
    ('seg_1B55_08.asm', '4D88', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4D8B', 'push ax'),
    ('seg_1B55_08.asm', '4D8C', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4D8F', 'push ax'),
    ('seg_1B55_08.asm', '4D90', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4D93', 'push ds'),
    ('seg_1B55_08.asm', '4D94', 'push di'),
    ('seg_1B55_08.asm', '4D95', 'call far 232A:041B'),
    ('seg_1B55_08.asm', '4D9A', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4D9D', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4D9F', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4DA1', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_1B55_08.asm', '4DA6', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_08.asm', '4DAA', 'add di, ax'),
    ('seg_1B55_08.asm', '4DAC', 'add di, dx'),
    ('seg_1B55_08.asm', '4DAE', 'add di, 0xff5e'),
    ('seg_1B55_08.asm', '4DB2', 'push es'),
    ('seg_1B55_08.asm', '4DB3', 'push di'),
    ('seg_1B55_08.asm', '4DB4', 'push 0x70'),
    ('seg_1B55_08.asm', '4DB6', 'push word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4DB9', 'call far 24BC:034B'),
    ('seg_1B55_08.asm', '4DBE', 'leave'),
    ('seg_1B55_08.asm', '4DBF', 'retf 6'),
    ('seg_1B55_08.asm', '4F89', 'enter 6, 0'),
    ('seg_1B55_08.asm', '4F8D', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_08.asm', '4F91', 'les di, ptr [0xd7be]'),
    ('seg_1B55_08.asm', '4F95', 'add di, ax'),
    ('seg_1B55_08.asm', '4F97', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_08.asm', '4F9A', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_08.asm', '4F9D', 'cmp word ptr [bp + 6], 0'),
    ('seg_1B55_08.asm', '4FA1', 'je 0x4fff'),
    ('seg_1B55_08.asm', '4FA3', 'cmp byte ptr es:[di + 8], 1'),
    ('seg_1B55_08.asm', '4FA8', 'jl 0x4fff'),
    ('seg_1B55_08.asm', '4FAA', 'push 8'),
    ('seg_1B55_08.asm', '4FAC', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1B55_08.asm', '4FB0', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4FB2', 'push ax'),
    ('seg_1B55_08.asm', '4FB3', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FB8', 'or al, al'),
    ('seg_1B55_08.asm', '4FBA', 'jne 0x4fff'),
    ('seg_1B55_08.asm', '4FBC', 'push 6'),
    ('seg_1B55_08.asm', '4FBE', 'les di, ptr [bp - 6]'),
    ('seg_1B55_08.asm', '4FC1', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1B55_08.asm', '4FC5', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4FC7', 'push ax'),
    ('seg_1B55_08.asm', '4FC8', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FCD', 'or al, al'),
    ('seg_1B55_08.asm', '4FCF', 'jne 0x4fff'),
    ('seg_1B55_08.asm', '4FD1', 'push 2'),
    ('seg_1B55_08.asm', '4FD3', 'les di, ptr [bp - 6]'),
    ('seg_1B55_08.asm', '4FD6', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1B55_08.asm', '4FDA', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4FDC', 'push ax'),
    ('seg_1B55_08.asm', '4FDD', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FE2', 'or al, al'),
    ('seg_1B55_08.asm', '4FE4', 'jne 0x4fff'),
    ('seg_1B55_08.asm', '4FE6', 'push 3'),
    ('seg_1B55_08.asm', '4FE8', 'les di, ptr [bp - 6]'),
    ('seg_1B55_08.asm', '4FEB', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1B55_08.asm', '4FEF', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4FF1', 'push ax'),
    ('seg_1B55_08.asm', '4FF2', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FF7', 'or al, al'),
    ('seg_1B55_08.asm', '4FF9', 'jne 0x4fff'),
    ('seg_1B55_08.asm', '4FFB', 'mov al, 0'),
    ('seg_1B55_08.asm', '4FFD', 'jmp 0x5001'),
    ('seg_1B55_08.asm', '4FFF', 'mov al, 1'),
    ('seg_1B55_08.asm', '5001', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '5004', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_08.asm', '5007', 'leave'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
    ('seg_1B55_08.asm', '5634', 'enter 0x110, 0'),
    ('seg_1B55_08.asm', '5638', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '563B', 'or ax, word ptr [bp + 0xc]'),
    ('seg_1B55_08.asm', '563E', 'jne 0x564a'),
    ('seg_1B55_08.asm', '5640', 'xor ax, ax'),
    ('seg_1B55_08.asm', '5642', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '5645', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '5648', 'jmp 0x5678'),
    ('seg_1B55_08.asm', '564A', 'push word ptr [bp + 8]'),
    ('seg_1B55_08.asm', '564D', 'push word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '5650', 'push 0'),
    ('seg_1B55_08.asm', '5652', 'push 1'),
    ('seg_1B55_08.asm', '5654', 'call far 24BC:04C0'),
    ('seg_1B55_08.asm', '5659', 'push dx'),
    ('seg_1B55_08.asm', '565A', 'push ax'),
    ('seg_1B55_08.asm', '565B', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '565E', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_1B55_08.asm', '5661', 'mov cx, 0x64'),
    ('seg_1B55_08.asm', '5664', 'xor bx, bx'),
    ('seg_1B55_08.asm', '5666', 'call far 26C9:0A2A'),
    ('seg_1B55_08.asm', '566B', 'pop cx'),
    ('seg_1B55_08.asm', '566C', 'pop bx'),
    ('seg_1B55_08.asm', '566D', 'call far 26C9:0A67'),
    ('seg_1B55_08.asm', '5672', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '5675', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_08.asm', '5678', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '567B', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '567E', 'mov cx, 0x64'),
    ('seg_1B55_08.asm', '5681', 'xor bx, bx'),
    ('seg_1B55_08.asm', '5683', 'call far 26C9:0A67'),
    ('seg_1B55_08.asm', '5688', 'mov ax, cx'),
    ('seg_1B55_08.asm', '568A', 'mov dx, bx'),
    ('seg_1B55_08.asm', '568C', 'push dx'),
    ('seg_1B55_08.asm', '568D', 'push ax'),
    ('seg_1B55_08.asm', '568E', 'push 2'),
    ('seg_1B55_08.asm', '5690', 'lea di, [bp - 0x10]'),
    ('seg_1B55_08.asm', '5693', 'push ss'),
    ('seg_1B55_08.asm', '5694', 'push di'),
    ('seg_1B55_08.asm', '5695', 'push 0xa'),
    ('seg_1B55_08.asm', '5697', 'call far 26C9:190A'),
    ('seg_1B55_08.asm', '569C', 'cmp byte ptr [bp - 0xf], 0x20'),
    ('seg_1B55_08.asm', '56A0', 'jne 0x56a6'),
    ('seg_1B55_08.asm', '56A2', 'mov byte ptr [bp - 0xf], 0x30'),
    ('seg_1B55_08.asm', '56A6', 'lea di, [bp - 0x110]'),
    ('seg_1B55_08.asm', '56AA', 'push ss'),
    ('seg_1B55_08.asm', '56AB', 'push di'),
    ('seg_1B55_08.asm', '56AC', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '56AF', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '56B2', 'mov cx, 0x64'),
    ('seg_1B55_08.asm', '56B5', 'xor bx, bx'),
    ('seg_1B55_08.asm', '56B7', 'call far 26C9:0A67'),
    ('seg_1B55_08.asm', '56BC', 'push dx'),
    ('seg_1B55_08.asm', '56BD', 'push ax'),
    ('seg_1B55_08.asm', '56BE', 'call far 232A:07C9'),
    ('seg_1B55_08.asm', '56C3', 'mov di, 0x5632'),
    ('seg_1B55_08.asm', '56C6', 'push cs'),
    ('seg_1B55_08.asm', '56C7', 'push di'),
    ('seg_1B55_08.asm', '56C8', 'call far 26C9:0BD2'),
    ('seg_1B55_08.asm', '56CD', 'lea di, [bp - 0x10]'),
    ('seg_1B55_08.asm', '56D0', 'push ss'),
    ('seg_1B55_08.asm', '56D1', 'push di'),
    ('seg_1B55_08.asm', '56D2', 'call far 26C9:0BD2'),
    ('seg_1B55_08.asm', '56D7', 'les di, ptr [bp + 0xe]'),
    ('seg_1B55_08.asm', '56DA', 'push es'),
    ('seg_1B55_08.asm', '56DB', 'push di'),
    ('seg_1B55_08.asm', '56DC', 'push 0xa'),
    ('seg_1B55_08.asm', '56DE', 'call far 26C9:0B6D'),
    ('seg_1B55_08.asm', '56E3', 'leave'),
    ('seg_1B55_08.asm', '56E4', 'retf 8'),
    ('seg_1998_02.asm', '0B9E', 'enter 0x200, 0'),
    ('seg_1998_02.asm', '0BA2', 'cmp word ptr [bp + 0xe], 0'),
    ('seg_1998_02.asm', '0BA6', 'jne 0xbf4'),
    ('seg_1998_02.asm', '0BA8', 'lea di, [bp - 0x200]'),
    ('seg_1998_02.asm', '0BAC', 'push ss'),
    ('seg_1998_02.asm', '0BAD', 'push di'),
    ('seg_1998_02.asm', '0BAE', 'mov di, 0xb9a'),
    ('seg_1998_02.asm', '0BB1', 'push cs'),
    ('seg_1998_02.asm', '0BB2', 'push di'),
    ('seg_1998_02.asm', '0BB3', 'call far 26C9:0B53'),
    ('seg_1998_02.asm', '0BB8', 'lea di, [bp - 0x100]'),
    ('seg_1998_02.asm', '0BBC', 'push ss'),
    ('seg_1998_02.asm', '0BBD', 'push di'),
    ('seg_1998_02.asm', '0BBE', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1998_02.asm', '0BC1', 'xor dx, dx'),
    ('seg_1998_02.asm', '0BC3', 'push dx'),
    ('seg_1998_02.asm', '0BC4', 'push ax'),
    ('seg_1998_02.asm', '0BC5', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '0BC8', 'xor dx, dx'),
    ('seg_1998_02.asm', '0BCA', 'push dx'),
    ('seg_1998_02.asm', '0BCB', 'push ax'),
    ('seg_1998_02.asm', '0BCC', 'call far 1B55:5634'),
    ('seg_1998_02.asm', '0BD1', 'call far 26C9:0BD2'),
    ('seg_1998_02.asm', '0BD6', 'mov di, 0xb9c'),
    ('seg_1998_02.asm', '0BD9', 'push cs'),
    ('seg_1998_02.asm', '0BDA', 'push di'),
    ('seg_1998_02.asm', '0BDB', 'call far 26C9:0BD2'),
    ('seg_1998_02.asm', '0BE0', 'mov al, byte ptr [bp + 8]'),
    ('seg_1998_02.asm', '0BE3', 'push ax'),
    ('seg_1998_02.asm', '0BE4', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_02.asm', '0BE7', 'push ax'),
    ('seg_1998_02.asm', '0BE8', 'mov di, 0xdd5c'),
    ('seg_1998_02.asm', '0BEB', 'push ds'),
    ('seg_1998_02.asm', '0BEC', 'push di'),
    ('seg_1998_02.asm', '0BED', 'call far 232A:0283'),
    ('seg_1998_02.asm', '0BF2', 'jmp 0xc1f'),
    ('seg_1998_02.asm', '0BF4', 'lea di, [bp - 0x100]'),
    ('seg_1998_02.asm', '0BF8', 'push ss'),
    ('seg_1998_02.asm', '0BF9', 'push di'),
    ('seg_1998_02.asm', '0BFA', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1998_02.asm', '0BFD', 'xor dx, dx'),
    ('seg_1998_02.asm', '0BFF', 'push dx'),
    ('seg_1998_02.asm', '0C00', 'push ax'),
    ('seg_1998_02.asm', '0C01', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1998_02.asm', '0C04', 'xor dx, dx'),
    ('seg_1998_02.asm', '0C06', 'push dx'),
    ('seg_1998_02.asm', '0C07', 'push ax'),
    ('seg_1998_02.asm', '0C08', 'call far 1B55:5634'),
    ('seg_1998_02.asm', '0C0D', 'mov al, byte ptr [bp + 8]'),
    ('seg_1998_02.asm', '0C10', 'push ax'),
    ('seg_1998_02.asm', '0C11', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_02.asm', '0C14', 'push ax'),
    ('seg_1998_02.asm', '0C15', 'mov di, 0xdd5c'),
    ('seg_1998_02.asm', '0C18', 'push ds'),
    ('seg_1998_02.asm', '0C19', 'push di'),
    ('seg_1998_02.asm', '0C1A', 'call far 232A:0283'),
    ('seg_1998_02.asm', '0C1F', 'leave'),
    ('seg_1998_02.asm', '0C20', 'retf 0xa'),
    ('seg_24BC_01.asm', '0000', 'push bp'),
    ('seg_24BC_01.asm', '0001', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0003', 'push ds'),
    ('seg_24BC_01.asm', '0004', 'cld'),
    ('seg_24BC_01.asm', '0005', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0008', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '000B', 'lodsw ax, word ptr [si]'),
    ('seg_24BC_01.asm', '000C', 'dec ax'),
    ('seg_24BC_01.asm', '000D', 'shl ax, 1'),
    ('seg_24BC_01.asm', '000F', 'add di, ax'),
    ('seg_24BC_01.asm', '0011', 'xor dx, dx'),
    ('seg_24BC_01.asm', '0013', 'xor ax, ax'),
    ('seg_24BC_01.asm', '0015', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0016', 'mov bx, ax'),
    ('seg_24BC_01.asm', '0018', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0019', 'mov cx, ax'),
    ('seg_24BC_01.asm', '001B', 'shl cx, 1'),
    ('seg_24BC_01.asm', '001D', 'push bp'),
    ('seg_24BC_01.asm', '001E', 'mov bp, di'),
    ('seg_24BC_01.asm', '0020', 'add bp, cx'),
    ('seg_24BC_01.asm', '0022', 'cmp di, bp'),
    ('seg_24BC_01.asm', '0024', 'je 0x34'),
    ('seg_24BC_01.asm', '0026', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0027', 'cmp al, 0xff'),
    ('seg_24BC_01.asm', '0029', 'je 0x42'),
    ('seg_24BC_01.asm', '002B', 'cmp al, 0'),
    ('seg_24BC_01.asm', '002D', 'je 0x47'),
    ('seg_24BC_01.asm', '002F', 'stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0030', 'mov dx, ax'),
    ('seg_24BC_01.asm', '0032', 'jmp 0x22'),
    ('seg_24BC_01.asm', '0034', 'dec bx'),
    ('seg_24BC_01.asm', '0035', 'cmp bx, 0'),
    ('seg_24BC_01.asm', '0038', 'je 0x54'),
    ('seg_24BC_01.asm', '003A', 'sub di, cx'),
    ('seg_24BC_01.asm', '003C', 'add di, 0xa0'),
    ('seg_24BC_01.asm', '0040', 'jmp 0x1e'),
    ('seg_24BC_01.asm', '0042', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0043', 'mov ah, al'),
    ('seg_24BC_01.asm', '0045', 'jmp 0x26'),
    ('seg_24BC_01.asm', '0047', 'push cx'),
    ('seg_24BC_01.asm', '0048', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0049', 'xor cx, cx'),
    ('seg_24BC_01.asm', '004B', 'mov cl, al'),
    ('seg_24BC_01.asm', '004D', 'mov ax, dx'),
    ('seg_24BC_01.asm', '004F', 'rep stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0051', 'pop cx'),
    ('seg_24BC_01.asm', '0052', 'jmp 0x22'),
    ('seg_24BC_01.asm', '0054', 'pop bp'),
    ('seg_24BC_01.asm', '0055', 'pop ds'),
    ('seg_24BC_01.asm', '0056', 'leave'),
    ('seg_24BC_01.asm', '0057', 'retf 8'),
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
    ('seg_24BC_01.asm', '0259', 'enter 2, 0'),
    ('seg_24BC_01.asm', '025D', 'mov ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0260', 'dec ax'),
    ('seg_24BC_01.asm', '0261', 'mov dx, ax'),
    ('seg_24BC_01.asm', '0263', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0266', 'mov cx, dx'),
    ('seg_24BC_01.asm', '0268', 'shr ax, cl'),
    ('seg_24BC_01.asm', '026A', 'and ax, 1'),
    ('seg_24BC_01.asm', '026D', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_01.asm', '0270', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_01.asm', '0273', 'leave'),
    ('seg_24BC_01.asm', '0274', 'retf 4'),
    ('seg_24BC_01.asm', '04C0', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04C4', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04C7', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04CA', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04CD', 'jg 0x4d6'),
    ('seg_24BC_01.asm', '04CF', 'jl 0x4e4'),
    ('seg_24BC_01.asm', '04D1', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04D4', 'jbe 0x4e4'),
    ('seg_24BC_01.asm', '04D6', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04D9', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04DC', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04DF', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04E2', 'jmp 0x4f0'),
    ('seg_24BC_01.asm', '04E4', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04E7', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04EA', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04ED', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04F0', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '04F3', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04F6', 'leave'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_232A_01.asm', '052F', 'push bp'),
    ('seg_232A_01.asm', '0530', 'mov bp, sp'),
    ('seg_232A_01.asm', '0532', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0535', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0538', 'push es'),
    ('seg_232A_01.asm', '0539', 'push di'),
    ('seg_232A_01.asm', '053A', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '053D', 'push es'),
    ('seg_232A_01.asm', '053E', 'push di'),
    ('seg_232A_01.asm', '053F', 'call far 24BC:0000'),
    ('seg_232A_01.asm', '0544', 'leave'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_232A_01.asm', '07C9', 'enter 0x16, 0'),
    ('seg_232A_01.asm', '07CD', 'push word ptr [bp + 8]'),
    ('seg_232A_01.asm', '07D0', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '07D3', 'push 0'),
    ('seg_232A_01.asm', '07D5', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07D8', 'push ss'),
    ('seg_232A_01.asm', '07D9', 'push di'),
    ('seg_232A_01.asm', '07DA', 'push 0x14'),
    ('seg_232A_01.asm', '07DC', 'call far 26C9:190A'),
    ('seg_232A_01.asm', '07E1', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07E4', 'push ss'),
    ('seg_232A_01.asm', '07E5', 'push di'),
    ('seg_232A_01.asm', '07E6', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '07E9', 'push es'),
    ('seg_232A_01.asm', '07EA', 'push di'),
    ('seg_232A_01.asm', '07EB', 'push 0x14'),
    ('seg_232A_01.asm', '07ED', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '07F2', 'leave'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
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
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


def _lines(name, addr, kind):
    return [ln for ln in (CODE / name).read_text().splitlines() if ln.startswith(addr + ' ') and f' {kind} ' in ln]


def text_errors():
    errs = []
    for name, addr, want in TEXTS:
        lines = _lines(name, addr, 'pstr')
        if not lines or ast.literal_eval(lines[0].split(' pstr ', 1)[1]) != want:
            errs.append(f'{name} {addr}')
    for name, addr, want in BYTES:
        lines = _lines(name, addr, 'db')
        if not lines or not lines[0].split(' db ', 1)[1].startswith(want):
            errs.append(f'{name} {addr}')
    return errs


# ---------------------------------------------------------------- the stored screens: 24BC:0000

CELLS = 80 * 25 * 2                   # the text screen's buffer: rows of 160 bytes, a character and an attribute a cell


def decode_block(addr, buf):
    """24BC:0000 on the data segment: a block of `rows` rows of `cols` cells at the 1-based cell `start` is written into buf (character, attribute).
    A byte 0xFF sets the attribute for the characters after it; a 0 repeats the last cell (the count follows); any other byte is a character."""
    start, p = DS[addr] | DS[addr + 1] << 8, addr + 2
    di, rows, width = (start - 1) * 2, DS[p], DS[p + 1] * 2
    p += 2
    attr = last = 0
    while True:
        end = di + width
        while di != end:
            al = DS[p]
            p += 1
            if al == 0xFF:
                attr, al = DS[p], DS[p + 1]
                p += 2
            if al == 0:
                for _ in range(DS[p]):
                    buf[di], buf[di + 1] = last & 255, last >> 8
                    di += 2
                attr = last >> 8
                p += 1
                continue
            buf[di], buf[di + 1] = al, attr
            last = al | attr << 8
            di += 2
        rows -= 1
        if rows == 0:
            return p - addr
        di += 160 - width


def screen_text(buf, rows=range(24)):
    """The characters of the buffer's rows, columns 1 ... 54, as the committed screens show them (code page 437, a zero cell is a space)."""
    return [''.join((bytes([buf[r * 160 + c * 2] or 32]).decode('cp437')) for c in range(COLS)) for r in rows]


def template_buffer():
    buf = bytearray(CELLS)
    decode_block(0x6734, buf)
    return buf


# ---------------------------------------------------------------- the model of 0AB9:8D6F, rows 13 ... 24

def pstr(a):
    return T215.pstr(a)


def bit(v, n):
    """24BC:0259(n, v): bit n of v, counted from 1."""
    return (v >> (n - 1)) & 1


def s8(b):
    return b - 256 if b > 127 else b


def instruction_word(p8, i, b):
    """The word of instruction row i = 1 ... 4 for the bit b: DS:85E8 + 32 i + 16 b; a player whose position played is the goalkeeper's (8B2D) has rows 1 and 3 from DS:0B70 and DS:0B90 (copied over DS:8608 and DS:8648 for the call)."""
    if p8[6] == 0 and i == 1:
        return pstr(0xB70 + 16 * b)
    if p8[6] == 0 and i == 3:
        return pstr(0xB90 + 16 * b)
    return pstr(0x85E8 + 32 * i + 16 * b)


def instruction_cells(rec):
    """8B0B rows 14 ... 17: the player's own bit (bit i + 4 of p15[0xA]) or the club's byte +0x39; 'P' at column 35 when the player's own."""
    p8, p15, out = rec['p8'], rec['p15'], []
    for i in range(1, 5):
        if bit(p15[0xA], i + 4):
            out.append((i + 13, 19, instruction_word(p8, i, bit(p15[0xA], i)), 'L'))
            out.append((i + 13, 35, 'P', 'L'))
        else:
            out.append((i + 13, 19, instruction_word(p8, i, bit(rec['club39'], i)), 'L'))
    return out


def mark_cells(rec):
    """8A62 (outside a shown match: 0D91 = 0): none below position 2; 'Protect zone' and 'P' when bit 7 of p15[0xB]; else DS:0B5A + 11 b with b = bit 8 of the club's +0x39 (0 zonal, 1 man to man)."""
    p8, p15 = rec['p8'], rec['p15']
    if p8[6] < 2:
        return []
    if bit(p15[0xB], 7):
        return [(18, 19, 'Protect zone', 'L'), (18, 35, 'P', 'L')]
    return [(18, 19, pstr(0xB5A + 11 * bit(rec['club39'], 8)), 'L')]


def average(goals, games):
    """1998:0B9E / 1B55:5634: goals * 100 / max(games, 1), written 'q.rr' (the remainder two digits, zero filled)."""
    v = goals * 100 // max(games, 1)
    return f'{v // 100}.{v % 100:02d}'[:10]


def games_cells(rec):
    """8D6F 9115 ... 9285: the season's games p15[4] and goals p15[5], the club total (words p15[0] and p15[2]) and the averages; a first position of the goalkeeper's (p8[7] = 0) puts the goals and averages in brackets."""
    p8, p15 = rec['p8'], rec['p15']
    games = (p15[4], p15[0] | p15[1] << 8)
    goals = (p15[5], p15[2] | p15[3] << 8)
    wrap = (lambda s: f'({s})') if p8[7] == 0 else (lambda s: s)
    out = []
    for k, row in enumerate((20, 21)):
        out.append((row, 19, str(games[k]), 'R'))
        out.append((row, 27, wrap(str(goals[k])), 'R'))
        out.append((row, 34, wrap(average(goals[k], games[k])), 'R'))
    return out


def unavailable(rec):
    """1B55:4F89: the id is 0, or the energy p15[8] is below 1 (signed), or one of the bits 2, 3, 6, 8 of p15[0xB]."""
    p15 = rec['p15']
    return rec['pid'] == 0 or s8(p15[8]) < 1 or any(bit(p15[0xB], n) for n in (8, 6, 2, 3))


def rating_kind(rec):
    """1B55:4C4A: ('cant', 0) when the value is below 16 and the player is unavailable; ('young', 0) below 18; else ('word', index) with index = min(value >> 4, 16)."""
    pid, p8, p15 = rec['pid'], rec['p8'], rec['p15']
    value = T203.Sel([], 0, {pid: p8}, {pid: p15}).val(pid, 1)
    r = min(value >> 4, 16)
    if r == 0 and unavailable(rec):
        return ('cant', 0)
    if p8[1] < 0x12:
        return ('young', 0)
    return ('word', r)


def rating_cells(rec):
    kind, r = rating_kind(rec)
    text = {'cant': "Can't play", 'young': 'too young to tell'}.get(kind) or T215.word(DS[0x938E + r])
    return [(23, 10, text, 'L')]


def flag_cells(rec):
    """8D6F 9389 ... 94BB: a tick at column 53 for bit 4 (row 14), 8 (15), 2 (16) of p15[0xB], for p15[8] = 0 (17), and for bits 3 (19), 5 (20), 6 (21)."""
    p15, out = rec['p15'], []
    for n, row in ((4, 14), (8, 15), (2, 16)):
        if bit(p15[0xB], n):
            out.append((row, 53, '√', 'L'))
    if p15[8] == 0:
        out.append((17, 53, '√', 'L'))
    for n, row in ((3, 19), (5, 20), (6, 21)):
        if bit(p15[0xB], n):
            out.append((row, 53, '√', 'L'))
    return out


def placements(rec):
    """The strings 8D6F (rows 13 ... 24, outside a shown match) prints for rec = {pid, p8, p15, club39}: (row, column, text, align); 'L' starts at the column (232A:039D), 'R' ends on it (0283)."""
    return instruction_cells(rec) + mark_cells(rec) + games_cells(rec) + rating_cells(rec) + flag_cells(rec)


def put(buf, row, col, text):
    for i, ch in enumerate(text):
        buf[(row - 1) * 160 + (col - 1 + i) * 2] = 0xFB if ch == '√' else ord(ch)


def panel_rows(rec, buf=None):
    """Rows 13 ... 24, columns 1 ... 54: the template with the strings written over it, then the divider of 3EB0 when bit 1 of p15[0xB] is clear."""
    buf = bytearray(buf or template_buffer())
    for row, col, text, align in placements(rec):
        put(buf, row, col if align == 'L' else col - len(text) + 1, text)
    if not bit(rec['p15'][0xB], 1):
        decode_block(0x3EB0, buf)
    return screen_text(buf, range(12, 24))


# ---------------------------------------------------------------- the oracle: committed screens

DIVIDER = '├' + '─' * 16 + '┤'


def block_text(addr):
    """A stored block decoded alone: (row, column, its rows of text)."""
    buf = bytearray(CELLS)
    decode_block(addr, buf)
    start, rows, width = DS[addr] | DS[addr + 1] << 8, DS[addr + 2], DS[addr + 3]
    r0, c0 = (start - 1) // 80, (start - 1) % 80
    text = [''.join(bytes([buf[r * 160 + c * 2] or 32]).decode('cp437') for c in range(c0, c0 + width)) for r in range(r0, r0 + rows)]
    return r0 + 1, c0 + 1, text


BLOCKS = {   # the stored blocks 8D6F draws: address -> (row, column, rows of text)
    0x3EB0: (16, 37, [DIVIDER]),
    0x1D38: (8, 37, ['┌────────────────┤', '│ TEAM CAPTAIN   │', '┴────────────────┤']),
    0x6358: (23, 29, ['GAME RATING ■■■■■■■■']),
}


def template_errors():
    """The decoded DS:6734 against T50's step 29 (the panel of the empty id), rows 1 ... 24; and the three small blocks."""
    want = [ln.ljust(80)[:COLS] for ln in json.loads((T50 / 'step-0029.json').read_text())['text'].split('\n')[:24]]
    errs = [] if screen_text(template_buffer()) == want else ['DS:6734 against step 29']
    for addr, shape in BLOCKS.items():
        if block_text(addr) != shape:
            errs.append(f'DS:{addr:X}')
    return errs


def full_panel_of(text):
    """(rows 2 ... 12, rows 13 ... 24), columns 1 ... 54, of a details panel with its lower half; None when the text is not one."""
    lines = text.split('\n')
    if 'PLAYER DETAILS' not in text or 'Games remaining' not in text or 'RATING' not in text or len(lines) < 24:
        return None
    rows = [ln.ljust(80)[:COLS] for ln in lines[:24]]
    return rows[1:12], rows[12:24]


def t50_screens():
    """T50's distinct details panels with the lower half: (name, age, club) -> (the first step, rows 13 ... 24)."""
    out = {}
    for f in sorted(T50.glob('step-*.json')):
        pair = full_panel_of(json.loads(f.read_text())['text'])
        if pair and T215.header_of(pair[0]):
            out.setdefault(T215.header_of(pair[0]), (int(f.stem[5:]), pair[1]))
    return out


def replay_players(players):
    """The record's decoded players through the model, against T50's committed screens: the names of the players that differ."""
    screens, tpl, bad = t50_screens(), template_buffer(), []
    for p in players:
        want = screens[(p['name'], p['age'], p['club'])]
        if p['step'] != want[0] or panel_rows(p['rec'], tpl) != want[1]:
            bad.append(p['name'])
    return bad


def corpus_screens():
    """Every distinct details panel with a lower half in the committed records: (rows 2 ... 12, rows 13 ... 24)."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('*.json')):
        raw = f.read_text(errors='replace')
        if 'Games remaining' not in raw:
            continue
        stack = [json.loads(raw)]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, str):
                pair = full_panel_of(x)
                if pair:
                    seen.setdefault('\n'.join(pair[0] + pair[1]), pair)
    return [seen[k] for k in sorted(seen)]


POSITIONS = {pstr(0x8724 + 0x13 * i): i for i in range(15)}     # the position names, DS:8724 + 0x13 i, by the position
KEEPER_WORDS = (instruction_word([0] * 8, 1, 0), instruction_word([0] * 8, 1, 1))


def invariants(panels):
    """What the committed panels say by themselves, with no save: each panel's lower half against its own upper half. Returns (counts, violations)."""
    energy_zero = T215.word(DS[0x93C2])                    # the energy row's word for 0: the injured player
    counts, bad = {}, []

    def count(k):
        counts[k] = counts.get(k, 0) + 1

    def fail(kind, rows):
        bad.append((kind, rows[0].strip()))
    tpl = screen_text(template_buffer())[12:24]
    for upper, lower in panels:
        if T215.header_of(upper) is None:
            count('empty')
            if lower != tpl:
                fail('empty panel differs from the template', upper)
            continue
        count('panels')
        age = int(re.search(r'Age (\d+)', upper[0]).group(1))
        pos = POSITIONS.get(upper[1][7:25].strip())
        row = lambda n: lower[n - 13]
        # the averages and the brackets
        wraps = set()
        for n, name in ((20, 'This season'), (21, 'Club total:')):
            m = re.match(rf'│ {name}\s+(\d+)\s+(\(?)(\d+)\)?\s+\(?(\d+\.\d\d)\)?\s*│', row(n))
            if not m:
                fail(f'the {name} row has no numbers', upper)
                continue
            wraps.add(m.group(2))
            count('average')
            if average(int(m.group(3)), int(m.group(1))) != m.group(4) or row(n).count('(') != 2 * len(m.group(2)):
                fail(f'the {name} average', upper)
        if len(wraps) > 1:
            fail('brackets on one row only', upper)
        if age > 17 and wraps:
            count('brackets_vs_first_position')
            if (wraps == {'('}) != (upper[1][33:].strip().startswith(pstr(0x8724 + 0x13 * 0))):
                fail('brackets against the first position', upper)
        # the keeper's words and the marking row follow the position played
        words = row(14)[18:34].strip()
        keeper = words in KEEPER_WORDS
        count('keeper_words') if keeper else None
        if pos is None:
            fail('position name unknown', upper)
        else:
            if keeper != (pos == 0):
                fail('the keeper words against the position', upper)
            if (row(18)[18:34].strip() == '') != (pos < 2):
                fail('the marking row against the position', upper)
            if keeper and row(16)[18:34].strip() not in (instruction_word([0] * 8, 3, 0), instruction_word([0] * 8, 3, 1)):
                fail('the keeper passing words', upper)
        # the ticks and the rating
        tick = {n: row(r)[52] == '√' for n, r in (('y/c', 14), ('susp', 15), ('intl', 16), ('inj', 17), ('sub', 19), ('booked', 20), ('sent', 21))}
        for k, v in tick.items():
            if v:
                count('tick_' + k)
        cant = row(23)[9:19] == "Can't play"
        count('cant_play') if cant else None
        if cant != (tick['susp'] or tick['intl'] or tick['inj'] or tick['sub'] or tick['sent']):
            fail("'Can't play' against the ticks", upper)
        if tick['inj'] != upper[6][13:13 + len(energy_zero)].startswith(energy_zero):
            fail('the injured tick against the energy word', upper)
        if ('too young to tell' in row(23)) != (age < 18 and not cant):
            fail('too young to tell against the age', upper)
        label = 'international' in row(16)
        count('divider') if not label else None
        if not label and row(16)[36:54] != DIVIDER:
            fail('the row 16 divider', upper)
        if tick['intl'] and not label:
            fail('an international tick without the label', upper)
        # the cells the model never writes are the template's
        for r in range(12):
            mine = [c for c in range(COLS) if lower[r][c] != tpl[r][c]]
            allowed = set()
            if r in (1, 2, 3, 4, 5):
                allowed |= set(range(18, 36))
            if r in range(1, 9):
                allowed.add(52)
            if r == 3:
                allowed |= set(range(36, 54))
            if r in (7, 8):
                allowed |= set(range(13, 34))
            if r == 10:
                allowed |= set(range(9, 26))
            if not set(mine) <= allowed:
                fail(f'a cell outside the written ones on row {r + 13}', upper)
    return counts, bad


# ---------------------------------------------------------------- the oracle: the saves (private)

FIELDS = {   # the cells of rows 13 ... 24 each field owns (row index from 0 = row 13, columns from 0): all of them move with the week
    'instructions': (1, 6, 0, 36), 'flags': (1, 9, 36, COLS), 'season': (7, 8, 0, 36), 'total': (8, 9, 0, 36), 'rating': (10, 11, 0, COLS),
}
SUPPLIED = T215.SUPPLIED
LEAGUE = T215.LEAGUE
R28 = 90186                    # the clubs' records, 62 bytes each (the world loader's R28)


def club_byte(save, club):
    """The club record's byte +0x39 of club `club` (8B0B: DS:D7C2 + 62 (club - 1) + 0x39)."""
    return save[R28 + 62 * (club - 1) + 0x39]


def record_of(save, league, pid):
    rec = T215.record_of(save, league, pid)
    return dict(pid=pid, p8=rec['p8'], p15=rec['p15'], club39=club_byte(save, rec['p8'][0]))


def field_verdicts(rec, lower):
    got = panel_rows(rec)
    return got, {k: all(got[r][a:b] == lower[r][a:b] for r in range(r0, r1)) for k, (r0, r1, a, b) in FIELDS.items()}


def personal(rec):
    return any(bit(rec['p15'][0xA], i + 4) for i in range(1, 5))


BRANCHES = {   # label: (the field it decides, the test on the decoded record): counted where the field agrees in the save where the test holds
    'instructions_club_bits': ('instructions', lambda r: not personal(r) and r['p8'][6] != 0),
    'instructions_personal_bit': ('instructions', lambda r: personal(r) and r['p8'][6] != 0),
    'instructions_keeper_words': ('instructions', lambda r: r['p8'][6] == 0),
    'mark_zonal': ('instructions', lambda r: r['p8'][6] >= 2 and not bit(r['p15'][0xB], 7) and not bit(r['club39'], 8)),
    'mark_man_to_man': ('instructions', lambda r: r['p8'][6] >= 2 and not bit(r['p15'][0xB], 7) and bit(r['club39'], 8)),
    'mark_protect_zone': ('instructions', lambda r: r['p8'][6] >= 2 and bit(r['p15'][0xB], 7)),
    'mark_blank': ('instructions', lambda r: r['p8'][6] < 2),
    'tick_previous_yc': ('flags', lambda r: bit(r['p15'][0xB], 4)),
    'tick_suspended': ('flags', lambda r: bit(r['p15'][0xB], 8)),
    'tick_international': ('flags', lambda r: bit(r['p15'][0xB], 2)),
    'tick_injured': ('flags', lambda r: r['p15'][8] == 0),
    'tick_substituted': ('flags', lambda r: bit(r['p15'][0xB], 3)),
    'tick_booked': ('flags', lambda r: bit(r['p15'][0xB], 5)),
    'tick_sent_off': ('flags', lambda r: bit(r['p15'][0xB], 6)),
    'divider_not_international': ('flags', lambda r: not bit(r['p15'][0xB], 1)),
    'label_international': ('flags', lambda r: bit(r['p15'][0xB], 1)),
    'season_games': ('season', lambda r: r['p15'][4] > 0),
    'season_goals': ('season', lambda r: r['p15'][5] > 0),
    'season_keeper_brackets': ('season', lambda r: r['p8'][7] == 0),
    'total_goals': ('total', lambda r: r['p15'][2] | r['p15'][3] << 8 > 0),
    'total_games_over_99': ('total', lambda r: r['p15'][0] | r['p15'][1] << 8 > 99),
    'rating_cant_play': ('rating', lambda r: rating_kind(r)[0] == 'cant'),
    'rating_too_young': ('rating', lambda r: rating_kind(r)[0] == 'young'),
}
for _r in range(17):
    BRANCHES[f'rating_word_{_r}'] = ('rating', lambda rec, _r=_r: rating_kind(rec) == ('word', _r))


def survey(panels, saves, league):
    """Each panel's player is looked up (name, age, club) in every save; the model's rows are compared field by field and the rules' branches are counted where their field agrees."""
    indexes = {name: T215.index_of(img, league) for name, img in saves.items()}
    counts = {k: 0 for k in FIELDS}
    witness = {k: 0 for k in BRANCHES}
    out = {'panels': len(panels), 'no_header': 0, 'unresolved': 0, 'resolved': 0, 'exact': 0, 'fields': counts, 'witness': witness}
    for upper, lower in panels:
        key = T215.header_of(upper)
        if key is None:
            out['no_header'] += 1
            continue
        verdicts, seen, exact = {}, set(), False
        for name, img in saves.items():
            ids = indexes[name].get(key, [])
            if len(ids) != 1:
                continue
            rec = record_of(img, league, ids[0])
            got, verdicts[name] = field_verdicts(rec, lower)
            exact = exact or got == lower
            seen.update(label for label, (field, test) in BRANCHES.items() if verdicts[name][field] and test(rec))
        if not verdicts:
            out['unresolved'] += 1
            continue
        out['resolved'] += 1
        for k in FIELDS:
            counts[k] += any(v[k] for v in verdicts.values())
        for label in seen:
            witness[label] += 1
        out['exact'] += exact
    return out


def find_players(save, league):
    """T50's panels on the supplied save: the decoded records of the players that resolve there."""
    idx, out = T215.index_of(save, league), []
    for (name, age, club), (step, rows) in sorted(t50_screens().items(), key=lambda kv: kv[1][0]):
        ids = idx.get((name, age, club), [])
        if len(ids) == 1:
            out.append(dict(name=name, age=age, club=club, step=step, rec=record_of(save, league, ids[0])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors() + text_errors() + template_errors()
    if errs:
        raise SystemExit('T216 FAILED (listing, tables, texts or blocks):\n  ' + '\n  '.join(errs))
    print(f'T216 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables, the strings and bytes; DS:6734 decodes to the template of T50 step 29 and the three small blocks are the ones read')
    panels = corpus_screens()
    counts, bad = invariants(panels)
    if bad:
        raise SystemExit(f'T216 FAILED: the committed panels contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T216 panels ok: {len(panels)} distinct committed panels, every one agrees with the rules on its own cells; {counts}')
    out = {'invariants': counts}
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if want['invariants'] != counts:
            raise SystemExit('T216 FAILED: the committed panels differ from the record')
        players = want['players']
        bad = replay_players(players)
        if bad:
            raise SystemExit(f'T216 FAILED: the model differs from the committed screens of {bad}')
        print(f'T216 players ok: the model writes rows 13 ... 24 of the {len(players)} players of T50 over the decoded template, character for character')
    if not SUPPLIED.exists():
        print('T216 saves skipped: no .cache (rule 14)')
    else:
        save, league = SUPPLIED.read_bytes(), LEAGUE.read_bytes()
        out['players'] = find_players(save, league)
        bad = replay_players(out['players'])
        if bad or len(out['players']) != 6:
            raise SystemExit(f"T216 FAILED: the supplied save's records of T50's players ({len(out['players'])}) through the model: {bad}")
        print('T216 save ok: the supplied save holds the six players of T50 and the model writes their lower halves exactly')
        saves, _ = T215.load_saves()
        sv = survey(panels, saves, league)
        out['survey'] = sv
        print(f"T216 corpus ok: {sv['panels']} distinct panels, {sv['resolved']} resolved in the ten saves, {sv['exact']} agree on every cell of rows 13 ... 24; the fields: {sv['fields']}; the rules' branches witnessed: {sv['witness']}")
        out['save'] = hashlib.sha256(save).hexdigest()
    if RECORD.exists() and 'players' in out:
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T216 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if 'players' not in out:
            raise SystemExit('--record needs .cache')
        RECORD.write_text(json.dumps({'task': 'T216', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
