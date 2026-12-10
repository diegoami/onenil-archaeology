#!/usr/bin/env python3
"""T208: the gate receipts and the attendance of a shown match: 1B55:284E with 2735 (a club's support) and 2700 (the stadium), called from 0AB9:E1F2 (F205).

    python3 runs/T208/check.py --check       the listing and the tables (committed), then (with .cache) the attendance records of the saves
    python3 runs/T208/check.py --record      write attendance-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F205 cites are present.
2. The tables (committed, static data dump): DS:1022 (two rows of 12 attendance factors), DS:1074 (ticket price by division), DS:107C (price adjustment by calendar kind) and
   DS:1086 (the neutral-ground caps, in thousands) are pinned by digest.
3. The saves (private, .cache/saves; rule 14): in the ten saves the human club's pending gate receipts (printed row `R+0x1E`) are `attendance * (price + adjustment) / 2` exactly;
   the attendance records `[DS:DCDC]` of the week-56 save (48 matches) lie within the model's bounds (the support of the two clubs plus two draws of 1 ... 999) or at the stadium's cap
   (`cap + 1 - random(50)`), and seven weeks whose clubs' places are known are within the exact window; changed constants are refused.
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


T207 = _load(207)
T206, T205, T204 = T207.T206, T207.T205, T207.T204
T201, T197, T193, T189 = T207.T201, T207.T197, T207.T193, T207.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'attendance-r0001.json'
FANS, STADIUM, HISTORY = T189.OFF['DS:D936'], T189.OFF['DS:D9E6'], T189.OFF['[DS:DCDC]']
TABLE_SHAS = {
    (0x1022, 24): '5ac64e5db446eca6201f8258a1c3cc5571faa6f1b11292663fe0a9d032c6426a',
    (0x1074, 8): '98e5c4794de5e6247490983ab4feec2bd970ce277d3c7a7afd385a67728788f9',
    (0x107C, 10): '1d484afd7a7eb2ba00b61937ce2cb786387e5b960d99117907ad71d9d1abcd75',
    (0x1086, 2): '61ce4f2b076a88a4cf0e5f1afd5f0fc95ad7704b3e1b6cf6c11ed7f1f762d8f9',
}
FRIENDLY_KINDS = (1, 2, 9)

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_04.asm', '2700', 'enter 8, 0'),
    ('seg_1B55_04.asm', '2704', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '2707', 'mov al, byte ptr [di - 0x261b]'),
    ('seg_1B55_04.asm', '270B', 'xor ah, ah'),
    ('seg_1B55_04.asm', '270D', 'xor dx, dx'),
    ('seg_1B55_04.asm', '270F', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_04.asm', '2712', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_04.asm', '2715', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_04.asm', '2718', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '271B', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '271E', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2720', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2725', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '2728', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_04.asm', '272B', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '272E', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '2731', 'leave'),
    ('seg_1B55_04.asm', '2732', 'retf 2'),
    ('seg_1B55_04.asm', '2735', 'enter 0x16, 0'),
    ('seg_1B55_04.asm', '2739', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_1B55_04.asm', '273D', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '2741', 'add di, ax'),
    ('seg_1B55_04.asm', '2743', 'add di, 0xffc2'),
    ('seg_1B55_04.asm', '2747', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_04.asm', '274A', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_04.asm', '274D', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_04.asm', '2751', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '2754', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2756', 'mov si, ax'),
    ('seg_1B55_04.asm', '2758', 'shl ax, 1'),
    ('seg_1B55_04.asm', '275A', 'add ax, si'),
    ('seg_1B55_04.asm', '275C', 'mov dx, ax'),
    ('seg_1B55_04.asm', '275E', 'imul ax, word ptr [bp + 4], 0xae'),
    ('seg_1B55_04.asm', '2763', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_04.asm', '2767', 'add di, ax'),
    ('seg_1B55_04.asm', '2769', 'add di, dx'),
    ('seg_1B55_04.asm', '276B', 'add di, 0xff4f'),
    ('seg_1B55_04.asm', '276F', 'mov word ptr [bp - 0x16], di'),
    ('seg_1B55_04.asm', '2772', 'mov word ptr [bp - 0x14], es'),
    ('seg_1B55_04.asm', '2775', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_04.asm', '2778', 'mov al, byte ptr [di - 0x26cb]'),
    ('seg_1B55_04.asm', '277C', 'xor ah, ah'),
    ('seg_1B55_04.asm', '277E', 'xor dx, dx'),
    ('seg_1B55_04.asm', '2780', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_04.asm', '2783', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_04.asm', '2786', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1B55_04.asm', '278B', 'jne 0x2794'),
    ('seg_1B55_04.asm', '278D', 'mov word ptr [bp - 0xe], 8'),
    ('seg_1B55_04.asm', '2792', 'jmp 0x27a9'),
    ('seg_1B55_04.asm', '2794', 'les di, ptr [bp - 0x16]'),
    ('seg_1B55_04.asm', '2797', 'cmp byte ptr es:[di], 0'),
    ('seg_1B55_04.asm', '279B', 'jne 0x27a4'),
    ('seg_1B55_04.asm', '279D', 'mov word ptr [bp - 0xe], 0xc'),
    ('seg_1B55_04.asm', '27A2', 'jmp 0x27a9'),
    ('seg_1B55_04.asm', '27A4', 'mov word ptr [bp - 0xe], 0xf'),
    ('seg_1B55_04.asm', '27A9', 'push 0x3e7'),
    ('seg_1B55_04.asm', '27AC', 'call far 232A:076D'),
    ('seg_1B55_04.asm', '27B1', 'cdq'),
    ('seg_1B55_04.asm', '27B2', 'push dx'),
    ('seg_1B55_04.asm', '27B3', 'push ax'),
    ('seg_1B55_04.asm', '27B4', 'push 0'),
    ('seg_1B55_04.asm', '27B6', 'push 0xb'),
    ('seg_1B55_04.asm', '27B8', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_04.asm', '27BB', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '27BE', 'mov cx, 0x12'),
    ('seg_1B55_04.asm', '27C1', 'xor bx, bx'),
    ('seg_1B55_04.asm', '27C3', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '27C8', 'push dx'),
    ('seg_1B55_04.asm', '27C9', 'push ax'),
    ('seg_1B55_04.asm', '27CA', 'call far 24BC:04FA'),
    ('seg_1B55_04.asm', '27CF', 'mov dx, ax'),
    ('seg_1B55_04.asm', '27D1', 'les di, ptr [bp - 0x16]'),
    ('seg_1B55_04.asm', '27D4', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_04.asm', '27D8', 'and al, 0xf'),
    ('seg_1B55_04.asm', '27DA', 'or al, al'),
    ('seg_1B55_04.asm', '27DC', 'mov al, 0'),
    ('seg_1B55_04.asm', '27DE', 'je 0x27e1'),
    ('seg_1B55_04.asm', '27E0', 'inc ax'),
    ('seg_1B55_04.asm', '27E1', 'cwde'),
    ('seg_1B55_04.asm', '27E2', 'imul di, ax, 0xc'),
    ('seg_1B55_04.asm', '27E5', 'add di, dx'),
    ('seg_1B55_04.asm', '27E7', 'mov al, byte ptr [di + 0x1022]'),
    ('seg_1B55_04.asm', '27EB', 'xor ah, ah'),
    ('seg_1B55_04.asm', '27ED', 'xor dx, dx'),
    ('seg_1B55_04.asm', '27EF', 'mov cx, word ptr [bp - 8]'),
    ('seg_1B55_04.asm', '27F2', 'mov bx, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '27F5', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '27FA', 'mov cx, ax'),
    ('seg_1B55_04.asm', '27FC', 'mov bx, dx'),
    ('seg_1B55_04.asm', '27FE', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_04.asm', '2801', 'xor dx, dx'),
    ('seg_1B55_04.asm', '2803', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2808', 'mov cx, ax'),
    ('seg_1B55_04.asm', '280A', 'mov bx, dx'),
    ('seg_1B55_04.asm', '280C', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_04.asm', '280F', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_1B55_04.asm', '2813', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2815', 'mov dx, ax'),
    ('seg_1B55_04.asm', '2817', 'mov ax, 0x1f'),
    ('seg_1B55_04.asm', '281A', 'sub ax, dx'),
    ('seg_1B55_04.asm', '281C', 'cdq'),
    ('seg_1B55_04.asm', '281D', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2822', 'mov cx, 0x1e'),
    ('seg_1B55_04.asm', '2825', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2827', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '282C', 'pop cx'),
    ('seg_1B55_04.asm', '282D', 'pop bx'),
    ('seg_1B55_04.asm', '282E', 'add ax, cx'),
    ('seg_1B55_04.asm', '2830', 'adc dx, bx'),
    ('seg_1B55_04.asm', '2832', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_04.asm', '2835', 'mov word ptr [bp - 0xa], dx'),
    ('seg_1B55_04.asm', '2838', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_1B55_04.asm', '283B', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '283E', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '2841', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_04.asm', '2844', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2847', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '284A', 'leave'),
    ('seg_1B55_04.asm', '284B', 'ret 2'),
    ('seg_1B55_04.asm', '284E', 'enter 0x12, 0'),
    ('seg_1B55_04.asm', '2852', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_04.asm', '2856', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '2859', 'xor ah, ah'),
    ('seg_1B55_04.asm', '285B', 'mov si, ax'),
    ('seg_1B55_04.asm', '285D', 'shl ax, 1'),
    ('seg_1B55_04.asm', '285F', 'add ax, si'),
    ('seg_1B55_04.asm', '2861', 'mov dx, ax'),
    ('seg_1B55_04.asm', '2863', 'imul ax, word ptr [0xd6e6], 0xae'),
    ('seg_1B55_04.asm', '2869', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_04.asm', '286D', 'add di, ax'),
    ('seg_1B55_04.asm', '286F', 'add di, dx'),
    ('seg_1B55_04.asm', '2871', 'add di, 0xff4f'),
    ('seg_1B55_04.asm', '2875', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_04.asm', '2878', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_04.asm', '287B', 'push word ptr [0xd6e4]'),
    ('seg_1B55_04.asm', '287F', 'call 0x2735'),
    ('seg_1B55_04.asm', '2882', 'push dx'),
    ('seg_1B55_04.asm', '2883', 'push ax'),
    ('seg_1B55_04.asm', '2884', 'push word ptr [0xd6e6]'),
    ('seg_1B55_04.asm', '2888', 'call 0x2735'),
    ('seg_1B55_04.asm', '288B', 'pop cx'),
    ('seg_1B55_04.asm', '288C', 'pop bx'),
    ('seg_1B55_04.asm', '288D', 'add ax, cx'),
    ('seg_1B55_04.asm', '288F', 'adc dx, bx'),
    ('seg_1B55_04.asm', '2891', 'mov word ptr [0xd6e8], ax'),
    ('seg_1B55_04.asm', '2894', 'mov word ptr [0xd6ea], dx'),
    ('seg_1B55_04.asm', '2898', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '289B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_04.asm', '289F', 'and al, 0xf'),
    ('seg_1B55_04.asm', '28A1', 'cmp al, 1'),
    ('seg_1B55_04.asm', '28A3', 'jne 0x28e3'),
    ('seg_1B55_04.asm', '28A5', 'push word ptr [0xd6e6]'),
    ('seg_1B55_04.asm', '28A9', 'push cs'),
    ('seg_1B55_04.asm', '28AA', 'call 0x2700'),
    ('seg_1B55_04.asm', '28AD', 'cmp dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '28B1', 'jl 0x28bb'),
    ('seg_1B55_04.asm', '28B3', 'jg 0x28e0'),
    ('seg_1B55_04.asm', '28B5', 'cmp ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '28B9', 'jae 0x28e0'),
    ('seg_1B55_04.asm', '28BB', 'push 0x32'),
    ('seg_1B55_04.asm', '28BD', 'call far 232A:076D'),
    ('seg_1B55_04.asm', '28C2', 'cdq'),
    ('seg_1B55_04.asm', '28C3', 'push dx'),
    ('seg_1B55_04.asm', '28C4', 'push ax'),
    ('seg_1B55_04.asm', '28C5', 'push word ptr [0xd6e6]'),
    ('seg_1B55_04.asm', '28C9', 'push cs'),
    ('seg_1B55_04.asm', '28CA', 'call 0x2700'),
    ('seg_1B55_04.asm', '28CD', 'add ax, 1'),
    ('seg_1B55_04.asm', '28D0', 'adc dx, 0'),
    ('seg_1B55_04.asm', '28D3', 'pop cx'),
    ('seg_1B55_04.asm', '28D4', 'pop bx'),
    ('seg_1B55_04.asm', '28D5', 'sub ax, cx'),
    ('seg_1B55_04.asm', '28D7', 'sbb dx, bx'),
    ('seg_1B55_04.asm', '28D9', 'mov word ptr [0xd6e8], ax'),
    ('seg_1B55_04.asm', '28DC', 'mov word ptr [0xd6ea], dx'),
    ('seg_1B55_04.asm', '28E0', 'jmp 0x2970'),
    ('seg_1B55_04.asm', '28E3', 'mov ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '28E6', 'mov dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '28EA', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '28ED', 'xor bx, bx'),
    ('seg_1B55_04.asm', '28EF', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '28F4', 'mov cx, ax'),
    ('seg_1B55_04.asm', '28F6', 'mov bx, dx'),
    ('seg_1B55_04.asm', '28F8', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '28FB', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '28FE', 'cmp al, 3'),
    ('seg_1B55_04.asm', '2900', 'jb 0x2906'),
    ('seg_1B55_04.asm', '2902', 'cmp al, 4'),
    ('seg_1B55_04.asm', '2904', 'jbe 0x290a'),
    ('seg_1B55_04.asm', '2906', 'mov al, 0'),
    ('seg_1B55_04.asm', '2908', 'jmp 0x290c'),
    ('seg_1B55_04.asm', '290A', 'mov al, 1'),
    ('seg_1B55_04.asm', '290C', 'cwde'),
    ('seg_1B55_04.asm', '290D', 'mov di, ax'),
    ('seg_1B55_04.asm', '290F', 'mov al, byte ptr [di + 0x1086]'),
    ('seg_1B55_04.asm', '2913', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2915', 'xor dx, dx'),
    ('seg_1B55_04.asm', '2917', 'cmp dx, bx'),
    ('seg_1B55_04.asm', '2919', 'jl 0x2921'),
    ('seg_1B55_04.asm', '291B', 'jg 0x2970'),
    ('seg_1B55_04.asm', '291D', 'cmp ax, cx'),
    ('seg_1B55_04.asm', '291F', 'jae 0x2970'),
    ('seg_1B55_04.asm', '2921', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '2924', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '2927', 'cmp al, 3'),
    ('seg_1B55_04.asm', '2929', 'jb 0x292f'),
    ('seg_1B55_04.asm', '292B', 'cmp al, 4'),
    ('seg_1B55_04.asm', '292D', 'jbe 0x2933'),
    ('seg_1B55_04.asm', '292F', 'mov al, 0'),
    ('seg_1B55_04.asm', '2931', 'jmp 0x2935'),
    ('seg_1B55_04.asm', '2933', 'mov al, 1'),
    ('seg_1B55_04.asm', '2935', 'cwde'),
    ('seg_1B55_04.asm', '2936', 'mov di, ax'),
    ('seg_1B55_04.asm', '2938', 'mov al, byte ptr [di + 0x1086]'),
    ('seg_1B55_04.asm', '293C', 'xor ah, ah'),
    ('seg_1B55_04.asm', '293E', 'xor dx, dx'),
    ('seg_1B55_04.asm', '2940', 'mov word ptr [0xd6e8], ax'),
    ('seg_1B55_04.asm', '2943', 'mov word ptr [0xd6ea], dx'),
    ('seg_1B55_04.asm', '2947', 'push 0x1f4'),
    ('seg_1B55_04.asm', '294A', 'call far 232A:076D'),
    ('seg_1B55_04.asm', '294F', 'cdq'),
    ('seg_1B55_04.asm', '2950', 'push dx'),
    ('seg_1B55_04.asm', '2951', 'push ax'),
    ('seg_1B55_04.asm', '2952', 'mov ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '2955', 'mov dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '2959', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '295C', 'xor bx, bx'),
    ('seg_1B55_04.asm', '295E', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2963', 'pop cx'),
    ('seg_1B55_04.asm', '2964', 'pop bx'),
    ('seg_1B55_04.asm', '2965', 'sub ax, cx'),
    ('seg_1B55_04.asm', '2967', 'sbb dx, bx'),
    ('seg_1B55_04.asm', '2969', 'mov word ptr [0xd6e8], ax'),
    ('seg_1B55_04.asm', '296C', 'mov word ptr [0xd6ea], dx'),
    ('seg_1B55_04.asm', '2970', 'mov word ptr [bp - 6], 1'),
    ('seg_1B55_04.asm', '2975', 'jmp 0x297a'),
    ('seg_1B55_04.asm', '2977', 'inc word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '297A', 'mov di, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '297D', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_04.asm', '2981', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2983', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_1B55_04.asm', '2987', 'je 0x299b'),
    ('seg_1B55_04.asm', '2989', 'mov di, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '298C', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_04.asm', '2990', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2992', 'cmp ax, word ptr [0xd6e4]'),
    ('seg_1B55_04.asm', '2996', 'je 0x299b'),
    ('seg_1B55_04.asm', '2998', 'jmp 0x2a71'),
    ('seg_1B55_04.asm', '299B', 'imul ax, word ptr [bp - 6], 0x5e'),
    ('seg_1B55_04.asm', '299F', 'les di, ptr [0xdcc4]'),
    ('seg_1B55_04.asm', '29A3', 'add di, ax'),
    ('seg_1B55_04.asm', '29A5', 'add di, 0xffa2'),
    ('seg_1B55_04.asm', '29A9', 'mov word ptr [bp - 0xe], di'),
    ('seg_1B55_04.asm', '29AC', 'mov word ptr [bp - 0xc], es'),
    ('seg_1B55_04.asm', '29AF', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_04.asm', '29B3', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '29B6', 'xor ah, ah'),
    ('seg_1B55_04.asm', '29B8', 'shl ax, 2'),
    ('seg_1B55_04.asm', '29BB', 'mov dx, ax'),
    ('seg_1B55_04.asm', '29BD', 'imul ax, word ptr [bp - 6], 0xe8'),
    ('seg_1B55_04.asm', '29C2', 'les di, ptr [0xdcdc]'),
    ('seg_1B55_04.asm', '29C6', 'add di, ax'),
    ('seg_1B55_04.asm', '29C8', 'add di, dx'),
    ('seg_1B55_04.asm', '29CA', 'add di, 0xff14'),
    ('seg_1B55_04.asm', '29CE', 'mov word ptr [bp - 0x12], di'),
    ('seg_1B55_04.asm', '29D1', 'mov word ptr [bp - 0x10], es'),
    ('seg_1B55_04.asm', '29D4', 'imul ax, word ptr [0xd6e6], 0x3e'),
    ('seg_1B55_04.asm', '29D9', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '29DD', 'add di, ax'),
    ('seg_1B55_04.asm', '29DF', 'mov al, byte ptr es:[di - 7]'),
    ('seg_1B55_04.asm', '29E3', 'cwde'),
    ('seg_1B55_04.asm', '29E4', 'mov di, ax'),
    ('seg_1B55_04.asm', '29E6', 'mov al, byte ptr [di + 0x1074]'),
    ('seg_1B55_04.asm', '29EA', 'xor ah, ah'),
    ('seg_1B55_04.asm', '29EC', 'xor dx, dx'),
    ('seg_1B55_04.asm', '29EE', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '29F1', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_04.asm', '29F4', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '29F7', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '29FA', 'cwde'),
    ('seg_1B55_04.asm', '29FB', 'mov di, ax'),
    ('seg_1B55_04.asm', '29FD', 'mov al, byte ptr [di + 0x107c]'),
    ('seg_1B55_04.asm', '2A01', 'cwde'),
    ('seg_1B55_04.asm', '2A02', 'cdq'),
    ('seg_1B55_04.asm', '2A03', 'add word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '2A06', 'adc word ptr [bp - 2], dx'),
    ('seg_1B55_04.asm', '2A09', 'mov ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '2A0C', 'mov dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '2A10', 'mov cx, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2A13', 'mov bx, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '2A16', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2A1B', 'mov cx, 2'),
    ('seg_1B55_04.asm', '2A1E', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2A20', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '2A25', 'les di, ptr [bp - 0xe]'),
    ('seg_1B55_04.asm', '2A28', 'mov word ptr es:[di + 0x1a], ax'),
    ('seg_1B55_04.asm', '2A2C', 'mov word ptr es:[di + 0x1c], dx'),
    ('seg_1B55_04.asm', '2A30', 'mov di, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '2A33', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_04.asm', '2A37', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_04.asm', '2A3A', 'mov byte ptr es:[di + 3], al'),
    ('seg_1B55_04.asm', '2A3E', 'mov ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '2A41', 'mov dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '2A45', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '2A48', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2A4A', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '2A4F', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_04.asm', '2A52', 'mov byte ptr es:[di], al'),
    ('seg_1B55_04.asm', '2A55', 'mov ax, word ptr [0xd6e8]'),
    ('seg_1B55_04.asm', '2A58', 'mov dx, word ptr [0xd6ea]'),
    ('seg_1B55_04.asm', '2A5C', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '2A5F', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2A61', 'call far 26C9:0A67'),
    ('seg_1B55_04.asm', '2A66', 'mov ax, cx'),
    ('seg_1B55_04.asm', '2A68', 'mov dx, bx'),
    ('seg_1B55_04.asm', '2A6A', 'les di, ptr [bp - 0x12]'),
    ('seg_1B55_04.asm', '2A6D', 'mov word ptr es:[di + 1], ax'),
    ('seg_1B55_04.asm', '2A71', 'cmp word ptr [bp - 6], 2'),
    ('seg_1B55_04.asm', '2A75', 'je 0x2a7a'),
    ('seg_1B55_04.asm', '2A77', 'jmp 0x2977'),
    ('seg_1B55_04.asm', '2A7A', 'leave'),
    ('seg_1B55_04.asm', '2A7B', 'retf'),
    ('seg_0AB9_21.asm', 'E2D1', 'call 0x86e9'),
    ('seg_0AB9_21.asm', 'E2D4', 'call far 1B55:284E'),
    ('seg_0AB9_21.asm', 'E2D9', 'call 0xda41'),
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


def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def s8(b):
    return b - 256 if b & 0x80 else b


def factor(kind):
    """2735 (2786-27A9): 8 for a friendly (DS:D6DD = 0 for the kinds 1, 2, 9, F161), else 12 for a league fixture and 15 for the others."""
    if kind in FRIENDLY_KINDS:
        return 8
    return 12 if kind == 0 else 15


def support_term(place, fans, venue, kind, table=None, *, step=18, base=31, div=30, use_venue=True, use_place=True, fixed=None):
    """2735 without its draw: trunc((31 - place) * DS:1022[12 * (venue != 0) + min(11, fans / 18)] * fans * factor / 30). The keywords change one constant (the mutations)."""
    t = min(11, fans // step)
    g = (table or DS)[0x1022 + (12 if venue and use_venue else 0) + t]
    return trunc_div((base - (place if use_place else 0)) * g * fans * (fixed or factor(kind)), div)


def capped(att, cap, draw):
    """284E (28AA-28DC): above the home stadium's capacity the attendance is cap + 1 - random(50)."""
    return cap + 1 - draw if cap < att else att


