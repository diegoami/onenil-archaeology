#!/usr/bin/env python3
"""T269: five nested decision routines of the match engine (`0AB9:325F`, `340D`, `350C`, `3663`, `3846`): the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the
routines' machine code.

    python3 runs/T269/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the five), the tables, the rule against the machine code on the
                                             named calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the value, the calls to the stubs, the records, the data segment)
    python3 runs/T269/check.py --record      write nested-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't269_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'nested-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '340D'): ('seg_0AB9_06.asm', 'c5a68804e5b6b8ccb1276a5e06e2c6c03b5e927b2d3cbcf0222b370476f077ad', 126),
    ('0AB9', '350C'): ('seg_0AB9_06.asm', 'b1e9f84ff1dbe065732a0b49c7be402e0b7d9ac75a76d4d8c9b8f9867a13b33e', 110),
    ('0AB9', '3663'): ('seg_0AB9_06.asm', '4ea60ea08aed9b706264b58e2df43461976d91007fec391d5d887f96ddd0fb3f', 192),
    ('0AB9', '3846'): ('seg_0AB9_06.asm', '618e523823b769d989de6035067c12e9122cd40752d28d66a2c1be5e31b4f32c', 141),
    ('0AB9', '325F'): ('seg_0AB9_05.asm', '769b738b43a9922bd8800c6b8bcbad112f1d5d377a400df02d8a6341d07c0ba8', 57),
    ('0AB9', '1E9F'): ('seg_0AB9_03.asm', '2b7be0e32a1ca9fe4831edcf13cfe57be63851c60d019abdb117a1d847a78157', 18),
    ('0AB9', '1E4E'): ('seg_0AB9_03.asm', '7d20ee29c52ba2366f7ea542669077a45ddd99465efdb84fb063b71315d41a94', 19),
    ('0AB9', '1E71'): ('seg_0AB9_03.asm', '069125f78970616a47fc16dd817b8c3f29216eb3677f45f0cb56153cf7ef8394', 17),
    ('0AB9', '1FD3'): ('seg_0AB9_04.asm', 'd25fb624b486bca3067bb428b56604cc57ad3771b9810687236b481a28ed0126', 49),
    ('0AB9', '2029'): ('seg_0AB9_04.asm', '5b56c5bc17d52a1ec3dca1e9b19f67fcbbf79c544c5e4d388ec0e37e2de4ef24', 49),
    ('0AB9', '207F'): ('seg_0AB9_04.asm', 'a9b6acceb665da0d0c105c27f9d7c6d87a8742d70955f1c1fa4e3c846ff8c0f5', 38),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '3098'): ('seg_0AB9_05.asm', '3ab85fab2fc92429698120e83ad81e553db974cc9b0a82830be0104bbab9fcb4', 55),
    ('0AB9', '32DA'): ('seg_0AB9_06.asm', '4fc8450089038e1ed74096da961ef1fdce6711dac43c3668f8f7a6bb3dd8580a', 75),
    ('0AB9', '3399'): ('seg_0AB9_06.asm', 'f4c236021404d9bf589c332c40973252f45f8cec5c8b8bec018cf4c0dc266111', 54),
    ('0AB9', '19A0'): ('seg_0AB9_03.asm', 'e07a432638521ffcdcbdd9ba0dbfe854157f5d881bccb148485cf2bd7eea6576', 16),
    ('0AB9', '1F5E'): ('seg_0AB9_03.asm', 'fea060affc951bf8fb8c3d4621b4d77617e7aafe3217cda8e8772267d8687890', 29),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines and of 325F
    ('seg_0AB9_06.asm', '340D', 'enter 2, 0'),
    ('seg_0AB9_06.asm', '3411', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_06.asm', '3415', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3418', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '341C', 'push es'),
    ('seg_0AB9_06.asm', '341D', 'push di'),
    ('seg_0AB9_06.asm', '341E', 'push cs'),
    ('seg_0AB9_06.asm', '341F', 'call 0x325f'),
    ('seg_0AB9_06.asm', '3422', 'push ax'),
    ('seg_0AB9_06.asm', '3423', 'push 7'),
    ('seg_0AB9_06.asm', '3425', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3428', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '342C', 'push es'),
    ('seg_0AB9_06.asm', '342D', 'push di'),
    ('seg_0AB9_06.asm', '342E', 'push cs'),
    ('seg_0AB9_06.asm', '342F', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3432', 'cwde'),
    ('seg_0AB9_06.asm', '3433', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3435', 'shl di, 2'),
    ('seg_0AB9_06.asm', '3438', 'pop ax'),
    ('seg_0AB9_06.asm', '3439', 'add di, ax'),
    ('seg_0AB9_06.asm', '343B', 'mov al, byte ptr [di + 0xa77]'),
    ('seg_0AB9_06.asm', '343F', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3441', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3443', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3446', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '344A', 'mov al, byte ptr es:[di + 0xd]'),
    ('seg_0AB9_06.asm', '344E', 'cwde'),
    ('seg_0AB9_06.asm', '344F', 'cmp ax, dx'),
    ('seg_0AB9_06.asm', '3451', 'jl 0x3456'),
    ('seg_0AB9_06.asm', '3453', 'jmp 0x3505'),
    ('seg_0AB9_06.asm', '3456', 'push es'),
    ('seg_0AB9_06.asm', '3457', 'push di'),
    ('seg_0AB9_06.asm', '3458', 'push cs'),
    ('seg_0AB9_06.asm', '3459', 'call 0x325f'),
    ('seg_0AB9_06.asm', '345C', 'cmp ax, 1'),
    ('seg_0AB9_06.asm', '345F', 'jne 0x349b'),
    ('seg_0AB9_06.asm', '3461', 'push 0'),
    ('seg_0AB9_06.asm', '3463', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3466', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '346A', 'push es'),
    ('seg_0AB9_06.asm', '346B', 'push di'),
    ('seg_0AB9_06.asm', '346C', 'push cs'),
    ('seg_0AB9_06.asm', '346D', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '3470', 'or al, al'),
    ('seg_0AB9_06.asm', '3472', 'jne 0x3494'),
    ('seg_0AB9_06.asm', '3474', 'push 1'),
    ('seg_0AB9_06.asm', '3476', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3479', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '347D', 'push es'),
    ('seg_0AB9_06.asm', '347E', 'push di'),
    ('seg_0AB9_06.asm', '347F', 'push cs'),
    ('seg_0AB9_06.asm', '3480', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3483', 'or al, al'),
    ('seg_0AB9_06.asm', '3485', 'jne 0x3494'),
    ('seg_0AB9_06.asm', '3487', 'call far 24BC:0D3F'),
    ('seg_0AB9_06.asm', '348C', 'or al, al'),
    ('seg_0AB9_06.asm', '348E', 'jne 0x3494'),
    ('seg_0AB9_06.asm', '3490', 'mov al, 0'),
    ('seg_0AB9_06.asm', '3492', 'jmp 0x3496'),
    ('seg_0AB9_06.asm', '3494', 'mov al, 1'),
    ('seg_0AB9_06.asm', '3496', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '3499', 'jmp 0x3505'),
    ('seg_0AB9_06.asm', '349B', 'cmp ax, 2'),
    ('seg_0AB9_06.asm', '349E', 'jne 0x34d1'),
    ('seg_0AB9_06.asm', '34A0', 'push 0'),
    ('seg_0AB9_06.asm', '34A2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '34A5', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '34A9', 'push es'),
    ('seg_0AB9_06.asm', '34AA', 'push di'),
    ('seg_0AB9_06.asm', '34AB', 'push cs'),
    ('seg_0AB9_06.asm', '34AC', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '34AF', 'or al, al'),
    ('seg_0AB9_06.asm', '34B1', 'jne 0x34ca'),
    ('seg_0AB9_06.asm', '34B3', 'push 1'),
    ('seg_0AB9_06.asm', '34B5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '34B8', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '34BC', 'push es'),
    ('seg_0AB9_06.asm', '34BD', 'push di'),
    ('seg_0AB9_06.asm', '34BE', 'push cs'),
    ('seg_0AB9_06.asm', '34BF', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '34C2', 'or al, al'),
    ('seg_0AB9_06.asm', '34C4', 'jne 0x34ca'),
    ('seg_0AB9_06.asm', '34C6', 'mov al, 0'),
    ('seg_0AB9_06.asm', '34C8', 'jmp 0x34cc'),
    ('seg_0AB9_06.asm', '34CA', 'mov al, 1'),
    ('seg_0AB9_06.asm', '34CC', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '34CF', 'jmp 0x3505'),
    ('seg_0AB9_06.asm', '34D1', 'cmp ax, 3'),
    ('seg_0AB9_06.asm', '34D4', 'jne 0x3505'),
    ('seg_0AB9_06.asm', '34D6', 'push 0x1e'),
    ('seg_0AB9_06.asm', '34D8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '34DB', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '34DF', 'push es'),
    ('seg_0AB9_06.asm', '34E0', 'push di'),
    ('seg_0AB9_06.asm', '34E1', 'push cs'),
    ('seg_0AB9_06.asm', '34E2', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '34E5', 'or al, al'),
    ('seg_0AB9_06.asm', '34E7', 'jne 0x3500'),
    ('seg_0AB9_06.asm', '34E9', 'push 7'),
    ('seg_0AB9_06.asm', '34EB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '34EE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '34F2', 'push es'),
    ('seg_0AB9_06.asm', '34F3', 'push di'),
    ('seg_0AB9_06.asm', '34F4', 'push cs'),
    ('seg_0AB9_06.asm', '34F5', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '34F8', 'or al, al'),
    ('seg_0AB9_06.asm', '34FA', 'jne 0x3500'),
    ('seg_0AB9_06.asm', '34FC', 'mov al, 0'),
    ('seg_0AB9_06.asm', '34FE', 'jmp 0x3502'),
    ('seg_0AB9_06.asm', '3500', 'mov al, 1'),
    ('seg_0AB9_06.asm', '3502', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '3505', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '3508', 'leave'),
    ('seg_0AB9_06.asm', '3509', 'ret 2'),
    ('seg_0AB9_06.asm', '350C', 'enter 2, 0'),
    ('seg_0AB9_06.asm', '3510', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_06.asm', '3514', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3517', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '351B', 'push es'),
    ('seg_0AB9_06.asm', '351C', 'push di'),
    ('seg_0AB9_06.asm', '351D', 'push cs'),
    ('seg_0AB9_06.asm', '351E', 'call 0x325f'),
    ('seg_0AB9_06.asm', '3521', 'push ax'),
    ('seg_0AB9_06.asm', '3522', 'push 6'),
    ('seg_0AB9_06.asm', '3524', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3527', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '352B', 'push es'),
    ('seg_0AB9_06.asm', '352C', 'push di'),
    ('seg_0AB9_06.asm', '352D', 'push cs'),
    ('seg_0AB9_06.asm', '352E', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3531', 'cwde'),
    ('seg_0AB9_06.asm', '3532', 'shl ax, 2'),
    ('seg_0AB9_06.asm', '3535', 'push ax'),
    ('seg_0AB9_06.asm', '3536', 'push 5'),
    ('seg_0AB9_06.asm', '3538', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '353B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '353F', 'push es'),
    ('seg_0AB9_06.asm', '3540', 'push di'),
    ('seg_0AB9_06.asm', '3541', 'push cs'),
    ('seg_0AB9_06.asm', '3542', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3545', 'cwde'),
    ('seg_0AB9_06.asm', '3546', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3548', 'shl di, 3'),
    ('seg_0AB9_06.asm', '354B', 'pop ax'),
    ('seg_0AB9_06.asm', '354C', 'add di, ax'),
    ('seg_0AB9_06.asm', '354E', 'pop ax'),
    ('seg_0AB9_06.asm', '354F', 'add di, ax'),
    ('seg_0AB9_06.asm', '3551', 'mov al, byte ptr [di + 0xa67]'),
    ('seg_0AB9_06.asm', '3555', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3557', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3559', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '355C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3560', 'mov al, byte ptr es:[di + 0xd]'),
    ('seg_0AB9_06.asm', '3564', 'cwde'),
    ('seg_0AB9_06.asm', '3565', 'cmp ax, dx'),
    ('seg_0AB9_06.asm', '3567', 'jg 0x356c'),
    ('seg_0AB9_06.asm', '3569', 'jmp 0x35f1'),
    ('seg_0AB9_06.asm', '356C', 'push es'),
    ('seg_0AB9_06.asm', '356D', 'push di'),
    ('seg_0AB9_06.asm', '356E', 'push cs'),
    ('seg_0AB9_06.asm', '356F', 'call 0x325f'),
    ('seg_0AB9_06.asm', '3572', 'cmp ax, 1'),
    ('seg_0AB9_06.asm', '3575', 'jne 0x358b'),
    ('seg_0AB9_06.asm', '3577', 'push 0xf'),
    ('seg_0AB9_06.asm', '3579', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '357C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3580', 'push es'),
    ('seg_0AB9_06.asm', '3581', 'push di'),
    ('seg_0AB9_06.asm', '3582', 'push cs'),
    ('seg_0AB9_06.asm', '3583', 'call 0x2029'),
    ('seg_0AB9_06.asm', '3586', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '3589', 'jmp 0x35f1'),
    ('seg_0AB9_06.asm', '358B', 'cmp ax, 2'),
    ('seg_0AB9_06.asm', '358E', 'jne 0x35a4'),
    ('seg_0AB9_06.asm', '3590', 'push 0'),
    ('seg_0AB9_06.asm', '3592', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3595', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3599', 'push es'),
    ('seg_0AB9_06.asm', '359A', 'push di'),
    ('seg_0AB9_06.asm', '359B', 'push cs'),
    ('seg_0AB9_06.asm', '359C', 'call 0x2029'),
    ('seg_0AB9_06.asm', '359F', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '35A2', 'jmp 0x35f1'),
    ('seg_0AB9_06.asm', '35A4', 'cmp ax, 3'),
    ('seg_0AB9_06.asm', '35A7', 'jne 0x35f1'),
    ('seg_0AB9_06.asm', '35A9', 'push 0xa'),
    ('seg_0AB9_06.asm', '35AB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '35AE', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '35B2', 'push es'),
    ('seg_0AB9_06.asm', '35B3', 'push di'),
    ('seg_0AB9_06.asm', '35B4', 'push cs'),
    ('seg_0AB9_06.asm', '35B5', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '35B8', 'or al, al'),
    ('seg_0AB9_06.asm', '35BA', 'je 0x35ec'),
    ('seg_0AB9_06.asm', '35BC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '35BF', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '35C3', 'push es'),
    ('seg_0AB9_06.asm', '35C4', 'push di'),
    ('seg_0AB9_06.asm', '35C5', 'push cs'),
    ('seg_0AB9_06.asm', '35C6', 'call 0x1e9f'),
    ('seg_0AB9_06.asm', '35C9', 'cmp al, 2'),
    ('seg_0AB9_06.asm', '35CB', 'je 0x35ec'),
    ('seg_0AB9_06.asm', '35CD', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '35D0', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '35D4', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '35D8', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '35DB', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '35DF', 'add di, ax'),
    ('seg_0AB9_06.asm', '35E1', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_06.asm', '35E6', 'je 0x35ec'),
    ('seg_0AB9_06.asm', '35E8', 'mov al, 0'),
    ('seg_0AB9_06.asm', '35EA', 'jmp 0x35ee'),
    ('seg_0AB9_06.asm', '35EC', 'mov al, 1'),
    ('seg_0AB9_06.asm', '35EE', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_06.asm', '35F1', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '35F4', 'leave'),
    ('seg_0AB9_06.asm', '35F5', 'ret 2'),
    ('seg_0AB9_06.asm', '3663', 'enter 0xa, 0'),
    ('seg_0AB9_06.asm', '3667', 'call 0x1cd6'),
    ('seg_0AB9_06.asm', '366A', 'cwde'),
    ('seg_0AB9_06.asm', '366B', 'mov di, ax'),
    ('seg_0AB9_06.asm', '366D', 'shl di, 1'),
    ('seg_0AB9_06.asm', '366F', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_06.asm', '3674', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_06.asm', '3678', 'add di, ax'),
    ('seg_0AB9_06.asm', '367A', 'add di, 0xffc2'),
    ('seg_0AB9_06.asm', '367E', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_06.asm', '3681', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_06.asm', '3684', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_06.asm', '3688', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '368B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '368F', 'cmp word ptr es:[di + 0x14], 0'),
    ('seg_0AB9_06.asm', '3694', 'mov al, 0'),
    ('seg_0AB9_06.asm', '3696', 'jne 0x3699'),
    ('seg_0AB9_06.asm', '3698', 'inc ax'),
    ('seg_0AB9_06.asm', '3699', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '369C', 'mov byte ptr ss:[di - 5], al'),
    ('seg_0AB9_06.asm', '36A0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '36A3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '36A7', 'cmp word ptr es:[di + 0x14], 0'),
    ('seg_0AB9_06.asm', '36AC', 'jne 0x3715'),
    ('seg_0AB9_06.asm', '36AE', 'mov word ptr [bp - 4], 2'),
    ('seg_0AB9_06.asm', '36B3', 'cmp word ptr [bp - 4], 0xc'),
    ('seg_0AB9_06.asm', '36B7', 'jae 0x3715'),
    ('seg_0AB9_06.asm', '36B9', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '36BC', 'shl ax, 1'),
    ('seg_0AB9_06.asm', '36BE', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_06.asm', '36C1', 'add di, ax'),
    ('seg_0AB9_06.asm', '36C3', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_06.asm', '36C7', 'call far 1B55:4F89'),
    ('seg_0AB9_06.asm', '36CC', 'or al, al'),
    ('seg_0AB9_06.asm', '36CE', 'jne 0x3710'),
    ('seg_0AB9_06.asm', '36D0', 'call 0x1cd6'),
    ('seg_0AB9_06.asm', '36D3', 'cwde'),
    ('seg_0AB9_06.asm', '36D4', 'mov di, ax'),
    ('seg_0AB9_06.asm', '36D6', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_06.asm', '36DA', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '36DC', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '36DF', 'imul di, ax, 0x19'),
    ('seg_0AB9_06.asm', '36E2', 'push word ptr [di - 0x3311]'),
    ('seg_0AB9_06.asm', '36E6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '36E9', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '36ED', 'push es'),
    ('seg_0AB9_06.asm', '36EE', 'push di'),
    ('seg_0AB9_06.asm', '36EF', 'push cs'),
    ('seg_0AB9_06.asm', '36F0', 'call 0x3399'),
    ('seg_0AB9_06.asm', '36F3', 'or al, al'),
    ('seg_0AB9_06.asm', '36F5', 'je 0x3710'),
    ('seg_0AB9_06.asm', '36F7', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '36FA', 'shl ax, 1'),
    ('seg_0AB9_06.asm', '36FC', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_06.asm', '36FF', 'add di, ax'),
    ('seg_0AB9_06.asm', '3701', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_06.asm', '3705', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3708', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '370C', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_06.asm', '3710', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '3713', 'jmp 0x36b3'),
    ('seg_0AB9_06.asm', '3715', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3718', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '371C', 'cmp word ptr es:[di + 0x14], 0'),
    ('seg_0AB9_06.asm', '3721', 'jne 0x3726'),
    ('seg_0AB9_06.asm', '3723', 'jmp 0x383f'),
    ('seg_0AB9_06.asm', '3726', 'mov word ptr [bp - 4], 2'),
    ('seg_0AB9_06.asm', '372B', 'cmp word ptr [bp - 4], 0xc'),
    ('seg_0AB9_06.asm', '372F', 'jb 0x3734'),
    ('seg_0AB9_06.asm', '3731', 'jmp 0x3832'),
    ('seg_0AB9_06.asm', '3734', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '3737', 'shl ax, 1'),
    ('seg_0AB9_06.asm', '3739', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_06.asm', '373C', 'add di, ax'),
    ('seg_0AB9_06.asm', '373E', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_06.asm', '3742', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3745', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3749', 'cmp ax, word ptr es:[di + 0x14]'),
    ('seg_0AB9_06.asm', '374D', 'je 0x3752'),
    ('seg_0AB9_06.asm', '374F', 'jmp 0x382c'),
    ('seg_0AB9_06.asm', '3752', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '3755', 'shl ax, 1'),
    ('seg_0AB9_06.asm', '3757', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_06.asm', '375A', 'add di, ax'),
    ('seg_0AB9_06.asm', '375C', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_06.asm', '3760', 'call far 1B55:4F89'),
    ('seg_0AB9_06.asm', '3765', 'or al, al'),
    ('seg_0AB9_06.asm', '3767', 'je 0x376c'),
    ('seg_0AB9_06.asm', '3769', 'jmp 0x382c'),
    ('seg_0AB9_06.asm', '376C', 'call 0x1cd6'),
    ('seg_0AB9_06.asm', '376F', 'cwde'),
    ('seg_0AB9_06.asm', '3770', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3772', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_06.asm', '3776', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3778', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '377B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '377E', 'mov word ptr ss:[di - 4], ax'),
    ('seg_0AB9_06.asm', '3782', 'imul di, word ptr ss:[di - 4], 0x19'),
    ('seg_0AB9_06.asm', '3787', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_06.asm', '378B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '378E', 'mov word ptr ss:[di - 2], ax'),
    ('seg_0AB9_06.asm', '3792', 'imul di, word ptr ss:[di - 4], 0x19'),
    ('seg_0AB9_06.asm', '3797', 'add di, 0xccef'),
    ('seg_0AB9_06.asm', '379B', 'push ds'),
    ('seg_0AB9_06.asm', '379C', 'push di'),
    ('seg_0AB9_06.asm', '379D', 'push cs'),
    ('seg_0AB9_06.asm', '379E', 'call 0x1f33'),
    ('seg_0AB9_06.asm', '37A1', 'or al, al'),
    ('seg_0AB9_06.asm', '37A3', 'je 0x37a8'),
    ('seg_0AB9_06.asm', '37A5', 'jmp 0x383f'),
    ('seg_0AB9_06.asm', '37A8', 'mov word ptr [bp - 6], 1'),
    ('seg_0AB9_06.asm', '37AD', 'push 8'),
    ('seg_0AB9_06.asm', '37AF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '37B2', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '37B6', 'push es'),
    ('seg_0AB9_06.asm', '37B7', 'push di'),
    ('seg_0AB9_06.asm', '37B8', 'push cs'),
    ('seg_0AB9_06.asm', '37B9', 'call 0x1ae2'),
    ('seg_0AB9_06.asm', '37BC', 'push ax'),
    ('seg_0AB9_06.asm', '37BD', 'push 0x10'),
    ('seg_0AB9_06.asm', '37BF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '37C2', 'imul di, word ptr ss:[di - 4], 0x19'),
    ('seg_0AB9_06.asm', '37C7', 'add di, 0xccef'),
    ('seg_0AB9_06.asm', '37CB', 'push ds'),
    ('seg_0AB9_06.asm', '37CC', 'push di'),
    ('seg_0AB9_06.asm', '37CD', 'push cs'),
    ('seg_0AB9_06.asm', '37CE', 'call 0x1ae2'),
    ('seg_0AB9_06.asm', '37D1', 'pop dx'),
    ('seg_0AB9_06.asm', '37D2', 'cmp ax, dx'),
    ('seg_0AB9_06.asm', '37D4', 'jbe 0x3803'),
    ('seg_0AB9_06.asm', '37D6', 'push 8'),
    ('seg_0AB9_06.asm', '37D8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '37DB', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '37DF', 'push es'),
    ('seg_0AB9_06.asm', '37E0', 'push di'),
    ('seg_0AB9_06.asm', '37E1', 'push cs'),
    ('seg_0AB9_06.asm', '37E2', 'call 0x1ae2'),
    ('seg_0AB9_06.asm', '37E5', 'push ax'),
    ('seg_0AB9_06.asm', '37E6', 'push 0x10'),
    ('seg_0AB9_06.asm', '37E8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '37EB', 'imul di, word ptr ss:[di - 4], 0x19'),
    ('seg_0AB9_06.asm', '37F0', 'add di, 0xccef'),
    ('seg_0AB9_06.asm', '37F4', 'push ds'),
    ('seg_0AB9_06.asm', '37F5', 'push di'),
    ('seg_0AB9_06.asm', '37F6', 'push cs'),
    ('seg_0AB9_06.asm', '37F7', 'call 0x1ae2'),
    ('seg_0AB9_06.asm', '37FA', 'pop dx'),
    ('seg_0AB9_06.asm', '37FB', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '37FD', 'shr ax, 4'),
    ('seg_0AB9_06.asm', '3800', 'add word ptr [bp - 6], ax'),
    ('seg_0AB9_06.asm', '3803', 'push word ptr [bp - 6]'),
    ('seg_0AB9_06.asm', '3806', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '380B', 'push ax'),
    ('seg_0AB9_06.asm', '380C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '380F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3813', 'push es'),
    ('seg_0AB9_06.asm', '3814', 'push di'),
    ('seg_0AB9_06.asm', '3815', 'push cs'),
    ('seg_0AB9_06.asm', '3816', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '3819', 'cwde'),
    ('seg_0AB9_06.asm', '381A', 'pop dx'),
    ('seg_0AB9_06.asm', '381B', 'mul dx'),
    ('seg_0AB9_06.asm', '381D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3820', 'sub byte ptr ss:[di - 1], al'),
    ('seg_0AB9_06.asm', '3824', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_06.asm', '3828', 'jmp 0x383f'),
    ('seg_0AB9_06.asm', '382C', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '382F', 'jmp 0x372b'),
    ('seg_0AB9_06.asm', '3832', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3835', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3839', 'xor ax, ax'),
    ('seg_0AB9_06.asm', '383B', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_06.asm', '383F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '3842', 'leave'),
    ('seg_0AB9_06.asm', '3843', 'ret 2'),
    ('seg_0AB9_06.asm', '3846', 'enter 0xe, 0'),
    ('seg_0AB9_06.asm', '384A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '384D', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '3851', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '3854', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '3858', 'add di, ax'),
    ('seg_0AB9_06.asm', '385A', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_06.asm', '385D', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_06.asm', '3860', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3863', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_06.asm', '3868', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_06.asm', '386C', 'add di, ax'),
    ('seg_0AB9_06.asm', '386E', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_06.asm', '3871', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_06.asm', '3874', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3877', 'push es'),
    ('seg_0AB9_06.asm', '3878', 'push di'),
    ('seg_0AB9_06.asm', '3879', 'push cs'),
    ('seg_0AB9_06.asm', '387A', 'call 0x1e4e'),
    ('seg_0AB9_06.asm', '387D', 'or al, al'),
    ('seg_0AB9_06.asm', '387F', 'je 0x38b3'),
    ('seg_0AB9_06.asm', '3881', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3884', 'push es'),
    ('seg_0AB9_06.asm', '3885', 'push di'),
    ('seg_0AB9_06.asm', '3886', 'push cs'),
    ('seg_0AB9_06.asm', '3887', 'call 0x1e71'),
    ('seg_0AB9_06.asm', '388A', 'or al, al'),
    ('seg_0AB9_06.asm', '388C', 'jne 0x38a7'),
    ('seg_0AB9_06.asm', '388E', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_06.asm', '3891', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_06.asm', '3896', 'jne 0x38b0'),
    ('seg_0AB9_06.asm', '3898', 'push 0xa'),
    ('seg_0AB9_06.asm', '389A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '389D', 'push es'),
    ('seg_0AB9_06.asm', '389E', 'push di'),
    ('seg_0AB9_06.asm', '389F', 'push cs'),
    ('seg_0AB9_06.asm', '38A0', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '38A3', 'or al, al'),
    ('seg_0AB9_06.asm', '38A5', 'jne 0x38b0'),
    ('seg_0AB9_06.asm', '38A7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '38AA', 'push es'),
    ('seg_0AB9_06.asm', '38AB', 'push di'),
    ('seg_0AB9_06.asm', '38AC', 'push cs'),
    ('seg_0AB9_06.asm', '38AD', 'call 0x32da'),
    ('seg_0AB9_06.asm', '38B0', 'jmp 0x3973'),
    ('seg_0AB9_06.asm', '38B3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '38B6', 'push es'),
    ('seg_0AB9_06.asm', '38B7', 'push di'),
    ('seg_0AB9_06.asm', '38B8', 'push cs'),
    ('seg_0AB9_06.asm', '38B9', 'call 0x32da'),
    ('seg_0AB9_06.asm', '38BC', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '38BF', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '38C3', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '38C5', 'push ax'),
    ('seg_0AB9_06.asm', '38C6', 'call 0'),
    ('seg_0AB9_06.asm', '38C9', 'or al, al'),
    ('seg_0AB9_06.asm', '38CB', 'je 0x3907'),
    ('seg_0AB9_06.asm', '38CD', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_06.asm', '38D2', 'je 0x3905'),
    ('seg_0AB9_06.asm', '38D4', 'push word ptr [0xcf46]'),
    ('seg_0AB9_06.asm', '38D8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '38DB', 'push es'),
    ('seg_0AB9_06.asm', '38DC', 'push di'),
    ('seg_0AB9_06.asm', '38DD', 'push cs'),
    ('seg_0AB9_06.asm', '38DE', 'call 0x207f'),
    ('seg_0AB9_06.asm', '38E1', 'or al, al'),
    ('seg_0AB9_06.asm', '38E3', 'jne 0x38fb'),
    ('seg_0AB9_06.asm', '38E5', 'push 1'),
    ('seg_0AB9_06.asm', '38E7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '38EA', 'push es'),
    ('seg_0AB9_06.asm', '38EB', 'push di'),
    ('seg_0AB9_06.asm', '38EC', 'push cs'),
    ('seg_0AB9_06.asm', '38ED', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '38F0', 'or al, al'),
    ('seg_0AB9_06.asm', '38F2', 'je 0x3905'),
    ('seg_0AB9_06.asm', '38F4', 'call 0x3098'),
    ('seg_0AB9_06.asm', '38F7', 'or al, al'),
    ('seg_0AB9_06.asm', '38F9', 'je 0x3905'),
    ('seg_0AB9_06.asm', '38FB', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_06.asm', '38FE', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3901', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_06.asm', '3905', 'jmp 0x3964'),
    ('seg_0AB9_06.asm', '3907', 'push bp'),
    ('seg_0AB9_06.asm', '3908', 'call 0x3663'),
    ('seg_0AB9_06.asm', '390B', 'or al, al'),
    ('seg_0AB9_06.asm', '390D', 'je 0x3964'),
    ('seg_0AB9_06.asm', '390F', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_06.asm', '3914', 'jne 0x3920'),
    ('seg_0AB9_06.asm', '3916', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_06.asm', '3919', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '391B', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '391E', 'je 0x3964'),
    ('seg_0AB9_06.asm', '3920', 'push 6'),
    ('seg_0AB9_06.asm', '3922', 'call far 232A:076D'),
    ('seg_0AB9_06.asm', '3927', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3929', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_06.asm', '392C', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_06.asm', '3930', 'cwde'),
    ('seg_0AB9_06.asm', '3931', 'cmp ax, dx'),
    ('seg_0AB9_06.asm', '3933', 'jle 0x3964'),
    ('seg_0AB9_06.asm', '3935', 'push 5'),
    ('seg_0AB9_06.asm', '3937', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '393A', 'push es'),
    ('seg_0AB9_06.asm', '393B', 'push di'),
    ('seg_0AB9_06.asm', '393C', 'push cs'),
    ('seg_0AB9_06.asm', '393D', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3940', 'or al, al'),
    ('seg_0AB9_06.asm', '3942', 'jne 0x395a'),
    ('seg_0AB9_06.asm', '3944', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3947', 'push es'),
    ('seg_0AB9_06.asm', '3948', 'push di'),
    ('seg_0AB9_06.asm', '3949', 'push cs'),
    ('seg_0AB9_06.asm', '394A', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '394D', 'cwde'),
    ('seg_0AB9_06.asm', '394E', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3950', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_06.asm', '3953', 'cwde'),
    ('seg_0AB9_06.asm', '3954', 'mul dx'),
    ('seg_0AB9_06.asm', '3956', 'or ax, ax'),
    ('seg_0AB9_06.asm', '3958', 'jge 0x3964'),
    ('seg_0AB9_06.asm', '395A', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_06.asm', '395D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3960', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_06.asm', '3964', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_06.asm', '3968', 'je 0x3973'),
    ('seg_0AB9_06.asm', '396A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '396D', 'xor ax, ax'),
    ('seg_0AB9_06.asm', '396F', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_06.asm', '3973', 'leave'),
    ('seg_0AB9_06.asm', '3974', 'retf 4'),
    ('seg_0AB9_05.asm', '325F', 'enter 6, 0'),
    ('seg_0AB9_05.asm', '3263', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '3266', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_05.asm', '326A', 'shl ax, 3'),
    ('seg_0AB9_05.asm', '326D', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_05.asm', '3271', 'add di, ax'),
    ('seg_0AB9_05.asm', '3273', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_05.asm', '3276', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_05.asm', '3279', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_05.asm', '327E', 'jne 0x3287'),
    ('seg_0AB9_05.asm', '3280', 'mov word ptr [bp - 2], 4'),
    ('seg_0AB9_05.asm', '3285', 'jmp 0x32d3'),
    ('seg_0AB9_05.asm', '3287', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_05.asm', '328A', 'cmp byte ptr es:[di + 6], 0xb'),
    ('seg_0AB9_05.asm', '328F', 'ja 0x32b1'),
    ('seg_0AB9_05.asm', '3291', 'push 1'),
    ('seg_0AB9_05.asm', '3293', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '3296', 'push es'),
    ('seg_0AB9_05.asm', '3297', 'push di'),
    ('seg_0AB9_05.asm', '3298', 'push cs'),
    ('seg_0AB9_05.asm', '3299', 'call 0x1a4c'),
    ('seg_0AB9_05.asm', '329C', 'or al, al'),
    ('seg_0AB9_05.asm', '329E', 'je 0x32ad'),
    ('seg_0AB9_05.asm', '32A0', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '32A3', 'push es'),
    ('seg_0AB9_05.asm', '32A4', 'push di'),
    ('seg_0AB9_05.asm', '32A5', 'push cs'),
    ('seg_0AB9_05.asm', '32A6', 'call 0x1e4e'),
    ('seg_0AB9_05.asm', '32A9', 'or al, al'),
    ('seg_0AB9_05.asm', '32AB', 'jne 0x32b1'),
    ('seg_0AB9_05.asm', '32AD', 'mov al, 0'),
    ('seg_0AB9_05.asm', '32AF', 'jmp 0x32b3'),
    ('seg_0AB9_05.asm', '32B1', 'mov al, 1'),
    ('seg_0AB9_05.asm', '32B3', 'cwde'),
    ('seg_0AB9_05.asm', '32B4', 'mov dx, ax'),
    ('seg_0AB9_05.asm', '32B6', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_05.asm', '32B9', 'cmp byte ptr es:[di + 6], 4'),
    ('seg_0AB9_05.asm', '32BE', 'mov al, 0'),
    ('seg_0AB9_05.asm', '32C0', 'jbe 0x32c3'),
    ('seg_0AB9_05.asm', '32C2', 'inc ax'),
    ('seg_0AB9_05.asm', '32C3', 'cwde'),
    ('seg_0AB9_05.asm', '32C4', 'mov di, ax'),
    ('seg_0AB9_05.asm', '32C6', 'shl di, 1'),
    ('seg_0AB9_05.asm', '32C8', 'add di, dx'),
    ('seg_0AB9_05.asm', '32CA', 'mov al, byte ptr [di + 0xa56]'),
    ('seg_0AB9_05.asm', '32CE', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '32D0', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '32D3', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '32D6', 'leave'),
    ('seg_0AB9_05.asm', '32D7', 'retf 4'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0D56, 0x0D58), (0x0A56, 0x0A5A), (0x0A77, 0x0A87), (0x0A67, 0x0A87)]      # DIRECTION, SLOT, CATEGORY, THRESHOLD_STOP, THRESHOLD_GO
TABLES_SHA = 'edd310a12b4a3533901d86f5e0ce1239d7820a4c799d4d6d841d21fcb8d64f95'
FUZZ = [(1, 400), (2, 400), (3, 400), (4, 400)]
NAMES = list(ORACLE.ENTRIES)
ACT = MODEL.ACTORS
STUBS = ('0D01', '0D1C', '0D3F', '4F89', '1AE2', '1A4C')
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
        problems.append('the tables at DS:A338, 0D56, 0A56, 0A67 and 0A77 changed')
    if list(raw) != list(model.DIRECTION) + list(model.SLOT) + list(model.CATEGORY) + list(model.THRESHOLD_STOP) + list(model.THRESHOLD_GO):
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


def world(actor_index=3, turn=0, turn_word=0, reach_high=0, spot=0, keeper_flag=0, teams=(1, 1), **fields):
    """A data segment: the actor `DS:D09F`, the byte `D0AC` and the word `D0AE` the direction reads, the byte `CF47` (the high byte of the word `CF46`) the reach reads, the flag `D0B8`, the team words `D6E4`."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD0AC] = turn & 0xFF
    ds[0xD0AE:0xD0B0] = (turn_word & 0xFFFF).to_bytes(2, 'little')
    ds[0xCF46:0xCF48] = ((reach_high & 0xFF) << 8 | (spot & 0xFF)).to_bytes(2, 'little')
    ds[0xD0B8] = keeper_flag
    for side in range(2):
        ds[0xD6E4 + 2 * side:0xD6E6 + 2 * side] = teams[side].to_bytes(2, 'little')
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    """A record of 32 bytes (`b0`, `b1`, `b7`, `w0e` ...)."""
    return bytes(put(bytearray(32), 0, **fields))


