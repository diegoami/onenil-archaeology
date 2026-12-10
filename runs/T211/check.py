#!/usr/bin/env python3
"""T211: the transfer postings of the weekly statement: the player's transfer value 1B55:485D, the human's bid screen 01EF:0B1F with the club's answer 01EF:070C, 07CC and the purchase's postings, and the sale offer 06E8:36EA with its posting (F208).

    python3 runs/T211/check.py --check       the listing and the tables (committed), the committed screens and bid records, then (with .cache) the ten saves
    python3 runs/T211/check.py --record      write transfer-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F208 cites are present.
2. The tables (committed, static data dump): the wage words DS:9828 (258 words: the transfer value is a word times 1000, F203), the level adjustments DS:1274, the age limits DS:1284, the sale percentages DS:0379
   and the bid steps DS:00EC are pinned by digest.
3. The records (committed, `runs/T50/session-r0001/step-*.json`, `runs/*/session-*/step-*.json`): the bid screen of T50 offers 370,000 for the goalkeeper J Gould (age 26, Wage 740), which the value rule gives exactly; three End
   keys take it to 70,000 and three Home keys back (the bid steps); in the 61 distinct CASH FLOW statements Players bought is 0 or 370,000 and Players sold 0 or three values, each 1000 times a word of the table.
4. The saves (private, .cache/saves; rule 14): the ten saves hold no pending purchase or sale and no printed one (the statement has moved the three sales on; the log of F209 holds them).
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


T210 = _load(210)
T209, T208, T207, T206, T205, T204 = T210.T209, T210.T208, T210.T207, T210.T206, T210.T205, T210.T204
T193, T189 = T210.T193, T210.T189
DS, GAME, HUMAN = T189.DS, T189.GAME, T189.HUMAN
RECORD = HERE / 'transfer-r0001.json'
TABLE_SHAS = {
    (0x9828, 516): '3d59fd55428b69c8ded422f7e9c7e123b7f9b1b1d2a86ac2196d5589c28a66ce',
    (0x1274, 16): 'fbc80ad4c78d3785588439f105dd8ed24aa71985cc017e8d7c5cf20d9c61abf2',
    (0x1284, 2): 'c9639fbd20b05d9d8e23967ac4dba3e3661cc533cfab113ddee931573570abea',
    (0x379, 4): '2ebba17d64d6bd9959bd176ee0b6a8fd71eae21c25b0c591ef0f3ed560662f8c',
    (0xEC, 52): '4ec2b2135cdeb7e38c41ef015c5d32e0507a3bcbc678921d21f6478e2156169b',
}
WORDS = [DS[0x9828 + 2 * i] | DS[0x9828 + 2 * i + 1] << 8 for i in range(258)]        # 485D reads the index 0 ... 256 (499A: the word at 9828 + 2 index)
LEVEL_ADJ = [b - 256 if b > 127 else b for b in (DS[0x1274 + i] for i in range(16))]
AGE_LIMIT = [DS[0x1284], DS[0x1285]]                                                    # outfield, goalkeeper (48A0-48AD: the index is 1 for a goalkeeper)
SALE_PERCENT = [DS[0x37A], DS[0x37B], DS[0x37C]]                                        # 3656-364B: the word DS:0379 + random(3), 1 ... 3
STEPS = {k: int.from_bytes(bytes(DS[0xEC + 4 * k + i] for i in range(4)), 'little', signed=True) for k in range(5, 13)}
FULL_FACTOR = 16            # 48C2, 48D8: the age factor is at most 16
INDEX_CAP = 0x100           # 496E-498F: the table index is at most 256
VALUE_UNIT = 1000           # 49B1: the word times 0x3E8
BID_MAX = 0x5F5E0FF         # 0C7C-0C91: the bid is at most 99,999,999
LEVEL_POINTS = 0x50         # 0B58, 0759: the comparison and the club formula subtract 0x50
NO_MARK_NUM, NO_MARK_DEN = 4, 3         # 342F: a player with mark 0 is asked for four thirds
GOALKEEPER_KEYS = ('Home', 'End')
KEYS = {'Home': 9, 'End': 10}           # [derived] the steps of +100,000 and -100,000 fit the keys 9 and 10 (232A:099B's key table is not read)

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_07.asm', '485D', 'enter 0x1a, 0'),
    ('seg_1B55_07.asm', '4861', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4864', 'shl ax, 3'),
    ('seg_1B55_07.asm', '4867', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_07.asm', '486B', 'add di, ax'),
    ('seg_1B55_07.asm', '486D', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_07.asm', '4870', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_07.asm', '4873', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_07.asm', '4877', 'les di, ptr [0xd7be]'),
    ('seg_1B55_07.asm', '487B', 'add di, ax'),
    ('seg_1B55_07.asm', '487D', 'mov word ptr [bp - 0x16], di'),
    ('seg_1B55_07.asm', '4880', 'mov word ptr [bp - 0x14], es'),
    ('seg_1B55_07.asm', '4883', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '4886', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '488B', 'mov al, 0'),
    ('seg_1B55_07.asm', '488D', 'jne 0x4890'),
    ('seg_1B55_07.asm', '488F', 'inc ax'),
    ('seg_1B55_07.asm', '4890', 'cwde'),
    ('seg_1B55_07.asm', '4891', 'mov di, ax'),
    ('seg_1B55_07.asm', '4893', 'mov al, byte ptr [di + 0x1284]'),
    ('seg_1B55_07.asm', '4897', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '489A', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '489E', 'jae 0x48d8'),
    ('seg_1B55_07.asm', '48A0', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '48A5', 'mov al, 0'),
    ('seg_1B55_07.asm', '48A7', 'jne 0x48aa'),
    ('seg_1B55_07.asm', '48A9', 'inc ax'),
    ('seg_1B55_07.asm', '48AA', 'cwde'),
    ('seg_1B55_07.asm', '48AB', 'mov di, ax'),
    ('seg_1B55_07.asm', '48AD', 'mov al, byte ptr [di + 0x1284]'),
    ('seg_1B55_07.asm', '48B1', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48B3', 'mov dx, ax'),
    ('seg_1B55_07.asm', '48B5', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '48B8', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '48BC', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48BE', 'sub ax, dx'),
    ('seg_1B55_07.asm', '48C0', 'mov dx, ax'),
    ('seg_1B55_07.asm', '48C2', 'mov ax, 0x10'),
    ('seg_1B55_07.asm', '48C5', 'sub ax, dx'),
    ('seg_1B55_07.asm', '48C7', 'cdq'),
    ('seg_1B55_07.asm', '48C8', 'push dx'),
    ('seg_1B55_07.asm', '48C9', 'push ax'),
    ('seg_1B55_07.asm', '48CA', 'push 0'),
    ('seg_1B55_07.asm', '48CC', 'push 0'),
    ('seg_1B55_07.asm', '48CE', 'call far 24BC:04C0'),
    ('seg_1B55_07.asm', '48D3', 'mov word ptr [bp - 0xe], ax'),
    ('seg_1B55_07.asm', '48D6', 'jmp 0x48dd'),
    ('seg_1B55_07.asm', '48D8', 'mov word ptr [bp - 0xe], 0x10'),
    ('seg_1B55_07.asm', '48DD', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '48E0', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_07.asm', '48E4', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48E6', 'xor dx, dx'),
    ('seg_1B55_07.asm', '48E8', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '48EB', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '48EE', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '48F1', 'xor ah, ah'),
    ('seg_1B55_07.asm', '48F3', 'imul ax, ax, 0x3e'),
    ('seg_1B55_07.asm', '48F6', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '48FA', 'add di, ax'),
    ('seg_1B55_07.asm', '48FC', 'mov al, byte ptr es:[di - 7]'),
    ('seg_1B55_07.asm', '4900', 'cwde'),
    ('seg_1B55_07.asm', '4901', 'mov di, ax'),
    ('seg_1B55_07.asm', '4903', 'mov al, byte ptr [di + 0x1274]'),
    ('seg_1B55_07.asm', '4907', 'cwde'),
    ('seg_1B55_07.asm', '4908', 'cdq'),
    ('seg_1B55_07.asm', '4909', 'add word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '490C', 'adc word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '490F', 'cmp word ptr [bp - 0xa], 0'),
    ('seg_1B55_07.asm', '4913', 'jl 0x491d'),
    ('seg_1B55_07.asm', '4915', 'jg 0x4925'),
    ('seg_1B55_07.asm', '4917', 'cmp word ptr [bp - 0xc], 0'),
    ('seg_1B55_07.asm', '491B', 'jae 0x4925'),
    ('seg_1B55_07.asm', '491D', 'xor ax, ax'),
    ('seg_1B55_07.asm', '491F', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '4922', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_07.asm', '4925', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '4928', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '492B', 'xor ah, ah'),
    ('seg_1B55_07.asm', '492D', 'imul ax, ax, 0x3e'),
    ('seg_1B55_07.asm', '4930', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '4934', 'add di, ax'),
    ('seg_1B55_07.asm', '4936', 'add di, 0xffc2'),
    ('seg_1B55_07.asm', '493A', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_07.asm', '493D', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_07.asm', '4942', 'je 0x496e'),
    ('seg_1B55_07.asm', '4944', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '4948', 'xor ah, ah'),
    ('seg_1B55_07.asm', '494A', 'inc ax'),
    ('seg_1B55_07.asm', '494B', 'inc ax'),
    ('seg_1B55_07.asm', '494C', 'mov dx, ax'),
    ('seg_1B55_07.asm', '494E', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '4952', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4954', 'cmp ax, dx'),
    ('seg_1B55_07.asm', '4956', 'jg 0x496e'),
    ('seg_1B55_07.asm', '4958', 'les di, ptr [bp - 0x16]'),
    ('seg_1B55_07.asm', '495B', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '495F', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4961', 'mov cx, 0xa'),
    ('seg_1B55_07.asm', '4964', 'div cx'),
    ('seg_1B55_07.asm', '4966', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4968', 'add word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '496B', 'adc word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '496E', 'push 0'),
    ('seg_1B55_07.asm', '4970', 'push 0x100'),
    ('seg_1B55_07.asm', '4973', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4976', 'xor dx, dx'),
    ('seg_1B55_07.asm', '4978', 'mov cx, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '497B', 'mov bx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '497E', 'call far 26C9:0A2A'),
    ('seg_1B55_07.asm', '4983', 'mov cx, 0x10'),
    ('seg_1B55_07.asm', '4986', 'xor bx, bx'),
    ('seg_1B55_07.asm', '4988', 'call far 26C9:0A67'),
    ('seg_1B55_07.asm', '498D', 'push dx'),
    ('seg_1B55_07.asm', '498E', 'push ax'),
    ('seg_1B55_07.asm', '498F', 'call far 24BC:04FA'),
    ('seg_1B55_07.asm', '4994', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '4997', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '499A', 'mov di, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '499D', 'shl di, 1'),
    ('seg_1B55_07.asm', '499F', 'mov ax, word ptr [di - 0x67d8]'),
    ('seg_1B55_07.asm', '49A3', 'xor dx, dx'),
    ('seg_1B55_07.asm', '49A5', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '49A8', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '49AB', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '49AE', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '49B1', 'mov cx, 0x3e8'),
    ('seg_1B55_07.asm', '49B4', 'xor bx, bx'),
    ('seg_1B55_07.asm', '49B6', 'call far 26C9:0A2A'),
    ('seg_1B55_07.asm', '49BB', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '49BE', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_07.asm', '49C1', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '49C4', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '49C7', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '49CA', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_07.asm', '49CD', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '49D0', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '49D3', 'leave'),
    ('seg_1B55_07.asm', '49D4', 'retf 2'),
    ('seg_01EF_01.asm', '070C', 'enter 0x10, 0'),
    ('seg_01EF_01.asm', '0710', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '0713', 'shl ax, 3'),
    ('seg_01EF_01.asm', '0716', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '071A', 'add di, ax'),
    ('seg_01EF_01.asm', '071C', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_01.asm', '071F', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_01.asm', '0722', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_01EF_01.asm', '0726', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '072A', 'add di, ax'),
    ('seg_01EF_01.asm', '072C', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '0730', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0733', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0737', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0739', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '073C', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0740', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0742', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0745', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0748', 'call far 1B55:265B'),
    ('seg_01EF_01.asm', '074D', 'cdq'),
    ('seg_01EF_01.asm', '074E', 'push dx'),
    ('seg_01EF_01.asm', '074F', 'push ax'),
    ('seg_01EF_01.asm', '0750', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0753', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0757', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0759', 'add ax, 0xffb0'),
    ('seg_01EF_01.asm', '075C', 'cdq'),
    ('seg_01EF_01.asm', '075D', 'mov cx, ax'),
    ('seg_01EF_01.asm', '075F', 'mov bx, dx'),
    ('seg_01EF_01.asm', '0761', 'mov ax, word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0764', 'xor dx, dx'),
    ('seg_01EF_01.asm', '0766', 'add ax, cx'),
    ('seg_01EF_01.asm', '0768', 'adc dx, bx'),
    ('seg_01EF_01.asm', '076A', 'pop cx'),
    ('seg_01EF_01.asm', '076B', 'pop bx'),
    ('seg_01EF_01.asm', '076C', 'sub ax, cx'),
    ('seg_01EF_01.asm', '076E', 'sbb dx, bx'),
    ('seg_01EF_01.asm', '0770', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0773', 'push 0'),
    ('seg_01EF_01.asm', '0775', 'push 0xff'),
    ('seg_01EF_01.asm', '0778', 'mov ax, word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '077B', 'xor dx, dx'),
    ('seg_01EF_01.asm', '077D', 'push dx'),
    ('seg_01EF_01.asm', '077E', 'push ax'),
    ('seg_01EF_01.asm', '077F', 'call far 24BC:04FA'),
    ('seg_01EF_01.asm', '0784', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0787', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '078B', 'push word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '078E', 'call far 1B55:49D7'),
    ('seg_01EF_01.asm', '0793', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0796', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '079A', 'push word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '079D', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '07A2', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '07A5', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '07A8', 'mov al, byte ptr [bp - 6]'),
    ('seg_01EF_01.asm', '07AB', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '07AE', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '07B2', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '07B5', 'mov dx, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '07B8', 'leave'),
    ('seg_01EF_01.asm', '07B9', 'ret 4'),
    ('seg_01EF_01.asm', '07CC', 'enter 0x10c, 0'),
    ('seg_01EF_01.asm', '07D0', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '07D3', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '07D7', 'shl ax, 3'),
    ('seg_01EF_01.asm', '07DA', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '07DE', 'add di, ax'),
    ('seg_01EF_01.asm', '07E0', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_01.asm', '07E3', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_01.asm', '07E6', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '07EA', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '07EE', 'xor ah, ah'),
    ('seg_01EF_01.asm', '07F0', 'mov di, ax'),
    ('seg_01EF_01.asm', '07F2', 'mov al, byte ptr [di + 0x11f]'),
    ('seg_01EF_01.asm', '07F6', 'xor ah, ah'),
    ('seg_01EF_01.asm', '07F8', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '07FB', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '07FE', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '0801', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '0804', 'cmp al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0808', 'jne 0x841'),
    ('seg_01EF_01.asm', '080A', 'lea di, [bp - 0x10c]'),
    ('seg_01EF_01.asm', '080E', 'push ss'),
    ('seg_01EF_01.asm', '080F', 'push di'),
    ('seg_01EF_01.asm', '0810', 'mov di, 0x7bc'),
    ('seg_01EF_01.asm', '0813', 'push cs'),
    ('seg_01EF_01.asm', '0814', 'push di'),
    ('seg_01EF_01.asm', '0815', 'call far 26C9:0B53'),
    ('seg_01EF_01.asm', '081A', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '081D', 'shl ax, 1'),
    ('seg_01EF_01.asm', '081F', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0823', 'add di, ax'),
    ('seg_01EF_01.asm', '0825', 'imul ax, word ptr es:[di + 3], 0xb'),
    ('seg_01EF_01.asm', '082A', 'les di, ptr [0xdccc]'),
    ('seg_01EF_01.asm', '082E', 'add di, ax'),
    ('seg_01EF_01.asm', '0830', 'push es'),
    ('seg_01EF_01.asm', '0831', 'push di'),
    ('seg_01EF_01.asm', '0832', 'call far 26C9:0BD2'),
    ('seg_01EF_01.asm', '0837', 'call far 232A:06E5'),
    ('seg_01EF_01.asm', '083C', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '083F', 'jmp 0x868'),
    ('seg_01EF_01.asm', '0841', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0844', 'mov ax, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '0848', 'mov dx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '084C', 'cmp dx, word ptr ss:[di - 2]'),
    ('seg_01EF_01.asm', '0850', 'jg 0x85e'),
    ('seg_01EF_01.asm', '0852', 'jl 0x85a'),
    ('seg_01EF_01.asm', '0854', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_01EF_01.asm', '0858', 'jae 0x85e'),
    ('seg_01EF_01.asm', '085A', 'mov al, 0'),
    ('seg_01EF_01.asm', '085C', 'jmp 0x860'),
    ('seg_01EF_01.asm', '085E', 'mov al, 1'),
    ('seg_01EF_01.asm', '0860', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '0863', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0865', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0868', 'cmp byte ptr [bp - 2], 0'),
    ('seg_01EF_01.asm', '086C', 'jne 0x87f'),
    ('seg_01EF_01.asm', '086E', 'mov di, 0x171e'),
    ('seg_01EF_01.asm', '0871', 'push ds'),
    ('seg_01EF_01.asm', '0872', 'push di'),
    ('seg_01EF_01.asm', '0873', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0876', 'push ds'),
    ('seg_01EF_01.asm', '0877', 'push di'),
    ('seg_01EF_01.asm', '0878', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '087D', 'jmp 0x89e'),
    ('seg_01EF_01.asm', '087F', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0882', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0886', 'push word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '088A', 'push word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '088E', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '0893', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '0896', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0899', 'mov byte ptr ss:[di - 9], 1'),
    ('seg_01EF_01.asm', '089E', 'cmp byte ptr [bp - 2], 0'),
    ('seg_01EF_01.asm', '08A2', 'jne 0x8a7'),
    ('seg_01EF_01.asm', '08A4', 'jmp 0xb12'),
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
    ('seg_01EF_01.asm', '0B1F', 'enter 0x10, 0'),
    ('seg_01EF_01.asm', '0B23', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B26', 'shl ax, 3'),
    ('seg_01EF_01.asm', '0B29', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '0B2D', 'add di, ax'),
    ('seg_01EF_01.asm', '0B2F', 'mov word ptr [bp - 0x10], di'),
    ('seg_01EF_01.asm', '0B32', 'mov word ptr [bp - 0xe], es'),
    ('seg_01EF_01.asm', '0B35', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0B39', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B3D', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B3F', 'mov di, ax'),
    ('seg_01EF_01.asm', '0B41', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0B45', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B47', 'push ax'),
    ('seg_01EF_01.asm', '0B48', 'call far 1B55:265B'),
    ('seg_01EF_01.asm', '0B4D', 'mov dx, ax'),
    ('seg_01EF_01.asm', '0B4F', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B52', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B56', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B58', 'add ax, 0xffb0'),
    ('seg_01EF_01.asm', '0B5B', 'cmp ax, dx'),
    ('seg_01EF_01.asm', '0B5D', 'jge 0xb91'),
    ('seg_01EF_01.asm', '0B5F', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B63', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B65', 'mov word ptr [bp - 0xc], ax'),
    ('seg_01EF_01.asm', '0B68', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B6B', 'call far 1B55:49D7'),
    ('seg_01EF_01.asm', '0B70', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B73', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '0B77', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B7A', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '0B7F', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0B82', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '0B85', 'mov al, byte ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '0B88', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_01.asm', '0B8B', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '0B8F', 'jmp 0xbb0'),
    ('seg_01EF_01.asm', '0B91', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0B94', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0B98', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0B9C', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0B9E', 'mov di, ax'),
    ('seg_01EF_01.asm', '0BA0', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0BA4', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0BA6', 'push ax'),
    ('seg_01EF_01.asm', '0BA7', 'call 0x70c'),
    ('seg_01EF_01.asm', '0BAA', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0BAD', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_01.asm', '0BB0', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BB3', 'lea di, [bp - 4]'),
    ('seg_01EF_01.asm', '0BB6', 'push ss'),
    ('seg_01EF_01.asm', '0BB7', 'push di'),
    ('seg_01EF_01.asm', '0BB8', 'call far 06E8:342F'),
    ('seg_01EF_01.asm', '0BBD', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BC0', 'call far 1B55:485D'),
    ('seg_01EF_01.asm', '0BC5', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0BC8', 'mov word ptr [bp - 6], dx'),
    ('seg_01EF_01.asm', '0BCB', 'mov byte ptr [0x9a2a], 0'),
    ('seg_01EF_01.asm', '0BD0', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0BD3', 'call far 0AB9:95B3'),
    ('seg_01EF_01.asm', '0BD8', 'mov di, 0x145e'),
    ('seg_01EF_01.asm', '0BDB', 'push ds'),
    ('seg_01EF_01.asm', '0BDC', 'push di'),
    ('seg_01EF_01.asm', '0BDD', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0BE0', 'push ds'),
    ('seg_01EF_01.asm', '0BE1', 'push di'),
    ('seg_01EF_01.asm', '0BE2', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0BE7', 'mov byte ptr [bp - 9], 0'),
    ('seg_01EF_01.asm', '0BEB', 'cmp byte ptr [bp - 9], 0'),
    ('seg_01EF_01.asm', '0BEF', 'je 0xbf4'),
    ('seg_01EF_01.asm', '0BF1', 'jmp 0xcfe'),
    ('seg_01EF_01.asm', '0BF4', 'mov di, 0x1862'),
    ('seg_01EF_01.asm', '0BF7', 'push ds'),
    ('seg_01EF_01.asm', '0BF8', 'push di'),
    ('seg_01EF_01.asm', '0BF9', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0BFC', 'push ds'),
    ('seg_01EF_01.asm', '0BFD', 'push di'),
    ('seg_01EF_01.asm', '0BFE', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C03', 'mov di, 0x1746'),
    ('seg_01EF_01.asm', '0C06', 'push ds'),
    ('seg_01EF_01.asm', '0C07', 'push di'),
    ('seg_01EF_01.asm', '0C08', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0C0B', 'push ds'),
    ('seg_01EF_01.asm', '0C0C', 'push di'),
    ('seg_01EF_01.asm', '0C0D', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C12', 'mov word ptr [0xdd64], 0x70'),
    ('seg_01EF_01.asm', '0C18', 'push word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0C1B', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0C1E', 'push 0xc'),
    ('seg_01EF_01.asm', '0C20', 'push 0x4c'),
    ('seg_01EF_01.asm', '0C22', 'call far 1B55:101E'),
    ('seg_01EF_01.asm', '0C27', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_01.asm', '0C2B', 'push es'),
    ('seg_01EF_01.asm', '0C2C', 'push di'),
    ('seg_01EF_01.asm', '0C2D', 'les di, ptr [0xdd58]'),
    ('seg_01EF_01.asm', '0C31', 'push es'),
    ('seg_01EF_01.asm', '0C32', 'push di'),
    ('seg_01EF_01.asm', '0C33', 'push 0xfa0'),
    ('seg_01EF_01.asm', '0C36', 'call far 26C9:0A12'),
    ('seg_01EF_01.asm', '0C3B', 'call far 232A:099B'),
    ('seg_01EF_01.asm', '0C40', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_01.asm', '0C45', 'jne 0xc4a'),
    ('seg_01EF_01.asm', '0C47', 'jmp 0xcfe'),
    ('seg_01EF_01.asm', '0C4A', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_01.asm', '0C4D', 'cmp al, 5'),
    ('seg_01EF_01.asm', '0C4F', 'jb 0xcb0'),
    ('seg_01EF_01.asm', '0C51', 'cmp al, 0xc'),
    ('seg_01EF_01.asm', '0C53', 'ja 0xcb0'),
    ('seg_01EF_01.asm', '0C55', 'mov di, 0x145e'),
    ('seg_01EF_01.asm', '0C58', 'push ds'),
    ('seg_01EF_01.asm', '0C59', 'push di'),
    ('seg_01EF_01.asm', '0C5A', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0C5D', 'push ds'),
    ('seg_01EF_01.asm', '0C5E', 'push di'),
    ('seg_01EF_01.asm', '0C5F', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '0C64', 'mov al, byte ptr [0xde88]'),
    ('seg_01EF_01.asm', '0C67', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0C69', 'mov di, ax'),
    ('seg_01EF_01.asm', '0C6B', 'shl di, 2'),
    ('seg_01EF_01.asm', '0C6E', 'mov ax, word ptr [di + 0xec]'),
    ('seg_01EF_01.asm', '0C72', 'mov dx, word ptr [di + 0xee]'),
    ('seg_01EF_01.asm', '0C76', 'add word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0C79', 'adc word ptr [bp - 6], dx'),
    ('seg_01EF_01.asm', '0C7C', 'cmp word ptr [bp - 6], 0x5f5'),
    ('seg_01EF_01.asm', '0C81', 'jg 0xc8c'),
    ('seg_01EF_01.asm', '0C83', 'jl 0xc98'),
    ('seg_01EF_01.asm', '0C85', 'cmp word ptr [bp - 8], 0xe0ff'),
    ('seg_01EF_01.asm', '0C8A', 'jbe 0xc98'),
    ('seg_01EF_01.asm', '0C8C', 'mov word ptr [bp - 8], 0xe0ff'),
    ('seg_01EF_01.asm', '0C91', 'mov word ptr [bp - 6], 0x5f5'),
    ('seg_01EF_01.asm', '0C96', 'jmp 0xcae'),
    ('seg_01EF_01.asm', '0C98', 'cmp word ptr [bp - 6], 0'),
    ('seg_01EF_01.asm', '0C9C', 'jl 0xca6'),
    ('seg_01EF_01.asm', '0C9E', 'jg 0xcae'),
    ('seg_01EF_01.asm', '0CA0', 'cmp word ptr [bp - 8], 0'),
    ('seg_01EF_01.asm', '0CA4', 'jae 0xcae'),
    ('seg_01EF_01.asm', '0CA6', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0CA8', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_01.asm', '0CAB', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '0CAE', 'jmp 0xccc'),
    ('seg_01EF_01.asm', '0CB0', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_01.asm', '0CB5', 'jne 0xccc'),
    ('seg_01EF_01.asm', '0CB7', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_01EF_01.asm', '0CBC', 'mov al, 0'),
    ('seg_01EF_01.asm', '0CBE', 'jne 0xcc1'),
    ('seg_01EF_01.asm', '0CC0', 'inc ax'),
    ('seg_01EF_01.asm', '0CC1', 'mov byte ptr [0x9a2a], al'),
    ('seg_01EF_01.asm', '0CC4', 'push word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0CC7', 'call far 0AB9:95B3'),
    ('seg_01EF_01.asm', '0CCC', 'cmp byte ptr [0xde88], 2'),
    ('seg_01EF_01.asm', '0CD1', 'je 0xcd6'),
    ('seg_01EF_01.asm', '0CD3', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CD6', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0CDA', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '0CDE', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0CE0', 'push ax'),
    ('seg_01EF_01.asm', '0CE1', 'push word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0CE4', 'push word ptr [bp - 8]'),
    ('seg_01EF_01.asm', '0CE7', 'call far 1B55:3875'),
    ('seg_01EF_01.asm', '0CEC', 'or al, al'),
    ('seg_01EF_01.asm', '0CEE', 'je 0xcf3'),
    ('seg_01EF_01.asm', '0CF0', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CF3', 'push bp'),
    ('seg_01EF_01.asm', '0CF4', 'call 0x7cc'),
    ('seg_01EF_01.asm', '0CF7', 'or al, al'),
    ('seg_01EF_01.asm', '0CF9', 'jne 0xcfe'),
    ('seg_01EF_01.asm', '0CFB', 'jmp 0xbeb'),
    ('seg_01EF_01.asm', '0CFE', 'leave'),
    ('seg_01EF_01.asm', '0CFF', 'ret 2'),
    ('seg_06E8_05.asm', '342F', 'push bp'),
    ('seg_06E8_05.asm', '3430', 'mov bp, sp'),
    ('seg_06E8_05.asm', '3432', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_06E8_05.asm', '3436', 'les di, ptr [0xd7be]'),
    ('seg_06E8_05.asm', '343A', 'add di, ax'),
    ('seg_06E8_05.asm', '343C', 'cmp byte ptr es:[di + 0xd], 0'),
    ('seg_06E8_05.asm', '3441', 'jne 0x346b'),
    ('seg_06E8_05.asm', '3443', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3446', 'mov ax, word ptr es:[di]'),
    ('seg_06E8_05.asm', '3449', 'mov dx, word ptr es:[di + 2]'),
    ('seg_06E8_05.asm', '344D', 'mov cx, 4'),
    ('seg_06E8_05.asm', '3450', 'xor bx, bx'),
    ('seg_06E8_05.asm', '3452', 'call far 26C9:0A2A'),
    ('seg_06E8_05.asm', '3457', 'mov cx, 3'),
    ('seg_06E8_05.asm', '345A', 'xor bx, bx'),
    ('seg_06E8_05.asm', '345C', 'call far 26C9:0A67'),
    ('seg_06E8_05.asm', '3461', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3464', 'mov word ptr es:[di], ax'),
    ('seg_06E8_05.asm', '3467', 'mov word ptr es:[di + 2], dx'),
    ('seg_06E8_05.asm', '346B', 'leave'),
    ('seg_06E8_05.asm', '346C', 'retf 6'),
    ('seg_06E8_05.asm', '35FB', 'enter 0x104, 0'),
    ('seg_06E8_05.asm', '35FF', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3602', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_06E8_05.asm', '3606', 'shl ax, 3'),
    ('seg_06E8_05.asm', '3609', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '360D', 'add di, ax'),
    ('seg_06E8_05.asm', '360F', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_05.asm', '3612', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_05.asm', '3615', 'les di, ptr [bp + 8]'),
    ('seg_06E8_05.asm', '3618', 'push es'),
    ('seg_06E8_05.asm', '3619', 'push di'),
    ('seg_06E8_05.asm', '361A', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '361D', 'push ds'),
    ('seg_06E8_05.asm', '361E', 'push di'),
    ('seg_06E8_05.asm', '361F', 'call far 232A:052F'),
    ('seg_06E8_05.asm', '3624', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3627', 'push word ptr ss:[di + 6]'),
    ('seg_06E8_05.asm', '362B', 'call far 1B55:485D'),
    ('seg_06E8_05.asm', '3630', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3633', 'mov word ptr ss:[di - 8], ax'),
    ('seg_06E8_05.asm', '3637', 'mov word ptr ss:[di - 6], dx'),
    ('seg_06E8_05.asm', '363B', 'cmp byte ptr ss:[di - 2], 0'),
    ('seg_06E8_05.asm', '3640', 'jne 0x367a'),
    ('seg_06E8_05.asm', '3642', 'push 3'),
    ('seg_06E8_05.asm', '3644', 'call far 232A:076D'),
    ('seg_06E8_05.asm', '3649', 'mov di, ax'),
    ('seg_06E8_05.asm', '364B', 'mov al, byte ptr [di + 0x379]'),
    ('seg_06E8_05.asm', '364F', 'xor ah, ah'),
    ('seg_06E8_05.asm', '3651', 'xor dx, dx'),
    ('seg_06E8_05.asm', '3653', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3656', 'mov cx, word ptr ss:[di - 8]'),
    ('seg_06E8_05.asm', '365A', 'mov bx, word ptr ss:[di - 6]'),
    ('seg_06E8_05.asm', '365E', 'call far 26C9:0A2A'),
    ('seg_06E8_05.asm', '3663', 'mov cx, 0xa'),
    ('seg_06E8_05.asm', '3666', 'xor bx, bx'),
    ('seg_06E8_05.asm', '3668', 'call far 26C9:0A67'),
    ('seg_06E8_05.asm', '366D', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3670', 'mov word ptr ss:[di - 8], ax'),
    ('seg_06E8_05.asm', '3674', 'mov word ptr ss:[di - 6], dx'),
    ('seg_06E8_05.asm', '3678', 'jmp 0x368b'),
    ('seg_06E8_05.asm', '367A', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '367D', 'push word ptr ss:[di + 6]'),
    ('seg_06E8_05.asm', '3681', 'add di, 0xfff8'),
    ('seg_06E8_05.asm', '3685', 'push ss'),
    ('seg_06E8_05.asm', '3686', 'push di'),
    ('seg_06E8_05.asm', '3687', 'push cs'),
    ('seg_06E8_05.asm', '3688', 'call 0x342f'),
    ('seg_06E8_05.asm', '368B', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '368E', 'push word ptr ss:[di + 6]'),
    ('seg_06E8_05.asm', '3692', 'les di, ptr [bp - 4]'),
    ('seg_06E8_05.asm', '3695', 'mov al, byte ptr es:[di + 6]'),
    ('seg_06E8_05.asm', '3699', 'xor ah, ah'),
    ('seg_06E8_05.asm', '369B', 'push ax'),
    ('seg_06E8_05.asm', '369C', 'call far 1B55:724A'),
    ('seg_06E8_05.asm', '36A1', 'push ax'),
    ('seg_06E8_05.asm', '36A2', 'lea di, [bp - 0x104]'),
    ('seg_06E8_05.asm', '36A6', 'push ss'),
    ('seg_06E8_05.asm', '36A7', 'push di'),
    ('seg_06E8_05.asm', '36A8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '36AB', 'push word ptr ss:[di + 6]'),
    ('seg_06E8_05.asm', '36AF', 'call far 1B55:44DC'),
    ('seg_06E8_05.asm', '36B4', 'push 0x19'),
    ('seg_06E8_05.asm', '36B6', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_05.asm', '36B9', 'push ax'),
    ('seg_06E8_05.asm', '36BA', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '36BD', 'push ds'),
    ('seg_06E8_05.asm', '36BE', 'push di'),
    ('seg_06E8_05.asm', '36BF', 'call far 232A:041B'),
    ('seg_06E8_05.asm', '36C4', 'leave'),
    ('seg_06E8_05.asm', '36C5', 'ret 8'),
    ('seg_06E8_05.asm', '36EA', 'enter 0x114, 0'),
    ('seg_06E8_05.asm', '36EE', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '36F1', 'shl ax, 3'),
    ('seg_06E8_05.asm', '36F4', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '36F8', 'add di, ax'),
    ('seg_06E8_05.asm', '36FA', 'mov word ptr [bp - 0x10], di'),
    ('seg_06E8_05.asm', '36FD', 'mov word ptr [bp - 0xe], es'),
    ('seg_06E8_05.asm', '3700', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_06E8_05.asm', '3704', 'les di, ptr [0xd7be]'),
    ('seg_06E8_05.asm', '3708', 'add di, ax'),
    ('seg_06E8_05.asm', '370A', 'mov word ptr [bp - 0x14], di'),
    ('seg_06E8_05.asm', '370D', 'mov word ptr [bp - 0x12], es'),
    ('seg_06E8_05.asm', '3710', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_05.asm', '3714', 'push es'),
    ('seg_06E8_05.asm', '3715', 'push di'),
    ('seg_06E8_05.asm', '3716', 'les di, ptr [0xdd60]'),
    ('seg_06E8_05.asm', '371A', 'push es'),
    ('seg_06E8_05.asm', '371B', 'push di'),
    ('seg_06E8_05.asm', '371C', 'push 0xfa0'),
    ('seg_06E8_05.asm', '371F', 'call far 26C9:0A12'),
    ('seg_06E8_05.asm', '3724', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '3727', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '372A', 'cmp al, byte ptr [0xdcba]'),
    ('seg_06E8_05.asm', '372E', 'mov al, 0'),
    ('seg_06E8_05.asm', '3730', 'je 0x3733'),
    ('seg_06E8_05.asm', '3732', 'inc ax'),
    ('seg_06E8_05.asm', '3733', 'xor ah, ah'),
    ('seg_06E8_05.asm', '3735', 'inc ax'),
    ('seg_06E8_05.asm', '3736', 'mov word ptr [bp - 0xa], ax'),
    ('seg_06E8_05.asm', '3739', 'les di, ptr [bp - 0x14]'),
    ('seg_06E8_05.asm', '373C', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_06E8_05.asm', '3741', 'mov al, 0'),
    ('seg_06E8_05.asm', '3743', 'jbe 0x3746'),
    ('seg_06E8_05.asm', '3745', 'inc ax'),
    ('seg_06E8_05.asm', '3746', 'mov byte ptr [bp - 2], al'),
    ('seg_06E8_05.asm', '3749', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '374D', 'mov al, 0'),
    ('seg_06E8_05.asm', '374F', 'jne 0x3752'),
    ('seg_06E8_05.asm', '3751', 'inc ax'),
    ('seg_06E8_05.asm', '3752', 'mov byte ptr [bp - 3], al'),
    ('seg_06E8_05.asm', '3755', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '3758', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_05.asm', '375C', 'xor ah, ah'),
    ('seg_06E8_05.asm', '375E', 'mov word ptr [bp - 0xc], ax'),
    ('seg_06E8_05.asm', '3761', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3764', 'call far 1B55:49D7'),
    ('seg_06E8_05.asm', '3769', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '376C', 'mov byte ptr es:[di + 4], al'),
    ('seg_06E8_05.asm', '3770', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '3774', 'je 0x3783'),
    ('seg_06E8_05.asm', '3776', 'mov di, 0x2030'),
    ('seg_06E8_05.asm', '3779', 'push ds'),
    ('seg_06E8_05.asm', '377A', 'push di'),
    ('seg_06E8_05.asm', '377B', 'push 0x16'),
    ('seg_06E8_05.asm', '377D', 'push bp'),
    ('seg_06E8_05.asm', '377E', 'call 0x35fb'),
    ('seg_06E8_05.asm', '3781', 'jmp 0x378e'),
    ('seg_06E8_05.asm', '3783', 'mov di, 0x2060'),
    ('seg_06E8_05.asm', '3786', 'push ds'),
    ('seg_06E8_05.asm', '3787', 'push di'),
    ('seg_06E8_05.asm', '3788', 'push 1'),
    ('seg_06E8_05.asm', '378A', 'push bp'),
    ('seg_06E8_05.asm', '378B', 'call 0x35fb'),
    ('seg_06E8_05.asm', '378E', 'mov al, byte ptr [bp - 0xc]'),
    ('seg_06E8_05.asm', '3791', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '3794', 'mov byte ptr es:[di + 4], al'),
    ('seg_06E8_05.asm', '3798', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '379B', 'call far 0AB9:95B3'),
    ('seg_06E8_05.asm', '37A0', 'mov di, 0x2828'),
    ('seg_06E8_05.asm', '37A3', 'push ds'),
    ('seg_06E8_05.asm', '37A4', 'push di'),
    ('seg_06E8_05.asm', '37A5', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '37A8', 'push ds'),
    ('seg_06E8_05.asm', '37A9', 'push di'),
    ('seg_06E8_05.asm', '37AA', 'call far 232A:052F'),
    ('seg_06E8_05.asm', '37AF', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '37B2', 'push word ptr ss:[di - 6]'),
    ('seg_06E8_05.asm', '37B6', 'push 4'),
    ('seg_06E8_05.asm', '37B8', 'push 0x3d'),
    ('seg_06E8_05.asm', '37BA', 'call far 1B55:0EE3'),
    ('seg_06E8_05.asm', '37BF', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '37C3', 'jne 0x37e9'),
    ('seg_06E8_05.asm', '37C5', 'mov di, 0x2004'),
    ('seg_06E8_05.asm', '37C8', 'push ds'),
    ('seg_06E8_05.asm', '37C9', 'push di'),
    ('seg_06E8_05.asm', '37CA', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '37CD', 'push ds'),
    ('seg_06E8_05.asm', '37CE', 'push di'),
    ('seg_06E8_05.asm', '37CF', 'call far 232A:052F'),
    ('seg_06E8_05.asm', '37D4', 'push 0xb'),
    ('seg_06E8_05.asm', '37D6', 'mov di, 0x36c8'),
    ('seg_06E8_05.asm', '37D9', 'push cs'),
    ('seg_06E8_05.asm', '37DA', 'push di'),
    ('seg_06E8_05.asm', '37DB', 'push 7'),
    ('seg_06E8_05.asm', '37DD', 'push 0x42'),
    ('seg_06E8_05.asm', '37DF', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '37E2', 'push ds'),
    ('seg_06E8_05.asm', '37E3', 'push di'),
    ('seg_06E8_05.asm', '37E4', 'call far 232A:041B'),
    ('seg_06E8_05.asm', '37E9', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '37EC', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_05.asm', '37EF', 'mov al, byte ptr es:[di + 6]'),
    ('seg_06E8_05.asm', '37F3', 'xor ah, ah'),
    ('seg_06E8_05.asm', '37F5', 'push ax'),
    ('seg_06E8_05.asm', '37F6', 'call far 1B55:724A'),
    ('seg_06E8_05.asm', '37FB', 'push ax'),
    ('seg_06E8_05.asm', '37FC', 'lea di, [bp - 0x114]'),
    ('seg_06E8_05.asm', '3800', 'push ss'),
    ('seg_06E8_05.asm', '3801', 'push di'),
    ('seg_06E8_05.asm', '3802', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3805', 'les di, ptr [0xd7aa]'),
    ('seg_06E8_05.asm', '3809', 'add di, ax'),
    ('seg_06E8_05.asm', '380B', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '380E', 'push ax'),
    ('seg_06E8_05.asm', '380F', 'call far 26C9:0C6F'),
    ('seg_06E8_05.asm', '3814', 'push 0x12'),
    ('seg_06E8_05.asm', '3816', 'push 0x43'),
    ('seg_06E8_05.asm', '3818', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '381B', 'push ds'),
    ('seg_06E8_05.asm', '381C', 'push di'),
    ('seg_06E8_05.asm', '381D', 'call far 232A:041B'),
    ('seg_06E8_05.asm', '3822', 'lea di, [bp - 0x114]'),
    ('seg_06E8_05.asm', '3826', 'push ss'),
    ('seg_06E8_05.asm', '3827', 'push di'),
    ('seg_06E8_05.asm', '3828', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '382B', 'call far 1B55:44DC'),
    ('seg_06E8_05.asm', '3830', 'push 0x12'),
    ('seg_06E8_05.asm', '3832', 'push 0x45'),
    ('seg_06E8_05.asm', '3834', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '3837', 'push ds'),
    ('seg_06E8_05.asm', '3838', 'push di'),
    ('seg_06E8_05.asm', '3839', 'call far 232A:039D'),
    ('seg_06E8_05.asm', '383E', 'mov word ptr [0xdd64], 0x70'),
    ('seg_06E8_05.asm', '3844', 'push word ptr [bp - 6]'),
    ('seg_06E8_05.asm', '3847', 'push word ptr [bp - 8]'),
    ('seg_06E8_05.asm', '384A', 'push 0xc'),
    ('seg_06E8_05.asm', '384C', 'push 0x4c'),
    ('seg_06E8_05.asm', '384E', 'call far 1B55:101E'),
    ('seg_06E8_05.asm', '3853', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_05.asm', '3857', 'push es'),
    ('seg_06E8_05.asm', '3858', 'push di'),
    ('seg_06E8_05.asm', '3859', 'les di, ptr [0xdd58]'),
    ('seg_06E8_05.asm', '385D', 'push es'),
    ('seg_06E8_05.asm', '385E', 'push di'),
    ('seg_06E8_05.asm', '385F', 'push 0xfa0'),
    ('seg_06E8_05.asm', '3862', 'call far 26C9:0A12'),
    ('seg_06E8_05.asm', '3867', 'call far 232A:099B'),
    ('seg_06E8_05.asm', '386C', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_05.asm', '386F', 'push ax'),
    ('seg_06E8_05.asm', '3870', 'call far 26C9:1986'),
    ('seg_06E8_05.asm', '3875', 'mov byte ptr [0xde88], al'),
    ('seg_06E8_05.asm', '3878', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_06E8_05.asm', '387D', 'je 0x389a'),
    ('seg_06E8_05.asm', '387F', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '3883', 'je 0x389e'),
    ('seg_06E8_05.asm', '3885', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_05.asm', '3888', 'mov ah, 1'),
    ('seg_06E8_05.asm', '388A', 'mov dx, 0x20'),
    ('seg_06E8_05.asm', '388D', 'call far 26C9:0E1F'),
    ('seg_06E8_05.asm', '3892', 'mov di, dx'),
    ('seg_06E8_05.asm', '3894', 'test byte ptr [di - 0x5d36], al'),
    ('seg_06E8_05.asm', '3898', 'jne 0x389e'),
    ('seg_06E8_05.asm', '389A', 'mov al, 0'),
    ('seg_06E8_05.asm', '389C', 'jmp 0x38a0'),
    ('seg_06E8_05.asm', '389E', 'mov al, 1'),
    ('seg_06E8_05.asm', '38A0', 'mov byte ptr [bp - 1], al'),
    ('seg_06E8_05.asm', '38A3', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_05.asm', '38A6', 'cmp al, 0xd'),
    ('seg_06E8_05.asm', '38A8', 'jne 0x38b9'),
    ('seg_06E8_05.asm', '38AA', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_06E8_05.asm', '38AF', 'mov al, 0'),
    ('seg_06E8_05.asm', '38B1', 'jne 0x38b4'),
    ('seg_06E8_05.asm', '38B3', 'inc ax'),
    ('seg_06E8_05.asm', '38B4', 'mov byte ptr [0x9a2a], al'),
    ('seg_06E8_05.asm', '38B7', 'jmp 0x38ed'),
    ('seg_06E8_05.asm', '38B9', 'cmp al, 0x59'),
    ('seg_06E8_05.asm', '38BB', 'jne 0x38c9'),
    ('seg_06E8_05.asm', '38BD', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '38C1', 'je 0x38c7'),
    ('seg_06E8_05.asm', '38C3', 'mov byte ptr [bp - 3], 1'),
    ('seg_06E8_05.asm', '38C7', 'jmp 0x38ed'),
    ('seg_06E8_05.asm', '38C9', 'cmp al, 0x4e'),
    ('seg_06E8_05.asm', '38CB', 'je 0x38d1'),
    ('seg_06E8_05.asm', '38CD', 'cmp al, 1'),
    ('seg_06E8_05.asm', '38CF', 'jne 0x38ed'),
    ('seg_06E8_05.asm', '38D1', 'cmp byte ptr [bp - 2], 0'),
    ('seg_06E8_05.asm', '38D5', 'je 0x38ed'),
    ('seg_06E8_05.asm', '38D7', 'push word ptr [bp - 0xa]'),
    ('seg_06E8_05.asm', '38DA', 'call far 1B55:36B5'),
    ('seg_06E8_05.asm', '38DF', 'push ax'),
    ('seg_06E8_05.asm', '38E0', 'mov di, 0x36ce'),
    ('seg_06E8_05.asm', '38E3', 'push cs'),
    ('seg_06E8_05.asm', '38E4', 'push di'),
    ('seg_06E8_05.asm', '38E5', 'call far 232A:0098'),
    ('seg_06E8_05.asm', '38EA', 'mov byte ptr [bp - 3], al'),
    ('seg_06E8_05.asm', '38ED', 'cmp byte ptr [bp - 1], 0'),
    ('seg_06E8_05.asm', '38F1', 'jne 0x38f6'),
    ('seg_06E8_05.asm', '38F3', 'jmp 0x3798'),
    ('seg_06E8_05.asm', '38F6', 'les di, ptr [0xdd60]'),
    ('seg_06E8_05.asm', '38FA', 'push es'),
    ('seg_06E8_05.asm', '38FB', 'push di'),
    ('seg_06E8_05.asm', '38FC', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_05.asm', '3900', 'push es'),
    ('seg_06E8_05.asm', '3901', 'push di'),
    ('seg_06E8_05.asm', '3902', 'push 0xfa0'),
    ('seg_06E8_05.asm', '3905', 'call far 26C9:0A12'),
    ('seg_06E8_05.asm', '390A', 'cmp byte ptr [bp - 3], 0'),
    ('seg_06E8_05.asm', '390E', 'jne 0x3913'),
    ('seg_06E8_05.asm', '3910', 'jmp 0x3a19'),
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
    ('seg_24BC_01.asm', '04FA', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04FE', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0501', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0504', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0507', 'jg 0x510'),
    ('seg_24BC_01.asm', '0509', 'jl 0x51e'),
    ('seg_24BC_01.asm', '050B', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '050E', 'jbe 0x51e'),
    ('seg_24BC_01.asm', '0510', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0513', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0516', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0519', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '051C', 'jmp 0x52a'),
    ('seg_24BC_01.asm', '051E', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0521', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0524', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0527', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '052A', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '052D', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '0530', 'leave'),
    ('seg_24BC_01.asm', '0531', 'retf 8'),
    ('seg_1B55_06.asm', '36B5', 'enter 2, 0'),
    ('seg_1B55_06.asm', '36B9', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '36BC', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_1B55_06.asm', '36C1', 'je 0x3704'),
    ('seg_1B55_06.asm', '36C3', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '36C6', 'push cs'),
    ('seg_1B55_06.asm', '36C7', 'call 0x3673'),
    ('seg_1B55_06.asm', '36CA', 'cmp dx, 0'),
    ('seg_1B55_06.asm', '36CD', 'jl 0x36d6'),
    ('seg_1B55_06.asm', '36CF', 'jg 0x3704'),
    ('seg_1B55_06.asm', '36D1', 'cmp ax, 0'),
    ('seg_1B55_06.asm', '36D4', 'jae 0x3704'),
    ('seg_1B55_06.asm', '36D6', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '36D9', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_06.asm', '36DD', 'xor ah, ah'),
    ('seg_1B55_06.asm', '36DF', 'push ax'),
    ('seg_1B55_06.asm', '36E0', 'push cs'),
    ('seg_1B55_06.asm', '36E1', 'call 0x364e'),
    ('seg_1B55_06.asm', '36E4', 'push dx'),
    ('seg_1B55_06.asm', '36E5', 'push ax'),
    ('seg_1B55_06.asm', '36E6', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '36E9', 'push cs'),
    ('seg_1B55_06.asm', '36EA', 'call 0x3673'),
    ('seg_1B55_06.asm', '36ED', 'or dx, dx'),
    ('seg_1B55_06.asm', '36EF', 'jns 0x36f8'),
    ('seg_1B55_06.asm', '36F1', 'not dx'),
    ('seg_1B55_06.asm', '36F3', 'neg ax'),
    ('seg_1B55_06.asm', '36F5', 'sbb dx, -1'),
    ('seg_1B55_06.asm', '36F8', 'pop cx'),
    ('seg_1B55_06.asm', '36F9', 'pop bx'),
    ('seg_1B55_06.asm', '36FA', 'cmp dx, bx'),
    ('seg_1B55_06.asm', '36FC', 'jg 0x3708'),
    ('seg_1B55_06.asm', '36FE', 'jl 0x3704'),
    ('seg_1B55_06.asm', '3700', 'cmp ax, cx'),
    ('seg_1B55_06.asm', '3702', 'ja 0x3708'),
    ('seg_1B55_06.asm', '3704', 'mov al, 0'),
    ('seg_1B55_06.asm', '3706', 'jmp 0x370a'),
    ('seg_1B55_06.asm', '3708', 'mov al, 1'),
    ('seg_1B55_06.asm', '370A', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_06.asm', '370D', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_06.asm', '3710', 'leave'),
    ('seg_1B55_06.asm', '3711', 'retf 2'),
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


w32, trunc_div = T207.w32, T207.trunc_div


def age_factor(age, goalkeeper, limits=None):
    """1B55:485D (4883-48DD): 16 up to the age limit (28, goalkeepers 31), then one less for each year over it, at least 0."""
    limit = (limits or AGE_LIMIT)[1 if goalkeeper else 0]
    return FULL_FACTOR if limit >= age else max(0, FULL_FACTOR - (age - limit))


def base_value(code, level, word2, age, rating, goalkeeper, adj=None):
    """485D (48DD-496B): the rating code plus the signed level adjustment (not below 0); an outfield player of age up to the rating byte + 2 adds the 15-byte word +2 divided by 10."""
    b = code + (adj or LEVEL_ADJ)[level]
    b = max(0, b)
    if not goalkeeper and age <= rating + 2:
        b += word2 // 10
    return b


def value_index(factor, base):
    """485D (496E-498F): factor times base over 16 (the signed divide), at most 256."""
    return min(INDEX_CAP, trunc_div(factor * base, 16))


def value_of_index(index, words=None, unit=VALUE_UNIT):
    """485D (499A-49BB): the table word of the index times 1000."""
    return w32((words or WORDS)[index] * unit)


def transfer_value(code, level, age, rating, goalkeeper, word2=0, words=None, adj=None, limits=None):
    """1B55:485D(player): 1000 times the word of the table at the index factor x base / 16."""
    idx = value_index(age_factor(age, goalkeeper, limits), base_value(code, level, word2, age, rating, goalkeeper, adj))
    return value_of_index(idx, words)


def noisy_code(code, r1, r2):
    """1B55:49D7 (the same clamp 4 ... 255 as F207's demand): the code plus the first draw less the second."""
    return min(255, max(4, code + r1 - r2))


def club_code(code, place, r1, r2):
    """01EF:070C (0733-07AE): the code is rewritten as min(255, 2 code - 0x50 - place) with the difference taken as an unsigned word (077B: xor dx, dx), so a negative one is capped at 255; then drawn on (49D7); the price is 485D's; the code is put back."""
    x = (code + (code - LEVEL_POINTS) - place) & 0xFFFF
    return noisy_code(min(255, x), r1, r2)


def uses_club_code(code, place):
    """01EF:0B1F (0B58-0B5D): the club formula when the code less 0x50 is at least the place of the human's club, else the plain draw."""
    return code - LEVEL_POINTS >= place


def mark_scaled(price, mark):
    """06E8:342F: a player with mark 0 (15-byte byte +0xD) is asked for four thirds of the price (the signed divide truncates)."""
    return trunc_div(w32(price * NO_MARK_NUM), NO_MARK_DEN) if mark == 0 else price


def asking_price(code, place, r1, r2, mark, level, age, rating, goalkeeper, word2=0, **kw):
    """01EF:0B1F (0B58-0BB8): the price the club asks of the human."""
    c = club_code(code, place, r1, r2) if uses_club_code(code, place) else noisy_code(code, r1, r2)
    return mark_scaled(transfer_value(c, level, age, rating, goalkeeper, word2, **kw), mark)


def default_bid(code, level, age, rating, goalkeeper, word2=0, **kw):
    """01EF:0B1F (0BB0-0BC8): the bid starts at 485D of the player as he is, with no draw and no mark scaling."""
    return transfer_value(code, level, age, rating, goalkeeper, word2, **kw)


def step_bid(bid, key, steps=None, maximum=BID_MAX):
    """0C4A-0CAE: the keys 5 ... 12 add the signed long DS:00EC + 4 key, the bid kept within 0 ... 99,999,999."""
    b = w32(bid + (steps or STEPS)[key])
    return maximum if b > maximum else (0 if b < 0 else b)


def accepts_bid(bid, asking):
    """07CC (0841-0860): a computer club accepts a bid at or above its price (a signed long comparison)."""
    return bid >= asking


def purchase_postings(bid, seller_is_human):
    """07CC (08F4-09AD): the buyer's pending purchases gain the bid; a human seller's pending sales gain it too."""
    return dict(buyer_bought=bid, seller_sold=bid if seller_is_human else 0)


def sale_offer(value, has_contract, mark, draw3):
    """06E8:35FB (363B-368B): with the contract's 15-byte byte +0xC above 0 the offer is the value, four thirds of it for mark 0; with none left the value times DS:0379 + random(3) over 10."""
    if has_contract:
        return mark_scaled(value, mark)
    return trunc_div(w32(value * SALE_PERCENT[draw3 - 1]), 10)


def sale_goes_ahead(has_contract, accepted_by_human, over_the_facility):
    """06E8:36EA (3752, 38A0-38EA): without a contract the player is sold at once; with one, on the human's yes, else only when the chairman overrules (36B5)."""
    return (not has_contract) or accepted_by_human or over_the_facility


def over_the_facility(balance, overdraft, has_club=True):
    """1B55:36B5 (F204): the balance (3673) is negative and its size exceeds the overdraft facility."""
    return bool(has_club and balance < 0 and abs(balance) > overdraft)


def sale_posting(pending_sold, price):
    """06E8:36EA (39DB-39EF): the seller's pending sales gain the offer (the manager 1 for a player of the human's club)."""
    return w32(pending_sold + price)


def digits_of_bid(text):
    """The bid shown in the boxes of the bid screen (the digits between the vertical bars, the comma dropped)."""
    for line in text.split('\n'):
        m = re.search(r'║ ((?:│[^│║]*)+│) ║', line)
        if m and re.search(r'\d', m.group(1)):
            return int(re.sub(r'[^0-9]', '', m.group(1)))
    return None


BID_STEPS = {'S056-market-bid': 370000, 'S065-offer-again': 370000, 'S066-offer-seventy': 70000, 'S072-low-offer-submit': 70000, 'S073-offer-value': 370000}


def bid_records():
    """The bid screens of T50's session (committed): {step id: (the shown bid, the keys that led to it)} and the player's details."""
    out, detail = {}, {}
    for path in sorted((ROOT / 'runs/T50/session-r0001').glob('step-*.json')):
        d = json.loads(path.read_text())
        if d['id'] in BID_STEPS:
            out[d['id']] = (digits_of_bid(d['text']), d['keys'])
        if 'J Gould' in d['text'] and 'Age' in d['text'] and not detail:
            m = re.search(r'Age (\d+)', d['text'])
            w = re.search(r'Wage (\d+)', d['text'])
            detail = dict(age=int(m.group(1)), wage=int(w.group(1)), goalkeeper='goalkeeper' in d['text'])
    return out, detail


def code_of_wage(wage, words=None):
    return [c for c in range(256) if 2 * (words or WORDS)[c] == wage]


def screen_survey(seen, words=None, unit=VALUE_UNIT):
    out = dict(statements=len(seen), bought={}, sold={}, indices={})
    for key in seen:
        s = dict(key)
        out['bought'][s['Players bought']] = out['bought'].get(s['Players bought'], 0) + 1
        out['sold'][s['Players sold']] = out['sold'].get(s['Players sold'], 0) + 1
    for v in sorted(set(out['bought']) | set(out['sold'])):
        if v:
            out['indices'][v] = [i for i in range(258) if value_of_index(i, words, unit) == v]
    out['bought'], out['sold'] = dict(sorted(out['bought'].items())), dict(sorted(out['sold'].items()))
    return out


def season_survey(games):
    cnt = dict(saves=0, quiet=0)
    for _, img in games:
        rec = T204.record_of(img)
        cnt['saves'] += 1
        cnt['quiet'] += int(all(rec[o] == 0 for o in (0x2A, 0x2E, 0x32, 0x36)))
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
        raise SystemExit('T211 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T211 listing ok: {len(CITED)} cited instructions and the five tables')
    recs, detail = bid_records()
    codes = code_of_wage(detail.get('wage', 0))
    if {k: v[0] for k, v in recs.items()} != BID_STEPS or detail != dict(age=26, wage=740, goalkeeper=True) or codes != [141]:
        raise SystemExit(f'T211 FAILED: the bid records: {recs} {detail} {codes}')
    shown = recs['S056-market-bid'][0]
    model = default_bid(141, 0, 26, 0, True)
    bid = 370000
    for _ in range(3):
        bid = step_bid(bid, KEYS['End'])
    down = bid
    for _ in range(3):
        bid = step_bid(bid, KEYS['Home'])
    if model != shown or down != 70000 or bid != 370000 or recs['S066-offer-seventy'][1] != ['End'] * 3 or recs['S073-offer-value'][1] != ['Home'] * 3:
        raise SystemExit(f'T211 FAILED: the bid: model {model} shown {shown} down {down} up {bid} {recs}')
    weak = {'goalkeeper_limit_25': default_bid(141, 0, 26, 0, True, limits=[28, 25])}              # any goalkeeper limit of 26 or more gives the same offer: the record bounds it from below
    if any(v == shown for v in weak.values()):
        raise SystemExit(f'T211 FAILED: a changed age limit is not refused: {weak}')
    print(f'T211 bid records ok: J Gould (age 26, goalkeeper, Wage 740 = code 141): the offered {shown:,} is 1000 x W[141] = the rule\'s value; three End keys give {down:,}, three Home keys {bid:,}; '
          f'a goalkeeper limit of 25 would offer {weak["goalkeeper_limit_25"]:,}')
    seen = T205.screens()
    sc = screen_survey(seen)
    if sc['statements'] < 61 or sc['bought'] != {0: 60, 370000: 1} or sc['sold'] != {0: 58, 590000: 1, 715000: 1, 765000: 1} or \
            sc['indices'] != {370000: [141], 590000: [164], 715000: [174], 765000: [177]}:
        raise SystemExit(f'T211 FAILED: the screens: {sc}')
    f500 = screen_survey(seen, unit=500)['indices']
    print(f"T211 screens ok: {sc['statements']} statements: Players bought {sc['bought']}, Players sold {sc['sold']}; the four values are 1000 x the words {sc['indices']}; a unit of 500 leaves {sum(1 for v in f500.values() if not v)} undecodable")
    out = {'bids': {k: [v[0], v[1]] for k, v in sorted(recs.items())}, 'detail': detail, 'screens': json.loads(json.dumps(sc, default=str)), 'model_default': model}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T211 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        if (ss['saves'], ss['quiet']) != (10, 10):
            raise SystemExit(f'T211 FAILED: {ss}')
        print(f"T211 ok: {ss['saves']} saves: no pending or printed purchase or sale in {ss['quiet']} (the three sales of the season are in F209's log)")
        out['season'] = json.loads(json.dumps(ss))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T211 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T211', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
