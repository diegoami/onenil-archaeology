#!/usr/bin/env python3
"""T270: three routines of the match engine's choice of a team-mate and of a spot (`0AB9:2327`, `24EB`, `2505`): the listing they are run from, the tables they read, the rule the finding states (`model.py`)
and the routines' machine code.

    python3 runs/T270/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the three), the tables, the rule against the machine code on the
                                             named calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the value, the calls to the stubs, the records, the data segment)
    python3 runs/T270/check.py --record      write choice-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't270_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'choice-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '2327'): ('seg_0AB9_04.asm', '75948ab98b5e4d2c9a289dd83d70115764d1e48a4e4315f84344b27ece106992', 205),
    ('0AB9', '24EB'): ('seg_0AB9_04.asm', '27b0074740f6743bdff1043d22abfa006f31638747d0222e9cbfae3525034370', 16),
    ('0AB9', '2505'): ('seg_0AB9_04.asm', '629c28191fe302a2e4a2a58545e3a7f8bf81a763fc305452a243fcefcd3fdc22', 126),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '19A0'): ('seg_0AB9_03.asm', 'e07a432638521ffcdcbdd9ba0dbfe854157f5d881bccb148485cf2bd7eea6576', 16),
    ('0AB9', '1CA1'): ('seg_0AB9_03.asm', '26401b0164497a58ed32437adf8946a1820406e2204dfff73112f56f0ea94103', 9),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '1FD3'): ('seg_0AB9_04.asm', 'd25fb624b486bca3067bb428b56604cc57ad3771b9810687236b481a28ed0126', 49),
    ('0AB9', '2029'): ('seg_0AB9_04.asm', '5b56c5bc17d52a1ec3dca1e9b19f67fcbbf79c544c5e4d388ec0e37e2de4ef24', 49),
    ('0AB9', '2304'): ('seg_0AB9_04.asm', '2a7ab299d6f9582bf7853e152a4599ba9f69af0566f66192af02179d98c9d24e', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines
    ('seg_0AB9_04.asm', '2327', 'enter 0xe, 0'),
    ('seg_0AB9_04.asm', '232B', 'push 3'),
    ('seg_0AB9_04.asm', '232D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2330', 'push es'),
    ('seg_0AB9_04.asm', '2331', 'push di'),
    ('seg_0AB9_04.asm', '2332', 'push cs'),
    ('seg_0AB9_04.asm', '2333', 'call 0x1a4c'),
    ('seg_0AB9_04.asm', '2336', 'or al, al'),
    ('seg_0AB9_04.asm', '2338', 'jne 0x235c'),
    ('seg_0AB9_04.asm', '233A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '233D', 'push es'),
    ('seg_0AB9_04.asm', '233E', 'push di'),
    ('seg_0AB9_04.asm', '233F', 'push cs'),
    ('seg_0AB9_04.asm', '2340', 'call 0x1f33'),
    ('seg_0AB9_04.asm', '2343', 'or al, al'),
    ('seg_0AB9_04.asm', '2345', 'je 0x2358'),
    ('seg_0AB9_04.asm', '2347', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '234A', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '234E', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2350', 'push ax'),
    ('seg_0AB9_04.asm', '2351', 'call 0'),
    ('seg_0AB9_04.asm', '2354', 'or al, al'),
    ('seg_0AB9_04.asm', '2356', 'je 0x235c'),
    ('seg_0AB9_04.asm', '2358', 'mov al, 0'),
    ('seg_0AB9_04.asm', '235A', 'jmp 0x235e'),
    ('seg_0AB9_04.asm', '235C', 'mov al, 1'),
    ('seg_0AB9_04.asm', '235E', 'mov byte ptr [bp - 0xb], al'),
    ('seg_0AB9_04.asm', '2361', 'call 0x19a0'),
    ('seg_0AB9_04.asm', '2364', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2366', 'mov al, byte ptr [bp - 0xb]'),
    ('seg_0AB9_04.asm', '2369', 'cwde'),
    ('seg_0AB9_04.asm', '236A', 'mov di, ax'),
    ('seg_0AB9_04.asm', '236C', 'mov al, byte ptr [di + 0xa14]'),
    ('seg_0AB9_04.asm', '2370', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2372', 'add ax, dx'),
    ('seg_0AB9_04.asm', '2374', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_04.asm', '2377', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '237A', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '237E', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2380', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_04.asm', '2383', 'push 2'),
    ('seg_0AB9_04.asm', '2385', 'push es'),
    ('seg_0AB9_04.asm', '2386', 'push di'),
    ('seg_0AB9_04.asm', '2387', 'push cs'),
    ('seg_0AB9_04.asm', '2388', 'call 0x2304'),
    ('seg_0AB9_04.asm', '238B', 'mov word ptr [bp - 0xe], ax'),
    ('seg_0AB9_04.asm', '238E', 'push 0xb'),
    ('seg_0AB9_04.asm', '2390', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2393', 'push es'),
    ('seg_0AB9_04.asm', '2394', 'push di'),
    ('seg_0AB9_04.asm', '2395', 'push cs'),
    ('seg_0AB9_04.asm', '2396', 'call 0x2304'),
    ('seg_0AB9_04.asm', '2399', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '239C', 'jae 0x23a1'),
    ('seg_0AB9_04.asm', '239E', 'jmp 0x2478'),
    ('seg_0AB9_04.asm', '23A1', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_04.asm', '23A4', 'jmp 0x23a9'),
    ('seg_0AB9_04.asm', '23A6', 'dec word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '23A9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '23AC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '23B0', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '23B2', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '23B5', 'jne 0x23ba'),
    ('seg_0AB9_04.asm', '23B7', 'jmp 0x246d'),
    ('seg_0AB9_04.asm', '23BA', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '23BE', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '23C2', 'push ds'),
    ('seg_0AB9_04.asm', '23C3', 'push di'),
    ('seg_0AB9_04.asm', '23C4', 'push cs'),
    ('seg_0AB9_04.asm', '23C5', 'call 0x1ca1'),
    ('seg_0AB9_04.asm', '23C8', 'or al, al'),
    ('seg_0AB9_04.asm', '23CA', 'je 0x23cf'),
    ('seg_0AB9_04.asm', '23CC', 'jmp 0x246d'),
    ('seg_0AB9_04.asm', '23CF', 'push 0xa'),
    ('seg_0AB9_04.asm', '23D1', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '23D5', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '23D9', 'push ds'),
    ('seg_0AB9_04.asm', '23DA', 'push di'),
    ('seg_0AB9_04.asm', '23DB', 'push cs'),
    ('seg_0AB9_04.asm', '23DC', 'call 0x1fd3'),
    ('seg_0AB9_04.asm', '23DF', 'or al, al'),
    ('seg_0AB9_04.asm', '23E1', 'je 0x23e6'),
    ('seg_0AB9_04.asm', '23E3', 'jmp 0x246d'),
    ('seg_0AB9_04.asm', '23E6', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '23EA', 'cmp byte ptr [di - 0x32fe], 0xd'),
    ('seg_0AB9_04.asm', '23EF', 'je 0x246d'),
    ('seg_0AB9_04.asm', '23F1', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '23F4', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_04.asm', '23F7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '23FA', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_04.asm', '23FD', 'cwde'),
    ('seg_0AB9_04.asm', '23FE', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2400', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '2404', 'mov al, byte ptr [di - 0x3311]'),
    ('seg_0AB9_04.asm', '2408', 'cwde'),
    ('seg_0AB9_04.asm', '2409', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '240B', 'cdq'),
    ('seg_0AB9_04.asm', '240C', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '240E', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2410', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2412', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2415', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '2419', 'cwde'),
    ('seg_0AB9_04.asm', '241A', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '241C', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '2420', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_04.asm', '2424', 'cwde'),
    ('seg_0AB9_04.asm', '2425', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2427', 'cdq'),
    ('seg_0AB9_04.asm', '2428', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '242A', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '242C', 'add ax, cx'),
    ('seg_0AB9_04.asm', '242E', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_04.asm', '2431', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '2434', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_04.asm', '2437', 'mov al, 0'),
    ('seg_0AB9_04.asm', '2439', 'jbe 0x243c'),
    ('seg_0AB9_04.asm', '243B', 'inc ax'),
    ('seg_0AB9_04.asm', '243C', 'cmp al, byte ptr [bp - 0xb]'),
    ('seg_0AB9_04.asm', '243F', 'jne 0x2467'),
    ('seg_0AB9_04.asm', '2441', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2444', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2448', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '244A', 'cmp ax, word ptr [bp - 6]'),
    ('seg_0AB9_04.asm', '244D', 'je 0x2458'),
    ('seg_0AB9_04.asm', '244F', 'call far 24BC:0D3F'),
    ('seg_0AB9_04.asm', '2454', 'or al, al'),
    ('seg_0AB9_04.asm', '2456', 'je 0x2467'),
    ('seg_0AB9_04.asm', '2458', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '245C', 'mov al, byte ptr [di - 0x330a]'),
    ('seg_0AB9_04.asm', '2460', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2462', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_04.asm', '2465', 'jmp 0x246d'),
    ('seg_0AB9_04.asm', '2467', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_04.asm', '246A', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_04.asm', '246D', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '2470', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '2473', 'je 0x2478'),
    ('seg_0AB9_04.asm', '2475', 'jmp 0x23a6'),
    ('seg_0AB9_04.asm', '2478', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '247B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '247F', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2481', 'cmp ax, word ptr [bp - 6]'),
    ('seg_0AB9_04.asm', '2484', 'jne 0x24de'),
    ('seg_0AB9_04.asm', '2486', 'push 0xb'),
    ('seg_0AB9_04.asm', '2488', 'push es'),
    ('seg_0AB9_04.asm', '2489', 'push di'),
    ('seg_0AB9_04.asm', '248A', 'push cs'),
    ('seg_0AB9_04.asm', '248B', 'call 0x2304'),
    ('seg_0AB9_04.asm', '248E', 'mov word ptr [bp - 0xe], ax'),
    ('seg_0AB9_04.asm', '2491', 'push 2'),
    ('seg_0AB9_04.asm', '2493', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2496', 'push es'),
    ('seg_0AB9_04.asm', '2497', 'push di'),
    ('seg_0AB9_04.asm', '2498', 'push cs'),
    ('seg_0AB9_04.asm', '2499', 'call 0x2304'),
    ('seg_0AB9_04.asm', '249C', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '249F', 'ja 0x24de'),
    ('seg_0AB9_04.asm', '24A1', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_04.asm', '24A4', 'jmp 0x24a9'),
    ('seg_0AB9_04.asm', '24A6', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '24A9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '24AC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '24B0', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '24B2', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '24B5', 'je 0x24d6'),
    ('seg_0AB9_04.asm', '24B7', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '24BB', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '24BF', 'push ds'),
    ('seg_0AB9_04.asm', '24C0', 'push di'),
    ('seg_0AB9_04.asm', '24C1', 'push cs'),
    ('seg_0AB9_04.asm', '24C2', 'call 0x1ca1'),
    ('seg_0AB9_04.asm', '24C5', 'or al, al'),
    ('seg_0AB9_04.asm', '24C7', 'jne 0x24d6'),
    ('seg_0AB9_04.asm', '24C9', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_04.asm', '24CD', 'mov al, byte ptr [di - 0x330a]'),
    ('seg_0AB9_04.asm', '24D1', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '24D3', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_04.asm', '24D6', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '24D9', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '24DC', 'jne 0x24a6'),
    ('seg_0AB9_04.asm', '24DE', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_04.asm', '24E1', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_04.asm', '24E4', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '24E7', 'leave'),
    ('seg_0AB9_04.asm', '24E8', 'retf 4'),
    ('seg_0AB9_04.asm', '24EB', 'push bp'),
    ('seg_0AB9_04.asm', '24EC', 'mov bp, sp'),
    ('seg_0AB9_04.asm', '24EE', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '24F1', 'push es'),
    ('seg_0AB9_04.asm', '24F2', 'push di'),
    ('seg_0AB9_04.asm', '24F3', 'push cs'),
    ('seg_0AB9_04.asm', '24F4', 'call 0x2327'),
    ('seg_0AB9_04.asm', '24F7', 'push ax'),
    ('seg_0AB9_04.asm', '24F8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '24FB', 'push es'),
    ('seg_0AB9_04.asm', '24FC', 'push di'),
    ('seg_0AB9_04.asm', '24FD', 'push cs'),
    ('seg_0AB9_04.asm', '24FE', 'call 0x293a'),
    ('seg_0AB9_04.asm', '2501', 'leave'),
    ('seg_0AB9_04.asm', '2502', 'retf 4'),
    ('seg_0AB9_04.asm', '2505', 'enter 4, 0'),
    ('seg_0AB9_04.asm', '2509', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_04.asm', '250E', 'jne 0x2518'),
    ('seg_0AB9_04.asm', '2510', 'mov byte ptr [0xd0b8], 1'),
    ('seg_0AB9_04.asm', '2515', 'jmp 0x2621'),
    ('seg_0AB9_04.asm', '2518', 'push 0xb'),
    ('seg_0AB9_04.asm', '251A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_04.asm', '251D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_04.asm', '2521', 'push es'),
    ('seg_0AB9_04.asm', '2522', 'push di'),
    ('seg_0AB9_04.asm', '2523', 'push cs'),
    ('seg_0AB9_04.asm', '2524', 'call 0x2304'),
    ('seg_0AB9_04.asm', '2527', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_04.asm', '252A', 'push 1'),
    ('seg_0AB9_04.asm', '252C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_04.asm', '252F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_04.asm', '2533', 'push es'),
    ('seg_0AB9_04.asm', '2534', 'push di'),
    ('seg_0AB9_04.asm', '2535', 'push cs'),
    ('seg_0AB9_04.asm', '2536', 'call 0x2304'),
    ('seg_0AB9_04.asm', '2539', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '253C', 'jbe 0x2541'),
    ('seg_0AB9_04.asm', '253E', 'jmp 0x2621'),
    ('seg_0AB9_04.asm', '2541', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_04.asm', '2544', 'jmp 0x2549'),
    ('seg_0AB9_04.asm', '2546', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2549', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '254D', 'mov al, byte ptr [di - 0x330a]'),
    ('seg_0AB9_04.asm', '2551', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_04.asm', '2554', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_04.asm', '2558', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '255C', 'jne 0x2561'),
    ('seg_0AB9_04.asm', '255E', 'jmp 0x2616'),
    ('seg_0AB9_04.asm', '2561', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_04.asm', '2566', 'je 0x256b'),
    ('seg_0AB9_04.asm', '2568', 'jmp 0x2616'),
    ('seg_0AB9_04.asm', '256B', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '256F', 'mov al, byte ptr [di - 0x330a]'),
    ('seg_0AB9_04.asm', '2573', 'cmp al, byte ptr [0xd09e]'),
    ('seg_0AB9_04.asm', '2577', 'jne 0x257c'),
    ('seg_0AB9_04.asm', '2579', 'jmp 0x2616'),
    ('seg_0AB9_04.asm', '257C', 'push 0'),
    ('seg_0AB9_04.asm', '257E', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '2582', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '2586', 'push ds'),
    ('seg_0AB9_04.asm', '2587', 'push di'),
    ('seg_0AB9_04.asm', '2588', 'push cs'),
    ('seg_0AB9_04.asm', '2589', 'call 0x2029'),
    ('seg_0AB9_04.asm', '258C', 'or al, al'),
    ('seg_0AB9_04.asm', '258E', 'jne 0x2593'),
    ('seg_0AB9_04.asm', '2590', 'jmp 0x2616'),
    ('seg_0AB9_04.asm', '2593', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_04.asm', '2596', 'cmp al, 1'),
    ('seg_0AB9_04.asm', '2598', 'jb 0x259e'),
    ('seg_0AB9_04.asm', '259A', 'cmp al, 4'),
    ('seg_0AB9_04.asm', '259C', 'jbe 0x2616'),
    ('seg_0AB9_04.asm', '259E', 'call 0x1cd6'),
    ('seg_0AB9_04.asm', '25A1', 'or al, al'),
    ('seg_0AB9_04.asm', '25A3', 'mov al, 0'),
    ('seg_0AB9_04.asm', '25A5', 'jne 0x25a8'),
    ('seg_0AB9_04.asm', '25A7', 'inc ax'),
    ('seg_0AB9_04.asm', '25A8', 'cwde'),
    ('seg_0AB9_04.asm', '25A9', 'imul di, ax, 7'),
    ('seg_0AB9_04.asm', '25AC', 'mov al, byte ptr [di - 0x30d1]'),
    ('seg_0AB9_04.asm', '25B0', 'cwde'),
    ('seg_0AB9_04.asm', '25B1', 'cdq'),
    ('seg_0AB9_04.asm', '25B2', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '25B4', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '25B6', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '25B8', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '25BC', 'mov al, byte ptr [di - 0x3310]'),
    ('seg_0AB9_04.asm', '25C0', 'cwde'),
    ('seg_0AB9_04.asm', '25C1', 'cdq'),
    ('seg_0AB9_04.asm', '25C2', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '25C4', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '25C6', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '25C8', 'jle 0x2616'),
    ('seg_0AB9_04.asm', '25CA', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '25CE', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '25D2', 'push ds'),
    ('seg_0AB9_04.asm', '25D3', 'push di'),
    ('seg_0AB9_04.asm', '25D4', 'push cs'),
    ('seg_0AB9_04.asm', '25D5', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '25D8', 'or al, al'),
    ('seg_0AB9_04.asm', '25DA', 'mov al, 0'),
    ('seg_0AB9_04.asm', '25DC', 'jle 0x25df'),
    ('seg_0AB9_04.asm', '25DE', 'inc ax'),
    ('seg_0AB9_04.asm', '25DF', 'mov dl, al'),
    ('seg_0AB9_04.asm', '25E1', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '25E5', 'cmp byte ptr [di - 0x3310], 0'),
    ('seg_0AB9_04.asm', '25EA', 'mov al, 0'),
    ('seg_0AB9_04.asm', '25EC', 'jle 0x25ef'),
    ('seg_0AB9_04.asm', '25EE', 'inc ax'),
    ('seg_0AB9_04.asm', '25EF', 'cmp al, dl'),
    ('seg_0AB9_04.asm', '25F1', 'jne 0x2616'),
    ('seg_0AB9_04.asm', '25F3', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '25F7', 'cmp byte ptr [di - 0x3300], 0'),
    ('seg_0AB9_04.asm', '25FC', 'jne 0x2616'),
    ('seg_0AB9_04.asm', '25FE', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2601', 'mov byte ptr [0xd0a1], al'),
    ('seg_0AB9_04.asm', '2604', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_04.asm', '2608', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_04.asm', '260C', 'mov word ptr [0xd0aa], ax'),
    ('seg_0AB9_04.asm', '260F', 'mov byte ptr [0xd0bd], 0'),
    ('seg_0AB9_04.asm', '2614', 'jmp 0x2621'),
    ('seg_0AB9_04.asm', '2616', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2619', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '261C', 'je 0x2621'),
    ('seg_0AB9_04.asm', '261E', 'jmp 0x2546'),
    ('seg_0AB9_04.asm', '2621', 'leave'),
    ('seg_0AB9_04.asm', '2622', 'ret 2'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0A14, 0x0A16)]      # DIRECTION, SLOT, COST_START
TABLES_SHA = 'a1bf5ad21a313f2298c4efe77c2a371e14d89a87d937675207154444c35d6c8b'
FUZZ = [(1, 500), (2, 500), (3, 500), (4, 500)]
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
        problems.append('the tables at DS:A338, 0D56 and 0A14 changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.COST_START):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w0e=300` a word at +0xE (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def world(actor_index=3, turn=0, turn_word=0, reach_high=0, **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads, the byte `CF47` the reach reads; other bytes by their hex offset (`D0B8=1`)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    ds[0xCF47] = reach_high & 0xFF
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    """A record of 32 bytes (`b0`, `b1`, `b7`, `w0e` ...)."""
    return bytes(put(bytearray(32), 0, **fields))


def frame():
    return bytes(FL + ORACLE.FRAME_HIGH)


def random_case(rng):
    name = rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x1C, 0x22, 0x23, 0x24, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD400):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46:0xCF48] = rng.choice([0, 0x0A00, 0xF600, 0x2105, 0xDF01, 0x1905, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD072:0xD074] = rng.choice([0, 1, 0xFE, 0xFF, 0x100, rng.randrange(0x200)]).to_bytes(2, 'little')
    ds[0xD0B8] = rng.choice([0, 1, 1, 1])
    ds[0xD0A1] = rng.choice([0, 0, 0, 5])
    ds[0xD0BB] = rng.choice([0, 1, 2, 4, 5, 9])
    ds[0xD09E] = rng.choice([0, 0, 3, 13, 255])
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]), w0e=rng.randrange(16))
        if rng.random() < 0.6:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 1, 0xFF, 0x30, 0x80, 0x10, 0x05]), b0=rng.choice([0, 1, 5, 0xFB, 0x11]))
        if rng.random() < 0.5:
            put(ds, ACT + 25 * i, b11=0, b13=rng.choice([0, 0xD, 9]))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    frame_ = bytearray(rng.randrange(256) for _ in range(FL + ORACLE.FRAME_HIGH))
    script = {'1A4C': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(4)], '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(16)],
              '0D3F': [rng.choice([0, 1, 0x100]) for _ in range(16)], '293A': [rng.choice([0, 1, 0x1234, 0xFFFF]) for _ in range(2)]}
    return name, bytes(record), bytes(frame_), ORACLE.with_rows_pointer(ds), script


HELPERS = []


def machine(name, rec_, frame_, ds, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, [], rec_, frame_, ds, b'', b'', b'', script)


def compare(name, rec_, frame_, ds, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the parent's frame, the data segment, the stack."""
    want = machine(name, rec_, frame_, ds, script)
    frame_ = ORACLE.with_frame_pointer(frame_)
    try:
        value, calls, r2, f2, d2 = model.rule(name, rec_, frame_, ds, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}: the routine fails with {want["error"]}'
    got = None if value is None else want['ax'] if name in ('2327', '24EB') else want['ax'] & 0xFF
    if got != value or want['calls'] != calls or want['rec'] != r2 or want['frame'] != f2 or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:6]
        return (f'{name} record {rec_[:24].hex()}: the routine gives {got} (calls {want["calls"]}), the rule {value} (calls {calls}); '
                f'record {want["rec"] == r2} frame {want["frame"] == f2} data segment differs at {changed} stack {want["balanced"]}')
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
                break                      # a rule that fails five calls is found
    return problems


