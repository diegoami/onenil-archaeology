#!/usr/bin/env python3
"""T237: the starting-season list of a new game (1B55:05D8 with the file finder 0541, the header reader 04BB, the choice 050B, the season text 00C1 and the file name 013C; the list selector 232A:0FD7 with 0FB6): the files, the rows, the keys and the choice, against the committed sessions and the league files.

    python3 runs/T237/check.py --check       the listing and the tables (committed); the committed sessions: every season-list screen is the model's drawing of the list its keys give, the highlighted row is the selection, the season and the club shown after the choice are the chosen file's; with the league files under .cache: the headers, the file names and the clubs of the chosen file
    python3 runs/T237/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F234 cites are present (the finder, the header reader, the list, the selector, the file name, the string helpers and the screen routines it calls) and the tables it reads (the stored screens DS:8238 and DS:6AE8, the country names DS:9A2C, the selection DS:0EAA and DS:0EAC).
2. The sessions (committed step records under runs/T42, T43, T44, 80 x 25 text): the first season-list screen after the name prompt is the list of four files with the first row selected; the keys of the steps that follow move the selection as 232A:0FD7 says; every list screen and its highlighted row are the model's; the Return that ends the list chooses the file whose season, league and first club the screens after show.
3. The league files (.cache, when present): the first bytes of each `*.DAT` file are the country and the year of its row, the file name is the one 1B55:013C builds from them, and the clubs shown after the choice are the chosen file's.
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
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x8238, 235): 'b693053d74f3e962c270b0c4a8effef150e67bc42b9395c08fbd446e7d4afcf5',      # the stored screen of the list box and its help (1B55:05D8, 232A:052F)
    (0x6ae8, 297): '7846051309fd7dca22b218a2fa1f8aff89c59af645e330ce690b6bab6b89047f',      # the stored title screen (1B55:0CF2)
    (0x9a2c, 512): 'c8147f62a243d1cb89c4f89ee0f7372f360e08587ae8f1135dd095c822ad5428',      # the country names, 32 records of 16 bytes (1B55:05D8, 013C)
    (0xeaa, 1): '4bf5122f344554c53bde2ebb8cd2b7e3d1600ad631c385a5d7cce23c7785459a',      # the selected row of the season list
    (0xeac, 2): '47dc540c94ceb704a23875c11273e16bb0b8a87aed84de911f2133568115f254',      # the first listed file of the season list
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_01.asm', '00C1', 'enter 0x10c, 0'),
    ('seg_1B55_01.asm', '00C5', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00C9', 'push ss'),
    ('seg_1B55_01.asm', '00CA', 'push di'),
    ('seg_1B55_01.asm', '00CB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_01.asm', '00CE', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D0', 'mov cx, 0x64'),
    ('seg_1B55_01.asm', '00D3', 'div cx'),
    ('seg_1B55_01.asm', '00D5', 'xchg dx, ax'),
    ('seg_1B55_01.asm', '00D6', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D8', 'push dx'),
    ('seg_1B55_01.asm', '00D9', 'push ax'),
    ('seg_1B55_01.asm', '00DA', 'call far 232A:07C9'),
    ('seg_1B55_01.asm', '00DF', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '00E2', 'push ss'),
    ('seg_1B55_01.asm', '00E3', 'push di'),
    ('seg_1B55_01.asm', '00E4', 'push 0xa'),
    ('seg_1B55_01.asm', '00E6', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '00EB', 'cmp byte ptr [bp - 0xc], 1'),
    ('seg_1B55_01.asm', '00EF', 'jne 0x117'),
    ('seg_1B55_01.asm', '00F1', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00F5', 'push ss'),
    ('seg_1B55_01.asm', '00F6', 'push di'),
    ('seg_1B55_01.asm', '00F7', 'mov di, 0xbf'),
    ('seg_1B55_01.asm', '00FA', 'push cs'),
    ('seg_1B55_01.asm', '00FB', 'push di'),
    ('seg_1B55_01.asm', '00FC', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '0101', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '0104', 'push ss'),
    ('seg_1B55_01.asm', '0105', 'push di'),
    ('seg_1B55_01.asm', '0106', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '010B', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '010E', 'push ss'),
    ('seg_1B55_01.asm', '010F', 'push di'),
    ('seg_1B55_01.asm', '0110', 'push 0xa'),
    ('seg_1B55_01.asm', '0112', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0117', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '011A', 'push ss'),
    ('seg_1B55_01.asm', '011B', 'push di'),
    ('seg_1B55_01.asm', '011C', 'les di, ptr [bp + 8]'),
    ('seg_1B55_01.asm', '011F', 'push es'),
    ('seg_1B55_01.asm', '0120', 'push di'),
    ('seg_1B55_01.asm', '0121', 'push 0xa'),
    ('seg_1B55_01.asm', '0123', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0128', 'leave'),
    ('seg_1B55_01.asm', '0129', 'retf 2'),
    ('seg_1B55_01.asm', '013C', 'enter 0x222, 0'),
    ('seg_1B55_01.asm', '0140', 'cmp byte ptr [0xdcd8], 2'),
    ('seg_1B55_01.asm', '0145', 'jne 0x15a'),
    ('seg_1B55_01.asm', '0147', 'mov di, 0x12c'),
    ('seg_1B55_01.asm', '014A', 'push cs'),
    ('seg_1B55_01.asm', '014B', 'push di'),
    ('seg_1B55_01.asm', '014C', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '014F', 'push ss'),
    ('seg_1B55_01.asm', '0150', 'push di'),
    ('seg_1B55_01.asm', '0151', 'push 0xf'),
    ('seg_1B55_01.asm', '0153', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0158', 'jmp 0x181'),
    ('seg_1B55_01.asm', '015A', 'lea di, [bp - 0x122]'),
    ('seg_1B55_01.asm', '015E', 'push ss'),
    ('seg_1B55_01.asm', '015F', 'push di'),
    ('seg_1B55_01.asm', '0160', 'mov al, byte ptr [0xdcd8]'),
    ('seg_1B55_01.asm', '0163', 'xor ah, ah'),
    ('seg_1B55_01.asm', '0165', 'mov di, ax'),
    ('seg_1B55_01.asm', '0167', 'shl di, 4'),
    ('seg_1B55_01.asm', '016A', 'add di, 0x9a2c'),
    ('seg_1B55_01.asm', '016E', 'push ds'),
    ('seg_1B55_01.asm', '016F', 'push di'),
    ('seg_1B55_01.asm', '0170', 'call far 24BC:005A'),
    ('seg_1B55_01.asm', '0175', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '0178', 'push ss'),
    ('seg_1B55_01.asm', '0179', 'push di'),
    ('seg_1B55_01.asm', '017A', 'push 0xf'),
    ('seg_1B55_01.asm', '017C', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0181', 'mov di, 0x131'),
    ('seg_1B55_01.asm', '0184', 'push cs'),
    ('seg_1B55_01.asm', '0185', 'push di'),
    ('seg_1B55_01.asm', '0186', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '0189', 'push ss'),
    ('seg_1B55_01.asm', '018A', 'push di'),
    ('seg_1B55_01.asm', '018B', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '0190', 'mov word ptr [bp - 0x22], ax'),
    ('seg_1B55_01.asm', '0193', 'cmp word ptr [bp - 0x22], 0'),
    ('seg_1B55_01.asm', '0197', 'je 0x1b4'),
    ('seg_1B55_01.asm', '0199', 'mov di, word ptr [bp - 0x22]'),
    ('seg_1B55_01.asm', '019C', 'mov byte ptr [bp + di - 0x10], 0x20'),
    ('seg_1B55_01.asm', '01A0', 'mov di, 0x131'),
    ('seg_1B55_01.asm', '01A3', 'push cs'),
    ('seg_1B55_01.asm', '01A4', 'push di'),
    ('seg_1B55_01.asm', '01A5', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '01A8', 'push ss'),
    ('seg_1B55_01.asm', '01A9', 'push di'),
    ('seg_1B55_01.asm', '01AA', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '01AF', 'mov word ptr [bp - 0x22], ax'),
    ('seg_1B55_01.asm', '01B2', 'jmp 0x193'),
    ('seg_1B55_01.asm', '01B4', 'mov di, 0x133'),
    ('seg_1B55_01.asm', '01B7', 'push cs'),
    ('seg_1B55_01.asm', '01B8', 'push di'),
    ('seg_1B55_01.asm', '01B9', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '01BC', 'push ss'),
    ('seg_1B55_01.asm', '01BD', 'push di'),
    ('seg_1B55_01.asm', '01BE', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '01C3', 'or ax, ax'),
    ('seg_1B55_01.asm', '01C5', 'je 0x1e5'),
    ('seg_1B55_01.asm', '01C7', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '01CA', 'push ss'),
    ('seg_1B55_01.asm', '01CB', 'push di'),
    ('seg_1B55_01.asm', '01CC', 'mov di, 0x133'),
    ('seg_1B55_01.asm', '01CF', 'push cs'),
    ('seg_1B55_01.asm', '01D0', 'push di'),
    ('seg_1B55_01.asm', '01D1', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '01D4', 'push ss'),
    ('seg_1B55_01.asm', '01D5', 'push di'),
    ('seg_1B55_01.asm', '01D6', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '01DB', 'push ax'),
    ('seg_1B55_01.asm', '01DC', 'push 1'),
    ('seg_1B55_01.asm', '01DE', 'call far 26C9:0CFB'),
    ('seg_1B55_01.asm', '01E3', 'jmp 0x1b4'),
    ('seg_1B55_01.asm', '01E5', 'cmp byte ptr [bp - 0x10], 4'),
    ('seg_1B55_01.asm', '01E9', 'jae 0x213'),
    ('seg_1B55_01.asm', '01EB', 'lea di, [bp - 0x122]'),
    ('seg_1B55_01.asm', '01EF', 'push ss'),
    ('seg_1B55_01.asm', '01F0', 'push di'),
    ('seg_1B55_01.asm', '01F1', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '01F4', 'push ss'),
    ('seg_1B55_01.asm', '01F5', 'push di'),
    ('seg_1B55_01.asm', '01F6', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '01FB', 'mov di, 0x135'),
    ('seg_1B55_01.asm', '01FE', 'push cs'),
    ('seg_1B55_01.asm', '01FF', 'push di'),
    ('seg_1B55_01.asm', '0200', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0205', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '0208', 'push ss'),
    ('seg_1B55_01.asm', '0209', 'push di'),
    ('seg_1B55_01.asm', '020A', 'push 0xf'),
    ('seg_1B55_01.asm', '020C', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0211', 'jmp 0x1e5'),
    ('seg_1B55_01.asm', '0213', 'mov byte ptr [bp - 0xb], 0x2d'),
    ('seg_1B55_01.asm', '0217', 'mov byte ptr [bp - 0x10], 5'),
    ('seg_1B55_01.asm', '021B', 'lea di, [bp - 0x222]'),
    ('seg_1B55_01.asm', '021F', 'push ss'),
    ('seg_1B55_01.asm', '0220', 'push di'),
    ('seg_1B55_01.asm', '0221', 'lea di, [bp - 0x10]'),
    ('seg_1B55_01.asm', '0224', 'push ss'),
    ('seg_1B55_01.asm', '0225', 'push di'),
    ('seg_1B55_01.asm', '0226', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '022B', 'lea di, [bp - 0x122]'),
    ('seg_1B55_01.asm', '022F', 'push ss'),
    ('seg_1B55_01.asm', '0230', 'push di'),
    ('seg_1B55_01.asm', '0231', 'push word ptr [0xdcda]'),
    ('seg_1B55_01.asm', '0235', 'push cs'),
    ('seg_1B55_01.asm', '0236', 'call 0xc1'),
    ('seg_1B55_01.asm', '0239', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '023E', 'mov di, 0x137'),
    ('seg_1B55_01.asm', '0241', 'push cs'),
    ('seg_1B55_01.asm', '0242', 'push di'),
    ('seg_1B55_01.asm', '0243', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '0248', 'mov di, 0xd68c'),
    ('seg_1B55_01.asm', '024B', 'push ds'),
    ('seg_1B55_01.asm', '024C', 'push di'),
    ('seg_1B55_01.asm', '024D', 'push 0x50'),
    ('seg_1B55_01.asm', '024F', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0254', 'leave'),
    ('seg_1B55_01.asm', '0255', 'ret'),
    ('seg_1B55_01.asm', '04BB', 'push bp'),
    ('seg_1B55_01.asm', '04BC', 'mov bp, sp'),
    ('seg_1B55_01.asm', '04BE', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '04C1', 'add di, 0xffdc'),
    ('seg_1B55_01.asm', '04C5', 'push ss'),
    ('seg_1B55_01.asm', '04C6', 'push di'),
    ('seg_1B55_01.asm', '04C7', 'call far 232A:1250'),
    ('seg_1B55_01.asm', '04CC', 'or al, al'),
    ('seg_1B55_01.asm', '04CE', 'je 0x502'),
    ('seg_1B55_01.asm', '04D0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '04D3', 'inc word ptr ss:[di - 2]'),
    ('seg_1B55_01.asm', '04D7', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_1B55_01.asm', '04DB', 'add di, ax'),
    ('seg_1B55_01.asm', '04DD', 'add di, 0xff95'),
    ('seg_1B55_01.asm', '04E1', 'push ss'),
    ('seg_1B55_01.asm', '04E2', 'push di'),
    ('seg_1B55_01.asm', '04E3', 'push 1'),
    ('seg_1B55_01.asm', '04E5', 'call far 232A:1208'),
    ('seg_1B55_01.asm', '04EA', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '04ED', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_1B55_01.asm', '04F1', 'shl ax, 1'),
    ('seg_1B55_01.asm', '04F3', 'add di, ax'),
    ('seg_1B55_01.asm', '04F5', 'add di, 0xff44'),
    ('seg_1B55_01.asm', '04F9', 'push ss'),
    ('seg_1B55_01.asm', '04FA', 'push di'),
    ('seg_1B55_01.asm', '04FB', 'push 2'),
    ('seg_1B55_01.asm', '04FD', 'call far 232A:1208'),
    ('seg_1B55_01.asm', '0502', 'call far 24BC:1054'),
    ('seg_1B55_01.asm', '0507', 'leave'),
    ('seg_1B55_01.asm', '0508', 'ret 2'),
    ('seg_1B55_01.asm', '050B', 'push bp'),
    ('seg_1B55_01.asm', '050C', 'mov bp, sp'),
    ('seg_1B55_01.asm', '050E', 'mov al, byte ptr [0xeaa]'),
    ('seg_1B55_01.asm', '0511', 'xor ah, ah'),
    ('seg_1B55_01.asm', '0513', 'add ax, word ptr [0xeac]'),
    ('seg_1B55_01.asm', '0517', 'dec ax'),
    ('seg_1B55_01.asm', '0518', 'shl ax, 1'),
    ('seg_1B55_01.asm', '051A', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '051D', 'add di, ax'),
    ('seg_1B55_01.asm', '051F', 'mov ax, word ptr ss:[di - 0xbc]'),
    ('seg_1B55_01.asm', '0524', 'mov word ptr [0xdcda], ax'),
    ('seg_1B55_01.asm', '0527', 'mov al, byte ptr [0xeaa]'),
    ('seg_1B55_01.asm', '052A', 'xor ah, ah'),
    ('seg_1B55_01.asm', '052C', 'add ax, word ptr [0xeac]'),
    ('seg_1B55_01.asm', '0530', 'dec ax'),
    ('seg_1B55_01.asm', '0531', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '0534', 'add di, ax'),
    ('seg_1B55_01.asm', '0536', 'mov al, byte ptr ss:[di - 0x6b]'),
    ('seg_1B55_01.asm', '053A', 'mov byte ptr [0xdcd8], al'),
    ('seg_1B55_01.asm', '053D', 'leave'),
    ('seg_1B55_01.asm', '053E', 'ret 2'),
    ('seg_1B55_01.asm', '0541', 'enter 0xe, 0'),
    ('seg_1B55_01.asm', '0545', 'mov bx, ss'),
    ('seg_1B55_01.asm', '0547', 'mov es, bx'),
    ('seg_1B55_01.asm', '0549', 'mov bx, ds'),
    ('seg_1B55_01.asm', '054B', 'cld'),
    ('seg_1B55_01.asm', '054C', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '054F', 'lds si, ptr [bp + 6]'),
    ('seg_1B55_01.asm', '0552', 'lodsb al, byte ptr [si]'),
    ('seg_1B55_01.asm', '0553', 'cmp al, 0xc'),
    ('seg_1B55_01.asm', '0555', 'jb 0x559'),
    ('seg_1B55_01.asm', '0557', 'mov al, 0xc'),
    ('seg_1B55_01.asm', '0559', 'stosb byte ptr es:[di], al'),
    ('seg_1B55_01.asm', '055A', 'xchg cx, ax'),
    ('seg_1B55_01.asm', '055B', 'xor ch, ch'),
    ('seg_1B55_01.asm', '055D', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_1B55_01.asm', '055F', 'mov ds, bx'),
    ('seg_1B55_01.asm', '0561', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '0564', 'push ss'),
    ('seg_1B55_01.asm', '0565', 'push di'),
    ('seg_1B55_01.asm', '0566', 'push 0x20'),
    ('seg_1B55_01.asm', '0568', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '056B', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '056F', 'push ss'),
    ('seg_1B55_01.asm', '0570', 'push di'),
    ('seg_1B55_01.asm', '0571', 'call far 26B8:0000'),
    ('seg_1B55_01.asm', '0576', 'cmp word ptr [0xf924], 0'),
    ('seg_1B55_01.asm', '057B', 'jne 0x59b'),
    ('seg_1B55_01.asm', '057D', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '0580', 'cmp word ptr ss:[di - 2], 0x28'),
    ('seg_1B55_01.asm', '0585', 'jae 0x59b'),
    ('seg_1B55_01.asm', '0587', 'push di'),
    ('seg_1B55_01.asm', '0588', 'call 0x4bb'),
    ('seg_1B55_01.asm', '058B', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '058E', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '0592', 'push ss'),
    ('seg_1B55_01.asm', '0593', 'push di'),
    ('seg_1B55_01.asm', '0594', 'call far 26B8:003E'),
    ('seg_1B55_01.asm', '0599', 'jmp 0x576'),
    ('seg_1B55_01.asm', '059B', 'leave'),
    ('seg_1B55_01.asm', '059C', 'ret 6'),
    ('seg_1B55_01.asm', '05D8', 'enter 0x2bc, 0'),
    ('seg_1B55_01.asm', '05DC', 'push 0x19'),
    ('seg_1B55_01.asm', '05DE', 'mov di, 0x59f'),
    ('seg_1B55_01.asm', '05E1', 'push cs'),
    ('seg_1B55_01.asm', '05E2', 'push di'),
    ('seg_1B55_01.asm', '05E3', 'mov di, 0xdd58'),
    ('seg_1B55_01.asm', '05E6', 'push ds'),
    ('seg_1B55_01.asm', '05E7', 'push di'),
    ('seg_1B55_01.asm', '05E8', 'call far 232A:0555'),
    ('seg_1B55_01.asm', '05ED', 'xor ax, ax'),
    ('seg_1B55_01.asm', '05EF', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_01.asm', '05F2', 'mov di, 0x5b5'),
    ('seg_1B55_01.asm', '05F5', 'push cs'),
    ('seg_1B55_01.asm', '05F6', 'push di'),
    ('seg_1B55_01.asm', '05F7', 'push bp'),
    ('seg_1B55_01.asm', '05F8', 'call 0x541'),
    ('seg_1B55_01.asm', '05FB', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_01.asm', '05FF', 'jne 0x608'),
    ('seg_1B55_01.asm', '0601', 'push bp'),
    ('seg_1B55_01.asm', '0602', 'call 0x50b'),
    ('seg_1B55_01.asm', '0605', 'jmp 0x72c'),
    ('seg_1B55_01.asm', '0608', 'cmp word ptr [bp - 2], 0'),
    ('seg_1B55_01.asm', '060C', 'jne 0x622'),
    ('seg_1B55_01.asm', '060E', 'mov di, 0x5bb'),
    ('seg_1B55_01.asm', '0611', 'push cs'),
    ('seg_1B55_01.asm', '0612', 'push di'),
    ('seg_1B55_01.asm', '0613', 'call far 24BC:0702'),
    ('seg_1B55_01.asm', '0618', 'xor ax, ax'),
    ('seg_1B55_01.asm', '061A', 'call far 26C9:0116'),
    ('seg_1B55_01.asm', '061F', 'jmp 0x72c'),
    ('seg_1B55_01.asm', '0622', 'mov di, 0x8238'),
    ('seg_1B55_01.asm', '0625', 'push ds'),
    ('seg_1B55_01.asm', '0626', 'push di'),
    ('seg_1B55_01.asm', '0627', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '062A', 'push ds'),
    ('seg_1B55_01.asm', '062B', 'push di'),
    ('seg_1B55_01.asm', '062C', 'call far 232A:052F'),
    ('seg_1B55_01.asm', '0631', 'mov word ptr [bp - 6], 0xe'),
    ('seg_1B55_01.asm', '0636', 'mov ax, word ptr [0xeac]'),
    ('seg_1B55_01.asm', '0639', 'add ax, 8'),
    ('seg_1B55_01.asm', '063C', 'mov word ptr [bp - 0xbc], ax'),
    ('seg_1B55_01.asm', '0640', 'mov ax, word ptr [0xeac]'),
    ('seg_1B55_01.asm', '0643', 'cmp ax, word ptr [bp - 0xbc]'),
    ('seg_1B55_01.asm', '0647', 'jbe 0x64c'),
    ('seg_1B55_01.asm', '0649', 'jmp 0x6dd'),
    ('seg_1B55_01.asm', '064C', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_01.asm', '064F', 'jmp 0x654'),
    ('seg_1B55_01.asm', '0651', 'inc word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '0654', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '0657', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1B55_01.asm', '065A', 'ja 0x6d1'),
    ('seg_1B55_01.asm', '065C', 'inc word ptr [bp - 6]'),
    ('seg_1B55_01.asm', '065F', 'push 0x1f'),
    ('seg_1B55_01.asm', '0661', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '0664', 'mov al, byte ptr [bp + di - 0x6b]'),
    ('seg_1B55_01.asm', '0667', 'xor ah, ah'),
    ('seg_1B55_01.asm', '0669', 'mov di, ax'),
    ('seg_1B55_01.asm', '066B', 'shl di, 4'),
    ('seg_1B55_01.asm', '066E', 'add di, 0x9a2c'),
    ('seg_1B55_01.asm', '0672', 'push ds'),
    ('seg_1B55_01.asm', '0673', 'push di'),
    ('seg_1B55_01.asm', '0674', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_01.asm', '0677', 'push ax'),
    ('seg_1B55_01.asm', '0678', 'push 0x1c'),
    ('seg_1B55_01.asm', '067A', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '067D', 'push ds'),
    ('seg_1B55_01.asm', '067E', 'push di'),
    ('seg_1B55_01.asm', '067F', 'call far 232A:041B'),
    ('seg_1B55_01.asm', '0684', 'push 0x17'),
    ('seg_1B55_01.asm', '0686', 'lea di, [bp - 0x1bc]'),
    ('seg_1B55_01.asm', '068A', 'push ss'),
    ('seg_1B55_01.asm', '068B', 'push di'),
    ('seg_1B55_01.asm', '068C', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '068F', 'shl di, 1'),
    ('seg_1B55_01.asm', '0691', 'mov ax, word ptr [bp + di - 0xbc]'),
    ('seg_1B55_01.asm', '0695', 'dec ax'),
    ('seg_1B55_01.asm', '0696', 'xor dx, dx'),
    ('seg_1B55_01.asm', '0698', 'push dx'),
    ('seg_1B55_01.asm', '0699', 'push ax'),
    ('seg_1B55_01.asm', '069A', 'call far 232A:07C9'),
    ('seg_1B55_01.asm', '069F', 'mov di, 0x5d6'),
    ('seg_1B55_01.asm', '06A2', 'push cs'),
    ('seg_1B55_01.asm', '06A3', 'push di'),
    ('seg_1B55_01.asm', '06A4', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '06A9', 'lea di, [bp - 0x2bc]'),
    ('seg_1B55_01.asm', '06AD', 'push ss'),
    ('seg_1B55_01.asm', '06AE', 'push di'),
    ('seg_1B55_01.asm', '06AF', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '06B2', 'shl di, 1'),
    ('seg_1B55_01.asm', '06B4', 'push word ptr [bp + di - 0xbc]'),
    ('seg_1B55_01.asm', '06B8', 'push cs'),
    ('seg_1B55_01.asm', '06B9', 'call 0xc1'),
    ('seg_1B55_01.asm', '06BC', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '06C1', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_01.asm', '06C4', 'push ax'),
    ('seg_1B55_01.asm', '06C5', 'push 0x25'),
    ('seg_1B55_01.asm', '06C7', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '06CA', 'push ds'),
    ('seg_1B55_01.asm', '06CB', 'push di'),
    ('seg_1B55_01.asm', '06CC', 'call far 232A:041B'),
    ('seg_1B55_01.asm', '06D1', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_01.asm', '06D4', 'cmp ax, word ptr [bp - 0xbc]'),
    ('seg_1B55_01.asm', '06D8', 'je 0x6dd'),
    ('seg_1B55_01.asm', '06DA', 'jmp 0x651'),
    ('seg_1B55_01.asm', '06DD', 'mov al, byte ptr [0xeaa]'),
    ('seg_1B55_01.asm', '06E0', 'xor ah, ah'),
    ('seg_1B55_01.asm', '06E2', 'add ax, 0xe'),
    ('seg_1B55_01.asm', '06E5', 'push ax'),
    ('seg_1B55_01.asm', '06E6', 'push 0x1b'),
    ('seg_1B55_01.asm', '06E8', 'push 0x12'),
    ('seg_1B55_01.asm', '06EA', 'call far 232A:0203'),
    ('seg_1B55_01.asm', '06EF', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_01.asm', '06F3', 'push es'),
    ('seg_1B55_01.asm', '06F4', 'push di'),
    ('seg_1B55_01.asm', '06F5', 'les di, ptr [0xdd58]'),
    ('seg_1B55_01.asm', '06F9', 'push es'),
    ('seg_1B55_01.asm', '06FA', 'push di'),
    ('seg_1B55_01.asm', '06FB', 'push 0xfa0'),
    ('seg_1B55_01.asm', '06FE', 'call far 26C9:0A12'),
    ('seg_1B55_01.asm', '0703', 'call far 232A:099B'),
    ('seg_1B55_01.asm', '0708', 'mov di, 0xeaa'),
    ('seg_1B55_01.asm', '070B', 'push ds'),
    ('seg_1B55_01.asm', '070C', 'push di'),
    ('seg_1B55_01.asm', '070D', 'mov di, 0xeac'),
    ('seg_1B55_01.asm', '0710', 'push ds'),
    ('seg_1B55_01.asm', '0711', 'push di'),
    ('seg_1B55_01.asm', '0712', 'push 9'),
    ('seg_1B55_01.asm', '0714', 'push word ptr [bp - 2]'),
    ('seg_1B55_01.asm', '0717', 'call far 232A:0FD7'),
    ('seg_1B55_01.asm', '071C', 'cmp byte ptr [0xde88], 2'),
    ('seg_1B55_01.asm', '0721', 'jne 0x729'),
    ('seg_1B55_01.asm', '0723', 'push bp'),
    ('seg_1B55_01.asm', '0724', 'call 0x50b'),
    ('seg_1B55_01.asm', '0727', 'jmp 0x72c'),
    ('seg_1B55_01.asm', '0729', 'jmp 0x622'),
    ('seg_1B55_01.asm', '072C', 'leave'),
    ('seg_1B55_01.asm', '072D', 'ret 2'),
    ('seg_232A_01.asm', '0203', 'push bp'),
    ('seg_232A_01.asm', '0204', 'mov bp, sp'),
    ('seg_232A_01.asm', '0206', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_01.asm', '0209', 'shl ax, 1'),
    ('seg_232A_01.asm', '020B', 'mov dx, ax'),
    ('seg_232A_01.asm', '020D', 'imul ax, word ptr [bp + 0xa], 0xa0'),
    ('seg_232A_01.asm', '0212', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '0216', 'add di, ax'),
    ('seg_232A_01.asm', '0218', 'add di, dx'),
    ('seg_232A_01.asm', '021A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '021E', 'push es'),
    ('seg_232A_01.asm', '021F', 'push di'),
    ('seg_232A_01.asm', '0220', 'push 0x70'),
    ('seg_232A_01.asm', '0222', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '0225', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '022A', 'leave'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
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
    ('seg_232A_02.asm', '0FB6', 'push bp'),
    ('seg_232A_02.asm', '0FB7', 'mov bp, sp'),
    ('seg_232A_02.asm', '0FB9', 'mov al, byte ptr [bp + 8]'),
    ('seg_232A_02.asm', '0FBC', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FBF', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0FC3', 'mov byte ptr es:[di], al'),
    ('seg_232A_02.asm', '0FC6', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FC9', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FCC', 'les di, ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0FD0', 'mov word ptr es:[di], ax'),
    ('seg_232A_02.asm', '0FD3', 'leave'),
    ('seg_232A_02.asm', '0FD4', 'ret 6'),
    ('seg_232A_02.asm', '0FD7', 'enter 2, 0'),
    ('seg_232A_02.asm', '0FDB', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FDE', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0FE1', 'xor ah, ah'),
    ('seg_232A_02.asm', '0FE3', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '0FE6', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '0FE9', 'dec ax'),
    ('seg_232A_02.asm', '0FEA', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_02.asm', '0FED', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0FF0', 'cmp al, 6'),
    ('seg_232A_02.asm', '0FF2', 'jne 0x1034'),
    ('seg_232A_02.asm', '0FF4', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '0FF7', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FFA', 'jae 0x1031'),
    ('seg_232A_02.asm', '0FFC', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FFF', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1002', 'xor ah, ah'),
    ('seg_232A_02.asm', '1004', 'cmp ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1007', 'jne 0x101d'),
    ('seg_232A_02.asm', '1009', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '100C', 'xor ah, ah'),
    ('seg_232A_02.asm', '100E', 'push ax'),
    ('seg_232A_02.asm', '100F', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1012', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1015', 'inc ax'),
    ('seg_232A_02.asm', '1016', 'push ax'),
    ('seg_232A_02.asm', '1017', 'push bp'),
    ('seg_232A_02.asm', '1018', 'call 0xfb6'),
    ('seg_232A_02.asm', '101B', 'jmp 0x1031'),
    ('seg_232A_02.asm', '101D', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1020', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1023', 'xor ah, ah'),
    ('seg_232A_02.asm', '1025', 'inc ax'),
    ('seg_232A_02.asm', '1026', 'push ax'),
    ('seg_232A_02.asm', '1027', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '102A', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '102D', 'push bp'),
    ('seg_232A_02.asm', '102E', 'call 0xfb6'),
    ('seg_232A_02.asm', '1031', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1034', 'cmp al, 5'),
    ('seg_232A_02.asm', '1036', 'jne 0x1072'),
    ('seg_232A_02.asm', '1038', 'cmp word ptr [bp - 2], 1'),
    ('seg_232A_02.asm', '103C', 'jbe 0x106f'),
    ('seg_232A_02.asm', '103E', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1041', 'cmp byte ptr es:[di], 1'),
    ('seg_232A_02.asm', '1045', 'jne 0x105b'),
    ('seg_232A_02.asm', '1047', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '104A', 'xor ah, ah'),
    ('seg_232A_02.asm', '104C', 'push ax'),
    ('seg_232A_02.asm', '104D', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1050', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1053', 'dec ax'),
    ('seg_232A_02.asm', '1054', 'push ax'),
    ('seg_232A_02.asm', '1055', 'push bp'),
    ('seg_232A_02.asm', '1056', 'call 0xfb6'),
    ('seg_232A_02.asm', '1059', 'jmp 0x106f'),
    ('seg_232A_02.asm', '105B', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '105E', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1061', 'xor ah, ah'),
    ('seg_232A_02.asm', '1063', 'dec ax'),
    ('seg_232A_02.asm', '1064', 'push ax'),
    ('seg_232A_02.asm', '1065', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1068', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '106B', 'push bp'),
    ('seg_232A_02.asm', '106C', 'call 0xfb6'),
    ('seg_232A_02.asm', '106F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1072', 'cmp al, 0xb'),
    ('seg_232A_02.asm', '1074', 'jne 0x10c1'),
    ('seg_232A_02.asm', '1076', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1079', 'cmp word ptr es:[di], 1'),
    ('seg_232A_02.asm', '107D', 'jbe 0x10b2'),
    ('seg_232A_02.asm', '107F', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1082', 'inc ax'),
    ('seg_232A_02.asm', '1083', 'cmp ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1086', 'ja 0x10a1'),
    ('seg_232A_02.asm', '1088', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '108B', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '108E', 'xor ah, ah'),
    ('seg_232A_02.asm', '1090', 'push ax'),
    ('seg_232A_02.asm', '1091', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1094', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1097', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '109A', 'push ax'),
    ('seg_232A_02.asm', '109B', 'push bp'),
    ('seg_232A_02.asm', '109C', 'call 0xfb6'),
    ('seg_232A_02.asm', '109F', 'jmp 0x10b0'),
    ('seg_232A_02.asm', '10A1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10A4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10A7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10A9', 'push ax'),
    ('seg_232A_02.asm', '10AA', 'push 1'),
    ('seg_232A_02.asm', '10AC', 'push bp'),
    ('seg_232A_02.asm', '10AD', 'call 0xfb6'),
    ('seg_232A_02.asm', '10B0', 'jmp 0x10be'),
    ('seg_232A_02.asm', '10B2', 'push 1'),
    ('seg_232A_02.asm', '10B4', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10B7', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '10BA', 'push bp'),
    ('seg_232A_02.asm', '10BB', 'call 0xfb6'),
    ('seg_232A_02.asm', '10BE', 'jmp 0x1186'),
    ('seg_232A_02.asm', '10C1', 'cmp al, 0xc'),
    ('seg_232A_02.asm', '10C3', 'jne 0x1131'),
    ('seg_232A_02.asm', '10C5', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10C8', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10CB', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10CE', 'dec ax'),
    ('seg_232A_02.asm', '10CF', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10D2', 'jae 0x1111'),
    ('seg_232A_02.asm', '10D4', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10D7', 'shl ax, 1'),
    ('seg_232A_02.asm', '10D9', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10DC', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10DF', 'ja 0x10fa'),
    ('seg_232A_02.asm', '10E1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10E4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10E7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10E9', 'push ax'),
    ('seg_232A_02.asm', '10EA', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10ED', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10F0', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10F3', 'push ax'),
    ('seg_232A_02.asm', '10F4', 'push bp'),
    ('seg_232A_02.asm', '10F5', 'call 0xfb6'),
    ('seg_232A_02.asm', '10F8', 'jmp 0x110f'),
    ('seg_232A_02.asm', '10FA', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10FD', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1100', 'xor ah, ah'),
    ('seg_232A_02.asm', '1102', 'push ax'),
    ('seg_232A_02.asm', '1103', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1106', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1109', 'inc ax'),
    ('seg_232A_02.asm', '110A', 'push ax'),
    ('seg_232A_02.asm', '110B', 'push bp'),
    ('seg_232A_02.asm', '110C', 'call 0xfb6'),
    ('seg_232A_02.asm', '110F', 'jmp 0x112f'),
    ('seg_232A_02.asm', '1111', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1114', 'xor dx, dx'),
    ('seg_232A_02.asm', '1116', 'push dx'),
    ('seg_232A_02.asm', '1117', 'push ax'),
    ('seg_232A_02.asm', '1118', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '111B', 'xor dx, dx'),
    ('seg_232A_02.asm', '111D', 'push dx'),
    ('seg_232A_02.asm', '111E', 'push ax'),
    ('seg_232A_02.asm', '111F', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1124', 'push ax'),
    ('seg_232A_02.asm', '1125', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1128', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '112B', 'push bp'),
    ('seg_232A_02.asm', '112C', 'call 0xfb6'),
    ('seg_232A_02.asm', '112F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1131', 'cmp al, 9'),
    ('seg_232A_02.asm', '1133', 'jne 0x113f'),
    ('seg_232A_02.asm', '1135', 'push 1'),
    ('seg_232A_02.asm', '1137', 'push 1'),
    ('seg_232A_02.asm', '1139', 'push bp'),
    ('seg_232A_02.asm', '113A', 'call 0xfb6'),
    ('seg_232A_02.asm', '113D', 'jmp 0x1186'),
    ('seg_232A_02.asm', '113F', 'cmp al, 0xa'),
    ('seg_232A_02.asm', '1141', 'jne 0x1186'),
    ('seg_232A_02.asm', '1143', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1146', 'xor dx, dx'),
    ('seg_232A_02.asm', '1148', 'push dx'),
    ('seg_232A_02.asm', '1149', 'push ax'),
    ('seg_232A_02.asm', '114A', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '114D', 'xor dx, dx'),
    ('seg_232A_02.asm', '114F', 'push dx'),
    ('seg_232A_02.asm', '1150', 'push ax'),
    ('seg_232A_02.asm', '1151', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1156', 'push ax'),
    ('seg_232A_02.asm', '1157', 'push 0'),
    ('seg_232A_02.asm', '1159', 'push 1'),
    ('seg_232A_02.asm', '115B', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '115E', 'xor dx, dx'),
    ('seg_232A_02.asm', '1160', 'mov cx, ax'),
    ('seg_232A_02.asm', '1162', 'mov bx, dx'),
    ('seg_232A_02.asm', '1164', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1167', 'xor dx, dx'),
    ('seg_232A_02.asm', '1169', 'not dx'),
    ('seg_232A_02.asm', '116B', 'neg ax'),
    ('seg_232A_02.asm', '116D', 'sbb dx, -1'),
    ('seg_232A_02.asm', '1170', 'add ax, 1'),
    ('seg_232A_02.asm', '1173', 'adc dx, 0'),
    ('seg_232A_02.asm', '1176', 'add ax, cx'),
    ('seg_232A_02.asm', '1178', 'adc dx, bx'),
    ('seg_232A_02.asm', '117A', 'push dx'),
    ('seg_232A_02.asm', '117B', 'push ax'),
    ('seg_232A_02.asm', '117C', 'call far 24BC:04C0'),
    ('seg_232A_02.asm', '1181', 'push ax'),
    ('seg_232A_02.asm', '1182', 'push bp'),
    ('seg_232A_02.asm', '1183', 'call 0xfb6'),
    ('seg_232A_02.asm', '1186', 'leave'),
    ('seg_232A_02.asm', '1187', 'retf 0xc'),
    ('seg_232A_02.asm', '1208', 'push bp'),
    ('seg_232A_02.asm', '1209', 'mov bp, sp'),
    ('seg_232A_02.asm', '120B', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '120E', 'push es'),
    ('seg_232A_02.asm', '120F', 'push di'),
    ('seg_232A_02.asm', '1210', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1213', 'call far 24BC:11E1'),
    ('seg_232A_02.asm', '1218', 'leave'),
    ('seg_232A_02.asm', '1219', 'retf 6'),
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
    ('seg_24BC_01.asm', '005A', 'enter 0x100, 0'),
    ('seg_24BC_01.asm', '005E', 'mov bx, ss'),
    ('seg_24BC_01.asm', '0060', 'mov es, bx'),
    ('seg_24BC_01.asm', '0062', 'mov bx, ds'),
    ('seg_24BC_01.asm', '0064', 'cld'),
    ('seg_24BC_01.asm', '0065', 'lea di, [bp - 0x100]'),
    ('seg_24BC_01.asm', '0069', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '006C', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '006D', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '006E', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '006F', 'xor ch, ch'),
    ('seg_24BC_01.asm', '0071', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '0073', 'mov ds, bx'),
    ('seg_24BC_01.asm', '0075', 'push ds'),
    ('seg_24BC_01.asm', '0076', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0079', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '007C', 'cld'),
    ('seg_24BC_01.asm', '007D', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '007E', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '007F', 'mov cl, al'),
    ('seg_24BC_01.asm', '0081', 'xor ch, ch'),
    ('seg_24BC_01.asm', '0083', 'jcxz 0x93'),
    ('seg_24BC_01.asm', '0085', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0086', 'cmp al, 0x61'),
    ('seg_24BC_01.asm', '0088', 'jb 0x90'),
    ('seg_24BC_01.asm', '008A', 'cmp al, 0x7a'),
    ('seg_24BC_01.asm', '008C', 'ja 0x90'),
    ('seg_24BC_01.asm', '008E', 'sub al, 0x20'),
    ('seg_24BC_01.asm', '0090', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0091', 'loop 0x85'),
    ('seg_24BC_01.asm', '0093', 'pop ds'),
    ('seg_24BC_01.asm', '0094', 'leave'),
    ('seg_24BC_01.asm', '0095', 'retf 4'),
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
    ('seg_24BC_01.asm', '0277', 'push bp'),
    ('seg_24BC_01.asm', '0278', 'mov bp, sp'),
    ('seg_24BC_01.asm', '027A', 'push ds'),
    ('seg_24BC_01.asm', '027B', 'lds si, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '027F', 'les di, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0283', 'cld'),
    ('seg_24BC_01.asm', '0284', 'xor cx, cx'),
    ('seg_24BC_01.asm', '0286', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0287', 'mov cl, al'),
    ('seg_24BC_01.asm', '0289', 'jcxz 0x28f'),
    ('seg_24BC_01.asm', '028B', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '028C', 'inc di'),
    ('seg_24BC_01.asm', '028D', 'loop 0x28b'),
    ('seg_24BC_01.asm', '028F', 'pop ds'),
    ('seg_24BC_01.asm', '0290', 'leave'),
    ('seg_24BC_01.asm', '0291', 'retf 8'),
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
    ('seg_26B8_01.asm', '0000', 'push bp'),
    ('seg_26B8_01.asm', '0001', 'mov bp, sp'),
    ('seg_26B8_01.asm', '0003', 'sub sp, 0x50'),
    ('seg_26B8_01.asm', '0006', 'push ds'),
    ('seg_26B8_01.asm', '0007', 'lds si, ptr [bp + 0xc]'),
    ('seg_26B8_01.asm', '000A', 'lea di, [bp - 0x50]'),
    ('seg_26B8_01.asm', '000D', 'push ss'),
    ('seg_26B8_01.asm', '000E', 'pop es'),
    ('seg_26B8_01.asm', '000F', 'cld'),
    ('seg_26B8_01.asm', '0010', 'lodsb al, byte ptr [si]'),
    ('seg_26B8_01.asm', '0011', 'cmp al, 0x4f'),
    ('seg_26B8_01.asm', '0013', 'jb 0x17'),
    ('seg_26B8_01.asm', '0015', 'mov al, 0x4f'),
    ('seg_26B8_01.asm', '0017', 'cwde'),
    ('seg_26B8_01.asm', '0018', 'xchg cx, ax'),
    ('seg_26B8_01.asm', '0019', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26B8_01.asm', '001B', 'xor al, al'),
    ('seg_26B8_01.asm', '001D', 'stosb byte ptr es:[di], al'),
    ('seg_26B8_01.asm', '001E', 'lds dx, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0021', 'mov ah, 0x1a'),
    ('seg_26B8_01.asm', '0023', 'int 0x21   ; INT 21h AH=1A set DTA'),
    ('seg_26B8_01.asm', '0025', 'lea dx, [bp - 0x50]'),
    ('seg_26B8_01.asm', '0028', 'push ss'),
    ('seg_26B8_01.asm', '0029', 'pop ds'),
    ('seg_26B8_01.asm', '002A', 'mov cx, word ptr [bp + 0xa]'),
    ('seg_26B8_01.asm', '002D', 'mov ah, 0x4e'),
    ('seg_26B8_01.asm', '002F', 'int 0x21   ; INT 21h AH=4E find first'),
    ('seg_26B8_01.asm', '0031', 'pop ds'),
    ('seg_26B8_01.asm', '0032', 'les di, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0035', 'call 0x58'),
    ('seg_26B8_01.asm', '0038', 'mov sp, bp'),
    ('seg_26B8_01.asm', '003A', 'pop bp'),
    ('seg_26B8_01.asm', '003B', 'retf 0xa'),
    ('seg_26B8_01.asm', '003E', 'push bp'),
    ('seg_26B8_01.asm', '003F', 'mov bp, sp'),
    ('seg_26B8_01.asm', '0041', 'push ds'),
    ('seg_26B8_01.asm', '0042', 'lds dx, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0045', 'mov ah, 0x1a'),
    ('seg_26B8_01.asm', '0047', 'int 0x21   ; INT 21h AH=1A set DTA'),
    ('seg_26B8_01.asm', '0049', 'pop ds'),
    ('seg_26B8_01.asm', '004A', 'mov ah, 0x4f'),
    ('seg_26B8_01.asm', '004C', 'int 0x21   ; INT 21h AH=4F find next'),
    ('seg_26B8_01.asm', '004E', 'les di, ptr [bp + 6]'),
    ('seg_26B8_01.asm', '0051', 'call 0x58'),
    ('seg_26B8_01.asm', '0054', 'pop bp'),
    ('seg_26B8_01.asm', '0055', 'retf 4'),
    ('seg_26B8_01.asm', '0058', 'jb 0x78'),
    ('seg_26B8_01.asm', '005A', 'add di, 0x1e'),
    ('seg_26B8_01.asm', '005D', 'push ds'),
    ('seg_26B8_01.asm', '005E', 'push es'),
    ('seg_26B8_01.asm', '005F', 'pop ds'),
    ('seg_26B8_01.asm', '0060', 'xor al, al'),
    ('seg_26B8_01.asm', '0062', 'mov cx, 0x100'),
    ('seg_26B8_01.asm', '0065', 'cld'),
    ('seg_26B8_01.asm', '0066', 'repne scasb al, byte ptr es:[di]'),
    ('seg_26B8_01.asm', '0068', 'not cl'),
    ('seg_26B8_01.asm', '006A', 'mov al, cl'),
    ('seg_26B8_01.asm', '006C', 'dec di'),
    ('seg_26B8_01.asm', '006D', 'mov si, di'),
    ('seg_26B8_01.asm', '006F', 'dec si'),
    ('seg_26B8_01.asm', '0070', 'std'),
    ('seg_26B8_01.asm', '0071', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26B8_01.asm', '0073', 'stosb byte ptr es:[di], al'),
    ('seg_26B8_01.asm', '0074', 'cld'),
    ('seg_26B8_01.asm', '0075', 'pop ds'),
    ('seg_26B8_01.asm', '0076', 'xor ax, ax'),
    ('seg_26B8_01.asm', '0078', 'mov word ptr [0xf924], ax'),
    ('seg_26B8_01.asm', '007B', 'ret'),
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
    ('seg_26C9_02.asm', '0CFB', 'push bp'),
    ('seg_26C9_02.asm', '0CFC', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0CFE', 'sub sp, 0x200'),
    ('seg_26C9_02.asm', '0D02', 'cmp word ptr [bp + 6], 0'),
    ('seg_26C9_02.asm', '0D06', 'jle 0xd64'),
    ('seg_26C9_02.asm', '0D08', 'cmp word ptr [bp + 8], 0'),
    ('seg_26C9_02.asm', '0D0C', 'jle 0xd64'),
    ('seg_26C9_02.asm', '0D0E', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_26C9_02.asm', '0D13', 'jg 0xd64'),
    ('seg_26C9_02.asm', '0D15', 'cmp word ptr [bp + 6], 0xff'),
    ('seg_26C9_02.asm', '0D1A', 'jle 0xd21'),
    ('seg_26C9_02.asm', '0D1C', 'mov word ptr [bp + 6], 0xff'),
    ('seg_26C9_02.asm', '0D21', 'lea di, [bp - 0x100]'),
    ('seg_26C9_02.asm', '0D25', 'push ss'),
    ('seg_26C9_02.asm', '0D26', 'push di'),
    ('seg_26C9_02.asm', '0D27', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D2A', 'push es'),
    ('seg_26C9_02.asm', '0D2B', 'push di'),
    ('seg_26C9_02.asm', '0D2C', 'mov ax, 1'),
    ('seg_26C9_02.asm', '0D2F', 'push ax'),
    ('seg_26C9_02.asm', '0D30', 'mov ax, word ptr [bp + 8]'),
    ('seg_26C9_02.asm', '0D33', 'dec ax'),
    ('seg_26C9_02.asm', '0D34', 'push ax'),
    ('seg_26C9_02.asm', '0D35', 'push cs'),
    ('seg_26C9_02.asm', '0D36', 'call 0xb91'),
    ('seg_26C9_02.asm', '0D39', 'lea di, [bp - 0x200]'),
    ('seg_26C9_02.asm', '0D3D', 'push ss'),
    ('seg_26C9_02.asm', '0D3E', 'push di'),
    ('seg_26C9_02.asm', '0D3F', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D42', 'push es'),
    ('seg_26C9_02.asm', '0D43', 'push di'),
    ('seg_26C9_02.asm', '0D44', 'mov ax, word ptr [bp + 8]'),
    ('seg_26C9_02.asm', '0D47', 'add ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0D4A', 'push ax'),
    ('seg_26C9_02.asm', '0D4B', 'mov ax, 0xff'),
    ('seg_26C9_02.asm', '0D4E', 'push ax'),
    ('seg_26C9_02.asm', '0D4F', 'push cs'),
    ('seg_26C9_02.asm', '0D50', 'call 0xb91'),
    ('seg_26C9_02.asm', '0D53', 'push cs'),
    ('seg_26C9_02.asm', '0D54', 'call 0xbd2'),
    ('seg_26C9_02.asm', '0D57', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D5A', 'push es'),
    ('seg_26C9_02.asm', '0D5B', 'push di'),
    ('seg_26C9_02.asm', '0D5C', 'mov ax, 0xff'),
    ('seg_26C9_02.asm', '0D5F', 'push ax'),
    ('seg_26C9_02.asm', '0D60', 'push cs'),
    ('seg_26C9_02.asm', '0D61', 'call 0xb6d'),
    ('seg_26C9_02.asm', '0D64', 'mov sp, bp'),
    ('seg_26C9_02.asm', '0D66', 'pop bp'),
    ('seg_26C9_02.asm', '0D67', 'retf 8'),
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
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_1B55_01.asm', '00BF', "db 01 30 ; .0"),
    ('seg_1B55_01.asm', '012C', "pstr 'TRIA'"),
    ('seg_1B55_01.asm', '0131', "db 01 2E 01 20 01 2D ; ... .-"),
    ('seg_1B55_01.asm', '0137', "pstr '.DAT'"),
    ('seg_1B55_01.asm', '059F', "pstr 'Finding data files...'"),
    ('seg_1B55_01.asm', '05B5', "pstr '*.DAT'"),
    ('seg_1B55_01.asm', '05BB', "pstr 'Cannot find any data files'"),
    ('seg_1B55_01.asm', '05D6', "db 01 2F ; ./"),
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
ROWS = 9                                        # 06FD ... 0714, 0494: the list shows 9 files (232A:0FD7(n, 9, ...))
MAX_FILES = 0x28                                # 0580: the finder stops at 40 files
NAME_COL, SEASON_COL = 27, 36                   # 066A ... 067F, 06C5: the cells (0-based) of the 1-based columns 0x1C and 0x25
FIRST_ROW = 14                                  # 0631: the 0-based row of the first file (the counter starts at 0xE, 1-based, and is raised before each row)
BAR_COL, BAR_WIDTH = 26, 18                     # 06E6 ... 06EA: 232A:0203(row, 0x1B, 0x12): the 18 cells from the 1-based column 27
NAME_ATTR, SEASON_ATTR, BAR_ATTR = 0x1F, 0x17, 0x70      # 065F, 0684: the attributes the two texts are drawn in; 0203: the bar
DOWN, UP, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 6, 5, 9, 0xA, 0xB, 0xC, 2, 1
LIST_MASK = '*.DAT'                             # 05B5: the pattern the finder searches
FIRST_SEL, FIRST_TOP = DS[0xEAA], int.from_bytes(bytes(DS[0xEAC + i] for i in range(2)), 'little')       # the first selection and the first listed file: DS:0EAA, DS:0EAC
STEM_ODD = {2: 'TRIA'}                          # 0140 ... 0153: the stem of the country 2 is the text at cs:012C
COUNTRY_AT, COUNTRY_SIZE = 0x9A2C, 16           # 0160 ... 016E: the record of the country byte
FILES = (('ENGL-94.DAT', 9, 1994), ('ENGL-95.DAT', 9, 1995), ('ITAL-94.DAT', 16, 1994), ('SCOT-94.DAT', 25, 1994))      # the four files of the committed sessions: the name, the country and the year of its first bytes (F03 R01, R02)


def pstr(addr):
    return bytes(DS[addr + 1 + i] for i in range(DS[addr])).decode('latin1')


def country_name(country):
    """0160 ... 0170, 0667 ... 067F: the pstr of the 16-byte record of the country byte."""
    return pstr(COUNTRY_AT + COUNTRY_SIZE * country)


def two_digits(year):
    """1B55:00C1: the year modulo 100 as text, with a 0 in front of a single digit."""
    s = str(year % 100)
    return '0' + s if len(s) == 1 else s


def season_text(year):
    """06B4 ... 06BC: the year less one as a number, a slash and the two digits (a word: one less than 0 is 65535)."""
    return str((year - 1) & 0xFFFF) + '/' + two_digits(year)


def file_name(country, year):
    """1B55:013C: the file the choice loads. The country's name in capitals (24BC:005A), the points turned to blanks and the blanks deleted, padded with minus signs to 4 letters; the 5th character is a minus sign; then the two digits of the year and .DAT."""
    if country == 2:
        s = STEM_ODD[2]
    else:
        s = country_name(country).upper()
        s = s.replace('.', ' ').replace(' ', '')
    return (s + '----')[:4] + '-' + two_digits(year) + '.DAT'