def frame(**fields):
    """The parent's frame window (18 bytes, `bp` at 8): the locals `b3` (bp - 5), `w4` (bp - 4), `w6` (bp - 2), `b7` (bp - 1)."""
    return bytes(put(bytearray(FL + ORACLE.FRAME_HIGH), 0, **fields))


def role_rows(**roles):
    """The 8-byte rows with the role (byte +6) of each given row: `r1=2` row 1 has the role 2."""
    rows = bytearray(ORACLE.ROWS_SIZE)
    for k, v in roles.items():
        rows[8 * int(k[1:]) + 6] = v
    return bytes(rows)


def edge_rows(**edges):
    """The 15-byte rows with the byte +8 of each given row: `r1=0xF0`."""
    rows = bytearray(ORACLE.ROWS15_SIZE)
    for k, v in edges.items():
        rows[15 * int(k[1:]) + 8] = v
    return bytes(rows)


def team_table(team, players):
    """The team records: the team number `team` (1 ...) holds the player words `players` for the slots 2 ... 11 (`DS:D7C2` + 62 team - 62 + 2 slot - 2)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    base_ = 0x3E * team - 0x3E
    for i, p in enumerate(players):
        raw[base_ + 2 + 2 * i:base_ + 4 + 2 * i] = p.to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng):
    name = rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x1C, 0x22, 0x23, 0x24, 0x7F, 0x80, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD800):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46:0xCF48] = rng.choice([0, 0x0A00, 0xF600, 0x2105, 0xDF01, 0x1905, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD0B8] = rng.choice([0, 1])
    for side in range(2):
        ds[0xD6E4 + 2 * side:0xD6E6 + 2 * side] = rng.randrange(1, 4).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]))
        if rng.random() < 0.5:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 0x30, 0x80, 0x10]))
    ids = [rng.choice([0, 1, 2, 3, 4, rng.randrange(40)]) for _ in range(10)]
    teams = bytearray(ORACLE.TEAMS_SIZE)
    for team in range(1, 4):
        for i in range(10):
            p = rng.choice(ids)
            teams[0x3E * team - 0x3E + 2 + 2 * i:0x3E * team - 0x3E + 4 + 2 * i] = p.to_bytes(2, 'little')
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    record[0xD] = rng.choice([0, 1, 2, 3, 4, 5, 9, 10, 11, 14, 15, 24, 25, 26, 44, 45, 46, 59, 60, 61, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    record[0x14:0x16] = rng.choice([0, 0, rng.choice(ids), rng.randrange(65536)]).to_bytes(2, 'little')
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 1, 2, 3, 4, 5, 0xB, 0xC, 0xD, rng.randrange(14)])
    rows15 = bytes(rng.choice([0, 1, 2, 5, 0x10, 0x20, 0x21, 0x22, 0xF0, 0xFF]) if i % 15 == 8 else rng.randrange(256) for i in range(ORACLE.ROWS15_SIZE))
    frame_ = bytearray(rng.randrange(256) for _ in range(FL + ORACLE.FRAME_HIGH))
    answers = lambda: rng.choice([0, 1, 0x100, 0x101])
    script = {'1A4C': [answers() for _ in range(16)],
              '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(30)],
              '0D1C': [rng.choice([0, 1, 0x100]) for _ in range(4)], '0D3F': [rng.choice([0, 1, 0x100]) for _ in range(4)],
              '1AE2': [rng.choice([0, 1, 5, 0x10, 0x11, 0x1F, 0x20, 0xFFFF, rng.randrange(65536)]) for _ in range(12)],
              '0D01': [rng.choice([0, 1, 2, 3, 5, 6, 0x8000, 0xFFFF, rng.randrange(65536)]) if rng.random() < 0.5 else rng.randrange(8) for _ in range(14)]}
    return name, bytes(record), bytes(frame_), ORACLE.with_rows_pointer(ds), bytes(rows), rows15, bytes(teams), script


HELPERS = []


def machine(name, rec_, frame_, ds, rows, rows15, teams, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, [], rec_, frame_, ds, rows, rows15, teams, script)


def compare(name, rec_, frame_, ds, rows, rows15, teams, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the parent's frame, the data segment, the stack."""
    want = machine(name, rec_, frame_, ds, rows, rows15, teams, script)
    frame_ = ORACLE.with_frame_pointer(frame_)
    try:
        value, calls, r2, f2, d2 = model.rule(name, [], rec_, frame_, ds, rows, rows15, teams, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}: the routine fails with {want["error"]}'
    got = None if value is None else want['ax'] if name == '325F' else want['ax'] & 0xFF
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


