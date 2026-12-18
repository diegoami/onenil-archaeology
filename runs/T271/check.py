#!/usr/bin/env python3
"""T271: the match engine's kick set-up `0AB9:2625` and its callers `2BC6`, `2C3D`, `2C84`, `2E53`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines'
machine code.

    python3 runs/T271/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the five), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the calls to the stubs, the record, the data segment, both CPU paths)
    python3 runs/T271/check.py --record      write setup-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't271_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'setup-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '2625'): ('seg_0AB9_04.asm', '59cdc0618b74f05c74725e11c26c995ad7339ee50d2d0e17ae6aa2742460dbfc', 354),
    ('0AB9', '2BC6'): ('seg_0AB9_05.asm', '9ff2d43be725a2e03ce552c4475ef87589ee4d45ce2687281075a6a59f6756d6', 54),
    ('0AB9', '2C3D'): ('seg_0AB9_05.asm', '7483774f46dbdf740bc832fbd3bb51d6328421d670a2fd513220026b27a111d2', 33),
    ('0AB9', '2C84'): ('seg_0AB9_05.asm', '6c40c7109b76f57aa836adad3651081ef07ccffc034ab313ac5cdbe2e758483c', 26),
    ('0AB9', '2E53'): ('seg_0AB9_05.asm', '9318bc7f02eb6d0cba78f0a0f2cb2c897386cc8caa595db7ec9157f36d11a015', 59),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '19A0'): ('seg_0AB9_03.asm', 'e07a432638521ffcdcbdd9ba0dbfe854157f5d881bccb148485cf2bd7eea6576', 16),
    ('0AB9', '1BD6'): ('seg_0AB9_03.asm', '258acf28b2014670ea34f6ea62bc5505ee7d1263ce42fd0ac52558d85ef2ccc0', 39),
    ('0AB9', '1CA1'): ('seg_0AB9_03.asm', '26401b0164497a58ed32437adf8946a1820406e2204dfff73112f56f0ea94103', 9),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '1FD3'): ('seg_0AB9_04.asm', 'd25fb624b486bca3067bb428b56604cc57ad3771b9810687236b481a28ed0126', 49),
    ('0AB9', '2029'): ('seg_0AB9_04.asm', '5b56c5bc17d52a1ec3dca1e9b19f67fcbbf79c544c5e4d388ec0e37e2de4ef24', 49),
    ('0AB9', '20F5'): ('seg_0AB9_04.asm', 'c701bf3fa03714262c845f29940797d7fe94dd0c25a3f12879f35d3fdfc2ad96', 28),
    ('0AB9', '2129'): ('seg_0AB9_04.asm', '5ae60f3d887fad65ce2b5ffb221956bd5731619f51690ae65a8dc5109824c9a1', 28),
    ('0AB9', '2304'): ('seg_0AB9_04.asm', '2a7ab299d6f9582bf7853e152a4599ba9f69af0566f66192af02179d98c9d24e', 16),
    ('0AB9', '2327'): ('seg_0AB9_04.asm', '75948ab98b5e4d2c9a289dd83d70115764d1e48a4e4315f84344b27ece106992', 205),
    ('0AB9', '24EB'): ('seg_0AB9_04.asm', '27b0074740f6743bdff1043d22abfa006f31638747d0222e9cbfae3525034370', 16),
    ('0AB9', '2505'): ('seg_0AB9_04.asm', '629c28191fe302a2e4a2a58545e3a7f8bf81a763fc305452a243fcefcd3fdc22', 126),
    ('0AB9', '2DB4'): ('seg_0AB9_05.asm', 'e107cab8c97c9ebace2120b73ac8aaa5d1c097c7cbc52573ab3f9ea5bb2fcfc7', 68),
    ('0AB9', '3B21'): ('seg_0AB9_06.asm', '2e407966f317acaf44c60100710bd5cadec4884a620cd4787b5f1ebab07ccfa2', 22),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
    ('26C9', '0A67'): ('seg_26C9_02.asm', '94a7ef4165d590d0174e6e96ec2a7c393006272bc9209df50b06791509905ba7', 97),
}
CITED = [   # (file, address, the listing's text): every instruction of the five routines
    ('seg_0AB9_04.asm', '2625', 'enter 6, 0'),
    ('seg_0AB9_04.asm', '2629', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '262C', 'mov byte ptr es:[di + 0x10], 5'),
    ('seg_0AB9_04.asm', '2631', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_0AB9_04.asm', '2634', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_04.asm', '2637', 'mov byte ptr [0xcf53], 1'),
    ('seg_0AB9_04.asm', '263C', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2640', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_04.asm', '2643', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_04.asm', '2646', 'sub byte ptr [bp - 2], al'),
    ('seg_0AB9_04.asm', '2649', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_04.asm', '264C', 'sub byte ptr [bp - 1], al'),
    ('seg_0AB9_04.asm', '264F', 'xor ax, ax'),
    ('seg_0AB9_04.asm', '2651', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_04.asm', '2654', 'xor ax, ax'),
    ('seg_0AB9_04.asm', '2656', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '2659', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '265C', 'cwde'),
    ('seg_0AB9_04.asm', '265D', 'cdq'),
    ('seg_0AB9_04.asm', '265E', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2660', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2662', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2664', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2667', 'cwde'),
    ('seg_0AB9_04.asm', '2668', 'cdq'),
    ('seg_0AB9_04.asm', '2669', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '266B', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '266D', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '266F', 'jle 0x26d3'),
    ('seg_0AB9_04.asm', '2671', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_04.asm', '2675', 'mov al, 0'),
    ('seg_0AB9_04.asm', '2677', 'jle 0x267a'),
    ('seg_0AB9_04.asm', '2679', 'inc ax'),
    ('seg_0AB9_04.asm', '267A', 'cwde'),
    ('seg_0AB9_04.asm', '267B', 'mov di, ax'),
    ('seg_0AB9_04.asm', '267D', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '2681', 'cwde'),
    ('seg_0AB9_04.asm', '2682', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_04.asm', '2685', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2688', 'cwde'),
    ('seg_0AB9_04.asm', '2689', 'cdq'),
    ('seg_0AB9_04.asm', '268A', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '268C', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '268E', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '2691', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2694', 'cwde'),
    ('seg_0AB9_04.asm', '2695', 'cdq'),
    ('seg_0AB9_04.asm', '2696', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2698', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '269A', 'cdq'),
    ('seg_0AB9_04.asm', '269B', 'mov cx, 2'),
    ('seg_0AB9_04.asm', '269E', 'idiv cx'),
    ('seg_0AB9_04.asm', '26A0', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '26A2', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '26A5', 'cwde'),
    ('seg_0AB9_04.asm', '26A6', 'cdq'),
    ('seg_0AB9_04.asm', '26A7', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '26A9', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '26AB', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '26AD', 'jl 0x26d0'),
    ('seg_0AB9_04.asm', '26AF', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_04.asm', '26B3', 'mov al, 0'),
    ('seg_0AB9_04.asm', '26B5', 'jle 0x26b8'),
    ('seg_0AB9_04.asm', '26B7', 'inc ax'),
    ('seg_0AB9_04.asm', '26B8', 'cwde'),
    ('seg_0AB9_04.asm', '26B9', 'mov di, ax'),
    ('seg_0AB9_04.asm', '26BB', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '26BF', 'cwde'),
    ('seg_0AB9_04.asm', '26C0', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '26C3', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '26C6', 'cwde'),
    ('seg_0AB9_04.asm', '26C7', 'cdq'),
    ('seg_0AB9_04.asm', '26C8', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '26CA', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '26CC', 'add word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '26D0', 'jmp 0x2765'),
    ('seg_0AB9_04.asm', '26D3', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_04.asm', '26D7', 'mov al, 0'),
    ('seg_0AB9_04.asm', '26D9', 'jle 0x26dc'),
    ('seg_0AB9_04.asm', '26DB', 'inc ax'),
    ('seg_0AB9_04.asm', '26DC', 'cwde'),
    ('seg_0AB9_04.asm', '26DD', 'mov di, ax'),
    ('seg_0AB9_04.asm', '26DF', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '26E3', 'cwde'),
    ('seg_0AB9_04.asm', '26E4', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '26E7', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '26EA', 'cwde'),
    ('seg_0AB9_04.asm', '26EB', 'cdq'),
    ('seg_0AB9_04.asm', '26EC', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '26EE', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '26F0', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '26F3', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '26F6', 'cwde'),
    ('seg_0AB9_04.asm', '26F7', 'cdq'),
    ('seg_0AB9_04.asm', '26F8', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '26FA', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '26FC', 'or ax, ax'),
    ('seg_0AB9_04.asm', '26FE', 'jle 0x2765'),
    ('seg_0AB9_04.asm', '2700', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2703', 'cwde'),
    ('seg_0AB9_04.asm', '2704', 'cdq'),
    ('seg_0AB9_04.asm', '2705', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2707', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2709', 'cdq'),
    ('seg_0AB9_04.asm', '270A', 'mov cx, 2'),
    ('seg_0AB9_04.asm', '270D', 'idiv cx'),
    ('seg_0AB9_04.asm', '270F', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2711', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2714', 'cwde'),
    ('seg_0AB9_04.asm', '2715', 'cdq'),
    ('seg_0AB9_04.asm', '2716', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2718', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '271A', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '271C', 'jl 0x2765'),
    ('seg_0AB9_04.asm', '271E', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_04.asm', '2722', 'mov al, 0'),
    ('seg_0AB9_04.asm', '2724', 'jle 0x2727'),
    ('seg_0AB9_04.asm', '2726', 'inc ax'),
    ('seg_0AB9_04.asm', '2727', 'cwde'),
    ('seg_0AB9_04.asm', '2728', 'mov di, ax'),
    ('seg_0AB9_04.asm', '272A', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '272E', 'cwde'),
    ('seg_0AB9_04.asm', '272F', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_04.asm', '2732', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2735', 'cwde'),
    ('seg_0AB9_04.asm', '2736', 'cdq'),
    ('seg_0AB9_04.asm', '2737', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2739', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '273B', 'add word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '273F', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_04.asm', '2742', 'cwde'),
    ('seg_0AB9_04.asm', '2743', 'cdq'),
    ('seg_0AB9_04.asm', '2744', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2746', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2748', 'cdq'),
    ('seg_0AB9_04.asm', '2749', 'mov cx, 2'),
    ('seg_0AB9_04.asm', '274C', 'idiv cx'),
    ('seg_0AB9_04.asm', '274E', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2750', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2753', 'cwde'),
    ('seg_0AB9_04.asm', '2754', 'cdq'),
    ('seg_0AB9_04.asm', '2755', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2757', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2759', 'cmp ax, cx'),
    ('seg_0AB9_04.asm', '275B', 'jl 0x2765'),
    ('seg_0AB9_04.asm', '275D', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_04.asm', '2760', 'shl ax, 1'),
    ('seg_0AB9_04.asm', '2762', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '2765', 'cmp word ptr [bp + 0xa], 6'),
    ('seg_0AB9_04.asm', '2769', 'jne 0x27a0'),
    ('seg_0AB9_04.asm', '276B', 'cmp word ptr [0xcf51], 0x14'),
    ('seg_0AB9_04.asm', '2770', 'jbe 0x2779'),
    ('seg_0AB9_04.asm', '2772', 'mov word ptr [bp + 0xa], 7'),
    ('seg_0AB9_04.asm', '2777', 'jmp 0x27a0'),
    ('seg_0AB9_04.asm', '2779', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '277C', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2780', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2782', 'push ax'),
    ('seg_0AB9_04.asm', '2783', 'call 0'),
    ('seg_0AB9_04.asm', '2786', 'or al, al'),
    ('seg_0AB9_04.asm', '2788', 'je 0x27a0'),
    ('seg_0AB9_04.asm', '278A', 'push word ptr [0xcf46]'),
    ('seg_0AB9_04.asm', '278E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2791', 'push es'),
    ('seg_0AB9_04.asm', '2792', 'push di'),
    ('seg_0AB9_04.asm', '2793', 'push cs'),
    ('seg_0AB9_04.asm', '2794', 'call 0x20f5'),
    ('seg_0AB9_04.asm', '2797', 'or al, al'),
    ('seg_0AB9_04.asm', '2799', 'je 0x27a0'),
    ('seg_0AB9_04.asm', '279B', 'mov word ptr [bp + 0xa], 8'),
    ('seg_0AB9_04.asm', '27A0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '27A3', 'mov byte ptr [0xd0bb], al'),
    ('seg_0AB9_04.asm', '27A6', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '27A9', 'cmp al, 1'),
    ('seg_0AB9_04.asm', '27AB', 'jb 0x27e4'),
    ('seg_0AB9_04.asm', '27AD', 'cmp al, 4'),
    ('seg_0AB9_04.asm', '27AF', 'ja 0x27e4'),
    ('seg_0AB9_04.asm', '27B1', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '27B4', 'add ax, 5'),
    ('seg_0AB9_04.asm', '27B7', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '27B9', 'push dx'),
    ('seg_0AB9_04.asm', '27BA', 'push ax'),
    ('seg_0AB9_04.asm', '27BB', 'mov di, word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '27BE', 'mov al, byte ptr [di + 0xa15]'),
    ('seg_0AB9_04.asm', '27C2', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '27C4', 'push ax'),
    ('seg_0AB9_04.asm', '27C5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '27C8', 'push es'),
    ('seg_0AB9_04.asm', '27C9', 'push di'),
    ('seg_0AB9_04.asm', '27CA', 'push cs'),
    ('seg_0AB9_04.asm', '27CB', 'call 0x1ae2'),
    ('seg_0AB9_04.asm', '27CE', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '27D0', 'mov cx, 3'),
    ('seg_0AB9_04.asm', '27D3', 'div cx'),
    ('seg_0AB9_04.asm', '27D5', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '27D7', 'push dx'),
    ('seg_0AB9_04.asm', '27D8', 'push ax'),
    ('seg_0AB9_04.asm', '27D9', 'call far 24BC:04C0'),
    ('seg_0AB9_04.asm', '27DE', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '27E1', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '27E4', 'cmp word ptr [bp + 0xa], 8'),
    ('seg_0AB9_04.asm', '27E8', 'jne 0x27ed'),
    ('seg_0AB9_04.asm', '27EA', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '27ED', 'cmp word ptr [0xcf51], 1'),
    ('seg_0AB9_04.asm', '27F2', 'ja 0x27f7'),
    ('seg_0AB9_04.asm', '27F4', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '27F7', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_04.asm', '27FA', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_04.asm', '27FE', 'jne 0x2803'),
    ('seg_0AB9_04.asm', '2800', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '2803', 'mov di, word ptr [bp + 0xa]'),
    ('seg_0AB9_04.asm', '2806', 'mov al, byte ptr [di + 0xa15]'),
    ('seg_0AB9_04.asm', '280A', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '280C', 'push ax'),
    ('seg_0AB9_04.asm', '280D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2810', 'push es'),
    ('seg_0AB9_04.asm', '2811', 'push di'),
    ('seg_0AB9_04.asm', '2812', 'push cs'),
    ('seg_0AB9_04.asm', '2813', 'call 0x1bd6'),
    ('seg_0AB9_04.asm', '2816', 'or al, al'),
    ('seg_0AB9_04.asm', '2818', 'je 0x281d'),
    ('seg_0AB9_04.asm', '281A', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '281D', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_04.asm', '2822', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_04.asm', '2825', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2829', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '282B', 'push ax'),
    ('seg_0AB9_04.asm', '282C', 'call 0'),
    ('seg_0AB9_04.asm', '282F', 'or al, al'),
    ('seg_0AB9_04.asm', '2831', 'je 0x2836'),
    ('seg_0AB9_04.asm', '2833', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '2836', 'cmp word ptr [bp + 0xa], 5'),
    ('seg_0AB9_04.asm', '283A', 'jne 0x284d'),
    ('seg_0AB9_04.asm', '283C', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '283F', 'shr ax, 1'),
    ('seg_0AB9_04.asm', '2841', 'push ax'),
    ('seg_0AB9_04.asm', '2842', 'call far 232A:076D'),
    ('seg_0AB9_04.asm', '2847', 'add word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '284B', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '284D', 'call far 24BC:0D3F'),
    ('seg_0AB9_04.asm', '2852', 'or al, al'),
    ('seg_0AB9_04.asm', '2854', 'jne 0x285d'),
    ('seg_0AB9_04.asm', '2856', 'cmp byte ptr [0xd0b6], 0'),
    ('seg_0AB9_04.asm', '285B', 'je 0x286e'),
    ('seg_0AB9_04.asm', '285D', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '2860', 'shr ax, 1'),
    ('seg_0AB9_04.asm', '2862', 'push ax'),
    ('seg_0AB9_04.asm', '2863', 'call far 232A:076D'),
    ('seg_0AB9_04.asm', '2868', 'sub word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '286C', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '286E', 'cmp word ptr [0xcf4d], 0'),
    ('seg_0AB9_04.asm', '2873', 'jne 0x289d'),
    ('seg_0AB9_04.asm', '2875', 'call far 24BC:0D3F'),
    ('seg_0AB9_04.asm', '287A', 'cwde'),
    ('seg_0AB9_04.asm', '287B', 'mov di, ax'),
    ('seg_0AB9_04.asm', '287D', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '2881', 'cwde'),
    ('seg_0AB9_04.asm', '2882', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_04.asm', '2885', 'cmp word ptr [0xcf4f], 0'),
    ('seg_0AB9_04.asm', '288A', 'mov al, 0'),
    ('seg_0AB9_04.asm', '288C', 'jle 0x288f'),
    ('seg_0AB9_04.asm', '288E', 'inc ax'),
    ('seg_0AB9_04.asm', '288F', 'cwde'),
    ('seg_0AB9_04.asm', '2890', 'mov di, ax'),
    ('seg_0AB9_04.asm', '2892', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '2896', 'cwde'),
    ('seg_0AB9_04.asm', '2897', 'add word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '289B', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '289D', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_04.asm', '28A0', 'cdq'),
    ('seg_0AB9_04.asm', '28A1', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '28A3', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '28A5', 'cmp ax, 1'),
    ('seg_0AB9_04.asm', '28A8', 'jne 0x28b1'),
    ('seg_0AB9_04.asm', '28AA', 'xor ax, ax'),
    ('seg_0AB9_04.asm', '28AC', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '28AF', 'jmp 0x28c1'),
    ('seg_0AB9_04.asm', '28B1', 'call far 24BC:0D3F'),
    ('seg_0AB9_04.asm', '28B6', 'cwde'),
    ('seg_0AB9_04.asm', '28B7', 'mov di, ax'),
    ('seg_0AB9_04.asm', '28B9', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_04.asm', '28BD', 'cwde'),
    ('seg_0AB9_04.asm', '28BE', 'mov word ptr [0xcf4f], ax'),
    ('seg_0AB9_04.asm', '28C1', 'mov byte ptr [0xd0b6], 0'),
    ('seg_0AB9_04.asm', '28C6', 'push 0'),
    ('seg_0AB9_04.asm', '28C8', 'push 2'),
    ('seg_0AB9_04.asm', '28CA', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_04.asm', '28CD', 'cdq'),
    ('seg_0AB9_04.asm', '28CE', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '28D0', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '28D2', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '28D4', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_04.asm', '28D7', 'cdq'),
    ('seg_0AB9_04.asm', '28D8', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '28DA', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '28DC', 'add ax, cx'),
    ('seg_0AB9_04.asm', '28DE', 'cdq'),
    ('seg_0AB9_04.asm', '28DF', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '28E1', 'mov bx, dx'),
    ('seg_0AB9_04.asm', '28E3', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '28E6', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '28E8', 'call far 26C9:0A67'),
    ('seg_0AB9_04.asm', '28ED', 'push dx'),
    ('seg_0AB9_04.asm', '28EE', 'push ax'),
    ('seg_0AB9_04.asm', '28EF', 'call far 24BC:04C0'),
    ('seg_0AB9_04.asm', '28F4', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_04.asm', '28F7', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_04.asm', '28FA', 'mov word ptr [0xd0a6], ax'),
    ('seg_0AB9_04.asm', '28FD', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '2900', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '2902', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2904', 'mov bx, dx'),
    ('seg_0AB9_04.asm', '2906', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_04.asm', '2909', 'cdq'),
    ('seg_0AB9_04.asm', '290A', 'call far 26C9:0A2A'),
    ('seg_0AB9_04.asm', '290F', 'add byte ptr [0xd0a7], al'),
    ('seg_0AB9_04.asm', '2913', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_04.asm', '2916', 'xor dx, dx'),
    ('seg_0AB9_04.asm', '2918', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '291A', 'mov bx, dx'),
    ('seg_0AB9_04.asm', '291C', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_04.asm', '291F', 'cdq'),
    ('seg_0AB9_04.asm', '2920', 'call far 26C9:0A2A'),
    ('seg_0AB9_04.asm', '2925', 'add byte ptr [0xd0a6], al'),
    ('seg_0AB9_04.asm', '2929', 'push 0xa'),
    ('seg_0AB9_04.asm', '292B', 'push 1'),
    ('seg_0AB9_04.asm', '292D', 'call far 1998:0134'),
    ('seg_0AB9_04.asm', '2932', 'push bp'),
    ('seg_0AB9_04.asm', '2933', 'call 0x2505'),
    ('seg_0AB9_04.asm', '2936', 'leave'),
    ('seg_0AB9_04.asm', '2937', 'retf 8'),
    ('seg_0AB9_05.asm', '2BC6', 'enter 2, 0'),
    ('seg_0AB9_05.asm', '2BCA', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_05.asm', '2BCD', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2BD0', 'push 0'),
    ('seg_0AB9_05.asm', '2BD2', 'push 0x1e'),
    ('seg_0AB9_05.asm', '2BD4', 'push 4'),
    ('seg_0AB9_05.asm', '2BD6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2BD9', 'push es'),
    ('seg_0AB9_05.asm', '2BDA', 'push di'),
    ('seg_0AB9_05.asm', '2BDB', 'push cs'),
    ('seg_0AB9_05.asm', '2BDC', 'call 0x1ae2'),
    ('seg_0AB9_05.asm', '2BDF', 'shr ax, 2'),
    ('seg_0AB9_05.asm', '2BE2', 'push ax'),
    ('seg_0AB9_05.asm', '2BE3', 'call far 232A:076D'),
    ('seg_0AB9_05.asm', '2BE8', 'cdq'),
    ('seg_0AB9_05.asm', '2BE9', 'push dx'),
    ('seg_0AB9_05.asm', '2BEA', 'push ax'),
    ('seg_0AB9_05.asm', '2BEB', 'call far 24BC:04C0'),
    ('seg_0AB9_05.asm', '2BF0', 'push dx'),
    ('seg_0AB9_05.asm', '2BF1', 'push ax'),
    ('seg_0AB9_05.asm', '2BF2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2BF5', 'push es'),
    ('seg_0AB9_05.asm', '2BF6', 'push di'),
    ('seg_0AB9_05.asm', '2BF7', 'push cs'),
    ('seg_0AB9_05.asm', '2BF8', 'call 0x1ecc'),
    ('seg_0AB9_05.asm', '2BFB', 'cwde'),
    ('seg_0AB9_05.asm', '2BFC', 'cdq'),
    ('seg_0AB9_05.asm', '2BFD', 'pop cx'),
    ('seg_0AB9_05.asm', '2BFE', 'pop bx'),
    ('seg_0AB9_05.asm', '2BFF', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2C04', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '2C07', 'mov byte ptr [0xd0a0], 0xff'),
    ('seg_0AB9_05.asm', '2C0C', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2C0F', 'push 0xa'),
    ('seg_0AB9_05.asm', '2C11', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2C14', 'push es'),
    ('seg_0AB9_05.asm', '2C15', 'push di'),
    ('seg_0AB9_05.asm', '2C16', 'push cs'),
    ('seg_0AB9_05.asm', '2C17', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2C1A', 'mov byte ptr [0xcf54], 1'),
    ('seg_0AB9_05.asm', '2C1F', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2C24', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2C26', 'jne 0x2c29'),
    ('seg_0AB9_05.asm', '2C28', 'inc ax'),
    ('seg_0AB9_05.asm', '2C29', 'cwde'),
    ('seg_0AB9_05.asm', '2C2A', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2C2C', 'mov al, byte ptr [di + 0xa26]'),
    ('seg_0AB9_05.asm', '2C30', 'push ax'),
    ('seg_0AB9_05.asm', '2C31', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2C34', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2C39', 'leave'),
    ('seg_0AB9_05.asm', '2C3A', 'retf 4'),
    ('seg_0AB9_05.asm', '2C3D', 'push bp'),
    ('seg_0AB9_05.asm', '2C3E', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2C40', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '2C43', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_05.asm', '2C46', 'imul di, word ptr [bp + 0xa], 0x19'),
    ('seg_0AB9_05.asm', '2C4A', 'push word ptr [di - 0x3311]'),
    ('seg_0AB9_05.asm', '2C4E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2C51', 'push es'),
    ('seg_0AB9_05.asm', '2C52', 'push di'),
    ('seg_0AB9_05.asm', '2C53', 'push cs'),
    ('seg_0AB9_05.asm', '2C54', 'call 0x1f33'),
    ('seg_0AB9_05.asm', '2C57', 'cwde'),
    ('seg_0AB9_05.asm', '2C58', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2C5A', 'mov al, byte ptr [di + 0xa28]'),
    ('seg_0AB9_05.asm', '2C5E', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2C60', 'push ax'),
    ('seg_0AB9_05.asm', '2C61', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2C64', 'push es'),
    ('seg_0AB9_05.asm', '2C65', 'push di'),
    ('seg_0AB9_05.asm', '2C66', 'push cs'),
    ('seg_0AB9_05.asm', '2C67', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2C6A', 'push 3'),
    ('seg_0AB9_05.asm', '2C6C', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2C6F', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2C74', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_05.asm', '2C77', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2C7A', 'push es'),
    ('seg_0AB9_05.asm', '2C7B', 'push di'),
    ('seg_0AB9_05.asm', '2C7C', 'push cs'),
    ('seg_0AB9_05.asm', '2C7D', 'call 0x3b21'),
    ('seg_0AB9_05.asm', '2C80', 'leave'),
    ('seg_0AB9_05.asm', '2C81', 'retf 6'),
    ('seg_0AB9_05.asm', '2C84', 'push bp'),
    ('seg_0AB9_05.asm', '2C85', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2C87', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_05.asm', '2C8C', 'jbe 0x2c93'),
    ('seg_0AB9_05.asm', '2C8E', 'call 0x6dc0'),
    ('seg_0AB9_05.asm', '2C91', 'jmp 0x2cb0'),
    ('seg_0AB9_05.asm', '2C93', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2C98', 'or al, al'),
    ('seg_0AB9_05.asm', '2C9A', 'je 0x2ca7'),
    ('seg_0AB9_05.asm', '2C9C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2C9F', 'push es'),
    ('seg_0AB9_05.asm', '2CA0', 'push di'),
    ('seg_0AB9_05.asm', '2CA1', 'push cs'),
    ('seg_0AB9_05.asm', '2CA2', 'call 0x2bc6'),
    ('seg_0AB9_05.asm', '2CA5', 'jmp 0x2cb0'),
    ('seg_0AB9_05.asm', '2CA7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2CAA', 'push es'),
    ('seg_0AB9_05.asm', '2CAB', 'push di'),
    ('seg_0AB9_05.asm', '2CAC', 'push cs'),
    ('seg_0AB9_05.asm', '2CAD', 'call 0x24eb'),
    ('seg_0AB9_05.asm', '2CB0', 'leave'),
    ('seg_0AB9_05.asm', '2CB1', 'retf 4'),
    ('seg_0AB9_05.asm', '2E53', 'enter 2, 0'),
    ('seg_0AB9_05.asm', '2E57', 'xor ax, ax'),
    ('seg_0AB9_05.asm', '2E59', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2E5C', 'lea di, [bp - 2]'),
    ('seg_0AB9_05.asm', '2E5F', 'push ss'),
    ('seg_0AB9_05.asm', '2E60', 'push di'),
    ('seg_0AB9_05.asm', '2E61', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2E64', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2E68', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2E6A', 'push ax'),
    ('seg_0AB9_05.asm', '2E6B', 'call 0x2db4'),
    ('seg_0AB9_05.asm', '2E6E', 'cmp word ptr [bp - 2], 0'),
    ('seg_0AB9_05.asm', '2E72', 'jne 0x2e76'),
    ('seg_0AB9_05.asm', '2E74', 'jmp 0x2ed0'),
    ('seg_0AB9_05.asm', '2E76', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2E79', 'cmp byte ptr es:[di], 0'),
    ('seg_0AB9_05.asm', '2E7D', 'jge 0x2e85'),
    ('seg_0AB9_05.asm', '2E7F', 'add byte ptr [bp - 2], 5'),
    ('seg_0AB9_05.asm', '2E83', 'jmp 0x2e89'),
    ('seg_0AB9_05.asm', '2E85', 'sub byte ptr [bp - 2], 5'),
    ('seg_0AB9_05.asm', '2E89', 'mov byte ptr [0xd0a0], 0xff'),
    ('seg_0AB9_05.asm', '2E8E', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2E91', 'push 5'),
    ('seg_0AB9_05.asm', '2E93', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2E96', 'push es'),
    ('seg_0AB9_05.asm', '2E97', 'push di'),
    ('seg_0AB9_05.asm', '2E98', 'push cs'),
    ('seg_0AB9_05.asm', '2E99', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2E9C', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2EA1', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2EA3', 'jne 0x2ea6'),
    ('seg_0AB9_05.asm', '2EA5', 'inc ax'),
    ('seg_0AB9_05.asm', '2EA6', 'cwde'),
    ('seg_0AB9_05.asm', '2EA7', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2EA9', 'mov al, byte ptr [di + 0xa30]'),
    ('seg_0AB9_05.asm', '2EAD', 'push ax'),
    ('seg_0AB9_05.asm', '2EAE', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2EB1', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2EB6', 'push 8'),
    ('seg_0AB9_05.asm', '2EB8', 'call far 24BC:0D1C'),
    ('seg_0AB9_05.asm', '2EBD', 'or al, al'),
    ('seg_0AB9_05.asm', '2EBF', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2EC1', 'jne 0x2ec4'),
    ('seg_0AB9_05.asm', '2EC3', 'inc ax'),
    ('seg_0AB9_05.asm', '2EC4', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_05.asm', '2EC7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2ECA', 'push es'),
    ('seg_0AB9_05.asm', '2ECB', 'push di'),
    ('seg_0AB9_05.asm', '2ECC', 'push cs'),
    ('seg_0AB9_05.asm', '2ECD', 'call 0x3b21'),
    ('seg_0AB9_05.asm', '2ED0', 'leave'),
    ('seg_0AB9_05.asm', '2ED1', 'retf 4'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0A15, 0x0A21), (0x0A26, 0x0A28), (0x0A28, 0x0A2A), (0x0A30, 0x0A32)]      # DIRECTION, RATING_ARG, KICK_FLAG, BEHIND_MODE, SEARCH_ID
TABLES_SHA = 'caf75dfadd7a9595fce0a1e6f04f80b36f88c023ea81c1bd7158816b051c0295'
FUZZ = [(1, 400), (2, 400), (3, 400), (4, 400)]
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
        problems.append('the tables at DS:A338, 0A15, 0A26, 0A28 and 0A30 changed')
    if list(raw) != list(model.DIRECTION) + list(model.RATING_ARG) + list(model.KICK_FLAG) + list(model.BEHIND_MODE) + list(model.SEARCH_ID):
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


def world(actor_index=3, turn=0, turn_word=0, x=0, y=0, cpu=0, **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads, the point `DS:CF46`/`CF47`, the CPU byte `A52A`; other bytes by their hex offset (`D0A1=1`)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    ds[0xCF46], ds[0xCF47] = x & 0xFF, y & 0xFF
    ds[0xA52A] = cpu
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    """A record of 32 bytes (`b0`, `b1`, `b7`, `w0e` ...)."""
    return bytes(put(bytearray(32), 0, **fields))


def role_rows(**roles):
    """The 8-byte rows with the role (byte +6) of each given row."""
    rows = bytearray(ORACLE.ROWS_SIZE)
    for k, v in roles.items():
        rows[8 * int(k[1:]) + 6] = v
    return bytes(rows)


def random_case(rng):
    name = rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x1C, 0x22, 0x23, 0x24, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD400):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xA52A] = rng.choice([0, 1, 2, 3])
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46], ds[0xCF47] = rng.choice([0, 1, 5, 0x10, 0xF0, 0xFB, rng.randrange(256)]), rng.choice([0, 1, 5, 0x10, 0xF0, 0xFB, rng.randrange(256)])
    ds[0xD072:0xD074] = rng.choice([0, 1, 0xFE, 0xFF, rng.randrange(0x200)]).to_bytes(2, 'little')
    ds[0xD0B8] = rng.choice([0, 1])
    ds[0xD0A1] = rng.choice([0, 0, 0, 5])
    ds[0xD0A0] = rng.choice([0, 0, 3, 22, 255])
    ds[0xD0B6] = rng.choice([0, 0, 1])
    ds[0xD0BB] = rng.choice([0, 0, 5, 9])
    ds[0xD09E] = rng.choice([0, 0, 3, 13, 255])
    for side in range(2):
        ds[0xD12A + 2 * side:0xD12C + 2 * side] = rng.choice([0, 1, 6, 0x7FFF, 0x8000, rng.randrange(65536)]).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]), w0e=rng.randrange(16))
        if rng.random() < 0.6:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 1, 0xFF, 0x30, 0x80, 0x10, 0x05]), b0=rng.choice([0, 1, 5, 0xFB, 0x11]))
        if rng.random() < 0.5:
            put(ds, ACT + 25 * i, b11=0, b13=rng.choice([0, 0xD, 9]))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 1, 2, 3, 4, 5, 0xB, 0xC, 0xD, rng.randrange(14)])
    point = (rng.choice([0, 1, 5, 0x10, 0x30, 0xF0, 0xFB, 0xE0, rng.randrange(256)]) << 8) | rng.choice([0, 1, 2, 5, 0x10, 0x30, 0xF0, 0xFB, 0xE0, rng.randrange(256)])
    args = {'2625': [point, rng.randrange(0, 12)], '2C3D': [rng.randrange(0, 25)]}.get(name, [])
    flags = lambda: rng.choice([0, 1, 0x100, 0x101])
    script = {'1A4C': [flags() for _ in range(4)], '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(16)], '0D3F': [flags() for _ in range(12)],
              '0D1C': [flags() for _ in range(3)], '293A': [rng.choice([0, 0x1234, 0xFFFF])],
              '1AE2': [rng.choice([0, 1, 2, 3, 5, 0x10, 0x30, 0x31, 0xFF, 0x400, 0xFFFF, rng.randrange(65536)]) for _ in range(8)],
              '0D01': [rng.choice([0, 1, 2, 3, 5, 6, 0x1E, 0x1F, 0x8000, 0xFFFF, rng.randrange(65536)]) if rng.random() < 0.5 else rng.randrange(8) for _ in range(14)]}
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), bytes(rows), script


HELPERS = []


def machine(name, args, rec_, ds, rows, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(18), ds, rows, b'', b'', script)


def compare(name, args, rec_, ds, rows, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, script)
    try:
        _, calls, r2, _, d2 = model.rule(name, args, rec_, ds, rows, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['rec'] != r2 or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine calls {want["calls"]}, the rule {calls}; record {want["rec"] == r2} data segment differs at {changed} stack {want["balanced"]}')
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


NAMED = []          # (claim, routine, args, record, data segment, rows, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, role_rows() if rows is None else rows, script or {}))


def lined(ds, side0=0x05, side1=0x05):
    ds[0xCF2F], ds[0xCF36] = side0, side1
    return ds


def point_of(dx, dy, x=0, y=0):
    """The word whose bytes are the signed `dx`, `dy` from the point (x, y) of `DS:CF46`."""
    return (((y + dy) & 0xFF) << 8) | ((x + dx) & 0xFF)


QUIET = {'1AE2': [30, 30, 30], '0D01': [3, 3, 3], '0D3F': [0, 0, 0]}
named('2625: a point further along x than y: the x step, the length |dx| + |dy| when dy is at least half of dx', '2625', [point_of(8, 5), 9], rec(b7=2), world(3), script=QUIET)
named('2625: dy below half of dx: the length is |dx| only', '2625', [point_of(8, 3), 9], rec(b7=2), world(3), script=QUIET)
named('2625: further along y than x: the y step, the x step added when dx is at least half of dy, and the y step doubled', '2625', [point_of(5, 8), 9], rec(b7=2), world(3), script=QUIET)
named('2625: the point is the actor\'s own (dx = dy = 0): the y step 1, the length 0 raised to 2', '2625', [point_of(0, 0), 9], rec(b7=2), world(3), script=QUIET)
named('2625: mode 6 beyond 20 becomes 7', '2625', [point_of(30, 0), 6], rec(b7=2), world(3), script=QUIET)
named('2625: mode 6 near, a keeper in the box of 20F5, becomes 8', '2625', [point_of(0, 0xE0), 6], rec(b7=1), world(3, y=0), script=QUIET)
named('2625: the modes 1 ... 4 take the length from the rating thirds when that is more', '2625', [point_of(2, 1), 2], rec(b7=2), world(3), script={'1AE2': [300], '0D01': [3]})
named('2625: the modes 1 ... 4 keep length + 5 when that is more', '2625', [point_of(20, 1), 2], rec(b7=2), world(3), script={'1AE2': [3], '0D01': [3]})
named('2625: mode 5 grows the length by a draw of half of it', '2625', [point_of(10, 0), 5], rec(b7=2), world(3, D0A0=0), script={'1AE2': [0], '0D01': [3], '0D1C': [0]})
named('2625: mode 9, a draw of one shrinks the length by a draw of half of it', '2625', [point_of(10, 0), 9], rec(b7=2), world(3, D0A0=0), script={'1AE2': [0], '0D01': [0, 3, 3, 3], '0D3F': [1]})
named('2625: mode 9, no draw: the x step is chosen by a draw when it is 0', '2625', [point_of(0, 10), 9], rec(b7=2), world(3, D0A0=0), script={'0D01': [0, 3, 3, 3], '0D3F': [0, 1]})
named('2625: mode 9, a step already in x and |y step| 1: the y step is cleared', '2625', [point_of(10, 4), 9], rec(b7=2), world(3, D0A0=0), script={'0D01': [0, 3, 3, 3], '0D3F': [0, 1]})
named('2625: a keeper does not vary the step', '2625', [point_of(10, 4), 9], rec(b7=1), world(3, D0A0=0), script=QUIET)
named('2BC6: the long kick: the point is moved along by the direction times a draw of at least 30, then 2625 with the mode 10', '2BC6', [], rec(b7=2), world(3, x=1, y=2), script={'1AE2': [40], '0D01': [5, 3, 3, 3], '0D3F': [0]})
named('2BC6: a draw above 30 moves it more', '2BC6', [], rec(b7=2), world(3, x=1, y=2), script={'1AE2': [40], '0D01': [50, 3, 3, 3], '0D3F': [0]})
named('2C3D: the set-up toward a slot with the mode 6 (not behind)', '2C3D', [5], rec(b7=2), actor(world(3), 5, b0=4, b1=9), script=QUIET)
named('2C3D: the mode 8 when the record is behind', '2C3D', [5], rec(b7=2, b1=0xF0), actor(world(3), 5, b0=4, b1=9), script=QUIET)
named('2C84: a chosen mate (D0A1) goes to 6DC0', '2C84', [], rec(b7=2), world(3, D0A1=4), script={})
named('2C84: no mate and a draw of one: the long kick 2BC6', '2C84', [], rec(b7=2), world(3, D0A1=0), script={'0D3F': [1, 0], '1AE2': [30], '0D01': [3, 3]})
named('2C84: no mate and no draw: 24EB', '2C84', [], rec(b7=2), actor(world(3, D0A1=0), 5, b7=5), script={'0D3F': [0, 0, 0, 0], '1AE2': [30], '0D01': [3, 3]})
named('2E53: nobody to pass to: nothing', '2E53', [], rec(b7=2), world(3), script={'4F89': [1] * 12})
named('2E53: a team-mate in the box of 2129: the set-up toward him with the mode 5', '2E53', [], rec(b7=2, b0=0x05), actor(world(3), 3, b0=1, b1=0x19, b7=3), rows=role_rows(r0=5), script={'4F89': [0] * 12, '0D1C': [1], '1AE2': [30], '0D01': [3, 3]})
named('2E53: a rec of negative byte +0 moves the point by +5 instead of -5', '2E53', [], rec(b7=2, b0=0xFB), actor(world(3), 3, b0=1, b1=0x19, b7=3), rows=role_rows(r0=5), script={'4F89': [0] * 12, '0D1C': [0], '1AE2': [30], '0D01': [3, 3]})


def scenario_case(rng, name):
    """A structured call: the point and the mode the set-up reads, the draws and scripts its branches ask."""
    index = rng.choice([2, 5, 14, 1, 12, 20])
    ds = world(rng.choice([2, 3, 11, 13, 14]), x=rng.choice([0, 3, 0xFD, 0x20]), y=rng.choice([0, 2, 0xFE, 0x10]), cpu=rng.choice([0, 1, 2, 3]), turn_word=rng.choice([0, 0, 9]))
    for i in range(1, 23):
        actor(ds, i, b7=i if rng.random() < 0.9 else 0, b0=rng.choice([0, 1, 2, 5, 0xFE, 0xFB, 0x10]), b1=rng.choice([0, 1, 2, 3, 6, 9, 0x19, 0x20, 0x22, 0x23, 0xFE, 0xFB, 0xF7, 0xE7, 0xDE]),
              b11=rng.choice([0, 0, 0, 1]), b13=rng.choice([0, 0, 0xD, 9]), w0e=rng.randrange(8))
    ds[0xD0B8], ds[0xD0A1], ds[0xD0A0], ds[0xD0B6], ds[0xD0BB], ds[0xD09E] = (rng.choice([1, 1, 0]), rng.choice([0, 0, 0, 3]), rng.choice([0, 0, 255, 4]), rng.choice([0, 0, 1]),
                                                                             rng.choice([0, 0, 5, 1, 4]), rng.choice([0, 0, 255, 4]))
    lined(ds, rng.choice([0, 5, 0x22]), rng.choice([0, 5, 0x22]))
    ds[0xD12A:0xD12C] = rng.choice([0, 1, 7, 100]).to_bytes(2, 'little')
    ds[0xD12C:0xD12E] = rng.choice([0, 1, 7, 100]).to_bytes(2, 'little')
    record = rec(b7=index, b0=rng.choice([0, 1, 5, 0xFB, 0x80]), b1=rng.choice([0, 1, 5, 0xFB, 0xF0, 0x20]), w0e=rng.randrange(8))
    rows = role_rows(**{f'r{k}': rng.choice([0, 2, 5, 12]) for k in range(8)})
    edge = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 20, 21, 22, 0xFF, 0xFE, 0xFD, 0xFC, 0xFB, 0xF6, 0xEA, 0xE9]
    point = ((rng.choice(edge) & 0xFF) << 8) | (rng.choice(edge) & 0xFF)
    args = {'2625': [point, rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 5, 6, 9])], '2C3D': [rng.randrange(0, 24)]}.get(name, [])
    script = {'1A4C': [rng.choice([0, 1])], '4F89': [rng.choice([0, 0, 0, 1]) for _ in range(20)], '0D3F': [rng.choice([0, 1]) for _ in range(12)], '0D1C': [rng.choice([0, 1])],
              '293A': [rng.choice([0, 0x55])], '1AE2': [rng.choice([0, 1, 3, 9, 30, 31, 90, 0x1000]) for _ in range(8)], '0D01': [rng.choice([0, 1, 2, 3, 5, 0x20, 0x8000]) for _ in range(14)]}
    return name, args, record, ds, rows, script


def boundary_cases():
    """Structured calls of each routine, and the geometry of the set-up each side of its thresholds."""
    cases = []
    rng = random.Random(99)
    for name in ('2625', '2BC6', '2C3D', '2C84', '2E53'):
        cases += [scenario_case(rng, name) for _ in range(1200)]
    ds0 = world(3)
    for dx in (-9, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 9):                                       # the geometry: |dx| against |dy|, and each against half of the other
        for dy in (-9, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 9):
            for mode in (9, 6, 1, 8):
                for cpu in (0, 2):
                    cases.append(('2625', [point_of(dx, dy), mode], rec(b7=2), put(world(3, cpu=cpu, D0A0=0), 0xD0B6, b0=0), role_rows(), {'1AE2': [30, 30, 30], '0D01': [3, 3, 3], '0D3F': [0, 1, 0]}))
    for length in (0x12, 0x13, 0x14, 0x15, 0x16):                                                  # mode 6: the length 20 and the keeper
        for b7 in (2, 1, 12):
            for dy in (0xE0, 0xE7, 0xE6, 0x1D, 0):
                cases.append(('2625', [point_of(length, dy), 6], rec(b7=b7), world(3, turn_word=0), role_rows(), {'0D01': [3] * 4, '1AE2': [30, 30]}))
    for b7 in (1, 12, 2):                                                                           # mode 6, a keeper in the box of 20F5: the along and the across each side of 25 and 5
        for y in (0xE0, 0xE7, 0xE8, 0x19, 0x18, 0x1A, 0xE6):
            for x in (0, 5, 6, 0xFB, 0xFA):
                for turn_word in (0, 9):
                    cases.append(('2625', [(y << 8) | x, 6], rec(b7=b7), world(3, x=x, y=y, turn_word=turn_word), role_rows(), {'0D01': [3] * 4, '1AE2': [30, 30]}))
    for mode in (1, 2, 3, 4, 5, 9):                                                                # the rating against the length: thirds, each side
        for rating in (0, 2, 3, 29, 30, 31, 32, 0xFFFF):
            for dx in (1, 20, 28):
                cases.append(('2625', [point_of(dx, 0), mode], rec(b7=2), world(3, D0A0=0), role_rows(), {'1AE2': [rating], '0D01': [3] * 4}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, script in NAMED:
        want = machine(routine, args, record, ds, rows, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'calls': want['calls'], 'record_changed': changed(record.ljust(32, b'\0'), want['rec']),
                    'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T271', 'supersedes': 'setup-r0001.json (its named calls set the data segment through keys that dropped their first hex digit; T280)', 'what': 'the calls to the stubs and the bytes written by the routines 0AB9:2625, 2BC6, 2C3D, 2C84 and 2E53 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T271 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
