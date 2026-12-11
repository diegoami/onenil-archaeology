#!/usr/bin/env python3
"""T222: the LEAGUE RESULTS screen (01EF:3EE3, 3DD9): the stored screen, the match number, the league's name and the matches of a matchday, against the committed screens (F219).

    python3 runs/T222/check.py --check       the listing, the tables (committed); the committed LEAGUE RESULTS screens: each is exactly the screen the routines draw from the matches it shows, and the matches obey the rules of a double round robin
    python3 runs/T222/check.py --record      write results-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F219 cites are present; the stored screens DS:7204 (the frame), DS:6C12 and DS:4EDA (the prompt rows), the labels DS:8826 + 8 week and the table DS:02B5 are the bytes F219 reads.
2. The screens (committed step records, 80 x 25 text): each distinct screen whose first row reads `LEAGUE RESULTS` is parsed into the matchday (`MATCH NO #n`), the league, the matches (home, goals, goals, away) and the prompt row.
3. The rule: the screen is the decoded stored screen DS:7204, the label of the game week `DS:8826 + 8 week` (`#n`: the league's matchday n) at (3, 10), the league's name at (5, 21), the matches from the row 6, every second row, each drawn by 1B55:167D at the column 38 (F216), the prompt row DS:4EDA (`press any key`) or DS:6C12 (browsed);
   and the matches obey a double round robin: the 16 clubs of a league play once on each matchday, every club hosts every other once, and the second half repeats the first with the sides swapped 15 matchdays later.
Records hold counts and decoded numbers (rule 13, 14); the clubs' names are on the screens, not in the record.
"""
import argparse
import ast
import collections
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


