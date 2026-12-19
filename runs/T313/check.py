#!/usr/bin/env python3
"""T313: the match engine's weekly player steps `1998:11EC` (the clamp), `13F9` (the injury step) and `14A5` (the per-player step): the listing they are run from, the data table, the rule (`model.py`) and the routines' machine code.

    python3 runs/T313/check.py --check       the listing (digests of the routines and the runtime's draw, every instruction of the three), the table, the rule against the machine code on the named calls, on seeded random
                                             rows, teams, tables and scripts and on the boundary calls (the value, the calls to the draw, the data segment, the rating rows)
    python3 runs/T313/check.py --record      write weekly-r0001.json (append-only: refuses to overwrite)

F194 (T185) read the three from the listing; this task runs them. Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't313_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'weekly-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1998', '11EC'): ('seg_1998_02.asm', '61e8e49fd4b6df03784df4e33c14193ef324b688c3e950859c3c560d1f5ef8a8', 88),
    ('1998', '13F9'): ('seg_1998_03.asm', 'd43ff7ae9041b320330651d9850bc1622e176562511ad80ab44d65d9b3b55db3', 63),
    ('1998', '14A5'): ('seg_1998_03.asm', '5eafc8e67a420e77804eebcff1690134b139d6ab923979808c3b9317cb6e3371', 65),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines
    ('seg_1998_02.asm', '11EC', 'enter 8, 0'),
    ('seg_1998_02.asm', '11F0', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '11F3', 'shl ax, 3'),
    ('seg_1998_02.asm', '11F6', 'les di, ptr [0xd7ba]'),
    ('seg_1998_02.asm', '11FA', 'add di, ax'),
    ('seg_1998_02.asm', '11FC', 'mov word ptr [bp - 8], di'),
    ('seg_1998_02.asm', '11FF', 'mov word ptr [bp - 6], es'),
    ('seg_1998_02.asm', '1202', 'cmp byte ptr [bp + 4], 1'),
    ('seg_1998_02.asm', '1206', 'jge 0x120c'),
    ('seg_1998_02.asm', '1208', 'mov byte ptr [bp + 4], 1'),
    ('seg_1998_02.asm', '120C', 'les di, ptr [bp - 8]'),
    ('seg_1998_02.asm', '120F', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '1213', 'xor ah, ah'),
    ('seg_1998_02.asm', '1215', 'add ax, 3'),
    ('seg_1998_02.asm', '1218', 'mov dx, ax'),
    ('seg_1998_02.asm', '121A', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '121E', 'xor ah, ah'),
    ('seg_1998_02.asm', '1220', 'cmp ax, dx'),
    ('seg_1998_02.asm', '1222', 'mov al, 0'),
    ('seg_1998_02.asm', '1224', 'jle 0x1227'),
    ('seg_1998_02.asm', '1226', 'inc ax'),
    ('seg_1998_02.asm', '1227', 'cwde'),
    ('seg_1998_02.asm', '1228', 'mov di, ax'),
    ('seg_1998_02.asm', '122A', 'mov al, byte ptr [di + 0xd72]'),
    ('seg_1998_02.asm', '122E', 'xor ah, ah'),
    ('seg_1998_02.asm', '1230', 'mov dx, ax'),
    ('seg_1998_02.asm', '1232', 'mov al, byte ptr [bp + 4]'),
    ('seg_1998_02.asm', '1235', 'cwde'),
    ('seg_1998_02.asm', '1236', 'cmp ax, dx'),
    ('seg_1998_02.asm', '1238', 'jle 0x125f'),
    ('seg_1998_02.asm', '123A', 'les di, ptr [bp - 8]'),
    ('seg_1998_02.asm', '123D', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '1241', 'xor ah, ah'),
    ('seg_1998_02.asm', '1243', 'add ax, 3'),
    ('seg_1998_02.asm', '1246', 'mov dx, ax'),
    ('seg_1998_02.asm', '1248', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '124C', 'xor ah, ah'),
    ('seg_1998_02.asm', '124E', 'cmp ax, dx'),
    ('seg_1998_02.asm', '1250', 'mov al, 0'),
    ('seg_1998_02.asm', '1252', 'jle 0x1255'),
    ('seg_1998_02.asm', '1254', 'inc ax'),
    ('seg_1998_02.asm', '1255', 'cwde'),
    ('seg_1998_02.asm', '1256', 'mov di, ax'),
    ('seg_1998_02.asm', '1258', 'mov al, byte ptr [di + 0xd72]'),
    ('seg_1998_02.asm', '125C', 'mov byte ptr [bp + 4], al'),
    ('seg_1998_02.asm', '125F', 'les di, ptr [bp - 8]'),
    ('seg_1998_02.asm', '1262', 'cmp byte ptr es:[di + 1], 0x13'),
    ('seg_1998_02.asm', '1267', 'jbe 0x12b1'),
    ('seg_1998_02.asm', '1269', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '126C', 'xor ah, ah'),
    ('seg_1998_02.asm', '126E', 'imul ax, ax, 0x3e'),
    ('seg_1998_02.asm', '1271', 'les di, ptr [0xd7c2]'),
    ('seg_1998_02.asm', '1275', 'add di, ax'),
    ('seg_1998_02.asm', '1277', 'mov ax, word ptr es:[di - 0x12]'),
    ('seg_1998_02.asm', '127B', 'shl ax, 2'),
    ('seg_1998_02.asm', '127E', 'les di, ptr [0xdcc8]'),
    ('seg_1998_02.asm', '1282', 'add di, ax'),
    ('seg_1998_02.asm', '1284', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '1288', 'xor ah, ah'),
    ('seg_1998_02.asm', '128A', 'shr ax, 5'),
    ('seg_1998_02.asm', '128D', 'add ax, 0x1b'),
    ('seg_1998_02.asm', '1290', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '1293', 'mov ax, word ptr [bp - 4]'),
    ('seg_1998_02.asm', '1296', 'xor dx, dx'),
    ('seg_1998_02.asm', '1298', 'mov cx, ax'),
    ('seg_1998_02.asm', '129A', 'mov bx, dx'),
    ('seg_1998_02.asm', '129C', 'mov al, byte ptr [bp + 4]'),
    ('seg_1998_02.asm', '129F', 'cwde'),
    ('seg_1998_02.asm', '12A0', 'cdq'),
    ('seg_1998_02.asm', '12A1', 'cmp dx, bx'),
    ('seg_1998_02.asm', '12A3', 'jg 0x12ab'),
    ('seg_1998_02.asm', '12A5', 'jl 0x12b1'),
    ('seg_1998_02.asm', '12A7', 'cmp ax, cx'),
    ('seg_1998_02.asm', '12A9', 'jbe 0x12b1'),
    ('seg_1998_02.asm', '12AB', 'mov al, byte ptr [bp - 4]'),
    ('seg_1998_02.asm', '12AE', 'mov byte ptr [bp + 4], al'),
    ('seg_1998_02.asm', '12B1', 'mov al, byte ptr [bp + 4]'),
    ('seg_1998_02.asm', '12B4', 'mov byte ptr [bp - 1], al'),
    ('seg_1998_02.asm', '12B7', 'mov al, byte ptr [bp - 1]'),
    ('seg_1998_02.asm', '12BA', 'leave'),
    ('seg_1998_02.asm', '12BB', 'ret 4'),
    ('seg_1998_03.asm', '13F9', 'enter 0xa, 0'),
    ('seg_1998_03.asm', '13FD', 'mov ax, word ptr [bp + 4]'),
    ('seg_1998_03.asm', '1400', 'shl ax, 3'),
    ('seg_1998_03.asm', '1403', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1407', 'add di, ax'),
    ('seg_1998_03.asm', '1409', 'mov word ptr [bp - 6], di'),
    ('seg_1998_03.asm', '140C', 'mov word ptr [bp - 4], es'),
    ('seg_1998_03.asm', '140F', 'imul ax, word ptr [bp + 4], 0xf'),
    ('seg_1998_03.asm', '1413', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '1417', 'add di, ax'),
    ('seg_1998_03.asm', '1419', 'mov word ptr [bp - 0xa], di'),
    ('seg_1998_03.asm', '141C', 'mov word ptr [bp - 8], es'),
    ('seg_1998_03.asm', '141F', 'push word ptr [bp + 4]'),
    ('seg_1998_03.asm', '1422', 'push 2'),
    ('seg_1998_03.asm', '1424', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1429', 'push ax'),
    ('seg_1998_03.asm', '142A', 'push 8'),
    ('seg_1998_03.asm', '142C', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1431', 'neg ax'),
    ('seg_1998_03.asm', '1433', 'pop dx'),
    ('seg_1998_03.asm', '1434', 'add ax, dx'),
    ('seg_1998_03.asm', '1436', 'mov dx, ax'),
    ('seg_1998_03.asm', '1438', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '143B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '143F', 'cwde'),
    ('seg_1998_03.asm', '1440', 'add ax, dx'),
    ('seg_1998_03.asm', '1442', 'push ax'),
    ('seg_1998_03.asm', '1443', 'call 0x11ec'),
    ('seg_1998_03.asm', '1446', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1449', 'mov byte ptr es:[di + 7], al'),
    ('seg_1998_03.asm', '144D', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '1450', 'mov al, byte ptr es:[di]'),
    ('seg_1998_03.asm', '1453', 'xor ah, ah'),
    ('seg_1998_03.asm', '1455', 'imul ax, ax, 0x3e'),
    ('seg_1998_03.asm', '1458', 'les di, ptr [0xd7c2]'),
    ('seg_1998_03.asm', '145C', 'add di, ax'),
    ('seg_1998_03.asm', '145E', 'mov ax, word ptr es:[di - 0x12]'),
    ('seg_1998_03.asm', '1462', 'shl ax, 2'),
    ('seg_1998_03.asm', '1465', 'les di, ptr [0xdcc8]'),
    ('seg_1998_03.asm', '1469', 'add di, ax'),
    ('seg_1998_03.asm', '146B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_03.asm', '146F', 'xor ah, ah'),
    ('seg_1998_03.asm', '1471', 'shr ax, 5'),
    ('seg_1998_03.asm', '1474', 'inc ax'),
    ('seg_1998_03.asm', '1475', 'push ax'),
    ('seg_1998_03.asm', '1476', 'call far 232A:076D'),
    ('seg_1998_03.asm', '147B', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '147E', 'sub byte ptr es:[di + 0xe], al'),
    ('seg_1998_03.asm', '1482', 'cmp byte ptr es:[di + 0xe], 0'),
    ('seg_1998_03.asm', '1487', 'jge 0x148e'),
    ('seg_1998_03.asm', '1489', 'mov byte ptr es:[di + 0xe], 0'),
    ('seg_1998_03.asm', '148E', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1491', 'cmp byte ptr es:[di + 0xe], 0'),
    ('seg_1998_03.asm', '1496', 'mov al, 0'),
    ('seg_1998_03.asm', '1498', 'jne 0x149b'),
    ('seg_1998_03.asm', '149A', 'inc ax'),
    ('seg_1998_03.asm', '149B', 'mov byte ptr [bp - 1], al'),
    ('seg_1998_03.asm', '149E', 'mov al, byte ptr [bp - 1]'),
    ('seg_1998_03.asm', '14A1', 'leave'),
    ('seg_1998_03.asm', '14A2', 'ret 2'),
    ('seg_1998_03.asm', '14A5', 'enter 4, 0'),
    ('seg_1998_03.asm', '14A9', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1998_03.asm', '14AD', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '14B1', 'add di, ax'),
    ('seg_1998_03.asm', '14B3', 'mov word ptr [bp - 4], di'),
    ('seg_1998_03.asm', '14B6', 'mov word ptr [bp - 2], es'),
    ('seg_1998_03.asm', '14B9', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1998_03.asm', '14BE', 'jle 0x152b'),
    ('seg_1998_03.asm', '14C0', 'cmp byte ptr [bp + 4], 0'),
    ('seg_1998_03.asm', '14C4', 'je 0x14f4'),
    ('seg_1998_03.asm', '14C6', 'push word ptr [bp + 6]'),
    ('seg_1998_03.asm', '14C9', 'push 2'),
    ('seg_1998_03.asm', '14CB', 'call far 232A:076D'),
    ('seg_1998_03.asm', '14D0', 'push ax'),
    ('seg_1998_03.asm', '14D1', 'push 8'),
    ('seg_1998_03.asm', '14D3', 'call far 232A:076D'),
    ('seg_1998_03.asm', '14D8', 'mov dx, ax'),
    ('seg_1998_03.asm', '14DA', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '14DD', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '14E1', 'cwde'),
    ('seg_1998_03.asm', '14E2', 'add ax, dx'),
    ('seg_1998_03.asm', '14E4', 'pop dx'),
    ('seg_1998_03.asm', '14E5', 'sub ax, dx'),
    ('seg_1998_03.asm', '14E7', 'push ax'),
    ('seg_1998_03.asm', '14E8', 'call 0x11ec'),
    ('seg_1998_03.asm', '14EB', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '14EE', 'mov byte ptr es:[di + 7], al'),
    ('seg_1998_03.asm', '14F2', 'jmp 0x152b'),
    ('seg_1998_03.asm', '14F4', 'push word ptr [bp + 6]'),
    ('seg_1998_03.asm', '14F7', 'push 3'),
    ('seg_1998_03.asm', '14F9', 'call far 232A:076D'),
    ('seg_1998_03.asm', '14FE', 'push ax'),
    ('seg_1998_03.asm', '14FF', 'push 2'),
    ('seg_1998_03.asm', '1501', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1506', 'mov dx, ax'),
    ('seg_1998_03.asm', '1508', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '150B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '150F', 'cwde'),
    ('seg_1998_03.asm', '1510', 'add ax, dx'),
    ('seg_1998_03.asm', '1512', 'pop dx'),
    ('seg_1998_03.asm', '1513', 'sub ax, dx'),
    ('seg_1998_03.asm', '1515', 'push ax'),
    ('seg_1998_03.asm', '1516', 'call 0x11ec'),
    ('seg_1998_03.asm', '1519', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '151C', 'mov byte ptr es:[di + 7], al'),
    ('seg_1998_03.asm', '1520', 'cmp byte ptr es:[di + 7], 0x19'),
    ('seg_1998_03.asm', '1525', 'jge 0x152b'),
    ('seg_1998_03.asm', '1527', 'inc byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '152B', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '152E', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1998_03.asm', '1533', 'jg 0x153f'),
    ('seg_1998_03.asm', '1535', 'push word ptr [bp + 6]'),
    ('seg_1998_03.asm', '1538', 'call 0x13f9'),
    ('seg_1998_03.asm', '153B', 'or al, al'),
    ('seg_1998_03.asm', '153D', 'je 0x154a'),
    ('seg_1998_03.asm', '153F', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '1542', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '1546', 'mov byte ptr es:[di + 8], al'),
    ('seg_1998_03.asm', '154A', 'leave'),
    ('seg_1998_03.asm', '154B', 'ret 4'),
]
NAMES = list(ORACLE.ENTRIES)
ACT = 0xCCEF
FL = ORACLE.FRAME_LOW
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]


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
    return ORACLE.T256.data_bytes(0xD72, 0xD74)


TABLES_SHA = 'aa82886a801543e2a5ab4f99a960f94211e73a0bc4c3e07ba77bf22d1075d23b'


def table_problems(raw=None, model=MODEL):
    """The caps `DS:0D72, 0D73` the clamp reads against the data and the model's address."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the caps at DS:0D72 changed')
    if raw != bytes([32, 25]):
        problems.append(f'the caps are not 32, 25: {list(raw)}')
    if model.CAPS != 0xD72:
        problems.append('the model reads the caps elsewhere')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {}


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