NAMED = []          # (claim, routine, record, frame, data segment, script)


def named(claim, routine, record=None, ds=None, script=None):
    NAMED.append((claim, routine, rec() if record is None else record, frame(), world() if ds is None else ds, script or {}))


def lined(ds, side0=0x05, side1=0x05):
    """The two lines `DS:CF2F`, `CF36` the zone test of `2505` reads."""
    ds[0xCF2F] = side0
    ds[0xCF36] = side1
    return ds


def team(ds, base_, **fields):
    """The slots `base_ + 2 ... base_ + 11` of a side with the same fields."""
    for i in range(base_ + 2, base_ + 12):
        actor(ds, i, b7=i, **fields)
    return ds


named('2327: the flag is 1 when 1A4C(3) says so (a different cost start, the farthest mate is chosen)', '2327', rec(b7=2), team(world(3), 0, b1=3, b0=1), {'1A4C': [1], '4F89': [0] * 10, '0D3F': [1] * 10})
named('2327: the flag is 0 for a record not behind: the nearest mate is chosen', '2327', rec(b7=2), actor(actor(team(world(3), 0, b1=9, b0=9), 5, b1=1, b0=0), 8, b1=2, b0=1), {'1A4C': [0], '4F89': [0] * 10, '0D3F': [1] * 10})
named('2327: a record behind and not a keeper sets the flag', '2327', rec(b7=2, b1=0xF0), team(world(3), 0, b1=3, b0=1), {'1A4C': [0], '4F89': [0] * 10, '0D3F': [1] * 10})
named('2327: a keeper behind does not', '2327', rec(b7=1, b1=0xF0), team(world(3), 0, b1=3, b0=1), {'1A4C': [0], '4F89': [0] * 10, '0D3F': [1] * 10})
named('2327: mates in the state 13 and mates 4F89 rejects are skipped; the last slot that is not rejected is the fall-back', '2327', rec(b7=2), team(world(3), 0, b1=3, b13=0xD), {'1A4C': [0], '4F89': [0] * 20, '0D3F': [1] * 10})
named('2327: the second side counts its slots from 13 to 22', '2327', rec(b7=14), team(world(14), 11, b1=3, b0=1), {'1A4C': [1], '4F89': [0] * 10, '0D3F': [0] * 10})
named('24EB: the choice of 2327 is handed to 293A with the record', '24EB', rec(b7=2), team(world(3), 0, b1=3, b0=1), {'1A4C': [1], '4F89': [0] * 10, '0D3F': [1] * 10, '293A': [0x1234]})
named('2505: the first call only sets the flag D0B8', '2505', rec(b7=2), world(3, D0B8=0))
named('2505: with D0B8 set the first mate in the zone ahead is recorded (D0A1, D0AA, D0BD := 0)', '2505', rec(b7=2), lined(team(world(3, D0B8=1, D0BD=7), 0, b1=9, b0=3), 0x05, 0x05))
named('2505: a mate on the line is not recorded', '2505', rec(b7=2), lined(team(world(3, D0B8=1, D0BD=7), 0, b1=5, b0=3), 0x05, 0x05))
named('2505: D0BB between 1 and 4 stops the search', '2505', rec(b7=2), lined(team(world(3, D0B8=1, D0BB=3), 0, b1=9), 5, 5))
named('2505: a mate already chosen (D0A1) stops it', '2505', rec(b7=2), lined(team(world(3, D0B8=1, D0A1=4), 0, b1=9), 5, 5))
named('2505: a mate whose byte +0x11 is not 0 is skipped', '2505', rec(b7=2), lined(team(world(3, D0B8=1), 0, b1=9, b11=1), 5, 5))


