#!/usr/bin/env python3
"""T212: the human manager's transfer log (1B55:6350 with the screen 0006:0C1E) and the squad bookkeeping of a purchase and a sale (01EF:09B2, 06E8:3943) (F209).

    python3 runs/T212/check.py --check       the listing and the label texts (committed), then (with .cache) the ten saves
    python3 runs/T212/check.py --record      write log-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F209 cites are present.
2. The texts (committed, the static data dump): the screen's words bought / sold (DS:0004) and from / to (DS:0014) are pinned.
3. The saves (private, .cache/saves; rule 14): in the ten saves of the season the human manager's log block `[DS:DCE2]` is a queue of 18-byte entries, newest first from entry 1 (entry 0 and
   the end empty), each later save's log is its predecessor's with the new sales put in front; each entry's fields are the rule's (the class byte, the id, the sold flag, the buyer's club
   which is the player's club now, the age and position bytes, the sale value which is the CASH FLOW value, the two value words which the club's best-player record of the same sale holds, the
   season and the week), and the human club's squad count falls by one at each sale. A changed shift length, entry offset or flag test is refused.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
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


T211 = _load(211)
T210, T205, T204 = T211.T210, T211.T205, T211.T204
T197, T193, T189 = T210.T197, T211.T193, T211.T189
DS, GAME, HUMAN = T189.DS, T189.GAME, T189.HUMAN
RECORD = HERE / 'log-r0001.json'

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_10.asm', '6308', 'enter 4, 0'),
    ('seg_1B55_10.asm', '630C', 'les di, ptr [bp + 8]'),
    ('seg_1B55_10.asm', '630F', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_10.asm', '6312', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_10.asm', '6315', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6318', 'les di, ptr [0xd7aa]'),
    ('seg_1B55_10.asm', '631C', 'add di, ax'),
    ('seg_1B55_10.asm', '631E', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_10.asm', '6321', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '6324', 'mov byte ptr es:[di + 4], al'),
    ('seg_1B55_10.asm', '6328', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '632B', 'mov word ptr es:[di], ax'),
    ('seg_1B55_10.asm', '632E', 'mov ax, word ptr [bp + 4]'),
    ('seg_1B55_10.asm', '6331', 'mov word ptr es:[di + 2], ax'),
    ('seg_1B55_10.asm', '6335', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6338', 'shl ax, 3'),
    ('seg_1B55_10.asm', '633B', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '633F', 'add di, ax'),
    ('seg_1B55_10.asm', '6341', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_10.asm', '6345', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '6348', 'mov byte ptr es:[di + 5], al'),
    ('seg_1B55_10.asm', '634C', 'leave'),
    ('seg_1B55_10.asm', '634D', 'ret 8'),
    ('seg_1B55_10.asm', '6350', 'enter 0xc, 0'),
    ('seg_1B55_10.asm', '6354', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1B55_10.asm', '6357', 'shl ax, 3'),
    ('seg_1B55_10.asm', '635A', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '635E', 'add di, ax'),
    ('seg_1B55_10.asm', '6360', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_10.asm', '6363', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_10.asm', '6366', 'imul ax, word ptr [bp + 0xc], 0xf'),
    ('seg_1B55_10.asm', '636A', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '636E', 'add di, ax'),
    ('seg_1B55_10.asm', '6370', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_10.asm', '6373', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_10.asm', '6376', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('seg_1B55_10.asm', '637B', 'les di, ptr [0xdce2]'),
    ('seg_1B55_10.asm', '637F', 'add di, ax'),
    ('seg_1B55_10.asm', '6381', 'add di, 0xdcc6'),
    ('seg_1B55_10.asm', '6385', 'push es'),
    ('seg_1B55_10.asm', '6386', 'push di'),
    ('seg_1B55_10.asm', '6387', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('seg_1B55_10.asm', '638C', 'les di, ptr [0xdce2]'),
    ('seg_1B55_10.asm', '6390', 'add di, ax'),
    ('seg_1B55_10.asm', '6392', 'add di, 0xdcd8'),
    ('seg_1B55_10.asm', '6396', 'push es'),
    ('seg_1B55_10.asm', '6397', 'push di'),
    ('seg_1B55_10.asm', '6398', 'push 0x2316'),
    ('seg_1B55_10.asm', '639B', 'call far 24BC:01C2'),
    ('seg_1B55_10.asm', '63A0', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('seg_1B55_10.asm', '63A5', 'les di, ptr [0xdce2]'),
    ('seg_1B55_10.asm', '63A9', 'add di, ax'),
    ('seg_1B55_10.asm', '63AB', 'add di, 0xdcd8'),
    ('seg_1B55_10.asm', '63AF', 'mov word ptr [bp - 0xc], di'),
    ('seg_1B55_10.asm', '63B2', 'mov word ptr [bp - 0xa], es'),
    ('seg_1B55_10.asm', '63B5', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1B55_10.asm', '63B8', 'les di, ptr [0xd7aa]'),
    ('seg_1B55_10.asm', '63BC', 'add di, ax'),
    ('seg_1B55_10.asm', '63BE', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_10.asm', '63C1', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '63C4', 'mov byte ptr es:[di], al'),
    ('seg_1B55_10.asm', '63C7', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1B55_10.asm', '63CA', 'mov word ptr es:[di + 1], ax'),
    ('seg_1B55_10.asm', '63CE', 'mov di, word ptr [bp + 8]'),
    ('seg_1B55_10.asm', '63D1', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_10.asm', '63D5', 'xor ah, ah'),
    ('seg_1B55_10.asm', '63D7', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_1B55_10.asm', '63DA', 'mov al, 0'),
    ('seg_1B55_10.asm', '63DC', 'jne 0x63df'),
    ('seg_1B55_10.asm', '63DE', 'inc ax'),
    ('seg_1B55_10.asm', '63DF', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '63E2', 'mov byte ptr es:[di + 3], al'),
    ('seg_1B55_10.asm', '63E6', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_10.asm', '63E9', 'mov byte ptr es:[di + 4], al'),
    ('seg_1B55_10.asm', '63ED', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '63F0', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_10.asm', '63F4', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '63F7', 'mov byte ptr es:[di + 5], al'),
    ('seg_1B55_10.asm', '63FB', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '63FE', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_10.asm', '6401', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '6404', 'mov word ptr es:[di + 0xb], ax'),
    ('seg_1B55_10.asm', '6408', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '640B', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '640F', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '6412', 'mov word ptr es:[di + 0xd], ax'),
    ('seg_1B55_10.asm', '6416', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '6419', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_10.asm', '641D', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '6420', 'mov byte ptr es:[di + 6], al'),
    ('seg_1B55_10.asm', '6424', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_10.asm', '6428', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_10.asm', '642C', 'xor ah, ah'),
    ('seg_1B55_10.asm', '642E', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '6431', 'mov word ptr es:[di + 0xf], ax'),
    ('seg_1B55_10.asm', '6435', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_10.asm', '6439', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_10.asm', '643C', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_10.asm', '643F', 'mov byte ptr es:[di + 0x11], al'),
    ('seg_1B55_10.asm', '6443', 'leave'),
    ('seg_1B55_10.asm', '6444', 'retf 8'),
    ('seg_1B55_10.asm', '648D', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_1B55_10.asm', '6491', 'je 0x64a3'),
    ('seg_1B55_10.asm', '6493', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '6496', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_10.asm', '6499', 'push word ptr [bp + 8]'),
    ('seg_1B55_10.asm', '649C', 'push word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '649F', 'push cs'),
    ('seg_1B55_10.asm', '64A0', 'call 0x6350'),
    ('seg_1B55_10.asm', '64A3', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_01EF_01.asm', '08A7', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '08AA', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '08AD', 'xor ah, ah'),
    ('seg_01EF_01.asm', '08AF', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '08B2', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '08B5', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '08B9', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '08BD', 'shl ax, 3'),
    ('seg_01EF_01.asm', '08C0', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '08C4', 'add di, ax'),
    ('seg_01EF_01.asm', '08C6', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '08C9', 'xor ah, ah'),
    ('seg_01EF_01.asm', '08CB', 'push ax'),
    ('seg_01EF_01.asm', '08CC', 'push 1'),
    ('seg_01EF_01.asm', '08CE', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '08D2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '08D6', 'xor ah, ah'),
    ('seg_01EF_01.asm', '08D8', 'push ax'),
    ('seg_01EF_01.asm', '08D9', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '08DC', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '08E0', 'shl ax, 3'),
    ('seg_01EF_01.asm', '08E3', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '08E7', 'add di, ax'),
    ('seg_01EF_01.asm', '08E9', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '08EC', 'xor ah, ah'),
    ('seg_01EF_01.asm', '08EE', 'push ax'),
    ('seg_01EF_01.asm', '08EF', 'call far 1B55:6447'),
    ('seg_01EF_01.asm', '08F4', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '08F7', 'mov cx, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '08FB', 'mov bx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '08FF', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0903', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0907', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0909', 'imul ax, ax, 0x5e'),
    ('seg_01EF_01.asm', '090C', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_01.asm', '0910', 'add di, ax'),
    ('seg_01EF_01.asm', '0912', 'add word ptr es:[di - 0x2c], cx'),
    ('seg_01EF_01.asm', '0916', 'adc word ptr es:[di - 0x2a], bx'),
    ('seg_01EF_01.asm', '091A', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '091D', 'mov cx, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '0921', 'mov bx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '0925', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0929', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '092D', 'xor ah, ah'),
    ('seg_01EF_01.asm', '092F', 'imul ax, ax, 0x233a'),
    ('seg_01EF_01.asm', '0933', 'les di, ptr [0xdce2]'),
    ('seg_01EF_01.asm', '0937', 'add di, ax'),
    ('seg_01EF_01.asm', '0939', 'mov word ptr es:[di - 0x2321], cx'),
    ('seg_01EF_01.asm', '093E', 'mov word ptr es:[di - 0x231f], bx'),
    ('seg_01EF_01.asm', '0943', 'cmp word ptr [bp - 4], 0'),
    ('seg_01EF_01.asm', '0947', 'je 0x9b2'),
    ('seg_01EF_01.asm', '0949', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '094C', 'mov cx, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '0950', 'mov bx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '0954', 'imul ax, word ptr [bp - 4], 0x5e'),
    ('seg_01EF_01.asm', '0958', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_01.asm', '095C', 'add di, ax'),
    ('seg_01EF_01.asm', '095E', 'add word ptr es:[di - 0x34], cx'),
    ('seg_01EF_01.asm', '0962', 'adc word ptr es:[di - 0x32], bx'),
    ('seg_01EF_01.asm', '0966', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0969', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '096D', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '0970', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0974', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0976', 'push ax'),
    ('seg_01EF_01.asm', '0977', 'push word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '097A', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '097E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0982', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0984', 'mov di, ax'),
    ('seg_01EF_01.asm', '0986', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '098A', 'xor ah, ah'),
    ('seg_01EF_01.asm', '098C', 'push ax'),
    ('seg_01EF_01.asm', '098D', 'call far 1B55:6350'),
    ('seg_01EF_01.asm', '0992', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0995', 'mov cx, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '0999', 'mov bx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '099D', 'imul ax, word ptr [bp - 4], 0x233a'),
    ('seg_01EF_01.asm', '09A2', 'les di, ptr [0xdce2]'),
    ('seg_01EF_01.asm', '09A6', 'add di, ax'),
    ('seg_01EF_01.asm', '09A8', 'mov word ptr es:[di - 0x2321], cx'),
    ('seg_01EF_01.asm', '09AD', 'mov word ptr es:[di - 0x231f], bx'),
    ('seg_01EF_01.asm', '09B2', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '09B6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '09BA', 'xor ah, ah'),
    ('seg_01EF_01.asm', '09BC', 'mov di, ax'),
    ('seg_01EF_01.asm', '09BE', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '09C2', 'xor ah, ah'),
    ('seg_01EF_01.asm', '09C4', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '09C7', 'imul ax, word ptr [bp - 8], 0x3e'),
    ('seg_01EF_01.asm', '09CB', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '09CF', 'add di, ax'),
    ('seg_01EF_01.asm', '09D1', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '09D5', 'push es'),
    ('seg_01EF_01.asm', '09D6', 'push di'),
    ('seg_01EF_01.asm', '09D7', 'call far 1B55:5CA9'),
    ('seg_01EF_01.asm', '09DC', 'or ax, ax'),
    ('seg_01EF_01.asm', '09DE', 'jbe 0xa17'),
    ('seg_01EF_01.asm', '09E0', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '09E3', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '09E7', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '09EA', 'imul ax, word ptr [bp - 8], 0x3e'),
    ('seg_01EF_01.asm', '09EE', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '09F2', 'add di, ax'),
    ('seg_01EF_01.asm', '09F4', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '09F8', 'push es'),
    ('seg_01EF_01.asm', '09F9', 'push di'),
    ('seg_01EF_01.asm', '09FA', 'call far 1B55:5CA9'),
    ('seg_01EF_01.asm', '09FF', 'push ax'),
    ('seg_01EF_01.asm', '0A00', 'imul ax, word ptr [bp - 8], 0x3e'),
    ('seg_01EF_01.asm', '0A04', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '0A08', 'add di, ax'),
    ('seg_01EF_01.asm', '0A0A', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '0A0E', 'push es'),
    ('seg_01EF_01.asm', '0A0F', 'push di'),
    ('seg_01EF_01.asm', '0A10', 'call far 06E8:2CEA'),
    ('seg_01EF_01.asm', '0A15', 'jmp 0xa5e'),
    ('seg_01EF_01.asm', '0A17', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0A1A', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0A1E', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0A21', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0A25', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0A29', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0A2B', 'imul ax, ax, 0x28'),
    ('seg_01EF_01.asm', '0A2E', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0A32', 'add di, ax'),
    ('seg_01EF_01.asm', '0A34', 'add di, 0x30'),
    ('seg_01EF_01.asm', '0A38', 'push es'),
    ('seg_01EF_01.asm', '0A39', 'push di'),
    ('seg_01EF_01.asm', '0A3A', 'call far 1B55:5CA9'),
    ('seg_01EF_01.asm', '0A3F', 'push ax'),
    ('seg_01EF_01.asm', '0A40', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0A44', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0A48', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0A4A', 'imul ax, ax, 0x28'),
    ('seg_01EF_01.asm', '0A4D', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0A51', 'add di, ax'),
    ('seg_01EF_01.asm', '0A53', 'add di, 0x30'),
    ('seg_01EF_01.asm', '0A57', 'push es'),
    ('seg_01EF_01.asm', '0A58', 'push di'),
    ('seg_01EF_01.asm', '0A59', 'call far 06E8:2CEA'),
    ('seg_01EF_01.asm', '0A5E', 'cmp word ptr [bp - 4], 0'),
    ('seg_01EF_01.asm', '0A62', 'jne 0xa76'),
    ('seg_01EF_01.asm', '0A64', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0A67', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0A6B', 'push word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0A6E', 'call far 06E8:2DC6'),
    ('seg_01EF_01.asm', '0A73', 'jmp 0xb12'),
    ('seg_01EF_01.asm', '0A76', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '0A79', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0A7D', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0A7F', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '0A82', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '0A86', 'add di, ax'),
    ('seg_01EF_01.asm', '0A88', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '0A8C', 'mov word ptr [bp - 0x10], di'),
    ('seg_01EF_01.asm', '0A8F', 'mov word ptr [bp - 0xe], es'),
    ('seg_01EF_01.asm', '0A92', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0A95', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0A99', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0A9C', 'push es'),
    ('seg_01EF_01.asm', '0A9D', 'push di'),
    ('seg_01EF_01.asm', '0A9E', 'call far 1B55:5C6E'),
    ('seg_01EF_01.asm', '0AA3', 'or ax, ax'),
    ('seg_01EF_01.asm', '0AA5', 'je 0xac7'),
    ('seg_01EF_01.asm', '0AA7', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0AAA', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0AAE', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0AB1', 'push es'),
    ('seg_01EF_01.asm', '0AB2', 'push di'),
    ('seg_01EF_01.asm', '0AB3', 'call far 1B55:5C6E'),
    ('seg_01EF_01.asm', '0AB8', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0ABA', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0ABD', 'add di, ax'),
    ('seg_01EF_01.asm', '0ABF', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0AC1', 'mov word ptr es:[di - 2], ax'),
    ('seg_01EF_01.asm', '0AC5', 'jmp 0xb0b'),
    ('seg_01EF_01.asm', '0AC7', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0ACA', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0ACE', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0AD2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0AD6', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0AD8', 'imul ax, ax, 0x28'),
    ('seg_01EF_01.asm', '0ADB', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0ADF', 'add di, ax'),
    ('seg_01EF_01.asm', '0AE1', 'add di, 0x30'),
    ('seg_01EF_01.asm', '0AE5', 'push es'),
    ('seg_01EF_01.asm', '0AE6', 'push di'),
    ('seg_01EF_01.asm', '0AE7', 'call far 1B55:5C6E'),
    ('seg_01EF_01.asm', '0AEC', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0AEE', 'mov dx, ax'),
    ('seg_01EF_01.asm', '0AF0', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0AF4', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0AF8', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0AFA', 'imul ax, ax, 0x28'),
    ('seg_01EF_01.asm', '0AFD', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0B01', 'add di, ax'),
    ('seg_01EF_01.asm', '0B03', 'add di, dx'),
    ('seg_01EF_01.asm', '0B05', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0B07', 'mov word ptr es:[di + 0x2e], ax'),
    ('seg_01EF_01.asm', '0B0B', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B0E', 'dec byte ptr es:[di + 0x32]'),
    ('seg_01EF_01.asm', '0B12', 'mov al, byte ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0B15', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_01.asm', '0B18', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_01.asm', '0B1B', 'leave'),
    ('seg_01EF_01.asm', '0B1C', 'ret 2'),
    ('seg_06E8_05.asm', '3913', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3916', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3919', 'shl ax, 3'),
    ('seg_06E8_05.asm', '391C', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '3920', 'add di, ax'),
    ('seg_06E8_05.asm', '3922', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '3925', 'xor ah, ah'),
    ('seg_06E8_05.asm', '3927', 'push ax'),
    ('seg_06E8_05.asm', '3928', 'push 1'),
    ('seg_06E8_05.asm', '392A', 'push word ptr [bp - 0xa]'),
    ('seg_06E8_05.asm', '392D', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3930', 'push word ptr ss:[di - 6]'),
    ('seg_06E8_05.asm', '3934', 'call far 1B55:6447'),
    ('seg_06E8_05.asm', '3939', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '393C', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '393F', 'push di'),
    ('seg_06E8_05.asm', '3940', 'call 0x3576'),
    ('seg_06E8_05.asm', '3943', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3946', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3949', 'imul ax, word ptr ss:[di - 8], 0x3e'),
    ('seg_06E8_05.asm', '394E', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '3952', 'add di, ax'),
    ('seg_06E8_05.asm', '3954', 'add di, 0xffc2'),
    ('seg_06E8_05.asm', '3958', 'push es'),
    ('seg_06E8_05.asm', '3959', 'push di'),
    ('seg_06E8_05.asm', '395A', 'call far 1B55:5C6E'),
    ('seg_06E8_05.asm', '395F', 'or ax, ax'),
    ('seg_06E8_05.asm', '3961', 'je 0x399b'),
    ('seg_06E8_05.asm', '3963', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3966', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3969', 'imul ax, word ptr ss:[di - 8], 0x3e'),
    ('seg_06E8_05.asm', '396E', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '3972', 'add di, ax'),
    ('seg_06E8_05.asm', '3974', 'add di, 0xffc2'),
    ('seg_06E8_05.asm', '3978', 'push es'),
    ('seg_06E8_05.asm', '3979', 'push di'),
    ('seg_06E8_05.asm', '397A', 'call far 1B55:5C6E'),
    ('seg_06E8_05.asm', '397F', 'shl ax, 1'),
    ('seg_06E8_05.asm', '3981', 'mov dx, ax'),
    ('seg_06E8_05.asm', '3983', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3986', 'imul ax, word ptr ss:[di - 8], 0x3e'),
    ('seg_06E8_05.asm', '398B', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '398F', 'add di, ax'),
    ('seg_06E8_05.asm', '3991', 'add di, dx'),
    ('seg_06E8_05.asm', '3993', 'xor ax, ax'),
    ('seg_06E8_05.asm', '3995', 'mov word ptr es:[di - 0x40], ax'),
    ('seg_06E8_05.asm', '3999', 'jmp 0x39c9'),
    ('seg_06E8_05.asm', '399B', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '399E', 'imul ax, word ptr [bp - 0xa], 0x28'),
    ('seg_06E8_05.asm', '39A2', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_05.asm', '39A6', 'add di, ax'),
    ('seg_06E8_05.asm', '39A8', 'add di, 0x30'),
    ('seg_06E8_05.asm', '39AC', 'push es'),
    ('seg_06E8_05.asm', '39AD', 'push di'),
    ('seg_06E8_05.asm', '39AE', 'call far 1B55:5C6E'),
    ('seg_06E8_05.asm', '39B3', 'shl ax, 1'),
    ('seg_06E8_05.asm', '39B5', 'mov dx, ax'),
    ('seg_06E8_05.asm', '39B7', 'imul ax, word ptr [bp - 0xa], 0x28'),
    ('seg_06E8_05.asm', '39BB', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_05.asm', '39BF', 'add di, ax'),
    ('seg_06E8_05.asm', '39C1', 'add di, dx'),
    ('seg_06E8_05.asm', '39C3', 'xor ax, ax'),
    ('seg_06E8_05.asm', '39C5', 'mov word ptr es:[di + 0x2e], ax'),
    ('seg_06E8_05.asm', '39C9', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '39CC', 'imul ax, word ptr ss:[di - 8], 0x3e'),
    ('seg_06E8_05.asm', '39D1', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '39D5', 'add di, ax'),
    ('seg_06E8_05.asm', '39D7', 'dec byte ptr es:[di - 0xc]'),
    ('seg_06E8_05.asm', '39DB', 'mov cx, word ptr [bp - 8]'),
    ('seg_06E8_05.asm', '39DE', 'mov bx, word ptr [bp - 6]'),
    ('seg_06E8_05.asm', '39E1', 'imul ax, word ptr [bp - 0xa], 0x5e'),
    ('seg_06E8_05.asm', '39E5', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_05.asm', '39E9', 'add di, ax'),
    ('seg_06E8_05.asm', '39EB', 'add word ptr es:[di - 0x34], cx'),
    ('seg_06E8_05.asm', '39EF', 'adc word ptr es:[di - 0x32], bx'),
    ('seg_06E8_05.asm', '39F3', 'mov cx, word ptr [bp - 8]'),
    ('seg_06E8_05.asm', '39F6', 'mov bx, word ptr [bp - 6]'),
    ('seg_06E8_05.asm', '39F9', 'imul ax, word ptr [bp - 0xa], 0x233a'),
    ('seg_06E8_05.asm', '39FE', 'les di, ptr [0xdce2]'),
    ('seg_06E8_05.asm', '3A02', 'add di, ax'),
    ('seg_06E8_05.asm', '3A04', 'mov word ptr es:[di - 0x2321], cx'),
    ('seg_06E8_05.asm', '3A09', 'mov word ptr es:[di - 0x231f], bx'),
    ('seg_06E8_05.asm', '3A0E', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '3A11', 'mov al, byte ptr es:[di + 7]'),
    ('seg_06E8_05.asm', '3A15', 'mov byte ptr es:[di + 6], al'),
    ('seg_06E8_05.asm', '3A19', 'leave'),
    ('seg_06E8_05.asm', '3A1A', 'ret 4'),
    ('seg_0006_02.asm', '0C1E', 'enter 0x20e, 0'),
    ('seg_0006_02.asm', '0C22', 'mov di, 0x4b7a'),
    ('seg_0006_02.asm', '0C25', 'push ds'),
    ('seg_0006_02.asm', '0C26', 'push di'),
    ('seg_0006_02.asm', '0C27', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0C2A', 'push ds'),
    ('seg_0006_02.asm', '0C2B', 'push di'),
    ('seg_0006_02.asm', '0C2C', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0C31', 'mov word ptr [bp - 4], 3'),
    ('seg_0006_02.asm', '0C36', 'mov ax, 0x7c7e'),
    ('seg_0006_02.asm', '0C39', 'mov dx, ds'),
    ('seg_0006_02.asm', '0C3B', 'mov word ptr [bp - 8], ax'),
    ('seg_0006_02.asm', '0C3E', 'mov word ptr [bp - 6], dx'),
    ('seg_0006_02.asm', '0C41', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0C44', 'dec ax'),
    ('seg_0006_02.asm', '0C45', 'imul ax, ax, 0x50'),
    ('seg_0006_02.asm', '0C48', 'inc ax'),
    ('seg_0006_02.asm', '0C49', 'inc ax'),
    ('seg_0006_02.asm', '0C4A', 'les di, ptr [bp - 8]'),
    ('seg_0006_02.asm', '0C4D', 'mov word ptr es:[di], ax'),
    ('seg_0006_02.asm', '0C50', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_02.asm', '0C53', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_0006_02.asm', '0C57', 'add ax, 6'),
    ('seg_0006_02.asm', '0C5A', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0006_02.asm', '0C5D', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_0006_02.asm', '0C61', 'cmp ax, word ptr [bp - 0xa]'),
    ('seg_0006_02.asm', '0C64', 'jbe 0xc69'),
    ('seg_0006_02.asm', '0C66', 'jmp 0xf77'),
    ('seg_0006_02.asm', '0C69', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_02.asm', '0C6C', 'jmp 0xc71'),
    ('seg_0006_02.asm', '0C6E', 'inc word ptr [bp - 2]'),
    ('seg_0006_02.asm', '0C71', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_02.asm', '0C74', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_0006_02.asm', '0C78', 'cdq'),
    ('seg_0006_02.asm', '0C79', 'mov cx, ax'),
    ('seg_0006_02.asm', '0C7B', 'mov bx, dx'),
    ('seg_0006_02.asm', '0C7D', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_02.asm', '0C80', 'xor dx, dx'),
    ('seg_0006_02.asm', '0C82', 'cmp dx, bx'),
    ('seg_0006_02.asm', '0C84', 'jl 0xc92'),
    ('seg_0006_02.asm', '0C86', 'jle 0xc8b'),
    ('seg_0006_02.asm', '0C88', 'jmp 0xf6c'),
    ('seg_0006_02.asm', '0C8B', 'cmp ax, cx'),
    ('seg_0006_02.asm', '0C8D', 'jbe 0xc92'),
    ('seg_0006_02.asm', '0C8F', 'jmp 0xf6c'),
    ('seg_0006_02.asm', '0C92', 'imul ax, word ptr [bp - 2], 0x12'),
    ('seg_0006_02.asm', '0C96', 'mov dx, ax'),
    ('seg_0006_02.asm', '0C98', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '0C9C', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0CA0', 'xor ah, ah'),
    ('seg_0006_02.asm', '0CA2', 'imul ax, ax, 0x233a'),
    ('seg_0006_02.asm', '0CA6', 'les di, ptr [0xdce2]'),
    ('seg_0006_02.asm', '0CAA', 'add di, ax'),
    ('seg_0006_02.asm', '0CAC', 'add di, dx'),
    ('seg_0006_02.asm', '0CAE', 'add di, 0xdcc6'),
    ('seg_0006_02.asm', '0CB2', 'mov word ptr [bp - 0xe], di'),
    ('seg_0006_02.asm', '0CB5', 'mov word ptr [bp - 0xc], es'),
    ('seg_0006_02.asm', '0CB8', 'cmp byte ptr es:[di + 5], 0xe'),
    ('seg_0006_02.asm', '0CBD', 'ja 0xcc2'),
    ('seg_0006_02.asm', '0CBF', 'jmp 0xf6c'),
    ('seg_0006_02.asm', '0CC2', 'mov di, 0x7c7e'),
    ('seg_0006_02.asm', '0CC5', 'push ds'),
    ('seg_0006_02.asm', '0CC6', 'push di'),
    ('seg_0006_02.asm', '0CC7', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0CCA', 'push ds'),
    ('seg_0006_02.asm', '0CCB', 'push di'),
    ('seg_0006_02.asm', '0CCC', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0CD1', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0CD4', 'mov al, byte ptr es:[di + 3]'),
    ('seg_0006_02.asm', '0CD8', 'cwde'),
    ('seg_0006_02.asm', '0CD9', 'mov di, ax'),
    ('seg_0006_02.asm', '0CDB', 'mov al, byte ptr [di + 0x12]'),
    ('seg_0006_02.asm', '0CDF', 'push ax'),
    ('seg_0006_02.asm', '0CE0', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0CE4', 'push ss'),
    ('seg_0006_02.asm', '0CE5', 'push di'),
    ('seg_0006_02.asm', '0CE6', 'mov ax, word ptr [0xdcda]'),
    ('seg_0006_02.asm', '0CE9', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0CEC', 'add ax, word ptr es:[di + 0xf]'),
    ('seg_0006_02.asm', '0CF0', 'dec ax'),
    ('seg_0006_02.asm', '0CF1', 'dec ax'),
    ('seg_0006_02.asm', '0CF2', 'xor dx, dx'),
    ('seg_0006_02.asm', '0CF4', 'push dx'),
    ('seg_0006_02.asm', '0CF5', 'push ax'),
    ('seg_0006_02.asm', '0CF6', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0CFB', 'mov di, 0xc18'),
    ('seg_0006_02.asm', '0CFE', 'push cs'),
    ('seg_0006_02.asm', '0CFF', 'push di'),
    ('seg_0006_02.asm', '0D00', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '0D05', 'lea di, [bp - 0x20e]'),
    ('seg_0006_02.asm', '0D09', 'push ss'),
    ('seg_0006_02.asm', '0D0A', 'push di'),
    ('seg_0006_02.asm', '0D0B', 'mov ax, word ptr [0xdcda]'),
    ('seg_0006_02.asm', '0D0E', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0D11', 'add ax, word ptr es:[di + 0xf]'),
    ('seg_0006_02.asm', '0D15', 'dec ax'),
    ('seg_0006_02.asm', '0D16', 'push ax'),
    ('seg_0006_02.asm', '0D17', 'call far 1B55:00C1'),
    ('seg_0006_02.asm', '0D1C', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '0D21', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0D24', 'push ax'),
    ('seg_0006_02.asm', '0D25', 'push 2'),
    ('seg_0006_02.asm', '0D27', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0D2A', 'push ds'),
    ('seg_0006_02.asm', '0D2B', 'push di'),
    ('seg_0006_02.asm', '0D2C', 'call far 232A:041B'),
    ('seg_0006_02.asm', '0D31', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0D35', 'push ss'),
    ('seg_0006_02.asm', '0D36', 'push di'),
    ('seg_0006_02.asm', '0D37', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0D3A', 'mov al, byte ptr es:[di + 0x11]'),
    ('seg_0006_02.asm', '0D3E', 'xor ah, ah'),
    ('seg_0006_02.asm', '0D40', 'xor dx, dx'),
    ('seg_0006_02.asm', '0D42', 'push dx'),
    ('seg_0006_02.asm', '0D43', 'push ax'),
    ('seg_0006_02.asm', '0D44', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0D49', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0D4C', 'push ax'),
    ('seg_0006_02.asm', '0D4D', 'push 0x10'),
    ('seg_0006_02.asm', '0D4F', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0D52', 'push ds'),
    ('seg_0006_02.asm', '0D53', 'push di'),
    ('seg_0006_02.asm', '0D54', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0D59', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0D5C', 'mov al, byte ptr es:[di + 3]'),
    ('seg_0006_02.asm', '0D60', 'cwde'),
    ('seg_0006_02.asm', '0D61', 'imul di, ax, 7'),
    ('seg_0006_02.asm', '0D64', 'add di, 4'),
    ('seg_0006_02.asm', '0D68', 'push ds'),
    ('seg_0006_02.asm', '0D69', 'push di'),
    ('seg_0006_02.asm', '0D6A', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0D6D', 'push ax'),
    ('seg_0006_02.asm', '0D6E', 'push 0x13'),
    ('seg_0006_02.asm', '0D70', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0D73', 'push ds'),
    ('seg_0006_02.asm', '0D74', 'push di'),
    ('seg_0006_02.asm', '0D75', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0D7A', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0D7E', 'push ss'),
    ('seg_0006_02.asm', '0D7F', 'push di'),
    ('seg_0006_02.asm', '0D80', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0D83', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '0D86', 'push ax'),
    ('seg_0006_02.asm', '0D87', 'call far 26C9:0C6F'),
    ('seg_0006_02.asm', '0D8C', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0D8F', 'push ax'),
    ('seg_0006_02.asm', '0D90', 'push 0x1a'),
    ('seg_0006_02.asm', '0D92', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0D95', 'push ds'),
    ('seg_0006_02.asm', '0D96', 'push di'),
    ('seg_0006_02.asm', '0D97', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0D9C', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0DA0', 'push ss'),
    ('seg_0006_02.asm', '0DA1', 'push di'),
    ('seg_0006_02.asm', '0DA2', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0DA5', 'push word ptr es:[di + 1]'),
    ('seg_0006_02.asm', '0DA9', 'call far 1B55:44DC'),
    ('seg_0006_02.asm', '0DAE', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0DB1', 'push ax'),
    ('seg_0006_02.asm', '0DB2', 'push 0x1c'),
    ('seg_0006_02.asm', '0DB4', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0DB7', 'push ds'),
    ('seg_0006_02.asm', '0DB8', 'push di'),
    ('seg_0006_02.asm', '0DB9', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0DBE', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0DC1', 'mov al, byte ptr es:[di + 3]'),
    ('seg_0006_02.asm', '0DC5', 'cwde'),
    ('seg_0006_02.asm', '0DC6', 'mov di, ax'),
    ('seg_0006_02.asm', '0DC8', 'mov si, di'),
    ('seg_0006_02.asm', '0DCA', 'shl di, 1'),
    ('seg_0006_02.asm', '0DCC', 'shl di, 1'),
    ('seg_0006_02.asm', '0DCE', 'add di, si'),
    ('seg_0006_02.asm', '0DD0', 'add di, 0x14'),
    ('seg_0006_02.asm', '0DD4', 'push ds'),
    ('seg_0006_02.asm', '0DD5', 'push di'),
    ('seg_0006_02.asm', '0DD6', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0DD9', 'push ax'),
    ('seg_0006_02.asm', '0DDA', 'push 0x27'),
    ('seg_0006_02.asm', '0DDC', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0DDF', 'push ds'),
    ('seg_0006_02.asm', '0DE0', 'push di'),
    ('seg_0006_02.asm', '0DE1', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0DE6', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0DE9', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0DED', 'xor ah, ah'),
    ('seg_0006_02.asm', '0DEF', 'shl ax, 4'),
    ('seg_0006_02.asm', '0DF2', 'les di, ptr [0xd7b2]'),
    ('seg_0006_02.asm', '0DF6', 'add di, ax'),
    ('seg_0006_02.asm', '0DF8', 'add di, 0xfff0'),
    ('seg_0006_02.asm', '0DFC', 'push es'),
    ('seg_0006_02.asm', '0DFD', 'push di'),
    ('seg_0006_02.asm', '0DFE', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0E01', 'push ax'),
    ('seg_0006_02.asm', '0E02', 'push 0x2c'),
    ('seg_0006_02.asm', '0E04', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0E07', 'push ds'),
    ('seg_0006_02.asm', '0E08', 'push di'),
    ('seg_0006_02.asm', '0E09', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0E0E', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0E12', 'push ss'),
    ('seg_0006_02.asm', '0E13', 'push di'),
    ('seg_0006_02.asm', '0E14', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0E17', 'push word ptr es:[di + 9]'),
    ('seg_0006_02.asm', '0E1B', 'push word ptr es:[di + 7]'),
    ('seg_0006_02.asm', '0E1F', 'call far 1B55:0F95'),
    ('seg_0006_02.asm', '0E24', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_02.asm', '0E27', 'push ax'),
    ('seg_0006_02.asm', '0E28', 'push 0x40'),
    ('seg_0006_02.asm', '0E2A', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0E2D', 'push ds'),
    ('seg_0006_02.asm', '0E2E', 'push di'),
    ('seg_0006_02.asm', '0E2F', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0E34', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0E38', 'push ss'),
    ('seg_0006_02.asm', '0E39', 'push di'),
    ('seg_0006_02.asm', '0E3A', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0E3D', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0006_02.asm', '0E41', 'xor ah, ah'),
    ('seg_0006_02.asm', '0E43', 'xor dx, dx'),
    ('seg_0006_02.asm', '0E45', 'push dx'),
    ('seg_0006_02.asm', '0E46', 'push ax'),
    ('seg_0006_02.asm', '0E47', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0E4C', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0E4F', 'inc ax'),
    ('seg_0006_02.asm', '0E50', 'push ax'),
    ('seg_0006_02.asm', '0E51', 'push 0xa'),
    ('seg_0006_02.asm', '0E53', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0E56', 'push ds'),
    ('seg_0006_02.asm', '0E57', 'push di'),
    ('seg_0006_02.asm', '0E58', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0E5D', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0E61', 'push ss'),
    ('seg_0006_02.asm', '0E62', 'push di'),
    ('seg_0006_02.asm', '0E63', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0E66', 'mov ax, word ptr es:[di + 0xb]'),
    ('seg_0006_02.asm', '0E6A', 'xor dx, dx'),
    ('seg_0006_02.asm', '0E6C', 'push dx'),
    ('seg_0006_02.asm', '0E6D', 'push ax'),
    ('seg_0006_02.asm', '0E6E', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0E73', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0E76', 'inc ax'),
    ('seg_0006_02.asm', '0E77', 'push ax'),
    ('seg_0006_02.asm', '0E78', 'push 0x18'),
    ('seg_0006_02.asm', '0E7A', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0E7D', 'push ds'),
    ('seg_0006_02.asm', '0E7E', 'push di'),
    ('seg_0006_02.asm', '0E7F', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0E84', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0E87', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0006_02.asm', '0E8C', 'jne 0xed6'),
    ('seg_0006_02.asm', '0E8E', 'lea di, [bp - 0x20e]'),
    ('seg_0006_02.asm', '0E92', 'push ss'),
    ('seg_0006_02.asm', '0E93', 'push di'),
    ('seg_0006_02.asm', '0E94', 'mov di, 0xc1a'),
    ('seg_0006_02.asm', '0E97', 'push cs'),
    ('seg_0006_02.asm', '0E98', 'push di'),
    ('seg_0006_02.asm', '0E99', 'call far 26C9:0B53'),
    ('seg_0006_02.asm', '0E9E', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0EA2', 'push ss'),
    ('seg_0006_02.asm', '0EA3', 'push di'),
    ('seg_0006_02.asm', '0EA4', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0EA7', 'mov ax, word ptr es:[di + 0xd]'),
    ('seg_0006_02.asm', '0EAB', 'xor dx, dx'),
    ('seg_0006_02.asm', '0EAD', 'push dx'),
    ('seg_0006_02.asm', '0EAE', 'push ax'),
    ('seg_0006_02.asm', '0EAF', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0EB4', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '0EB9', 'mov di, 0xc1c'),
    ('seg_0006_02.asm', '0EBC', 'push cs'),
    ('seg_0006_02.asm', '0EBD', 'push di'),
    ('seg_0006_02.asm', '0EBE', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '0EC3', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0EC6', 'inc ax'),
    ('seg_0006_02.asm', '0EC7', 'push ax'),
    ('seg_0006_02.asm', '0EC8', 'push 0x23'),
    ('seg_0006_02.asm', '0ECA', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0ECD', 'push ds'),
    ('seg_0006_02.asm', '0ECE', 'push di'),
    ('seg_0006_02.asm', '0ECF', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0ED4', 'jmp 0xefd'),
    ('seg_0006_02.asm', '0ED6', 'lea di, [bp - 0x10e]'),
    ('seg_0006_02.asm', '0EDA', 'push ss'),
    ('seg_0006_02.asm', '0EDB', 'push di'),
    ('seg_0006_02.asm', '0EDC', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0EDF', 'mov ax, word ptr es:[di + 0xd]'),
    ('seg_0006_02.asm', '0EE3', 'xor dx, dx'),
    ('seg_0006_02.asm', '0EE5', 'push dx'),
    ('seg_0006_02.asm', '0EE6', 'push ax'),
    ('seg_0006_02.asm', '0EE7', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '0EEC', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0EEF', 'inc ax'),
    ('seg_0006_02.asm', '0EF0', 'push ax'),
    ('seg_0006_02.asm', '0EF1', 'push 0x23'),
    ('seg_0006_02.asm', '0EF3', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0EF6', 'push ds'),
    ('seg_0006_02.asm', '0EF7', 'push di'),
    ('seg_0006_02.asm', '0EF8', 'call far 232A:039D'),
    ('seg_0006_02.asm', '0EFD', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0F00', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0006_02.asm', '0F04', 'xor ah, ah'),
    ('seg_0006_02.asm', '0F06', 'push ax'),
    ('seg_0006_02.asm', '0F07', 'push word ptr es:[di + 0xd]'),
    ('seg_0006_02.asm', '0F0B', 'push word ptr es:[di + 0xb]'),
    ('seg_0006_02.asm', '0F0F', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0F12', 'inc ax'),
    ('seg_0006_02.asm', '0F13', 'push ax'),
    ('seg_0006_02.asm', '0F14', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0006_02.asm', '0F19', 'mov al, 0'),
    ('seg_0006_02.asm', '0F1B', 'jne 0xf1e'),
    ('seg_0006_02.asm', '0F1D', 'inc ax'),
    ('seg_0006_02.asm', '0F1E', 'cwde'),
    ('seg_0006_02.asm', '0F1F', 'mov di, ax'),
    ('seg_0006_02.asm', '0F21', 'mov al, byte ptr [di + 0x1e]'),
    ('seg_0006_02.asm', '0F25', 'xor ah, ah'),
    ('seg_0006_02.asm', '0F27', 'push ax'),
    ('seg_0006_02.asm', '0F28', 'call far 1998:0B9E'),
    ('seg_0006_02.asm', '0F2D', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0F30', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0006_02.asm', '0F34', 'xor ah, ah'),
    ('seg_0006_02.asm', '0F36', 'mov di, ax'),
    ('seg_0006_02.asm', '0F38', 'mov al, byte ptr [di - 0x78f8]'),
    ('seg_0006_02.asm', '0F3C', 'push ax'),
    ('seg_0006_02.asm', '0F3D', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_02.asm', '0F40', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0006_02.asm', '0F44', 'xor ah, ah'),
    ('seg_0006_02.asm', '0F46', 'imul di, ax, 0x13'),
    ('seg_0006_02.asm', '0F49', 'add di, 0x8724'),
    ('seg_0006_02.asm', '0F4D', 'push ds'),
    ('seg_0006_02.asm', '0F4E', 'push di'),
    ('seg_0006_02.asm', '0F4F', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_02.asm', '0F52', 'inc ax'),
    ('seg_0006_02.asm', '0F53', 'push ax'),
    ('seg_0006_02.asm', '0F54', 'push 0x3c'),
    ('seg_0006_02.asm', '0F56', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0F59', 'push ds'),
    ('seg_0006_02.asm', '0F5A', 'push di'),
    ('seg_0006_02.asm', '0F5B', 'call far 232A:041B'),
    ('seg_0006_02.asm', '0F60', 'add word ptr [bp - 4], 3'),
    ('seg_0006_02.asm', '0F64', 'les di, ptr [bp - 8]'),
    ('seg_0006_02.asm', '0F67', 'add word ptr es:[di], 0xf0'),
    ('seg_0006_02.asm', '0F6C', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_02.asm', '0F6F', 'cmp ax, word ptr [bp - 0xa]'),
    ('seg_0006_02.asm', '0F72', 'je 0xf77'),
    ('seg_0006_02.asm', '0F74', 'jmp 0xc6e'),
    ('seg_0006_02.asm', '0F77', 'leave'),
    ('seg_0006_02.asm', '0F78', 'ret 2'),
    ('seg_0006_02.asm', '0F7B', 'enter 6, 0'),
    ('seg_0006_02.asm', '0F7F', 'xor ax, ax'),
    ('seg_0006_02.asm', '0F81', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_02.asm', '0F84', 'mov word ptr [bp - 6], 1'),
    ('seg_0006_02.asm', '0F89', 'jmp 0xf8e'),
    ('seg_0006_02.asm', '0F8B', 'inc word ptr [bp - 6]'),
    ('seg_0006_02.asm', '0F8E', 'imul ax, word ptr [bp - 6], 0x12'),
    ('seg_0006_02.asm', '0F92', 'mov dx, ax'),
    ('seg_0006_02.asm', '0F94', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '0F98', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0F9C', 'xor ah, ah'),
    ('seg_0006_02.asm', '0F9E', 'imul ax, ax, 0x233a'),
    ('seg_0006_02.asm', '0FA2', 'les di, ptr [0xdce2]'),
    ('seg_0006_02.asm', '0FA6', 'add di, ax'),
    ('seg_0006_02.asm', '0FA8', 'add di, dx'),
    ('seg_0006_02.asm', '0FAA', 'cmp word ptr es:[di - 0x232b], 0'),
    ('seg_0006_02.asm', '0FB0', 'je 0xfb8'),
    ('seg_0006_02.asm', '0FB2', 'mov ax, word ptr [bp - 6]'),
    ('seg_0006_02.asm', '0FB5', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_02.asm', '0FB8', 'cmp word ptr [bp - 6], 0x1f4'),
    ('seg_0006_02.asm', '0FBD', 'jne 0xf8b'),
    ('seg_0006_02.asm', '0FBF', 'mov word ptr [bp - 4], 1'),
    ('seg_0006_02.asm', '0FC4', 'push bp'),
    ('seg_0006_02.asm', '0FC5', 'call 0xc1e'),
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
    ('seg_1B55_09.asm', '5C6E', 'enter 4, 0'),
    ('seg_1B55_09.asm', '5C72', 'xor ax, ax'),
    ('seg_1B55_09.asm', '5C74', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5C77', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_09.asm', '5C7C', 'jmp 0x5c81'),
    ('seg_1B55_09.asm', '5C7E', 'inc word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C81', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C84', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5C86', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5C89', 'add di, ax'),
    ('seg_1B55_09.asm', '5C8B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_09.asm', '5C8F', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_1B55_09.asm', '5C92', 'jne 0x5c9c'),
    ('seg_1B55_09.asm', '5C94', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C97', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5C9A', 'jmp 0x5ca2'),
    ('seg_1B55_09.asm', '5C9C', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_1B55_09.asm', '5CA0', 'jne 0x5c7e'),
    ('seg_1B55_09.asm', '5CA2', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5CA5', 'leave'),
    ('seg_1B55_09.asm', '5CA6', 'retf 6'),
    ('seg_1B55_09.asm', '5CA9', 'enter 4, 0'),
    ('seg_1B55_09.asm', '5CAD', 'xor ax, ax'),
    ('seg_1B55_09.asm', '5CAF', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5CB2', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_09.asm', '5CB7', 'jmp 0x5cbc'),
    ('seg_1B55_09.asm', '5CB9', 'inc word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5CBC', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5CBF', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5CC1', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5CC4', 'add di, ax'),
    ('seg_1B55_09.asm', '5CC6', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_09.asm', '5CCB', 'jne 0x5cd8'),
    ('seg_1B55_09.asm', '5CCD', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5CD0', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5CD3', 'mov word ptr [bp - 4], 0x14'),
    ('seg_1B55_09.asm', '5CD8', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_1B55_09.asm', '5CDC', 'jne 0x5cb9'),
    ('seg_1B55_09.asm', '5CDE', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5CE1', 'leave'),
    ('seg_1B55_09.asm', '5CE2', 'retf 4'),
    ('seg_1B55_09.asm', '5CFB', 'enter 2, 0'),
    ('seg_1B55_09.asm', '5CFF', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5D02', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_09.asm', '5D06', 'xor ah, ah'),
    ('seg_1B55_09.asm', '5D08', 'imul ax, ax, 0x3e'),
    ('seg_1B55_09.asm', '5D0B', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_09.asm', '5D0F', 'add di, ax'),
    ('seg_1B55_09.asm', '5D11', 'add di, 0xffc2'),
    ('seg_1B55_09.asm', '5D15', 'push es'),
    ('seg_1B55_09.asm', '5D16', 'push di'),
    ('seg_1B55_09.asm', '5D17', 'push cs'),
    ('seg_1B55_09.asm', '5D18', 'call 0x5ca9'),
    ('seg_1B55_09.asm', '5D1B', 'or ax, ax'),
    ('seg_1B55_09.asm', '5D1D', 'jne 0x5d37'),
    ('seg_1B55_09.asm', '5D1F', 'imul ax, word ptr [bp + 6], 0x28'),
    ('seg_1B55_09.asm', '5D23', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_09.asm', '5D27', 'add di, ax'),
    ('seg_1B55_09.asm', '5D29', 'add di, 0x30'),
    ('seg_1B55_09.asm', '5D2D', 'push es'),
    ('seg_1B55_09.asm', '5D2E', 'push di'),
    ('seg_1B55_09.asm', '5D2F', 'push cs'),
    ('seg_1B55_09.asm', '5D30', 'call 0x5ca9'),
    ('seg_1B55_09.asm', '5D33', 'or ax, ax'),
    ('seg_1B55_09.asm', '5D35', 'je 0x5d3b'),
    ('seg_1B55_09.asm', '5D37', 'mov al, 0'),
    ('seg_1B55_09.asm', '5D39', 'jmp 0x5d3d'),
    ('seg_1B55_09.asm', '5D3B', 'mov al, 1'),
    ('seg_1B55_09.asm', '5D3D', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_09.asm', '5D40', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_09.asm', '5D44', 'je 0x5d50'),
    ('seg_1B55_09.asm', '5D46', 'mov di, 0x5ce5'),
    ('seg_1B55_09.asm', '5D49', 'push cs'),
    ('seg_1B55_09.asm', '5D4A', 'push di'),
    ('seg_1B55_09.asm', '5D4B', 'call far 24BC:0702'),
    ('seg_1B55_09.asm', '5D50', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5D53', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_09.asm', '5D56', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_09.asm', '5D59', 'leave'),
    ('seg_1B55_09.asm', '5D5A', 'retf 2'),
    ('seg_06E8_05.asm', '2CEA', 'enter 8, 0'),
    ('seg_06E8_05.asm', '2CEE', 'imul ax, word ptr [bp + 0xc], 0x3e'),
    ('seg_06E8_05.asm', '2CF2', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '2CF6', 'add di, ax'),
    ('seg_06E8_05.asm', '2CF8', 'add di, 0xffc2'),
    ('seg_06E8_05.asm', '2CFC', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_05.asm', '2CFF', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_05.asm', '2D02', 'mov dx, word ptr [bp + 0xe]'),
    ('seg_06E8_05.asm', '2D05', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_06E8_05.asm', '2D08', 'shl ax, 1'),
    ('seg_06E8_05.asm', '2D0A', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '2D0D', 'add di, ax'),
    ('seg_06E8_05.asm', '2D0F', 'mov word ptr es:[di - 2], dx'),
    ('seg_06E8_05.asm', '2D13', 'les di, ptr [bp - 4]'),
    ('seg_06E8_05.asm', '2D16', 'inc byte ptr es:[di + 0x32]'),
    ('seg_06E8_05.asm', '2D1A', 'mov dl, byte ptr [bp + 0xc]'),
    ('seg_06E8_05.asm', '2D1D', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_06E8_05.asm', '2D20', 'shl ax, 3'),
    ('seg_06E8_05.asm', '2D23', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '2D27', 'add di, ax'),
    ('seg_06E8_05.asm', '2D29', 'mov byte ptr es:[di], dl'),
    ('seg_06E8_05.asm', '2D2C', 'imul ax, word ptr [bp + 0xe], 0xf'),
    ('seg_06E8_05.asm', '2D30', 'les di, ptr [0xd7be]'),
    ('seg_06E8_05.asm', '2D34', 'add di, ax'),
    ('seg_06E8_05.asm', '2D36', 'xor ax, ax'),
    ('seg_06E8_05.asm', '2D38', 'mov word ptr es:[di], ax'),
    ('seg_06E8_05.asm', '2D3B', 'xor ax, ax'),
    ('seg_06E8_05.asm', '2D3D', 'mov word ptr es:[di + 2], ax'),
    ('seg_06E8_05.asm', '2D41', 'leave'),
    ('seg_06E8_05.asm', '2D42', 'retf 0xa'),
    ('seg_01EF_02.asm', '0D49', 'enter 0x100, 0'),
    ('seg_01EF_02.asm', '0D4D', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '0D51', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0D55', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0D57', 'push ax'),
    ('seg_01EF_02.asm', '0D58', 'call far 1B55:5CFB'),
    ('seg_01EF_02.asm', '0D5D', 'or al, al'),
    ('seg_01EF_02.asm', '0D5F', 'jne 0xdae'),
]


TEXTS = {0x04: b'\x06bought\x04sold', 0x14: b'\x04from\x02to'}       # DS:0004 + 7*flag, DS:0014 + 5*flag: the screen's words (1 = the human's club sold)
ENTRY, BLOCK, SHIFT, LAST = 18, 0x233A, 0x2316, 500
LOG = T189.OFF['[DS:DCE2]']
SQUAD = 20
SHOWN_ABOVE = 0x0E


def text_errors():
    return [f'DS:{a:X}' for a, want in TEXTS.items() if bytes(DS[a + i] for i in range(len(want))) != want]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def entry_flag(manager_club, club):
    """6350 63D1-63E2: 1 when the club named by the caller is the manager's own club (the manager is the seller)."""
    return 1 if manager_club == club else 0


