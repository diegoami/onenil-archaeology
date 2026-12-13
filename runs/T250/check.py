#!/usr/bin/env python3
"""T250: the drawing of the seasonal history list (0006:17DC with 175A and 16B7): the stored frame, the fields, the colours, the own-club block; eight crafted records, a screenshot of each.

    python3 runs/T250/check.py --check       the listing and the tables (committed); the record of the run (committed screenshots) against the model of the drawing
    python3 runs/T250/check.py --record DIR DIR2   write list-drawing-r0001.json from the two runs (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions the finding cites, the tables `DS:00D1`, `DS:00BD`, `DS:0024`, `DS:A23C` and the stored screen `DS:8324` by digest.
2. The model `draws(record)`: what 17DC writes for a record of 0x3B bytes (F182): the year, the cups' fields, the division labels and the leagues' fields, the own-club block.
3. The run (runs/T250/run.py): eight crafted records of `spec.py` (plain numbers), a screenshot of the list at each; every cell of each screenshot is compared with the frame and the model.
Records hold digests and counts (rule 13, 14); the screenshots are rendered screens (committed).
"""
import argparse
import functools
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T244 = _load(244)
T246 = _load(246)
SPEC = _load(250, HERE / 'spec.py')
T216 = T244.T216
DS = T244.DS
LISTING = T216.T189.listing
RECORD = HERE / 'list-drawing-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_0006_03.asm', '16B7', 'enter 6, 0'),
    ('seg_0006_03.asm', '16BB', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '16BE', 'mov al, byte ptr ss:[di - 1]'),
    ('seg_0006_03.asm', '16C2', 'xor ah, ah'),
    ('seg_0006_03.asm', '16C4', 'imul ax, ax, 0x3b'),
    ('seg_0006_03.asm', '16C7', 'les di, ptr [0xdcbc]'),
    ('seg_0006_03.asm', '16CB', 'add di, ax'),
    ('seg_0006_03.asm', '16CD', 'add di, 0xffc5'),
    ('seg_0006_03.asm', '16D1', 'mov word ptr [bp - 6], di'),
    ('seg_0006_03.asm', '16D4', 'mov word ptr [bp - 4], es'),
    ('seg_0006_03.asm', '16D7', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_03.asm', '16DA', 'cmp al, 3'),
    ('seg_0006_03.asm', '16DC', 'jb 0x16ec'),
    ('seg_0006_03.asm', '16DE', 'cmp al, 4'),
    ('seg_0006_03.asm', '16E0', 'ja 0x16ec'),
    ('seg_0006_03.asm', '16E2', 'mov ax, word ptr [bp + 8]'),
    ('seg_0006_03.asm', '16E5', 'inc ax'),
    ('seg_0006_03.asm', '16E6', 'inc ax'),
    ('seg_0006_03.asm', '16E7', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_03.asm', '16EA', 'jmp 0x170c'),
    ('seg_0006_03.asm', '16EC', 'cmp byte ptr [bp + 6], 6'),
    ('seg_0006_03.asm', '16F0', 'je 0x1700'),
    ('seg_0006_03.asm', '16F2', 'mov di, word ptr [bp + 8]'),
    ('seg_0006_03.asm', '16F5', 'mov al, byte ptr [di + 0xbd]'),
    ('seg_0006_03.asm', '16F9', 'xor ah, ah'),
    ('seg_0006_03.asm', '16FB', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_03.asm', '16FE', 'jmp 0x170c'),
    ('seg_0006_03.asm', '1700', 'mov di, word ptr [bp + 8]'),
    ('seg_0006_03.asm', '1703', 'mov al, byte ptr [di + 0xc7]'),
    ('seg_0006_03.asm', '1707', 'xor ah, ah'),
    ('seg_0006_03.asm', '1709', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_03.asm', '170C', 'cmp word ptr [bp - 2], 8'),
    ('seg_0006_03.asm', '1710', 'jne 0x1740'),
    ('seg_0006_03.asm', '1712', 'les di, ptr [0xd7d2]'),
    ('seg_0006_03.asm', '1716', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_03.asm', '171A', 'xor ah, ah'),
    ('seg_0006_03.asm', '171C', 'imul ax, ax, 9'),
    ('seg_0006_03.asm', '171F', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1722', 'add di, ax'),
    ('seg_0006_03.asm', '1724', 'mov dl, byte ptr es:[di + 0x22]'),
    ('seg_0006_03.asm', '1728', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_03.asm', '172B', 'cwde'),
    ('seg_0006_03.asm', '172C', 'shl ax, 1'),
    ('seg_0006_03.asm', '172E', 'les di, ptr [bp - 6]'),
    ('seg_0006_03.asm', '1731', 'add di, ax'),
    ('seg_0006_03.asm', '1733', 'mov al, byte ptr es:[di - 5]'),
    ('seg_0006_03.asm', '1737', 'cmp al, dl'),
    ('seg_0006_03.asm', '1739', 'jne 0x1740'),
    ('seg_0006_03.asm', '173B', 'mov word ptr [bp - 2], 0xa'),
    ('seg_0006_03.asm', '1740', 'imul di, word ptr [bp - 2], 0xe'),
    ('seg_0006_03.asm', '1744', 'add di, 0x24'),
    ('seg_0006_03.asm', '1748', 'push ds'),
    ('seg_0006_03.asm', '1749', 'push di'),
    ('seg_0006_03.asm', '174A', 'les di, ptr [bp + 0xa]'),
    ('seg_0006_03.asm', '174D', 'push es'),
    ('seg_0006_03.asm', '174E', 'push di'),
    ('seg_0006_03.asm', '174F', 'push 0xf'),
    ('seg_0006_03.asm', '1751', 'call far 26C9:0B6D'),
    ('seg_0006_03.asm', '1756', 'leave'),
    ('seg_0006_03.asm', '1757', 'ret 6'),
    ('seg_0006_03.asm', '175A', 'enter 4, 0'),
    ('seg_0006_03.asm', '175E', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '1761', 'mov al, byte ptr ss:[di - 1]'),
    ('seg_0006_03.asm', '1765', 'xor ah, ah'),
    ('seg_0006_03.asm', '1767', 'imul ax, ax, 0x3b'),
    ('seg_0006_03.asm', '176A', 'les di, ptr [0xdcbc]'),
    ('seg_0006_03.asm', '176E', 'add di, ax'),
    ('seg_0006_03.asm', '1770', 'add di, 0xffc5'),
    ('seg_0006_03.asm', '1774', 'mov word ptr [bp - 4], di'),
    ('seg_0006_03.asm', '1777', 'mov word ptr [bp - 2], es'),
    ('seg_0006_03.asm', '177A', 'push 0'),
    ('seg_0006_03.asm', '177C', 'push word ptr [bp + 8]'),
    ('seg_0006_03.asm', '177F', 'push word ptr [bp + 6]'),
    ('seg_0006_03.asm', '1782', 'call far 1B55:0EE3'),
    ('seg_0006_03.asm', '1787', 'les di, ptr [0xd7d2]'),
    ('seg_0006_03.asm', '178B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_03.asm', '178F', 'xor ah, ah'),
    ('seg_0006_03.asm', '1791', 'imul ax, ax, 9'),
    ('seg_0006_03.asm', '1794', 'les di, ptr [bp - 4]'),
    ('seg_0006_03.asm', '1797', 'add di, ax'),
    ('seg_0006_03.asm', '1799', 'mov al, byte ptr es:[di + 0x22]'),
    ('seg_0006_03.asm', '179D', 'xor ah, ah'),
    ('seg_0006_03.asm', '179F', 'cmp ax, word ptr [bp + 0xc]'),
    ('seg_0006_03.asm', '17A2', 'jne 0x17ac'),
    ('seg_0006_03.asm', '17A4', 'mov word ptr [0xdd64], 0xf'),
    ('seg_0006_03.asm', '17AA', 'jmp 0x17b2'),
    ('seg_0006_03.asm', '17AC', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0006_03.asm', '17AF', 'mov word ptr [0xdd64], ax'),
    ('seg_0006_03.asm', '17B2', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_0006_03.asm', '17B5', 'shl ax, 4'),
    ('seg_0006_03.asm', '17B8', 'les di, ptr [0xd7b2]'),
    ('seg_0006_03.asm', '17BC', 'add di, ax'),
    ('seg_0006_03.asm', '17BE', 'add di, 0xfff0'),
    ('seg_0006_03.asm', '17C2', 'push es'),
    ('seg_0006_03.asm', '17C3', 'push di'),
    ('seg_0006_03.asm', '17C4', 'mov al, byte ptr [bp + 8]'),
    ('seg_0006_03.asm', '17C7', 'push ax'),
    ('seg_0006_03.asm', '17C8', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_03.asm', '17CB', 'push ax'),
    ('seg_0006_03.asm', '17CC', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '17CF', 'push ds'),
    ('seg_0006_03.asm', '17D0', 'push di'),
    ('seg_0006_03.asm', '17D1', 'call far 232A:039D'),
    ('seg_0006_03.asm', '17D6', 'leave'),
    ('seg_0006_03.asm', '17D7', 'ret 0xa'),
    ('seg_0006_03.asm', '17DC', 'enter 0x20a, 0'),
    ('seg_0006_03.asm', '17E0', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '17E3', 'mov al, byte ptr ss:[di - 1]'),
    ('seg_0006_03.asm', '17E7', 'xor ah, ah'),
    ('seg_0006_03.asm', '17E9', 'imul ax, ax, 0x3b'),
    ('seg_0006_03.asm', '17EC', 'les di, ptr [0xdcbc]'),
    ('seg_0006_03.asm', '17F0', 'add di, ax'),
    ('seg_0006_03.asm', '17F2', 'add di, 0xffc5'),
    ('seg_0006_03.asm', '17F6', 'mov word ptr [bp - 0xa], di'),
    ('seg_0006_03.asm', '17F9', 'mov word ptr [bp - 8], es'),
    ('seg_0006_03.asm', '17FC', 'push 0xe'),
    ('seg_0006_03.asm', '17FE', 'lea di, [bp - 0x10a]'),
    ('seg_0006_03.asm', '1802', 'push ss'),
    ('seg_0006_03.asm', '1803', 'push di'),
    ('seg_0006_03.asm', '1804', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '1807', 'mov ax, word ptr es:[di + 0x27]'),
    ('seg_0006_03.asm', '180B', 'sub ax, 3'),
    ('seg_0006_03.asm', '180E', 'xor dx, dx'),
    ('seg_0006_03.asm', '1810', 'push dx'),
    ('seg_0006_03.asm', '1811', 'push ax'),
    ('seg_0006_03.asm', '1812', 'call far 232A:07C9'),
    ('seg_0006_03.asm', '1817', 'mov di, 0x17da'),
    ('seg_0006_03.asm', '181A', 'push cs'),
    ('seg_0006_03.asm', '181B', 'push di'),
    ('seg_0006_03.asm', '181C', 'call far 26C9:0BD2'),
    ('seg_0006_03.asm', '1821', 'lea di, [bp - 0x20a]'),
    ('seg_0006_03.asm', '1825', 'push ss'),
    ('seg_0006_03.asm', '1826', 'push di'),
    ('seg_0006_03.asm', '1827', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '182A', 'mov ax, word ptr es:[di + 0x27]'),
    ('seg_0006_03.asm', '182E', 'dec ax'),
    ('seg_0006_03.asm', '182F', 'dec ax'),
    ('seg_0006_03.asm', '1830', 'push ax'),
    ('seg_0006_03.asm', '1831', 'call far 1B55:00C1'),
    ('seg_0006_03.asm', '1836', 'call far 26C9:0BD2'),
    ('seg_0006_03.asm', '183B', 'push 1'),
    ('seg_0006_03.asm', '183D', 'push 0x4a'),
    ('seg_0006_03.asm', '183F', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '1842', 'push ds'),
    ('seg_0006_03.asm', '1843', 'push di'),
    ('seg_0006_03.asm', '1844', 'call far 232A:041B'),
    ('seg_0006_03.asm', '1849', 'mov byte ptr [bp - 2], 3'),
    ('seg_0006_03.asm', '184D', 'jmp 0x1852'),
    ('seg_0006_03.asm', '184F', 'inc byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1852', 'cmp byte ptr [bp - 2], 5'),
    ('seg_0006_03.asm', '1856', 'je 0x18bc'),
    ('seg_0006_03.asm', '1858', 'mov byte ptr [bp - 1], 0'),
    ('seg_0006_03.asm', '185C', 'jmp 0x1861'),
    ('seg_0006_03.asm', '185E', 'inc byte ptr [bp - 1]'),
    ('seg_0006_03.asm', '1861', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_03.asm', '1864', 'cwde'),
    ('seg_0006_03.asm', '1865', 'mov dx, ax'),
    ('seg_0006_03.asm', '1867', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '186A', 'cwde'),
    ('seg_0006_03.asm', '186B', 'shl ax, 1'),
    ('seg_0006_03.asm', '186D', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '1870', 'add di, ax'),
    ('seg_0006_03.asm', '1872', 'add di, dx'),
    ('seg_0006_03.asm', '1874', 'mov al, byte ptr es:[di - 6]'),
    ('seg_0006_03.asm', '1878', 'xor ah, ah'),
    ('seg_0006_03.asm', '187A', 'push ax'),
    ('seg_0006_03.asm', '187B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_03.asm', '187E', 'cwde'),
    ('seg_0006_03.asm', '187F', 'mov dx, ax'),
    ('seg_0006_03.asm', '1881', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1884', 'cwde'),
    ('seg_0006_03.asm', '1885', 'shl ax, 1'),
    ('seg_0006_03.asm', '1887', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '188A', 'add di, ax'),
    ('seg_0006_03.asm', '188C', 'add di, dx'),
    ('seg_0006_03.asm', '188E', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0006_03.asm', '1892', 'xor ah, ah'),
    ('seg_0006_03.asm', '1894', 'push ax'),
    ('seg_0006_03.asm', '1895', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1898', 'cwde'),
    ('seg_0006_03.asm', '1899', 'mov di, ax'),
    ('seg_0006_03.asm', '189B', 'mov al, byte ptr [di + 0xd1]'),
    ('seg_0006_03.asm', '189F', 'xor ah, ah'),
    ('seg_0006_03.asm', '18A1', 'push ax'),
    ('seg_0006_03.asm', '18A2', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_03.asm', '18A5', 'cwde'),
    ('seg_0006_03.asm', '18A6', 'mov di, ax'),
    ('seg_0006_03.asm', '18A8', 'mov al, byte ptr [di + 0xda]'),
    ('seg_0006_03.asm', '18AC', 'xor ah, ah'),
    ('seg_0006_03.asm', '18AE', 'push ax'),
    ('seg_0006_03.asm', '18AF', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '18B2', 'push di'),
    ('seg_0006_03.asm', '18B3', 'call 0x175a'),
    ('seg_0006_03.asm', '18B6', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0006_03.asm', '18BA', 'jne 0x185e'),
    ('seg_0006_03.asm', '18BC', 'cmp byte ptr [bp - 2], 8'),
    ('seg_0006_03.asm', '18C0', 'jne 0x184f'),
    ('seg_0006_03.asm', '18C2', 'mov byte ptr [bp - 3], 0'),
    ('seg_0006_03.asm', '18C6', 'jmp 0x18cb'),
    ('seg_0006_03.asm', '18C8', 'inc byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '18CB', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '18CE', 'cwde'),
    ('seg_0006_03.asm', '18CF', 'mov di, ax'),
    ('seg_0006_03.asm', '18D1', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_0006_03.asm', '18D5', 'push ax'),
    ('seg_0006_03.asm', '18D6', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '18D9', 'cwde'),
    ('seg_0006_03.asm', '18DA', 'mov di, ax'),
    ('seg_0006_03.asm', '18DC', 'shl di, 4'),
    ('seg_0006_03.asm', '18DF', 'add di, 0xdce6'),
    ('seg_0006_03.asm', '18E3', 'push ds'),
    ('seg_0006_03.asm', '18E4', 'push di'),
    ('seg_0006_03.asm', '18E5', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '18E8', 'xor ah, ah'),
    ('seg_0006_03.asm', '18EA', 'add ax, 0x11'),
    ('seg_0006_03.asm', '18ED', 'push ax'),
    ('seg_0006_03.asm', '18EE', 'push 5'),
    ('seg_0006_03.asm', '18F0', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '18F3', 'push ds'),
    ('seg_0006_03.asm', '18F4', 'push di'),
    ('seg_0006_03.asm', '18F5', 'call far 232A:041B'),
    ('seg_0006_03.asm', '18FA', 'mov word ptr [bp - 6], 1'),
    ('seg_0006_03.asm', '18FF', 'jmp 0x1904'),
    ('seg_0006_03.asm', '1901', 'inc word ptr [bp - 6]'),
    ('seg_0006_03.asm', '1904', 'mov dx, word ptr [bp - 6]'),
    ('seg_0006_03.asm', '1907', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '190A', 'cwde'),
    ('seg_0006_03.asm', '190B', 'mov si, ax'),
    ('seg_0006_03.asm', '190D', 'shl ax, 1'),
    ('seg_0006_03.asm', '190F', 'add ax, si'),
    ('seg_0006_03.asm', '1911', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '1914', 'add di, ax'),
    ('seg_0006_03.asm', '1916', 'add di, dx'),
    ('seg_0006_03.asm', '1918', 'mov al, byte ptr es:[di + 0x17]'),
    ('seg_0006_03.asm', '191C', 'xor ah, ah'),
    ('seg_0006_03.asm', '191E', 'push ax'),
    ('seg_0006_03.asm', '191F', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '1922', 'cwde'),
    ('seg_0006_03.asm', '1923', 'mov di, ax'),
    ('seg_0006_03.asm', '1925', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_0006_03.asm', '1929', 'xor ah, ah'),
    ('seg_0006_03.asm', '192B', 'push ax'),
    ('seg_0006_03.asm', '192C', 'mov al, byte ptr [bp - 3]'),
    ('seg_0006_03.asm', '192F', 'xor ah, ah'),
    ('seg_0006_03.asm', '1931', 'add ax, 0x11'),
    ('seg_0006_03.asm', '1934', 'push ax'),
    ('seg_0006_03.asm', '1935', 'mov di, word ptr [bp - 6]'),
    ('seg_0006_03.asm', '1938', 'mov al, byte ptr [di + 0xdb]'),
    ('seg_0006_03.asm', '193C', 'xor ah, ah'),
    ('seg_0006_03.asm', '193E', 'push ax'),
    ('seg_0006_03.asm', '193F', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '1942', 'push di'),
    ('seg_0006_03.asm', '1943', 'call 0x175a'),
    ('seg_0006_03.asm', '1946', 'cmp word ptr [bp - 6], 3'),
    ('seg_0006_03.asm', '194A', 'jne 0x1901'),
    ('seg_0006_03.asm', '194C', 'cmp byte ptr [bp - 3], 4'),
    ('seg_0006_03.asm', '1950', 'je 0x1955'),
    ('seg_0006_03.asm', '1952', 'jmp 0x18c8'),
    ('seg_0006_03.asm', '1955', 'les di, ptr [0xd7d2]'),
    ('seg_0006_03.asm', '1959', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_03.asm', '195D', 'xor ah, ah'),
    ('seg_0006_03.asm', '195F', 'imul ax, ax, 9'),
    ('seg_0006_03.asm', '1962', 'les di, ptr [bp - 0xa]'),
    ('seg_0006_03.asm', '1965', 'add di, ax'),
    ('seg_0006_03.asm', '1967', 'add di, 0x20'),
    ('seg_0006_03.asm', '196B', 'mov word ptr [bp - 0xe], di'),
    ('seg_0006_03.asm', '196E', 'mov word ptr [bp - 0xc], es'),
    ('seg_0006_03.asm', '1971', 'cmp byte ptr es:[di + 2], 0'),
    ('seg_0006_03.asm', '1976', 'jne 0x197b'),
    ('seg_0006_03.asm', '1978', 'jmp 0x1a2b'),
    ('seg_0006_03.asm', '197B', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '197E', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0006_03.asm', '1982', 'xor ah, ah'),
    ('seg_0006_03.asm', '1984', 'push ax'),
    ('seg_0006_03.asm', '1985', 'push 0xf'),
    ('seg_0006_03.asm', '1987', 'push 4'),
    ('seg_0006_03.asm', '1989', 'push 0x3b'),
    ('seg_0006_03.asm', '198B', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '198E', 'push di'),
    ('seg_0006_03.asm', '198F', 'call 0x175a'),
    ('seg_0006_03.asm', '1992', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '1995', 'mov al, byte ptr es:[di]'),
    ('seg_0006_03.asm', '1998', 'cwde'),
    ('seg_0006_03.asm', '1999', 'mov di, ax'),
    ('seg_0006_03.asm', '199B', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_0006_03.asm', '199F', 'push ax'),
    ('seg_0006_03.asm', '19A0', 'lea di, [bp - 0x10e]'),
    ('seg_0006_03.asm', '19A4', 'push ss'),
    ('seg_0006_03.asm', '19A5', 'push di'),
    ('seg_0006_03.asm', '19A6', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '19A9', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0006_03.asm', '19AD', 'xor ah, ah'),
    ('seg_0006_03.asm', '19AF', 'xor dx, dx'),
    ('seg_0006_03.asm', '19B1', 'push dx'),
    ('seg_0006_03.asm', '19B2', 'push ax'),
    ('seg_0006_03.asm', '19B3', 'call far 232A:07C9'),
    ('seg_0006_03.asm', '19B8', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '19BB', 'mov al, byte ptr es:[di]'),
    ('seg_0006_03.asm', '19BE', 'xor ah, ah'),
    ('seg_0006_03.asm', '19C0', 'add ax, 0x11'),
    ('seg_0006_03.asm', '19C3', 'push ax'),
    ('seg_0006_03.asm', '19C4', 'push 0x4c'),
    ('seg_0006_03.asm', '19C6', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '19C9', 'push ds'),
    ('seg_0006_03.asm', '19CA', 'push di'),
    ('seg_0006_03.asm', '19CB', 'call far 232A:030C'),
    ('seg_0006_03.asm', '19D0', 'mov byte ptr [bp - 2], 3'),
    ('seg_0006_03.asm', '19D4', 'jmp 0x19d9'),
    ('seg_0006_03.asm', '19D6', 'inc byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '19D9', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '19DC', 'cwde'),
    ('seg_0006_03.asm', '19DD', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '19E0', 'add di, ax'),
    ('seg_0006_03.asm', '19E2', 'cmp byte ptr es:[di], 0'),
    ('seg_0006_03.asm', '19E6', 'je 0x1a25'),
    ('seg_0006_03.asm', '19E8', 'cmp byte ptr [bp - 2], 5'),
    ('seg_0006_03.asm', '19EC', 'je 0x1a25'),
    ('seg_0006_03.asm', '19EE', 'lea di, [bp - 0x10e]'),
    ('seg_0006_03.asm', '19F2', 'push ss'),
    ('seg_0006_03.asm', '19F3', 'push di'),
    ('seg_0006_03.asm', '19F4', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '19F7', 'cwde'),
    ('seg_0006_03.asm', '19F8', 'les di, ptr [bp - 0xe]'),
    ('seg_0006_03.asm', '19FB', 'add di, ax'),
    ('seg_0006_03.asm', '19FD', 'mov al, byte ptr es:[di]'),
    ('seg_0006_03.asm', '1A00', 'xor ah, ah'),
    ('seg_0006_03.asm', '1A02', 'push ax'),
    ('seg_0006_03.asm', '1A03', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1A06', 'push ax'),
    ('seg_0006_03.asm', '1A07', 'mov di, word ptr [bp + 4]'),
    ('seg_0006_03.asm', '1A0A', 'push di'),
    ('seg_0006_03.asm', '1A0B', 'call 0x16b7'),
    ('seg_0006_03.asm', '1A0E', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1A11', 'cwde'),
    ('seg_0006_03.asm', '1A12', 'mov di, ax'),
    ('seg_0006_03.asm', '1A14', 'mov al, byte ptr [di + 0xd1]'),
    ('seg_0006_03.asm', '1A18', 'push ax'),
    ('seg_0006_03.asm', '1A19', 'push 0x3b'),
    ('seg_0006_03.asm', '1A1B', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '1A1E', 'push ds'),
    ('seg_0006_03.asm', '1A1F', 'push di'),
    ('seg_0006_03.asm', '1A20', 'call far 232A:039D'),
    ('seg_0006_03.asm', '1A25', 'cmp byte ptr [bp - 2], 8'),
    ('seg_0006_03.asm', '1A29', 'jne 0x19d6'),
    ('seg_0006_03.asm', '1A2B', 'leave'),
    ('seg_0006_03.asm', '1A2C', 'ret 2'),
    ('seg_0006_03.asm', '1AB2', 'mov di, 0x8324'),
    ('seg_0006_03.asm', '1AB5', 'push ds'),
    ('seg_0006_03.asm', '1AB6', 'push di'),
    ('seg_0006_03.asm', '1AB7', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '1ABA', 'push ds'),
    ('seg_0006_03.asm', '1ABB', 'push di'),
    ('seg_0006_03.asm', '1ABC', 'call far 232A:052F'),
    ('seg_0006_03.asm', '1AC1', 'push bp'),
    ('seg_0006_03.asm', '1AC2', 'call 0x17dc'),
    ('seg_0006_03.asm', '1AC5', 'les di, ptr [0xdd5c]'),
    ('seg_0006_03.asm', '1AC9', 'push es'),
    ('seg_0006_03.asm', '1ACA', 'push di'),
    ('seg_0006_03.asm', '1ACB', 'les di, ptr [0xdd58]'),
    ('seg_0006_03.asm', '1ACF', 'push es'),
    ('seg_0006_03.asm', '1AD0', 'push di'),
    ('seg_0006_03.asm', '1AD1', 'push 0xfa0'),
    ('seg_0006_03.asm', '1AD4', 'call far 26C9:0A12'),
    ('seg_0006_03.asm', '1AD9', 'call far 232A:099B'),
    ('seg_1B55_02.asm', '0EE3', 'push bp'),
    ('seg_1B55_02.asm', '0EE4', 'mov bp, sp'),
    ('seg_1B55_02.asm', '0EE6', 'push 9'),
    ('seg_1B55_02.asm', '0EE8', 'mov di, 0xf10'),
    ('seg_1B55_02.asm', '0EEB', 'push ds'),
    ('seg_1B55_02.asm', '0EEC', 'push di'),
    ('seg_1B55_02.asm', '0EED', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0EF0', 'push ax'),
    ('seg_1B55_02.asm', '0EF1', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0EF4', 'push ax'),
    ('seg_1B55_02.asm', '0EF5', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0EF8', 'push ds'),
    ('seg_1B55_02.asm', '0EF9', 'push di'),
    ('seg_1B55_02.asm', '0EFA', 'call far 232A:041B'),
    ('seg_1B55_02.asm', '0EFF', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_1B55_02.asm', '0F03', 'jne 0xf07'),
    ('seg_1B55_02.asm', '0F05', 'jmp 0xf37'),
    ('seg_1B55_02.asm', '0F07', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F0A', 'push cs'),
    ('seg_1B55_02.asm', '0F0B', 'call 0xea2'),
    ('seg_1B55_02.asm', '0F0E', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0F10', 'mov word ptr [0xdd64], ax'),
    ('seg_1B55_02.asm', '0F13', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F16', 'shl ax, 4'),
    ('seg_1B55_02.asm', '0F19', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_02.asm', '0F1D', 'add di, ax'),
    ('seg_1B55_02.asm', '0F1F', 'add di, 0xfff0'),
    ('seg_1B55_02.asm', '0F23', 'push es'),
    ('seg_1B55_02.asm', '0F24', 'push di'),
    ('seg_1B55_02.asm', '0F25', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0F28', 'push ax'),
    ('seg_1B55_02.asm', '0F29', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0F2C', 'push ax'),
    ('seg_1B55_02.asm', '0F2D', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0F30', 'push ds'),
    ('seg_1B55_02.asm', '0F31', 'push di'),
    ('seg_1B55_02.asm', '0F32', 'call far 232A:039D'),
    ('seg_1B55_02.asm', '0F37', 'leave'),
    ('seg_1B55_02.asm', '0F38', 'retf 6'),
    ('seg_1B55_01.asm', '00C1', 'enter 0x10c, 0'),
    ('seg_1B55_01.asm', '00C5', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00C9', 'push ss'),
    ('seg_1B55_01.asm', '00CA', 'push di'),
    ('seg_1B55_01.asm', '00CB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_01.asm', '00CE', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D0', 'mov cx, 0x64'),
    ('seg_1B55_01.asm', '00D3', 'div cx'),
    ('seg_1B55_01.asm', '00D5', 'xchg dx, ax'),
    ('seg_1B55_01.asm', '00D6', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D8', 'push dx'),
    ('seg_1B55_01.asm', '00D9', 'push ax'),
    ('seg_1B55_01.asm', '00DA', 'call far 232A:07C9'),
    ('seg_1B55_01.asm', '00DF', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '00E2', 'push ss'),
    ('seg_1B55_01.asm', '00E3', 'push di'),
    ('seg_1B55_01.asm', '00E4', 'push 0xa'),
    ('seg_1B55_01.asm', '00E6', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '00EB', 'cmp byte ptr [bp - 0xc], 1'),
    ('seg_1B55_01.asm', '00EF', 'jne 0x117'),
    ('seg_1B55_01.asm', '00F1', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00F5', 'push ss'),
    ('seg_1B55_01.asm', '00F6', 'push di'),
    ('seg_1B55_01.asm', '00F7', 'mov di, 0xbf'),
    ('seg_1B55_01.asm', '00FA', 'push cs'),
    ('seg_1B55_01.asm', '00FB', 'push di'),
    ('seg_1B55_01.asm', '00FC', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '0101', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '0104', 'push ss'),
    ('seg_1B55_01.asm', '0105', 'push di'),
    ('seg_1B55_01.asm', '0106', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '010B', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '010E', 'push ss'),
    ('seg_1B55_01.asm', '010F', 'push di'),
    ('seg_1B55_01.asm', '0110', 'push 0xa'),
    ('seg_1B55_01.asm', '0112', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0117', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '011A', 'push ss'),
    ('seg_1B55_01.asm', '011B', 'push di'),
    ('seg_1B55_01.asm', '011C', 'les di, ptr [bp + 8]'),
    ('seg_1B55_01.asm', '011F', 'push es'),
    ('seg_1B55_01.asm', '0120', 'push di'),
    ('seg_1B55_01.asm', '0121', 'push 0xa'),
    ('seg_1B55_01.asm', '0123', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0128', 'leave'),
    ('seg_232A_01.asm', '030C', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '0310', 'mov bx, ss'),
    ('seg_232A_01.asm', '0312', 'mov es, bx'),
    ('seg_232A_01.asm', '0314', 'mov bx, ds'),
    ('seg_232A_01.asm', '0316', 'cld'),
    ('seg_232A_01.asm', '0317', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '031B', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '031E', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '031F', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0320', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0321', 'xor ch, ch'),
    ('seg_232A_01.asm', '0323', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0325', 'mov ds, bx'),
    ('seg_232A_01.asm', '0327', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '032A', 'xor ah, ah'),
    ('seg_232A_01.asm', '032C', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '032F', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0333', 'xor ah, ah'),
    ('seg_232A_01.asm', '0335', 'mov dx, ax'),
    ('seg_232A_01.asm', '0337', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '033A', 'xor ah, ah'),
    ('seg_232A_01.asm', '033C', 'sub ax, dx'),
    ('seg_232A_01.asm', '033E', 'inc ax'),
    ('seg_232A_01.asm', '033F', 'shl ax, 1'),
    ('seg_232A_01.asm', '0341', 'mov dx, ax'),
    ('seg_232A_01.asm', '0343', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0346', 'xor ah, ah'),
    ('seg_232A_01.asm', '0348', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '034C', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '034F', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0352', 'add di, ax'),
    ('seg_232A_01.asm', '0354', 'add di, dx'),
    ('seg_232A_01.asm', '0356', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '035A', 'push es'),
    ('seg_232A_01.asm', '035B', 'push di'),
    ('seg_232A_01.asm', '035C', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '035F', 'push ax'),
    ('seg_232A_01.asm', '0360', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0364', 'xor ah, ah'),
    ('seg_232A_01.asm', '0366', 'push ax'),
    ('seg_232A_01.asm', '0367', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '036C', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0370', 'push ss'),
    ('seg_232A_01.asm', '0371', 'push di'),
    ('seg_232A_01.asm', '0372', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0375', 'xor ah, ah'),
    ('seg_232A_01.asm', '0377', 'shl ax, 1'),
    ('seg_232A_01.asm', '0379', 'mov dx, ax'),
    ('seg_232A_01.asm', '037B', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '037E', 'xor ah, ah'),
    ('seg_232A_01.asm', '0380', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0384', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0387', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '038A', 'add di, ax'),
    ('seg_232A_01.asm', '038C', 'add di, dx'),
    ('seg_232A_01.asm', '038E', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0392', 'push es'),
    ('seg_232A_01.asm', '0393', 'push di'),
    ('seg_232A_01.asm', '0394', 'call far 24BC:0294'),
    ('seg_232A_01.asm', '0399', 'leave'),
    ('seg_232A_01.asm', '039A', 'retf 0xe'),
    ('seg_232A_01.asm', '039D', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '03A1', 'mov bx, ss'),
    ('seg_232A_01.asm', '03A3', 'mov es, bx'),
    ('seg_232A_01.asm', '03A5', 'mov bx, ds'),
    ('seg_232A_01.asm', '03A7', 'cld'),
    ('seg_232A_01.asm', '03A8', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '03AC', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '03AF', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '03B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '03B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '03B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '03B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '03B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '03B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '03BB', 'xor ah, ah'),
    ('seg_232A_01.asm', '03BD', 'shl ax, 1'),
    ('seg_232A_01.asm', '03BF', 'mov dx, ax'),
    ('seg_232A_01.asm', '03C1', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '03C4', 'xor ah, ah'),
    ('seg_232A_01.asm', '03C6', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '03CA', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '03CD', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '03D0', 'add di, ax'),
    ('seg_232A_01.asm', '03D2', 'add di, dx'),
    ('seg_232A_01.asm', '03D4', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '03D8', 'push es'),
    ('seg_232A_01.asm', '03D9', 'push di'),
    ('seg_232A_01.asm', '03DA', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '03DD', 'push ax'),
    ('seg_232A_01.asm', '03DE', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '03E2', 'xor ah, ah'),
    ('seg_232A_01.asm', '03E4', 'push ax'),
    ('seg_232A_01.asm', '03E5', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '03EA', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '03EE', 'push ss'),
    ('seg_232A_01.asm', '03EF', 'push di'),
    ('seg_232A_01.asm', '03F0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '03F3', 'xor ah, ah'),
    ('seg_232A_01.asm', '03F5', 'shl ax, 1'),
    ('seg_232A_01.asm', '03F7', 'mov dx, ax'),
    ('seg_232A_01.asm', '03F9', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '03FC', 'xor ah, ah'),
    ('seg_232A_01.asm', '03FE', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0402', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0405', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0408', 'add di, ax'),
    ('seg_232A_01.asm', '040A', 'add di, dx'),
    ('seg_232A_01.asm', '040C', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0410', 'push es'),
    ('seg_232A_01.asm', '0411', 'push di'),
    ('seg_232A_01.asm', '0412', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '0417', 'leave'),
    ('seg_232A_01.asm', '0418', 'retf 0xc'),
    ('seg_232A_01.asm', '041B', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '041F', 'mov bx, ss'),
    ('seg_232A_01.asm', '0421', 'mov es, bx'),
    ('seg_232A_01.asm', '0423', 'mov bx, ds'),
    ('seg_232A_01.asm', '0425', 'cld'),
    ('seg_232A_01.asm', '0426', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '042A', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '042D', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '042E', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '042F', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0430', 'xor ch, ch'),
    ('seg_232A_01.asm', '0432', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0434', 'mov ds, bx'),
    ('seg_232A_01.asm', '0436', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '0439', 'xor ah, ah'),
    ('seg_232A_01.asm', '043B', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '043E', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0441', 'xor ah, ah'),
    ('seg_232A_01.asm', '0443', 'shl ax, 1'),
    ('seg_232A_01.asm', '0445', 'mov dx, ax'),
    ('seg_232A_01.asm', '0447', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '044A', 'xor ah, ah'),
    ('seg_232A_01.asm', '044C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0450', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0453', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0456', 'add di, ax'),
    ('seg_232A_01.asm', '0458', 'add di, dx'),
    ('seg_232A_01.asm', '045A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '045E', 'push es'),
    ('seg_232A_01.asm', '045F', 'push di'),
    ('seg_232A_01.asm', '0460', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '0463', 'push ax'),
    ('seg_232A_01.asm', '0464', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0468', 'xor ah, ah'),
    ('seg_232A_01.asm', '046A', 'push ax'),
    ('seg_232A_01.asm', '046B', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '0470', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0474', 'push ss'),
    ('seg_232A_01.asm', '0475', 'push di'),
    ('seg_232A_01.asm', '0476', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0479', 'xor ah, ah'),
    ('seg_232A_01.asm', '047B', 'shl ax, 1'),
    ('seg_232A_01.asm', '047D', 'mov dx, ax'),
    ('seg_232A_01.asm', '047F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0482', 'xor ah, ah'),
    ('seg_232A_01.asm', '0484', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0488', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '048B', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '048E', 'add di, ax'),
    ('seg_232A_01.asm', '0490', 'add di, dx'),
    ('seg_232A_01.asm', '0492', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0496', 'push es'),
    ('seg_232A_01.asm', '0497', 'push di'),
    ('seg_232A_01.asm', '0498', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '049D', 'leave'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_232A_01.asm', '07C9', 'enter 0x16, 0'),
    ('seg_232A_01.asm', '07CD', 'push word ptr [bp + 8]'),
    ('seg_232A_01.asm', '07D0', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '07D3', 'push 0'),
    ('seg_232A_01.asm', '07D5', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07D8', 'push ss'),
    ('seg_232A_01.asm', '07D9', 'push di'),
    ('seg_232A_01.asm', '07DA', 'push 0x14'),
    ('seg_232A_01.asm', '07DC', 'call far 26C9:190A'),
    ('seg_232A_01.asm', '07E1', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07E4', 'push ss'),
    ('seg_232A_01.asm', '07E5', 'push di'),
    ('seg_232A_01.asm', '07E6', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '07E9', 'push es'),
    ('seg_232A_01.asm', '07EA', 'push di'),
    ('seg_232A_01.asm', '07EB', 'push 0x14'),
    ('seg_232A_01.asm', '07ED', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '07F2', 'leave'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
    ('seg_26C9_02.asm', '0BD2', 'cld'),
    ('seg_26C9_02.asm', '0BD3', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0BD5', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0BD7', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0BDB', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BDF', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0BE2', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0BE4', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BE5', 'add byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BE8', 'jae 0xbf2'),
    ('seg_26C9_02.asm', '0BEA', 'mov byte ptr es:[di], 0xff'),
    ('seg_26C9_02.asm', '0BEE', 'mov al, cl'),
    ('seg_26C9_02.asm', '0BF0', 'not al'),
    ('seg_26C9_02.asm', '0BF2', 'add di, cx'),
    ('seg_26C9_02.asm', '0BF4', 'inc di'),
    ('seg_26C9_02.asm', '0BF5', 'mov cl, al'),
    ('seg_26C9_02.asm', '0BF7', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BF9', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_26C9_02.asm', '0B6D', 'cld'),
    ('seg_26C9_02.asm', '0B6E', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B70', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B72', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0B76', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0B7A', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B7E', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B7F', 'cmp al, cl'),
    ('seg_26C9_02.asm', '0B81', 'jbe 0xb85'),
    ('seg_26C9_02.asm', '0B83', 'mov al, cl'),
    ('seg_26C9_02.asm', '0B85', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B86', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B88', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B8A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B8C', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B8E', 'retf 0xa'),
]

DATA_LINES = [   # (file, address, the listing's bytes): the one-letter strings that 17DC and 00C1 append
    ('seg_0006_03.asm', '17DA', 'db 01 2F'),
    ('seg_1B55_01.asm', '00BF', 'db 01 30'),
]
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xD1, 14): 'dd1582d3ed94a39db25afed8fef6657cfaa732caa3825bee7a89e481c2d3199b',        # DS:00D1 the rows of the cups, DS:00DA the columns of the cups, DS:00DB the columns of the leagues
    (0xBD, 20): 'a3325fdde7c885390f4ea240fb48594d04a65c3ce947b0423845a0a205994f9f',        # DS:00BD and DS:00C7: the index of a round from the entry's number
    (0x24, 154): 'a817961410938af61063c302f640a537670e516de4d94385a4949d4abafa1259',       # DS:0024: eleven strings of 14 bytes (the rounds)
    (0xA23C, 8): 'f77741d3ce4d2921ce7beef56954209d0b43e2f661967417b706fc772965a7ff',       # DS:A23C: the colour of each level (F179)
    (0x8324, 737): '2ead34bcc3950025f35650a4bd781b8046ec9d9bcb89a5e01671eb3b7dff4012',     # DS:8324: the stored screen
}
CUP_ROW, CUP_COL, LEAGUE_COL = 0xD1, 0xDA, 0xDB      # the tables of 17DC: the row of kind k at DS:00D1 + k, the column of the cup's byte j at DS:00DA + j, the column of place p at DS:00DB + p
ROUND_AT, ROUND_SIZE = 0x24, 14                      # 16B7: the string DS:0024 + 14 index
KIND_ONE, KIND_TWO = 0xBD, 0xC7                      # 16B7: DS:00BD + v (the kinds 7 and 8), DS:00C7 + v (the kind 6)
LEVEL_COLOUR = 0xA23C
FIELD = 15                                           # 0EE3: the dashes DS:0F10, 15 cells
DASH_COLOUR = 9                                      # 0EE3: `push 9` before the 041B of the dashes
OWN_COLOUR = 0xF                                     # 175A: the colour of the own club's name (17A4)
YEAR_COLOUR, YEAR_ROW, YEAR_COL = 0xE, 1, 0x4A       # 17DC: push 0xE ... push 1, push 0x4A
OWN_ROW, OWN_COL = 4, 0x3B                           # 1985 ... 198F: the own club's field
BEST_COL, PLACE_COL = 0x3B, 0x4C                     # the own best (1A1B) and the right end of the place (19C4)
LABEL_COL, LEAGUE_ROW = 5, 0x11                      # 18EE: the division's label at column 5, the leagues' rows 0x11 + level
MANAGER = 1                                          # [DS:D7D2 + 4]: the first manager (the entry at 0x20 + 9 manager)
BG = (0, 40, 0)
CELL = T246.CELL
SHOTS = ['r%02d' % n for n in range(1, len(SPEC.SPEC) + 1)] + ['r%02d-again' % len(SPEC.SPEC)]
SHOT_FILES = [s + '.png' for s in SHOTS]
PALETTE = {         # the colour attribute -> the pixels of its text in the screenshots (the game's own palette; measured on the frame and the fields)
    2: (0, 170, 0), 3: (0, 170, 170), 4: (170, 0, 0), 5: (85, 101, 73), 6: (215, 81, 0), 7: (170, 170, 170), 9: (85, 85, 255),
    11: (85, 255, 255), 12: (255, 85, 85), 14: (255, 255, 85), 15: (239, 239, 239),
}


def listing_errors():
    errs, cache = [], {}
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for name, addr, text in DATA_LINES:
        lines = [ln for ln in (T216.CODE / name).read_text().splitlines() if ln.startswith(addr + ' ')]
        if not lines or text not in lines[0]:
            errs.append(f'{name} {addr}: {text}')
    for (a, n), want in TABLE_SHAS.items():
        if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want:
            errs.append(f'DS:{a:X}')
    if bytes(DS[0xF10 + i] for i in range(16)) != b'\x0f' + b'-' * 15:
        errs.append('DS:0F10')
    return errs


def table(at, n):
    return [DS[at + i] for i in range(n)]


def level_colour(level):
    """`DS:A23C[level]`: 14, 3, 2, 12, 6, 5, 4, 0 (F179)."""
    return DS[LEVEL_COLOUR + level]


def round_text(index):
    at = ROUND_AT + ROUND_SIZE * index
    return bytes(DS[at + 1 + i] for i in range(DS[at])).decode('latin1')


def round_of(kind, v):
    """16B7 (16D7 ... 1740): the round's index for how far the club went in the kind: the number plus two for the kinds 3 and 4, DS:00C7[v] for the kind 6, DS:00BD[v] for 7 and 8."""
    if kind in (3, 4):
        return v + 2
    return DS[(KIND_TWO if kind == 6 else KIND_ONE) + v]


def year_text(year):
    """17DC (17FC ... 1836): the year less three, a `/`, the year less two modulo 100 as two digits (1B55:00C1, 0103 ... 0106: a `0` before a single digit)."""
    return f'{year - 3}/{(year - 2) % 100:02d}'


def entry_of(rec, manager=None):
    at = 0x20 + 9 * (MANAGER if manager is None else manager)
    return list(rec[at:at + 9])


def draws(rec, manager=None):
    """What 17DC writes for a record: ('text', row, col, text, colour) exact, ('end', row, col, text, colour) ending on the column, ('field', row, col, club, colour) 15 cells (the club's name over dashes), ('label', row, col, level, colour) the division's name."""
    out = []
    year = rec[SPEC.YEAR_AT] | rec[SPEC.YEAR_AT + 1] << 8
    out.append(('text', YEAR_ROW, YEAR_COL, year_text(year), YEAR_COLOUR))
    entry = entry_of(rec, manager)
    own = entry[2]
    for kind in SPEC.KINDS:
        for j in (0, 1):
            club, colour = rec[2 * kind + j - 6], rec[2 * kind + j + 6]
            out.append(('field', DS[CUP_ROW + kind], DS[CUP_COL + j], club, OWN_COLOUR if club == own else colour))
    for k in range(5):
        out.append(('label', LEAGUE_ROW + k, LABEL_COL, k, level_colour(k)))
        for p in (1, 2, 3):
            club = rec[0x17 + 3 * k + p]
            out.append(('field', LEAGUE_ROW + k, DS[LEAGUE_COL + p], club, OWN_COLOUR if club == own else level_colour(k)))
    if own:
        level, place = entry[0], entry[1]
        out.append(('field', OWN_ROW, OWN_COL, own, OWN_COLOUR))
        out.append(('end', LEAGUE_ROW + level, PLACE_COL, str(place), level_colour(level)))
        for kind in (3, 4, 6, 7, 8):
            v = entry[kind]
            if v:
                index = round_of(kind, v)
                if index == 8 and rec[2 * kind - 5] == own:
                    index = 10
                out.append(('text', DS[CUP_ROW + kind], BEST_COL, round_text(index), level_colour(level)))
    return out


# ---------------------------------------------------------------- the screens

def frame():
    buf = bytearray(T216.CELLS)
    T216.decode_block(0x8324, buf)
    return buf


@functools.lru_cache(maxsize=None)
def cells_of(png):
    """{(row, column): (mask, colours)} of the 25 x 80 text cells of a screenshot: the mask is the 144 pixels of the cell, each True when it is ink (not of the background), the colours their RGB values."""
    rows = T246.pixels(png)
    out = {}
    for r in range(25):
        for c in range(80):
            bits, colours = [], set()
            for y in range(CELL[0]):
                line = rows[r * CELL[0] + y]
                for x in range(CELL[1]):
                    p = tuple(line[3 * (c * CELL[1] + x):3 * (c * CELL[1] + x) + 3])
                    bits.append(p != BG)
                    if p != BG:
                        colours.add(p)
            out[(r + 1, c + 1)] = (tuple(bits), frozenset(colours))
    return out


def expected(rec, manager=None):
    """The model of the whole screen: {(row, column): (character code, attribute)} of the exactly known cells, and the fields [(row, column, club or ('label', level), colour)] whose 15 cells are not in it."""
    buf = frame()
    grid = {(r + 1, c + 1): (buf[r * 160 + c * 2], buf[r * 160 + c * 2 + 1]) for r in range(25) for c in range(80)}
    fields = []
    for d in draws(rec, manager):
        if d[0] == 'text':
            for i, ch in enumerate(d[3]):
                grid[(d[1], d[2] + i)] = (ord(ch), d[4])
        elif d[0] == 'end':
            for i, ch in enumerate(d[3]):
                grid[(d[1], d[2] - len(d[3]) + 1 + i)] = (ord(ch), d[4])
        elif d[0] == 'field':
            fields.append((d[1], d[2], d[3], d[4]))
        else:
            fields.append((d[1], d[2], ('label', d[3]), d[4]))
    for r, c, _, _ in fields:
        for i in range(FIELD):
            grid.pop((r, c + i), None)
    return grid, fields


DASH = ord('-')
SPACE = 32


def screen_errors(rec, png, shot, glyphs, seen):
    """Every cell of the screenshot against the model of the record: the exactly known cells (ink or none, the colour, the glyph of the character: one mask for each code, `glyphs`), the 15 cells of each field
    (a club 0: the dashes in colour 9; a club: the name's colour first, then the name's colour or the dashes; the same club the same masks everywhere, `seen`)."""
    cells = cells_of(png)
    grid, fields = expected(rec)
    errs = []
    for pos, (code, attr) in sorted(grid.items()):
        if pos not in cells:
            errs.append(f'{shot} {pos}: a cell outside the screen')
            continue
        mask, colours = cells[pos]
        if code == SPACE:
            if any(mask):
                errs.append(f'{shot} {pos}: ink on a blank cell')
        elif not any(mask):
            errs.append(f'{shot} {pos}: no ink for {code:#x}')
        else:
            if attr not in PALETTE or colours != {PALETTE[attr]}:
                errs.append(f'{shot} {pos}: colours {sorted(colours)} for attribute {attr}')
            if glyphs.setdefault(code, mask) != mask:
                errs.append(f'{shot} {pos}: the glyph of {code:#x} differs')
    for row, col, who, colour in fields:
        if any((row, col + i) not in cells for i in range(FIELD)):
            errs.append(f'{shot} ({row}, {col}): a field outside the screen')
            continue
        cs = [cells[(row, col + i)] for i in range(FIELD)]
        masks = tuple(m for m, _ in cs)
        name, dash, label = PALETTE.get(colour), PALETTE[DASH_COLOUR], isinstance(who, tuple)
        if who == 0:
            if any(m != glyphs.get(DASH) or c != {dash} for m, c in cs):
                errs.append(f'{shot} ({row}, {col}): the empty field is not 15 dashes')
            continue
        if cs[0][1] != {name}:
            errs.append(f'{shot} ({row}, {col}): the first cell is not in the colour {colour}')
        for i, (m, c) in enumerate(cs):
            if not c <= ({name} if label else {name, dash}) or (dash in c and m != glyphs.get(DASH)):
                errs.append(f'{shot} ({row}, {col + i}): colours {sorted(c)}')
        if seen.setdefault(who if label else ('club', who), masks) != masks:
            errs.append(f'{shot} ({row}, {col}): the name of {who} differs')
    return errs


def spec_sha():
    return hashlib.sha256(json.dumps(SPEC.SPEC, sort_keys=True, default=str).encode()).hexdigest()


def run_errors(directory):
    """The eight records' screens and the one after the last Down: every cell against the model, the glyphs one to one with the characters, the clubs' names one to one with the club numbers, no wrap."""
    errs, glyphs, seen, pngs = [], {}, {}, {}
    for i, shot in enumerate(SHOTS):
        pngs[shot] = (directory / f'{shot}.png').read_bytes()
        rec = SPEC.record_bytes(SPEC.SPEC[min(i, len(SPEC.SPEC) - 1)])
        errs += screen_errors(rec, pngs[shot], shot, glyphs, seen)
    if len(set(glyphs.values())) != len(glyphs):
        errs.append('two characters share a glyph')
    if len({k for k in seen if k[0] == 'club'}) < 25:
        errs.append('fewer than 25 clubs shown')
    if len(set(seen.values())) != len(seen):
        errs.append('two clubs or labels share a name')
    if len({hashlib.sha256(p).hexdigest() for p in pngs.values()}) != len(SHOTS) - 1 or pngs[SHOTS[-1]] != pngs[SHOTS[-2]]:
        errs.append('the screens are not eight different ones with the last repeated')
    return errs


def make_record(run1, run2):
    a, b = Path(run1), Path(run2)
    for name in SHOT_FILES:
        if (a / name).read_bytes() != (b / name).read_bytes():
            raise SystemExit(f'{name} differs between the two runs')
    fa, fb = json.loads((a / 'files.json').read_text()), json.loads((b / 'files.json').read_text())
    if fa != fb:
        raise SystemExit('files.json differs between the two runs')
    return {'task': 'T250', 'spec_sha256': spec_sha(), 'records': fa['records'], 'manager_index': fa['manager_index'], 'managers': fa['managers'],
            'source_save_sha256': fa['source_save_sha256'], 'crafted_save_sha256': fa['crafted_save_sha256'],
            'shots': {n[:-4]: hashlib.sha256((a / n).read_bytes()).hexdigest() for n in SHOT_FILES}}


def record_errors(rec, directory=HERE / 'run-r0001'):
    errs = []
    if rec['spec_sha256'] != spec_sha():
        errs.append('spec digest')
    if rec['records'] != len(SPEC.SPEC) or rec['manager_index'] != MANAGER or rec['managers'] != 1:
        errs.append('records or manager')
    if sorted(rec['shots']) != sorted(SHOTS):
        errs.append('shots')
    for name in SHOT_FILES:
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != rec['shots'].get(name[:-4]):
            errs.append(f'{name}: digest')
    return errs or run_errors(directory)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T250 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T250 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, {len(TABLE_SHAS)} tables')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T250 FAILED:\n  ' + '\n  '.join(errs[:40]))
        print(f'T250 run ok: {len(SHOTS)} screens, every cell as the model draws it')
    return 0


if __name__ == '__main__':
    sys.exit(main())