def find_files(found):
    """0541, 04BB: the files the search finds, in the order it returns them (the directory's), at most 40: (country, year) of each file whose first three bytes can be read; `found` is [(the name, the first 3 bytes or None)]."""
    out = []
    for _, head in found:
        if len(out) >= MAX_FILES:
            break
        if head is not None and len(head) >= 3:
            out.append((head[0], head[1] | head[2] << 8))
    return out


def move(sel, top, n, key, rows=ROWS):
    """232A:0FD7: the selection (the row in the window, from 1) and the first listed file (from 1) after a key, of n files."""
    here = sel + top - 1
    if key == DOWN:
        if here < n:
            return (sel, top + 1) if sel == rows else (sel + 1, top)
    elif key == UP:
        if here > 1:
            return (sel, top - 1) if sel == 1 else (sel - 1, top)
    elif key == PGUP:
        if top <= 1:
            return 1, top
        return sel, max(1, top - rows)                 # 108B ... 109C: the window of 9 back, or the first file
    elif key == PGDN:
        if top + rows - 1 >= n:
            return min(n, rows), top
        return sel, min(top + rows, n - rows + 1)      # 10D4 ... 110C: the window of 9 on, or the last window
    elif key == HOME:
        return 1, 1
    elif key == END:
        return min(rows, n), max(1, n - rows + 1)
    return sel, top


