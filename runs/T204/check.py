#!/usr/bin/env python3
"""T204: the weekly statement of a human manager's club: 06E8:067E with 0657, and the CASH FLOW screen 1B55:38EF (F201).

    python3 runs/T204/check.py --check       the listing, the labels, then (with .cache) the saved season
    python3 runs/T204/check.py --record      write statement-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F201 cites are present.
2. The labels (committed, the static data dump): the 17 texts of the CASH FLOW screen come in the order that pairs the screen's two columns row by row,
   which names the 15 fields the screen prints (`38EF`).
3. The season (private, .cache/saves; rule 14): in each of the ten saves of the season (weeks 4 to 56) the record of the one human manager has TOTAL IN equal to
   the sum of the seven income rows and TOTAL OUT equal to the sum of the eight expense rows (a posting made after the week is in neither), and in the
   two saves one league week apart (4, 5) the club funds move by exactly TOTAL IN - TOTAL OUT. A changed field list or sign is refused.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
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


T189 = _load(189)
DS, GAME, HUMAN = T189.DS, T189.GAME, T189.HUMAN
RECORD = HERE / 'statement-r0001.json'
STRIDE = 0x5E

# (field offset in the manager's record, the screen's label, the pending field it is moved from at the end of the week or None); screen order
IN_ROWS = [(0x1E, 'Gate receipts', 0x1A), (0x26, 'Prize money', 0x22), (0x06, 'TV coverage', None), (0x0A, 'Radio coverage', None),
           (0x2E, 'Players sold', 0x2A), (0x0E, 'Sponsorship', None), (0x12, 'Directors hand-out', None)]
OUT_ROWS = [(0x4A, 'Player salaries', None), (0x4E, 'Win bonuses', None), (0x04, 'Staff salaries', None), (0x46, 'Ground maintenance', None),
            (0x36, 'Players bought', 0x32), (0x3E, 'Contracts', 0x3A), (0x42, 'Interest', None), (0x16, 'Sundries', None)]
TOTAL_IN, TOTAL_OUT, CASH = 0x56, 0x5A, 0x52
# the label texts in the order they lie in the data segment (DS:7CC4 ...): the left column row, then the right column row
LABELS = ['Player salaries', 'Gate receipts', 'Win bonuses', 'Prize money', 'Staff salaries', 'TV coverage', 'Ground maintenance', 'Radio coverage',
          'Players bought', 'Players sold', 'Contracts', 'Sponsorship', 'Interest', 'Directors hand-out', 'Sundries', 'TOTAL IN', 'TOTAL OUT']

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_01.asm', '0657', 'push bp'),
    ('seg_06E8_01.asm', '0658', 'mov bp, sp'),
    ('seg_06E8_01.asm', '065A', 'les di, ptr [bp + 6]'),
    ('seg_06E8_01.asm', '065D', 'mov ax, word ptr es:[di]'),
    ('seg_06E8_01.asm', '0660', 'mov dx, word ptr es:[di + 2]'),
    ('seg_06E8_01.asm', '0664', 'les di, ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '0667', 'mov word ptr es:[di], ax'),
    ('seg_06E8_01.asm', '066A', 'mov word ptr es:[di + 2], dx'),
    ('seg_06E8_01.asm', '066E', 'les di, ptr [bp + 6]'),
    ('seg_06E8_01.asm', '0671', 'xor ax, ax'),
    ('seg_06E8_01.asm', '0673', 'mov word ptr es:[di], ax'),
    ('seg_06E8_01.asm', '0676', 'mov word ptr es:[di + 2], ax'),
    ('seg_06E8_01.asm', '067A', 'leave'),
    ('seg_06E8_01.asm', '067B', 'ret 0xa'),
    ('seg_06E8_01.asm', '067E', 'enter 0xc, 0'),
    ('seg_06E8_01.asm', '0682', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '0686', 'mov word ptr [bp - 6], di'),
    ('seg_06E8_01.asm', '0689', 'mov word ptr [bp - 4], es'),
    ('seg_06E8_01.asm', '068C', 'mov al, byte ptr es:[di + 3]'),
    ('seg_06E8_01.asm', '0690', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0692', 'mov word ptr [bp - 8], ax'),
    ('seg_06E8_01.asm', '0695', 'mov ax, 1'),
    ('seg_06E8_01.asm', '0698', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '069B', 'jbe 0x6a0'),
    ('seg_06E8_01.asm', '069D', 'jmp 0x8a1'),
    ('seg_06E8_01.asm', '06A0', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_01.asm', '06A3', 'jmp 0x6a8'),
    ('seg_06E8_01.asm', '06A5', 'inc word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '06A8', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_01.asm', '06AB', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '06AE', 'mov byte ptr es:[di + 4], al'),
    ('seg_06E8_01.asm', '06B2', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '06B5', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_06E8_01.asm', '06BA', 'jne 0x6bf'),
    ('seg_06E8_01.asm', '06BC', 'jmp 0x891'),
    ('seg_06E8_01.asm', '06BF', 'imul ax, word ptr [bp - 2], 0x5e'),
    ('seg_06E8_01.asm', '06C3', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '06C7', 'add di, ax'),
    ('seg_06E8_01.asm', '06C9', 'add di, 0xffa2'),
    ('seg_06E8_01.asm', '06CD', 'mov word ptr [bp - 0xc], di'),
    ('seg_06E8_01.asm', '06D0', 'mov word ptr [bp - 0xa], es'),
    ('seg_06E8_01.asm', '06D3', 'call 0x30'),
    ('seg_06E8_01.asm', '06D6', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '06D9', 'mov word ptr es:[di + 0x4a], ax'),
    ('seg_06E8_01.asm', '06DD', 'mov word ptr es:[di + 0x4c], dx'),
    ('seg_06E8_01.asm', '06E1', 'call 0x21a'),
    ('seg_06E8_01.asm', '06E4', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '06E7', 'mov word ptr es:[di + 4], ax'),
    ('seg_06E8_01.asm', '06EB', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '06EE', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '06F2', 'xor ah, ah'),
    ('seg_06E8_01.asm', '06F4', 'push ax'),
    ('seg_06E8_01.asm', '06F5', 'call 0x596'),
    ('seg_06E8_01.asm', '06F8', 'call 0x278'),
    ('seg_06E8_01.asm', '06FB', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '06FE', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '0702', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0704', 'push ax'),
    ('seg_06E8_01.asm', '0705', 'call 0x4db'),
    ('seg_06E8_01.asm', '0708', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '070B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '070F', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0711', 'push ax'),
    ('seg_06E8_01.asm', '0712', 'call 0x380'),
    ('seg_06E8_01.asm', '0715', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0718', 'cmp byte ptr es:[di], 0x3a'),
    ('seg_06E8_01.asm', '071C', 'jne 0x728'),
    ('seg_06E8_01.asm', '071E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '0722', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0724', 'push ax'),
    ('seg_06E8_01.asm', '0725', 'call 0x51b'),
    ('seg_06E8_01.asm', '0728', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '072B', 'mov ax, word ptr es:[di + 0x1a]'),
    ('seg_06E8_01.asm', '072F', 'mov dx, word ptr es:[di + 0x1c]'),
    ('seg_06E8_01.asm', '0733', 'add ax, word ptr es:[di + 0x22]'),
    ('seg_06E8_01.asm', '0737', 'adc dx, word ptr es:[di + 0x24]'),
    ('seg_06E8_01.asm', '073B', 'add ax, word ptr es:[di + 6]'),
    ('seg_06E8_01.asm', '073F', 'adc dx, word ptr es:[di + 8]'),
    ('seg_06E8_01.asm', '0743', 'add ax, word ptr es:[di + 0xa]'),
    ('seg_06E8_01.asm', '0747', 'adc dx, word ptr es:[di + 0xc]'),
    ('seg_06E8_01.asm', '074B', 'add ax, word ptr es:[di + 0xe]'),
    ('seg_06E8_01.asm', '074F', 'adc dx, word ptr es:[di + 0x10]'),
    ('seg_06E8_01.asm', '0753', 'add ax, word ptr es:[di + 0x2a]'),
    ('seg_06E8_01.asm', '0757', 'adc dx, word ptr es:[di + 0x2c]'),
    ('seg_06E8_01.asm', '075B', 'add ax, word ptr es:[di + 0x12]'),
    ('seg_06E8_01.asm', '075F', 'adc dx, word ptr es:[di + 0x14]'),
    ('seg_06E8_01.asm', '0763', 'mov word ptr es:[di + 0x56], ax'),
    ('seg_06E8_01.asm', '0767', 'mov word ptr es:[di + 0x58], dx'),
    ('seg_06E8_01.asm', '076B', 'cmp word ptr es:[di + 0x54], -1'),
    ('seg_06E8_01.asm', '0770', 'jg 0x77c'),
    ('seg_06E8_01.asm', '0772', 'jl 0x78b'),
    ('seg_06E8_01.asm', '0774', 'cmp word ptr es:[di + 0x52], 0xfd6c'),
    ('seg_06E8_01.asm', '077A', 'jb 0x78b'),
    ('seg_06E8_01.asm', '077C', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '077F', 'xor ax, ax'),
    ('seg_06E8_01.asm', '0781', 'mov word ptr es:[di + 0x42], ax'),
    ('seg_06E8_01.asm', '0785', 'mov word ptr es:[di + 0x44], ax'),
    ('seg_06E8_01.asm', '0789', 'jmp 0x7b6'),
    ('seg_06E8_01.asm', '078B', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '078E', 'mov ax, word ptr es:[di + 0x52]'),
    ('seg_06E8_01.asm', '0792', 'mov dx, word ptr es:[di + 0x54]'),
    ('seg_06E8_01.asm', '0796', 'or dx, dx'),
    ('seg_06E8_01.asm', '0798', 'jns 0x7a1'),
    ('seg_06E8_01.asm', '079A', 'not dx'),
    ('seg_06E8_01.asm', '079C', 'neg ax'),
    ('seg_06E8_01.asm', '079E', 'sbb dx, -1'),
    ('seg_06E8_01.asm', '07A1', 'mov cx, 0x294'),
    ('seg_06E8_01.asm', '07A4', 'xor bx, bx'),
    ('seg_06E8_01.asm', '07A6', 'call far 26C9:0A67'),
    ('seg_06E8_01.asm', '07AB', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '07AE', 'mov word ptr es:[di + 0x42], ax'),
    ('seg_06E8_01.asm', '07B2', 'mov word ptr es:[di + 0x44], dx'),
    ('seg_06E8_01.asm', '07B6', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '07B9', 'mov ax, word ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '07BD', 'xor dx, dx'),
    ('seg_06E8_01.asm', '07BF', 'mov cx, ax'),
    ('seg_06E8_01.asm', '07C1', 'mov bx, dx'),
    ('seg_06E8_01.asm', '07C3', 'mov ax, word ptr es:[di + 0x42]'),
    ('seg_06E8_01.asm', '07C7', 'mov dx, word ptr es:[di + 0x44]'),
    ('seg_06E8_01.asm', '07CB', 'add ax, word ptr es:[di + 0x32]'),
    ('seg_06E8_01.asm', '07CF', 'adc dx, word ptr es:[di + 0x34]'),
    ('seg_06E8_01.asm', '07D3', 'add ax, word ptr es:[di + 0x3a]'),
    ('seg_06E8_01.asm', '07D7', 'adc dx, word ptr es:[di + 0x3c]'),
    ('seg_06E8_01.asm', '07DB', 'add ax, word ptr es:[di + 0x16]'),
    ('seg_06E8_01.asm', '07DF', 'adc dx, word ptr es:[di + 0x18]'),
    ('seg_06E8_01.asm', '07E3', 'add ax, word ptr es:[di + 0x46]'),
    ('seg_06E8_01.asm', '07E7', 'adc dx, word ptr es:[di + 0x48]'),
    ('seg_06E8_01.asm', '07EB', 'add ax, word ptr es:[di + 0x4a]'),
    ('seg_06E8_01.asm', '07EF', 'adc dx, word ptr es:[di + 0x4c]'),
    ('seg_06E8_01.asm', '07F3', 'add ax, cx'),
    ('seg_06E8_01.asm', '07F5', 'adc dx, bx'),
    ('seg_06E8_01.asm', '07F7', 'add ax, word ptr es:[di + 0x4e]'),
    ('seg_06E8_01.asm', '07FB', 'adc dx, word ptr es:[di + 0x50]'),
    ('seg_06E8_01.asm', '07FF', 'mov word ptr es:[di + 0x5a], ax'),
    ('seg_06E8_01.asm', '0803', 'mov word ptr es:[di + 0x5c], dx'),
    ('seg_06E8_01.asm', '0807', 'mov ax, word ptr es:[di + 0x5a]'),
    ('seg_06E8_01.asm', '080B', 'mov dx, word ptr es:[di + 0x5c]'),
    ('seg_06E8_01.asm', '080F', 'not dx'),
    ('seg_06E8_01.asm', '0811', 'neg ax'),
    ('seg_06E8_01.asm', '0813', 'sbb dx, -1'),
    ('seg_06E8_01.asm', '0816', 'add ax, word ptr es:[di + 0x56]'),
    ('seg_06E8_01.asm', '081A', 'adc dx, word ptr es:[di + 0x58]'),
    ('seg_06E8_01.asm', '081E', 'add word ptr es:[di + 0x52], ax'),
    ('seg_06E8_01.asm', '0822', 'adc word ptr es:[di + 0x54], dx'),
    ('seg_06E8_01.asm', '0826', 'add di, 0x1e'),
    ('seg_06E8_01.asm', '082A', 'push es'),
    ('seg_06E8_01.asm', '082B', 'push di'),
    ('seg_06E8_01.asm', '082C', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '082F', 'add di, 0x1a'),
    ('seg_06E8_01.asm', '0833', 'push es'),
    ('seg_06E8_01.asm', '0834', 'push di'),
    ('seg_06E8_01.asm', '0835', 'push bp'),
    ('seg_06E8_01.asm', '0836', 'call 0x657'),
    ('seg_06E8_01.asm', '0839', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '083C', 'add di, 0x26'),
    ('seg_06E8_01.asm', '0840', 'push es'),
    ('seg_06E8_01.asm', '0841', 'push di'),
    ('seg_06E8_01.asm', '0842', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0845', 'add di, 0x22'),
    ('seg_06E8_01.asm', '0849', 'push es'),
    ('seg_06E8_01.asm', '084A', 'push di'),
    ('seg_06E8_01.asm', '084B', 'push bp'),
    ('seg_06E8_01.asm', '084C', 'call 0x657'),
    ('seg_06E8_01.asm', '084F', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0852', 'add di, 0x2e'),
    ('seg_06E8_01.asm', '0856', 'push es'),
    ('seg_06E8_01.asm', '0857', 'push di'),
    ('seg_06E8_01.asm', '0858', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '085B', 'add di, 0x2a'),
    ('seg_06E8_01.asm', '085F', 'push es'),
    ('seg_06E8_01.asm', '0860', 'push di'),
    ('seg_06E8_01.asm', '0861', 'push bp'),
    ('seg_06E8_01.asm', '0862', 'call 0x657'),
    ('seg_06E8_01.asm', '0865', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0868', 'add di, 0x3e'),
    ('seg_06E8_01.asm', '086C', 'push es'),
    ('seg_06E8_01.asm', '086D', 'push di'),
    ('seg_06E8_01.asm', '086E', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0871', 'add di, 0x3a'),
    ('seg_06E8_01.asm', '0875', 'push es'),
    ('seg_06E8_01.asm', '0876', 'push di'),
    ('seg_06E8_01.asm', '0877', 'push bp'),
    ('seg_06E8_01.asm', '0878', 'call 0x657'),
    ('seg_06E8_01.asm', '087B', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '087E', 'add di, 0x36'),
    ('seg_06E8_01.asm', '0882', 'push es'),
    ('seg_06E8_01.asm', '0883', 'push di'),
    ('seg_06E8_01.asm', '0884', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0887', 'add di, 0x32'),
    ('seg_06E8_01.asm', '088B', 'push es'),
    ('seg_06E8_01.asm', '088C', 'push di'),
    ('seg_06E8_01.asm', '088D', 'push bp'),
    ('seg_06E8_01.asm', '088E', 'call 0x657'),
    ('seg_06E8_01.asm', '0891', 'call far 1B55:38EF'),
    ('seg_06E8_01.asm', '0896', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0899', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '089C', 'je 0x8a1'),
    ('seg_06E8_01.asm', '089E', 'jmp 0x6a5'),
    ('seg_06E8_01.asm', '08A1', 'leave'),
    ('seg_06E8_01.asm', '08A2', 'retf'),
    ('seg_1B55_06.asm', '38EF', 'enter 8, 0'),
    ('seg_1B55_06.asm', '38F3', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_06.asm', '38F7', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_06.asm', '38FA', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_06.asm', '38FD', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_06.asm', '3901', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3903', 'mov di, ax'),
    ('seg_1B55_06.asm', '3905', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_1B55_06.asm', '395A', 'push word ptr es:[di + 0x20]'),
    ('seg_1B55_06.asm', '395E', 'push word ptr es:[di + 0x1e]'),
    ('seg_1B55_06.asm', '3962', 'push 6'),
    ('seg_1B55_06.asm', '3964', 'push 0x26'),
    ('seg_1B55_06.asm', '3966', 'push cs'),
    ('seg_1B55_06.asm', '3967', 'call 0x101e'),
    ('seg_1B55_06.asm', '396A', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '396D', 'push word ptr es:[di + 0x28]'),
    ('seg_1B55_06.asm', '3971', 'push word ptr es:[di + 0x26]'),
    ('seg_1B55_06.asm', '3975', 'push 8'),
    ('seg_1B55_06.asm', '3977', 'push 0x26'),
    ('seg_1B55_06.asm', '3979', 'push cs'),
    ('seg_1B55_06.asm', '397A', 'call 0x101e'),
    ('seg_1B55_06.asm', '397D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3980', 'push word ptr es:[di + 8]'),
    ('seg_1B55_06.asm', '3984', 'push word ptr es:[di + 6]'),
    ('seg_1B55_06.asm', '3988', 'push 0xa'),
    ('seg_1B55_06.asm', '398A', 'push 0x26'),
    ('seg_1B55_06.asm', '398C', 'push cs'),
    ('seg_1B55_06.asm', '398D', 'call 0x101e'),
    ('seg_1B55_06.asm', '3990', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3993', 'push word ptr es:[di + 0xc]'),
    ('seg_1B55_06.asm', '3997', 'push word ptr es:[di + 0xa]'),
    ('seg_1B55_06.asm', '399B', 'push 0xc'),
    ('seg_1B55_06.asm', '399D', 'push 0x26'),
    ('seg_1B55_06.asm', '399F', 'push cs'),
    ('seg_1B55_06.asm', '39A0', 'call 0x101e'),
    ('seg_1B55_06.asm', '39A3', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '39A6', 'push word ptr es:[di + 0x30]'),
    ('seg_1B55_06.asm', '39AA', 'push word ptr es:[di + 0x2e]'),
    ('seg_1B55_06.asm', '39AE', 'push 0xe'),
    ('seg_1B55_06.asm', '39B0', 'push 0x26'),
    ('seg_1B55_06.asm', '39B2', 'push cs'),
    ('seg_1B55_06.asm', '39B3', 'call 0x101e'),
    ('seg_1B55_06.asm', '39B6', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '39B9', 'push word ptr es:[di + 0x10]'),
    ('seg_1B55_06.asm', '39BD', 'push word ptr es:[di + 0xe]'),
    ('seg_1B55_06.asm', '39C1', 'push 0x10'),
    ('seg_1B55_06.asm', '39C3', 'push 0x26'),
    ('seg_1B55_06.asm', '39C5', 'push cs'),
    ('seg_1B55_06.asm', '39C6', 'call 0x101e'),
    ('seg_1B55_06.asm', '39C9', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '39CC', 'push word ptr es:[di + 0x14]'),
    ('seg_1B55_06.asm', '39D0', 'push word ptr es:[di + 0x12]'),
    ('seg_1B55_06.asm', '39D4', 'push 0x12'),
    ('seg_1B55_06.asm', '39D6', 'push 0x26'),
    ('seg_1B55_06.asm', '39D8', 'push cs'),
    ('seg_1B55_06.asm', '39D9', 'call 0x101e'),
    ('seg_1B55_06.asm', '39DC', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '39DF', 'push word ptr es:[di + 0x58]'),
    ('seg_1B55_06.asm', '39E3', 'push word ptr es:[di + 0x56]'),
    ('seg_1B55_06.asm', '39E7', 'push 0x14'),
    ('seg_1B55_06.asm', '39E9', 'push 0x26'),
    ('seg_1B55_06.asm', '39EB', 'push cs'),
    ('seg_1B55_06.asm', '39EC', 'call 0x101e'),
    ('seg_1B55_06.asm', '39EF', 'mov word ptr [0xdd64], 0x40'),
    ('seg_1B55_06.asm', '39F5', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '39F8', 'push word ptr es:[di + 0x4c]'),
    ('seg_1B55_06.asm', '39FC', 'push word ptr es:[di + 0x4a]'),
    ('seg_1B55_06.asm', '3A00', 'push 4'),
    ('seg_1B55_06.asm', '3A02', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A04', 'push cs'),
    ('seg_1B55_06.asm', '3A05', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A08', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A0B', 'push word ptr es:[di + 0x50]'),
    ('seg_1B55_06.asm', '3A0F', 'push word ptr es:[di + 0x4e]'),
    ('seg_1B55_06.asm', '3A13', 'push 6'),
    ('seg_1B55_06.asm', '3A15', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A17', 'push cs'),
    ('seg_1B55_06.asm', '3A18', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A1B', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A1E', 'mov ax, word ptr es:[di + 4]'),
    ('seg_1B55_06.asm', '3A22', 'xor dx, dx'),
    ('seg_1B55_06.asm', '3A24', 'push dx'),
    ('seg_1B55_06.asm', '3A25', 'push ax'),
    ('seg_1B55_06.asm', '3A26', 'push 8'),
    ('seg_1B55_06.asm', '3A28', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A2A', 'push cs'),
    ('seg_1B55_06.asm', '3A2B', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A2E', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A31', 'push word ptr es:[di + 0x48]'),
    ('seg_1B55_06.asm', '3A35', 'push word ptr es:[di + 0x46]'),
    ('seg_1B55_06.asm', '3A39', 'push 0xa'),
    ('seg_1B55_06.asm', '3A3B', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A3D', 'push cs'),
    ('seg_1B55_06.asm', '3A3E', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A41', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A44', 'push word ptr es:[di + 0x38]'),
    ('seg_1B55_06.asm', '3A48', 'push word ptr es:[di + 0x36]'),
    ('seg_1B55_06.asm', '3A4C', 'push 0xc'),
    ('seg_1B55_06.asm', '3A4E', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A50', 'push cs'),
    ('seg_1B55_06.asm', '3A51', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A54', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A57', 'push word ptr es:[di + 0x40]'),
    ('seg_1B55_06.asm', '3A5B', 'push word ptr es:[di + 0x3e]'),
    ('seg_1B55_06.asm', '3A5F', 'push 0xe'),
    ('seg_1B55_06.asm', '3A61', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A63', 'push cs'),
    ('seg_1B55_06.asm', '3A64', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A67', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A6A', 'push word ptr es:[di + 0x44]'),
    ('seg_1B55_06.asm', '3A6E', 'push word ptr es:[di + 0x42]'),
    ('seg_1B55_06.asm', '3A72', 'push 0x10'),
    ('seg_1B55_06.asm', '3A74', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A76', 'push cs'),
    ('seg_1B55_06.asm', '3A77', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A7A', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A7D', 'push word ptr es:[di + 0x18]'),
    ('seg_1B55_06.asm', '3A81', 'push word ptr es:[di + 0x16]'),
    ('seg_1B55_06.asm', '3A85', 'push 0x12'),
    ('seg_1B55_06.asm', '3A87', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A89', 'push cs'),
    ('seg_1B55_06.asm', '3A8A', 'call 0x101e'),
    ('seg_1B55_06.asm', '3A8D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3A90', 'push word ptr es:[di + 0x5c]'),
    ('seg_1B55_06.asm', '3A94', 'push word ptr es:[di + 0x5a]'),
    ('seg_1B55_06.asm', '3A98', 'push 0x14'),
    ('seg_1B55_06.asm', '3A9A', 'push 0x4f'),
    ('seg_1B55_06.asm', '3A9C', 'push cs'),
    ('seg_1B55_06.asm', '3A9D', 'call 0x101e'),
    ('seg_06E8_01.asm', '01A5', 'mov word ptr es:[di - 0x10], cx'),
    ('seg_06E8_01.asm', '01A9', 'mov word ptr es:[di - 0xe], bx'),
    ('seg_06E8_01.asm', '01C3', 'mov word ptr es:[di - 0x10], ax'),
    ('seg_06E8_01.asm', '01C7', 'mov word ptr es:[di - 0xe], ax'),
    ('seg_06E8_01.asm', '029B', 'mov word ptr es:[di + 6], ax'),
    ('seg_06E8_01.asm', '029F', 'mov word ptr es:[di + 8], ax'),
    ('seg_06E8_01.asm', '02A5', 'mov word ptr es:[di + 0xa], ax'),
    ('seg_06E8_01.asm', '02A9', 'mov word ptr es:[di + 0xc], ax'),
    ('seg_06E8_01.asm', '032C', 'mov word ptr es:[di + 6], 0x2710'),
    ('seg_06E8_01.asm', '0332', 'mov word ptr es:[di + 8], 0'),
    ('seg_06E8_01.asm', '0372', 'mov word ptr es:[di + 0xa], 0x3e8'),
    ('seg_06E8_01.asm', '0378', 'mov word ptr es:[di + 0xc], 0'),
    ('seg_06E8_01.asm', '03B6', 'mov word ptr es:[di + 0x12], ax'),
    ('seg_06E8_01.asm', '03BA', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_06E8_01.asm', '049E', 'mov word ptr es:[di + 0x12], ax'),
    ('seg_06E8_01.asm', '04A2', 'mov word ptr es:[di + 0x14], dx'),
    ('seg_06E8_01.asm', '03FF', 'mov word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '0403', 'mov word ptr es:[di + 0x18], ax'),
    ('seg_06E8_01.asm', '0437', 'mov word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '043B', 'mov word ptr es:[di + 0x18], dx'),
    ('seg_06E8_01.asm', '04CF', 'add word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '04D3', 'adc word ptr es:[di + 0x18], dx'),
    ('seg_06E8_01.asm', '050F', 'mov word ptr es:[di + 0x46], ax'),
    ('seg_06E8_01.asm', '0513', 'mov word ptr es:[di + 0x48], dx'),
    ('seg_06E8_01.asm', '058A', 'add word ptr es:[di - 0x3c], cx'),
    ('seg_06E8_01.asm', '058E', 'adc word ptr es:[di - 0x3a], bx'),
    ('seg_06E8_01.asm', '05C7', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '05CB', 'mov word ptr es:[di + 0x10], ax'),
    ('seg_06E8_01.asm', '0609', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '060D', 'mov word ptr es:[di + 0x10], dx'),
    ('seg_06E8_01.asm', '0626', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '062A', 'mov word ptr es:[di + 0x10], dx'),
    ('seg_06E8_01.asm', '064B', 'add word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '064F', 'adc word ptr es:[di + 0x10], dx'),
]
PENDING = [(0x1A, 0x1E), (0x22, 0x26), (0x2A, 0x2E), (0x32, 0x36), (0x3A, 0x3E)]        # (source, destination) of the 0657 calls
INTEREST_FLOOR = -660        # no interest at or above it (06E8:076B-077A); below it |cash| / 0x294
INTEREST_DIVISOR = 0x294


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def screen_texts():
    """The label strings of the CASH FLOW screen picture (DS:7CC4 ...), in memory order."""
    raw = bytes(DS[i] for i in range(0x7CC4, 0x8300))
    return [m.group().decode().strip() for m in re.finditer(rb'[A-Za-z][A-Za-z \-]{3,}', raw)]


def table_errors():
    errs = []
    texts = screen_texts()
    at = [texts.index(t) for t in LABELS if t in texts]
    if len(at) != len(LABELS) or at != sorted(at):
        errs.append('DS:7CC4 labels')
    rows = [r[1] for r in OUT_ROWS] + [r[1] for r in IN_ROWS]
    pairs = [LABELS[2 * i + k] for i in range(7) for k in (0, 1)]
    if pairs[::2] != [r[1] for r in OUT_ROWS[:7]] or pairs[1::2] != [r[1] for r in IN_ROWS] or LABELS[14] != OUT_ROWS[7][1]:
        errs.append('row order')
    if sorted(rows) != sorted(LABELS[:15]):
        errs.append('row labels')
    return errs


def sdword(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x & 0x80000000 else x


def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def interest(cash):
    """06E8:076B-07B6: nothing at or above -660, else |cash| / 660 truncated."""
    return 0 if cash >= INTEREST_FLOOR else trunc_div(abs(cash), INTEREST_DIVISOR)


def settle(rec, cash_first=True):
    """06E8:0728-088E on one manager's record (a dict offset -> value): the totals, the interest, the cash, the moves of the pending postings.

    The interest is read from the cash before this week's totals are added (076B reads +0x52; 081E adds to it later)."""
    rec = dict(rec)
    rec[TOTAL_IN] = sdword(sum(rec[o] for o in (0x1A, 0x22, 0x06, 0x0A, 0x0E, 0x2A, 0x12)))
    rec[0x42] = interest(rec[CASH])
    rec[TOTAL_OUT] = sdword(sum(rec[o] for o in (0x42, 0x32, 0x3A, 0x16, 0x46, 0x4A, 0x04, 0x4E)))
    rec[CASH] = sdword(rec[CASH] + rec[TOTAL_IN] - rec[TOTAL_OUT])
    for src, dst in PENDING:
        rec[dst], rec[src] = rec[src], 0
    return rec