T221 = _load(221)
T220 = T221.T220
T219 = T221.T219
T216 = T221.T216
T215 = T221.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'results-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x7204, 217): '44b75fe6024a2017b40c0ad92c31b4bffddb8381bc6353de00df37334689df18',      # the stored screen of the results
    (0x6C12, 89): '4192b7dc78ef61b4e425c54a776efc69d2006f44ed7c73fe4c63bb0dc2defd6c',       # the prompt row of the results when they are browsed
    (0x4EDA, 25): '37d72f4c6ab4174b8983f8d41a7d2ec124c3f64f3469ac1d80051ec4a9d0acf1',       # the prompt row `press any key`
    (0x8826, 456): '7f1177048559d522f9a11738e11958613f6530e50bfc481a50fb5033bfa84fad',      # the labels of the game weeks 0 ... 56 (8 bytes each): `#1` ... `#30` for the league's matchdays, `R#1`, `QF`, `SF`, `Final` for the cups'
    (0x2B5, 4): '11db52a1d77643c92ee869280198afb9135dea1f578fd3a6c35bbc52e1de3a59',         # the first positions of the leagues' pages
}
CITED = [   # (file, address, the listing's text)
    ('seg_01EF_06.asm', '3DD9', 'enter 0xa, 0'),
    ('seg_01EF_06.asm', '3DDD', 'mov di, 0x7204'),
    ('seg_01EF_06.asm', '3DE0', 'push ds'),
    ('seg_01EF_06.asm', '3DE1', 'push di'),
    ('seg_01EF_06.asm', '3DE2', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '3DE5', 'push ds'),
    ('seg_01EF_06.asm', '3DE6', 'push di'),
    ('seg_01EF_06.asm', '3DE7', 'call far 232A:052F'),
    ('seg_01EF_06.asm', '3DEC', 'push 0xe'),
    ('seg_01EF_06.asm', '3DEE', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_06.asm', '3DF1', 'shl di, 3'),
    ('seg_01EF_06.asm', '3DF4', 'add di, 0x8826'),
    ('seg_01EF_06.asm', '3DF8', 'push ds'),
    ('seg_01EF_06.asm', '3DF9', 'push di'),
    ('seg_01EF_06.asm', '3DFA', 'push 3'),
    ('seg_01EF_06.asm', '3DFC', 'push 0xa'),
    ('seg_01EF_06.asm', '3DFE', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '3E01', 'push ds'),
    ('seg_01EF_06.asm', '3E02', 'push di'),
    ('seg_01EF_06.asm', '3E03', 'call far 232A:041B'),
    ('seg_01EF_06.asm', '3E08', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_06.asm', '3E0B', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_01EF_06.asm', '3E0F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3E11', 'imul ax, ax, 0x3e'),
    ('seg_01EF_06.asm', '3E14', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_06.asm', '3E18', 'add di, ax'),
    ('seg_01EF_06.asm', '3E1A', 'add di, 0xffc2'),
    ('seg_01EF_06.asm', '3E1E', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_06.asm', '3E21', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_06.asm', '3E24', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_06.asm', '3E28', 'cwde'),
    ('seg_01EF_06.asm', '3E29', 'mov di, ax'),
    ('seg_01EF_06.asm', '3E2B', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_01EF_06.asm', '3E2F', 'push ax'),
    ('seg_01EF_06.asm', '3E30', 'les di, ptr [bp - 8]'),
    ('seg_01EF_06.asm', '3E33', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_06.asm', '3E37', 'cwde'),
    ('seg_01EF_06.asm', '3E38', 'mov di, ax'),
    ('seg_01EF_06.asm', '3E3A', 'shl di, 4'),
    ('seg_01EF_06.asm', '3E3D', 'add di, 0xdce6'),
    ('seg_01EF_06.asm', '3E41', 'push ds'),
    ('seg_01EF_06.asm', '3E42', 'push di'),
    ('seg_01EF_06.asm', '3E43', 'push 5'),
    ('seg_01EF_06.asm', '3E45', 'push 0x15'),
    ('seg_01EF_06.asm', '3E47', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '3E4A', 'push ds'),
    ('seg_01EF_06.asm', '3E4B', 'push di'),
    ('seg_01EF_06.asm', '3E4C', 'call far 232A:041B'),
    ('seg_01EF_06.asm', '3E51', 'mov word ptr [bp - 4], 4'),
    ('seg_01EF_06.asm', '3E56', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_06.asm', '3E59', 'add ax, 7'),
    ('seg_01EF_06.asm', '3E5C', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_06.asm', '3E5F', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_06.asm', '3E62', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_06.asm', '3E65', 'ja 0x3ec6'),
    ('seg_01EF_06.asm', '3E67', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_06.asm', '3E6A', 'jmp 0x3e6f'),
    ('seg_01EF_06.asm', '3E6C', 'inc word ptr [bp - 2]'),
    ('seg_01EF_06.asm', '3E6F', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_06.asm', '3E72', 'mov si, ax'),
    ('seg_01EF_06.asm', '3E74', 'shl ax, 1'),
    ('seg_01EF_06.asm', '3E76', 'add ax, si'),
    ('seg_01EF_06.asm', '3E78', 'mov dx, ax'),
    ('seg_01EF_06.asm', '3E7A', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_06.asm', '3E7D', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_01EF_06.asm', '3E81', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3E83', 'imul ax, ax, 0xae'),
    ('seg_01EF_06.asm', '3E87', 'les di, ptr [0xd7ca]'),
    ('seg_01EF_06.asm', '3E8B', 'add di, ax'),
    ('seg_01EF_06.asm', '3E8D', 'add di, dx'),
    ('seg_01EF_06.asm', '3E8F', 'add di, 0xff4f'),
    ('seg_01EF_06.asm', '3E93', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_06.asm', '3E97', 'jne 0x3ebe'),
    ('seg_01EF_06.asm', '3E99', 'mov al, byte ptr es:[di + 2]'),
    ('seg_01EF_06.asm', '3E9D', 'and al, 0xf'),
    ('seg_01EF_06.asm', '3E9F', 'cmp al, 1'),
    ('seg_01EF_06.asm', '3EA1', 'jne 0x3ebe'),
    ('seg_01EF_06.asm', '3EA3', 'add word ptr [bp - 4], 2'),
    ('seg_01EF_06.asm', '3EA7', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_06.asm', '3EAA', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_01EF_06.asm', '3EAE', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3EB0', 'push ax'),
    ('seg_01EF_06.asm', '3EB1', 'push word ptr [bp + 6]'),
    ('seg_01EF_06.asm', '3EB4', 'push word ptr [bp - 4]'),
    ('seg_01EF_06.asm', '3EB7', 'push 0x26'),
    ('seg_01EF_06.asm', '3EB9', 'call far 1B55:167D'),
    ('seg_01EF_06.asm', '3EBE', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_06.asm', '3EC1', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_06.asm', '3EC4', 'jne 0x3e6c'),
    ('seg_01EF_06.asm', '3EC6', 'leave'),
    ('seg_01EF_06.asm', '3EC7', 'ret 4'),
    ('seg_01EF_06.asm', '3EE3', 'enter 2, 0'),
    ('seg_01EF_06.asm', '3EE7', 'mov di, word ptr [bp + 8]'),
    ('seg_01EF_06.asm', '3EEA', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_01EF_06.asm', '3EEF', 'mov al, 0'),
    ('seg_01EF_06.asm', '3EF1', 'je 0x3ef4'),
    ('seg_01EF_06.asm', '3EF3', 'inc ax'),
    ('seg_01EF_06.asm', '3EF4', 'push ax'),
    ('seg_01EF_06.asm', '3EF5', 'mov di, 0x3eca'),
    ('seg_01EF_06.asm', '3EF8', 'push cs'),
    ('seg_01EF_06.asm', '3EF9', 'push di'),
    ('seg_01EF_06.asm', '3EFA', 'call far 232A:0098'),
    ('seg_01EF_06.asm', '3EFF', 'or al, al'),
    ('seg_01EF_06.asm', '3F01', 'je 0x3f06'),
    ('seg_01EF_06.asm', '3F03', 'jmp 0x3fbf'),
    ('seg_01EF_06.asm', '3F06', 'push word ptr [bp + 8]'),
    ('seg_01EF_06.asm', '3F09', 'call far 1B55:791E'),
    ('seg_01EF_06.asm', '3F0E', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_06.asm', '3F12', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_06.asm', '3F16', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F18', 'mov di, ax'),
    ('seg_01EF_06.asm', '3F1A', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_06.asm', '3F1F', 'jne 0x3f27'),
    ('seg_01EF_06.asm', '3F21', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_06.asm', '3F25', 'jmp 0x3f4c'),
    ('seg_01EF_06.asm', '3F27', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_06.asm', '3F2B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_06.asm', '3F2F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F31', 'mov di, ax'),
    ('seg_01EF_06.asm', '3F33', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_06.asm', '3F37', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F39', 'imul ax, ax, 0x3e'),
    ('seg_01EF_06.asm', '3F3C', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_06.asm', '3F40', 'add di, ax'),
    ('seg_01EF_06.asm', '3F42', 'mov al, byte ptr es:[di - 7]'),
    ('seg_01EF_06.asm', '3F46', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F48', 'inc ax'),
    ('seg_01EF_06.asm', '3F49', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_06.asm', '3F4C', 'cmp byte ptr [bp + 6], 0'),
    ('seg_01EF_06.asm', '3F50', 'je 0x3f63'),
    ('seg_01EF_06.asm', '3F52', 'mov di, 0x4eda'),
    ('seg_01EF_06.asm', '3F55', 'push ds'),
    ('seg_01EF_06.asm', '3F56', 'push di'),
    ('seg_01EF_06.asm', '3F57', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '3F5A', 'push ds'),
    ('seg_01EF_06.asm', '3F5B', 'push di'),
    ('seg_01EF_06.asm', '3F5C', 'call far 232A:052F'),
    ('seg_01EF_06.asm', '3F61', 'jmp 0x3f72'),
    ('seg_01EF_06.asm', '3F63', 'mov di, 0x6c12'),
    ('seg_01EF_06.asm', '3F66', 'push ds'),
    ('seg_01EF_06.asm', '3F67', 'push di'),
    ('seg_01EF_06.asm', '3F68', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '3F6B', 'push ds'),
    ('seg_01EF_06.asm', '3F6C', 'push di'),
    ('seg_01EF_06.asm', '3F6D', 'call far 232A:052F'),
    ('seg_01EF_06.asm', '3F72', 'push word ptr [bp + 8]'),
    ('seg_01EF_06.asm', '3F75', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_06.asm', '3F78', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F7A', 'mov di, ax'),
    ('seg_01EF_06.asm', '3F7C', 'mov al, byte ptr [di + 0x2b5]'),
    ('seg_01EF_06.asm', '3F80', 'xor ah, ah'),
    ('seg_01EF_06.asm', '3F82', 'push ax'),
    ('seg_01EF_06.asm', '3F83', 'call 0x3dd9'),
    ('seg_01EF_06.asm', '3F86', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_06.asm', '3F8A', 'push es'),
    ('seg_01EF_06.asm', '3F8B', 'push di'),
    ('seg_01EF_06.asm', '3F8C', 'les di, ptr [0xdd58]'),
    ('seg_01EF_06.asm', '3F90', 'push es'),
    ('seg_01EF_06.asm', '3F91', 'push di'),
    ('seg_01EF_06.asm', '3F92', 'push 0xfa0'),
    ('seg_01EF_06.asm', '3F95', 'call far 26C9:0A12'),
    ('seg_01EF_06.asm', '3F9A', 'call far 06E8:0000'),
    ('seg_01EF_06.asm', '3F9F', 'lea di, [bp - 1]'),
    ('seg_01EF_06.asm', '3FA2', 'push ss'),
    ('seg_01EF_06.asm', '3FA3', 'push di'),
    ('seg_01EF_06.asm', '3FA4', 'push 5'),
    ('seg_01EF_06.asm', '3FA6', 'call far 232A:0EC4'),
    ('seg_01EF_06.asm', '3FAB', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_06.asm', '3FB0', 'je 0x3fbf'),
    ('seg_01EF_06.asm', '3FB2', 'cmp byte ptr [bp + 6], 0'),
    ('seg_01EF_06.asm', '3FB6', 'je 0x3f72'),
    ('seg_01EF_06.asm', '3FB8', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_06.asm', '3FBD', 'je 0x3f72'),
    ('seg_01EF_06.asm', '3FBF', 'leave'),
    ('seg_01EF_06.asm', '3FC0', 'retf 4'),
    ('seg_232A_01.asm', '0098', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '009C', 'mov bx, ss'),
    ('seg_232A_01.asm', '009E', 'mov es, bx'),
    ('seg_232A_01.asm', '00A0', 'mov bx, ds'),
    ('seg_232A_01.asm', '00A2', 'cld'),
    ('seg_232A_01.asm', '00A3', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00A6', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00A9', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '00AA', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '00AC', 'jb 0xb0'),
    ('seg_232A_01.asm', '00AE', 'mov al, 0x50'),
    ('seg_232A_01.asm', '00B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '00B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '00B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '00B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '00B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00BB', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '00BE', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_232A_01.asm', '00C2', 'je 0xce'),
    ('seg_232A_01.asm', '00C4', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00C7', 'push ss'),
    ('seg_232A_01.asm', '00C8', 'push di'),
    ('seg_232A_01.asm', '00C9', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '00CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '00D1', 'leave'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
]
PSTRS = [('seg_01EF_06.asm', '3ECA', 'No league results to see')]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def pstr_errors():
    cache, errs = {}, []
    for name, addr, text in PSTRS:
        if name not in cache:
            cache[name] = {m.group(1): ast.literal_eval(m.group(2)) for m in map(T221.PSTR_LINE.match, (CODE / name).read_text().splitlines()) if m}
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: pstr {text!r}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model: the stored screen, the number, the league, the matches

ROWS, COLS = 25, 80
FIRST_ROW, MATCH_COL, MATCHES = 6, 38, 8       # 3DD9: the rows 6, 8 ... 20, `1B55:167D` at the column 0x26
NUMBER_AT, LEAGUE_AT = (3, 10), (5, 21)
HALF = 15                                      # the matchdays of a half: the second repeats the first 15 matchdays later with the sides swapped
CLUBS = 16
PROMPTS = {'any key': 0x4EDA, 'browse': 0x6C12}        # 3EE3: DS:4EDA when its argument is not 0, else DS:6C12
template = T221.template


class Canvas(T221.Canvas):
    pass


WEEKS = 56
LABELS = {T215.pstr(0x8826 + 8 * k) for k in range(1, WEEKS + 1)}


def draw(label, league, matches, prompt):
    """01EF:3DD9 and 3EE3: the screen the routines draw, as 25 lines: `matches` the fixtures of the matchday in the order the lines are drawn (the dicts of T219.draw_match)."""
    cv = Canvas(template(0x7204))
    cv.left(*NUMBER_AT, label)
    cv.left(*LEAGUE_AT, league)
    for k, e in enumerate(matches):
        T219.draw_match(cv, FIRST_ROW + 2 * k, MATCH_COL, e, False)
    cv.left(25, 1, template(PROMPTS[prompt])[24])
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """The distinct committed screens of the league results: (the text, a record file), by text."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'LEAGUE RESULTS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) == ROWS and lines[0].strip() == 'LEAGUE RESULTS':
            seen.setdefault(d['text'], f.relative_to(ROOT).as_posix())
    return sorted(seen.items())


def read(text):
    """The screen read into (label, league, matches, prompt), or the reason it is not one."""
    lines = [l.ljust(COLS) for l in text.split('\n')]
    number = re.fullmatch(r'#\d+', lines[NUMBER_AT[0] - 1][NUMBER_AT[1] - 1:].strip())
    league = re.fullmatch(r'\s*┌─(\S(?:.*?\S)?)─*┐\s*', lines[LEAGUE_AT[0] - 1])
    if not number or not league:
        return 'the number or the league'
    matches = []
    for k in range(MATCHES):
        e = T219.parse_match(lines[FIRST_ROW + 2 * k - 1], MATCH_COL)
        if e is None:
            break
        matches.append(e)
    prompt = next((p for p in PROMPTS if lines[24].rstrip() == template(PROMPTS[p])[24]), None)
    if prompt is None:
        return 'the prompt row'
    return number.group(0), league.group(1), matches, prompt


def explain(text):
    """What disagrees between the screen and what the routines draw from what it shows (empty when nothing)."""
    got = read(text)
    if isinstance(got, str):
        return [got]
    label, league, matches, prompt = got
    if label not in LABELS:
        return [f'label {label}']
    drawn = draw(label, league, matches, prompt)
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, (a, b) in enumerate(zip(drawn, [l.rstrip() for l in text.split('\n')]), 1) if a != b]


def mirror(matchday):
    """The matchday that repeats it with the sides swapped."""
    return matchday + HALF if matchday <= HALF else matchday - HALF


def round_errors(screens):
    """The double round robin over the screens: [(what, where)]."""
    errs, days, pairs = [], {}, {}
    for text, f in screens:
        label, league, matches, prompt = read(text)
        matchday = int(label[1:])
        clubs = [c for e in matches for c in (e['home'], e['away'])]
        if len(matches) != MATCHES or len(set(clubs)) != CLUBS:
            errs.append(('a matchday is not the 16 clubs once', f))
        if [e['home'] for e in matches] != sorted(e['home'] for e in matches):
            errs.append(('the home sides are not in the order of the names', f))
        if days.setdefault((league, matchday), matches) != matches:
            errs.append(('the same matchday shows other results', f))
        for e in matches:
            if pairs.setdefault((league, e['home'], e['away']), matchday) != matchday:
                errs.append(('a pair is played on two matchdays', f))
    for (league, home, away), matchday in pairs.items():
        other = pairs.get((league, away, home))
        if other is not None and other != mirror(matchday):
            errs.append(('the mirror of a pair is not 15 matchdays away', f'{home} v {away}'))
    return errs


def invariants(screens):
    bad, counts = [], collections.Counter()
    for text, f in screens:
        errs = explain(text)
        if errs:
            bad.append((f, errs[0]))
    if bad:
        return {}, bad
    parsed = [(read(text), f) for text, f in screens]
    bad = [(f, what) for what, f in round_errors(screens)]
    days = {}
    for (label, league, matches, prompt), f in parsed:
        counts[f'prompt {prompt}'] += 1
        days.setdefault((league, int(label[1:])), matches)
    pairs = {(e['home'], e['away']): d for (_, d), ms in days.items() for e in ms}
    for ms in days.values():
        for e in ms:
            g = e['goals']
            counts['home wins' if g[0] > g[1] else 'away wins' if g[0] < g[1] else 'draws'] += 1
            counts['goals'] += g[0] + g[1]
    counts['screens'] = len(screens)
    counts['matchdays'] = len(days)
    counts['matches'] = len(pairs)
    counts['mirrored pairs'] = sum((a, h) in pairs for (h, a) in pairs)
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + pstr_errors() + table_errors()
    if errs:
        raise SystemExit('T222 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T222 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T222 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T222 screens ok: {len(screens)} distinct committed screens, every one drawn exactly by the routines; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T222 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T222', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