NAMED = []          # (claim, routine, record, frame, data segment, rows, rows15, teams, script)


def named(claim, routine, record=None, frame_=None, ds=None, rows=None, rows15=None, teams=None, script=None):
    NAMED.append((claim, routine, rec() if record is None else record, frame() if frame_ is None else frame_, world() if ds is None else ds,
                  role_rows() if rows is None else rows, edge_rows() if rows15 is None else rows15, team_table(1, []) if teams is None else teams, script or {}))


SAME = dict(b7=2)                       # a record of the first side, with the actor 3 of the first side
named('325F: the role 0 is the category 4', '325F', rec(**SAME), rows=role_rows(r0=0))
named('325F: a role above 11 sets the flag (the role 12 is the category of the role above 4 and the flag: 1)', '325F', rec(**SAME), rows=role_rows(r0=12))
named('325F: a role of 11 or less and 1A4C says 1 and the same side: the flag', '325F', rec(**SAME), rows=role_rows(r0=3), script={'1A4C': [1]})
named('325F: 1A4C says 0: no flag (the role 3 is the category 3)', '325F', rec(**SAME), rows=role_rows(r0=3), script={'1A4C': [0]})
named('325F: 1A4C says 1 but the other side: no flag', '325F', rec(b7=14), rows=role_rows(r0=3), script={'1A4C': [1]})
named('325F: the role 5 (above 4) without the flag is the second table pair', '325F', rec(**SAME), rows=role_rows(r0=5), script={'1A4C': [0]})
named('325F: the role 5 with the flag', '325F', rec(**SAME), rows=role_rows(r0=5), script={'1A4C': [1]})
named('340D: the byte +0xD below the limit of the category: the category 1 tests the reach, then 1A4C, then the draw', '340D', rec(b7=2, b0d=59), ds=world(3, reach_high=5), rows=role_rows(r0=12), script={'1A4C': [0, 0, 0], '0D3F': [1]})
named('340D: at the limit it is 0', '340D', rec(b7=2, b0d=60), ds=world(3, reach_high=5), rows=role_rows(r0=12), script={'1A4C': [0, 0, 0], '0D3F': [1]})
named('340D: the reach decides first', '340D', rec(b7=2, b0d=59), ds=world(3, reach_high=5), rows=role_rows(r0=12), script={'1A4C': [0, 0, 0], '0D3F': [0]})
named('340D: the draw decides last', '340D', rec(b7=2, b0d=59), ds=world(3, reach_high=0), rows=role_rows(r0=12), script={'1A4C': [0, 0, 0], '0D3F': [1]})
named('340D: the category 2 (the role 5, no flag) needs the reach or 1A4C(1)', '340D', rec(b7=2, b0d=40), ds=world(3, reach_high=0), rows=role_rows(r0=5), script={'1A4C': [0, 0, 0, 1]})
named('340D: the category 3 (the role 3, no flag) tests the reach 30 then 1A4C(7)', '340D', rec(b7=2, b0d=1), ds=world(3, reach_high=0x20), rows=role_rows(r0=3), script={'1A4C': [0, 0, 0, 1]})
named('350C: above the limit of the category 1 asks 2029(15)', '350C', rec(b7=2, b0d=3), ds=world(3, reach_high=0), rows=role_rows(r0=12), script={'1A4C': [0, 0]})
named('350C: at the limit it is 0', '350C', rec(b7=2, b0d=0), ds=world(3, reach_high=0), rows=role_rows(r0=12), script={'1A4C': [0, 0]})
named('350C: the category 3 is 1 unless the reach of 10 is met', '350C', rec(b7=2, b0d=0x30), ds=world(3, reach_high=0), rows=role_rows(r0=3), script={'1A4C': [0, 0, 0, 0]})
named('350C: the category 3 with the reach met needs the normalised scene index 2 or the role 1', '350C', rec(b7=2, b0d=0x30), ds=world(3, reach_high=0x20), rows=role_rows(r0=3), script={'1A4C': [0, 0, 0, 0]})
named('3663: nobody to mark: the record\'s word +0x14 stays 0', '3663', rec(**SAME), frame(), ds=world(3), teams=team_table(1, [5] * 10), script={'4F89': [1] * 10})
named('3663: a team-mate in reach of the record is marked (the word +0x14 is his number), and then the bonus and the draw', '3663', rec(b0a=0, b0b=0, b7=2), frame(), ds=world(3, teams=(1, 1)), teams=team_table(1, [7] * 10), script={'1AE2': [5, 9, 5, 9], '0D01': [1]})
named('3846: the same side with the draw 1 steps the record (32DA)', '3846', rec(b7=2, b0a=10, b0b=20, b0d=5), ds=world(3), script={'0D1C': [1], '0D01': [4]}, rows=role_rows(r0=5))
named('3846: the same side, no draw, the role 1 beyond reach: 32DA', '3846', rec(b7=2, b0a=10, b0b=20, b0d=5), ds=world(3), script={'0D1C': [0], '0D01': [4]}, rows=role_rows(r0=1))
named('3846: the same side, no draw, another role: nothing', '3846', rec(b7=2, b0a=10, b0b=20, b0d=5), ds=world(3), script={'0D1C': [0], '0D01': [4]}, rows=role_rows(r0=5))
named('3846: the other side keeper aims at the spot CF46 when 207F says so and D0B8 is set', '3846', rec(b7=12, b0a=10, b0b=20, b0d=5), ds=world(3, keeper_flag=1, spot=1, reach_high=0xDF), script={'0D01': [4]}, rows=role_rows(r0=5))
named('3846: the other side keeper does not aim when D0B8 is 0', '3846', rec(b7=12, b0a=10, b0b=20, b0d=5), ds=world(3, keeper_flag=0, spot=1, reach_high=0xDF), script={'0D01': [4]}, rows=role_rows(r0=5))
named('3846: another player of the other side searches (3663) and clears the word +0x14 when none is found', '3846', rec(b7=14, b0a=10, b0b=20, b0d=5, w14=3), ds=world(3), teams=team_table(1, [9] * 10), script={'0D01': [4], '4F89': [1] * 20}, rows=role_rows(r0=5))


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for role in (0, 1, 3, 4, 5, 7, 0xB, 0xC, 0xD):                                                 # 325F: every role against both flags and both sides
        for answer in (0, 1, 0x100):
            for index in (2, 14):
                cases.append(('325F', rec(b7=index), frame(), world(3), role_rows(r0=role), edge_rows(), team_table(1, []), {'1A4C': [answer]}))
    for routine, table, offset in (('340D', MODEL.THRESHOLD_STOP, 0), ('350C', MODEL.THRESHOLD_GO, 0)):
        for role in (0, 3, 5, 12):
            for x in (0, 1):
                for y in (0, 1):
                    answers = {'340D': [1, x] , '350C': [1, y, x]}[routine]
                    for limit in sorted(set(table[:17])):
                        for delta in (-1, 0, 1):
                            for index in (2, 14):
                                for reach_high in (0, 0x20, 0xF0):
                                    cases.append((routine, rec(b7=index, b0d=limit + delta), frame(), world(3, reach_high=reach_high), role_rows(r0=role), edge_rows(), team_table(1, []),
                                                  {'1A4C': answers + [0, 1, 0, 1], '0D3F': [1]}))
    for routine, role_limit, kinds in (('340D', 12, ((12, 0, (1, 1)), (5, 0, (0, 0, 0, 0)), (3, 0x1E, (0, 0, 0, 0)))), ('350C', 12, ((12, 0xF, ()), (5, 0, ()), (3, 10, ())))):
        for role, w, _ in kinds:                                                  # the reach `w` and the high byte of `CF46` each side of it
            for b1 in (0, 3):
                for delta in (-1, 0, 1):
                    for index in (2, 14):
                        d = 1 if index < 12 else -1
                        high = (d * (w + d * b1) + delta * d) & 0xFF if d == 1 else (-(w + d * b1) + delta * d) & 0xFF
                        limit = 0 if routine == '340D' else 0xFF
                        for edge in (0x00, 0x3F, 0x7F, 0x80):
                            cases.append((routine, rec(b7=index, b1=b1, b0d=edge), frame(), world(3, reach_high=high), role_rows(r0=role), edge_rows(), team_table(1, []),
                                          {'1A4C': [0, 0, 0, 0, 0, 0], '0D3F': [0]}))
    for role, w in ((12, 0xF), (5, 0)):                                                         # `350C`: `2029(rec, w)` each side of its threshold
        for b1 in (0, 3, 0xFD):
            for delta in (-1, 0, 1):
                for index in (2, 14):
                    s1 = b1 - 256 if b1 > 127 else b1
                    high = (s1 - w + delta if index < 12 else w + s1 + delta) & 0xFF
                    cases.append(('350C', rec(b7=index, b1=b1, b0d=0x3F), frame(), world(3, reach_high=high), role_rows(r0=role), edge_rows(), team_table(1, []), {'1A4C': [0, 0, 0, 0, 0, 0]}))
    for along in (-35, -34, -33, -32, -31, 31, 32, 33, 34, 35):                                  # `3846`: a goalkeeper aims at the spot when `207F` says so
        for across in (-3, -2, 0, 2, 3):
            for flag in (0, 1):
                for answer in (0, 1):
                    spot = ((along & 0xFF) << 8) | (across & 0xFF)
                    cases.append(('3846', rec(b7=12, b0a=1, b0b=2, b0d=5), frame(), world(3, keeper_flag=flag, reach_high=spot >> 8, spot=spot & 0xFF), role_rows(r0=5), edge_rows(), team_table(1, []),
                                  {'1A4C': [answer, 1], '0D01': [3]}))
    for flag in (0, 1):                                                                           # `3846`: another player of the other side marks (`3663` succeeds)
        for actor_index in (2, 3):
            for edge in (0, 1, 2, 3):
                for draw in (0, 1, 2, 3):
                    for aside in (0, 1):
                        for slot_b1 in (0x05, 0xFB, 0):
                            for index in (14, 13):
                                ds = actor(actor(world(actor_index, keeper_flag=flag, teams=(1, 1)), 2, b7=2, b1=slot_b1, b0=0x11), 3, b7=3, b1=slot_b1)
                                cases.append(('3846', rec(b7=index, b0a=1, b0b=2, b0d=5, w14=7), frame(), ds, role_rows(r0=5), edge_rows(r0=edge), team_table(1, [7] * 10),
                                              {'4F89': [0, 0], '1AE2': [1, 2, 1, 2], '0D01': [draw, 6, 6], '1A4C': [aside, 0]}))
                                cases.append(('3663', rec(b7=index, b0a=1, b0b=2, b0d=5, w14=7), frame(), ds, role_rows(r0=5), edge_rows(r0=edge), team_table(1, [7] * 10),
                                              {'4F89': [0, 0], '1AE2': [1, 2, 1, 2], '0D01': [draw, 6, 6], '1A4C': [aside, 0]}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, record, frame_, ds, rows, rows15, teams, script in (NAMED if named_ is None else named_):
        p = compare(routine, record, frame_, ds, rows, rows15, teams, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, record, frame_, ds, rows, rows15, teams, script in NAMED:
        want = machine(routine, record, frame_, ds, rows, rows15, teams, script)
        out.append({'claim': claim, 'routine': routine, 'value': None if routine == '3846' else want['ax'] if routine == '325F' else want['ax'] & 0xFF,
                    'calls': want['calls'], 'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'frame_changed': changed(ORACLE.with_frame_pointer(frame_), want['frame']),
                    'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T269', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:325F, 340D, 350C, 3663 and 3846 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T269 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