class SeasonList:
    def __init__(self, files, sel=FIRST_SEL, top=FIRST_TOP):
        self.files = list(files)[:MAX_FILES]
        self.n = len(self.files)
        self.sel, self.top = sel, top

    def press(self, code):
        """The loop of 1B55:05D8: the key moves the selection (232A:0FD7); the code 2 ends the list; no other key does."""
        if code == RETURN:
            return True
        self.sel, self.top = move(self.sel, self.top, self.n, code)
        return False

    def chosen(self):
        """050B: the file of the row sel + top - 1."""
        return self.files[self.sel + self.top - 2]

    def window(self):
        """0631 ... 06D8: the files drawn, from the first listed file, at most 9."""
        return [self.files[i - 1] for i in range(self.top, self.top + ROWS) if i <= self.n]

    def row_text(self, k):
        """The text of the cells 26 ... 43 of the k-th drawn row: the country (at its column) with the season written over it."""
        country, year = self.window()[k]
        cells = [' '] * SCREEN_COLS
        for i, ch in enumerate(country_name(country)):
            cells[NAME_COL + i] = ch
        for i, ch in enumerate(season_text(year)):
            cells[SEASON_COL + i] = ch
        return cells


def template_rows():
    return [r.ljust(SCREEN_COLS) for r in T236.stored(0x6AE8)]