def record_of(img, m=1):
    base = T189.OFF['[DS:DCC4]'] + (m - 1) * STRIDE
    rec = {0x04: int.from_bytes(img[base + 4:base + 6], 'little')}
    for o in range(0x06, STRIDE, 4):
        rec[o] = int.from_bytes(img[base + o:base + o + 4], 'little', signed=True)
    return rec


def in_sum(rec, fields):
    return sdword(sum(rec[o] for o in fields))


IN_FIELDS = [r[0] for r in IN_ROWS]
OUT_FIELDS = [r[0] for r in OUT_ROWS]
MUTATIONS = {
    'in_no_gate': ('IN', IN_FIELDS[1:]), 'in_no_prize': ('IN', [o for o in IN_FIELDS if o != 0x26]), 'in_no_tv': ('IN', [o for o in IN_FIELDS if o != 0x06]),
    'in_no_radio': ('IN', [o for o in IN_FIELDS if o != 0x0A]), 'in_no_sold': ('IN', [o for o in IN_FIELDS if o != 0x2E]),
    'in_no_sponsor': ('IN', [o for o in IN_FIELDS if o != 0x0E]), 'in_no_directors': ('IN', [o for o in IN_FIELDS if o != 0x12]),
    'out_no_salaries': ('OUT', [o for o in OUT_FIELDS if o != 0x4A]), 'out_no_bonus': ('OUT', [o for o in OUT_FIELDS if o != 0x4E]),
    'out_no_staff': ('OUT', [o for o in OUT_FIELDS if o != 0x04]), 'out_no_ground': ('OUT', [o for o in OUT_FIELDS if o != 0x46]),
    'out_no_bought': ('OUT', [o for o in OUT_FIELDS if o != 0x36]), 'out_no_contracts': ('OUT', [o for o in OUT_FIELDS if o != 0x3E]),
    'out_no_interest': ('OUT', [o for o in OUT_FIELDS if o != 0x42]), 'out_no_sundries': ('OUT', [o for o in OUT_FIELDS if o != 0x16]),
    'out_pending_contracts': ('OUT', OUT_FIELDS + [0x3A]), 'out_pending_bought': ('OUT', OUT_FIELDS + [0x32]),
    'in_pending_gate': ('IN', IN_FIELDS + [0x1A]), 'in_pending_prize': ('IN', IN_FIELDS + [0x22]), 'in_pending_sold': ('IN', IN_FIELDS + [0x2A]),
}


