#!/usr/bin/env python3
"""T277: the match engine's step of a player `0AB9:3977`, `3BCF`, `3D66`, `35F8`: the listing they are run from, the tables they read, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T277/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the four), the tables, the rule against the machine code on the named
                                             calls, on seeded random records, data segments, rows, teams and scripts and on the boundary calls (the value of `3D66`, the calls to the stubs, the record, the data segment)
    python3 runs/T277/check.py --record      write player-step-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't277_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'player-step-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '3977'): ('seg_0AB9_06.asm', 'd82930932e870288a9ffb43c324e7848756321974be99c69999397e80385a269', 209),
    ('0AB9', '3BCF'): ('seg_0AB9_06.asm', '7e97f61902f0e338f37079a61edd22e8b7f4ac47b8a0e60b6ad29f0909844051', 175),
    ('0AB9', '3D66'): ('seg_0AB9_07.asm', '4c5b25da3ba3529f44d383b4fefc64c0aec85876db70d2b6f943b67f66a925a4', 343),
    ('0AB9', '35F8'): ('seg_0AB9_06.asm', 'ca7832faa55f964b84fb84af17c54175492cf9655fcb0541b835ac22e9228fc2', 49),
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
    ('0AB9', '2327'): ('seg_0AB9_04.asm', '75948ab98b5e4d2c9a289dd83d70115764d1e48a4e4315f84344b27ece106992', 205),
    ('0AB9', '24EB'): ('seg_0AB9_04.asm', '27b0074740f6743bdff1043d22abfa006f31638747d0222e9cbfae3525034370', 16),
    ('0AB9', '2505'): ('seg_0AB9_04.asm', '629c28191fe302a2e4a2a58545e3a7f8bf81a763fc305452a243fcefcd3fdc22', 126),
    ('0AB9', '1CA1'): ('seg_0AB9_03.asm', '26401b0164497a58ed32437adf8946a1820406e2204dfff73112f56f0ea94103', 9),
    ('0AB9', '2304'): ('seg_0AB9_04.asm', '2a7ab299d6f9582bf7853e152a4599ba9f69af0566f66192af02179d98c9d24e', 16),
    ('0AB9', '2625'): ('seg_0AB9_04.asm', '59cdc0618b74f05c74725e11c26c995ad7339ee50d2d0e17ae6aa2742460dbfc', 354),
    ('0AB9', '2BC6'): ('seg_0AB9_05.asm', '9ff2d43be725a2e03ce552c4475ef87589ee4d45ce2687281075a6a59f6756d6', 54),
    ('0AB9', '2C3D'): ('seg_0AB9_05.asm', '7483774f46dbdf740bc832fbd3bb51d6328421d670a2fd513220026b27a111d2', 33),
    ('0AB9', '2C84'): ('seg_0AB9_05.asm', '6c40c7109b76f57aa836adad3651081ef07ccffc034ab313ac5cdbe2e758483c', 26),
    ('0AB9', '2E53'): ('seg_0AB9_05.asm', '9318bc7f02eb6d0cba78f0a0f2cb2c897386cc8caa595db7ec9157f36d11a015', 59),
    ('0AB9', '1BD6'): ('seg_0AB9_03.asm', '258acf28b2014670ea34f6ea62bc5505ee7d1263ce42fd0ac52558d85ef2ccc0', 39),
    ('0AB9', '20F5'): ('seg_0AB9_04.asm', 'c701bf3fa03714262c845f29940797d7fe94dd0c25a3f12879f35d3fdfc2ad96', 28),
    ('0AB9', '2129'): ('seg_0AB9_04.asm', '5ae60f3d887fad65ce2b5ffb221956bd5731619f51690ae65a8dc5109824c9a1', 28),
    ('0AB9', '2DB4'): ('seg_0AB9_05.asm', 'e107cab8c97c9ebace2120b73ac8aaa5d1c097c7cbc52573ab3f9ea5bb2fcfc7', 68),
    ('0AB9', '3B21'): ('seg_0AB9_06.asm', '2e407966f317acaf44c60100710bd5cadec4884a620cd4787b5f1ebab07ccfa2', 22),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
    ('26C9', '0A67'): ('seg_26C9_02.asm', '94a7ef4165d590d0174e6e96ec2a7c393006272bc9209df50b06791509905ba7', 97),
    ('0AB9', '2CCD'): ('seg_0AB9_05.asm', '582533cc9395fc0dec5e3fe06faaaadaec8e552345d9169d7ecb26257dec3673', 106),
    ('0AB9', '2ED4'): ('seg_0AB9_05.asm', 'f1ab7335719c602366afcc01958ac6ddc1089e9ad1109ee4ffb01344ae84d554', 13),
    ('0AB9', '2EEA'): ('seg_0AB9_05.asm', '65a71d2f111ee782231b62629fd0c4815488e736262fa255cd43faf3f5ca6d87', 12),
    ('0AB9', '2EFE'): ('seg_0AB9_05.asm', '094d37c1030a823467d7437abc0ea30a38ef2384e20bd70c9d939e2d75f221f9', 82),
    ('0AB9', '2FAA'): ('seg_0AB9_05.asm', '8f90976833d75b390c4c5f4bc477071018d2430527614d189db8e0a25a1bf5a5', 91),
    ('0AB9', '3070'): ('seg_0AB9_05.asm', '04bddba03c0caf6bf0f328e15f533cd99870831b3597e81074a55ac4c70f14d3', 23),
    ('0AB9', '3102'): ('seg_0AB9_05.asm', '77ee76381728272792ffeec005fff2a482ef492a6e94a1024f96ee14c9ab4ad2', 39),
    ('0AB9', '1CEC'): ('seg_0AB9_03.asm', '561698f09f828ae52e5594ab72603066d293f101b2914f256866c64c922aafba', 39),
    ('0AB9', '1A38'): ('seg_0AB9_03.asm', '5b0e7afbfbd915992313ff16006ccfa24affc4dff776a34769f5705697523b7c', 10),
    ('0AB9', '3B5A'): ('seg_0AB9_06.asm', '61d38e41553c2001bfdd4f08ca6a511b8237e27d4023131d9e553036dbc1bb40', 50),
    ('0AB9', '3D37'): ('seg_0AB9_07.asm', 'a6b9139cedc0e70a9a0385914318171cec67ee3b9c8b6e64416e0c9a8295e14c', 23),
    ('0AB9', '1F0C'): ('seg_0AB9_03.asm', '08204c9020c88afa8cf17230ff5424fa5cffa7863d4a5d91f46d44686b7461dc', 18),
    ('0AB9', '215D'): ('seg_0AB9_04.asm', 'b5ffe0e91ef72cb2500cdfeb0222c021a38a49f8af841cb0c0f0607b43ef7d22', 59),
    ('24BC', '0402'): ('seg_24BC_01.asm', '916c6dbc107d804303f51203ab7adc323f602fadbc108b192ba9b77c51d76497', 19),
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines
    ('seg_0AB9_06.asm', '3977', 'push bp'),
    ('seg_0AB9_06.asm', '3978', 'mov bp, sp'),
    ('seg_0AB9_06.asm', '397A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '397D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3981', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3983', 'push ax'),
    ('seg_0AB9_06.asm', '3984', 'call 0'),
    ('seg_0AB9_06.asm', '3987', 'or al, al'),
    ('seg_0AB9_06.asm', '3989', 'je 0x39a2'),
    ('seg_0AB9_06.asm', '398B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '398E', 'push word ptr es:[di + 0xa]'),
    ('seg_0AB9_06.asm', '3992', 'push es'),
    ('seg_0AB9_06.asm', '3993', 'push di'),
    ('seg_0AB9_06.asm', '3994', 'push cs'),
    ('seg_0AB9_06.asm', '3995', 'call 0x1f5e'),
    ('seg_0AB9_06.asm', '3998', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '399B', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_06.asm', '399F', 'jmp 0x3b1d'),
    ('seg_0AB9_06.asm', '39A2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '39A5', 'cmp byte ptr es:[di + 0x13], 9'),
    ('seg_0AB9_06.asm', '39AA', 'je 0x39cd'),
    ('seg_0AB9_06.asm', '39AC', 'cmp byte ptr es:[di + 0x13], 0xb'),
    ('seg_0AB9_06.asm', '39B1', 'je 0x39b6'),
    ('seg_0AB9_06.asm', '39B3', 'jmp 0x3a4d'),
    ('seg_0AB9_06.asm', '39B6', 'push es'),
    ('seg_0AB9_06.asm', '39B7', 'push di'),
    ('seg_0AB9_06.asm', '39B8', 'push cs'),
    ('seg_0AB9_06.asm', '39B9', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '39BC', 'cwde'),
    ('seg_0AB9_06.asm', '39BD', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '39BF', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_06.asm', '39C2', 'cwde'),
    ('seg_0AB9_06.asm', '39C3', 'mul dx'),
    ('seg_0AB9_06.asm', '39C5', 'cmp ax, 0x14'),
    ('seg_0AB9_06.asm', '39C8', 'jg 0x39cd'),
    ('seg_0AB9_06.asm', '39CA', 'jmp 0x3a4d'),
    ('seg_0AB9_06.asm', '39CD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '39D0', 'push es'),
    ('seg_0AB9_06.asm', '39D1', 'push di'),
    ('seg_0AB9_06.asm', '39D2', 'push cs'),
    ('seg_0AB9_06.asm', '39D3', 'call 0x1e4e'),
    ('seg_0AB9_06.asm', '39D6', 'or al, al'),
    ('seg_0AB9_06.asm', '39D8', 'je 0x3a30'),
    ('seg_0AB9_06.asm', '39DA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '39DD', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '39E1', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '39E4', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '39E8', 'add di, ax'),
    ('seg_0AB9_06.asm', '39EA', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_06.asm', '39EE', 'cmp al, 1'),
    ('seg_0AB9_06.asm', '39F0', 'je 0x39fa'),
    ('seg_0AB9_06.asm', '39F2', 'cmp al, 3'),
    ('seg_0AB9_06.asm', '39F4', 'jb 0x3a14'),
    ('seg_0AB9_06.asm', '39F6', 'cmp al, 5'),
    ('seg_0AB9_06.asm', '39F8', 'ja 0x3a14'),
    ('seg_0AB9_06.asm', '39FA', 'call 0x19a0'),
    ('seg_0AB9_06.asm', '39FD', 'mov cx, ax'),
    ('seg_0AB9_06.asm', '39FF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A02', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_06.asm', '3A06', 'cwde'),
    ('seg_0AB9_06.asm', '3A07', 'cdq'),
    ('seg_0AB9_06.asm', '3A08', 'xor ax, dx'),
    ('seg_0AB9_06.asm', '3A0A', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '3A0C', 'add ax, cx'),
    ('seg_0AB9_06.asm', '3A0E', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3A12', 'jmp 0x3a2e'),
    ('seg_0AB9_06.asm', '3A14', 'call 0x19a0'),
    ('seg_0AB9_06.asm', '3A17', 'mov cx, ax'),
    ('seg_0AB9_06.asm', '3A19', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A1C', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_06.asm', '3A20', 'cwde'),
    ('seg_0AB9_06.asm', '3A21', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3A23', 'mov ax, 0x26'),
    ('seg_0AB9_06.asm', '3A26', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '3A28', 'sub ax, cx'),
    ('seg_0AB9_06.asm', '3A2A', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3A2E', 'jmp 0x3a4a'),
    ('seg_0AB9_06.asm', '3A30', 'call 0x19a0'),
    ('seg_0AB9_06.asm', '3A33', 'mov cx, ax'),
    ('seg_0AB9_06.asm', '3A35', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A38', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_06.asm', '3A3C', 'cwde'),
    ('seg_0AB9_06.asm', '3A3D', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3A3F', 'mov ax, 0xffda'),
    ('seg_0AB9_06.asm', '3A42', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '3A44', 'add ax, cx'),
    ('seg_0AB9_06.asm', '3A46', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3A4A', 'jmp 0x3b14'),
    ('seg_0AB9_06.asm', '3A4D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A50', 'push es'),
    ('seg_0AB9_06.asm', '3A51', 'push di'),
    ('seg_0AB9_06.asm', '3A52', 'push cs'),
    ('seg_0AB9_06.asm', '3A53', 'call 0x1e4e'),
    ('seg_0AB9_06.asm', '3A56', 'or al, al'),
    ('seg_0AB9_06.asm', '3A58', 'je 0x3ab3'),
    ('seg_0AB9_06.asm', '3A5A', 'push 0'),
    ('seg_0AB9_06.asm', '3A5C', 'push 0x14'),
    ('seg_0AB9_06.asm', '3A5E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A61', 'push es'),
    ('seg_0AB9_06.asm', '3A62', 'push di'),
    ('seg_0AB9_06.asm', '3A63', 'push cs'),
    ('seg_0AB9_06.asm', '3A64', 'call 0x325f'),
    ('seg_0AB9_06.asm', '3A67', 'push ax'),
    ('seg_0AB9_06.asm', '3A68', 'push 7'),
    ('seg_0AB9_06.asm', '3A6A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A6D', 'push es'),
    ('seg_0AB9_06.asm', '3A6E', 'push di'),
    ('seg_0AB9_06.asm', '3A6F', 'push cs'),
    ('seg_0AB9_06.asm', '3A70', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3A73', 'cwde'),
    ('seg_0AB9_06.asm', '3A74', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3A76', 'shl di, 2'),
    ('seg_0AB9_06.asm', '3A79', 'pop ax'),
    ('seg_0AB9_06.asm', '3A7A', 'add di, ax'),
    ('seg_0AB9_06.asm', '3A7C', 'mov al, byte ptr [di + 0xa77]'),
    ('seg_0AB9_06.asm', '3A80', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3A82', 'xor dx, dx'),
    ('seg_0AB9_06.asm', '3A84', 'push dx'),
    ('seg_0AB9_06.asm', '3A85', 'push ax'),
    ('seg_0AB9_06.asm', '3A86', 'call far 24BC:04C0'),
    ('seg_0AB9_06.asm', '3A8B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3A8E', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3A92', 'push 0x28'),
    ('seg_0AB9_06.asm', '3A94', 'push es'),
    ('seg_0AB9_06.asm', '3A95', 'push di'),
    ('seg_0AB9_06.asm', '3A96', 'push cs'),
    ('seg_0AB9_06.asm', '3A97', 'call 0x2029'),
    ('seg_0AB9_06.asm', '3A9A', 'or al, al'),
    ('seg_0AB9_06.asm', '3A9C', 'je 0x3ab1'),
    ('seg_0AB9_06.asm', '3A9E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AA1', 'push es'),
    ('seg_0AB9_06.asm', '3AA2', 'push di'),
    ('seg_0AB9_06.asm', '3AA3', 'push cs'),
    ('seg_0AB9_06.asm', '3AA4', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '3AA7', 'cwde'),
    ('seg_0AB9_06.asm', '3AA8', 'neg ax'),
    ('seg_0AB9_06.asm', '3AAA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AAD', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3AB1', 'jmp 0x3b14'),
    ('seg_0AB9_06.asm', '3AB3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AB6', 'push es'),
    ('seg_0AB9_06.asm', '3AB7', 'push di'),
    ('seg_0AB9_06.asm', '3AB8', 'push cs'),
    ('seg_0AB9_06.asm', '3AB9', 'call 0x325f'),
    ('seg_0AB9_06.asm', '3ABC', 'push ax'),
    ('seg_0AB9_06.asm', '3ABD', 'push 6'),
    ('seg_0AB9_06.asm', '3ABF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AC2', 'push es'),
    ('seg_0AB9_06.asm', '3AC3', 'push di'),
    ('seg_0AB9_06.asm', '3AC4', 'push cs'),
    ('seg_0AB9_06.asm', '3AC5', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3AC8', 'cwde'),
    ('seg_0AB9_06.asm', '3AC9', 'shl ax, 2'),
    ('seg_0AB9_06.asm', '3ACC', 'push ax'),
    ('seg_0AB9_06.asm', '3ACD', 'push 5'),
    ('seg_0AB9_06.asm', '3ACF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AD2', 'push es'),
    ('seg_0AB9_06.asm', '3AD3', 'push di'),
    ('seg_0AB9_06.asm', '3AD4', 'push cs'),
    ('seg_0AB9_06.asm', '3AD5', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3AD8', 'cwde'),
    ('seg_0AB9_06.asm', '3AD9', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3ADB', 'shl di, 3'),
    ('seg_0AB9_06.asm', '3ADE', 'pop ax'),
    ('seg_0AB9_06.asm', '3ADF', 'add di, ax'),
    ('seg_0AB9_06.asm', '3AE1', 'pop ax'),
    ('seg_0AB9_06.asm', '3AE2', 'add di, ax'),
    ('seg_0AB9_06.asm', '3AE4', 'mov al, byte ptr [di + 0xa67]'),
    ('seg_0AB9_06.asm', '3AE8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3AEB', 'mov byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3AEF', 'add di, 0xd'),
    ('seg_0AB9_06.asm', '3AF3', 'push es'),
    ('seg_0AB9_06.asm', '3AF4', 'push di'),
    ('seg_0AB9_06.asm', '3AF5', 'push 0'),
    ('seg_0AB9_06.asm', '3AF7', 'push 0'),
    ('seg_0AB9_06.asm', '3AF9', 'push 0x2a'),
    ('seg_0AB9_06.asm', '3AFB', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_06.asm', '3AFE', 'cwde'),
    ('seg_0AB9_06.asm', '3AFF', 'cdq'),
    ('seg_0AB9_06.asm', '3B00', 'xor ax, dx'),
    ('seg_0AB9_06.asm', '3B02', 'sub ax, dx'),
    ('seg_0AB9_06.asm', '3B04', 'shl ax, 1'),
    ('seg_0AB9_06.asm', '3B06', 'cdq'),
    ('seg_0AB9_06.asm', '3B07', 'push dx'),
    ('seg_0AB9_06.asm', '3B08', 'push ax'),
    ('seg_0AB9_06.asm', '3B09', 'call far 24BC:04FA'),
    ('seg_0AB9_06.asm', '3B0E', 'push ax'),
    ('seg_0AB9_06.asm', '3B0F', 'call far 24BC:0402'),
    ('seg_0AB9_06.asm', '3B14', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3B17', 'push es'),
    ('seg_0AB9_06.asm', '3B18', 'push di'),
    ('seg_0AB9_06.asm', '3B19', 'push cs'),
    ('seg_0AB9_06.asm', '3B1A', 'call 0x3846'),
    ('seg_0AB9_06.asm', '3B1D', 'leave'),
    ('seg_0AB9_06.asm', '3B1E', 'retf 4'),
    ('seg_0AB9_06.asm', '3BCF', 'enter 4, 0'),
    ('seg_0AB9_06.asm', '3BD3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3BD6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3BDA', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '3BDE', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '3BE1', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '3BE5', 'add di, ax'),
    ('seg_0AB9_06.asm', '3BE7', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_06.asm', '3BEA', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_06.asm', '3BED', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3BF0', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3BF4', 'push es'),
    ('seg_0AB9_06.asm', '3BF5', 'push di'),
    ('seg_0AB9_06.asm', '3BF6', 'push cs'),
    ('seg_0AB9_06.asm', '3BF7', 'call 0x1ecc'),
    ('seg_0AB9_06.asm', '3BFA', 'cwde'),
    ('seg_0AB9_06.asm', '3BFB', 'mov dx, ax'),
    ('seg_0AB9_06.asm', '3BFD', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C00', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C04', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_06.asm', '3C08', 'cwde'),
    ('seg_0AB9_06.asm', '3C09', 'mul dx'),
    ('seg_0AB9_06.asm', '3C0B', 'cmp ax, 0xfff8'),
    ('seg_0AB9_06.asm', '3C0E', 'jl 0x3c18'),
    ('seg_0AB9_06.asm', '3C10', 'call 0x19a0'),
    ('seg_0AB9_06.asm', '3C13', 'cmp ax, 1'),
    ('seg_0AB9_06.asm', '3C16', 'jne 0x3c28'),
    ('seg_0AB9_06.asm', '3C18', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C1B', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C1F', 'push es'),
    ('seg_0AB9_06.asm', '3C20', 'push di'),
    ('seg_0AB9_06.asm', '3C21', 'push cs'),
    ('seg_0AB9_06.asm', '3C22', 'call 0x24eb'),
    ('seg_0AB9_06.asm', '3C25', 'jmp 0x3d33'),
    ('seg_0AB9_06.asm', '3C28', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '3C2B', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_06.asm', '3C2F', 'cmp al, 3'),
    ('seg_0AB9_06.asm', '3C31', 'je 0x3c37'),
    ('seg_0AB9_06.asm', '3C33', 'cmp al, 4'),
    ('seg_0AB9_06.asm', '3C35', 'jne 0x3c70'),
    ('seg_0AB9_06.asm', '3C37', 'push 1'),
    ('seg_0AB9_06.asm', '3C39', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C3C', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C40', 'push es'),
    ('seg_0AB9_06.asm', '3C41', 'push di'),
    ('seg_0AB9_06.asm', '3C42', 'push cs'),
    ('seg_0AB9_06.asm', '3C43', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3C46', 'or al, al'),
    ('seg_0AB9_06.asm', '3C48', 'je 0x3c60'),
    ('seg_0AB9_06.asm', '3C4A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C4D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C51', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3C55', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3C57', 'push ax'),
    ('seg_0AB9_06.asm', '3C58', 'push es'),
    ('seg_0AB9_06.asm', '3C59', 'push di'),
    ('seg_0AB9_06.asm', '3C5A', 'push cs'),
    ('seg_0AB9_06.asm', '3C5B', 'call 0x293a'),
    ('seg_0AB9_06.asm', '3C5E', 'jmp 0x3c6d'),
    ('seg_0AB9_06.asm', '3C60', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C63', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C67', 'push es'),
    ('seg_0AB9_06.asm', '3C68', 'push di'),
    ('seg_0AB9_06.asm', '3C69', 'push cs'),
    ('seg_0AB9_06.asm', '3C6A', 'call 0x24eb'),
    ('seg_0AB9_06.asm', '3C6D', 'jmp 0x3d33'),
    ('seg_0AB9_06.asm', '3C70', 'cmp al, 7'),
    ('seg_0AB9_06.asm', '3C72', 'je 0x3c78'),
    ('seg_0AB9_06.asm', '3C74', 'cmp al, 8'),
    ('seg_0AB9_06.asm', '3C76', 'jne 0x3cbb'),
    ('seg_0AB9_06.asm', '3C78', 'push 1'),
    ('seg_0AB9_06.asm', '3C7A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C7D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C81', 'push es'),
    ('seg_0AB9_06.asm', '3C82', 'push di'),
    ('seg_0AB9_06.asm', '3C83', 'push cs'),
    ('seg_0AB9_06.asm', '3C84', 'call 0x1a4c'),
    ('seg_0AB9_06.asm', '3C87', 'or al, al'),
    ('seg_0AB9_06.asm', '3C89', 'je 0x3cac'),
    ('seg_0AB9_06.asm', '3C8B', 'push 3'),
    ('seg_0AB9_06.asm', '3C8D', 'call far 24BC:0D1C'),
    ('seg_0AB9_06.asm', '3C92', 'or al, al'),
    ('seg_0AB9_06.asm', '3C94', 'jne 0x3cac'),
    ('seg_0AB9_06.asm', '3C96', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3C99', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3C9D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3CA1', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3CA3', 'push ax'),
    ('seg_0AB9_06.asm', '3CA4', 'push es'),
    ('seg_0AB9_06.asm', '3CA5', 'push di'),
    ('seg_0AB9_06.asm', '3CA6', 'push cs'),
    ('seg_0AB9_06.asm', '3CA7', 'call 0x293a'),
    ('seg_0AB9_06.asm', '3CAA', 'jmp 0x3cb9'),
    ('seg_0AB9_06.asm', '3CAC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3CAF', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3CB3', 'push es'),
    ('seg_0AB9_06.asm', '3CB4', 'push di'),
    ('seg_0AB9_06.asm', '3CB5', 'push cs'),
    ('seg_0AB9_06.asm', '3CB6', 'call 0x24eb'),
    ('seg_0AB9_06.asm', '3CB9', 'jmp 0x3d33'),
    ('seg_0AB9_06.asm', '3CBB', 'cmp al, 0xa'),
    ('seg_0AB9_06.asm', '3CBD', 'je 0x3cc3'),
    ('seg_0AB9_06.asm', '3CBF', 'cmp al, 0xb'),
    ('seg_0AB9_06.asm', '3CC1', 'jne 0x3cd9'),
    ('seg_0AB9_06.asm', '3CC3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3CC6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3CCA', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3CCE', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3CD0', 'push ax'),
    ('seg_0AB9_06.asm', '3CD1', 'push es'),
    ('seg_0AB9_06.asm', '3CD2', 'push di'),
    ('seg_0AB9_06.asm', '3CD3', 'push cs'),
    ('seg_0AB9_06.asm', '3CD4', 'call 0x293a'),
    ('seg_0AB9_06.asm', '3CD7', 'jmp 0x3d33'),
    ('seg_0AB9_06.asm', '3CD9', 'cmp al, 0xd'),
    ('seg_0AB9_06.asm', '3CDB', 'je 0x3ce1'),
    ('seg_0AB9_06.asm', '3CDD', 'cmp al, 0xc'),
    ('seg_0AB9_06.asm', '3CDF', 'jne 0x3d26'),
    ('seg_0AB9_06.asm', '3CE1', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_06.asm', '3CE4', 'cmp byte ptr es:[di + 6], 0xc'),
    ('seg_0AB9_06.asm', '3CE9', 'mov al, 0'),
    ('seg_0AB9_06.asm', '3CEB', 'jne 0x3cee'),
    ('seg_0AB9_06.asm', '3CED', 'inc ax'),
    ('seg_0AB9_06.asm', '3CEE', 'cwde'),
    ('seg_0AB9_06.asm', '3CEF', 'mov di, ax'),
    ('seg_0AB9_06.asm', '3CF1', 'mov al, byte ptr [di + 0xa80]'),
    ('seg_0AB9_06.asm', '3CF5', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3CF7', 'push ax'),
    ('seg_0AB9_06.asm', '3CF8', 'call far 24BC:0D1C'),
    ('seg_0AB9_06.asm', '3CFD', 'or al, al'),
    ('seg_0AB9_06.asm', '3CFF', 'je 0x3d10'),
    ('seg_0AB9_06.asm', '3D01', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3D04', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3D08', 'push es'),
    ('seg_0AB9_06.asm', '3D09', 'push di'),
    ('seg_0AB9_06.asm', '3D0A', 'push cs'),
    ('seg_0AB9_06.asm', '3D0B', 'call 0x24eb'),
    ('seg_0AB9_06.asm', '3D0E', 'jmp 0x3d24'),
    ('seg_0AB9_06.asm', '3D10', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3D13', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3D17', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_06.asm', '3D1B', 'xor ah, ah'),
    ('seg_0AB9_06.asm', '3D1D', 'push ax'),
    ('seg_0AB9_06.asm', '3D1E', 'push es'),
    ('seg_0AB9_06.asm', '3D1F', 'push di'),
    ('seg_0AB9_06.asm', '3D20', 'push cs'),
    ('seg_0AB9_06.asm', '3D21', 'call 0x293a'),
    ('seg_0AB9_06.asm', '3D24', 'jmp 0x3d33'),
    ('seg_0AB9_06.asm', '3D26', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_06.asm', '3D29', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_06.asm', '3D2D', 'push es'),
    ('seg_0AB9_06.asm', '3D2E', 'push di'),
    ('seg_0AB9_06.asm', '3D2F', 'push cs'),
    ('seg_0AB9_06.asm', '3D30', 'call 0x24eb'),
    ('seg_0AB9_06.asm', '3D33', 'leave'),
    ('seg_0AB9_06.asm', '3D34', 'ret 2'),
    ('seg_0AB9_07.asm', '3D66', 'enter 4, 0'),
    ('seg_0AB9_07.asm', '3D6A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3D6D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3D71', 'push es'),
    ('seg_0AB9_07.asm', '3D72', 'push di'),
    ('seg_0AB9_07.asm', '3D73', 'push cs'),
    ('seg_0AB9_07.asm', '3D74', 'call 0x1f0c'),
    ('seg_0AB9_07.asm', '3D77', 'or al, al'),
    ('seg_0AB9_07.asm', '3D79', 'jne 0x3d7e'),
    ('seg_0AB9_07.asm', '3D7B', 'jmp 0x405f'),
    ('seg_0AB9_07.asm', '3D7E', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_07.asm', '3D82', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3D85', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3D89', 'push es'),
    ('seg_0AB9_07.asm', '3D8A', 'push di'),
    ('seg_0AB9_07.asm', '3D8B', 'push cs'),
    ('seg_0AB9_07.asm', '3D8C', 'call 0x35f8'),
    ('seg_0AB9_07.asm', '3D8F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3D92', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3D96', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_07.asm', '3D9A', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3D9C', 'push ax'),
    ('seg_0AB9_07.asm', '3D9D', 'call 0'),
    ('seg_0AB9_07.asm', '3DA0', 'or al, al'),
    ('seg_0AB9_07.asm', '3DA2', 'je 0x3e05'),
    ('seg_0AB9_07.asm', '3DA4', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3DA7', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3DAB', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_07.asm', '3DAF', 'cwde'),
    ('seg_0AB9_07.asm', '3DB0', 'cdq'),
    ('seg_0AB9_07.asm', '3DB1', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '3DB3', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '3DB5', 'cmp ax, 0x1a'),
    ('seg_0AB9_07.asm', '3DB8', 'jne 0x3dc2'),
    ('seg_0AB9_07.asm', '3DBA', 'push es'),
    ('seg_0AB9_07.asm', '3DBB', 'push di'),
    ('seg_0AB9_07.asm', '3DBC', 'push cs'),
    ('seg_0AB9_07.asm', '3DBD', 'call 0x2c84'),
    ('seg_0AB9_07.asm', '3DC0', 'jmp 0x3e02'),
    ('seg_0AB9_07.asm', '3DC2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3DC5', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3DC9', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_07.asm', '3DCD', 'cwde'),
    ('seg_0AB9_07.asm', '3DCE', 'cdq'),
    ('seg_0AB9_07.asm', '3DCF', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '3DD1', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '3DD3', 'cmp ax, 0x1a'),
    ('seg_0AB9_07.asm', '3DD6', 'je 0x3e02'),
    ('seg_0AB9_07.asm', '3DD8', 'push es'),
    ('seg_0AB9_07.asm', '3DD9', 'push di'),
    ('seg_0AB9_07.asm', '3DDA', 'push cs'),
    ('seg_0AB9_07.asm', '3DDB', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '3DDE', 'cwde'),
    ('seg_0AB9_07.asm', '3DDF', 'imul ax, ax, -0x1a'),
    ('seg_0AB9_07.asm', '3DE2', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3DE5', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3DE9', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_07.asm', '3DED', 'push 9'),
    ('seg_0AB9_07.asm', '3DEF', 'call far 232A:076D'),
    ('seg_0AB9_07.asm', '3DF4', 'add ax, 0xfffb'),
    ('seg_0AB9_07.asm', '3DF7', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3DFA', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3DFE', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_07.asm', '3E02', 'jmp 0x405d'),
    ('seg_0AB9_07.asm', '3E05', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E08', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E0C', 'push es'),
    ('seg_0AB9_07.asm', '3E0D', 'push di'),
    ('seg_0AB9_07.asm', '3E0E', 'push cs'),
    ('seg_0AB9_07.asm', '3E0F', 'call 0x32da'),
    ('seg_0AB9_07.asm', '3E12', 'call 0x3098'),
    ('seg_0AB9_07.asm', '3E15', 'or al, al'),
    ('seg_0AB9_07.asm', '3E17', 'jne 0x3e1c'),
    ('seg_0AB9_07.asm', '3E19', 'jmp 0x3eb3'),
    ('seg_0AB9_07.asm', '3E1C', 'push word ptr [0xd34]'),
    ('seg_0AB9_07.asm', '3E20', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E23', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E27', 'push es'),
    ('seg_0AB9_07.asm', '3E28', 'push di'),
    ('seg_0AB9_07.asm', '3E29', 'push cs'),
    ('seg_0AB9_07.asm', '3E2A', 'call 0x1f5e'),
    ('seg_0AB9_07.asm', '3E2D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E30', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E34', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_07.asm', '3E38', 'push bp'),
    ('seg_0AB9_07.asm', '3E39', 'call 0x3d37'),
    ('seg_0AB9_07.asm', '3E3C', 'or al, al'),
    ('seg_0AB9_07.asm', '3E3E', 'jne 0x3e7f'),
    ('seg_0AB9_07.asm', '3E40', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E43', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E47', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_07.asm', '3E4A', 'cwde'),
    ('seg_0AB9_07.asm', '3E4B', 'cdq'),
    ('seg_0AB9_07.asm', '3E4C', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '3E4E', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '3E50', 'cmp ax, 2'),
    ('seg_0AB9_07.asm', '3E53', 'jge 0x3ea4'),
    ('seg_0AB9_07.asm', '3E55', 'call 0x19a0'),
    ('seg_0AB9_07.asm', '3E58', 'add ax, 0x14'),
    ('seg_0AB9_07.asm', '3E5B', 'push ax'),
    ('seg_0AB9_07.asm', '3E5C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E5F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E63', 'push es'),
    ('seg_0AB9_07.asm', '3E64', 'push di'),
    ('seg_0AB9_07.asm', '3E65', 'push cs'),
    ('seg_0AB9_07.asm', '3E66', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '3E69', 'cwde'),
    ('seg_0AB9_07.asm', '3E6A', 'mov dx, ax'),
    ('seg_0AB9_07.asm', '3E6C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E6F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E73', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_07.asm', '3E77', 'cwde'),
    ('seg_0AB9_07.asm', '3E78', 'mul dx'),
    ('seg_0AB9_07.asm', '3E7A', 'pop dx'),
    ('seg_0AB9_07.asm', '3E7B', 'cmp ax, dx'),
    ('seg_0AB9_07.asm', '3E7D', 'jle 0x3ea4'),
    ('seg_0AB9_07.asm', '3E7F', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3E84', 'je 0x3e95'),
    ('seg_0AB9_07.asm', '3E86', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E89', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E8D', 'push es'),
    ('seg_0AB9_07.asm', '3E8E', 'push di'),
    ('seg_0AB9_07.asm', '3E8F', 'push cs'),
    ('seg_0AB9_07.asm', '3E90', 'call 0x2eea'),
    ('seg_0AB9_07.asm', '3E93', 'jmp 0x3ea4'),
    ('seg_0AB9_07.asm', '3E95', 'push 0x11'),
    ('seg_0AB9_07.asm', '3E97', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3E9A', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3E9E', 'push es'),
    ('seg_0AB9_07.asm', '3E9F', 'push di'),
    ('seg_0AB9_07.asm', '3EA0', 'push cs'),
    ('seg_0AB9_07.asm', '3EA1', 'call 0x2ed4'),
    ('seg_0AB9_07.asm', '3EA4', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3EA9', 'je 0x3eb0'),
    ('seg_0AB9_07.asm', '3EAB', 'mov byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3EB0', 'jmp 0x405d'),
    ('seg_0AB9_07.asm', '3EB3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3EB6', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3EBA', 'push es'),
    ('seg_0AB9_07.asm', '3EBB', 'push di'),
    ('seg_0AB9_07.asm', '3EBC', 'push cs'),
    ('seg_0AB9_07.asm', '3EBD', 'call 0x215d'),
    ('seg_0AB9_07.asm', '3EC0', 'or al, al'),
    ('seg_0AB9_07.asm', '3EC2', 'jne 0x3ec7'),
    ('seg_0AB9_07.asm', '3EC4', 'jmp 0x3f8a'),
    ('seg_0AB9_07.asm', '3EC7', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3ECC', 'jne 0x3f05'),
    ('seg_0AB9_07.asm', '3ECE', 'push bp'),
    ('seg_0AB9_07.asm', '3ECF', 'call 0x3d37'),
    ('seg_0AB9_07.asm', '3ED2', 'or al, al'),
    ('seg_0AB9_07.asm', '3ED4', 'jne 0x3f05'),
    ('seg_0AB9_07.asm', '3ED6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3ED9', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3EDD', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_07.asm', '3EE1', 'shl ax, 3'),
    ('seg_0AB9_07.asm', '3EE4', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_07.asm', '3EE8', 'add di, ax'),
    ('seg_0AB9_07.asm', '3EEA', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_07.asm', '3EEE', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3EF0', 'mov di, ax'),
    ('seg_0AB9_07.asm', '3EF2', 'mov al, byte ptr [di + 0xa81]'),
    ('seg_0AB9_07.asm', '3EF6', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3EF8', 'push ax'),
    ('seg_0AB9_07.asm', '3EF9', 'call far 24BC:0D1C'),
    ('seg_0AB9_07.asm', '3EFE', 'or al, al'),
    ('seg_0AB9_07.asm', '3F00', 'jne 0x3f05'),
    ('seg_0AB9_07.asm', '3F02', 'jmp 0x3f8a'),
    ('seg_0AB9_07.asm', '3F05', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3F0A', 'je 0x3f6c'),
    ('seg_0AB9_07.asm', '3F0C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F0F', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F13', 'push word ptr es:[di]'),
    ('seg_0AB9_07.asm', '3F16', 'push es'),
    ('seg_0AB9_07.asm', '3F17', 'push di'),
    ('seg_0AB9_07.asm', '3F18', 'push cs'),
    ('seg_0AB9_07.asm', '3F19', 'call 0x2129'),
    ('seg_0AB9_07.asm', '3F1C', 'or al, al'),
    ('seg_0AB9_07.asm', '3F1E', 'je 0x3f2f'),
    ('seg_0AB9_07.asm', '3F20', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F23', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F27', 'push es'),
    ('seg_0AB9_07.asm', '3F28', 'push di'),
    ('seg_0AB9_07.asm', '3F29', 'push cs'),
    ('seg_0AB9_07.asm', '3F2A', 'call 0x2eea'),
    ('seg_0AB9_07.asm', '3F2D', 'jmp 0x3f6a'),
    ('seg_0AB9_07.asm', '3F2F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F32', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F36', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_07.asm', '3F3A', 'shl ax, 3'),
    ('seg_0AB9_07.asm', '3F3D', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_07.asm', '3F41', 'add di, ax'),
    ('seg_0AB9_07.asm', '3F43', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_07.asm', '3F47', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3F49', 'mov di, ax'),
    ('seg_0AB9_07.asm', '3F4B', 'mov al, byte ptr [di + 0xa81]'),
    ('seg_0AB9_07.asm', '3F4F', 'xor ah, ah'),
    ('seg_0AB9_07.asm', '3F51', 'push ax'),
    ('seg_0AB9_07.asm', '3F52', 'call far 24BC:0D1C'),
    ('seg_0AB9_07.asm', '3F57', 'or al, al'),
    ('seg_0AB9_07.asm', '3F59', 'je 0x3f6a'),
    ('seg_0AB9_07.asm', '3F5B', 'push 0x12'),
    ('seg_0AB9_07.asm', '3F5D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F60', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F64', 'push es'),
    ('seg_0AB9_07.asm', '3F65', 'push di'),
    ('seg_0AB9_07.asm', '3F66', 'push cs'),
    ('seg_0AB9_07.asm', '3F67', 'call 0x2ed4'),
    ('seg_0AB9_07.asm', '3F6A', 'jmp 0x3f7b'),
    ('seg_0AB9_07.asm', '3F6C', 'push 0x11'),
    ('seg_0AB9_07.asm', '3F6E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F71', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F75', 'push es'),
    ('seg_0AB9_07.asm', '3F76', 'push di'),
    ('seg_0AB9_07.asm', '3F77', 'push cs'),
    ('seg_0AB9_07.asm', '3F78', 'call 0x2ed4'),
    ('seg_0AB9_07.asm', '3F7B', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3F80', 'je 0x3f87'),
    ('seg_0AB9_07.asm', '3F82', 'mov byte ptr [0xcf54], 0'),
    ('seg_0AB9_07.asm', '3F87', 'jmp 0x405d'),
    ('seg_0AB9_07.asm', '3F8A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F8D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3F91', 'push es'),
    ('seg_0AB9_07.asm', '3F92', 'push di'),
    ('seg_0AB9_07.asm', '3F93', 'push cs'),
    ('seg_0AB9_07.asm', '3F94', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '3F97', 'cwde'),
    ('seg_0AB9_07.asm', '3F98', 'mov dx, ax'),
    ('seg_0AB9_07.asm', '3F9A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3F9D', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3FA1', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_07.asm', '3FA5', 'cwde'),
    ('seg_0AB9_07.asm', '3FA6', 'mul dx'),
    ('seg_0AB9_07.asm', '3FA8', 'cmp ax, 0xffec'),
    ('seg_0AB9_07.asm', '3FAB', 'jge 0x3fd3'),
    ('seg_0AB9_07.asm', '3FAD', 'push 4'),
    ('seg_0AB9_07.asm', '3FAF', 'call far 24BC:0D1C'),
    ('seg_0AB9_07.asm', '3FB4', 'or al, al'),
    ('seg_0AB9_07.asm', '3FB6', 'je 0x3fc9'),
    ('seg_0AB9_07.asm', '3FB8', 'push 9'),
    ('seg_0AB9_07.asm', '3FBA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3FBD', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3FC1', 'push es'),
    ('seg_0AB9_07.asm', '3FC2', 'push di'),
    ('seg_0AB9_07.asm', '3FC3', 'push cs'),
    ('seg_0AB9_07.asm', '3FC4', 'call 0x2efe'),
    ('seg_0AB9_07.asm', '3FC7', 'jmp 0x3fd0'),
    ('seg_0AB9_07.asm', '3FC9', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3FCC', 'push di'),
    ('seg_0AB9_07.asm', '3FCD', 'call 0x3bcf'),
    ('seg_0AB9_07.asm', '3FD0', 'jmp 0x405d'),
    ('seg_0AB9_07.asm', '3FD3', 'call 0x19a0'),
    ('seg_0AB9_07.asm', '3FD6', 'add ax, 0x14'),
    ('seg_0AB9_07.asm', '3FD9', 'push ax'),
    ('seg_0AB9_07.asm', '3FDA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3FDD', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3FE1', 'push es'),
    ('seg_0AB9_07.asm', '3FE2', 'push di'),
    ('seg_0AB9_07.asm', '3FE3', 'push cs'),
    ('seg_0AB9_07.asm', '3FE4', 'call 0x1ecc'),
    ('seg_0AB9_07.asm', '3FE7', 'cwde'),
    ('seg_0AB9_07.asm', '3FE8', 'mov dx, ax'),
    ('seg_0AB9_07.asm', '3FEA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '3FED', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '3FF1', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_07.asm', '3FF5', 'cwde'),
    ('seg_0AB9_07.asm', '3FF6', 'mul dx'),
    ('seg_0AB9_07.asm', '3FF8', 'pop dx'),
    ('seg_0AB9_07.asm', '3FF9', 'cmp ax, dx'),
    ('seg_0AB9_07.asm', '3FFB', 'jle 0x4013'),
    ('seg_0AB9_07.asm', '3FFD', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_07.asm', '4000', 'cwde'),
    ('seg_0AB9_07.asm', '4001', 'cdq'),
    ('seg_0AB9_07.asm', '4002', 'xor ax, dx'),
    ('seg_0AB9_07.asm', '4004', 'sub ax, dx'),
    ('seg_0AB9_07.asm', '4006', 'cmp ax, 3'),
    ('seg_0AB9_07.asm', '4009', 'jle 0x4013'),
    ('seg_0AB9_07.asm', '400B', 'push es'),
    ('seg_0AB9_07.asm', '400C', 'push di'),
    ('seg_0AB9_07.asm', '400D', 'push cs'),
    ('seg_0AB9_07.asm', '400E', 'call 0x2e53'),
    ('seg_0AB9_07.asm', '4011', 'jmp 0x405d'),
    ('seg_0AB9_07.asm', '4013', 'push 2'),
    ('seg_0AB9_07.asm', '4015', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4018', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '401C', 'push es'),
    ('seg_0AB9_07.asm', '401D', 'push di'),
    ('seg_0AB9_07.asm', '401E', 'push cs'),
    ('seg_0AB9_07.asm', '401F', 'call 0x1a4c'),
    ('seg_0AB9_07.asm', '4022', 'or al, al'),
    ('seg_0AB9_07.asm', '4024', 'je 0x402f'),
    ('seg_0AB9_07.asm', '4026', 'call far 24BC:0D3F'),
    ('seg_0AB9_07.asm', '402B', 'or al, al'),
    ('seg_0AB9_07.asm', '402D', 'jne 0x4056'),
    ('seg_0AB9_07.asm', '402F', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4032', 'les di, ptr ss:[di + 6]'),
    ('seg_0AB9_07.asm', '4036', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_07.asm', '403B', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_07.asm', '403F', 'add di, ax'),
    ('seg_0AB9_07.asm', '4041', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_07.asm', '4045', 'cwde'),
    ('seg_0AB9_07.asm', '4046', 'cdq'),
    ('seg_0AB9_07.asm', '4047', 'mov cx, 2'),
    ('seg_0AB9_07.asm', '404A', 'idiv cx'),
    ('seg_0AB9_07.asm', '404C', 'push ax'),
    ('seg_0AB9_07.asm', '404D', 'call far 24BC:0D1C'),
    ('seg_0AB9_07.asm', '4052', 'or al, al'),
    ('seg_0AB9_07.asm', '4054', 'je 0x405d'),
    ('seg_0AB9_07.asm', '4056', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_07.asm', '4059', 'push di'),
    ('seg_0AB9_07.asm', '405A', 'call 0x3bcf'),
    ('seg_0AB9_07.asm', '405D', 'jmp 0x4063'),
    ('seg_0AB9_07.asm', '405F', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_07.asm', '4063', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_07.asm', '4066', 'leave'),
    ('seg_0AB9_07.asm', '4067', 'ret 2'),
    ('seg_0AB9_06.asm', '35F8', 'enter 2, 0'),
    ('seg_0AB9_06.asm', '35FC', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '35FF', 'push es'),
    ('seg_0AB9_06.asm', '3600', 'push di'),
    ('seg_0AB9_06.asm', '3601', 'push cs'),
    ('seg_0AB9_06.asm', '3602', 'call 0x1e4e'),
    ('seg_0AB9_06.asm', '3605', 'or al, al'),
    ('seg_0AB9_06.asm', '3607', 'je 0x363c'),
    ('seg_0AB9_06.asm', '3609', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '360C', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_06.asm', '3610', 'shl ax, 3'),
    ('seg_0AB9_06.asm', '3613', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_06.asm', '3617', 'add di, ax'),
    ('seg_0AB9_06.asm', '3619', 'cmp byte ptr es:[di + 6], 4'),
    ('seg_0AB9_06.asm', '361E', 'ja 0x362f'),
    ('seg_0AB9_06.asm', '3620', 'push 0'),
    ('seg_0AB9_06.asm', '3622', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3625', 'push es'),
    ('seg_0AB9_06.asm', '3626', 'push di'),
    ('seg_0AB9_06.asm', '3627', 'push cs'),
    ('seg_0AB9_06.asm', '3628', 'call 0x1fd3'),
    ('seg_0AB9_06.asm', '362B', 'or al, al'),
    ('seg_0AB9_06.asm', '362D', 'je 0x363c'),
    ('seg_0AB9_06.asm', '362F', 'push bp'),
    ('seg_0AB9_06.asm', '3630', 'call 0x340d'),
    ('seg_0AB9_06.asm', '3633', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3636', 'add byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '363A', 'jmp 0x365f'),
    ('seg_0AB9_06.asm', '363C', 'push bp'),
    ('seg_0AB9_06.asm', '363D', 'call 0x350c'),
    ('seg_0AB9_06.asm', '3640', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3643', 'sub byte ptr es:[di + 0xd], al'),
    ('seg_0AB9_06.asm', '3647', 'push es'),
    ('seg_0AB9_06.asm', '3648', 'push di'),
    ('seg_0AB9_06.asm', '3649', 'push cs'),
    ('seg_0AB9_06.asm', '364A', 'call 0x1e9f'),
    ('seg_0AB9_06.asm', '364D', 'cmp al, 2'),
    ('seg_0AB9_06.asm', '364F', 'jne 0x365f'),
    ('seg_0AB9_06.asm', '3651', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_06.asm', '3654', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_06.asm', '3658', 'cwde'),
    ('seg_0AB9_06.asm', '3659', 'neg ax'),
    ('seg_0AB9_06.asm', '365B', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_06.asm', '365F', 'leave'),
    ('seg_0AB9_06.asm', '3660', 'retf 4'),
]
TABLE_RANGES = [(0xA338, 0xA33A), (0x0A67, 0x0A87), (0x0A80, 0x0A8F)]      # DIRECTION, THRESHOLD_GO (with THRESHOLD_STOP from 0A77), CHOICE and ROLE_DRAW
TABLES_SHA = 'b99c95bdf4b70e06feb4203eae4e7e4771c822beea99f529539803b9e16cf53d'
FUZZ = [(1, 300), (2, 300), (3, 300), (4, 300)]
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
        problems.append('the tables at DS:A338, 0A67 and 0A80 changed')
    if list(raw) != list(model.DIRECTION) + list(model.THRESHOLD_GO) + [model.CHOICE[0]] + list(model.ROLE_DRAW) or model.CHOICE[1] != model.ROLE_DRAW[0] or list(model.THRESHOLD_STOP) != list(model.THRESHOLD_GO)[16:]:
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
    ds[0xD6E4:0xD6E8] = (1).to_bytes(2, 'little') + (1).to_bytes(2, 'little')          # the team numbers `3663` reads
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


def edge_rows(**edges):
    """The 15-byte rows with the byte +8 of each given row."""
    rows = bytearray(ORACLE.ROWS15_SIZE)
    for k, v in edges.items():
        rows[15 * int(k[1:]) + 8] = v
    return bytes(rows)


def team_table(team, players):
    raw = bytearray(ORACLE.TEAMS_SIZE)
    base_ = 0x3E * team - 0x3E
    for i, p in enumerate(players):
        raw[base_ + 2 + 2 * i:base_ + 4 + 2 * i] = p.to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng):
    name = rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x14, 0x15, 0x1A, 0x1C, 0x22, 0x23, 0x24, 0x7F, 0x80, 0xE6, 0xEA, 0xEC, 0xF8, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF]
    for a in range(0xCC00, 0xD800):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xA52A] = rng.choice([0, 1, 2, 3])
    ds[0xD34:0xD36] = rng.choice([0, 0x0101, 0x0A05, 0xF6FB, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD09F] = rng.choice([1, 3, 11, 12, 13, 22, rng.randrange(1, 23)])
    ds[0xD0AC] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds[0xD0AE:0xD0B0] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xCF46], ds[0xCF47] = rng.choice([0, 1, 5, 0x10, 0xF0, 0xFB, rng.randrange(256)]), rng.choice([0, 1, 5, 0x0A, 0x14, 0x15, 0x10, 0xF0, 0xE6, 0xFB, rng.randrange(256)])
    ds[0xD072:0xD074] = rng.choice([0, 1, 0xFE, 0xFF, rng.randrange(0x200)]).to_bytes(2, 'little')
    ds[0xCF53] = rng.choice([0, 0, 0, 1])
    ds[0xCF54] = rng.choice([0, 1])
    ds[0xD0B8] = rng.choice([0, 1])
    ds[0xD0A1] = rng.choice([0, 0, 2, 5, 12])
    ds[0xD0A0] = rng.choice([0, 0, 3, 22, 255])
    ds[0xD0B7] = rng.choice([0, 0, 1])
    ds[0xD0B9] = rng.choice([0, 1])
    for side in range(2):
        ds[0xD6E4 + 2 * side:0xD6E6 + 2 * side] = rng.randrange(1, 4).to_bytes(2, 'little')
        ds[0xD12A + 2 * side:0xD12C + 2 * side] = rng.choice([0, 1, 6, 0x7FFF, 0x8000, rng.randrange(65536)]).to_bytes(2, 'little')
    for i in range(0, 25):
        put(ds, ACT + 25 * i, b7=rng.choice([i, i, 1, 12, rng.randrange(25)]), w0e=rng.randrange(16))
        if rng.random() < 0.6:
            put(ds, ACT + 25 * i, b1=rng.choice([0x18, 0x19, 0x1A, 0xE7, 0xE6, 0xE8, 0, 1, 0xFF, 0x30, 0x80, 0x10, 0x05]), b0=rng.choice([0, 1, 5, 0xFB, 0x11]))
        if rng.random() < 0.5:
            put(ds, ACT + 25 * i, b11=0, b13=rng.choice([0, 0xD, 9]))
    ids = [rng.choice([0, 1, 2, 3, 4, rng.randrange(40)]) for _ in range(10)]
    teams = bytearray(ORACLE.TEAMS_SIZE)
    for team in range(1, 4):
        for i in range(10):
            teams[0x3E * team - 0x3E + 2 + 2 * i:0x3E * team - 0x3E + 4 + 2 * i] = rng.choice(ids).to_bytes(2, 'little')
    record = bytearray(rng.choice(small) if rng.random() < 0.7 else rng.randrange(256) for _ in range(32))
    record[7] = rng.choice([0, 1, 2, 5, 11, 12, 13, 22, rng.randrange(256)])
    if rng.random() < 0.7:
        ds[0xD09F] = record[7] if record[7] < 25 else ds[0xD09F]
    record[0xE], record[0xF] = rng.randrange(16), 0
    record[0x13] = rng.choice([9, 0xB, 0xD, 0, rng.randrange(256)])
    record[0xD] = rng.choice([0, 1, 5, 9, 14, 15, 24, 25, 44, 45, 59, 60, 0x7F, 0x80, rng.randrange(256)])
    record[0x14:0x16] = rng.choice([0, 0, rng.choice(ids), rng.randrange(65536)]).to_bytes(2, 'little')
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    for i in range(0, ORACLE.ROWS_SIZE, 8):
        rows[i + 6] = rng.choice([0, 1, 2, 3, 4, 5, 7, 8, 0xA, 0xB, 0xC, 0xD, rng.randrange(14)])
    rows15 = bytes(rng.choice([0, 1, 2, 5, 0x10, 0x20, 0x21, 0x22, 0xF0, 0xFF]) if i % 15 == 8 else rng.randrange(256) for i in range(ORACLE.ROWS15_SIZE))
    flags = lambda: rng.choice([0, 1, 0x100, 0x101])
    script = {'1A4C': [flags() for _ in range(6)], '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(30)], '0D3F': [flags() for _ in range(14)],
              '0D1C': [flags() for _ in range(6)], '293A': [rng.choice([0, 0x1234, 0xFFFF])],
              '1AE2': [rng.choice([0, 1, 2, 3, 5, 6, 0x10, 0x30, 0x31, 0xFF, 0x400, 0xFFFF, rng.randrange(65536)]) for _ in range(12)],
              '0D01': [rng.choice([0, 1, 2, 3, 5, 6, 0x1E, 0x1F, 0x8000, 0xFFFF, rng.randrange(65536)]) if rng.random() < 0.5 else rng.randrange(8) for _ in range(14)]}
    return name, bytes(record), bytes(rng.randrange(256) for _ in range(FL + ORACLE.FRAME_HIGH)), ORACLE.with_rows_pointer(ds), bytes(rows), rows15, bytes(teams), script


HELPERS = []


def machine(name, rec_, frame_, ds, rows, rows15, teams, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, [], rec_, frame_, ds, rows, rows15, teams, script)


def compare(name, rec_, frame_, ds, rows, rows15, teams, script, model=MODEL):
    """The problem the rule has on a call, or None: the value of `3D66`, the calls to the stubs, the record, the parent's frame, the data segment, the stack."""
    want = machine(name, rec_, frame_, ds, rows, rows15, teams, script)
    frame_ = ORACLE.with_frame_pointer(frame_)
    try:
        value, calls, r2, f2, d2 = model.rule(name, [], rec_, frame_, ds, rows, rows15, teams, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}: the routine fails with {want["error"]}'
    got = want['ax'] & 0xFF if name == '3D66' else None
    if got != value or want['calls'] != calls or want['rec'] != r2 or want['frame'] != f2 or want['ds'] != d2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; record {want["rec"] == r2} frame {want["frame"] == f2} '
                f'data segment differs at {changed} stack {want["balanced"]}')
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