def neutral_capped(att, kind, draw):
    """284E (28E3-2970): away from the stadium rule, a cap of DS:1086[1 for the kinds 3 and 4, else 0] thousand, minus random(500)."""
    limit = DS[0x1086 + (1 if kind in (3, 4) else 0)]
    return limit * 1000 - draw if limit < att // 1000 else att


def gate(att, level, kind):
    """284E (2A09-2A2C): attendance * (DS:1074[level] + signed DS:107C[kind]) / 2, the signed 32-bit divide."""
    return trunc_div(att * (DS[0x1074 + level] + s8(DS[0x107C + kind])), 2)


def history_entry(att, club):
    """284E (2A30-2A6D): the 4-byte record of the week: attendance / 1000 (a byte), attendance mod 1000 (a word), the manager's club."""
    return bytes([att // 1000, att % 1000 & 255, att % 1000 >> 8, club])


def history(img, manager=1):
    """The (week, attendance, club) of every week with a record of the manager: `[DS:DCDC] + 0xE8 * (m - 1) + 4 * (week - 1)`."""
    out = []
    for wk in range(1, 59):
        o = HISTORY + 0xE8 * (manager - 1) + 4 * (wk - 1)
        if img[o + 3]:
            out.append((wk, img[o] * 1000 + (img[o + 1] | img[o + 2] << 8), img[o + 3]))
    return out


def sides(img, week, opponent, venue):
    """(home club, away club): the human club is the home side when its entry's venue nibble is 1, else the opponent is (on a neutral ground, nibble 2 in both entries, either may be listed first)."""
    return (HUMAN, opponent) if venue == 1 else (opponent, HUMAN)


def side_terms(img, week, clubs, places, table=None, **kw):
    """The two clubs' support terms (without draws) for a fixture of the week; `places[club]` is the place at the match."""
    total = 0
    for c in clubs:
        kind, _, flags = cal(img, c, week)
        total += support_term(places[c], img[FANS + c - 1], flags & 15, kind, table, **kw)
    return total


def places_of(img, clubs):
    return {c: T193.rec(img, c)[0x36] for c in clubs}


def window(att_s, att, lo=2, hi=1998):
    return lo <= att - att_s <= hi


EXACT_WEEKS = ((4, 4), (16, 16), (19, 19), (32, 32), (37, 37), (47, 47), (56, 56))    # (week, save whose places are the match's)
CAPPED_WEEKS = ((5, 4), (25, 25))
MUTATIONS = {
    'factor_12': dict(fixed=12), 'factor_8': dict(fixed=8), 'factor_15': dict(fixed=15),
    'step_16': dict(step=16), 'step_20': dict(step=20), 'no_venue_row': dict(use_venue=False),
    'base_32': dict(base=32), 'base_30': dict(base=30), 'no_place': dict(use_place=False),
    'div_20': dict(div=20), 'div_40': dict(div=40),
}


def week_facts(img, week):
    kind, opp, flags = cal(img, HUMAN, week)
    home, away = sides(img, week, opp, flags & 15)
    return kind, opp, flags & 15, home, away


def attendance_of(img, week):
    return dict((w, a) for w, a, _ in history(img))[week]


def season_survey(games):
    by = dict((img[GAME], img) for _, img in games)
    cnt = dict(saves=0, gate_ok=0, levels=set(), kinds=set(), away_paid=0, history=0, entries_ok=0, in_bounds=0, home_capped=0, over_cap=0, neutral_over=0, neutral_capped=0,
               cap_draws=[], neutral_draws=[])
    for _, img in games:
        w = img[GAME]
        kind, opp, venue, home, away = week_facts(img, w)
        att = attendance_of(img, w)
        rec = T204.record_of(img)
        cands = [home] if venue == 1 or cal(img, opp, w)[2] & 15 == 1 else [HUMAN, opp]
        ok = any(gate(att, T193.rec(img, c)[0x37], cal(img, c, w)[0]) == rec[0x1E] for c in cands)
        cnt['saves'] += 1
        cnt['gate_ok'] += int(ok)
        cnt['levels'].update(T193.rec(img, c)[0x37] for c in cands)
        cnt['kinds'].add(kind)
        cnt['away_paid'] += int(venue != 1 and ok)
    img = by[56]
    for w, att, club in history(img):
        kind, opp, venue, home, away = week_facts(img, w)
        lo = side_terms(img, w, (home, away), {home: 16, away: 16}) + 2
        hi = side_terms(img, w, (home, away), {home: 0, away: 0}) + 1998
        cap = img[STADIUM + home - 1] * 1000
        cnt['history'] += 1
        o = HISTORY + 4 * (w - 1)
        cnt['entries_ok'] += int(bytes(img[o:o + 4]) == history_entry(att, club))
        home_venue = cal(img, home, w)[2] & 15 == 1
        hit = home_venue and cap - 49 <= att <= cap
        cnt['home_capped'] += int(hit)
        cnt['in_bounds'] += int(lo <= att <= hi or hit)
        cnt['over_cap'] += int(home_venue and att > cap)
        limit = DS[0x1086 + (1 if kind in (3, 4) else 0)] * 1000
        cnt['neutral_over'] += int(not home_venue and att > limit)
        if hit:
            cnt['cap_draws'].append(cap + 1 - att)
        if not home_venue and limit - 499 <= att <= limit:
            cnt['neutral_capped'] += 1
            cnt['neutral_draws'].append(limit - att)
    cnt['levels'] = sorted(cnt['levels'])
    cnt['kinds'] = sorted(cnt['kinds'])
    cnt['cap_draws'].sort()
    # the exact weeks
    def run(**kw):
        e = c = 0
        for w, src in EXACT_WEEKS:
            img = by[w]
            kind, opp, venue, home, away = week_facts(img, w)
            S = side_terms(img, w, (home, away), places_of(by[src], (home, away)), **kw)
            e += int(window(S, attendance_of(img, w)))
        for w, src in CAPPED_WEEKS:
            img = by[w]
            kind, opp, venue, home, away = week_facts(img, w)
            S = side_terms(img, w, (home, away), places_of(by[src], (home, away)), **kw)
            cap = img[STADIUM + home - 1] * 1000
            att = attendance_of(img, w)
            c += int(S + 1998 > cap and cap - 49 <= att <= cap)
        return e, c
    cnt['exact'], cnt['capped'] = run()
    cnt['mutations'] = {k: run(**kw) for k, kw in MUTATIONS.items()}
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
        raise SystemExit('T208 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T208 listing ok: {len(CITED)} cited instructions and the four tables')
    out = {}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T208 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        if (ss['saves'], ss['gate_ok'], ss['away_paid'], ss['history'], ss['entries_ok'], ss['in_bounds'], ss['over_cap'], ss['neutral_over'], ss['exact'], ss['capped'],
                ss['levels'], ss['kinds']) != (10, 10, 7, 48, 48, 48, 0, 0, len(EXACT_WEEKS), len(CAPPED_WEEKS), [1], [0, 1, 3]):
            raise SystemExit(f'T208 FAILED: {ss}')
        if not ss['cap_draws'] or not all(1 <= d <= 50 for d in ss['cap_draws']) or ss['neutral_capped'] != 1 or not all(1 <= d <= 500 for d in ss['neutral_draws']):
            raise SystemExit(f'T208 FAILED: the caps: {ss}')
        if any(v == (ss['exact'], ss['capped']) for v in ss['mutations'].values()):
            raise SystemExit(f'T208 FAILED: a changed reading is not refused: {ss}')
        print(f"T208 ok: {ss['saves']} saves: Gate receipts = attendance * (price + adjustment) / 2 in all (the club is paid in the {ss['away_paid']} away or neutral matches too); the week-56 save's {ss['history']} attendance records "
              f"are all of the 4-byte layout and in the model's bounds; {len(ss['cap_draws'])} home matches sit at the stadium cap (cap + 1 - random(50), draws {ss['cap_draws'][0]} ... {ss['cap_draws'][-1]}), "
              f"{ss['neutral_capped']} neutral ground at 75,000 - random(500); {ss['exact']} of {len(EXACT_WEEKS)} weeks with known places are in the exact window, {ss['capped']} of {len(CAPPED_WEEKS)} are capped")
        print(f"  changed readings (exact weeks, capped weeks): {ss['mutations']}")
        out['season'] = json.loads(json.dumps(ss))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T208 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T208', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