def screen(lst):
    """05D8's drawing: the title screen (DS:6AE8) with DS:8238 over it, then the rows of the window; the bar is only an attribute."""
    lines = [list(r) for r in template_rows()]
    for r, row in enumerate(T236.stored(0x8238)):
        for c, ch in enumerate(row):
            if ch != ' ':
                lines[r][c] = ch
    for k in range(len(lst.window())):
        cells = lst.row_text(k)
        row = FIRST_ROW + k
        for c, ch in enumerate(cells):
            if ch != ' ':
                lines[row][c] = ch
    return [''.join(r).rstrip() for r in lines]


def highlighted(lst):
    """0203 over the row sel + 14 (1-based): [the 0-based row, the text of the 18 cells]."""
    k = lst.sel - 1
    row = FIRST_ROW + k
    if k >= len(lst.window()):
        return [[row, '']]
    return [[row, ''.join(lst.row_text(k)[BAR_COL:BAR_COL + BAR_WIDTH]).strip()]]


def is_list(lines):
    return len(lines) == SCREEN_ROWS and any('to select' in l for l in lines) and any('starting season' in l for l in lines)


def new_list():
    return SeasonList([(c, y) for _, c, y in FILES])


def apply_keys(lst, keys):
    done = False
    for name in keys:
        done = lst.press(T236.code_of(name))
        if done:
            break
    return done