def named(claim, routine, record=None, ds=None, rows=None, rows15=None, teams=None, script=None):
    NAMED.append((claim, routine, rec() if record is None else record, bytes(FL + ORACLE.FRAME_HIGH), world() if ds is None else ds, role_rows() if rows is None else rows,
                  edge_rows() if rows15 is None else rows15, team_table(1, []) if teams is None else teams, script or {}))


QUIET = {'1AE2': [30, 30, 30], '0D01': [3, 3, 3, 3], '0D3F': [0, 0, 0, 0], '0D1C': [0, 0, 0], '1A4C': [0, 0, 0]}
named('35F8: on the actor\'s side with a role above 4: 340D adds to the byte +0xD', '35F8', rec(b7=2, b0d=3), world(3), role_rows(r0=12), script=QUIET)
named('35F8: on the actor\'s side with a role of 4 or less and the reach of 0: 340D too', '35F8', rec(b7=2, b0d=3), world(3, y=0x0A), role_rows(r0=3), script=QUIET)
named('35F8: otherwise 350C subtracts from the byte +0xD', '35F8', rec(b7=14, b0d=40), world(3), role_rows(r0=12), script=QUIET)
named('35F8: a normalised scene index of 2 sets the byte +0xC from the byte +0xA', '35F8', rec(b7=2, b0a=5, b0d=40), world(14), role_rows(r0=12), script=QUIET)
named('3BCF: a fast record (the direction times the byte +1 below -8) goes to 24EB', '3BCF', rec(b7=2, b1=0xF0), world(3), role_rows(r0=3), script=QUIET)
named('3BCF: the role 3 with 1A4C(1) says yes: 293A with the record', '3BCF', rec(b7=2, b1=0x05), world(3), role_rows(r0=3), script={**QUIET, '1A4C': [1], '0D01': [3]})
named('3BCF: the role 7: 1A4C says yes and the draw 3 says no: 293A', '3BCF', rec(b7=2, b1=0x05), world(3), role_rows(r0=7), script={**QUIET, '1A4C': [1], '0D1C': [0]})
named('3BCF: the role 10: always 293A', '3BCF', rec(b7=2, b1=0x05), world(3), role_rows(r0=0xA), script=QUIET)
named('3BCF: the role 12: the draw 4 then 24EB or 293A', '3BCF', rec(b7=2, b1=0x05), world(3), role_rows(r0=0xC), script={**QUIET, '0D1C': [1]})
named('3BCF: any other role: 24EB', '3BCF', rec(b7=2, b1=0x05), world(3), role_rows(r0=5), script=QUIET)
named('3977: a keeper takes the word +8 from the word +0xA times the direction', '3977', rec(b7=1, b0a=3, b0b=5), world(3), role_rows(r0=5), script=QUIET)
named('3977: the state 9 on the actor\'s side with a role in 3 ... 5: |byte +0xB| + the cycle byte, then 3846', '3977', rec(b7=2, b0b=0xFB, b13=9), world(3), role_rows(r0=4), script=QUIET)
named('3977: the state 9 with another role: 38 - the byte +0xB - the cycle byte', '3977', rec(b7=2, b0b=0x05, b13=9), world(3), role_rows(r0=6), script=QUIET)
named('3977: the state 9 on the other side: -38 - the byte +0xB + the cycle byte', '3977', rec(b7=14, b0b=0x05, b13=9), world(3), role_rows(r0=6), script=QUIET)
named('3977: the state 11 and the point far along: the same wide target', '3977', rec(b7=2, b0b=0x05, b13=0xB), world(3, y=0x30), role_rows(r0=6), script=QUIET)
named('3977: another state on the actor\'s side: the limit table, then 2029(40)', '3977', rec(b7=2, b13=1), world(3, y=0x05), role_rows(r0=5), script=QUIET)
named('3977: another state on the other side: the go table clamped by 0 and 2 |CF47| up to 42', '3977', rec(b7=14, b13=1), world(3, y=0x05), role_rows(r0=5), script=QUIET)
named('3D66: a record that is not the actor returns 0 and does nothing', '3D66', rec(b7=2), world(5), role_rows(r0=5), script=QUIET)
named('3D66: a keeper on its line (|byte +1| = 26): 2C84', '3D66', rec(b7=1, b1=0x1A), world(1), role_rows(r0=5), script={**QUIET, '0D3F': [0]})
named('3D66: a keeper off its line sets the aim words +8 and +9', '3D66', rec(b7=1, b1=0x05), world(1), role_rows(r0=5), script=QUIET)
named('3D66: a player in the zone (3098) with the opposing first player in the state 13: the pass 2ED4', '3D66', rec(b7=2, b0=0, b1=0x10), world(3, CF54=0), role_rows(r0=5), script=QUIET)
named('3D66: a player near the ball (215D) with a kick flag: 2EEA when in the box ahead', '3D66', rec(b7=2, b0=1, b1=0x30), world(3, CF54=1), role_rows(r0=5), script=QUIET)
named('3D66: a player far behind: the long ball 2EFE(9) by the draw 4 or the chooser 3BCF', '3D66', rec(b7=2, b0=5, b1=0xC0), world(3, CF54=0), role_rows(r0=5), script={**QUIET, '0D1C': [1]})
named('3D66: a player ahead and wide: the search 2E53', '3D66', rec(b7=2, b0=6, b1=0x7F), world(3, CF54=0), role_rows(r0=5), script=QUIET)


