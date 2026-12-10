#!/usr/bin/env python3
"""T215: the PLAYER DETAILS panel's upper half (0AB9:8D6F): the header, the four condition rows, the foot and leadership words, the contract and the value (F212).

    python3 runs/T215/check.py --check       the listing, the tables and the template (committed), the six players of T50 through the model from their decoded records (committed), then (with .cache) the records read from the supplied save and the corpus of every committed details panel
    python3 runs/T215/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F212 cites are present, with the string "(Retiring this year)".
2. The tables (committed, static data dump): the position names DS:8724, the countries DS:9A2C, the words DS:8A0C, the contract words DS:0BBC, the foot words DS:0BB0, the five word-index tables DS:935B ... DS:93F0, the height, foot and row tables DS:1290, DS:129E, DS:12BA, the dashes DS:0F10 and the wage words DS:9828 are pinned by digest.
3. The template (committed, runs/T50/session-r0001/step-0029.json): the panel for the empty id, which 8D6F draws and leaves.
4. The six players (committed, panel-r0001.json: their decoded records): the model of 8D6F writes the cells of rows 2 ... 12 over the template; the result is the text of T50's six details panels, character for character (columns 1 ... 54).
5. The records and the corpus (private, .cache; rule 14): the supplied save's records of the six players are the ones the record holds; the model on every committed details panel (140 distinct) against the supplied save and the nine saves: every field the squad changes by hand or the season moves (the position, the three condition rows, the contract, the games, the value) is counted, the fixed fields must agree on all panels the saves resolve.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import re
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


T213 = _load(213)
T189, T193, T197, T211 = T213.T189, T213.T193, T213.T197, T213.T211
DS = T189.DS
RECORD = HERE / 'panel-r0001.json'
T50 = ROOT / 'runs/T50/session-r0001'
CODE = ROOT / 'static/1-0-exe/code'
COLS = 54                      # the panel's width: the scout's list stands to its right
TABLE_SHAS = {
    (0x8724, 304): 'ffcacf8a85c1cbbac40f161b32f3debae8f8bc1ce9bfc1a2ffecc2e10b42150f',
    (0x9A2C, 1856): '2a4c178e566e3f9bbc3a0c1270828923d29ad7f9a4acb4f1fced3e9fa226b7b9',
    (0x8A0C, 2384): 'd8bf23be83d063ebfcb9fa648ad323386898162e873f50260a4cf970d9e4ba11',
    (0xBB0, 12): '9f52dec5485cdfed9436a9d50c499977307a60a0853849cbe23f02788c0ccb1a',
    (0xBBC, 44): '0da737557acc56ba474d6fc79140387e055dd158705fd5f51af37baf9e543916',
    (0x935B, 149): 'bd87b278fa191aa4be5da4a9c17f0aba079189d3135f44e39c5a95d115047520',
    (0x1290, 16): 'bb97fe61666eb1b5eca221530648c8d87ae4776f7b2715ef1670be6a75f3945e',
    (0x129E, 28): '25fd63b540a5f6e681e9c1bcf279377921b06146a40322ea363200ab5073cd05',
    (0x12BA, 3): 'faee935763044f124d7526755a5058a33f9402a595994d59eddd4be8546ff201',
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',
    (0x9828, 512): '42c09d00a85bb2f60c2aa6222849933ce8c8d849138482b25f6cfe8ac57455f5',
}
TEXTS = [   # (file, address, the string)
    ('seg_0AB9_14.asm', '8D54', '(Retiring this year)'),
]

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_14.asm', '8D6F', 'enter 0x20c, 0'),
    ('seg_0AB9_14.asm', '8D73', 'mov di, 0x6734'),
    ('seg_0AB9_14.asm', '8D76', 'push ds'),
    ('seg_0AB9_14.asm', '8D77', 'push di'),
    ('seg_0AB9_14.asm', '8D78', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8D7B', 'push ds'),
    ('seg_0AB9_14.asm', '8D7C', 'push di'),
    ('seg_0AB9_14.asm', '8D7D', 'call far 232A:052F'),
    ('seg_0AB9_14.asm', '8D82', 'cmp word ptr [bp + 4], 0'),
    ('seg_0AB9_14.asm', '8D86', 'jne 0x8d91'),
    ('seg_0AB9_14.asm', '8D88', 'mov al, 1'),
    ('seg_0AB9_14.asm', '8D8A', 'or al, al'),
    ('seg_0AB9_14.asm', '8D8C', 'je 0x8d91'),
    ('seg_0AB9_14.asm', '8D8E', 'jmp 0x95af'),
    ('seg_0AB9_14.asm', '8D91', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8D94', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '8D97', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8D9B', 'add di, ax'),
    ('seg_0AB9_14.asm', '8D9D', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_14.asm', '8DA0', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_14.asm', '8DA3', 'imul ax, word ptr [bp + 4], 0xf'),
    ('seg_0AB9_14.asm', '8DA7', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_14.asm', '8DAB', 'add di, ax'),
    ('seg_0AB9_14.asm', '8DAD', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_14.asm', '8DB0', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_14.asm', '8DB3', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8DB6', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '8DB9', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '8DBD', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8DBF', 'push ax'),
    ('seg_0AB9_14.asm', '8DC0', 'call far 1B55:724A'),
    ('seg_0AB9_14.asm', '8DC5', 'push ax'),
    ('seg_0AB9_14.asm', '8DC6', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8DCA', 'push ss'),
    ('seg_0AB9_14.asm', '8DCB', 'push di'),
    ('seg_0AB9_14.asm', '8DCC', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8DCF', 'les di, ptr [0xd7aa]'),
    ('seg_0AB9_14.asm', '8DD3', 'add di, ax'),
    ('seg_0AB9_14.asm', '8DD5', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '8DD8', 'push ax'),
    ('seg_0AB9_14.asm', '8DD9', 'call far 26C9:0C6F'),
    ('seg_0AB9_14.asm', '8DDE', 'push 2'),
    ('seg_0AB9_14.asm', '8DE0', 'push 3'),
    ('seg_0AB9_14.asm', '8DE2', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8DE5', 'push ds'),
    ('seg_0AB9_14.asm', '8DE6', 'push di'),
    ('seg_0AB9_14.asm', '8DE7', 'call far 232A:041B'),
    ('seg_0AB9_14.asm', '8DEC', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8DF0', 'push ss'),
    ('seg_0AB9_14.asm', '8DF1', 'push di'),
    ('seg_0AB9_14.asm', '8DF2', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8DF5', 'call far 1B55:44DC'),
    ('seg_0AB9_14.asm', '8DFA', 'push 2'),
    ('seg_0AB9_14.asm', '8DFC', 'push 5'),
    ('seg_0AB9_14.asm', '8DFE', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8E01', 'push ds'),
    ('seg_0AB9_14.asm', '8E02', 'push di'),
    ('seg_0AB9_14.asm', '8E03', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8E08', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '8E0B', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '8E0F', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8E11', 'imul di, ax, 0x13'),
    ('seg_0AB9_14.asm', '8E14', 'add di, 0x8724'),
    ('seg_0AB9_14.asm', '8E18', 'push ds'),
    ('seg_0AB9_14.asm', '8E19', 'push di'),
    ('seg_0AB9_14.asm', '8E1A', 'push 3'),
    ('seg_0AB9_14.asm', '8E1C', 'push 8'),
    ('seg_0AB9_14.asm', '8E1E', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8E21', 'push ds'),
    ('seg_0AB9_14.asm', '8E22', 'push di'),
    ('seg_0AB9_14.asm', '8E23', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8E28', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8E2B', 'les di, ptr [0xd7ae]'),
    ('seg_0AB9_14.asm', '8E2F', 'add di, ax'),
    ('seg_0AB9_14.asm', '8E31', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '8E34', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8E36', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8E38', 'shl di, 4'),
    ('seg_0AB9_14.asm', '8E3B', 'add di, 0x9a2c'),
    ('seg_0AB9_14.asm', '8E3F', 'push ds'),
    ('seg_0AB9_14.asm', '8E40', 'push di'),
    ('seg_0AB9_14.asm', '8E41', 'push 4'),
    ('seg_0AB9_14.asm', '8E43', 'push 0xb'),
    ('seg_0AB9_14.asm', '8E45', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8E48', 'push ds'),
    ('seg_0AB9_14.asm', '8E49', 'push di'),
    ('seg_0AB9_14.asm', '8E4A', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8E4F', 'mov al, 0'),
    ('seg_0AB9_14.asm', '8E51', 'or al, al'),
    ('seg_0AB9_14.asm', '8E53', 'je 0x8e61'),
    ('seg_0AB9_14.asm', '8E55', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '8E58', 'cmp byte ptr es:[di], 0'),
    ('seg_0AB9_14.asm', '8E5C', 'jne 0x8e61'),
    ('seg_0AB9_14.asm', '8E5E', 'jmp 0x95af'),
    ('seg_0AB9_14.asm', '8E61', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8E65', 'push ss'),
    ('seg_0AB9_14.asm', '8E66', 'push di'),
    ('seg_0AB9_14.asm', '8E67', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '8E6A', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_14.asm', '8E6E', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8E70', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8E72', 'push dx'),
    ('seg_0AB9_14.asm', '8E73', 'push ax'),
    ('seg_0AB9_14.asm', '8E74', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '8E79', 'push 2'),
    ('seg_0AB9_14.asm', '8E7B', 'push 0x17'),
    ('seg_0AB9_14.asm', '8E7D', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8E80', 'push ds'),
    ('seg_0AB9_14.asm', '8E81', 'push di'),
    ('seg_0AB9_14.asm', '8E82', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8E87', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8E8B', 'push ss'),
    ('seg_0AB9_14.asm', '8E8C', 'push di'),
    ('seg_0AB9_14.asm', '8E8D', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '8E90', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_14.asm', '8E94', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8E96', 'push ax'),
    ('seg_0AB9_14.asm', '8E97', 'call far 1B55:483C'),
    ('seg_0AB9_14.asm', '8E9C', 'push dx'),
    ('seg_0AB9_14.asm', '8E9D', 'push ax'),
    ('seg_0AB9_14.asm', '8E9E', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '8EA3', 'push 4'),
    ('seg_0AB9_14.asm', '8EA5', 'push 0x2f'),
    ('seg_0AB9_14.asm', '8EA7', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8EAA', 'push ds'),
    ('seg_0AB9_14.asm', '8EAB', 'push di'),
    ('seg_0AB9_14.asm', '8EAC', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8EB1', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8EB5', 'push ss'),
    ('seg_0AB9_14.asm', '8EB6', 'push di'),
    ('seg_0AB9_14.asm', '8EB7', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8EBA', 'call far 1B55:4DC2'),
    ('seg_0AB9_14.asm', '8EBF', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8EC1', 'mov cx, 0xc'),
    ('seg_0AB9_14.asm', '8EC4', 'div cx'),
    ('seg_0AB9_14.asm', '8EC6', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8EC8', 'push dx'),
    ('seg_0AB9_14.asm', '8EC9', 'push ax'),
    ('seg_0AB9_14.asm', '8ECA', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '8ECF', 'push 4'),
    ('seg_0AB9_14.asm', '8ED1', 'push 0x22'),
    ('seg_0AB9_14.asm', '8ED3', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8ED6', 'push ds'),
    ('seg_0AB9_14.asm', '8ED7', 'push di'),
    ('seg_0AB9_14.asm', '8ED8', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8EDD', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '8EE1', 'push ss'),
    ('seg_0AB9_14.asm', '8EE2', 'push di'),
    ('seg_0AB9_14.asm', '8EE3', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8EE6', 'call far 1B55:4DC2'),
    ('seg_0AB9_14.asm', '8EEB', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8EED', 'mov cx, 0xc'),
    ('seg_0AB9_14.asm', '8EF0', 'div cx'),
    ('seg_0AB9_14.asm', '8EF2', 'xchg dx, ax'),
    ('seg_0AB9_14.asm', '8EF3', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8EF5', 'push dx'),
    ('seg_0AB9_14.asm', '8EF6', 'push ax'),
    ('seg_0AB9_14.asm', '8EF7', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '8EFC', 'push 4'),
    ('seg_0AB9_14.asm', '8EFE', 'push 0x25'),
    ('seg_0AB9_14.asm', '8F00', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8F03', 'push ds'),
    ('seg_0AB9_14.asm', '8F04', 'push di'),
    ('seg_0AB9_14.asm', '8F05', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '8F0A', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '8F0D', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '8F11', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8F13', 'add ax, 5'),
    ('seg_0AB9_14.asm', '8F16', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '8F18', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_14.asm', '8F1C', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8F1E', 'cmp ax, dx'),
    ('seg_0AB9_14.asm', '8F20', 'jl 0x8f35'),
    ('seg_0AB9_14.asm', '8F22', 'mov di, 0x8d54'),
    ('seg_0AB9_14.asm', '8F25', 'push cs'),
    ('seg_0AB9_14.asm', '8F26', 'push di'),
    ('seg_0AB9_14.asm', '8F27', 'push 0xb'),
    ('seg_0AB9_14.asm', '8F29', 'push 0x20'),
    ('seg_0AB9_14.asm', '8F2B', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8F2E', 'push ds'),
    ('seg_0AB9_14.asm', '8F2F', 'push di'),
    ('seg_0AB9_14.asm', '8F30', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8F35', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '8F38', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '8F3C', 'cwde'),
    ('seg_0AB9_14.asm', '8F3D', 'cdq'),
    ('seg_0AB9_14.asm', '8F3E', 'push dx'),
    ('seg_0AB9_14.asm', '8F3F', 'push ax'),
    ('seg_0AB9_14.asm', '8F40', 'push 0'),
    ('seg_0AB9_14.asm', '8F42', 'push 0x20'),
    ('seg_0AB9_14.asm', '8F44', 'call far 24BC:04FA'),
    ('seg_0AB9_14.asm', '8F49', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8F4B', 'mov al, byte ptr [di - 0x6ca5]'),
    ('seg_0AB9_14.asm', '8F4F', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8F51', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8F53', 'shl di, 4'),
    ('seg_0AB9_14.asm', '8F56', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '8F5A', 'push ds'),
    ('seg_0AB9_14.asm', '8F5B', 'push di'),
    ('seg_0AB9_14.asm', '8F5C', 'push 6'),
    ('seg_0AB9_14.asm', '8F5E', 'push 0xe'),
    ('seg_0AB9_14.asm', '8F60', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8F63', 'push ds'),
    ('seg_0AB9_14.asm', '8F64', 'push di'),
    ('seg_0AB9_14.asm', '8F65', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8F6A', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '8F6D', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_14.asm', '8F72', 'jne 0x8f9c'),
    ('seg_0AB9_14.asm', '8F74', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_14.asm', '8F78', 'cwde'),
    ('seg_0AB9_14.asm', '8F79', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8F7B', 'mov al, byte ptr [di - 0x6c60]'),
    ('seg_0AB9_14.asm', '8F7F', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8F81', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8F83', 'shl di, 4'),
    ('seg_0AB9_14.asm', '8F86', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '8F8A', 'push ds'),
    ('seg_0AB9_14.asm', '8F8B', 'push di'),
    ('seg_0AB9_14.asm', '8F8C', 'push 7'),
    ('seg_0AB9_14.asm', '8F8E', 'push 0xe'),
    ('seg_0AB9_14.asm', '8F90', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8F93', 'push ds'),
    ('seg_0AB9_14.asm', '8F94', 'push di'),
    ('seg_0AB9_14.asm', '8F95', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8F9A', 'jmp 0x8fc5'),
    ('seg_0AB9_14.asm', '8F9C', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '8F9F', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '8FA3', 'cwde'),
    ('seg_0AB9_14.asm', '8FA4', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8FA6', 'mov al, byte ptr [di - 0x6c60]'),
    ('seg_0AB9_14.asm', '8FAA', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8FAC', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8FAE', 'shl di, 4'),
    ('seg_0AB9_14.asm', '8FB1', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '8FB5', 'push ds'),
    ('seg_0AB9_14.asm', '8FB6', 'push di'),
    ('seg_0AB9_14.asm', '8FB7', 'push 7'),
    ('seg_0AB9_14.asm', '8FB9', 'push 0xe'),
    ('seg_0AB9_14.asm', '8FBB', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8FBE', 'push ds'),
    ('seg_0AB9_14.asm', '8FBF', 'push di'),
    ('seg_0AB9_14.asm', '8FC0', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8FC5', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '8FC8', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_14.asm', '8FCC', 'cwde'),
    ('seg_0AB9_14.asm', '8FCD', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8FCF', 'mov al, byte ptr [di - 0x6c3e]'),
    ('seg_0AB9_14.asm', '8FD3', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8FD5', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8FD7', 'shl di, 4'),
    ('seg_0AB9_14.asm', '8FDA', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '8FDE', 'push ds'),
    ('seg_0AB9_14.asm', '8FDF', 'push di'),
    ('seg_0AB9_14.asm', '8FE0', 'push 8'),
    ('seg_0AB9_14.asm', '8FE2', 'push 0xe'),
    ('seg_0AB9_14.asm', '8FE4', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '8FE7', 'push ds'),
    ('seg_0AB9_14.asm', '8FE8', 'push di'),
    ('seg_0AB9_14.asm', '8FE9', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '8FEE', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8FF1', 'call far 1B55:4E0C'),
    ('seg_0AB9_14.asm', '8FF6', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8FF8', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8FFA', 'mov al, byte ptr [di - 0x6c84]'),
    ('seg_0AB9_14.asm', '8FFE', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9000', 'mov di, ax'),
    ('seg_0AB9_14.asm', '9002', 'shl di, 4'),
    ('seg_0AB9_14.asm', '9005', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '9009', 'push ds'),
    ('seg_0AB9_14.asm', '900A', 'push di'),
    ('seg_0AB9_14.asm', '900B', 'push 9'),
    ('seg_0AB9_14.asm', '900D', 'push 0xe'),
    ('seg_0AB9_14.asm', '900F', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9012', 'push ds'),
    ('seg_0AB9_14.asm', '9013', 'push di'),
    ('seg_0AB9_14.asm', '9014', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '9019', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '901C', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_0AB9_14.asm', '9021', 'jge 0x9044'),
    ('seg_0AB9_14.asm', '9023', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '9027', 'add di, 0x33a'),
    ('seg_0AB9_14.asm', '902B', 'push es'),
    ('seg_0AB9_14.asm', '902C', 'push di'),
    ('seg_0AB9_14.asm', '902D', 'push 0x70'),
    ('seg_0AB9_14.asm', '902F', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9032', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '9036', 'cwde'),
    ('seg_0AB9_14.asm', '9037', 'inc ax'),
    ('seg_0AB9_14.asm', '9038', 'cdq'),
    ('seg_0AB9_14.asm', '9039', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '903C', 'idiv cx'),
    ('seg_0AB9_14.asm', '903E', 'push ax'),
    ('seg_0AB9_14.asm', '903F', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9044', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9047', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_14.asm', '904C', 'jne 0x9076'),
    ('seg_0AB9_14.asm', '904E', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '9052', 'add di, 0x3da'),
    ('seg_0AB9_14.asm', '9056', 'push es'),
    ('seg_0AB9_14.asm', '9057', 'push di'),
    ('seg_0AB9_14.asm', '9058', 'push 0x40'),
    ('seg_0AB9_14.asm', '905A', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '905D', 'mov al, byte ptr es:[di + 0xe]'),
    ('seg_0AB9_14.asm', '9061', 'cwde'),
    ('seg_0AB9_14.asm', '9062', 'cdq'),
    ('seg_0AB9_14.asm', '9063', 'push dx'),
    ('seg_0AB9_14.asm', '9064', 'push ax'),
    ('seg_0AB9_14.asm', '9065', 'push 0'),
    ('seg_0AB9_14.asm', '9067', 'push 0x10'),
    ('seg_0AB9_14.asm', '9069', 'call far 24BC:04FA'),
    ('seg_0AB9_14.asm', '906E', 'push ax'),
    ('seg_0AB9_14.asm', '906F', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9074', 'jmp 0x9097'),
    ('seg_0AB9_14.asm', '9076', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '907A', 'add di, 0x3da'),
    ('seg_0AB9_14.asm', '907E', 'push es'),
    ('seg_0AB9_14.asm', '907F', 'push di'),
    ('seg_0AB9_14.asm', '9080', 'push 0x70'),
    ('seg_0AB9_14.asm', '9082', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9085', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '9089', 'cwde'),
    ('seg_0AB9_14.asm', '908A', 'inc ax'),
    ('seg_0AB9_14.asm', '908B', 'cdq'),
    ('seg_0AB9_14.asm', '908C', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '908F', 'idiv cx'),
    ('seg_0AB9_14.asm', '9091', 'push ax'),
    ('seg_0AB9_14.asm', '9092', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9097', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '909B', 'add di, 0x47a'),
    ('seg_0AB9_14.asm', '909F', 'push es'),
    ('seg_0AB9_14.asm', '90A0', 'push di'),
    ('seg_0AB9_14.asm', '90A1', 'push 0x70'),
    ('seg_0AB9_14.asm', '90A3', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '90A6', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_14.asm', '90AA', 'cwde'),
    ('seg_0AB9_14.asm', '90AB', 'inc ax'),
    ('seg_0AB9_14.asm', '90AC', 'cdq'),
    ('seg_0AB9_14.asm', '90AD', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '90B0', 'idiv cx'),
    ('seg_0AB9_14.asm', '90B2', 'push ax'),
    ('seg_0AB9_14.asm', '90B3', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '90B8', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '90BC', 'add di, 0x51a'),
    ('seg_0AB9_14.asm', '90C0', 'push es'),
    ('seg_0AB9_14.asm', '90C1', 'push di'),
    ('seg_0AB9_14.asm', '90C2', 'push 0x70'),
    ('seg_0AB9_14.asm', '90C4', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '90C7', 'call far 1B55:4E0C'),
    ('seg_0AB9_14.asm', '90CC', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '90CE', 'push ax'),
    ('seg_0AB9_14.asm', '90CF', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '90D4', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '90D7', 'mov al, byte ptr es:[di + 0xd]'),
    ('seg_0AB9_14.asm', '90DB', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '90DD', 'imul di, ax, 0xb'),
    ('seg_0AB9_14.asm', '90E0', 'add di, 0xbbc'),
    ('seg_0AB9_14.asm', '90E4', 'push ds'),
    ('seg_0AB9_14.asm', '90E5', 'push di'),
    ('seg_0AB9_14.asm', '90E6', 'push 0xb'),
    ('seg_0AB9_14.asm', '90E8', 'push 0x13'),
    ('seg_0AB9_14.asm', '90EA', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '90ED', 'push ds'),
    ('seg_0AB9_14.asm', '90EE', 'push di'),
    ('seg_0AB9_14.asm', '90EF', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '90F4', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '90F8', 'push ss'),
    ('seg_0AB9_14.asm', '90F9', 'push di'),
    ('seg_0AB9_14.asm', '90FA', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '90FD', 'mov al, byte ptr es:[di + 0xc]'),
    ('seg_0AB9_14.asm', '9101', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '9103', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '9105', 'push dx'),
    ('seg_0AB9_14.asm', '9106', 'push ax'),
    ('seg_0AB9_14.asm', '9107', 'call far 232A:07C9'),
    ('seg_0AB9_14.asm', '910C', 'push 0xc'),
    ('seg_0AB9_14.asm', '910E', 'push 0x13'),
    ('seg_0AB9_14.asm', '9110', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9113', 'push ds'),
    ('seg_0AB9_14.asm', '9114', 'push di'),
    ('seg_0AB9_14.asm', '9115', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '9285', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9288', 'push 0x17'),
    ('seg_0AB9_14.asm', '928A', 'push 0xa'),
    ('seg_0AB9_14.asm', '928C', 'call far 1B55:4C4A'),
    ('seg_0AB9_14.asm', '9291', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9294', 'call far 1B55:4E81'),
    ('seg_0AB9_14.asm', '9299', 'cwde'),
    ('seg_0AB9_14.asm', '929A', 'mov di, ax'),
    ('seg_0AB9_14.asm', '929C', 'shl di, 1'),
    ('seg_0AB9_14.asm', '929E', 'mov si, di'),
    ('seg_0AB9_14.asm', '92A0', 'shl di, 1'),
    ('seg_0AB9_14.asm', '92A2', 'add di, si'),
    ('seg_0AB9_14.asm', '92A4', 'add di, 0xbb0'),
    ('seg_0AB9_14.asm', '92A8', 'push ds'),
    ('seg_0AB9_14.asm', '92A9', 'push di'),
    ('seg_0AB9_14.asm', '92AA', 'push 6'),
    ('seg_0AB9_14.asm', '92AC', 'push 0x2a'),
    ('seg_0AB9_14.asm', '92AE', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '92B1', 'push ds'),
    ('seg_0AB9_14.asm', '92B2', 'push di'),
    ('seg_0AB9_14.asm', '92B3', 'call far 232A:0283'),
    ('seg_0AB9_14.asm', '92B8', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '92BB', 'call far 1B55:4EBF'),
    ('seg_0AB9_14.asm', '92C0', 'mov di, ax'),
    ('seg_0AB9_14.asm', '92C2', 'mov al, byte ptr [di - 0x6c1c]'),
    ('seg_0AB9_14.asm', '92C6', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '92C8', 'mov di, ax'),
    ('seg_0AB9_14.asm', '92CA', 'shl di, 4'),
    ('seg_0AB9_14.asm', '92CD', 'add di, 0x8a0c'),
    ('seg_0AB9_14.asm', '92D1', 'push ds'),
    ('seg_0AB9_14.asm', '92D2', 'push di'),
    ('seg_0AB9_14.asm', '92D3', 'push 7'),
    ('seg_0AB9_14.asm', '92D5', 'push 0x2a'),
    ('seg_0AB9_14.asm', '92D7', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '92DA', 'push ds'),
    ('seg_0AB9_14.asm', '92DB', 'push di'),
    ('seg_0AB9_14.asm', '92DC', 'call far 232A:039D'),
    ('seg_0AB9_14.asm', '92E1', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '92E5', 'add di, 0x412'),
    ('seg_0AB9_14.asm', '92E9', 'push es'),
    ('seg_0AB9_14.asm', '92EA', 'push di'),
    ('seg_0AB9_14.asm', '92EB', 'push 0x70'),
    ('seg_0AB9_14.asm', '92ED', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '92F0', 'call far 1B55:4EBF'),
    ('seg_0AB9_14.asm', '92F5', 'imul ax, ax, 0xa'),
    ('seg_0AB9_14.asm', '92F8', 'shr ax, 3'),
    ('seg_0AB9_14.asm', '92FB', 'push ax'),
    ('seg_0AB9_14.asm', '92FC', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9319', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '931C', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_0AB9_14.asm', '9321', 'jbe 0x9389'),
    ('seg_0AB9_14.asm', '9323', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9326', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '932A', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '932C', 'push ax'),
    ('seg_0AB9_14.asm', '932D', 'call far 1B55:724A'),
    ('seg_0AB9_14.asm', '9332', 'push ax'),
    ('seg_0AB9_14.asm', '9333', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '9336', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '933A', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '933C', 'imul di, ax, 0x13'),
    ('seg_0AB9_14.asm', '933F', 'add di, 0x8724'),
    ('seg_0AB9_14.asm', '9343', 'push ds'),
    ('seg_0AB9_14.asm', '9344', 'push di'),
    ('seg_0AB9_14.asm', '9345', 'push 3'),
    ('seg_0AB9_14.asm', '9347', 'push 0x23'),
    ('seg_0AB9_14.asm', '9349', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '934C', 'push ds'),
    ('seg_0AB9_14.asm', '934D', 'push di'),
    ('seg_0AB9_14.asm', '934E', 'call far 232A:041B'),
    ('seg_0AB9_14.asm', '9353', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '9356', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_14.asm', '9359', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '935D', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '935F', 'push ax'),
    ('seg_0AB9_14.asm', '9360', 'call far 1B55:724A'),
    ('seg_0AB9_14.asm', '9365', 'push ax'),
    ('seg_0AB9_14.asm', '9366', 'lea di, [bp - 0x10c]'),
    ('seg_0AB9_14.asm', '936A', 'push ss'),
    ('seg_0AB9_14.asm', '936B', 'push di'),
    ('seg_0AB9_14.asm', '936C', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '936F', 'call far 1B55:485D'),
    ('seg_0AB9_14.asm', '9374', 'push dx'),
    ('seg_0AB9_14.asm', '9375', 'push ax'),
    ('seg_0AB9_14.asm', '9376', 'call far 1B55:0F95'),
    ('seg_0AB9_14.asm', '937B', 'push 0xc'),
    ('seg_0AB9_14.asm', '937D', 'push 0x26'),
    ('seg_0AB9_14.asm', '937F', 'mov di, 0xdd5c'),
    ('seg_0AB9_14.asm', '9382', 'push ds'),
    ('seg_0AB9_14.asm', '9383', 'push di'),
    ('seg_0AB9_14.asm', '9384', 'call far 232A:041B'),
    ('seg_0AB9_14.asm', '9389', 'mov word ptr [0xdd64], 0xe'),
    ('seg_0AB9_15.asm', '95B3', 'push bp'),
    ('seg_0AB9_15.asm', '95B4', 'mov bp, sp'),
    ('seg_0AB9_15.asm', '95B6', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_15.asm', '95BB', 'je 0x95c7'),
    ('seg_0AB9_15.asm', '95BD', 'push word ptr [bp + 6]'),
    ('seg_0AB9_15.asm', '95C0', 'call far 1B55:478C'),
    ('seg_0AB9_15.asm', '95C5', 'jmp 0x95cd'),
    ('seg_0AB9_15.asm', '95C7', 'push word ptr [bp + 6]'),
    ('seg_0AB9_15.asm', '95CA', 'call 0x8d6f'),
    ('seg_0AB9_15.asm', '95CD', 'leave'),
    ('seg_0AB9_15.asm', '95CE', 'retf 2'),
    ('seg_1B55_07.asm', '44DC', 'enter 0x10, 0'),
    ('seg_1B55_07.asm', '44E0', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '44E3', 'shl ax, 1'),
    ('seg_1B55_07.asm', '44E5', 'les di, ptr [0xd7a6]'),
    ('seg_1B55_07.asm', '44E9', 'add di, ax'),
    ('seg_1B55_07.asm', '44EB', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_07.asm', '44EE', 'mov word ptr [bp - 0xe], ax'),
    ('seg_1B55_07.asm', '44F1', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '44F4', 'inc ax'),
    ('seg_1B55_07.asm', '44F5', 'shl ax, 1'),
    ('seg_1B55_07.asm', '44F7', 'les di, ptr [0xd7a6]'),
    ('seg_1B55_07.asm', '44FB', 'add di, ax'),
    ('seg_1B55_07.asm', '44FD', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_07.asm', '4500', 'mov word ptr [bp - 0x10], ax'),
    ('seg_1B55_07.asm', '4503', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4506', 'les di, ptr [0xd7a2]'),
    ('seg_1B55_07.asm', '450A', 'add di, ax'),
    ('seg_1B55_07.asm', '450C', 'push es'),
    ('seg_1B55_07.asm', '450D', 'push di'),
    ('seg_1B55_07.asm', '450E', 'lea di, [bp - 0xb]'),
    ('seg_1B55_07.asm', '4511', 'push ss'),
    ('seg_1B55_07.asm', '4512', 'push di'),
    ('seg_1B55_07.asm', '4513', 'mov ax, word ptr [bp - 0x10]'),
    ('seg_1B55_07.asm', '4516', 'sub ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4519', 'push ax'),
    ('seg_1B55_07.asm', '451A', 'call far 24BC:01C2'),
    ('seg_1B55_07.asm', '451F', 'mov ax, word ptr [bp - 0x10]'),
    ('seg_1B55_07.asm', '4522', 'sub ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4525', 'mov byte ptr [bp - 0xc], al'),
    ('seg_1B55_07.asm', '4528', 'lea di, [bp - 0xc]'),
    ('seg_1B55_07.asm', '452B', 'push ss'),
    ('seg_1B55_07.asm', '452C', 'push di'),
    ('seg_1B55_07.asm', '452D', 'les di, ptr [bp + 8]'),
    ('seg_1B55_07.asm', '4530', 'push es'),
    ('seg_1B55_07.asm', '4531', 'push di'),
    ('seg_1B55_07.asm', '4532', 'push 0xa'),
    ('seg_1B55_07.asm', '4534', 'call far 26C9:0B6D'),
    ('seg_1B55_07.asm', '483C', 'enter 4, 0'),
    ('seg_1B55_07.asm', '4840', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4843', 'shl di, 1'),
    ('seg_1B55_07.asm', '4845', 'mov ax, word ptr [di - 0x67d8]'),
    ('seg_1B55_07.asm', '4849', 'shl ax, 1'),
    ('seg_1B55_07.asm', '484B', 'xor dx, dx'),
    ('seg_1B55_07.asm', '484D', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4850', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_07.asm', '4853', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4856', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_07.asm', '4859', 'leave'),
    ('seg_1B55_07.asm', '485A', 'retf 2'),
    ('seg_1B55_08.asm', '4DC2', 'enter 6, 0'),
    ('seg_1B55_08.asm', '4DC6', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4DC9', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4DCC', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4DD0', 'add di, ax'),
    ('seg_1B55_08.asm', '4DD2', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_08.asm', '4DD5', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_08.asm', '4DD8', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4DDB', 'les di, ptr [0xd7a2]'),
    ('seg_1B55_08.asm', '4DDF', 'add di, ax'),
    ('seg_1B55_08.asm', '4DE1', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_08.asm', '4DE4', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4DE6', 'cdq'),
    ('seg_1B55_08.asm', '4DE7', 'mov cx, 6'),
    ('seg_1B55_08.asm', '4DEA', 'idiv cx'),
    ('seg_1B55_08.asm', '4DEC', 'xchg dx, ax'),
    ('seg_1B55_08.asm', '4DED', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4DEF', 'les di, ptr [bp - 6]'),
    ('seg_1B55_08.asm', '4DF2', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_08.asm', '4DF6', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4DF8', 'mov di, ax'),
    ('seg_1B55_08.asm', '4DFA', 'mov al, byte ptr [di + 0x1290]'),
    ('seg_1B55_08.asm', '4DFE', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E00', 'add ax, dx'),
    ('seg_1B55_08.asm', '4E02', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '4E05', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4E08', 'leave'),
    ('seg_1B55_08.asm', '4E09', 'retf 2'),
    ('seg_1B55_08.asm', '4E0C', 'enter 8, 0'),
    ('seg_1B55_08.asm', '4E10', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4E13', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4E16', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4E1A', 'add di, ax'),
    ('seg_1B55_08.asm', '4E1C', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_08.asm', '4E1F', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_08.asm', '4E22', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_08.asm', '4E27', 'jae 0x4e5d'),
    ('seg_1B55_08.asm', '4E29', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E2D', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E2F', 'dec ax'),
    ('seg_1B55_08.asm', '4E30', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E33', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_08.asm', '4E37', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E39', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E3B', 'mov ax, 0x12'),
    ('seg_1B55_08.asm', '4E3E', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E40', 'mov si, ax'),
    ('seg_1B55_08.asm', '4E42', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4E44', 'add ax, si'),
    ('seg_1B55_08.asm', '4E46', 'sub word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E49', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4E4C', 'cdq'),
    ('seg_1B55_08.asm', '4E4D', 'push dx'),
    ('seg_1B55_08.asm', '4E4E', 'push ax'),
    ('seg_1B55_08.asm', '4E4F', 'push 0'),
    ('seg_1B55_08.asm', '4E51', 'push 0'),
    ('seg_1B55_08.asm', '4E53', 'call far 24BC:04C0'),
    ('seg_1B55_08.asm', '4E58', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E5B', 'jmp 0x4e7a'),
    ('seg_1B55_08.asm', '4E5D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_08.asm', '4E60', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_08.asm', '4E64', 'shr al, 1'),
    ('seg_1B55_08.asm', '4E66', 'mov al, 0'),
    ('seg_1B55_08.asm', '4E68', 'jae 0x4e6b'),
    ('seg_1B55_08.asm', '4E6A', 'inc ax'),
    ('seg_1B55_08.asm', '4E6B', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E6D', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E6F', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E73', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E75', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E77', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E7A', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_08.asm', '4E7D', 'leave'),
    ('seg_1B55_08.asm', '4E7E', 'retf 2'),
    ('seg_1B55_08.asm', '4E81', 'enter 6, 0'),
    ('seg_1B55_08.asm', '4E85', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4E88', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4E8B', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4E8F', 'add di, ax'),
    ('seg_1B55_08.asm', '4E91', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_08.asm', '4E95', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E97', 'mov bx, ax'),
    ('seg_1B55_08.asm', '4E99', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4E9C', 'xor dx, dx'),
    ('seg_1B55_08.asm', '4E9E', 'mov cx, 3'),
    ('seg_1B55_08.asm', '4EA1', 'div cx'),
    ('seg_1B55_08.asm', '4EA3', 'xchg dx, ax'),
    ('seg_1B55_08.asm', '4EA4', 'mov di, ax'),
    ('seg_1B55_08.asm', '4EA6', 'mov al, byte ptr [di + 0x12ba]'),
    ('seg_1B55_08.asm', '4EAA', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4EAC', 'imul di, ax, 0xe'),
    ('seg_1B55_08.asm', '4EAF', 'add di, bx'),
    ('seg_1B55_08.asm', '4EB1', 'mov al, byte ptr [di + 0x129e]'),
    ('seg_1B55_08.asm', '4EB5', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4EB8', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_08.asm', '4EBB', 'leave'),
    ('seg_1B55_08.asm', '4EBC', 'retf 2'),
    ('seg_1B55_08.asm', '4EBF', 'enter 8, 0'),
    ('seg_1B55_08.asm', '4EC3', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4EC6', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4EC9', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4ECD', 'add di, ax'),
    ('seg_1B55_08.asm', '4ECF', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4ED3', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4ED5', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4ED7', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_08.asm', '4EDB', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4EDD', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4EDF', 'cdq'),
    ('seg_1B55_08.asm', '4EE0', 'mov cx, 8'),
    ('seg_1B55_08.asm', '4EE3', 'idiv cx'),
    ('seg_1B55_08.asm', '4EE5', 'xchg dx, ax'),
    ('seg_1B55_08.asm', '4EE6', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4EE9', 'cmp byte ptr es:[di + 1], 0x15'),
    ('seg_1B55_08.asm', '4EEE', 'jae 0x4ef8'),
    ('seg_1B55_08.asm', '4EF0', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4EF3', 'shr ax, 1'),
    ('seg_1B55_08.asm', '4EF5', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4EF8', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4EFB', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '4EFE', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4F01', 'leave'),
    ('seg_1B55_08.asm', '4F02', 'retf 2'),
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
    ('seg_1B55_02.asm', '0F95', 'enter 0x11a, 0'),
    ('seg_1B55_02.asm', '0F99', 'lea di, [bp - 0x11a]'),
    ('seg_1B55_02.asm', '0F9D', 'push ss'),
    ('seg_1B55_02.asm', '0F9E', 'push di'),
    ('seg_1B55_02.asm', '0F9F', 'push word ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0FA2', 'push word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0FA5', 'call far 232A:07C9'),
    ('seg_1B55_02.asm', '0FAA', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FAD', 'push ss'),
    ('seg_1B55_02.asm', '0FAE', 'push di'),
    ('seg_1B55_02.asm', '0FAF', 'push 0x14'),
    ('seg_1B55_02.asm', '0FB1', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '0FB6', 'xor ax, ax'),
    ('seg_1B55_02.asm', '0FB8', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_02.asm', '0FBB', 'mov al, byte ptr [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FBE', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0FC0', 'cmp ax, 1'),
    ('seg_1B55_02.asm', '0FC3', 'jb 0x1009'),
    ('seg_1B55_02.asm', '0FC5', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_02.asm', '0FC8', 'jmp 0xfcd'),
    ('seg_1B55_02.asm', '0FCA', 'dec word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FCD', 'inc word ptr [bp - 4]'),
    ('seg_1B55_02.asm', '0FD0', 'cmp word ptr [bp - 4], 3'),
    ('seg_1B55_02.asm', '0FD4', 'jne 0x1003'),
    ('seg_1B55_02.asm', '0FD6', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FD9', 'dec ax'),
    ('seg_1B55_02.asm', '0FDA', 'or ax, ax'),
    ('seg_1B55_02.asm', '0FDC', 'je 0x1003'),
    ('seg_1B55_02.asm', '0FDE', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FE1', 'dec ax'),
    ('seg_1B55_02.asm', '0FE2', 'mov di, ax'),
    ('seg_1B55_02.asm', '0FE4', 'cmp byte ptr [bp + di - 0x1a], 0x2d'),
    ('seg_1B55_02.asm', '0FE8', 'je 0x1003'),
    ('seg_1B55_02.asm', '0FEA', 'mov di, 0xf93'),
    ('seg_1B55_02.asm', '0FED', 'push cs'),
    ('seg_1B55_02.asm', '0FEE', 'push di'),
    ('seg_1B55_02.asm', '0FEF', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FF2', 'push ss'),
    ('seg_1B55_02.asm', '0FF3', 'push di'),
    ('seg_1B55_02.asm', '0FF4', 'push 0x14'),
    ('seg_1B55_02.asm', '0FF6', 'push word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FF9', 'call far 26C9:0C9C'),
    ('seg_1B55_02.asm', '0FFE', 'xor ax, ax'),
    ('seg_1B55_02.asm', '1000', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_02.asm', '1003', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_02.asm', '1007', 'jne 0xfca'),
    ('seg_1B55_02.asm', '1009', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '100C', 'push ss'),
    ('seg_1B55_02.asm', '100D', 'push di'),
    ('seg_1B55_02.asm', '100E', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '1011', 'push es'),
    ('seg_1B55_02.asm', '1012', 'push di'),
    ('seg_1B55_02.asm', '1013', 'push 0x14'),
    ('seg_1B55_02.asm', '1015', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '101A', 'leave'),
    ('seg_1B55_02.asm', '101B', 'retf 4'),
    ('seg_232A_01.asm', '0283', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '0287', 'mov bx, ss'),
    ('seg_232A_01.asm', '0289', 'mov es, bx'),
    ('seg_232A_01.asm', '028B', 'mov bx, ds'),
    ('seg_232A_01.asm', '028D', 'cld'),
    ('seg_232A_01.asm', '028E', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0292', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0295', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0296', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0297', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0298', 'xor ch, ch'),
    ('seg_232A_01.asm', '029A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '029C', 'mov ds, bx'),
    ('seg_232A_01.asm', '029E', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '02A2', 'xor ah, ah'),
    ('seg_232A_01.asm', '02A4', 'mov dx, ax'),
    ('seg_232A_01.asm', '02A6', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '02A9', 'xor ah, ah'),
    ('seg_232A_01.asm', '02AB', 'sub ax, dx'),
    ('seg_232A_01.asm', '02AD', 'inc ax'),
    ('seg_232A_01.asm', '02AE', 'shl ax, 1'),
    ('seg_232A_01.asm', '02B0', 'mov dx, ax'),
    ('seg_232A_01.asm', '02B2', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '02B5', 'xor ah, ah'),
    ('seg_232A_01.asm', '02B7', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '02BB', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '02BE', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '02C1', 'add di, ax'),
    ('seg_232A_01.asm', '02C3', 'add di, dx'),
    ('seg_232A_01.asm', '02C5', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '02C9', 'push es'),
    ('seg_232A_01.asm', '02CA', 'push di'),
    ('seg_232A_01.asm', '02CB', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '02CE', 'push ax'),
    ('seg_232A_01.asm', '02CF', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '02D3', 'xor ah, ah'),
    ('seg_232A_01.asm', '02D5', 'push ax'),
    ('seg_232A_01.asm', '02D6', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '02DB', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '02DF', 'push ss'),
    ('seg_232A_01.asm', '02E0', 'push di'),
    ('seg_232A_01.asm', '02E1', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '02E4', 'xor ah, ah'),
    ('seg_232A_01.asm', '02E6', 'shl ax, 1'),
    ('seg_232A_01.asm', '02E8', 'mov dx, ax'),
    ('seg_232A_01.asm', '02EA', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '02ED', 'xor ah, ah'),
    ('seg_232A_01.asm', '02EF', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '02F3', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '02F6', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '02F9', 'add di, ax'),
    ('seg_232A_01.asm', '02FB', 'add di, dx'),
    ('seg_232A_01.asm', '02FD', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0301', 'push es'),
    ('seg_232A_01.asm', '0302', 'push di'),
    ('seg_232A_01.asm', '0303', 'call far 24BC:0294'),
    ('seg_232A_01.asm', '0308', 'leave'),
    ('seg_232A_01.asm', '0309', 'retf 0xc'),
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
    ('seg_24BC_01.asm', '04C0', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04C4', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04C7', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04CA', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04CD', 'jg 0x4d6'),
    ('seg_24BC_01.asm', '04CF', 'jl 0x4e4'),
    ('seg_24BC_01.asm', '04D1', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04D4', 'jbe 0x4e4'),
    ('seg_24BC_01.asm', '04D6', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04D9', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04DC', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04DF', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04E2', 'jmp 0x4f0'),
    ('seg_24BC_01.asm', '04E4', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04E7', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04EA', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04ED', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04F0', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '04F3', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04F6', 'leave'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_24BC_01.asm', '04FA', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04FE', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0501', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0504', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0507', 'jg 0x510'),
    ('seg_24BC_01.asm', '0509', 'jl 0x51e'),
    ('seg_24BC_01.asm', '050B', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '050E', 'jbe 0x51e'),
    ('seg_24BC_01.asm', '0510', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0513', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0516', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0519', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '051C', 'jmp 0x52a'),
    ('seg_24BC_01.asm', '051E', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0521', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0524', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0527', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '052A', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '052D', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '0530', 'leave'),
    ('seg_24BC_01.asm', '0531', 'retf 8'),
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
    ('seg_26C9_02.asm', '0C6F', 'cld'),
    ('seg_26C9_02.asm', '0C70', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0C72', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0C76', 'mov al, 1'),
    ('seg_26C9_02.asm', '0C78', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C79', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0C7D', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C7E', 'retf 2'),
]


RETIRING = '(Retiring this year)'      # the string at cs:8D54 (pinned by text_errors)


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


def text_errors():
    errs = []
    for name, addr, want in TEXTS:
        lines = [ln for ln in (CODE / name).read_text().splitlines() if ln.startswith(addr + ' ') and ' pstr ' in ln]
        if not lines or ast.literal_eval(lines[0].split(' pstr ', 1)[1]) != want:
            errs.append(f'{name} {addr}')
    return errs


# ---------------------------------------------------------------- the model of 0AB9:8D6F, rows 2 ... 12

def ds(a):
    return DS[a & 0xFFFF]


def pstr(a):
    return bytes(ds(a + 1 + i) for i in range(ds(a))).decode('latin1')


def word(i):
    """DS:8A0C, sixteen bytes a word (every `shl di, 4 / add di, 0x8a0c`)."""
    return pstr(0x8A0C + 16 * (i & 0xFFFF))


def s8(b):
    return b - 256 if b > 127 else b


def surname(text):
    """1B55:44DC copies the surname through 26C9:0B6D with the limit 10: a longer one is cut."""
    return text[:10]


def commas(n):
    """1B55:0F95: the decimal digits (232A:07C9), a comma inserted before the third digit from the right, again every three, never before the first or after a minus (0FD0-0FF9, 1003)."""
    s, i, c = str(n), len(str(n)), 0
    if i < 1:
        return s
    while True:
        c += 1
        if c == 3 and i - 1 != 0 and s[i - 2] != '-':
            s = s[:i - 1] + ',' + s[i - 1:]
            c = 0
        if i == 1:
            return s
        i -= 1


def wage(p15):
    """1B55:483C: twice the word DS:9828 + 2 p15[9], as a word."""
    return (2 * T211.WORDS[p15[9]]) & 0xFFFF


def height(p8, pool):
    """1B55:4DC2: the inches, DS:1290[p8[7]] + (the byte at the player's own number in the name pool) mod 6; 8D6F shows inches div 12 and mod 12."""
    return ds(0x1290 + p8[7]) + pool % 6


def foot(pid, p8):
    """1B55:4E81: DS:129E[14 DS:12BA[id mod 3] + p8[7]]; 0 is left and 1 right (the strings at DS:0BB0)."""
    return ds(0x129E + 14 * ds(0x12BA + pid % 3) + p8[7])


def hardness(p8):
    """1B55:4E0C, returned as a byte: p8[5] - (p8[3] & 1) from the age 18; below it max(0, p8[5] - 1 - 3 (18 - age)) (24BC:04C0 is the signed maximum)."""
    if p8[1] < 0x12:
        return max(p8[5] - 1 - 3 * (0x12 - p8[1]), 0) & 0xFF
    return (p8[5] - (p8[3] & 1)) & 0xFF


def leadership(p8):
    """1B55:4EBF: the signed remainder of p8[3] - p8[5] by 8 (the divisor of an `idiv`, the sign of the dividend), as a word; shifted right once (unsigned) below the age 21."""
    d = p8[3] - p8[5]
    r = (d - 8 * int(d / 8)) & 0xFFFF
    return r >> 1 if p8[1] < 0x15 else r


def confidence_word(p15):
    """24BC:04FA is the signed minimum: the index is min(p15[6] as a signed byte, 32) into DS:935B."""
    return word(ds(0x935B + min(s8(p15[6]), 32)))


def fitness_word(p15):
    """8F6A-8FC0: with p15[8] = 0 the index is that byte (so 0), else p15[7] as a signed byte; into DS:93A0."""
    return word(ds(0x93A0 + (0 if p15[8] == 0 else s8(p15[7]))))


def energy_word(p15):
    return word(ds(0x93C2 + s8(p15[8])))


def hardness_word(p8):
    return word(ds(0x937C + hardness(p8)))


def leadership_word(p8):
    return word(ds(0x93E4 + leadership(p8)))


def retiring(p8):
    """8F0A-8F35: a player of age at least p8[2] + 5 (F171 item 3: he leaves at the season's end)."""
    return p8[1] >= p8[2] + 5


def placements(rec):
    """The strings 8D6F prints for rec = {pid, initial, surname, club, p8, p15, pool, country, value}: (row, column, text, align); 'L' starts at the column (232A:039D, 041B), 'R' ends on it (0283)."""
    p8, p15, out = rec['p8'], rec['p15'], []
    out.append((2, 3, rec['initial'], 'L'))
    out.append((2, 5, surname(rec['surname']), 'L'))
    out.append((3, 8, pstr(0x8724 + 0x13 * p8[6]), 'L'))
    out.append((4, 11, pstr(0x9A2C + 16 * rec['country']), 'L'))
    out.append((2, 23, str(p8[1]), 'L'))
    out.append((4, 47, str(wage(p15)), 'L'))
    inches = height(p8, rec['pool'])
    out.append((4, 34, str(inches // 12), 'L'))
    out.append((4, 37, str(inches % 12), 'R'))
    if retiring(p8):
        out.append((11, 32, RETIRING, 'L'))
    out.append((6, 14, confidence_word(p15), 'L'))
    out.append((7, 14, fitness_word(p15), 'L'))
    out.append((8, 14, energy_word(p15), 'L'))
    out.append((9, 14, hardness_word(p8), 'L'))
    out.append((11, 19, pstr(0xBBC + 11 * p15[0xD]), 'L'))
    out.append((12, 19, str(p15[0xC]), 'L'))
    out.append((6, 42, pstr(0xBB0 + 6 * foot(rec['pid'], p8)), 'R'))
    out.append((7, 42, leadership_word(p8), 'L'))
    if p8[1] > 0x11:
        out.append((3, 35, pstr(0x8724 + 0x13 * p8[7]), 'L'))
        out.append((12, 38, commas(rec['value']), 'L'))
    if p8[0]:
        out.append((2, 32, pstr(0xF10), 'L'))
        out.append((2, 32, rec['club'], 'L'))
    return out


def template():
    """The panel 8D6F draws for the empty id (8D82-8E8E: the template copy and the exit), as T50's step 29 shows it."""
    return [ln.ljust(80)[:COLS] for ln in json.loads((T50 / 'step-0029.json').read_text())['text'].split('\n')]


def panel_rows(rec, tpl=None):
    """Rows 2 ... 12, columns 1 ... 54, the template with the strings written over it."""
    rows = [list(r) for r in (tpl or template())]
    for row, col, text, align in placements(rec):
        start = col if align == 'L' else col - len(text) + 1
        for i, ch in enumerate(text):
            rows[row - 1][start - 1 + i] = ch
    return [''.join(r) for r in rows[1:12]]


# ---------------------------------------------------------------- the oracle: committed screens

def panel_of(text):
    """Rows 2 ... 12 of a details panel's text, columns 1 ... 54; None when it is not one."""
    if 'PLAYER DETAILS' not in text or 'Games remaining' not in text:
        return None
    return [ln.ljust(80)[:COLS] for ln in text.split('\n')[1:12]]


def header_of(rows):
    m = re.match(r'│ (.+?)\s+Age (\d+)\s+Team (.*?)\s*│', rows[0])
    return (m.group(1), int(m.group(2)), m.group(3).rstrip('-').strip()) if m else None


def t50_panels():
    """The distinct details panels of T50's session: (name, age, club) -> (the first step that shows it, its rows)."""
    out = {}
    for f in sorted(T50.glob('step-*.json')):
        rows = panel_of(json.loads(f.read_text())['text'])
        if rows and header_of(rows):
            out.setdefault(header_of(rows), (int(f.stem[5:]), rows))
    return out


def replay_players(players):
    """The record's decoded players through the model, against T50's committed screens: the names of the players that differ."""
    screens, tpl, bad = t50_panels(), template(), []
    for p in players:
        want = screens[(p['name'], p['age'], p['club'])]
        if p['step'] != want[0] or panel_rows(p['rec'], tpl) != want[1]:
            bad.append(p['name'])
    return bad


# ---------------------------------------------------------------- the oracle: the saves (private)

FIELDS = {   # the cells of rows 2 ... 12 each field owns (row index from 0 = row 2, columns from 0)
    'name_age_team': (0, 0, COLS), 'pos': (1, 0, 33), 'first_pos': (1, 33, COLS), 'country': (2, 0, 24), 'height_wage': (2, 24, COLS),
    'confidence': (4, 0, 37), 'foot': (4, 37, COLS), 'fitness': (5, 0, 37), 'leadership': (5, 37, COLS), 'energy': (6, 0, COLS),
    'hardness': (7, 0, 34), 'contract': (9, 0, COLS), 'games': (10, 0, 31), 'value': (10, 31, COLS),
}
FIXED = ('name_age_team', 'first_pos', 'country', 'height_wage', 'foot', 'leadership', 'hardness')   # what a week of play does not move
SUPPLIED = ROOT / '.cache/One-Nil96/SAVE1.1-0'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'


def record_of(save, league, pid):
    """The decoded inputs of the panel for player `pid` of a save and its league file."""
    sys.path.insert(0, str(ROOT / 'runs/T156'))
    import world
    lg = world.League(league)
    w = world.World(save, lg)
    p8, p15 = list(T193.p8(save, pid)), list(T197.p15(save, pid))
    return dict(pid=pid, initial=w.initial(pid), surname=w.name(pid), club=lg.club_name(p8[0]) if p8[0] else '', p8=p8, p15=p15,
                pool=league[lg.pool_at + pid], country=league[lg.initials_at + 3921 + pid], value=T213.value_of(save, pid))


def index_of(save, league):
    """(name, age, club) -> the ids of the save's players that carry them."""
    sys.path.insert(0, str(ROOT / 'runs/T156'))
    import world
    lg = world.League(league)
    w = world.World(save, lg)
    out = {}
    for pid in range(1, world.PLAYERS):
        a = T193.p8(save, pid)
        out.setdefault((f'{w.initial(pid)} {w.name(pid)}', a[1], lg.club_name(a[0]) if a[0] else ''), []).append(pid)
    return out


def corpus_panels():
    """Every distinct details panel in the committed records: its rows 2 ... 12."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('*.json')):
        raw = f.read_text(errors='replace')
        if 'Games remaining' not in raw:
            continue
        stack = [json.loads(raw)]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, str):
                rows = panel_of(x)
                if rows:
                    seen.setdefault('\n'.join(rows), rows)
    return [seen[k] for k in sorted(seen)]


BRANCHES = {   # label: (the field it decides, the test on the decoded record): the rules a panel witnesses when the field agrees in the save where the test holds
    'retiring_exact_age': ('contract', lambda r: r['p8'][1] == r['p8'][2] + 5),
    'retiring_below_by_one': ('contract', lambda r: r['p8'][1] == r['p8'][2] + 4),
    'retiring_over': ('contract', lambda r: r['p8'][1] > r['p8'][2] + 5),
    'age_17_or_less': ('first_pos', lambda r: r['p8'][1] <= 17),
    'age_18': ('first_pos', lambda r: r['p8'][1] == 18),
    'hardness_below_18': ('hardness', lambda r: r['p8'][1] < 18),
    'hardness_odd_p8_3': ('hardness', lambda r: r['p8'][1] >= 18 and r['p8'][3] & 1 == 1),
    'hardness_byte_wrap': ('hardness', lambda r: hardness(r['p8']) == 255),
    'leadership_under_21': ('leadership', lambda r: r['p8'][1] < 21),
    'leadership_21_up': ('leadership', lambda r: r['p8'][1] >= 21),
    'leadership_negative': ('leadership', lambda r: r['p8'][3] < r['p8'][5]),
    'fitness_p15_8_zero': ('fitness', lambda r: r['p15'][8] == 0),
    'energy_p15_8_zero': ('energy', lambda r: r['p15'][8] == 0),
    'confidence_32_up': ('confidence', lambda r: r['p15'][6] >= 32),
    'foot_left': ('foot', lambda r: foot(r['pid'], r['p8']) == 0),
    'foot_right': ('foot', lambda r: foot(r['pid'], r['p8']) == 1),
    'foot_row_mirrored': ('foot', lambda r: r['pid'] % 3 == 1),
    'inches_two_digits': ('height_wage', lambda r: height(r['p8'], r['pool']) % 12 >= 10),
    'no_club': ('name_age_team', lambda r: r['p8'][0] == 0),
    'surname_cut': ('name_age_team', lambda r: len(r['surname']) > 10),
}


def survey(panels, saves, league):
    """Each panel's player is looked up (name, age, club) in every save; the model's rows are compared field by field. The fixed fields must agree for one save at least; the others are counted; each rule's branches are counted where their field agrees."""
    tpl, indexes = template(), {name: index_of(img, league) for name, img in saves.items()}
    counts = {k: 0 for k in FIELDS}
    witness = {k: 0 for k in BRANCHES}
    out = {'panels': len(panels), 'no_header': 0, 'unresolved': 0, 'resolved': 0, 'fixed_all': 0, 'exact': 0, 'fields': counts, 'witness': witness, 'bad_fixed': []}
    for rows in panels:
        key = header_of(rows)
        if key is None:
            out['no_header'] += 1
            continue
        verdicts, seen, exact = {}, set(), False
        for name, img in saves.items():
            ids = indexes[name].get(key, [])
            if len(ids) != 1:
                continue
            rec = record_of(img, league, ids[0])
            got = panel_rows(rec, tpl)
            verdicts[name] = {k: got[r][a:b] == rows[r][a:b] for k, (r, a, b) in FIELDS.items()}
            exact = exact or got == rows
            seen.update(label for label, (field, test) in BRANCHES.items() if verdicts[name][field] and test(rec))
        if not verdicts:
            out['unresolved'] += 1
            continue
        out['resolved'] += 1
        for k in FIELDS:
            counts[k] += any(v[k] for v in verdicts.values())
        for label in seen:
            witness[label] += 1
        out['exact'] += exact
        if any(all(v[k] for k in FIXED) for v in verdicts.values()):
            out['fixed_all'] += 1
        else:
            out['bad_fixed'].append(key)
    return out


def load_saves():
    games = sorted(T189.games() + [('post-league30', (T189.SAVES / 'post-league30/SAVE1.1-0').read_bytes())], key=lambda t: t[1][T189.GAME])
    saves = {'supplied': SUPPLIED.read_bytes()}
    for p in sorted(T189.SAVES.glob('*/SAVE1.1-0')):
        saves[p.parent.name] = p.read_bytes()
    return saves, games


def find_players(save, league):
    """T50's panels on the supplied save: the decoded records of the players that resolve there (a player bought since is not the save's)."""
    idx, out = index_of(save, league), []
    for (name, age, club), (step, rows) in sorted(t50_panels().items(), key=lambda kv: kv[1][0]):
        ids = idx.get((name, age, club), [])
        if len(ids) == 1:
            out.append(dict(name=name, age=age, club=club, step=step, rec=record_of(save, league, ids[0])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors() + text_errors()
    if errs:
        raise SystemExit('T215 FAILED (listing, tables or texts):\n  ' + '\n  '.join(errs))
    print(f'T215 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables and the string "{RETIRING}"')
    out = {}
    if RECORD.exists():
        players = json.loads(RECORD.read_text())['counts']['players']
        bad = replay_players(players)
        if bad:
            raise SystemExit(f'T215 FAILED: the model differs from the committed screens of {bad}')
        print(f'T215 panels ok: the model writes rows 2 ... 12 of the {len(players)} players of T50 over the template, character for character')
    if not SUPPLIED.exists():
        print('T215 saves skipped: no .cache (rule 14)')
    else:
        save, league = SUPPLIED.read_bytes(), LEAGUE.read_bytes()
        out['players'] = find_players(save, league)
        bad = replay_players(out['players'])
        if bad or len(out['players']) != 6:
            raise SystemExit(f"T215 FAILED: the supplied save's records of T50's players ({len(out['players'])}) through the model: {bad}")
        print('T215 save ok: the supplied save holds the six players of T50 and the model writes their panels exactly')
        saves, _ = load_saves()
        sv = survey(corpus_panels(), saves, league)
        if sv['bad_fixed'] or sv['resolved'] != sv['fixed_all']:
            raise SystemExit(f"T215 FAILED: a fixed field differs on {sv['bad_fixed']}")
        out['survey'] = sv
        print(f"T215 corpus ok: {sv['panels']} distinct panels, {sv['resolved']} resolved in the ten saves, the {len(FIXED)} fixed fields agree on all of them; {sv['exact']} agree on every cell of rows 2 ... 12; the others on {sv['fields']}; the rules' branches witnessed: {sv['witness']}")
        out['save'] = hashlib.sha256(save).hexdigest()
    if RECORD.exists() and 'players' in out:
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T215 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if 'players' not in out:
            raise SystemExit('--record needs .cache')
        RECORD.write_text(json.dumps({'task': 'T215', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
