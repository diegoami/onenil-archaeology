#!/usr/bin/env python3
"""T298: the match engine's action loop `0AB9:448C` and reaction `4BE5`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T298/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the two), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment)
    python3 runs/T298/check.py --record      write loop-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't298_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'loop-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '448C'): ('seg_0AB9_07.asm', '878b8c053426e69861dee3b0ec07141421a2c2ae35fbf4097d00bb1f7951737b', 183),
    ('0AB9', '4BE5'): ('seg_0AB9_08.asm', '5f4ccdaa7f70c2dffa2f384729aa25c25f56f4c811bfbbeeff770b76e4f4a1a6', 257),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1E4E'): ('seg_0AB9_03.asm', '7d20ee29c52ba2366f7ea542669077a45ddd99465efdb84fb063b71315d41a94', 19),
    ('0AB9', '1E9F'): ('seg_0AB9_03.asm', '2b7be0e32a1ca9fe4831edcf13cfe57be63851c60d019abdb117a1d847a78157', 18),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '20F5'): ('seg_0AB9_04.asm', 'c701bf3fa03714262c845f29940797d7fe94dd0c25a3f12879f35d3fdfc2ad96', 28),
    ('0AB9', '20C5'): ('seg_0AB9_04.asm', '7161e7b57001d4022b96c4cde02637926d58250d695fd85e1e9eff415611949d', 26),
    ('0AB9', '2129'): ('seg_0AB9_04.asm', '5ae60f3d887fad65ce2b5ffb221956bd5731619f51690ae65a8dc5109824c9a1', 28),
    ('0AB9', '215D'): ('seg_0AB9_04.asm', 'b5ffe0e91ef72cb2500cdfeb0222c021a38a49f8af841cb0c0f0607b43ef7d22', 59),
    ('0AB9', '1BD6'): ('seg_0AB9_03.asm', '258acf28b2014670ea34f6ea62bc5505ee7d1263ce42fd0ac52558d85ef2ccc0', 39),
    ('0AB9', '1E28'): ('seg_0AB9_03.asm', 'd3f1dc0cc4a541557d68fba4fa973f1580ebc8eb17b21bf9741b3614afb4cbfc', 22),
    ('0AB9', '1D89'): ('seg_0AB9_03.asm', 'c7df8985bd176a237205698a03331f17ff3d28cf0ee9133c8c8f833309627b88', 22),
    ('0AB9', '6F6E'): ('seg_0AB9_12.asm', 'eeffe88c26ce65eee1e6289a7a5b6632ae249e661a1b80a2ff988c608468a761', 14),
    ('1998', '0B3F'): ('seg_1998_02.asm', '375dc1fcf7edcea80ef0ab1ec0ebace085bf4894aab5cf90c1f02632b5e9f9c7', 23),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the two routines
    ('seg_0AB9_07.asm', '448C', 'push bp'),
    ('seg_0AB9_07.asm', '448D', 'mov bp, sp'),
    ('seg_0AB9_07.asm', '448F', 'push bp'),
    ('seg_0AB9_07.asm', '4490', 'call 0x43d2'),
    ('seg_0AB9_07.asm', '4493', 'or al, al'),
    ('seg_0AB9_07.asm', '4495', 'jne 0x44af'),
    ('seg_0AB9_07.asm', '4497', 'push bp'),
    ('seg_0AB9_07.asm', '4498', 'call 0x3d66'),
    ('seg_0AB9_07.asm', '449B', 'or al, al'),
    ('seg_0AB9_07.asm', '449D', 'jne 0x44af'),
    ('seg_0AB9_07.asm', '449F', 'push bp'),
    ('seg_0AB9_07.asm', '44A0', 'call 0x406a'),
    ('seg_0AB9_07.asm', '44A3', 'or al, al'),
    ('seg_0AB9_07.asm', '44A5', 'jne 0x44af'),
    ('seg_0AB9_07.asm', '44A7', 'push bp'),
    ('seg_0AB9_07.asm', '44A8', 'call 0x4267'),
    ('seg_0AB9_07.asm', '44AB', 'or al, al'),
    ('seg_0AB9_07.asm', '44AD', 'je 0x44b2'),
    ('seg_0AB9_07.asm', '44AF', 'jmp 0x460f'),
    ('seg_0AB9_07.asm', '44B2', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '44B5', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '44B7', 'push ax'),
    ('seg_0AB9_07.asm', '44B8', 'call 0'),
    ('seg_0AB9_07.asm', '44BB', 'or al, al'),
    ('seg_0AB9_07.asm', '44BD', 'je 0x44d2'),
    ('seg_0AB9_07.asm', '44BF', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_07.asm', '44C4', 'jne 0x44d2'),
    ('seg_0AB9_07.asm', '44C6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '44C9', 'push es'),
    ('seg_0AB9_07.asm', '44CA', 'push di'),
    ('seg_0AB9_07.asm', '44CB', 'push cs'),
    ('seg_0AB9_07.asm', '44CC', 'call 0x3977'),
    ('seg_0AB9_07.asm', '44CF', 'jmp 0x460f'),
    ('seg_0AB9_07.asm', '44D2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '44D5', 'push es'),
    ('seg_0AB9_07.asm', '44D6', 'push di'),
    ('seg_0AB9_07.asm', '44D7', 'push cs'),
    ('seg_0AB9_07.asm', '44D8', 'call 0x1f33'),
    ('seg_0AB9_07.asm', '44DB', 'or al, al'),
    ('seg_0AB9_07.asm', '44DD', 'jne 0x4546'),
    ('seg_0AB9_07.asm', '44DF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '44E2', 'push es'),
    ('seg_0AB9_07.asm', '44E3', 'push di'),
    ('seg_0AB9_07.asm', '44E4', 'push cs'),
    ('seg_0AB9_07.asm', '44E5', 'call 0x1e4e'),
    ('seg_0AB9_07.asm', '44E8', 'or al, al'),
    ('seg_0AB9_07.asm', '44EA', 'je 0x4546'),
    ('seg_0AB9_07.asm', '44EC', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_07.asm', '44EF', 'cwde'),
    ('seg_0AB9_07.asm', '44F0', 'cdq'),
    ('seg_0AB9_07.asm', '44F1', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '44F3', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '44F5', 'cmp ax, 0x14'),
    ('seg_0AB9_07.asm', '44F8', 'jle 0x4546'),
    ('seg_0AB9_07.asm', '44FA', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '44FD', 'cwde'),
    ('seg_0AB9_07.asm', '44FE', 'cdq'),
    ('seg_0AB9_07.asm', '44FF', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '4501', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '4503', 'cmp ax, 3'),
    ('seg_0AB9_07.asm', '4506', 'jle 0x4546'),
    ('seg_0AB9_07.asm', '4508', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '450B', 'push es'),
    ('seg_0AB9_07.asm', '450C', 'push di'),
    ('seg_0AB9_07.asm', '450D', 'push cs'),
    ('seg_0AB9_07.asm', '450E', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '4511', 'cwde'),
    ('seg_0AB9_07.asm', '4512', 'push ax'),
    ('seg_0AB9_07.asm', '4513', 'push 4'),
    ('seg_0AB9_07.asm', '4515', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '451A', 'add ax, 0x19'),
    ('seg_0AB9_07.asm', '451D', 'pop dx'),
    ('seg_0AB9_07.asm', '451E', 'mul dx'),
    ('seg_0AB9_07.asm', '4520', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4523', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_07.asm', '4527', 'push 3'),
    ('seg_0AB9_07.asm', '4529', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '452E', 'push ax'),
    ('seg_0AB9_07.asm', '452F', 'push 3'),
    ('seg_0AB9_07.asm', '4531', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '4536', 'add ax, 0'),
    ('seg_0AB9_07.asm', '4539', 'pop dx'),
    ('seg_0AB9_07.asm', '453A', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '453C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '453F', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_07.asm', '4543', 'jmp 0x45f6'),
    ('seg_0AB9_07.asm', '4546', 'cmp byte ptr [0xd0bb], 5'),
    ('seg_0AB9_07.asm', '454B', 'jne 0x4561'),
    ('seg_0AB9_07.asm', '454D', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_07.asm', '4552', 'jbe 0x4561'),
    ('seg_0AB9_07.asm', '4554', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '4557', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '455A', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '455E', 'jmp 0x45f6'),
    ('seg_0AB9_07.asm', '4561', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_07.asm', '4566', 'jne 0x456b'),
    ('seg_0AB9_07.asm', '4568', 'jmp 0x45ed'),
    ('seg_0AB9_07.asm', '456B', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_07.asm', '4570', 'je 0x4596'),
    ('seg_0AB9_07.asm', '4572', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4575', 'push es'),
    ('seg_0AB9_07.asm', '4576', 'push di'),
    ('seg_0AB9_07.asm', '4577', 'push cs'),
    ('seg_0AB9_07.asm', '4578', 'call 0x1e9f'),
    ('seg_0AB9_07.asm', '457B', 'cmp al, 2'),
    ('seg_0AB9_07.asm', '457D', 'je 0x4596'),
    ('seg_0AB9_07.asm', '457F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4582', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_07.asm', '4586', 'shl ax, 3'),
    ('seg_0AB9_07.asm', '4589', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_07.asm', '458D', 'add di, ax'),
    ('seg_0AB9_07.asm', '458F', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_07.asm', '4594', 'jne 0x45ed'),
    ('seg_0AB9_07.asm', '4596', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_07.asm', '459B', 'jne 0x45aa'),
    ('seg_0AB9_07.asm', '459D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45A0', 'push es'),
    ('seg_0AB9_07.asm', '45A1', 'push di'),
    ('seg_0AB9_07.asm', '45A2', 'push cs'),
    ('seg_0AB9_07.asm', '45A3', 'call 0x1e4e'),
    ('seg_0AB9_07.asm', '45A6', 'or al, al'),
    ('seg_0AB9_07.asm', '45A8', 'jne 0x45ed'),
    ('seg_0AB9_07.asm', '45AA', 'push bp'),
    ('seg_0AB9_07.asm', '45AB', 'call 0x4416'),
    ('seg_0AB9_07.asm', '45AE', 'or al, al'),
    ('seg_0AB9_07.asm', '45B0', 'jne 0x45e1'),
    ('seg_0AB9_07.asm', '45B2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45B5', 'push es'),
    ('seg_0AB9_07.asm', '45B6', 'push di'),
    ('seg_0AB9_07.asm', '45B7', 'push cs'),
    ('seg_0AB9_07.asm', '45B8', 'call 0x1cbb'),
    ('seg_0AB9_07.asm', '45BB', 'cwde'),
    ('seg_0AB9_07.asm', '45BC', 'mov di, ax'),
    ('seg_0AB9_07.asm', '45BE', 'mov al, byte ptr [di - 0x2f5c]'),
    ('seg_0AB9_07.asm', '45C2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45C5', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '45C9', 'je 0x45e1'),
    ('seg_0AB9_07.asm', '45CB', 'push es'),
    ('seg_0AB9_07.asm', '45CC', 'push di'),
    ('seg_0AB9_07.asm', '45CD', 'push cs'),
    ('seg_0AB9_07.asm', '45CE', 'call 0x1cbb'),
    ('seg_0AB9_07.asm', '45D1', 'cwde'),
    ('seg_0AB9_07.asm', '45D2', 'mov di, ax'),
    ('seg_0AB9_07.asm', '45D4', 'mov al, byte ptr [di - 0x2f5e]'),
    ('seg_0AB9_07.asm', '45D8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45DB', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '45DF', 'jne 0x45ed'),
    ('seg_0AB9_07.asm', '45E1', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '45E4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45E7', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '45EB', 'jmp 0x45f6'),
    ('seg_0AB9_07.asm', '45ED', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45F0', 'push es'),
    ('seg_0AB9_07.asm', '45F1', 'push di'),
    ('seg_0AB9_07.asm', '45F2', 'push cs'),
    ('seg_0AB9_07.asm', '45F3', 'call 0x3846'),
    ('seg_0AB9_07.asm', '45F6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '45F9', 'push es'),
    ('seg_0AB9_07.asm', '45FA', 'push di'),
    ('seg_0AB9_07.asm', '45FB', 'push cs'),
    ('seg_0AB9_07.asm', '45FC', 'call 0x35f8'),
    ('seg_0AB9_07.asm', '45FF', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_07.asm', '4604', 'je 0x460f'),
    ('seg_0AB9_07.asm', '4606', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_07.asm', '4609', 'push es'),
    ('seg_0AB9_07.asm', '460A', 'push di'),
    ('seg_0AB9_07.asm', '460B', 'push cs'),
    ('seg_0AB9_07.asm', '460C', 'call 0x4dff'),
    ('seg_0AB9_07.asm', '460F', 'leave'),
    ('seg_0AB9_07.asm', '4610', 'retf 4'),
    ('seg_0AB9_08.asm', '4BE5', 'push bp'),
    ('seg_0AB9_08.asm', '4BE6', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '4BE8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4BEB', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4BEF', 'push es'),
    ('seg_0AB9_08.asm', '4BF0', 'push di'),
    ('seg_0AB9_08.asm', '4BF1', 'push cs'),
    ('seg_0AB9_08.asm', '4BF2', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4BF5', 'or al, al'),
    ('seg_0AB9_08.asm', '4BF7', 'jne 0x4c10'),
    ('seg_0AB9_08.asm', '4BF9', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4BFC', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4BFE', 'push ax'),
    ('seg_0AB9_08.asm', '4BFF', 'call 0'),
    ('seg_0AB9_08.asm', '4C02', 'or al, al'),
    ('seg_0AB9_08.asm', '4C04', 'je 0x4c10'),
    ('seg_0AB9_08.asm', '4C06', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_08.asm', '4C0B', 'jbe 0x4c10'),
    ('seg_0AB9_08.asm', '4C0D', 'jmp 0x4dfb'),
    ('seg_0AB9_08.asm', '4C10', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_08.asm', '4C15', 'jne 0x4c21'),
    ('seg_0AB9_08.asm', '4C17', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_08.asm', '4C1C', 'jne 0x4c21'),
    ('seg_0AB9_08.asm', '4C1E', 'jmp 0x4dfb'),
    ('seg_0AB9_08.asm', '4C21', 'mov di, 0xcf46'),
    ('seg_0AB9_08.asm', '4C24', 'push ds'),
    ('seg_0AB9_08.asm', '4C25', 'push di'),
    ('seg_0AB9_08.asm', '4C26', 'call far 1998:0B3F'),
    ('seg_0AB9_08.asm', '4C2B', 'cmp ax, 0xa'),
    ('seg_0AB9_08.asm', '4C2E', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4C30', 'jbe 0x4c33'),
    ('seg_0AB9_08.asm', '4C32', 'inc ax'),
    ('seg_0AB9_08.asm', '4C33', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C36', 'mov byte ptr ss:[di - 1], al'),
    ('seg_0AB9_08.asm', '4C3A', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_08.asm', '4C3F', 'je 0x4cb2'),
    ('seg_0AB9_08.asm', '4C41', 'cmp byte ptr ss:[di - 1], 0'),
    ('seg_0AB9_08.asm', '4C46', 'jne 0x4caf'),
    ('seg_0AB9_08.asm', '4C48', 'push 0xa'),
    ('seg_0AB9_08.asm', '4C4A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C4D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4C51', 'push es'),
    ('seg_0AB9_08.asm', '4C52', 'push di'),
    ('seg_0AB9_08.asm', '4C53', 'push cs'),
    ('seg_0AB9_08.asm', '4C54', 'call 0x1bd6'),
    ('seg_0AB9_08.asm', '4C57', 'or al, al'),
    ('seg_0AB9_08.asm', '4C59', 'je 0x4caf'),
    ('seg_0AB9_08.asm', '4C5B', 'push word ptr [0xcf46]'),
    ('seg_0AB9_08.asm', '4C5F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C62', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4C66', 'push es'),
    ('seg_0AB9_08.asm', '4C67', 'push di'),
    ('seg_0AB9_08.asm', '4C68', 'push cs'),
    ('seg_0AB9_08.asm', '4C69', 'call 0x20f5'),
    ('seg_0AB9_08.asm', '4C6C', 'or al, al'),
    ('seg_0AB9_08.asm', '4C6E', 'je 0x4c7f'),
    ('seg_0AB9_08.asm', '4C70', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C73', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4C77', 'push es'),
    ('seg_0AB9_08.asm', '4C78', 'push di'),
    ('seg_0AB9_08.asm', '4C79', 'push cs'),
    ('seg_0AB9_08.asm', '4C7A', 'call 0x3070'),
    ('seg_0AB9_08.asm', '4C7D', 'jmp 0x4caf'),
    ('seg_0AB9_08.asm', '4C7F', 'push word ptr [0xcf46]'),
    ('seg_0AB9_08.asm', '4C83', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C86', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4C8A', 'push es'),
    ('seg_0AB9_08.asm', '4C8B', 'push di'),
    ('seg_0AB9_08.asm', '4C8C', 'push cs'),
    ('seg_0AB9_08.asm', '4C8D', 'call 0x2129'),
    ('seg_0AB9_08.asm', '4C90', 'or al, al'),
    ('seg_0AB9_08.asm', '4C92', 'je 0x4cab'),
    ('seg_0AB9_08.asm', '4C94', 'push bp'),
    ('seg_0AB9_08.asm', '4C95', 'call 0x4b4c'),
    ('seg_0AB9_08.asm', '4C98', 'or al, al'),
    ('seg_0AB9_08.asm', '4C9A', 'jne 0x4ca9'),
    ('seg_0AB9_08.asm', '4C9C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4C9F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4CA3', 'push es'),
    ('seg_0AB9_08.asm', '4CA4', 'push di'),
    ('seg_0AB9_08.asm', '4CA5', 'push cs'),
    ('seg_0AB9_08.asm', '4CA6', 'call 0x2eea'),
    ('seg_0AB9_08.asm', '4CA9', 'jmp 0x4caf'),
    ('seg_0AB9_08.asm', '4CAB', 'push bp'),
    ('seg_0AB9_08.asm', '4CAC', 'call 0x4b6b'),
    ('seg_0AB9_08.asm', '4CAF', 'jmp 0x4dfb'),
    ('seg_0AB9_08.asm', '4CB2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4CB5', 'cmp byte ptr ss:[di - 1], 0'),
    ('seg_0AB9_08.asm', '4CBA', 'je 0x4cd6'),
    ('seg_0AB9_08.asm', '4CBC', 'push 7'),
    ('seg_0AB9_08.asm', '4CBE', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4CC1', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4CC5', 'push es'),
    ('seg_0AB9_08.asm', '4CC6', 'push di'),
    ('seg_0AB9_08.asm', '4CC7', 'push cs'),
    ('seg_0AB9_08.asm', '4CC8', 'call 0x1bd6'),
    ('seg_0AB9_08.asm', '4CCB', 'or al, al'),
    ('seg_0AB9_08.asm', '4CCD', 'je 0x4cd3'),
    ('seg_0AB9_08.asm', '4CCF', 'push bp'),
    ('seg_0AB9_08.asm', '4CD0', 'call 0x4b6b'),
    ('seg_0AB9_08.asm', '4CD3', 'jmp 0x4dfb'),
    ('seg_0AB9_08.asm', '4CD6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4CD9', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4CDD', 'push es'),
    ('seg_0AB9_08.asm', '4CDE', 'push di'),
    ('seg_0AB9_08.asm', '4CDF', 'push cs'),
    ('seg_0AB9_08.asm', '4CE0', 'call 0x215d'),
    ('seg_0AB9_08.asm', '4CE3', 'or al, al'),
    ('seg_0AB9_08.asm', '4CE5', 'jne 0x4cea'),
    ('seg_0AB9_08.asm', '4CE7', 'jmp 0x4d74'),
    ('seg_0AB9_08.asm', '4CEA', 'push 0xf'),
    ('seg_0AB9_08.asm', '4CEC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4CEF', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4CF3', 'push es'),
    ('seg_0AB9_08.asm', '4CF4', 'push di'),
    ('seg_0AB9_08.asm', '4CF5', 'push cs'),
    ('seg_0AB9_08.asm', '4CF6', 'call 0x1bd6'),
    ('seg_0AB9_08.asm', '4CF9', 'or al, al'),
    ('seg_0AB9_08.asm', '4CFB', 'je 0x4d08'),
    ('seg_0AB9_08.asm', '4CFD', 'push 4'),
    ('seg_0AB9_08.asm', '4CFF', 'call far 24BC:0D1C'),
    ('seg_0AB9_08.asm', '4D04', 'or al, al'),
    ('seg_0AB9_08.asm', '4D06', 'jne 0x4d19'),
    ('seg_0AB9_08.asm', '4D08', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D0B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D0F', 'push es'),
    ('seg_0AB9_08.asm', '4D10', 'push di'),
    ('seg_0AB9_08.asm', '4D11', 'push cs'),
    ('seg_0AB9_08.asm', '4D12', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4D15', 'or al, al'),
    ('seg_0AB9_08.asm', '4D17', 'je 0x4d74'),
    ('seg_0AB9_08.asm', '4D19', 'push bp'),
    ('seg_0AB9_08.asm', '4D1A', 'call 0x4b4c'),
    ('seg_0AB9_08.asm', '4D1D', 'or al, al'),
    ('seg_0AB9_08.asm', '4D1F', 'jne 0x4d71'),
    ('seg_0AB9_08.asm', '4D21', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D24', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D28', 'push es'),
    ('seg_0AB9_08.asm', '4D29', 'push di'),
    ('seg_0AB9_08.asm', '4D2A', 'push cs'),
    ('seg_0AB9_08.asm', '4D2B', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4D2E', 'or al, al'),
    ('seg_0AB9_08.asm', '4D30', 'je 0x4d4f'),
    ('seg_0AB9_08.asm', '4D32', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_08.asm', '4D37', 'jbe 0x4d4f'),
    ('seg_0AB9_08.asm', '4D39', 'cmp byte ptr [0xd0bb], 2'),
    ('seg_0AB9_08.asm', '4D3E', 'je 0x4d4f'),
    ('seg_0AB9_08.asm', '4D40', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D43', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D47', 'push es'),
    ('seg_0AB9_08.asm', '4D48', 'push di'),
    ('seg_0AB9_08.asm', '4D49', 'push cs'),
    ('seg_0AB9_08.asm', '4D4A', 'call 0x2eea'),
    ('seg_0AB9_08.asm', '4D4D', 'jmp 0x4d71'),
    ('seg_0AB9_08.asm', '4D4F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D52', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D56', 'push es'),
    ('seg_0AB9_08.asm', '4D57', 'push di'),
    ('seg_0AB9_08.asm', '4D58', 'push cs'),
    ('seg_0AB9_08.asm', '4D59', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4D5C', 'cwde'),
    ('seg_0AB9_08.asm', '4D5D', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4D5F', 'mov al, byte ptr [di + 0xaa0]'),
    ('seg_0AB9_08.asm', '4D63', 'push ax'),
    ('seg_0AB9_08.asm', '4D64', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D67', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D6B', 'push es'),
    ('seg_0AB9_08.asm', '4D6C', 'push di'),
    ('seg_0AB9_08.asm', '4D6D', 'push cs'),
    ('seg_0AB9_08.asm', '4D6E', 'call 0x2ed4'),
    ('seg_0AB9_08.asm', '4D71', 'jmp 0x4dfb'),
    ('seg_0AB9_08.asm', '4D74', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_08.asm', '4D79', 'je 0x4da3'),
    ('seg_0AB9_08.asm', '4D7B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D7E', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D82', 'push es'),
    ('seg_0AB9_08.asm', '4D83', 'push di'),
    ('seg_0AB9_08.asm', '4D84', 'push cs'),
    ('seg_0AB9_08.asm', '4D85', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4D88', 'cwde'),
    ('seg_0AB9_08.asm', '4D89', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4D8B', 'mov al, byte ptr [di + 0xa9e]'),
    ('seg_0AB9_08.asm', '4D8F', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4D91', 'push ax'),
    ('seg_0AB9_08.asm', '4D92', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4D95', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4D99', 'push es'),
    ('seg_0AB9_08.asm', '4D9A', 'push di'),
    ('seg_0AB9_08.asm', '4D9B', 'push cs'),
    ('seg_0AB9_08.asm', '4D9C', 'call 0x1bd6'),
    ('seg_0AB9_08.asm', '4D9F', 'or al, al'),
    ('seg_0AB9_08.asm', '4DA1', 'je 0x4dfb'),
    ('seg_0AB9_08.asm', '4DA3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4DA6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4DAA', 'push es'),
    ('seg_0AB9_08.asm', '4DAB', 'push di'),
    ('seg_0AB9_08.asm', '4DAC', 'push cs'),
    ('seg_0AB9_08.asm', '4DAD', 'call 0x1e4e'),
    ('seg_0AB9_08.asm', '4DB0', 'or al, al'),
    ('seg_0AB9_08.asm', '4DB2', 'je 0x4ddf'),
    ('seg_0AB9_08.asm', '4DB4', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4DB7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4DBA', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4DBE', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4DC2', 'jne 0x4dce'),
    ('seg_0AB9_08.asm', '4DC4', 'push 0x19'),
    ('seg_0AB9_08.asm', '4DC6', 'push es'),
    ('seg_0AB9_08.asm', '4DC7', 'push di'),
    ('seg_0AB9_08.asm', '4DC8', 'push cs'),
    ('seg_0AB9_08.asm', '4DC9', 'call 0x1e28'),
    ('seg_0AB9_08.asm', '4DCC', 'jmp 0x4ddd'),
    ('seg_0AB9_08.asm', '4DCE', 'push 0x23'),
    ('seg_0AB9_08.asm', '4DD0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4DD3', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4DD7', 'push es'),
    ('seg_0AB9_08.asm', '4DD8', 'push di'),
    ('seg_0AB9_08.asm', '4DD9', 'push cs'),
    ('seg_0AB9_08.asm', '4DDA', 'call 0x1e28'),
    ('seg_0AB9_08.asm', '4DDD', 'jmp 0x4dee'),
    ('seg_0AB9_08.asm', '4DDF', 'push 0x22'),
    ('seg_0AB9_08.asm', '4DE1', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4DE4', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4DE8', 'push es'),
    ('seg_0AB9_08.asm', '4DE9', 'push di'),
    ('seg_0AB9_08.asm', '4DEA', 'push cs'),
    ('seg_0AB9_08.asm', '4DEB', 'call 0x1e28'),
    ('seg_0AB9_08.asm', '4DEE', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_08.asm', '4DF1', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_08.asm', '4DF5', 'push es'),
    ('seg_0AB9_08.asm', '4DF6', 'push di'),
    ('seg_0AB9_08.asm', '4DF7', 'push cs'),
    ('seg_0AB9_08.asm', '4DF8', 'call 0x6f6e'),
    ('seg_0AB9_08.asm', '4DFB', 'leave'),
    ('seg_0AB9_08.asm', '4DFC', 'ret 2'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0A12, 0x0A14), (0x0A9E, 0x0AA2)]      # DIRECTION, the limits of `215D`, the words and ids `4BE5` takes by the side flag (digest only)
TABLES_SHA = '600719fcbb94ce312fb6c5ddb728e8be9d554bf26fde5425518a63dcf4773642'
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]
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
        problems.append('the tables at DS:A338, 0A12 and 0A9E ... changed')
    if list(raw[:4]) != list(model.DIRECTION) + list(model.LIMIT[:2]):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {'4BE5': 0xFF}


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w4=300` a word at +4 (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def world(actor_index=3, **fields):
    """A data segment: the actor `DS:D09F`; other bytes by address (`D0AC=1`, the key is the whole address)."""
    ds = base()
    ds[0xD09F] = actor_index
    ds[0xD6E2:0xD6E8] = bytes([3, 0, 1, 0, 2, 0])      # the team numbers of the sides -1, 0, 1 (a team record is 62 bytes: the harness holds twelve)
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    return bytes(put(bytearray(32), 0, **fields))


def team_bytes(rng=None, wanted=None):
    """The team records: 12 records of 62 bytes; the words of a record random (or the given words in the slots of team 1)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    if rng is not None:
        for i in range(0, len(raw), 2):
            raw[i:i + 2] = rng.choice([0, 1, 5, 0x77, 0x1234, rng.randrange(65536)]).to_bytes(2, 'little')
    for i, w in enumerate(wanted or []):
        raw[2 * i:2 * i + 2] = w.to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0xB, 0xC, 0x10, 0x13, 0x16, 0x1B, 0x1C, 0x1D, 0x22, 0x7F, 0x80, 0xE6, 0xFB, 0xFD, 0xFF]
    for a in range(0xCC00, 0xD400):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0A0] = rng.choice([0, 0, 2, 3, 11, 12, 13, 14, 22])
    ds[0xD0B8] = rng.choice([0, 1, 1, 1])
    ds[0xD0B7] = rng.choice([0, 0, 1])
    ds[0xD0BB] = rng.choice([0, 2, 5, 5, 3])
    ds[0xCF53] = rng.choice([0, 0, 1])
    ds[0xCF54] = rng.choice([0, 0, 1, 2])
    ds[0xCF51:0xCF53] = rng.choice([0, 0, 1, 5, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46:0xCF48] = rng.choice([0x0000, 0x1900, 0xE700, 0x1905, 0xE705, 0x1A06, 0x1800, 0xFF00, 0x0101, 0x1504, 0x1403, 0xEB04, 0xEC03, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF4D:0xCF53] = rng.choice([bytes(6), bytes([1, 0, 1, 0, 3, 0]), bytes([0xFF, 0xFF, 2, 0, 2, 0]), bytes([5, 0, 0xFA, 0xFF, 1, 0]), rng.randbytes(6)])
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b6=rng.choice([0, 1, 1, rng.randrange(256)]), b7=rng.choice([i, i, 1, 11, 12, 13, 22, rng.randrange(25)]), w0e=rng.randrange(16),
            w0=rng.choice([0x0101, 0x0100, 0x0001, 0, rng.randrange(65536)]))
    for side in (0, 1):
        ds[0xD0A2 + side] = rng.choice([0, 1, 3, 11, 12, 13, 22, rng.randrange(25)])
        ds[0xD0A4 + side] = rng.choice([0, 1, 3, 11, 12, 13, 22, rng.randrange(25)])
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[6] = rng.choice([0, 1, 1, rng.randrange(256)])
    record[7] = rng.choice([0, 1, 2, 5, 11, 12, 13, 14, 22, rng.randrange(25)])
    record[0], record[1] = rng.choice([0, 1, 2, 3, 5, 6, 0xFE, 0xFB, 0xFA, 0xF9]), rng.choice([0, 1, 12, 13, 14, 20, 28, 29, 30, 0xFF, 0xF3, 0xE4, 0xE3, 0x1B, 0x1C, 0x1D])
    put(record, 0, w0e=rng.randrange(16))
    if rng.random() < 0.3:
        record[0:2] = bytes(ds[0xCF46:0xCF48])
    rows = bytes(rng.choice([0, 1, 1, 2, 3, 5, 7, 0xB, 0x10, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    script = {'0D3F': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(6)], '0D01': [rng.choice([0, 1, 2, 3, 4, 5, 0x7FFF, 0x8000, 0xFFFF, 0x8001]) for _ in range(8)],
              '0D1C': [rng.choice([0, 1, 0x100]) for _ in range(2)], '1AE2': [rng.choice([0, 1, 5, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(4)]}
    for stub in ('43D2', '3D66', '406A', '4267', '4416', '4B4C'):
        script[stub] = [rng.choice([0, 0, 0, 1, 0x100]) for _ in range(2)]
    return name, [], bytes(record), ORACLE.with_rows_pointer(ds), rows, bytes(ORACLE.TEAMS_SIZE), bytes(ORACLE.TABLE2_SIZE), script


HELPERS = []


def machine(name, args, rec_, ds, rows, teams, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, b'', teams, script, b'', b'', table2)


def compare(name, args, rec_, ds, rows, teams, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, teams, table2, script)
    try:
        value, calls, r2, d2 = model.rule(name, args, rec_, ds, rows, teams, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['frame'][ORACLE.FRAME_LOW - 1] if name in VALUE_MASK else None
    if got != value or want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; '
                f'record {want["rec"][:32] == r2.ljust(32, bytes(1))[:32]} data segment differs at {changed} stack {want["balanced"]}')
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
                break
    return problems


NAMED = []          # (claim, routine, args, record, data segment, rows, teams, table2, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, teams=None, table2=None, script=None):
    NAMED.append((claim, routine, list(args), rec() if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(ORACLE.TEAMS_SIZE) if teams is None else teams, bytes(ORACLE.TABLE2_SIZE) if table2 is None else table2, script or {}))


def mode(m):
    return bytes([m]) + bytes(ORACLE.TABLE2_SIZE - 1)


named('448C: a stub answers: nothing more (43D2)', '448C', record=rec(b7=3), script={'43D2': [1]})
named('448C: the actor is a goalkeeper: 3977', '448C', record=rec(b7=3), ds=world(1))
named('448C: the oblique run: the aim bytes from the draws, then 35F8', '448C', record=rec(b7=14, b1=0x1C), ds=world(3, CF46=0x05, CF47=0x1A), script={'0D01': [2, 1, 3]})
named('448C: the mode 5 with a step: the aim is the point', '448C', record=rec(b7=14), ds=world(3, D0BB=5, CF51=1))
named('448C: D0B8 clear: 3846', '448C', record=rec(b7=14), ds=world(3, D0B8=0))
named('448C: the reaction chooser says no, the taker is the record: the aim is the point, 4DFF with CF53', '448C', record=rec(b7=14), ds=world(3, D0B8=1, CF53=1, D0A4=14, D0A5=14))
named('4BE5: a goalkeeper actor and a step: nothing', '4BE5', record=rec(b7=14), ds=world(1, CF51=1))
named('4BE5: neither D0B8 nor D0B7: nothing', '4BE5', record=rec(b7=14), ds=world(3, D0B8=0, D0B7=0))
named('4BE5: the kick flag set: the gamble then the point behind: 3070', '4BE5', record=rec(b7=3), ds=world(3, CF54=1, CF46=0x05, CF47=0xE7), script={'0D01': [0x8000]})
named('4BE5: the kick flag clear and the zone near: the events 0x19 / 0x23 / 0x22 and the reset', '4BE5', record=rec(b7=3), ds=world(3, CF54=0), script={'0D01': [0x8000]})


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(600)]
    for _ in range(3000):                                                                     # `4BE5`: the cases that reach the later tests (the gamble, the box, the zone, the events)
        name, args, record, ds, rows, teams, table2, script = random_case(rng, '4BE5')
        ds, record = bytearray(ds), bytearray(record)
        ds[0xD0B8], ds[0xD0B7] = 1, rng.choice([0, 1])
        ds[0xD09F] = rng.choice([2, 3, 5, 11, 13, 14, 20, 22, 1, 12])
        ds[0xCF54] = rng.choice([0, 1, 2])
        if rng.random() < 0.7:
            ds[0xCF4D:0xCF53] = rng.choice([bytes([1, 0, 1, 0, 3, 0]), bytes([0, 0, 0, 0, 5, 0]), bytes([2, 0, 3, 0, 1, 0]), bytes([4, 0, 1, 0, 2, 0]), bytes([5, 0, 0xFA, 0xFF, 1, 0]), bytes(6), bytes([1, 0, 0, 0, 11, 0]), bytes([5, 0, 5, 0, 1, 0])])
        ds[0xCF46] = rng.choice([0, 1, 3, 5, 6, 0xFB, 0xFA, 0xFF])
        ds[0xCF47] = rng.choice([0, 24, 25, 26, 0xE8, 0xE7, 0xE6, 0xFF, 1])
        record[7] = rng.choice([1, 12, 0, 2, 5, 11, 13, 14, 22])
        reach = rows[8 * (record[0xE] + 256 * record[0xF]) + 6] + 12
        record[1] = rng.choice([reach - 1, reach, reach + 1, 27, 28, 29, 0, 1, 256 - reach, 255 - reach, 257 - reach, 0xE3, 0xE4, 0xE5]) & 0xFF
        record[0] = rng.choice([0, 1, 2, 3, 4, 5, 0xFF, 0xFE, 0xFD, 0xFC, 0xFB]) & 0xFF
        script = dict(script)
        script['0D01'] = [rng.choice([0, 0x8000, 0x7FFF, 1]) for _ in range(5)]
        script['1AE2'] = [rng.choice([0, 1, 5, 0xFFFF]) for _ in range(5)]
        script['4B4C'] = [rng.choice([0, 0, 1]) for _ in range(2)]
        script['0D1C'] = [rng.choice([0, 1]) for _ in range(2)]
        cases.append((name, args, bytes(record), bytes(ds), rows, teams, table2, script))
    for _ in range(1500):                                                                     # `448C`: the oblique run, the mode 5, the roles and the takers
        name, args, record, ds, rows, teams, table2, script = random_case(rng, '448C')
        ds, record = bytearray(ds), bytearray(record)
        ds[0xD09F] = rng.choice([2, 3, 5, 11, 13, 14, 20, 22, 1, 12])
        ds[0xCF53] = rng.choice([0, 1])
        ds[0xD0B8] = rng.choice([0, 1, 1])
        ds[0xD0A0] = rng.choice([0, 2, 3, 12, 13])
        ds[0xCF46] = rng.choice([4, 5, 3, 2, 0xFC, 0xFD, 0xFB, 0])
        ds[0xCF47] = rng.choice([20, 21, 22, 0xEC, 0xEB, 0xEA, 0, 5])
        record[7] = rng.choice([1, 12, 0, 2, 5, 11, 13, 14, 22])
        if rng.random() < 0.5:                                                                # not the oblique run, not the mode 5: the roles and the takers
            ds[0xCF46], ds[0xCF47], ds[0xD0BB] = 0, 0, 0
            ds[0xD0B8] = 1
            ds[0xD0A0] = rng.choice([0, 2, 13])
        for spot in (0xD0A2, 0xD0A3, 0xD0A4, 0xD0A5, 0xD0A6):
            ds[spot] = rng.choice([record[7], record[7], 0, 3, (record[7] + 1) & 0xFF])
        script = dict(script)
        for stub in ('43D2', '3D66', '406A', '4267'):
            script[stub] = [0]
        script['4416'] = [rng.choice([0, 1, 0x100])]
        cases.append((name, args, bytes(record), bytes(ds), rows, teams, table2, script))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, teams, table2, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, teams, table2, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, teams, table2, script in NAMED:
        want = machine(routine, args, record, ds, rows, teams, table2, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['frame'][ORACLE.FRAME_LOW - 1] if routine in VALUE_MASK else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T298', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:448C and 4BE5 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T298 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