def scenario_case(rng, name):
    """A structured call: the positions and flags each routine's branches read, near their thresholds."""
    index = rng.choice([2, 5, 14, 1, 12, 20])
    ds = world(rng.choice([2, 3, 11, 13, 14]), x=rng.choice([0, 3, 0xFD, 0x20]), y=rng.choice([0, 2, 0x0A, 0x14, 0x15, 0x16, 0x30, 0xFE, 0xE6, 0x10]), cpu=rng.choice([0, 1, 2, 3]), turn_word=rng.choice([0, 0, 9]))
    ds[0xD34:0xD36] = rng.choice([0, 0x0101, 0x0A05, 0xF6FB, 0x1905]).to_bytes(2, 'little')
    for i in range(1, 23):
        actor(ds, i, b7=i if rng.random() < 0.9 else 0, b0=rng.choice([0, 1, 2, 5, 0xFE, 0xFB, 0x10]), b1=rng.choice([0, 1, 2, 3, 6, 9, 0x19, 0x20, 0x22, 0x23, 0xFE, 0xFB, 0xF7, 0xE7, 0xDE]),
              b11=rng.choice([0, 0, 0, 1]), b13=rng.choice([0, 0, 0xD, 9]), w0e=rng.randrange(8))
    ds[0xD09F] = index if index < 25 and rng.random() < 0.8 else ds[0xD09F]
    ds[0xCF53], ds[0xCF54] = rng.choice([0, 0, 0, 1]), rng.choice([0, 1])
    ds[0xD0A1], ds[0xD0A0], ds[0xD0B6], ds[0xD0B7], ds[0xD0B9], ds[0xD0B8], ds[0xD0BB], ds[0xD09E] = (rng.choice([0, 2, 5, index]), rng.choice([0, 0, 255, 4]), rng.choice([0, 0, 1]), rng.choice([0, 0, 1]),
                                                                                                   rng.choice([0, 1]), rng.choice([1, 0]), rng.choice([0, 0, 5]), rng.choice([0, 255]))
    ds[0xCF2F], ds[0xCF36] = rng.choice([0, 5, 0x22]), rng.choice([0, 5, 0x22])
    for side in range(2):
        ds[0xD6E4 + 2 * side:0xD6E6 + 2 * side] = rng.randrange(1, 4).to_bytes(2, 'little')
        ds[0xD12A + 2 * side:0xD12C + 2 * side] = rng.choice([0, 1, 7, 100]).to_bytes(2, 'little')
    edge = [0, 1, 2, 3, 4, 5, 8, 0x14, 0x15, 0x19, 0x1A, 0x1B, 0x7F, 0x80, 0xE5, 0xE6, 0xEA, 0xEB, 0xEC, 0xED, 0xF7, 0xF8, 0xF9, 0xFC, 0xFD, 0xFE, 0xFF]
    record = rec(b7=index, b0=rng.choice(edge), b1=rng.choice(edge), b8=rng.choice(edge), b9=rng.choice(edge), b0a=rng.choice(edge), b0b=rng.choice(edge), b0d=rng.choice([0, 3, 40, 60]),
                 b13=rng.choice([9, 0xB, 0xD, 0]), w0e=rng.randrange(8))
    rows = role_rows(**{f'r{k}': rng.choice([0, 1, 2, 3, 4, 5, 7, 8, 0xA, 0xB, 0xC, 0xD, 6]) for k in range(8)})
    rows15 = edge_rows(**{f'r{k}': rng.choice([0, 1, 2, 3, 0x20, 0x21, 0xFE, 0xFF]) for k in range(8)})
    ids = [rng.randrange(1, 5) for _ in range(10)]
    teams = bytes(team_table(1, ids)[:0x3E]) + team_table(2, ids)[0x3E:0x7C] + team_table(3, ids)[0x7C:]
    script = {'1A4C': [rng.choice([0, 1]) for _ in range(6)], '4F89': [rng.choice([0, 0, 0, 1]) for _ in range(24)], '0D3F': [rng.choice([0, 1]) for _ in range(14)],
              '0D1C': [rng.choice([0, 1]) for _ in range(6)], '293A': [rng.choice([0, 0x55])], '1AE2': [rng.choice([0, 1, 3, 9, 30, 31, 90, 0x1000]) for _ in range(12)],
              '0D01': [rng.choice([0, 1, 2, 3, 5, 0x20, 0x8000]) for _ in range(14)]}
    return name, record, bytes(FL + ORACLE.FRAME_HIGH), ds, rows, rows15, teams, script


