#!/usr/bin/env python3
"""T295: the match engine's action chain `0AB9:4AB1`, `40C3`, `4267`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T295/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the three), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment)
    python3 runs/T295/check.py --record      write chain-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't295_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'chain-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '4AB1'): ('seg_0AB9_08.asm', '3305c38ede8ed93ea565b017ae4eb3d8ee33ef3edb55fe961f496d2ab4eb5d04', 45),
    ('0AB9', '40C3'): ('seg_0AB9_07.asm', '0cfe80d0238016181427c2e6c9b55cc83882bd9cc8a09b038ff6e489c8a6185b', 83),
    ('0AB9', '4267'): ('seg_0AB9_07.asm', '6f31d642af525cc0fa581e23b1982e6614f202fd721b9d097a10f398be964bb6', 164),
    ('0AB9', '0000'): ('seg_0AB9_01.asm', '707efc2f4afee17f4b2ef3b2cd224367db5571f45cae0b73c4cff070c6b3ce1f', 15),
    ('0AB9', '1CBB'): ('seg_0AB9_03.asm', '0465ef0b5a5f6ef5d078453c3b06d13cec5b05b8323318116d85d41a4bafbcd2', 12),
    ('0AB9', '1CD6'): ('seg_0AB9_03.asm', 'b3bcbb24a12ade25ae14c0a621e219fc4177194e606b3af19390521dd158c9ec', 11),
    ('0AB9', '1E4E'): ('seg_0AB9_03.asm', '7d20ee29c52ba2366f7ea542669077a45ddd99465efdb84fb063b71315d41a94', 19),
    ('0AB9', '1E9F'): ('seg_0AB9_03.asm', '2b7be0e32a1ca9fe4831edcf13cfe57be63851c60d019abdb117a1d847a78157', 18),
    ('0AB9', '1ECC'): ('seg_0AB9_03.asm', 'f00f5b40150b314d1443261a6f6844dc074aa405259d02adef1a07dec624895c', 35),
    ('0AB9', '1FB6'): ('seg_0AB9_04.asm', 'a9301fc8cd7762b0b8cdb4db5009b117d448b8e5cf7d29137e696679fc024fa8', 13),
    ('0AB9', '1F33'): ('seg_0AB9_03.asm', 'a75fb81ec45da6e20afde38cb537fe3a423b59e055f54909bbb6029395c832f7', 22),
    ('0AB9', '20F5'): ('seg_0AB9_04.asm', 'c701bf3fa03714262c845f29940797d7fe94dd0c25a3f12879f35d3fdfc2ad96', 28),
    ('0AB9', '20C5'): ('seg_0AB9_04.asm', '7161e7b57001d4022b96c4cde02637926d58250d695fd85e1e9eff415611949d', 26),
    ('0AB9', '215D'): ('seg_0AB9_04.asm', 'b5ffe0e91ef72cb2500cdfeb0222c021a38a49f8af841cb0c0f0607b43ef7d22', 59),
    ('0AB9', '1BD6'): ('seg_0AB9_03.asm', '258acf28b2014670ea34f6ea62bc5505ee7d1263ce42fd0ac52558d85ef2ccc0', 39),
    ('0AB9', '1DB7'): ('seg_0AB9_03.asm', '99cbef1b4f2363be649629fdadbfff26ddeb14dc07bffe78aa7d58ab6d59288f', 22),
    ('0AB9', '1D89'): ('seg_0AB9_03.asm', 'c7df8985bd176a237205698a03331f17ff3d28cf0ee9133c8c8f833309627b88', 22),
    ('0AB9', '1E28'): ('seg_0AB9_03.asm', 'd3f1dc0cc4a541557d68fba4fa973f1580ebc8eb17b21bf9741b3614afb4cbfc', 22),
    ('0AB9', '6F6E'): ('seg_0AB9_12.asm', 'eeffe88c26ce65eee1e6289a7a5b6632ae249e661a1b80a2ff988c608468a761', 14),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines
    ('seg_0AB9_08.asm', '4AB1', 'enter 4, 0'),
    ('seg_0AB9_08.asm', '4AB5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4AB8', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_08.asm', '4ABB', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_08.asm', '4ABE', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_08.asm', '4AC3', 'jmp 0x4ac8'),
    ('seg_0AB9_08.asm', '4AC5', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '4AC8', 'mov al, byte ptr [0xcf54]'),
    ('seg_0AB9_08.asm', '4ACB', 'cwde'),
    ('seg_0AB9_08.asm', '4ACC', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4ACE', 'mov al, byte ptr [di + 0xa9c]'),
    ('seg_0AB9_08.asm', '4AD2', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4AD4', 'push ax'),
    ('seg_0AB9_08.asm', '4AD5', 'call far 232A:076D'),
    ('seg_0AB9_08.asm', '4ADA', 'inc ax'),
    ('seg_0AB9_08.asm', '4ADB', 'inc ax'),
    ('seg_0AB9_08.asm', '4ADC', 'push ax'),
    ('seg_0AB9_08.asm', '4ADD', 'call far 24BC:0D3F'),
    ('seg_0AB9_08.asm', '4AE2', 'cwde'),
    ('seg_0AB9_08.asm', '4AE3', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4AE5', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_08.asm', '4AE9', 'cwde'),
    ('seg_0AB9_08.asm', '4AEA', 'pop dx'),
    ('seg_0AB9_08.asm', '4AEB', 'mul dx'),
    ('seg_0AB9_08.asm', '4AED', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_08.asm', '4AF0', 'add byte ptr [bp + di - 3], al'),
    ('seg_0AB9_08.asm', '4AF3', 'cmp word ptr [bp - 4], 2'),
    ('seg_0AB9_08.asm', '4AF7', 'jne 0x4ac5'),
    ('seg_0AB9_08.asm', '4AF9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4AFC', 'push es'),
    ('seg_0AB9_08.asm', '4AFD', 'push di'),
    ('seg_0AB9_08.asm', '4AFE', 'push cs'),
    ('seg_0AB9_08.asm', '4AFF', 'call 0x6f6e'),
    ('seg_0AB9_08.asm', '4B02', 'push word ptr [bp - 2]'),
    ('seg_0AB9_08.asm', '4B05', 'push 6'),
    ('seg_0AB9_08.asm', '4B07', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4B0A', 'push es'),
    ('seg_0AB9_08.asm', '4B0B', 'push di'),
    ('seg_0AB9_08.asm', '4B0C', 'push cs'),
    ('seg_0AB9_08.asm', '4B0D', 'call 0x2625'),
    ('seg_0AB9_08.asm', '4B10', 'leave'),
    ('seg_0AB9_08.asm', '4B11', 'retf 4'),
    ('seg_0AB9_07.asm', '40C3', 'push bp'),
    ('seg_0AB9_07.asm', '40C4', 'mov bp, sp'),
    ('seg_0AB9_07.asm', '40C6', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '40C9', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '40CB', 'push ax'),
    ('seg_0AB9_07.asm', '40CC', 'call 0'),
    ('seg_0AB9_07.asm', '40CF', 'or al, al'),
    ('seg_0AB9_07.asm', '40D1', 'je 0x40d6'),
    ('seg_0AB9_07.asm', '40D3', 'jmp 0x417c'),
    ('seg_0AB9_07.asm', '40D6', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '40D9', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '40DB', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '40DE', 'add di, 0xccef'),
    ('seg_0AB9_07.asm', '40E2', 'push ds'),
    ('seg_0AB9_07.asm', '40E3', 'push di'),
    ('seg_0AB9_07.asm', '40E4', 'push cs'),
    ('seg_0AB9_07.asm', '40E5', 'call 0x3b21'),
    ('seg_0AB9_07.asm', '40E8', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '40ED', 'jne 0x40f8'),
    ('seg_0AB9_07.asm', '40EF', 'push 0x64'),
    ('seg_0AB9_07.asm', '40F1', 'push 5'),
    ('seg_0AB9_07.asm', '40F3', 'call far 1998:0134'),
    ('seg_0AB9_07.asm', '40F8', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '40FD', 'jne 0x412e'),
    ('seg_0AB9_07.asm', '40FF', 'push 6'),
    ('seg_0AB9_07.asm', '4101', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4104', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4108', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '410C', 'push es'),
    ('seg_0AB9_07.asm', '410D', 'push di'),
    ('seg_0AB9_07.asm', '410E', 'push cs'),
    ('seg_0AB9_07.asm', '410F', 'call 0x1bd6'),
    ('seg_0AB9_07.asm', '4112', 'or al, al'),
    ('seg_0AB9_07.asm', '4114', 'je 0x412e'),
    ('seg_0AB9_07.asm', '4116', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4119', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '411D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4121', 'push es'),
    ('seg_0AB9_07.asm', '4122', 'push di'),
    ('seg_0AB9_07.asm', '4123', 'push cs'),
    ('seg_0AB9_07.asm', '4124', 'call 0x6f6e'),
    ('seg_0AB9_07.asm', '4127', 'push 0xe'),
    ('seg_0AB9_07.asm', '4129', 'call 0x1db7'),
    ('seg_0AB9_07.asm', '412C', 'jmp 0x417c'),
    ('seg_0AB9_07.asm', '412E', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '4133', 'je 0x4161'),
    ('seg_0AB9_07.asm', '4135', 'push word ptr [0xcf46]'),
    ('seg_0AB9_07.asm', '4139', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '413C', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4140', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4144', 'push es'),
    ('seg_0AB9_07.asm', '4145', 'push di'),
    ('seg_0AB9_07.asm', '4146', 'push cs'),
    ('seg_0AB9_07.asm', '4147', 'call 0x20f5'),
    ('seg_0AB9_07.asm', '414A', 'or al, al'),
    ('seg_0AB9_07.asm', '414C', 'je 0x4161'),
    ('seg_0AB9_07.asm', '414E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4151', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4155', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4159', 'push es'),
    ('seg_0AB9_07.asm', '415A', 'push di'),
    ('seg_0AB9_07.asm', '415B', 'push cs'),
    ('seg_0AB9_07.asm', '415C', 'call 0x3070'),
    ('seg_0AB9_07.asm', '415F', 'jmp 0x417c'),
    ('seg_0AB9_07.asm', '4161', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4164', 'mov di, word ptr ss:[di + 4]'),
    ('seg_0AB9_07.asm', '4168', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '416C', 'push es'),
    ('seg_0AB9_07.asm', '416D', 'push di'),
    ('seg_0AB9_07.asm', '416E', 'push cs'),
    ('seg_0AB9_07.asm', '416F', 'call 0x4ab1'),
    ('seg_0AB9_07.asm', '4172', 'push 0xe'),
    ('seg_0AB9_07.asm', '4174', 'call 0x1db7'),
    ('seg_0AB9_07.asm', '4177', 'push 0x21'),
    ('seg_0AB9_07.asm', '4179', 'call 0x1db7'),
    ('seg_0AB9_07.asm', '417C', 'leave'),
    ('seg_0AB9_07.asm', '417D', 'ret 2'),
    ('seg_0AB9_07.asm', '4267', 'enter 2, 0'),
    ('seg_0AB9_07.asm', '426B', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '426F', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_07.asm', '4274', 'jne 0x4279'),
    ('seg_0AB9_07.asm', '4276', 'jmp 0x4306'),
    ('seg_0AB9_07.asm', '4279', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '427C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4280', 'push es'),
    ('seg_0AB9_07.asm', '4281', 'push di'),
    ('seg_0AB9_07.asm', '4282', 'push cs'),
    ('seg_0AB9_07.asm', '4283', 'call 0x1fb6'),
    ('seg_0AB9_07.asm', '4286', 'or al, al'),
    ('seg_0AB9_07.asm', '4288', 'jne 0x42a2'),
    ('seg_0AB9_07.asm', '428A', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '428D', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '428F', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '4292', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_07.asm', '4296', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4299', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '429D', 'cmp ax, word ptr es:[di]'),
    ('seg_0AB9_07.asm', '42A0', 'jne 0x4306'),
    ('seg_0AB9_07.asm', '42A2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '42A5', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '42A9', 'push es'),
    ('seg_0AB9_07.asm', '42AA', 'push di'),
    ('seg_0AB9_07.asm', '42AB', 'push cs'),
    ('seg_0AB9_07.asm', '42AC', 'call 0x1e4e'),
    ('seg_0AB9_07.asm', '42AF', 'or al, al'),
    ('seg_0AB9_07.asm', '42B1', 'jne 0x4306'),
    ('seg_0AB9_07.asm', '42B3', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_07.asm', '42B8', 'jne 0x4306'),
    ('seg_0AB9_07.asm', '42BA', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '42BD', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '42BF', 'push ax'),
    ('seg_0AB9_07.asm', '42C0', 'call 0'),
    ('seg_0AB9_07.asm', '42C3', 'or al, al'),
    ('seg_0AB9_07.asm', '42C5', 'jne 0x4306'),
    ('seg_0AB9_07.asm', '42C7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '42CA', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '42CE', 'push es'),
    ('seg_0AB9_07.asm', '42CF', 'push di'),
    ('seg_0AB9_07.asm', '42D0', 'push cs'),
    ('seg_0AB9_07.asm', '42D1', 'call 0x215d'),
    ('seg_0AB9_07.asm', '42D4', 'or al, al'),
    ('seg_0AB9_07.asm', '42D6', 'jne 0x4306'),
    ('seg_0AB9_07.asm', '42D8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '42DB', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '42DF', 'push es'),
    ('seg_0AB9_07.asm', '42E0', 'push di'),
    ('seg_0AB9_07.asm', '42E1', 'push cs'),
    ('seg_0AB9_07.asm', '42E2', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '42E5', 'cwde'),
    ('seg_0AB9_07.asm', '42E6', 'mov dx, ax'),
    ('seg_0AB9_07.asm', '42E8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '42EB', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '42EF', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_07.asm', '42F3', 'cwde'),
    ('seg_0AB9_07.asm', '42F4', 'mul dx'),
    ('seg_0AB9_07.asm', '42F6', 'or ax, ax'),
    ('seg_0AB9_07.asm', '42F8', 'jle 0x4309'),
    ('seg_0AB9_07.asm', '42FA', 'push 6'),
    ('seg_0AB9_07.asm', '42FC', 'push es'),
    ('seg_0AB9_07.asm', '42FD', 'push di'),
    ('seg_0AB9_07.asm', '42FE', 'push cs'),
    ('seg_0AB9_07.asm', '42FF', 'call 0x1bd6'),
    ('seg_0AB9_07.asm', '4302', 'or al, al'),
    ('seg_0AB9_07.asm', '4304', 'jne 0x4309'),
    ('seg_0AB9_07.asm', '4306', 'jmp 0x43cb'),
    ('seg_0AB9_07.asm', '4309', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_07.asm', '430D', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_07.asm', '4312', 'jbe 0x431a'),
    ('seg_0AB9_07.asm', '4314', 'call 0x6dc0'),
    ('seg_0AB9_07.asm', '4317', 'jmp 0x43cb'),
    ('seg_0AB9_07.asm', '431A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '431D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4321', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '4325', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4327', 'push ax'),
    ('seg_0AB9_07.asm', '4328', 'call 0'),
    ('seg_0AB9_07.asm', '432B', 'or al, al'),
    ('seg_0AB9_07.asm', '432D', 'je 0x433f'),
    ('seg_0AB9_07.asm', '432F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4332', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4336', 'push es'),
    ('seg_0AB9_07.asm', '4337', 'push di'),
    ('seg_0AB9_07.asm', '4338', 'push cs'),
    ('seg_0AB9_07.asm', '4339', 'call 0x47f1'),
    ('seg_0AB9_07.asm', '433C', 'jmp 0x43cb'),
    ('seg_0AB9_07.asm', '433F', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '4344', 'je 0x4357'),
    ('seg_0AB9_07.asm', '4346', 'push 0x41'),
    ('seg_0AB9_07.asm', '4348', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '434B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '434F', 'push es'),
    ('seg_0AB9_07.asm', '4350', 'push di'),
    ('seg_0AB9_07.asm', '4351', 'push cs'),
    ('seg_0AB9_07.asm', '4352', 'call 0x1e28'),
    ('seg_0AB9_07.asm', '4355', 'jmp 0x4366'),
    ('seg_0AB9_07.asm', '4357', 'push 0xb'),
    ('seg_0AB9_07.asm', '4359', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '435C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4360', 'push es'),
    ('seg_0AB9_07.asm', '4361', 'push di'),
    ('seg_0AB9_07.asm', '4362', 'push cs'),
    ('seg_0AB9_07.asm', '4363', 'call 0x1e28'),
    ('seg_0AB9_07.asm', '4366', 'push bp'),
    ('seg_0AB9_07.asm', '4367', 'call 0x4180'),
    ('seg_0AB9_07.asm', '436A', 'or al, al'),
    ('seg_0AB9_07.asm', '436C', 'jne 0x43cb'),
    ('seg_0AB9_07.asm', '436E', 'push bp'),
    ('seg_0AB9_07.asm', '436F', 'call 0x4218'),
    ('seg_0AB9_07.asm', '4372', 'or al, al'),
    ('seg_0AB9_07.asm', '4374', 'jne 0x43cb'),
    ('seg_0AB9_07.asm', '4376', 'call 0x3102'),
    ('seg_0AB9_07.asm', '4379', 'or al, al'),
    ('seg_0AB9_07.asm', '437B', 'jne 0x43cb'),
    ('seg_0AB9_07.asm', '437D', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '4380', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '4382', 'push ax'),
    ('seg_0AB9_07.asm', '4383', 'call 0'),
    ('seg_0AB9_07.asm', '4386', 'or al, al'),
    ('seg_0AB9_07.asm', '4388', 'jne 0x43cb'),
    ('seg_0AB9_07.asm', '438A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '438D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4391', 'push es'),
    ('seg_0AB9_07.asm', '4392', 'push di'),
    ('seg_0AB9_07.asm', '4393', 'push cs'),
    ('seg_0AB9_07.asm', '4394', 'call 0x3b21'),
    ('seg_0AB9_07.asm', '4397', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '439C', 'jne 0x43a5'),
    ('seg_0AB9_07.asm', '439E', 'push 0xc'),
    ('seg_0AB9_07.asm', '43A0', 'call 0x1db7'),
    ('seg_0AB9_07.asm', '43A3', 'jmp 0x43cb'),
    ('seg_0AB9_07.asm', '43A5', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_07.asm', '43A8', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '43AA', 'imul di, ax, 0x19'),
    ('seg_0AB9_07.asm', '43AD', 'add di, 0xccef'),
    ('seg_0AB9_07.asm', '43B1', 'push ds'),
    ('seg_0AB9_07.asm', '43B2', 'push di'),
    ('seg_0AB9_07.asm', '43B3', 'push cs'),
    ('seg_0AB9_07.asm', '43B4', 'call 0x1e9f'),
    ('seg_0AB9_07.asm', '43B7', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '43B9', 'shl ax, 1'),
    ('seg_0AB9_07.asm', '43BB', 'push ax'),
    ('seg_0AB9_07.asm', '43BC', 'call 0x1cd6'),
    ('seg_0AB9_07.asm', '43BF', 'cwde'),
    ('seg_0AB9_07.asm', '43C0', 'imul di, ax, 0x28'),
    ('seg_0AB9_07.asm', '43C3', 'pop ax'),
    ('seg_0AB9_07.asm', '43C4', 'add di, ax'),
    ('seg_0AB9_07.asm', '43C6', 'add word ptr [di - 0x2eba], 0xa'),
    ('seg_0AB9_07.asm', '43CB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '43CE', 'leave'),
    ('seg_0AB9_07.asm', '43CF', 'ret 2'),
]
TABLE_RANGES = [(0x0D56, 0x0D58), (0xA338, 0xA33A), (0x0A12, 0x0A14), (0x0A1C, 0x0B1C)]      # SLOT, DIRECTION, the limits of `215D`, the bounds DS:0A9C + a signed byte (`4AB1`)
TABLES_SHA = '52d4a4ff403b55c41ed1216022ebfdf90d955fca3166e19644b1357185736d97'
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
        problems.append('the tables at DS:0D56, A338, 0A12 and 0A1C ... changed')
    if list(raw[:4]) != list(model.SLOT) + list(model.DIRECTION):
        problems.append(f'the model\'s tables differ from the data: {list(raw)}')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {'4267': 0xFF}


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
    ds[0xD0A0] = rng.choice([0, 0, 3, 11, 12, 13, 22])
    ds[0xD0A1] = rng.choice([0, 0, 0, 2, 14])
    ds[0xD0B8] = rng.choice([0, 1, 1, 1])
    ds[0xCF53] = rng.choice([0, 0, 0, 1])
    ds[0xCF54] = rng.choice([0, 0, 1, 2, 0xFF, 3])
    ds[0xD074] = rng.choice([0, 0, 1])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46:0xCF48] = rng.choice([0x0000, 0x1900, 0xE700, 0x1905, 0xE705, 0x1A06, 0x1800, 0xFF00, 0x0101, rng.randrange(65536)]).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b6=rng.choice([0, 1, 1, rng.randrange(256)]), b7=rng.choice([i, i, 1, 11, 12, 13, 22, rng.randrange(25)]), w0e=rng.randrange(16),
            w0=rng.choice([0x0101, 0x0100, 0x0001, 0, ds[0xCF46] + 256 * ds[0xCF47], rng.randrange(65536)]))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[6] = rng.choice([0, 1, 1, rng.randrange(256)])
    record[7] = rng.choice([0, 1, 2, 5, 11, 12, 13, 22, rng.randrange(25)])
    record[0], record[1] = rng.choice([0, 1, 2, 3, 5, 6, 0xFE, 0xFB, 0xFA, 0xF9]), rng.choice([0, 1, 12, 13, 14, 20, 28, 29, 30, 0xFF, 0xF3, 0xE4, 0xE3, 0x1B, 0x1C, 0x1D])
    put(record, 0, w0e=rng.randrange(16))
    if rng.random() < 0.3:
        record[0:2] = bytes(ds[0xCF46:0xCF48])
    if rng.random() < 0.3:
        record[0:2] = bytes(ds[ACT + 25 * ds[0xD09F]:ACT + 25 * ds[0xD09F] + 2])
    rows = bytes(rng.choice([0, 1, 2, 3, 5, 7, 0xB, 0x10, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    script = {'0D3F': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(6)], '0D01': [rng.choice([0, 1, 2, 3, 4, 5, 0x7FFF, 0x8000, 0xFFFF, 0x8001]) for _ in range(6)],
              '1AE2': [rng.choice([0, 1, 5, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(4)], '4180': [rng.choice([0, 0, 1, 0x100]) for _ in range(2)],
              '4218': [rng.choice([0, 0, 1]) for _ in range(2)], '3102': [rng.choice([0, 0, 1]) for _ in range(2)]}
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
    got = want['ax'] & VALUE_MASK[name] if name in VALUE_MASK else None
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


named('4AB1: the two bytes of the word move by the draws, the record is reset, the aim is passed on', '4AB1', record=rec(w0=0x0A05, b7=3), script={'0D01': [4, 2], '0D3F': [1, 0]})
named('40C3: a goalkeeper actor: nothing', '40C3', record=rec(b7=3), ds=world(1))
named('40C3: the kick flag clear and the beaten gamble: the reset and the id 0xE', '40C3', record=rec(b7=3), ds=world(3), script={'0D01': [0x8000]})
named('40C3: the kick flag set and the point behind in the box: 3070', '40C3', record=rec(b7=3), ds=world(3, CF54=1, CF46=0x05, CF47=0xE7))
named('40C3: otherwise the aim and the two ids', '40C3', record=rec(b7=3), ds=world(3), script={'0D01': [3, 5, 5, 5], '1AE2': [0, 0]})
named('4267: D0B8 clear: 0', '4267', record=rec(b7=3), ds=world(3, D0B8=0))
named('4267: the first branch: a chosen mate: 6DC0 and 1', '4267', record=rec(b7=3, b1=0xF0), ds=world(3, D0B8=1, D0A1=2, D0A0=0), script={'0D01': [0], '1AE2': [5]})
for k in (0, 1):
    named(f'4267: the kick flag {k}: the code of 1E28, then the three tests, 3B21 and the id or the score', '4267', record=rec(b7=3, b1=0xF0), ds=world(3, D0B8=1, CF54=k), script={'0D01': [0], '1AE2': [5]})


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(900)]
    for _ in range(1500):                                                                     # `4267`: the cases that pass the first tests and reach the later calls
        name, args, record, ds, rows, teams, table2, script = random_case(rng, '4267')
        ds, record = bytearray(ds), bytearray(record)
        ds[0xD0B8], ds[0xCF53] = 1, 0
        ds[0xD09F] = rng.choice([2, 3, 5, 11, 13, 14, 20, 22, 1, 12])
        record[7] = rng.choice([1, 12, 0, 2, 5, 11, 13, 14, 22])
        if (record[7] < 12) == (ds[0xD09F] < 12) and rng.random() < 0.9:
            record[7] = (record[7] + 12) % 24 or 13
        record[1] = rng.choice([0, 1, 2, 5, 11, 0xF5, 0xFB, 0xFF, 0xF0, 20, 0xEC])
        record[0] = rng.choice([0, 1, 2, 3, 4, 0xFE, 0xFD, 0xFC])
        if rng.random() < 0.7:
            ds[0xCF46:0xCF48] = bytes(record[0:2])
        ds[0xD0A1] = rng.choice([0, 0, 1, 2])
        ds[0xCF54] = rng.choice([0, 1, 2, 0xFF])
        if rng.random() < 0.5:                                                                # the thresholds of `215D`: the reach (the row's role byte + 12), 28, the box limits 2 and 4
            reach = rows[8 * (record[0xE] + 256 * record[0xF]) + 6] + 12
            record[1] = rng.choice([reach - 1, reach, reach + 1, 27, 28, 29, 0, 1, 255 - reach, 256 - reach, 257 - reach, 0xE3, 0xE4, 0xE5]) & 0xFF
            record[0] = rng.choice([0, 1, 2, 3, 4, 5, 0xFF, 0xFE, 0xFD, 0xFC, 0xFB]) & 0xFF
            if rng.random() < 0.7:
                ds[0xCF46:0xCF48] = bytes(record[0:2])
        script = dict(script)
        script['4180'] = [rng.choice([0, 0, 0x100, 1]) for _ in range(2)]
        script['4218'] = [rng.choice([0, 0, 1]) for _ in range(2)]
        script['3102'] = [rng.choice([0, 0, 1]) for _ in range(2)]
        cases.append((name, args, bytes(record), bytes(ds), rows, teams, table2, script))
    for _ in range(500):                                                                      # `40C3`: the kick flag set and the point at the thresholds of the box (|along| 24, 25, 26; |across| 5, 6)
        name, args, record, ds, rows, teams, table2, script = random_case(rng, '40C3')
        ds = bytearray(ds)
        ds[0xCF54] = rng.choice([1, 2, 0xFF])
        ds[0xD09F] = rng.choice([2, 3, 5, 11, 13, 14, 20, 22])
        ds[0xCF46] = rng.choice([0, 1, 4, 5, 6, 0xFB, 0xFA, 0xFF])
        ds[0xCF47] = rng.choice([0, 24, 25, 26, 0xE8, 0xE7, 0xE6, 0xFF, 1])
        cases.append((name, args, record, bytes(ds), rows, teams, table2, script))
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
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & VALUE_MASK[routine] if routine in VALUE_MASK else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T295', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:4AB1, 40C3 and 4267 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T295 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