def world(**fields):
    """A data segment: the teams of the match `DS:D6E4`, `D6E6`; other bytes by address (`D0C4=1`, the key is the whole address)."""
    ds = base()
    ds[0xD6E4:0xD6E8] = bytes([1, 0, 2, 0])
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


def random_map(rng, hot):
    pool = [0, 1, 2, 3, 5, 6, 7, 8, 9, 0x10, 0x40, 0x80, 0xFF, 0xCF, 0xEA, 0xEF, 0xFE]
    raw = bytearray(rng.choices(pool, k=ORACLE.MAP_SIZE))
    return raw


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    rows = bytearray(ORACLE.ROWS_SIZE)
    rows15 = bytearray(ORACLE.ROWS15_SIZE)
    teams = bytearray(ORACLE.TEAMS_SIZE)
    for team in range(1, 14):                                                               # the word at the team record - 0x12: the team's class (the table holds 256 bytes, the region beyond reads 0)
        at = team * 62 - 0x12
        teams[at:at + 2] = rng.choice([0, 1, 2, 3, 7, 0x20, 62, 63, 0x100, 0x101, 0x1FF, rng.randrange(0, 64)]).to_bytes(2, 'little')
    for who in range(0, 60):
        rows[who * 8] = rng.choice([1, 2, 3, 4, 7, 12])
        rows[who * 8 + 1] = rng.choice([17, 18, 19, 20, 21, 25, 30, 33, rng.randrange(16, 40)])
        rows[who * 8 + 2] = rng.choice([17, 18, 20, 22, 25, 30, rng.randrange(16, 40)])
        rows15[who * 15 + 7] = rng.choice([0, 1, 5, 0x10, 0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF, rng.randrange(256)])
        rows15[who * 15 + 8] = rng.choice([0, 0, 1, 5, 0x19, 0x7F, 0x80, 0xFF, rng.randrange(256)])
        rows15[who * 15 + 0xE] = rng.choice([0, 1, 2, 3, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    table = bytearray(rng.choice([0, 0x20, 0x40, 0x60, 0x80, 0xA0, 0xE0, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.TABLE2_SIZE))
    script = {'0D01': [rng.choice([0, 1, 2, 3, 4, 5, 7, 8, 0x7F, 0xFF]) for _ in range(rng.choice([0, 1, 2, 12]))]}
    who = rng.randrange(1, 60)
    if name == '11EC':
        args = [who, rng.choice([0, 1, 5, 0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF, 0x100, 0x101, rng.randrange(65536)])]
    elif name == '13F9':
        args = [who]
    else:
        args = [who, rng.choice([0, 1, 0x100])]
    return name, args, bytes(32), ORACLE.with_rows_pointer(ds), bytes(rows), bytes(rows15), bytes(teams), bytes(table), script


HELPERS = []


def machine(name, args, rec_, ds, rows, rows15, teams, table, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, rows15, teams, script, b'', b'', table)


def compare(name, args, rec_, ds, rows, rows15, teams, table, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the draw, the data segment, the rating rows, the stack."""
    want = machine(name, args, rec_, ds, rows, rows15, teams, table, script)
    try:
        value, calls, d2, f2 = model.rule(name, args, rows, rows15, teams, table, ds, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = want['ax'] & 0xFF if name in VALUE_ROUTINES else None
    if got != value or want['calls'] != calls or want['ds'] != d2 or want['rows15'] != f2 or not want['balanced']:
        return f'{name} {args}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; rows {want["rows15"] == f2} data segment {want["ds"] == d2} stack {want["balanced"]}'
    return None


VALUE_ROUTINES = ('11EC', '13F9')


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


NAMED = []          # (claim, routine, args, record, data segment, rows, rows15, teams, table, script)


def named(claim, routine, args, rows=None, rows15=None, teams=None, table=None, script=None):
    ds = ORACLE.with_rows_pointer(base())
    NAMED.append((claim, routine, list(args), bytes(32), ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows.ljust(ORACLE.ROWS_SIZE, b'\0'), bytes(ORACLE.ROWS15_SIZE) if rows15 is None else rows15.ljust(ORACLE.ROWS15_SIZE, b'\0'),
                  bytes(ORACLE.TEAMS_SIZE) if teams is None else teams.ljust(ORACLE.TEAMS_SIZE, b'\0'), bytes(ORACLE.TABLE2_SIZE) if table is None else table.ljust(ORACLE.TABLE2_SIZE, b'\0'), script or {}))


def row8(who, team=1, age=25, limit=25):
    return bytes([0] * (who * 8)) + bytes([team, age, limit, 0, 0, 0, 0, 0])


def row15(who, rating=10, state=0, days=0):
    raw = bytearray(15 * (who + 1))
    raw[who * 15 + 7], raw[who * 15 + 8], raw[who * 15 + 0xE] = rating, state, days
    return bytes(raw)


named('11EC: a value below 1 is 1; above the cap 32 (age within the limit + 3) the cap', '11EC', [3, 0], rows=row8(3, age=20, limit=20))
named('11EC: above the cap 32', '11EC', [3, 40], rows=row8(3, age=20, limit=20))
named('11EC: an age above the limit + 3: the second cap 25', '11EC', [3, 40], rows=row8(3, age=30, limit=20))
named('11EC: an age above 19: capped by the team class (0x1B + the class)', '11EC', [3, 31], rows=row8(3, age=21, limit=22), teams=bytes(44) + bytes([0, 0]), table=bytes(8) + bytes([0, 0, 0x20, 0]) + bytes(244))
named('13F9: the rating moves by the draws, the days fall by a third draw and stop at 0', '13F9', [3], rows=row8(3), rows15=row15(3, rating=10, days=2), script={'0D01': [1, 3, 5]})
named('13F9: the days do not run out', '13F9', [3], rows=row8(3), rows15=row15(3, rating=10, days=9), script={'0D01': [1, 3, 2]})
named('14A5: the state above 0 and the flag: the rating by random(2), random(8); the state := the rating', '14A5', [3, 1], rows=row8(3), rows15=row15(3, rating=10, state=5), script={'0D01': [1, 4]})
named('14A5: the state above 0, no flag: random(3), random(2), then +1 below 0x19', '14A5', [3, 0], rows=row8(3), rows15=row15(3, rating=10, state=5), script={'0D01': [1, 1]})
named('14A5: no state: the injury step decides the state', '14A5', [3, 0], rows=row8(3), rows15=row15(3, rating=10, state=0, days=1), script={'0D01': [0, 0, 1]})


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(3000)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, rows15, teams, table, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, rows15, teams, table, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, rows15, teams, table, script in NAMED:
        want = machine(routine, args, record, ds, rows, rows15, teams, table, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': want['ax'] & 0xFF if routine in VALUE_ROUTINES else None, 'calls': want['calls'], 'data_changed': changed(ds, want['ds']),
                    'rows15_changed': changed(rows15.ljust(len(want['rows15']), b'\0'), want['rows15']), 'balanced': want['balanced']})
    return {'task': 'T313', 'what': 'the values, the calls to the draw and the bytes written by the routines 1998:11EC, 13F9 and 14A5 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: the routine now gives other bytes')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T313 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