def boundary_cases():
    """Structured calls of each routine, and the thresholds of the choice each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [scenario_case(rng, name) for _ in range(2500)]
    script = {'1A4C': [0, 0, 0], '0D1C': [1, 1, 1], '0D3F': [0, 0, 0], '0D01': [3, 3, 3], '4F89': [0] * 6, '1AE2': [30, 30]}
    for line, kick in ((0x7F, 0), (0x7F, 1), (0, 0), (0, 1)):                                 # `3D66`: `215D`, `2129` and the cycle byte's equality, each side of their thresholds
        for b1 in (0x10, 0x11, 0x12, 0x18, 0x19, 0x1A, 0x1C, 0x1D, 0x1E, 0x16, 0x17):
            for b0 in (0, 1, 2, 3, 4, 5, 6):
                for role in (5, 1):
                    ds = world(2, CF53=0, CF54=kick, D072=1, D073=0)
                    ds[0xCF72] = 3
                    ds[0xCF2F], ds[0xCF36] = line, line
                    actor(ds, 2, b7=2, b0=0, b1=0x10)                                                  # the actor's own record in the data segment, for `3098`
                    cases.append(('3D66', rec(b7=2, b0=b0, b1=b1, w0e=0), bytes(FL + ORACLE.FRAME_HIGH), ds, role_rows(r0=role), edge_rows(r0=2), team_table(1, []), script))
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
        out.append({'claim': claim, 'routine': routine, 'value': want['ax'] & 0xFF if routine == '3D66' else None, 'calls': want['calls'],
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T277', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:3977, 3BCF, 3D66 and 35F8 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T277 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
