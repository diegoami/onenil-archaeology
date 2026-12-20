#!/usr/bin/env python3
"""T391: the lineup sort `0AB9:164F` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`sort_oracle.py`) with what
is another routine's stubbed (the runtime's swap and long division run for real).""" 
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't391_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('sort_oracle')
MODEL = _load('model')
RECORD = HERE / 'sort-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines); 24BC:0203 and 26C9:0A67 run for real
    ('0AB9', '164F'): ('seg_0AB9_03.asm', '77ef0d17df950ac0d20aea6d15657d4f83f1d7b11eafc94c2466e1ac237b913a', 353),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
    ('26C9', '0A67'): ('seg_26C9_02.asm', '94a7ef4165d590d0174e6e96ec2a7c393006272bc9209df50b06791509905ba7', 97),
}
CITED = [   # (file, address, the listing's text): every instruction of 164F
    ('seg_0AB9_03.asm', '164F', 'enter 0x24, 0'),
    ('seg_0AB9_03.asm', '1653', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_03.asm', '1657', 'jmp 0x165c'),
    ('seg_0AB9_03.asm', '1659', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '165C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '165F', 'cwde'),
    ('seg_0AB9_03.asm', '1660', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1662', 'shl di, 1'),
    ('seg_0AB9_03.asm', '1664', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_03.asm', '1669', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_03.asm', '166D', 'add di, ax'),
    ('seg_0AB9_03.asm', '166F', 'add di, 0xffc2'),
    ('seg_0AB9_03.asm', '1673', 'mov word ptr [bp - 0x1c], di'),
    ('seg_0AB9_03.asm', '1676', 'mov word ptr [bp - 0x1a], es'),
    ('seg_0AB9_03.asm', '1679', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '167B', 'mov word ptr [bp - 0x18], ax'),
    ('seg_0AB9_03.asm', '167E', 'mov word ptr [bp - 0x16], ax'),
    ('seg_0AB9_03.asm', '1681', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_03.asm', '1686', 'jmp 0x168b'),
    ('seg_0AB9_03.asm', '1688', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '168B', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '168E', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '1690', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '1693', 'add di, ax'),
    ('seg_0AB9_03.asm', '1695', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_03.asm', '1699', 'shl ax, 3'),
    ('seg_0AB9_03.asm', '169C', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_03.asm', '16A0', 'add di, ax'),
    ('seg_0AB9_03.asm', '16A2', 'mov word ptr [bp - 0x20], di'),
    ('seg_0AB9_03.asm', '16A5', 'mov word ptr [bp - 0x1e], es'),
    ('seg_0AB9_03.asm', '16A8', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '16AB', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '16AD', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '16B0', 'add di, ax'),
    ('seg_0AB9_03.asm', '16B2', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_03.asm', '16B6', 'call far 1B55:4F89'),
    ('seg_0AB9_03.asm', '16BB', 'or al, al'),
    ('seg_0AB9_03.asm', '16BD', 'jne 0x16d0'),
    ('seg_0AB9_03.asm', '16BF', 'les di, ptr [bp - 0x20]'),
    ('seg_0AB9_03.asm', '16C2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_03.asm', '16C6', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '16C8', 'xor dx, dx'),
    ('seg_0AB9_03.asm', '16CA', 'add word ptr [bp - 0x18], ax'),
    ('seg_0AB9_03.asm', '16CD', 'adc word ptr [bp - 0x16], dx'),
    ('seg_0AB9_03.asm', '16D0', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_03.asm', '16D4', 'jne 0x1688'),
    ('seg_0AB9_03.asm', '16D6', 'mov ax, word ptr [bp - 0x18]'),
    ('seg_0AB9_03.asm', '16D9', 'mov dx, word ptr [bp - 0x16]'),
    ('seg_0AB9_03.asm', '16DC', 'mov cx, 0x16'),
    ('seg_0AB9_03.asm', '16DF', 'xor bx, bx'),
    ('seg_0AB9_03.asm', '16E1', 'call far 26C9:0A67'),
    ('seg_0AB9_03.asm', '16E6', 'add ax, 1'),
    ('seg_0AB9_03.asm', '16E9', 'adc dx, 0'),
    ('seg_0AB9_03.asm', '16EC', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '16EE', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_03.asm', '16F2', 'mov al, 0'),
    ('seg_0AB9_03.asm', '16F4', 'jne 0x16f7'),
    ('seg_0AB9_03.asm', '16F6', 'inc ax'),
    ('seg_0AB9_03.asm', '16F7', 'cwde'),
    ('seg_0AB9_03.asm', '16F8', 'mov di, ax'),
    ('seg_0AB9_03.asm', '16FA', 'shl di, 1'),
    ('seg_0AB9_03.asm', '16FC', 'mov word ptr [di - 0x2ed6], dx'),
    ('seg_0AB9_03.asm', '1700', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_03.asm', '1705', 'jmp 0x170a'),
    ('seg_0AB9_03.asm', '1707', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '170A', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '170D', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '170F', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '1712', 'add di, ax'),
    ('seg_0AB9_03.asm', '1714', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_03.asm', '1718', 'shl ax, 3'),
    ('seg_0AB9_03.asm', '171B', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_03.asm', '171F', 'add di, ax'),
    ('seg_0AB9_03.asm', '1721', 'mov word ptr [bp - 0x20], di'),
    ('seg_0AB9_03.asm', '1724', 'mov word ptr [bp - 0x1e], es'),
    ('seg_0AB9_03.asm', '1727', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '172A', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '172C', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '172F', 'add di, ax'),
    ('seg_0AB9_03.asm', '1731', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_03.asm', '1736', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_03.asm', '173A', 'add di, ax'),
    ('seg_0AB9_03.asm', '173C', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '173F', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '1741', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '1744', 'add di, ax'),
    ('seg_0AB9_03.asm', '1746', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_03.asm', '174A', 'call far 1B55:4F89'),
    ('seg_0AB9_03.asm', '174F', 'or al, al'),
    ('seg_0AB9_03.asm', '1751', 'je 0x175c'),
    ('seg_0AB9_03.asm', '1753', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1756', 'mov byte ptr [bp + di - 0x15], 0xe'),
    ('seg_0AB9_03.asm', '175A', 'jmp 0x1769'),
    ('seg_0AB9_03.asm', '175C', 'les di, ptr [bp - 0x20]'),
    ('seg_0AB9_03.asm', '175F', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_03.asm', '1763', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1766', 'mov byte ptr [bp + di - 0x15], al'),
    ('seg_0AB9_03.asm', '1769', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_03.asm', '176D', 'jne 0x1707'),
    ('seg_0AB9_03.asm', '176F', 'mov word ptr [bp - 6], 1'),
    ('seg_0AB9_03.asm', '1774', 'jmp 0x1779'),
    ('seg_0AB9_03.asm', '1776', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1779', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '177C', 'inc ax'),
    ('seg_0AB9_03.asm', '177D', 'cmp ax, 0xb'),
    ('seg_0AB9_03.asm', '1780', 'jbe 0x1785'),
    ('seg_0AB9_03.asm', '1782', 'jmp 0x192e'),
    ('seg_0AB9_03.asm', '1785', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1788', 'jmp 0x178d'),
    ('seg_0AB9_03.asm', '178A', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '178D', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1790', 'mov al, byte ptr [bp + di - 0x15]'),
    ('seg_0AB9_03.asm', '1793', 'mov di, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1796', 'cmp al, byte ptr [bp + di - 0x15]'),
    ('seg_0AB9_03.asm', '1799', 'jb 0x179e'),
    ('seg_0AB9_03.asm', '179B', 'jmp 0x1925'),
    ('seg_0AB9_03.asm', '179E', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '17A1', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '17A3', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '17A6', 'add di, ax'),
    ('seg_0AB9_03.asm', '17A8', 'add di, 0xfffe'),
    ('seg_0AB9_03.asm', '17AC', 'push es'),
    ('seg_0AB9_03.asm', '17AD', 'push di'),
    ('seg_0AB9_03.asm', '17AE', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '17B1', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '17B3', 'les di, ptr [bp - 0x1c]'),
    ('seg_0AB9_03.asm', '17B6', 'add di, ax'),
    ('seg_0AB9_03.asm', '17B8', 'add di, 0xfffe'),
    ('seg_0AB9_03.asm', '17BC', 'push es'),
    ('seg_0AB9_03.asm', '17BD', 'push di'),
    ('seg_0AB9_03.asm', '17BE', 'push 2'),
    ('seg_0AB9_03.asm', '17C0', 'call far 24BC:0203'),
    ('seg_0AB9_03.asm', '17C5', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '17C8', 'lea di, [bp + di - 0x15]'),
    ('seg_0AB9_03.asm', '17CB', 'push ss'),
    ('seg_0AB9_03.asm', '17CC', 'push di'),
    ('seg_0AB9_03.asm', '17CD', 'mov di, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '17D0', 'lea di, [bp + di - 0x15]'),
    ('seg_0AB9_03.asm', '17D3', 'push ss'),
    ('seg_0AB9_03.asm', '17D4', 'push di'),
    ('seg_0AB9_03.asm', '17D5', 'push 1'),
    ('seg_0AB9_03.asm', '17D7', 'call far 24BC:0203'),
    ('seg_0AB9_03.asm', '17DC', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '17DF', 'cwde'),
    ('seg_0AB9_03.asm', '17E0', 'mov di, ax'),
    ('seg_0AB9_03.asm', '17E2', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '17E6', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '17E8', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '17EB', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '17EE', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '17F2', 'push ds'),
    ('seg_0AB9_03.asm', '17F3', 'push di'),
    ('seg_0AB9_03.asm', '17F4', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '17F7', 'cwde'),
    ('seg_0AB9_03.asm', '17F8', 'mov di, ax'),
    ('seg_0AB9_03.asm', '17FA', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '17FE', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1800', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1803', 'imul di, ax, 0x19'),
    ('seg_0AB9_03.asm', '1806', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '180A', 'push ds'),
    ('seg_0AB9_03.asm', '180B', 'push di'),
    ('seg_0AB9_03.asm', '180C', 'push 0x19'),
    ('seg_0AB9_03.asm', '180E', 'call far 24BC:0203'),
    ('seg_0AB9_03.asm', '1813', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1816', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '1818', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '181A', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '181D', 'cwde'),
    ('seg_0AB9_03.asm', '181E', 'imul di, ax, 0x28'),
    ('seg_0AB9_03.asm', '1821', 'add di, dx'),
    ('seg_0AB9_03.asm', '1823', 'add di, 0xd146'),
    ('seg_0AB9_03.asm', '1827', 'push ds'),
    ('seg_0AB9_03.asm', '1828', 'push di'),
    ('seg_0AB9_03.asm', '1829', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '182C', 'shl ax, 1'),
    ('seg_0AB9_03.asm', '182E', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1830', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1833', 'cwde'),
    ('seg_0AB9_03.asm', '1834', 'imul di, ax, 0x28'),
    ('seg_0AB9_03.asm', '1837', 'add di, dx'),
    ('seg_0AB9_03.asm', '1839', 'add di, 0xd146'),
    ('seg_0AB9_03.asm', '183D', 'push ds'),
    ('seg_0AB9_03.asm', '183E', 'push di'),
    ('seg_0AB9_03.asm', '183F', 'push 2'),
    ('seg_0AB9_03.asm', '1841', 'call far 24BC:0203'),
    ('seg_0AB9_03.asm', '1846', 'mov dx, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1849', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '184C', 'cwde'),
    ('seg_0AB9_03.asm', '184D', 'imul di, ax, 0x14'),
    ('seg_0AB9_03.asm', '1850', 'add di, dx'),
    ('seg_0AB9_03.asm', '1852', 'add di, 0xd197'),
    ('seg_0AB9_03.asm', '1856', 'push ds'),
    ('seg_0AB9_03.asm', '1857', 'push di'),
    ('seg_0AB9_03.asm', '1858', 'mov dx, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '185B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '185E', 'cwde'),
    ('seg_0AB9_03.asm', '185F', 'imul di, ax, 0x14'),
    ('seg_0AB9_03.asm', '1862', 'add di, dx'),
    ('seg_0AB9_03.asm', '1864', 'add di, 0xd197'),
    ('seg_0AB9_03.asm', '1868', 'push ds'),
    ('seg_0AB9_03.asm', '1869', 'push di'),
    ('seg_0AB9_03.asm', '186A', 'push 1'),
    ('seg_0AB9_03.asm', '186C', 'call far 24BC:0203'),
    ('seg_0AB9_03.asm', '1871', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1874', 'cwde'),
    ('seg_0AB9_03.asm', '1875', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1877', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '187B', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '187D', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1880', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '1882', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '1885', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1887', 'cmp ax, dx'),
    ('seg_0AB9_03.asm', '1889', 'jne 0x189f'),
    ('seg_0AB9_03.asm', '188B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '188E', 'cwde'),
    ('seg_0AB9_03.asm', '188F', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1891', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1895', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1897', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '189A', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_03.asm', '189D', 'jmp 0x18cb'),
    ('seg_0AB9_03.asm', '189F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '18A2', 'cwde'),
    ('seg_0AB9_03.asm', '18A3', 'mov di, ax'),
    ('seg_0AB9_03.asm', '18A5', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '18A9', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18AB', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '18AE', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '18B0', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_03.asm', '18B3', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18B5', 'cmp ax, dx'),
    ('seg_0AB9_03.asm', '18B7', 'jne 0x18cb'),
    ('seg_0AB9_03.asm', '18B9', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '18BC', 'cwde'),
    ('seg_0AB9_03.asm', '18BD', 'mov di, ax'),
    ('seg_0AB9_03.asm', '18BF', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '18C3', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18C5', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '18C8', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_03.asm', '18CB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '18CE', 'cwde'),
    ('seg_0AB9_03.asm', '18CF', 'mov di, ax'),
    ('seg_0AB9_03.asm', '18D1', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '18D5', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18D7', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '18DA', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '18DC', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_03.asm', '18DF', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18E1', 'cmp ax, dx'),
    ('seg_0AB9_03.asm', '18E3', 'jne 0x18f9'),
    ('seg_0AB9_03.asm', '18E5', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '18E8', 'cwde'),
    ('seg_0AB9_03.asm', '18E9', 'mov di, ax'),
    ('seg_0AB9_03.asm', '18EB', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '18EF', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '18F1', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '18F4', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_03.asm', '18F7', 'jmp 0x1925'),
    ('seg_0AB9_03.asm', '18F9', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '18FC', 'cwde'),
    ('seg_0AB9_03.asm', '18FD', 'mov di, ax'),
    ('seg_0AB9_03.asm', '18FF', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1903', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1905', 'add ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1908', 'mov dx, ax'),
    ('seg_0AB9_03.asm', '190A', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_03.asm', '190D', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '190F', 'cmp ax, dx'),
    ('seg_0AB9_03.asm', '1911', 'jne 0x1925'),
    ('seg_0AB9_03.asm', '1913', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1916', 'cwde'),
    ('seg_0AB9_03.asm', '1917', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1919', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '191D', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '191F', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1922', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_03.asm', '1925', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_03.asm', '1929', 'je 0x192e'),
    ('seg_0AB9_03.asm', '192B', 'jmp 0x178a'),
    ('seg_0AB9_03.asm', '192E', 'cmp word ptr [bp - 6], 0xa'),
    ('seg_0AB9_03.asm', '1932', 'je 0x1937'),
    ('seg_0AB9_03.asm', '1934', 'jmp 0x1776'),
    ('seg_0AB9_03.asm', '1937', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '193A', 'cwde'),
    ('seg_0AB9_03.asm', '193B', 'mov di, ax'),
    ('seg_0AB9_03.asm', '193D', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1941', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1943', 'add ax, 0xb'),
    ('seg_0AB9_03.asm', '1946', 'mov word ptr [bp - 0x1e], ax'),
    ('seg_0AB9_03.asm', '1949', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '194C', 'cwde'),
    ('seg_0AB9_03.asm', '194D', 'mov di, ax'),
    ('seg_0AB9_03.asm', '194F', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_03.asm', '1953', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1955', 'inc ax'),
    ('seg_0AB9_03.asm', '1956', 'cmp ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_03.asm', '1959', 'ja 0x197c'),
    ('seg_0AB9_03.asm', '195B', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '195E', 'jmp 0x1963'),
    ('seg_0AB9_03.asm', '1960', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1963', 'push word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1966', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_03.asm', '196A', 'add di, 0xccef'),
    ('seg_0AB9_03.asm', '196E', 'push ds'),
    ('seg_0AB9_03.asm', '196F', 'push di'),
    ('seg_0AB9_03.asm', '1970', 'push cs'),
    ('seg_0AB9_03.asm', '1971', 'call 0x8599'),
    ('seg_0AB9_03.asm', '1974', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1977', 'cmp ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_03.asm', '197A', 'jne 0x1960'),
    ('seg_0AB9_03.asm', '197C', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_03.asm', '1980', 'je 0x1985'),
    ('seg_0AB9_03.asm', '1982', 'jmp 0x1659'),
    ('seg_0AB9_03.asm', '1985', 'call 0x10b9'),
    ('seg_0AB9_03.asm', '1988', 'call 0x3bb'),
    ('seg_0AB9_03.asm', '198B', 'call 0x1539'),
    ('seg_0AB9_03.asm', '198E', 'call 0x3155'),
    ('seg_0AB9_03.asm', '1991', 'call 0x21d7'),
    ('seg_0AB9_03.asm', '1994', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '1996', 'mov word ptr [0xcd14], ax'),
    ('seg_0AB9_03.asm', '1999', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '199B', 'mov word ptr [0xce27], ax'),
    ('seg_0AB9_03.asm', '199E', 'leave'),
    ('seg_0AB9_03.asm', '199F', 'ret'),
]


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


CALL_SITES = {
    '164F': ('call 0x(?:164f|1164f|ffff164f)\\b', [('seg_0AB9_14.asm', '8884'), ('seg_0AB9_16.asm', 'A899'), ('seg_0AB9_17.asm', 'B0C6'), ('seg_0AB9_19.asm', 'C42D'), ('seg_0AB9_20.asm', 'D5F4'), ('seg_0AB9_20.asm', 'D8FD')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems



FUZZ = [(1, 400)]
DATA = ORACLE.data()
MASK = (0xD7BA, 0xD7D6)            # the segment's record pointers, which the oracle writes
ENTRY = 0xCCEF


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    clubs = {}
    for c in (3, 5):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.randrange(1, 60) | rng.choice([0, 0, 0x100])).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    ids = [j | h for j in range(0, 60) for h in (0, 0x100)]
    p8 = {k: bytes([rng.choice([3, 5]), 20, 0, 0, rng.randrange(256), 0, rng.choice([0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 13, 14, 0xFF]), 0]) for k in ids}
    base = [rng.choice([0, 0, 3]), rng.choice([11, 8])]
    ds = {0xD56: bytes(base), 0xD6E4: bytes([3, 0, 5, 0]), 0xD09F: bytes([rng.randrange(0, 26)]), 0xD0A0: bytes([rng.randrange(0, 26)]),
          0xD12A: bytes(4), 0xD146: bytes(rng.randrange(256) for _ in range(0x50)), 0xD197: bytes(rng.randrange(256) for _ in range(0x28)),
          0xCD14: bytes([rng.randrange(1, 256), 7]), 0xCE27: bytes([rng.randrange(1, 256), 7])}
    for k in range(1, 40):
        ds[ENTRY + 0x19 * k] = bytes(rng.randrange(256) for _ in range(0x19))
    ds[0xD09F] = bytes([base[rng.randrange(2)] + rng.randrange(1, 12)])
    ds[0xD0A0] = bytes([base[rng.randrange(2)] + rng.randrange(1, 12)])
    state = {'p8': p8, 'p15': {}, 'clubs': clubs, 'game': bytes(0x40), 'ds': ds}
    values = {'avail': [rng.choice([0, 0, 0, 1, 0x100]) for _ in range(60)]}
    return state, {}, values


def run_machine(state, args, values):
    return ORACLE.sort_squads(state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.sort_squads(state, image(state), {k: list(x) for k, x in values.items()})


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'avail':
            out.append((name, (w[0],)))
        elif name == 'place':
            out.append((name, (w[2], w[0])))                     # 8599(index, entry far pointer): the index is the first word pushed
        else:
            out.append((name, ()))
    return out


def problems_of(state, args, values, model=MODEL, label=''):
    out = run_machine(state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem, clubs = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = machine_events(out['events'])
    if got != events:
        problems.append(f'{label}: events {got[:6]}... != model {events[:6]}...')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    for club, rec in clubs.items():
        if out['clubs'][62 * (club - 1):62 * club] != rec:
            problems.append(f'{label}: the record of club {club} differs')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        problems += problems_of(state, args, values, model, f'case {n}')
    return problems


def named(**kw):
    """A hand-made state: both squads 1..11 (players `1 + slot`), the keys `p8[6]` given by `kw['keys']` (by player), everyone available (`kw['gone']` slot counts as absent)."""
    state, args, values = case(random.Random(1))
    for c in (3, 5):
        state['clubs'][c] = b''.join((k + 1).to_bytes(2, 'little') for k in range(1, 21)) + bytes(22)
    keys = kw.get('keys', [5, 4, 3, 2, 1, 0, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 9, 8, 7, 6, 5])
    for k in state['p8']:
        state['p8'][k] = bytes([state['p8'][k][0], 20, 0, 0, 22, 0, keys[(k - 1) % len(keys)], 0])
    values['avail'] = [kw.get('absent', 0)] * 60
    state['ds'][0xD56] = bytes([0, 11])
    return state, args, values


CLAIMS = [      # (name, the arguments of `named`, the number of calls by name)
    ('eleven available players of both sides: 44 availability questions, 22 placements and the five closing calls', {}, {'avail': 44, 'place': 22, 'marks': 1, 'call3bb': 1, 'call1539': 1, 'call3155': 1, 'call21d7': 1}),
    ('absent players are keyed 14 and sorted last (the same calls)', {'absent': 1}, {'avail': 44, 'place': 22}),
    ('sorted keys leave the squad as it is', {'keys': list(range(0, 21))}, {'avail': 44, 'place': 22}),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, expect in CLAIMS:
        state, args, values = named(**kw)
        out = run_machine(state, args, values)
        got = [e[0] for e in out['events']]
        for what, n in expect.items():
            if got.count(what) != n:
                problems.append(f'{name}: the machine code makes {got.count(what)} {what} calls, the claim is {n}')
        events = run_model(state, args, values, model)[0]
        if [e[0] for e in events] != got:
            problems.append(f'{name}: the model calls differ from the machine code')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    swaps = 0
    for state, args, values in cases:
        events, mem, clubs = run_model(state, args, values)
        swaps += sum(1 for club, rec in clubs.items() if rec != state['clubs'][club])
    return {'schema': 'sort/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'club_records_reordered': swaps,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T391 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T391 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code ({rec["club_records_reordered"]} club records reordered), {len(CLAIMS)} named claims, the record')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