def make_entry(cls, pid, flag, other, age, position, w0, w2, season, week, amount=0):
    """The 18 bytes 6350 writes (63BE-643F) with the amount the purchase and the sale store after it (091D-093E, 39F3-3A09)."""
    e = bytearray(ENTRY)
    e[0] = cls
    e[1:3] = pid.to_bytes(2, 'little')
    e[3] = flag
    e[4] = other
    e[5] = age
    e[6] = position
    e[7:11] = (amount & 0xFFFFFFFF).to_bytes(4, 'little')
    e[0xB:0xD] = w0.to_bytes(2, 'little')
    e[0xD:0xF] = w2.to_bytes(2, 'little')
    e[0xF:0x11] = season.to_bytes(2, 'little')
    e[0x11] = week
    return bytes(e)


def decode_entry(e):
    return dict(cls=e[0], pid=int.from_bytes(e[1:3], 'little'), flag=e[3], other=e[4], age=e[5], position=e[6], amount=int.from_bytes(e[7:11], 'little'),
                w0=int.from_bytes(e[0xB:0xD], 'little'), w2=int.from_bytes(e[0xD:0xF], 'little'), season=int.from_bytes(e[0xF:0x11], 'little'), week=e[0x11])


def push_entry(block, entry, shift=SHIFT, size=ENTRY):
    """6350 6376-63F7: 24BC:01C2 copies `shift` bytes (overlap-safe) from the block's start to entry 1, then entry 1 is written: the newest first, entry 0 stays."""
    b = bytearray(block)
    b[size:size + shift] = bytes(block[:shift])
    b[size:2 * size] = entry
    return bytes(b)