def scenario_case(rng, name):
    """A structured call: the slots' positions, rejections, states and the draws each of the two routines' branches reads."""
    index = rng.choice([2, 5, 14, 1, 12, 20])
    first_side = index < 12
    ds = world(rng.choice([2, 3, 11, 13, 14]), reach_high=rng.choice([0, 0, 0xF6, 5, 0x20, 0xE0]), turn_word=rng.choice([0, 0, 9]))
    base_ = 0 if first_side else 11
    for i in range(1, 23):
        actor(ds, i, b7=i if rng.random() < 0.9 else 0, b0=rng.choice([0, 1, 2, 5, 0xFE, 0xFB]), b1=rng.choice([0, 1, 2, 3, 6, 9, 0x20, 0x22, 0x23, 0xFE, 0xFB, 0xF7, 0xDD, 0xDE]),
              b11=rng.choice([0, 0, 0, 1]), b13=rng.choice([0, 0, 0xD, 9]), w0e=rng.randrange(8))
    ds[0xD0B8], ds[0xD0A1], ds[0xD0BB], ds[0xD09E] = rng.choice([1, 1, 0]), rng.choice([0, 0, 0, 3]), rng.choice([0, 0, 5, 1, 4]), rng.choice([0, 0, 255, 4])
    lined(ds, rng.choice([0, 5, 0x22]), rng.choice([0, 5, 0x22]))
    record = rec(b7=index, b0=rng.choice([0, 1, 5, 0xFB]), b1=rng.choice([0, 1, 5, 0xFB, 0xF0, 0x20]), w0e=rng.randrange(8))
    script = {'1A4C': [rng.choice([0, 1])], '4F89': [rng.choice([0, 0, 0, 1]) for _ in range(20)], '0D3F': [rng.choice([0, 1]) for _ in range(12)], '293A': [rng.choice([0, 0x55])]}
    return name, record, frame(), ds, script


