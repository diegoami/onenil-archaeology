#!/usr/bin/env python3
"""T274: the match engine's action set-ups `0AB9:2CCD`, `2ED4`, `2EEA`, `2EFE`, `2FAA`, `3070`, `3102`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines'
machine code.

    python3 runs/T274/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the seven), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the value, the calls to the stubs, the record, the data segment)
    python3 runs/T274/check.py --record      write setups-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't274_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'setups-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '2CCD'): ('seg_0AB9_05.asm', '582533cc9395fc0dec5e3fe06faaaadaec8e552345d9169d7ecb26257dec3673', 106),
    ('0AB9', '2ED4'): ('seg_0AB9_05.asm', 'f1ab7335719c602366afcc01958ac6ddc1089e9ad1109ee4ffb01344ae84d554', 13),
    ('0AB9', '2EEA'): ('seg_0AB9_05.asm', '65a71d2f111ee782231b62629fd0c4815488e736262fa255cd43faf3f5ca6d87', 12),
    ('0AB9', '2EFE'): ('seg_0AB9_05.asm', '094d37c1030a823467d7437abc0ea30a38ef2384e20bd70c9d939e2d75f221f9', 82),
    ('0AB9', '2FAA'): ('seg_0AB9_05.asm', '8f90976833d75b390c4c5f4bc477071018d2430527614d189db8e0a25a1bf5a5', 91),
    ('0AB9', '3070'): ('seg_0AB9_05.asm', '04bddba03c0caf6bf0f328e15f533cd99870831b3597e81074a55ac4c70f14d3', 23),
    ('0AB9', '3102'): ('seg_0AB9_05.asm', '77ee76381728272792ffeec005fff2a482ef492a6e94a1024f96ee14c9ab4ad2', 39),
    ('0AB9', '2625'): ('seg_0AB9_04.asm', '59cdc0618b74f05c74725e11c26c995ad7339ee50d2d0e17ae6aa2742460dbfc', 354),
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
    ('0AB9', '1CEC'): ('seg_0AB9_03.asm', '561698f09f828ae52e5594ab72603066d293f101b2914f256866c64c922aafba', 39),
    ('0AB9', '1F5E'): ('seg_0AB9_03.asm', 'fea060affc951bf8fb8c3d4621b4d77617e7aafe3217cda8e8772267d8687890', 29),
}
CITED = [   # (file, address, the listing's text): every instruction of the seven routines
    ('seg_0AB9_05.asm', '2CCD', 'push bp'),
    ('seg_0AB9_05.asm', '2CCE', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2CD0', 'mov al, byte ptr [0xd0a1]'),
    ('seg_0AB9_05.asm', '2CD3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2CD6', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2CDA', 'jne 0x2ceb'),
    ('seg_0AB9_05.asm', '2CDC', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2CE1', 'or al, al'),
    ('seg_0AB9_05.asm', '2CE3', 'je 0x2ceb'),
    ('seg_0AB9_05.asm', '2CE5', 'call 0x6dc0'),
    ('seg_0AB9_05.asm', '2CE8', 'jmp 0x2db0'),
    ('seg_0AB9_05.asm', '2CEB', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2CF0', 'cmp word ptr [bp + 0xa], 2'),
    ('seg_0AB9_05.asm', '2CF4', 'je 0x2d0c'),
    ('seg_0AB9_05.asm', '2CF6', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2CFB', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2CFD', 'push ax'),
    ('seg_0AB9_05.asm', '2CFE', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2D03', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2D05', 'pop dx'),
    ('seg_0AB9_05.asm', '2D06', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '2D08', 'add byte ptr [0xcf46], al'),
    ('seg_0AB9_05.asm', '2D0C', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_05.asm', '2D11', 'jne 0x2d45'),
    ('seg_0AB9_05.asm', '2D13', 'cmp word ptr [bp + 0xa], 2'),
    ('seg_0AB9_05.asm', '2D17', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2D19', 'jne 0x2d1c'),
    ('seg_0AB9_05.asm', '2D1B', 'inc ax'),
    ('seg_0AB9_05.asm', '2D1C', 'cwde'),
    ('seg_0AB9_05.asm', '2D1D', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2D1F', 'mov al, byte ptr [di + 0xa2a]'),
    ('seg_0AB9_05.asm', '2D23', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2D25', 'push ax'),
    ('seg_0AB9_05.asm', '2D26', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2D29', 'push es'),
    ('seg_0AB9_05.asm', '2D2A', 'push di'),
    ('seg_0AB9_05.asm', '2D2B', 'push cs'),
    ('seg_0AB9_05.asm', '2D2C', 'call 0x1bd6'),
    ('seg_0AB9_05.asm', '2D2F', 'or al, al'),
    ('seg_0AB9_05.asm', '2D31', 'jne 0x2d49'),
    ('seg_0AB9_05.asm', '2D33', 'push 4'),
    ('seg_0AB9_05.asm', '2D35', 'call far 24BC:0D1C'),
    ('seg_0AB9_05.asm', '2D3A', 'or al, al'),
    ('seg_0AB9_05.asm', '2D3C', 'jne 0x2d49'),
    ('seg_0AB9_05.asm', '2D3E', 'call 0x1cec'),
    ('seg_0AB9_05.asm', '2D41', 'or al, al'),
    ('seg_0AB9_05.asm', '2D43', 'jne 0x2d49'),
    ('seg_0AB9_05.asm', '2D45', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2D47', 'jmp 0x2d4b'),
    ('seg_0AB9_05.asm', '2D49', 'mov al, 1'),
    ('seg_0AB9_05.asm', '2D4B', 'mov byte ptr [0xd1c9], al'),
    ('seg_0AB9_05.asm', '2D4E', 'push word ptr [0xd34]'),
    ('seg_0AB9_05.asm', '2D52', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2D55', 'push es'),
    ('seg_0AB9_05.asm', '2D56', 'push di'),
    ('seg_0AB9_05.asm', '2D57', 'push cs'),
    ('seg_0AB9_05.asm', '2D58', 'call 0x1f5e'),
    ('seg_0AB9_05.asm', '2D5B', 'push ax'),
    ('seg_0AB9_05.asm', '2D5C', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '2D5F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2D62', 'push es'),
    ('seg_0AB9_05.asm', '2D63', 'push di'),
    ('seg_0AB9_05.asm', '2D64', 'push cs'),
    ('seg_0AB9_05.asm', '2D65', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2D68', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_0AB9_05.asm', '2D6B', 'push ax'),
    ('seg_0AB9_05.asm', '2D6C', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2D6F', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_05.asm', '2D74', 'jne 0x2d87'),
    ('seg_0AB9_05.asm', '2D76', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2D79', 'push es'),
    ('seg_0AB9_05.asm', '2D7A', 'push di'),
    ('seg_0AB9_05.asm', '2D7B', 'push cs'),
    ('seg_0AB9_05.asm', '2D7C', 'call 0x1cbb'),
    ('seg_0AB9_05.asm', '2D7F', 'cwde'),
    ('seg_0AB9_05.asm', '2D80', 'imul di, ax, 0xa'),
    ('seg_0AB9_05.asm', '2D83', 'inc byte ptr [di - 0x2f2b]'),
    ('seg_0AB9_05.asm', '2D87', 'cmp word ptr [bp + 0xa], 2'),
    ('seg_0AB9_05.asm', '2D8B', 'je 0x2dab'),
    ('seg_0AB9_05.asm', '2D8D', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2D92', 'or al, al'),
    ('seg_0AB9_05.asm', '2D94', 'je 0x2d9c'),
    ('seg_0AB9_05.asm', '2D96', 'cmp word ptr [bp + 0xa], 4'),
    ('seg_0AB9_05.asm', '2D9A', 'je 0x2dab'),
    ('seg_0AB9_05.asm', '2D9C', 'push 3'),
    ('seg_0AB9_05.asm', '2D9E', 'call far 24BC:0D1C'),
    ('seg_0AB9_05.asm', '2DA3', 'or al, al'),
    ('seg_0AB9_05.asm', '2DA5', 'jne 0x2dab'),
    ('seg_0AB9_05.asm', '2DA7', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2DA9', 'jmp 0x2dad'),
    ('seg_0AB9_05.asm', '2DAB', 'mov al, 1'),
    ('seg_0AB9_05.asm', '2DAD', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_05.asm', '2DB0', 'leave'),
    ('seg_0AB9_05.asm', '2DB1', 'retf 8'),
    ('seg_0AB9_05.asm', '2ED4', 'push bp'),
    ('seg_0AB9_05.asm', '2ED5', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2ED7', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '2EDA', 'push ax'),
    ('seg_0AB9_05.asm', '2EDB', 'push 1'),
    ('seg_0AB9_05.asm', '2EDD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2EE0', 'push es'),
    ('seg_0AB9_05.asm', '2EE1', 'push di'),
    ('seg_0AB9_05.asm', '2EE2', 'push cs'),
    ('seg_0AB9_05.asm', '2EE3', 'call 0x2ccd'),
    ('seg_0AB9_05.asm', '2EE6', 'leave'),
    ('seg_0AB9_05.asm', '2EE7', 'retf 6'),
    ('seg_0AB9_05.asm', '2EEA', 'push bp'),
    ('seg_0AB9_05.asm', '2EEB', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '2EED', 'push 0x14'),
    ('seg_0AB9_05.asm', '2EEF', 'push 2'),
    ('seg_0AB9_05.asm', '2EF1', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2EF4', 'push es'),
    ('seg_0AB9_05.asm', '2EF5', 'push di'),
    ('seg_0AB9_05.asm', '2EF6', 'push cs'),
    ('seg_0AB9_05.asm', '2EF7', 'call 0x2ccd'),
    ('seg_0AB9_05.asm', '2EFA', 'leave'),
    ('seg_0AB9_05.asm', '2EFB', 'retf 4'),
    ('seg_0AB9_05.asm', '2EFE', 'enter 4, 0'),
    ('seg_0AB9_05.asm', '2F02', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2F07', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_05.asm', '2F0A', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2F0D', 'cmp word ptr [bp + 0xa], 9'),
    ('seg_0AB9_05.asm', '2F11', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2F13', 'jne 0x2f16'),
    ('seg_0AB9_05.asm', '2F15', 'inc ax'),
    ('seg_0AB9_05.asm', '2F16', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_05.asm', '2F19', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_05.asm', '2F1C', 'cwde'),
    ('seg_0AB9_05.asm', '2F1D', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2F1F', 'mov al, byte ptr [di + 0xa38]'),
    ('seg_0AB9_05.asm', '2F23', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2F25', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2F27', 'push dx'),
    ('seg_0AB9_05.asm', '2F28', 'push ax'),
    ('seg_0AB9_05.asm', '2F29', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_05.asm', '2F2C', 'cwde'),
    ('seg_0AB9_05.asm', '2F2D', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2F2F', 'mov al, byte ptr [di + 0xa34]'),
    ('seg_0AB9_05.asm', '2F33', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2F35', 'push ax'),
    ('seg_0AB9_05.asm', '2F36', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_05.asm', '2F39', 'cwde'),
    ('seg_0AB9_05.asm', '2F3A', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2F3C', 'mov al, byte ptr [di + 0xa32]'),
    ('seg_0AB9_05.asm', '2F40', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2F42', 'push ax'),
    ('seg_0AB9_05.asm', '2F43', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2F46', 'push es'),
    ('seg_0AB9_05.asm', '2F47', 'push di'),
    ('seg_0AB9_05.asm', '2F48', 'push cs'),
    ('seg_0AB9_05.asm', '2F49', 'call 0x1ae2'),
    ('seg_0AB9_05.asm', '2F4C', 'pop cx'),
    ('seg_0AB9_05.asm', '2F4D', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2F4F', 'div cx'),
    ('seg_0AB9_05.asm', '2F51', 'push ax'),
    ('seg_0AB9_05.asm', '2F52', 'call far 232A:076D'),
    ('seg_0AB9_05.asm', '2F57', 'cdq'),
    ('seg_0AB9_05.asm', '2F58', 'push dx'),
    ('seg_0AB9_05.asm', '2F59', 'push ax'),
    ('seg_0AB9_05.asm', '2F5A', 'call far 24BC:04C0'),
    ('seg_0AB9_05.asm', '2F5F', 'push dx'),
    ('seg_0AB9_05.asm', '2F60', 'push ax'),
    ('seg_0AB9_05.asm', '2F61', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2F64', 'push es'),
    ('seg_0AB9_05.asm', '2F65', 'push di'),
    ('seg_0AB9_05.asm', '2F66', 'push cs'),
    ('seg_0AB9_05.asm', '2F67', 'call 0x1ecc'),
    ('seg_0AB9_05.asm', '2F6A', 'cwde'),
    ('seg_0AB9_05.asm', '2F6B', 'cdq'),
    ('seg_0AB9_05.asm', '2F6C', 'pop cx'),
    ('seg_0AB9_05.asm', '2F6D', 'pop bx'),
    ('seg_0AB9_05.asm', '2F6E', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2F73', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '2F76', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2F79', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_05.asm', '2F7C', 'cwde'),
    ('seg_0AB9_05.asm', '2F7D', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2F7F', 'mov al, byte ptr [di + 0xa36]'),
    ('seg_0AB9_05.asm', '2F83', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2F85', 'push ax'),
    ('seg_0AB9_05.asm', '2F86', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2F89', 'push es'),
    ('seg_0AB9_05.asm', '2F8A', 'push di'),
    ('seg_0AB9_05.asm', '2F8B', 'push cs'),
    ('seg_0AB9_05.asm', '2F8C', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2F8F', 'mov byte ptr [0xcf54], 1'),
    ('seg_0AB9_05.asm', '2F94', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_05.asm', '2F98', 'je 0x2fa1'),
    ('seg_0AB9_05.asm', '2F9A', 'push 0x17'),
    ('seg_0AB9_05.asm', '2F9C', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2F9F', 'jmp 0x2fa6'),
    ('seg_0AB9_05.asm', '2FA1', 'push 0x18'),
    ('seg_0AB9_05.asm', '2FA3', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2FA6', 'leave'),
    ('seg_0AB9_05.asm', '2FA7', 'retf 6'),
    ('seg_0AB9_05.asm', '2FAA', 'enter 2, 0'),
    ('seg_0AB9_05.asm', '2FAE', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2FB3', 'or al, al'),
    ('seg_0AB9_05.asm', '2FB5', 'jne 0x2fc8'),
    ('seg_0AB9_05.asm', '2FB7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2FBA', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2FBE', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2FC0', 'push ax'),
    ('seg_0AB9_05.asm', '2FC1', 'call 0'),
    ('seg_0AB9_05.asm', '2FC4', 'or al, al'),
    ('seg_0AB9_05.asm', '2FC6', 'je 0x3007'),
    ('seg_0AB9_05.asm', '2FC8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2FCB', 'cmp byte ptr es:[di], 0'),
    ('seg_0AB9_05.asm', '2FCF', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2FD1', 'jle 0x2fd4'),
    ('seg_0AB9_05.asm', '2FD3', 'inc ax'),
    ('seg_0AB9_05.asm', '2FD4', 'cwde'),
    ('seg_0AB9_05.asm', '2FD5', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2FD7', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '2FDB', 'cwde'),
    ('seg_0AB9_05.asm', '2FDC', 'imul ax, ax, 0xc'),
    ('seg_0AB9_05.asm', '2FDF', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_05.asm', '2FE2', 'push 0x28'),
    ('seg_0AB9_05.asm', '2FE4', 'call far 232A:076D'),
    ('seg_0AB9_05.asm', '2FE9', 'mov dx, ax'),
    ('seg_0AB9_05.asm', '2FEB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2FEE', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_05.asm', '2FF3', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2FF5', 'jle 0x2ff8'),
    ('seg_0AB9_05.asm', '2FF7', 'inc ax'),
    ('seg_0AB9_05.asm', '2FF8', 'cwde'),
    ('seg_0AB9_05.asm', '2FF9', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2FFB', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '2FFF', 'cwde'),
    ('seg_0AB9_05.asm', '3000', 'mul dx'),
    ('seg_0AB9_05.asm', '3002', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '3005', 'jmp 0x3046'),
    ('seg_0AB9_05.asm', '3007', 'push 8'),
    ('seg_0AB9_05.asm', '3009', 'call far 232A:076D'),
    ('seg_0AB9_05.asm', '300E', 'inc ax'),
    ('seg_0AB9_05.asm', '300F', 'inc ax'),
    ('seg_0AB9_05.asm', '3010', 'mov dx, ax'),
    ('seg_0AB9_05.asm', '3012', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '3015', 'cmp byte ptr es:[di], 0'),
    ('seg_0AB9_05.asm', '3019', 'mov al, 0'),
    ('seg_0AB9_05.asm', '301B', 'jle 0x301e'),
    ('seg_0AB9_05.asm', '301D', 'inc ax'),
    ('seg_0AB9_05.asm', '301E', 'cwde'),
    ('seg_0AB9_05.asm', '301F', 'mov di, ax'),
    ('seg_0AB9_05.asm', '3021', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '3025', 'cwde'),
    ('seg_0AB9_05.asm', '3026', 'mul dx'),
    ('seg_0AB9_05.asm', '3028', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_05.asm', '302B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '302E', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_05.asm', '3033', 'mov al, 0'),
    ('seg_0AB9_05.asm', '3035', 'jle 0x3038'),
    ('seg_0AB9_05.asm', '3037', 'inc ax'),
    ('seg_0AB9_05.asm', '3038', 'cwde'),
    ('seg_0AB9_05.asm', '3039', 'mov di, ax'),
    ('seg_0AB9_05.asm', '303B', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '303F', 'cwde'),
    ('seg_0AB9_05.asm', '3040', 'imul ax, ax, 0x32'),
    ('seg_0AB9_05.asm', '3043', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '3046', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '3049', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '304C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '304F', 'push es'),
    ('seg_0AB9_05.asm', '3050', 'push di'),
    ('seg_0AB9_05.asm', '3051', 'push cs'),
    ('seg_0AB9_05.asm', '3052', 'call 0x2625'),
    ('seg_0AB9_05.asm', '3055', 'mov byte ptr [0xcf54], 1'),
    ('seg_0AB9_05.asm', '305A', 'cmp word ptr [bp + 0xa], 0xb'),
    ('seg_0AB9_05.asm', '305E', 'jne 0x3067'),
    ('seg_0AB9_05.asm', '3060', 'push 0x16'),
    ('seg_0AB9_05.asm', '3062', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '3065', 'jmp 0x306c'),
    ('seg_0AB9_05.asm', '3067', 'push 0x15'),
    ('seg_0AB9_05.asm', '3069', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '306C', 'leave'),
    ('seg_0AB9_05.asm', '306D', 'retf 6'),
    ('seg_0AB9_05.asm', '3070', 'push bp'),
    ('seg_0AB9_05.asm', '3071', 'mov bp, sp'),
    ('seg_0AB9_05.asm', '3073', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '3078', 'or al, al'),
    ('seg_0AB9_05.asm', '307A', 'je 0x3089'),
    ('seg_0AB9_05.asm', '307C', 'push 0xb'),
    ('seg_0AB9_05.asm', '307E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '3081', 'push es'),
    ('seg_0AB9_05.asm', '3082', 'push di'),
    ('seg_0AB9_05.asm', '3083', 'push cs'),
    ('seg_0AB9_05.asm', '3084', 'call 0x2faa'),
    ('seg_0AB9_05.asm', '3087', 'jmp 0x3094'),
    ('seg_0AB9_05.asm', '3089', 'push 0xb'),
    ('seg_0AB9_05.asm', '308B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '308E', 'push es'),
    ('seg_0AB9_05.asm', '308F', 'push di'),
    ('seg_0AB9_05.asm', '3090', 'push cs'),
    ('seg_0AB9_05.asm', '3091', 'call 0x2efe'),
    ('seg_0AB9_05.asm', '3094', 'leave'),
    ('seg_0AB9_05.asm', '3095', 'retf 4'),
    ('seg_0AB9_05.asm', '3102', 'enter 6, 0'),
    ('seg_0AB9_05.asm', '3106', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_05.asm', '3109', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '310B', 'imul di, ax, 0x19'),
    ('seg_0AB9_05.asm', '310E', 'add di, 0xccef'),
    ('seg_0AB9_05.asm', '3112', 'push ds'),
    ('seg_0AB9_05.asm', '3113', 'pop es'),
    ('seg_0AB9_05.asm', '3114', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_05.asm', '3117', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_05.asm', '311A', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_05.asm', '311E', 'push word ptr es:[di]'),
    ('seg_0AB9_05.asm', '3121', 'push es'),
    ('seg_0AB9_05.asm', '3122', 'push di'),
    ('seg_0AB9_05.asm', '3123', 'push cs'),
    ('seg_0AB9_05.asm', '3124', 'call 0x20f5'),
    ('seg_0AB9_05.asm', '3127', 'or al, al'),
    ('seg_0AB9_05.asm', '3129', 'je 0x313c'),
    ('seg_0AB9_05.asm', '312B', 'push 9'),
    ('seg_0AB9_05.asm', '312D', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_05.asm', '3130', 'push es'),
    ('seg_0AB9_05.asm', '3131', 'push di'),
    ('seg_0AB9_05.asm', '3132', 'push cs'),
    ('seg_0AB9_05.asm', '3133', 'call 0x2faa'),
    ('seg_0AB9_05.asm', '3136', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_05.asm', '313A', 'jmp 0x3150'),
    ('seg_0AB9_05.asm', '313C', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_05.asm', '3141', 'je 0x3150'),
    ('seg_0AB9_05.asm', '3143', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_05.asm', '3146', 'push es'),
    ('seg_0AB9_05.asm', '3147', 'push di'),
    ('seg_0AB9_05.asm', '3148', 'push cs'),
    ('seg_0AB9_05.asm', '3149', 'call 0x4b14'),
    ('seg_0AB9_05.asm', '314C', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_05.asm', '3150', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '3153', 'leave'),
    ('seg_0AB9_05.asm', '3154', 'ret'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0A2A, 0x0A2C), (0x0A32, 0x0A3A)]      # DIRECTION, RATING_ARG, LONG (rating, divisor, mode, floor)
TABLES_SHA = '978464d10151d1380805a32e980a3d74af8ff0fb453668f49fd42e4663d37b6e'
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
        problems.append('the tables at DS:A338, 0A2A and 0A32 changed')
    if list(raw) != list(model.DIRECTION) + list(model.RATING_ARG) + [x for key in ('rating', 'divisor', 'mode', 'floor') for x in model.LONG[key]]:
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
    ds[0xD34:0xD36] = rng.choice([0, 0x0101, 0x0A05, 0xF6FB, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46], ds[0xCF47] = rng.choice([0, 1, 5, 0x10, 0xF0, 0xFB, rng.randrange(256)]), rng.choice([0, 1, 5, 0x10, 0xF0, 0xFB, rng.randrange(256)])
    ds[0xD072:0xD074] = rng.choice([0, 1, 0xFE, 0xFF, rng.randrange(0x200)]).to_bytes(2, 'little')
    ds[0xD0A1] = rng.choice([0, 0, 2, 5, 12])
    ds[0xD0A0] = rng.choice([0, 0, 3, 22, 255])
    ds[0xD0B6] = rng.choice([0, 0, 1])
    ds[0xD0B7] = rng.choice([0, 0, 0, 1])
    ds[0xD0B9] = rng.choice([0, 0, 1])
    ds[0xD0BB] = rng.choice([0, 0, 5, 9])
    ds[0xD09E] = rng.choice([0, 0, 3, 13, 255])
    ds[0xCF54] = rng.choice([0, 1, 1])
    for side in range(2):
        ds[0xD12A + 2 * side:0xD12C + 2 * side] = rng.choice([0, 1, 6, 0x7FFF, 0x8000, rng.randrange(65536)]).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]), w0e=rng.randrange(16))
        if rng.random() < 0.6:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 1, 0xFF, 0x30, 0x80, 0x10, 0x05]), b0=rng.choice([0, 1, 5, 0xFB, 0x11]))
        if rng.random() < 0.5:
            put(ds, ACT + 25 * i, b11=0, b13=rng.choice([0, 0xD, 9]))
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 2, 5, 11, 12, 13, 22, rng.randrange(256)])
    record[0xE], record[0xF] = rng.randrange(16), 0
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 1, 2, 3, 4, 5, 0xB, 0xC, 0xD, rng.randrange(14)])
    args = {'2CCD': [rng.choice([0, 0x14, 0x15, 0x1234, rng.randrange(65536)]), rng.choice([1, 2, 3, 4])], '2ED4': [rng.choice([0, 5, 0x14, 0xFF01, rng.randrange(65536)])],
            '2EFE': [rng.choice([9, 11, 0, 10])], '2FAA': [rng.choice([9, 0xB, 0, 1])]}.get(name, [])
    flags = lambda: rng.choice([0, 1, 0x100, 0x101])
    script = {'1A4C': [flags() for _ in range(4)], '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(16)], '0D3F': [flags() for _ in range(14)],
              '0D1C': [flags() for _ in range(4)], '293A': [rng.choice([0, 0x1234, 0xFFFF])],
              '1AE2': [rng.choice([0, 1, 2, 3, 5, 6, 0x10, 0x30, 0x31, 0xFF, 0x400, 0xFFFF, rng.randrange(65536)]) for _ in range(8)],
              '0D01': [rng.choice([0, 1, 2, 3, 5, 6, 0x1E, 0x1F, 0x8000, 0xFFFF, rng.randrange(65536)]) if rng.random() < 0.5 else rng.randrange(8) for _ in range(14)]}
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), bytes(rows), script


HELPERS = []


def machine(name, args, rec_, ds, rows, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(18), ds, rows, b'', b'', script)


def compare(name, args, rec_, ds, rows, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, script)
    try:
        value, calls, r2, _, d2 = model.rule(name, args, rec_, ds, rows, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['ax'] & 0xFF if name == '3102' else None
    if got != value or want['calls'] != calls or want['rec'] != r2 or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; record {want["rec"] == r2} data segment differs at {changed} '
                f'stack {want["balanced"]}')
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


QUIET = {'1AE2': [30, 30, 30], '0D01': [3, 3, 3, 3], '0D3F': [0, 0, 0, 0], '0D1C': [0, 0]}
named('2CCD: the chosen mate calls 6DC0 when the draw says so', '2CCD', [0x14, 1], rec(b7=2), world(3, D0A1=2), script={'0D3F': [1]})
named('2CCD: the chosen mate and no draw: the set-up goes on', '2CCD', [0x14, 1], rec(b7=2), world(3, D0A1=2), script={**QUIET, '0D3F': [0, 1, 0]})
named('2CCD: the mode 1 moves the point by the two draws and asks 1BD6 with 18', '2CCD', [0x15, 1], rec(b7=2), world(3), script={**QUIET, '0D3F': [1, 0, 0, 0]})
named('2CCD: the mode 2 moves nothing and asks 1BD6 with 20', '2CCD', [0x14, 2], rec(b7=2), world(3), script=QUIET)
named('2CCD: the flag D0B7 stops the three tests', '2CCD', [0x14, 1], rec(b7=2), world(3, D0B7=1), script=QUIET)
named('2CCD: the counter of the record\'s side is raised unless D0B9 is set', '2CCD', [0x14, 1], rec(b7=2), world(3, D0B9=0), script=QUIET)
named('2CCD: with D0B9 set it is not', '2CCD', [0x14, 1], rec(b7=14), world(3, D0B9=1), script=QUIET)
named('2CCD: the mode 4 and a draw of one: the kick flag', '2CCD', [0x14, 4], rec(b7=2), world(3), script={**QUIET, '0D3F': [0, 0, 0, 1]})
named('2ED4: the mode 1 with the id given', '2ED4', [0x16], rec(b7=2), world(3), script=QUIET)
named('2EEA: the mode 2 with the id 0x14', '2EEA', [], rec(b7=2), world(3), script=QUIET)
named('2EFE: the long ball with the mode 11: the rating asked with 19, the floor 20, the id 0x18', '2EFE', [11], rec(b7=2), world(3, x=1, y=2), script={'1AE2': [60, 30], '0D01': [5, 3, 3]})
named('2EFE: the mode 9: the rating asked with 9, the floor 30, the id 0x17', '2EFE', [9], rec(b7=2), world(3, x=1, y=2), script={'1AE2': [60, 30], '0D01': [50, 3, 3]})
named('2FAA: a keeper kicks loosely along the sign of its byte +0 and a draw of 40', '2FAA', [0xB], rec(b7=1, b0=3, b1=5), world(3), script={'0D3F': [0], '0D01': [7, 3, 3], '1AE2': [30]})
named('2FAA: another player with no draw: a draw of 8 plus 2 across and 50 along', '2FAA', [0xB], rec(b7=2, b0=0xFD, b1=0xFB), world(3), script={'0D3F': [0], '0D01': [3, 3, 3], '1AE2': [30]})
named('2FAA: the draw of one takes the keeper branch', '2FAA', [9], rec(b7=2, b0=3, b1=5), world(3), script={'0D3F': [1], '0D01': [7, 3, 3], '1AE2': [30]})
named('3070: a draw of one: 2FAA with the mode 11', '3070', [], rec(b7=2, b0=3, b1=5), world(3), script={'0D3F': [1, 0, 0, 0], '0D01': [7, 3, 3], '1AE2': [30, 30]})
named('3070: no draw: 2EFE with the mode 11', '3070', [], rec(b7=2, b0=3, b1=5), world(3), script={'0D3F': [0, 0, 0, 0], '0D01': [7, 3, 3], '1AE2': [30, 30]})
named('3102: the actor in the box of 20F5: 2FAA with the mode 9 on its record', '3102', [], rec(), actor(world(3), 3, b0=1, b1=0xE0, b7=3, b13=0), script={'0D3F': [0], '0D01': [3, 3, 3], '1AE2': [30]})
named('3102: not in the box and the kick flag CF54 set: 4B14 with its record', '3102', [], rec(), actor(world(3, CF54=1), 3, b0=1, b1=0x05, b7=3), script={})
named('3102: not in the box and CF54 clear: nothing', '3102', [], rec(), actor(world(3, CF54=0), 3, b0=1, b1=0x05, b7=3), script={})


def scenario_case(rng, name):
    """A structured call: the point, the mode and the draws each routine's branches read."""
    index = rng.choice([2, 5, 14, 1, 12, 20])
    ds = world(rng.choice([2, 3, 11, 13, 14]), x=rng.choice([0, 3, 0xFD, 0x20]), y=rng.choice([0, 2, 0xFE, 0x10]), cpu=rng.choice([0, 1, 2, 3]), turn_word=rng.choice([0, 0, 9]))
    ds[0xD34:0xD36] = rng.choice([0, 0x0101, 0x0A05, 0xF6FB, 0x1905]).to_bytes(2, 'little')
    for i in range(1, 23):
        actor(ds, i, b7=i if rng.random() < 0.9 else 0, b0=rng.choice([0, 1, 2, 5, 0xFE, 0xFB, 0x10]), b1=rng.choice([0, 1, 2, 3, 6, 9, 0x19, 0x20, 0x22, 0x23, 0xFE, 0xFB, 0xF7, 0xE7, 0xDE]),
              b11=rng.choice([0, 0, 0, 1]), b13=rng.choice([0, 0, 0xD, 9]), w0e=rng.randrange(8))
    ds[0xD0A1], ds[0xD0A0], ds[0xD0B6], ds[0xD0B7], ds[0xD0B9], ds[0xD0BB], ds[0xD09E], ds[0xD0B8], ds[0xCF54] = (rng.choice([0, 2, 5, index]), rng.choice([0, 0, 255, 4]), rng.choice([0, 0, 1]),
                                                                                                   rng.choice([0, 0, 1]), rng.choice([0, 1]), rng.choice([0, 0, 5, 1, 4]), rng.choice([0, 0, 255, 4]),
                                                                                                   rng.choice([1, 1, 0]), rng.choice([0, 1]))
    lined(ds, rng.choice([0, 5, 0x22]), rng.choice([0, 5, 0x22]))
    ds[0xD12A:0xD12C] = rng.choice([0, 1, 7, 100]).to_bytes(2, 'little')
    ds[0xD12C:0xD12E] = rng.choice([0, 1, 7, 100]).to_bytes(2, 'little')
    record = rec(b7=index, b0=rng.choice([0, 1, 5, 0xFB, 0x80]), b1=rng.choice([0, 1, 5, 0xFB, 0xF0, 0x20]), w0e=rng.randrange(8))
    rows = role_rows(**{f'r{k}': rng.choice([0, 2, 5, 12]) for k in range(8)})
    args = {'2CCD': [rng.choice([0x14, 0x15, 0x1200]), rng.choice([1, 2, 4])], '2ED4': [rng.choice([5, 0x16])], '2EFE': [rng.choice([9, 11])], '2FAA': [rng.choice([9, 0xB])]}.get(name, [])
    if name == '3102' and rng.random() < 0.6:                                                       # the actor in the box of 20F5
        actor(ds, ds[0xD09F], b0=rng.choice([0, 1, 5, 0xFB, 6]), b1=rng.choice([0xE0, 0xE7, 0xE6, 0x19, 0x18, 0x30]))
    script = {'1A4C': [rng.choice([0, 1])], '4F89': [rng.choice([0, 0, 0, 1]) for _ in range(20)], '0D3F': [rng.choice([0, 1]) for _ in range(14)], '0D1C': [rng.choice([0, 1]) for _ in range(4)],
              '293A': [rng.choice([0, 0x55])], '1AE2': [rng.choice([0, 1, 3, 9, 30, 31, 90, 0x1000]) for _ in range(8)], '0D01': [rng.choice([0, 1, 2, 3, 5, 0x20, 0x8000]) for _ in range(14)]}
    return name, args, record, ds, rows, script


