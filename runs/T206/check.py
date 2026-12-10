#!/usr/bin/env python3
"""T206: the player salaries and the win bonuses of the weekly statement: 06E8:0030 with 1B55:483C (the wage of a code) and 1B55:1735 (did the club win) (F203).

    python3 runs/T206/check.py --check       the listing and the wage table, the committed screens, then (with .cache) the saved season
    python3 runs/T206/check.py --record      write wages-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F203 cites are present.
2. The wage table (committed, static data dump): `DS:9828`, 256 words, non-decreasing from 0 to 19000; a player's weekly wage is twice the word at his wage code
   (`p15[9]`).
3. The screens (committed, `runs/*/session-*/step-*.json`): in each of the 61 distinct CASH FLOW statements the Win bonuses are 0 or the Player salaries / 5.
4. The season (private, .cache/saves; rule 14): in the ten saves the human club's Player salaries (`R+0x4A`) are the sum of the wages of the first team's players
   (the nine saves in which the squad is the one the week was settled on; the tenth was saved after a contract changed one wage by 150, and its statement is the bill of the
   earlier save), and the Win bonuses (`R+0x4E`) are a fifth of it in the five weeks the club won a league or cup match and 0 in the five others.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import glob
import hashlib
import importlib.util
import json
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


T205 = _load(205)
T204, T202 = T205.T204, T205.T202
T201, T197, T193, T189 = T202.T201, T202.T197, T202.T193, T202.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'wages-r0001.json'
SCORE = T189.OFF['[DS:D7CE]']
RESERVE_BASE, RESERVE_STRIDE = 0x2E, 0x28
WAGE_TABLE_SHA = '42c09d00a85bb2f60c2aa6222849933ce8c8d849138482b25f6cfe8ac57455f5'

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_01.asm', '0030', 'enter 0x18, 0'),
    ('seg_06E8_01.asm', '0034', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '0038', 'mov word ptr [bp - 0x10], di'),
    ('seg_06E8_01.asm', '003B', 'mov word ptr [bp - 0xe], es'),
    ('seg_06E8_01.asm', '003E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '0042', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0044', 'mov di, ax'),
    ('seg_06E8_01.asm', '0046', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '004A', 'xor ah, ah'),
    ('seg_06E8_01.asm', '004C', 'imul ax, ax, 0x3e'),
    ('seg_06E8_01.asm', '004F', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '0053', 'add di, ax'),
    ('seg_06E8_01.asm', '0055', 'add di, 0xffc2'),
    ('seg_06E8_01.asm', '0059', 'mov word ptr [bp - 0x14], di'),
    ('seg_06E8_01.asm', '005C', 'mov word ptr [bp - 0x12], es'),
    ('seg_06E8_01.asm', '005F', 'xor ax, ax'),
    ('seg_06E8_01.asm', '0061', 'mov word ptr [bp - 0xc], ax'),
    ('seg_06E8_01.asm', '0064', 'mov word ptr [bp - 0xa], ax'),
    ('seg_06E8_01.asm', '0067', 'mov word ptr [bp - 8], 1'),
    ('seg_06E8_01.asm', '006C', 'mov word ptr [bp - 6], 0'),
    ('seg_06E8_01.asm', '0071', 'jmp 0x7b'),
    ('seg_06E8_01.asm', '0073', 'add word ptr [bp - 8], 1'),
    ('seg_06E8_01.asm', '0077', 'adc word ptr [bp - 6], 0'),
    ('seg_06E8_01.asm', '007B', 'mov ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '007E', 'shl ax, 1'),
    ('seg_06E8_01.asm', '0080', 'les di, ptr [bp - 0x14]'),
    ('seg_06E8_01.asm', '0083', 'add di, ax'),
    ('seg_06E8_01.asm', '0085', 'cmp word ptr es:[di - 2], 0'),
    ('seg_06E8_01.asm', '008A', 'je 0xb3'),
    ('seg_06E8_01.asm', '008C', 'mov ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '008F', 'shl ax, 1'),
    ('seg_06E8_01.asm', '0091', 'les di, ptr [bp - 0x14]'),
    ('seg_06E8_01.asm', '0094', 'add di, ax'),
    ('seg_06E8_01.asm', '0096', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_06E8_01.asm', '009B', 'les di, ptr [0xd7be]'),
    ('seg_06E8_01.asm', '009F', 'add di, ax'),
    ('seg_06E8_01.asm', '00A1', 'mov al, byte ptr es:[di + 9]'),
    ('seg_06E8_01.asm', '00A5', 'xor ah, ah'),
    ('seg_06E8_01.asm', '00A7', 'push ax'),
    ('seg_06E8_01.asm', '00A8', 'call far 1B55:483C'),
    ('seg_06E8_01.asm', '00AD', 'add word ptr [bp - 0xc], ax'),
    ('seg_06E8_01.asm', '00B0', 'adc word ptr [bp - 0xa], dx'),
    ('seg_06E8_01.asm', '00B3', 'mov ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '00B6', 'shl ax, 1'),
    ('seg_06E8_01.asm', '00B8', 'mov dx, ax'),
    ('seg_06E8_01.asm', '00BA', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '00BD', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '00C1', 'xor ah, ah'),
    ('seg_06E8_01.asm', '00C3', 'imul ax, ax, 0x28'),
    ('seg_06E8_01.asm', '00C6', 'add di, ax'),
    ('seg_06E8_01.asm', '00C8', 'add di, dx'),
    ('seg_06E8_01.asm', '00CA', 'cmp word ptr es:[di + 0x2e], 0'),
    ('seg_06E8_01.asm', '00CF', 'je 0x105'),
    ('seg_06E8_01.asm', '00D1', 'mov ax, word ptr [bp - 8]'),
    ('seg_06E8_01.asm', '00D4', 'shl ax, 1'),
    ('seg_06E8_01.asm', '00D6', 'mov dx, ax'),
    ('seg_06E8_01.asm', '00D8', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '00DB', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '00DF', 'xor ah, ah'),
    ('seg_06E8_01.asm', '00E1', 'imul ax, ax, 0x28'),
    ('seg_06E8_01.asm', '00E4', 'add di, ax'),
    ('seg_06E8_01.asm', '00E6', 'add di, dx'),
    ('seg_06E8_01.asm', '00E8', 'imul ax, word ptr es:[di + 0x2e], 0xf'),
    ('seg_06E8_01.asm', '00ED', 'les di, ptr [0xd7be]'),
    ('seg_06E8_01.asm', '00F1', 'add di, ax'),
    ('seg_06E8_01.asm', '00F3', 'mov al, byte ptr es:[di + 9]'),
    ('seg_06E8_01.asm', '00F7', 'xor ah, ah'),
    ('seg_06E8_01.asm', '00F9', 'push ax'),
    ('seg_06E8_01.asm', '00FA', 'call far 1B55:483C'),
    ('seg_06E8_01.asm', '00FF', 'add word ptr [bp - 0xc], ax'),
    ('seg_06E8_01.asm', '0102', 'adc word ptr [bp - 0xa], dx'),
    ('seg_06E8_01.asm', '0105', 'cmp word ptr [bp - 6], 0'),
    ('seg_06E8_01.asm', '0109', 'je 0x10e'),
    ('seg_06E8_01.asm', '010B', 'jmp 0x73'),
    ('seg_06E8_01.asm', '010E', 'cmp word ptr [bp - 8], 0x14'),
    ('seg_06E8_01.asm', '0112', 'je 0x117'),
    ('seg_06E8_01.asm', '0114', 'jmp 0x73'),
    ('seg_06E8_01.asm', '0117', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '011A', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '011D', 'xor ah, ah'),
    ('seg_06E8_01.asm', '011F', 'mov si, ax'),
    ('seg_06E8_01.asm', '0121', 'shl ax, 1'),
    ('seg_06E8_01.asm', '0123', 'add ax, si'),
    ('seg_06E8_01.asm', '0125', 'mov dx, ax'),
    ('seg_06E8_01.asm', '0127', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '012B', 'xor ah, ah'),
    ('seg_06E8_01.asm', '012D', 'mov di, ax'),
    ('seg_06E8_01.asm', '012F', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '0133', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0135', 'imul ax, ax, 0xae'),
    ('seg_06E8_01.asm', '0139', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_01.asm', '013D', 'add di, ax'),
    ('seg_06E8_01.asm', '013F', 'add di, dx'),
    ('seg_06E8_01.asm', '0141', 'add di, 0xff4f'),
    ('seg_06E8_01.asm', '0145', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_01.asm', '014A', 'je 0x1af'),
    ('seg_06E8_01.asm', '014C', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '014F', 'cmp al, 1'),
    ('seg_06E8_01.asm', '0151', 'jb 0x15b'),
    ('seg_06E8_01.asm', '0153', 'cmp al, 2'),
    ('seg_06E8_01.asm', '0155', 'jbe 0x1af'),
    ('seg_06E8_01.asm', '0157', 'cmp al, 9'),
    ('seg_06E8_01.asm', '0159', 'je 0x1af'),
    ('seg_06E8_01.asm', '015B', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '015E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '0162', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0164', 'mov di, ax'),
    ('seg_06E8_01.asm', '0166', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '016A', 'xor ah, ah'),
    ('seg_06E8_01.asm', '016C', 'push ax'),
    ('seg_06E8_01.asm', '016D', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '0170', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '0173', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0175', 'push ax'),
    ('seg_06E8_01.asm', '0176', 'call far 1B55:1735'),
    ('seg_06E8_01.asm', '017B', 'or al, al'),
    ('seg_06E8_01.asm', '017D', 'je 0x1af'),
    ('seg_06E8_01.asm', '017F', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0182', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '0185', 'mov cx, 5'),
    ('seg_06E8_01.asm', '0188', 'xor bx, bx'),
    ('seg_06E8_01.asm', '018A', 'call far 26C9:0A67'),
    ('seg_06E8_01.asm', '018F', 'mov cx, ax'),
    ('seg_06E8_01.asm', '0191', 'mov bx, dx'),
    ('seg_06E8_01.asm', '0193', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '0196', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '019A', 'xor ah, ah'),
    ('seg_06E8_01.asm', '019C', 'imul ax, ax, 0x5e'),
    ('seg_06E8_01.asm', '019F', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '01A3', 'add di, ax'),
    ('seg_06E8_01.asm', '01A5', 'mov word ptr es:[di - 0x10], cx'),
    ('seg_06E8_01.asm', '01A9', 'mov word ptr es:[di - 0xe], bx'),
    ('seg_06E8_01.asm', '01AD', 'jmp 0x1cb'),
    ('seg_06E8_01.asm', '01AF', 'les di, ptr [bp - 0x10]'),
    ('seg_06E8_01.asm', '01B2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '01B6', 'xor ah, ah'),
    ('seg_06E8_01.asm', '01B8', 'imul ax, ax, 0x5e'),
    ('seg_06E8_01.asm', '01BB', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '01BF', 'add di, ax'),
    ('seg_06E8_01.asm', '01C1', 'xor ax, ax'),
    ('seg_06E8_01.asm', '01C3', 'mov word ptr es:[di - 0x10], ax'),
    ('seg_06E8_01.asm', '01C7', 'mov word ptr es:[di - 0xe], ax'),
    ('seg_06E8_01.asm', '01CB', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '01CE', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '01D1', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_01.asm', '01D4', 'mov word ptr [bp - 2], dx'),
    ('seg_06E8_01.asm', '01D7', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '01DA', 'mov dx, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '01DD', 'leave'),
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
    ('seg_1B55_03.asm', '1735', 'enter 4, 0'),
    ('seg_1B55_03.asm', '1739', 'mov dx, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '173C', 'imul ax, word ptr [bp + 8], 0x3a'),
    ('seg_1B55_03.asm', '1740', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '1744', 'add di, ax'),
    ('seg_1B55_03.asm', '1746', 'add di, dx'),
    ('seg_1B55_03.asm', '1748', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '174C', 'push ax'),
    ('seg_1B55_03.asm', '174D', 'lea di, [bp - 4]'),
    ('seg_1B55_03.asm', '1750', 'push ss'),
    ('seg_1B55_03.asm', '1751', 'push di'),
    ('seg_1B55_03.asm', '1752', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '1757', 'mov al, byte ptr [bp - 4]'),
    ('seg_1B55_03.asm', '175A', 'cmp al, byte ptr [bp - 3]'),
    ('seg_1B55_03.asm', '175D', 'ja 0x178c'),
    ('seg_1B55_03.asm', '175F', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1762', 'mov si, ax'),
    ('seg_1B55_03.asm', '1764', 'shl ax, 1'),
    ('seg_1B55_03.asm', '1766', 'add ax, si'),
    ('seg_1B55_03.asm', '1768', 'mov dx, ax'),
    ('seg_1B55_03.asm', '176A', 'imul ax, word ptr [bp + 8], 0xae'),
    ('seg_1B55_03.asm', '176F', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '1773', 'add di, ax'),
    ('seg_1B55_03.asm', '1775', 'add di, dx'),
    ('seg_1B55_03.asm', '1777', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '177C', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '177E', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1780', 'shr ax, 4'),
    ('seg_1B55_03.asm', '1783', 'cmp ax, 8'),
    ('seg_1B55_03.asm', '1786', 'je 0x178c'),
    ('seg_1B55_03.asm', '1788', 'mov al, 0'),
    ('seg_1B55_03.asm', '178A', 'jmp 0x178e'),
    ('seg_1B55_03.asm', '178C', 'mov al, 1'),
    ('seg_1B55_03.asm', '178E', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_03.asm', '1791', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1794', 'leave'),
    ('seg_1B55_03.asm', '1795', 'retf 4'),
    ('seg_232A_01.asm', '01E3', 'push bp'),
    ('seg_232A_01.asm', '01E4', 'mov bp, sp'),
    ('seg_232A_01.asm', '01E6', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '01E9', 'and al, 0xf'),
    ('seg_232A_01.asm', '01EB', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '01EE', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '01F1', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '01F4', 'and al, 0xf0'),
    ('seg_232A_01.asm', '01F6', 'xor ah, ah'),
    ('seg_232A_01.asm', '01F8', 'shr ax, 4'),
    ('seg_232A_01.asm', '01FB', 'mov byte ptr es:[di + 1], al'),
    ('seg_232A_01.asm', '01FF', 'leave'),
    ('seg_232A_01.asm', '0200', 'retf 6'),
]
WAGE_WORDS = [DS[0x9828 + 2 * i] | DS[0x9829 + 2 * i] << 8 for i in range(256)]
BONUS_DIVISOR = 5
NO_BONUS_KINDS = (1, 2, 9)


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    errs = []
    if hashlib.sha256(bytes(DS[0x9828 + i] for i in range(512))).hexdigest() != WAGE_TABLE_SHA:
        errs.append('DS:9828')
    if WAGE_WORDS[:3] != [0, 1, 2] or WAGE_WORDS[255] != 19000 or any(a > b for a, b in zip(WAGE_WORDS, WAGE_WORDS[1:])):
        errs.append('DS:9828 shape')
    return errs


def wage(code):
    """1B55:483C: twice the word of the table at the wage code (a 16-bit shift)."""
    return (WAGE_WORDS[code] << 1) & 0xFFFF


def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def bill(ids, codes):
    """06E8:0030 (0067-00B3, 00B3-0105, 0105-0114): the sum of the wages of the players in the 20 first-team words and the 20 reserve words of the manager."""
    return sum(wage(codes[p]) for p in ids if p)


def won(own, opp, status):
    """1B55:1735: more goals than the opponent, or the calendar's status nibble 8 (the decider's winner)."""
    return own > opp or status == 8


def win_bonus(total, kind, opponent, did_win):
    """06E8:0114-01CB: a fifth of the bill (signed 32-bit divide, truncating) for a win in a league or cup fixture; not in a friendly (kinds 1, 2) or kind 9."""
    if opponent == 0 or kind in NO_BONUS_KINDS or not did_win:
        return 0
    return trunc_div(total, BONUS_DIVISOR)


def squad_ids(img, club=HUMAN, manager=1):
    rec = T193.rec(img, club)
    first = [rec[2 * k] | rec[2 * k + 1] << 8 for k in range(20)]
    base = T189.OFF['[DS:D7D2]'] + RESERVE_STRIDE * manager + RESERVE_BASE
    reserves = [img[base + 2 * s] | img[base + 2 * s + 1] << 8 for s in range(1, 21)]
    return first, reserves


def season_bill(img, first=True, reserves=True, scale=2):
    f, r = squad_ids(img)
    ids = (f if first else []) + (r if reserves else [])
    return sum(scale * WAGE_WORDS[T197.p15(img, p)[9]] for p in ids if p)


def result(img, week):
    """(own goals, opponent's goals, status nibble) of the human club's fixture of the week."""
    b = img[SCORE + (HUMAN - 1) * 58 + week - 1]
    return b & 15, b >> 4, cal(img, HUMAN, week)[2] >> 4


BONUS_MUTATIONS = {
    'divisor_4': lambda total, kind, opp, w: trunc_div(total, 4) if opp and kind not in NO_BONUS_KINDS and w else 0,
    'divisor_6': lambda total, kind, opp, w: trunc_div(total, 6) if opp and kind not in NO_BONUS_KINDS and w else 0,
    'any_match': lambda total, kind, opp, w: trunc_div(total, 5) if opp and kind not in NO_BONUS_KINDS else 0,
    'friendly_counts': lambda total, kind, opp, w: trunc_div(total, 5) if opp and w else 0,
    'cups_excluded': lambda total, kind, opp, w: trunc_div(total, 5) if opp and kind == 0 and w else 0,
}


def season_survey(games):
    cnt = dict(saves=0, bill_ok=0, bonus_ok=0, bill_mismatch=[], reserves_nonzero=0, wins=[], codes_changed={})
    mut = {k: 0 for k in BONUS_MUTATIONS}
    by = dict((img[GAME], img) for _, img in games)
    for _, img in games:
        w = img[GAME]
        rec = T204.record_of(img)
        kind, opp = cal(img, HUMAN, w)[:2]
        own, other, status = result(img, w)
        did = won(own, other, status)
        total = season_bill(img)
        cnt['saves'] += 1
        cnt['reserves_nonzero'] += sum(1 for p in squad_ids(img)[1] if p)
        if total == rec[0x4A]:
            cnt['bill_ok'] += 1
        else:
            cnt['bill_mismatch'].append((w, total, rec[0x4A]))
        cnt['bonus_ok'] += int(win_bonus(rec[0x4A], kind, opp, did) == rec[0x4E])
        if rec[0x4E]:
            cnt['wins'].append(w)
        for k, f in BONUS_MUTATIONS.items():
            mut[k] += int(f(rec[0x4A], kind, opp, did) != rec[0x4E])
    cnt['bonus_mutations_contradicted'] = mut
    # the week-5 save was taken after a contract changed a wage: its statement is the bill of the week-4 save
    a, b = by[4], by[5]
    cnt['week5_statement_is_week4_bill'] = int(season_bill(a) == T204.record_of(b)[0x4A])
    fa, _ = squad_ids(a)
    fb, _ = squad_ids(b)
    cnt['codes_changed'] = {p: [T197.p15(a, p)[9], T197.p15(b, p)[9]] for p in fa if p and T197.p15(a, p)[9] != T197.p15(b, p)[9]}
    cnt['same_first_team'] = int(fa == fb)
    cnt['mutations'] = {'scale_1': sum(season_bill(img, scale=1) != T204.record_of(img)[0x4A] for _, img in games),
                        'scale_3': sum(season_bill(img, scale=3) != T204.record_of(img)[0x4A] for _, img in games),
                        'no_first_team': sum(season_bill(img, first=False) != T204.record_of(img)[0x4A] for _, img in games),
                        'no_reserves': sum(season_bill(img, reserves=False) != T204.record_of(img)[0x4A] for _, img in games)}
    return cnt


def screen_survey(seen):
    cnt = dict(statements=len(seen), ok=0, nonzero=0, salaries=set())
    mut = {'divisor_4': 0, 'divisor_6': 0}
    for key in seen:
        s = dict(key)
        sal, bon = s['Player salaries'], s['Win bonuses']
        cnt['ok'] += int(bon in (0, trunc_div(sal, BONUS_DIVISOR)))
        cnt['nonzero'] += int(bon != 0)
        cnt['salaries'].add(sal)
        mut['divisor_4'] += int(bon not in (0, trunc_div(sal, 4)))
        mut['divisor_6'] += int(bon not in (0, trunc_div(sal, 6)))
    cnt['salaries'] = sorted(cnt['salaries'])
    cnt['mutations'] = mut
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T206 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T206 listing ok: {len(CITED)} cited instructions and the wage table')
    sc = screen_survey(T205.screens())
    if sc['statements'] < 61 or sc['ok'] != sc['statements'] or sc['nonzero'] < 26 or 0 in sc['mutations'].values():
        raise SystemExit(f'T206 FAILED: the screens: {sc}')
    print(f"T206 screens ok: {sc['statements']} statements, {sc['nonzero']} with win bonuses, each a fifth of the salaries {sc['salaries']}; divisors 4 and 6 are refused")
    out = {'screens': json.loads(json.dumps(sc))}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T206 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        if (ss['saves'], ss['bill_ok'], ss['bonus_ok'], ss['bill_mismatch'], ss['week5_statement_is_week4_bill'], ss['same_first_team'],
                ss['codes_changed']) != (10, 9, 10, [(5, 57170, 57320)], 1, 1, {2596: [217, 215]}):
            raise SystemExit(f'T206 FAILED: {ss}')
        if 0 in ss['bonus_mutations_contradicted'].values() or ss['mutations']['scale_1'] != 10 or ss['mutations']['scale_3'] != 10 \
                or ss['mutations']['no_first_team'] != 10 or ss['mutations']['no_reserves'] != len(ss['bill_mismatch']):
            raise SystemExit(f'T206 FAILED: a changed reading is not refused: {ss}')
        print(f"T206 ok: {ss['saves']} saves: Player salaries = the first team's wages in {ss['bill_ok']} (the week-5 save follows a contract: player 2596's code 217 to 215, 3,950 to 3,800;")
        print(f"  its statement 57,320 is the week-4 save's bill); Win bonuses = a fifth in the weeks {ss['wins']} (the wins) and 0 in the other five; reserves listed: {ss['reserves_nonzero']}")
        print(f"  changed readings: bonus {ss['bonus_mutations_contradicted']} saves contradicted; wage {ss['mutations']}")
        out['season'] = json.loads(json.dumps(ss))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T206 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T206', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