def first_club(lines):
    """The club in the title of the first club browser screen."""
    return T236.club_of(lines)


def browser_list(lines):
    """(the division's name in the box on the left, the clubs it lists) of a club browser screen: the rows 4 ... of the box, a club's name over a dashed field."""
    names = []
    for row in lines[4:]:
        if not row.startswith('│'):
            break
        names.append(row[2:17].rstrip('-').rstrip())
    return lines[2].split('│')[1].strip(), names


def browser(lines):
    return len(lines) == SCREEN_ROWS and lines[0].lstrip().startswith('┌─') and 'FIRST TEAM' in lines[0]


SEASON_ON = re.compile(r'SEASON\s+(\d{4}/\d{2})')


def walk(steps):
    """One session: [{'path', 'screens': [(path, the drawing is the model's, the highlighted row is)], 'ended', 'chosen', 'season', 'club'}]."""
    found, lst, current = [], None, None
    for i, (path, st) in enumerate(steps):
        lines = st['text'].split('\n')
        if is_list(lines):
            if lst is None:
                lst = new_list()
                current = {'path': path, 'screens': []}
                found.append(current)
            else:
                if apply_keys(lst, st['keys']):
                    current['early'] = True
            current['screens'].append((path, screen(lst) == [l.rstrip() for l in lines], st.get('highlighted') == highlighted(lst)))
        elif lst is not None:
            current['ended'] = apply_keys(lst, st['keys'])
            current['chosen'] = lst.chosen()
            season = club = shown = None
            for _, s in steps[i:]:
                text = s['text']
                if season is None and SEASON_ON.search(text):
                    season = SEASON_ON.search(text).group(1)
                ls = text.split('\n')
                if club is None and browser(ls):
                    club, shown = first_club(ls), browser_list(ls)
            current['season'], current['club'], current['list'] = season, club, shown
            lst = None
    return found