def boundary_cases():
    """Structured calls of each routine, and the choices each side of their thresholds."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [scenario_case(rng, name) for _ in range(1200)]
    for mode in (1, 2, 4):                                                                          # 2CCD: the draws, the flags and the modes
        for chosen in (0, 2):
            for draws in ([0, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0], [1, 1, 1, 1], [0, 0, 1, 0]):
                for quiet in (0, 1):
                    for bm in (0, 1):
                        for index in (2, 14):
                            cases.append(('2CCD', [0x14, mode], rec(b7=index), world(3, D0A1=chosen, D0B7=quiet, D0B9=bm), role_rows(), {'0D3F': draws, '0D1C': [1, 0], '1AE2': [30, 30], '0D01': [3, 3, 3]}))
    for rating in (0, 5, 6, 59, 60, 119, 120):                                                       # 2EFE: the rating over its divisor, each side of the floor
        for mode in (9, 11):
            for draw in (0, 19, 20, 21, 29, 30, 31, 0x8000):
                cases.append(('2EFE', [mode], rec(b7=2), world(3, x=1, y=2), role_rows(), {'1AE2': [rating, 30], '0D01': [draw, 3, 3]}))
    for b0 in (0, 1, 0x7F, 0x80, 0xFF):                                                              # 2FAA: the signs of the two bytes
        for b1 in (0, 1, 0x7F, 0x80, 0xFF):
            for b7 in (1, 2, 12):
                for draw in (0, 1):
                    cases.append(('2FAA', [0xB], rec(b7=b7, b0=b0, b1=b1), world(3), role_rows(), {'0D3F': [draw, 0], '0D01': [7, 3, 3], '1AE2': [30]}))
    for along in (0xE7, 0xE8, 0xE6, 0x19, 0x18):                                                    # 3102: the box of 20F5 for the actor, each side of 25 and 5
        for across in (0, 5, 6, 0xFB, 0xFA):
            for actor_index in (3, 14):
                for turn_word in (0, 9):
                    ds = actor(world(actor_index, turn_word=turn_word, CF54=1), actor_index, b0=across, b1=along, b7=actor_index)
                    cases.append(('3102', [], rec(), ds, role_rows(), {'0D3F': [0, 0], '0D01': [3, 3, 3], '1AE2': [30]}))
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
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & 0xFF if routine == '3102' else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T274', 'supersedes': 'setups-r0001.json (its named calls set the data segment through keys that dropped their first hex digit; T280)', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:2CCD, 2ED4, 2EEA, 2EFE, 2FAA, 3070 and 3102 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T274 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