def entries_of(block, size=ENTRY):
    return [bytes(block[i * size:(i + 1) * size]) for i in range(len(block) // size)]


def is_used(entry):
    """0F7B 0FAA: an entry is in use when its word +0xF (the season) is not 0."""
    return int.from_bytes(entry[0xF:0x11], 'little') != 0


def last_used(block, last=LAST):
    """0F7B-0FBD: the highest entry 1..500 in use (0 if none)."""
    ents, found = entries_of(block), 0
    for i in range(1, last + 1):
        if is_used(ents[i]):
            found = i
    return found


def is_shown(entry, above=SHOWN_ABOVE):
    """0C1E 0CB8-0CBF: the screen skips an entry whose byte +5 (the age) is 14 or less."""
    return entry[5] > above


def words_of(flag):
    """0CD4-0CDB (the 7-byte words), 0D5C-0D6A: 'bought' or 'sold'; and the 5-byte 'from' or 'to'."""
    return ('sold' if flag else 'bought'), ('to' if flag else 'from')


def first_free(slots):
    """1B55:5CA9: the first slot 1..20 whose word is 0, else 0."""
    for i in range(SQUAD):
        if slots[i] == 0:
            return i + 1
    return 0


def slot_of(slots, pid):
    """1B55:5C6E: the first slot 1..20 holding the id, else 0."""
    for i in range(SQUAD):
        if slots[i] == pid:
            return i + 1
    return 0


def squad_is_full(club_slots, overflow_slots):
    """1B55:5CFB (called by 01EF:0D49 before the bid screen): full when neither the club's list nor the manager's own list has a free slot."""
    return first_free(club_slots) == 0 and first_free(overflow_slots) == 0


def place_arrival(club_slots, overflow_slots, pid):
    """01EF:09B2-0A5E (2CEA writes the slot and raises the club's count): the first free slot of the club's list, else of the manager's own list (no further test)."""
    c, o = list(club_slots), list(overflow_slots)
    slot = first_free(c)
    if slot:
        c[slot - 1] = pid
        return c, o, 'club', slot
    slot = first_free(o)
    if slot:
        o[slot - 1] = pid
    return c, o, 'overflow', slot


def remove_seller(club_slots, other_slots, pid):
    """01EF:0A76-0B0E (the seller is a human manager; `other_slots` is the CURRENT manager's list) and 06E8:3943-39D7 (the sale; `other_slots` is the manager m's list):
    zero the id in the club's list, else in `other_slots`; the club's count falls by one either way."""
    c, o = list(club_slots), list(other_slots)
    i = slot_of(c, pid)
    if i:
        c[i - 1] = 0
        return c, o, 'club', -1
    i = slot_of(o, pid)
    if i:
        o[i - 1] = 0
        return c, o, 'other', -1
    return c, o, 'stray', -1


def count_after(count, delta):
    return (count + delta) & 0xFF


def sha(x):
    return hashlib.sha256(x).hexdigest()


def club_record(img, club):
    b = T189.CLUB + 0x3E * (club - 1)
    return img[b:b + 0x3E]


def best_record(img, club):
    b = T189.OFF['[DS:DCC0]'] + 46 * (club - 1)
    r = img[b:b + 46]
    return {o: (int.from_bytes(r[o:o + 2], 'little'), int.from_bytes(r[o + 2:o + 4], 'little')) for o in (0x1C, 0x22, 0x28)}


def log_survey(games, sold_values, shift=SHIFT, flag_of=entry_flag):
    """The ten saves, by week: the queue, the persistence, each field, the best-player record and the squad count."""
    seen, prev, out = [], [], dict(saves=0, entries=[], blocks_ok=0, persistent=0, fields_ok=0, record_ok=0, count_ok=0)
    for name, img in games:
        week, season = img[GAME], img[GAME + 1]
        block = img[LOG:LOG + BLOCK]
        ents = entries_of(block)
        used = [i for i in range(len(ents)) if is_used(ents[i])]
        n = len(used)
        ok = used == list(range(1, n + 1)) and not any(ents[0]) and not any(ents[LAST]) and not any(img[LOG + BLOCK:LOG + 2 * BLOCK])
        out['saves'] += 1
        out['blocks_ok'] += int(ok)
        cur = [ents[i] for i in used]
        out['persistent'] += int(cur[len(cur) - len(prev):] == prev if prev else True)
        prev = cur
        good, rec_ok = True, True
        keys = None
        for k, e in enumerate(cur):
            d = decode_entry(e)
            p8 = T193.p8(img, d['pid'])
            club = T189.OFF['DS:DCBA']
            human = img[club]
            keys = (d['season'], d['week'])
            good &= (d['cls'] == img[T189.OFF['[DS:D7AA]'] + d['pid']] and d['flag'] == flag_of(human, human) and d['other'] == p8[0] != human and d['age'] == p8[1] and
                     d['position'] == p8[7] and d['season'] == season and d['week'] <= week and d['amount'] in sold_values and is_shown(e))
            if k:
                good &= (d['season'], d['week']) <= prevkey
            prevkey = (d['season'], d['week'])
        if cur:
            d = decode_entry(cur[0])
            best = best_record(img, img[T189.OFF['DS:DCBA']])
            rec_ok = best[0x28] == (d['pid'], d['w0']) and best[0x22] == (d['pid'], d['w2'])
        crec = club_record(img, img[T189.OFF['DS:DCBA']])
        lst = [int.from_bytes(crec[2 * i:2 * i + 2], 'little') for i in range(SQUAD)]
        out['fields_ok'] += int(good)
        out['record_ok'] += int(rec_ok)
        out['count_ok'] += int(crec[0x32] == sum(1 for x in lst if x) and crec[0x32] + n == 18)
        out['entries'].append(n)
        seen.append((name, week, n))
    out['last'] = [decode_entry(e) for e in prev]
    return out


def replay_pairs(games, shift=SHIFT):
    """Each pair of consecutive saves: push the new entries (oldest first) into the earlier block; the later block must be the result, byte for byte."""
    ok = 0
    for (_, a), (_, b) in zip(games, games[1:]):
        ba, bb = a[LOG:LOG + BLOCK], b[LOG:LOG + BLOCK]
        ea = [e for e in entries_of(ba)[1:] if is_used(e)]
        eb = [e for e in entries_of(bb)[1:] if is_used(e)]
        block = ba
        for e in reversed(eb[:len(eb) - len(ea)]):
            block = push_entry(block, e, shift=shift)
        ok += int(block == bb)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + text_errors()
    if errs:
        raise SystemExit('T212 FAILED (listing or texts):\n  ' + '\n  '.join(errs))
    print(f'T212 listing ok: {len(CITED)} cited instructions and the screen\'s words')
    sc = T211.screen_survey(T205.screens())
    sold = {v for v in sc['sold'] if v}
    out = {'printed_sold': sorted(sold)}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T212 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ls = log_survey(games, sold)
        if (ls['saves'], ls['blocks_ok'], ls['persistent'], ls['fields_ok'], ls['record_ok'], ls['count_ok']) != (10, 10, 10, 10, 10, 10) or ls['entries'] != [0, 0, 1, 1, 1, 1, 1, 2, 2, 3] or \
                [(d['pid'], d['amount'], d['week']) for d in ls['last']] != [(2594, 590000, 53), (2595, 765000, 33), (2590, 715000, 6)]:
            raise SystemExit(f'T212 FAILED: the log: {ls}')
        print(f"T212 ok: {ls['saves']} saves: the log block is a queue (entries 1..n, newest first, entries 0 and {LAST} empty), each save's log is its predecessor's with the new sale in front "
              f"({ls['entries']}); {ls['fields_ok']} of 10 hold the rule's fields; the club's best-player record and squad count agree in {ls['record_ok']} and {ls['count_ok']}")
        out['log'] = json.loads(json.dumps(ls))
        out['saves'] = [sha(g) for _, g in games]
        weak = log_survey(games, sold, flag_of=lambda m, c: 1 - entry_flag(m, c))
        if weak['fields_ok'] >= 10 or replay_pairs(games, shift=0) == 9:
            raise SystemExit(f'T212 FAILED: a changed flag test or shift is not refused: {weak["fields_ok"]}')
        print(f"T212 replay ok: {replay_pairs(games)} of 9 consecutive pairs of saves: the later block is the earlier block with the new entries pushed in front (6350's shift of {SHIFT:#x} bytes); "
              f"an inverted flag leaves {weak['fields_ok']} of 10 saves with the rule's fields")
        out['replay'] = replay_pairs(games)
        rolled = T189.SAVES / 'new-season/SAVE1.1-0'
        if rolled.exists():
            nxt = rolled.read_bytes()
            if (nxt[GAME], nxt[GAME + 1]) != (0, 2) or nxt[LOG:LOG + 2 * BLOCK] != final[LOG:LOG + 2 * BLOCK]:
                raise SystemExit('T212 FAILED: the log does not survive the season rollover')
            print('T212 rollover ok: the new season (week 0, season 2) holds the log of the end of the last one, byte for byte (both blocks)')
            out['rollover'] = True
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T212 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T212', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