DIVISION_NAMES_AT, DIVISION_SIZE = 6, 16       # F03 R05: the 7 division names, string[15]
CLUB_COUNTRY_AT = 2934                          # F03 R07: one byte per club: its country


def league_files():
    """(name, the header's (country, year), the second division name, the clubs of the file's own country) of each *.DAT file under .cache, in name order; [] without them."""
    out = []
    folder = ROOT / '.cache/One-Nil96'
    if not folder.exists():
        return out
    for path in sorted(folder.glob('*.DAT')):
        data = path.read_bytes()
        league = T236.WORLD.League(data)
        at = DIVISION_NAMES_AT + DIVISION_SIZE
        top = data[at + 1:at + 1 + data[at]].decode('latin1')
        own = {league.club_name(k) for k in range(1, 177) if data[CLUB_COUNTRY_AT + k - 1] == data[0]}
        out.append((path.name, (data[0], data[1] | data[2] << 8), top, own))
    return out


def invariants(sessions_, files=()):
    """(the counts, the failures) of the committed sessions: every list screen and its bar are the model's; the choice shows its season and its league."""
    c, bad = collections.Counter(), []
    by_name = {n: (hd, top, own) for n, hd, top, own in files}
    for folder, steps in sessions_:
        for lst in walk(steps):
            c['lists'] += 1
            for path, drawn, bar in lst['screens']:
                c['list screens'] += 1
                c['screens drawn'] += drawn
                c['bars right'] += bar
                if not drawn or not bar:
                    bad.append((path, drawn, bar))
            if lst.get('early') or lst.get('ended') is not True:
                bad.append((folder, 'not ended by Return'))
                continue
            name, country, year = FILES[[(cc, yy) for _, cc, yy in FILES].index(lst['chosen'])]
            c['chosen ' + name] += 1
            if lst['season'] is None:
                c['seasons not shown'] += 1
            elif lst['season'] != season_text(year):
                bad.append((folder, 'season', lst['season'], season_text(year)))
            else:
                c['seasons shown'] += 1
            if lst['club'] is None:
                c['browsers not shown'] += 1
                continue
            title, names = lst['list']
            c['browsers shown'] += 1
            if names[:1] != [lst['club']]:
                bad.append((folder, 'club', lst['club']))
            if by_name:
                _, top, own = by_name[name]
                if title != top or not names or any(n not in own for n in names):
                    bad.append((folder, 'browser', title, name))
                else:
                    c['browsers of the file'] += 1
    return dict(sorted(c.items())), bad