def boundary_cases():
    """Structured calls of each routine, and the thresholds of the cost test and of the zone test."""
    cases = []
    rng = random.Random(99)
    for name in ('2327', '24EB', '2505'):
        cases += [scenario_case(rng, name) for _ in range(1500)]
    for far in (0, 1):                                   # the cost of a mate against the one before it, each side of equality
        for index in (2, 14):
            for delta in (-1, 0, 1):
                for answer in (0, 1):
                    base_ = 0 if index < 12 else 11
                    ds = team(world(3 if index < 12 else 14), base_, b1=4, b0=0)
                    actor(ds, base_ + 6, b1=4 + delta, b0=0)
                    cases.append(('2327', rec(b7=index), frame(), ds, {'1A4C': [far], '4F89': [0] * 20, '0D3F': [answer] * 10}))
    for line in (4, 5, 6):                               # `2505`: the line each side of the mate's distance
        for y in (4, 5, 6, 0xFB, 0xFA, 0xFC):
            for actor_index in (3, 14):
                ds = lined(team(world(actor_index, D0B8=1), 0, b1=y), line, line)
                cases.append(('2505', rec(b7=2), frame(), ds, {}))
                cases.append(('2505', rec(b7=14), frame(), lined(team(world(actor_index, D0B8=1), 11, b1=y), line, line), {}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, record, frame_, ds, script in (NAMED if named_ is None else named_):
        p = compare(routine, record, frame_, ds, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, record, frame_, ds, script in NAMED:
        want = machine(routine, record, frame_, ds, script)
        out.append({'claim': claim, 'routine': routine, 'value': None if routine == '2505' else want['ax'], 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T270', 'supersedes': 'choice-r0001.json (its named calls set the data segment through keys that dropped their first hex digit; T280)', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:2327, 24EB and 2505 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]} {old["calls"]}, the routine gives {new["value"]} {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T270 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