DATA_REFUSED = ['in_no_gate', 'in_no_prize', 'in_no_radio', 'in_no_tv', 'out_no_bonus', 'out_no_ground', 'out_no_salaries', 'out_no_staff',
                'out_no_sundries', 'out_pending_contracts']


def identity_counts(recs, fields, key):
    return sum(in_sum(r, fields) == r[key] for _, r in recs)


def survey(games):
    recs = []
    for _, img in games:
        if img[GAME + 3] != 1 or img[T189.OFF['DS:DCBA']] != HUMAN:
            raise SystemExit('T204 FAILED: not one human manager of club 130')
        recs.append((img[GAME], record_of(img)))
    cnt = {'saves': len(recs), 'in_ok': identity_counts(recs, IN_FIELDS, TOTAL_IN), 'out_ok': identity_counts(recs, OUT_FIELDS, TOTAL_OUT)}
    by = dict(recs)
    cnt['chain_4_5'] = int(by[5][CASH] == by[4][CASH] + by[5][TOTAL_IN] - by[5][TOTAL_OUT])
    cnt['interest_zero'] = sum(r[0x42] == 0 for _, r in recs)
    cnt['cash_positive'] = sum(r[CASH] > 0 for _, r in recs)
    cnt['pending_nonzero'] = sorted((w, o) for w, r in recs for o in (0x1A, 0x22, 0x2A, 0x32, 0x3A) if r[o] != 0)
    cnt['nonzero'] = {f'{o:02x}': sum(r[o] != 0 for _, r in recs) for o in IN_FIELDS + OUT_FIELDS}
    cnt['mutations'] = {m: identity_counts(recs, f, TOTAL_IN if side == 'IN' else TOTAL_OUT) for m, (side, f) in MUTATIONS.items()}
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T204 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T204 listing ok: {len(CITED)} cited instructions and the 17 labels of the screen')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T204 states skipped: no saves under .cache (rule 14)')
        return
    final = path.read_bytes()
    games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
    cnt = survey(games)
    n = cnt['saves']
    if (cnt['in_ok'], cnt['out_ok'], cnt['chain_4_5'], cnt['interest_zero'], cnt['cash_positive']) != (n, n, 1, n, n):
        raise SystemExit(f'T204 FAILED: {cnt}')
    print(f"T204 ok: {n} saves: TOTAL IN and TOTAL OUT equal the sums of their rows; weeks 4 to 5: funds move by IN - OUT; no interest with positive funds;")
    print(f"  postings made after the week (not in the totals): {cnt['pending_nonzero']}")
    refused = sorted(m for m, v in cnt['mutations'].items() if v < n)
    unwitnessed = sorted(set(MUTATIONS) - set(refused))
    print(f'  {len(refused)} changed field lists are refused by the saves; not witnessed (the fields are 0 in all ten): {", ".join(unwitnessed)}')
    if refused != sorted(DATA_REFUSED):
        raise SystemExit(f'T204 FAILED: the saves refuse {refused}, not {sorted(DATA_REFUSED)}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != json.loads(json.dumps(cnt)):
        raise SystemExit('T204 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T204', 'counts': cnt, 'saves': [sha(g) for _, g in games]}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')

if __name__ == '__main__':
    sys.exit(main())