def header_counts(files):
    """(the counts, the failures) of the league files: the header of each file is its row, the file name is the one 013C builds."""
    c, bad = collections.Counter(), []
    names = [f[0] for f in files]
    if names != [n for n, _, _ in FILES]:
        bad.append(('files', names))
    for (name, (country, year), _, _), (want, cc, yy) in zip(files, FILES):
        c['files'] += 1
        if (country, year) != (cc, yy) or file_name(country, year) != name:
            bad.append((name, country, year))
        else:
            c['headers right'] += 1
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T237 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T237 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} tables')
    files = league_files()
    counts, bad = invariants(T236.sessions(), files)
    if bad or not counts:
        raise SystemExit(f'T237 FAILED: the committed screens contradict the rules: {bad[:5]}')
    of_files = counts.pop('browsers of the file', None)
    print(f'T237 screens ok: {counts}')
    headers, bad = header_counts(files) if files else ({}, [])
    if bad:
        raise SystemExit(f'T237 FAILED: the league files contradict the rows: {bad[:5]}')
    if headers:
        headers['browsers of the file'] = of_files
        print(f'T237 league files ok: {headers}')
    else:
        print('T237 league files skipped: none under .cache')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T237 FAILED: differs from the record')
    if RECORD.exists() and headers and json.loads(RECORD.read_text())['headers'] != headers:
        raise SystemExit('T237 FAILED: the league files differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not headers:
            raise SystemExit('--record needs the league files under .cache')
        RECORD.write_text(json.dumps({'task': 'T237', 'counts': counts, 'headers': headers}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
