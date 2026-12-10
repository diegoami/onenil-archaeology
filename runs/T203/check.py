#!/usr/bin/env python3
"""T203: the computer clubs' team selection before a match: 0AB9:9CAC with 99C4, 9A67, 9B42, 9882, and 1B55:500B, 4B4A, 4E81, 4F05, 4F89 (F200).

    python3 runs/T203/check.py --check       the listing and tables, then (with .cache) the saved season
    python3 runs/T203/check.py --record      write selection-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F200 cites are present.
2. The tables (committed, static/1-0-exe/data): the style string DS:0D9A (3, 7, 10, 4, 8, 11), the divisor DS:1287 (16), the hand tables DS:129E
   (rows 0 and 1) and DS:12BA (0, 1, 0), the weights DS:0DA6 (14 x 14) and the replacement groups DS:0BF6 (14 x 8).
3. The season (private, .cache/saves; rule 14): the saves of weeks 4 and 5, one league week apart. Every computer club that plays in week 5 is selected
   once (the matchday's `9CAC`, then its result): the replay of the selection on the week-4 squad (the order of the squad words, and every player's
   position played `p8[6]`) equals the week-5 squad exactly, for each of the home country's clubs but the human's opponent (whose match is shown: the
   computer's substitutions of the shown match change its squad, F23) and for each of the 96 clubs without a league. Many squads change (the replay is
   not the identity), and each changed reading of a rule below is refused.
Records hold digests and counts (rule 13, 14).
"""
import argparse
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


T202 = _load(202)
T201, T197 = T202.T201, T202.T197
T193, T189 = T202.T193, T202.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'selection-r0001.json'
STYLE = [DS[0xD9B + i] for i in range(DS[0xD9A])]
GROUPS = 14

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_15.asm', '9CC4', 'mov di, 0xd076'),
    ('seg_0AB9_15.asm', '9CC9', 'push 0xe'),
    ('seg_0AB9_15.asm', '9CCB', 'push 0'),
    ('seg_0AB9_15.asm', '9CCD', 'call far 24BC:0222'),
    ('seg_0AB9_15.asm', '9CD5', 'mov al, byte ptr es:[di + 0x32]'),
    ('seg_0AB9_15.asm', '9CDE', 'mov ax, 0xc'),
    ('seg_0AB9_15.asm', '9CE1', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_15.asm', '9CF2', 'call 0x99c4'),
    ('seg_0AB9_15.asm', '9CFE', 'call 0x9b42'),
    ('seg_0AB9_15.asm', '9D04', 'cmp byte ptr es:[di + 0x32], 0xe'),
    ('seg_0AB9_15.asm', '9D0E', 'mov word ptr [bp - 6], 0xd'),
    ('seg_0AB9_15.asm', '9D24', 'mov ax, 0xf'),
    ('seg_0AB9_15.asm', '9D4E', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_15.asm', '9D53', 'je 0x9dba'),
    ('seg_0AB9_15.asm', '9D63', 'call far 1B55:4F89'),
    ('seg_0AB9_15.asm', '9D6A', 'jne 0x9dba'),
    ('seg_0AB9_15.asm', '9D83', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_15.asm', '9D88', 'je 0x9de1'),
    ('seg_0AB9_15.asm', '9D9A', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9DB6', 'cmp ax, dx'),
    ('seg_0AB9_15.asm', '9DB8', 'jbe 0x9de1'),
    ('seg_0AB9_15.asm', '9DDC', 'call far 24BC:0203'),
    ('seg_0AB9_15.asm', '9DEC', 'cmp word ptr [bp - 6], 0xe'),
    ('seg_0AB9_15.asm', '9DF5', 'mov word ptr [bp - 6], 0xc'),
    ('seg_0AB9_15.asm', '9E27', 'call far 1B55:4F89'),
    ('seg_0AB9_15.asm', '9E2E', 'je 0x9e33'),
    ('seg_0AB9_15.asm', '9E30', 'jmp 0x9ebd'),
    ('seg_0AB9_15.asm', '9E4A', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_15.asm', '9E4F', 'jne 0x9e6f'),
    ('seg_0AB9_15.asm', '9E68', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_15.asm', '9E6D', 'jne 0x9ebd'),
    ('seg_0AB9_15.asm', '9E8B', 'jne 0x9ee4'),
    ('seg_0AB9_15.asm', '9E9D', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9EB3', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9EBB', 'jbe 0x9ee4'),
    ('seg_0AB9_15.asm', '9EDF', 'call far 24BC:0203'),
    ('seg_0AB9_15.asm', '9A03', 'call far 1B55:4F89'),
    ('seg_0AB9_15.asm', '9A0A', 'jne 0x9a63'),
    ('seg_0AB9_15.asm', '9A17', 'cmp byte ptr [di - 0x2f8a], 0'),
    ('seg_0AB9_15.asm', '9A1C', 'je 0x9a51'),
    ('seg_0AB9_15.asm', '9A3C', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9A47', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9A4D', 'cmp ax, dx'),
    ('seg_0AB9_15.asm', '9A4F', 'jbe 0x9a63'),
    ('seg_0AB9_15.asm', '9A5F', 'mov byte ptr [di - 0x2f8a], dl'),
    ('seg_0AB9_15.asm', '9AA6', 'mov byte ptr [di - 0x2f8a], 0'),
    ('seg_0AB9_15.asm', '9AD1', 'call far 24BC:0203'),
    ('seg_0AB9_15.asm', '9AF1', 'mov dl, byte ptr es:[di + 6]'),
    ('seg_0AB9_15.asm', '9B0C', 'mov byte ptr es:[di + 6], dl'),
    ('seg_0AB9_15.asm', '9B2B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_15.asm', '9B2F', 'mov byte ptr es:[di + 6], al'),
    ('seg_0AB9_15.asm', '9B3B', 'call 0x99c4'),
    ('seg_0AB9_15.asm', '9B82', 'call 0x9882'),
    ('seg_0AB9_15.asm', '9B8C', 'cmp word ptr ss:[di - 2], 0'),
    ('seg_0AB9_15.asm', '9B9B', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9BB5', 'call far 1B55:4B4A'),
    ('seg_0AB9_15.asm', '9BBB', 'cmp ax, dx'),
    ('seg_0AB9_15.asm', '9BBD', 'ja 0x9c16'),
    ('seg_0AB9_15.asm', '9BDF', 'cmp al, dl'),
    ('seg_0AB9_15.asm', '9BE1', 'je 0x9c22'),
    ('seg_0AB9_15.asm', '9C12', 'cmp al, dl'),
    ('seg_0AB9_15.asm', '9C14', 'jne 0x9c22'),
    ('seg_0AB9_15.asm', '9C1D', 'call 0x9a67'),
    ('seg_0AB9_15.asm', '9C25', 'call far 1B55:4F89'),
    ('seg_0AB9_15.asm', '9C31', 'call far 1B55:4F05'),
    ('seg_0AB9_15.asm', '9C3A', 'cmp word ptr [bp - 2], 1'),
    ('seg_0AB9_15.asm', '9C4C', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_15.asm', '9C51', 'je 0x9c9f'),
    ('seg_0AB9_15.asm', '9C61', 'call 0x9a67'),
    ('seg_0AB9_15.asm', '9C85', 'call far 1B55:500B'),
    ('seg_0AB9_15.asm', '9C9C', 'call 0x9a67'),
    ('seg_0AB9_15.asm', '9C9F', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_15.asm', '98C2', 'call far 26C9:0C6F'),
    ('seg_0AB9_15.asm', '98CC', 'call far 26C9:0BFE'),
    ('seg_0AB9_15.asm', '98D4', 'cmp word ptr [bp - 0xc], 0'),
    ('seg_0AB9_15.asm', '98DD', 'cmp word ptr [bp - 0xc], 3'),
    ('seg_0AB9_15.asm', '9913', 'cmp byte ptr [di - 0x2f8a], 0'),
    ('seg_0AB9_15.asm', '993A', 'call far 1B55:4E81'),
    ('seg_0AB9_15.asm', '993F', 'cmp al, byte ptr [bp - 0xd]'),
    ('seg_0AB9_15.asm', '9942', 'jne 0x995c'),
    ('seg_0AB9_15.asm', '9959', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_15.asm', '9990', 'cmp byte ptr [di - 0x2f8a], 0'),
    ('seg_0AB9_15.asm', '99AC', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_07.asm', '4B74', 'call 0x4f89'),
    ('seg_1B55_07.asm', '4B8A', 'cwde'),
    ('seg_1B55_07.asm', '4B96', 'add ax, 0xffc2'),
    ('seg_1B55_07.asm', '4BA1', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_1B55_07.asm', '4BAD', 'add word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4BCF', 'mov al, byte ptr [di + 0x1286]'),
    ('seg_1B55_07.asm', '4BDB', 'idiv cx'),
    ('seg_1B55_07.asm', '4BDD', 'sub word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4BEC', 'add word ptr [bp - 4], 0x10'),
    ('seg_1B55_07.asm', '4BF4', 'jge 0x4bfd'),
    ('seg_1B55_07.asm', '4BFD', 'cmp word ptr [bp - 4], 0x100'),
    ('seg_1B55_07.asm', '4C0D', 'call 0x4f05'),
    ('seg_1B55_07.asm', '4C18', 'mov cx, 2'),
    ('seg_1B55_07.asm', '4C1B', 'idiv cx'),
    ('seg_1B55_08.asm', '4E91', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_08.asm', '4EA1', 'div cx'),
    ('seg_1B55_08.asm', '4EA6', 'mov al, byte ptr [di + 0x12ba]'),
    ('seg_1B55_08.asm', '4EAC', 'imul di, ax, 0xe'),
    ('seg_1B55_08.asm', '4EB1', 'mov al, byte ptr [di + 0x129e]'),
    ('seg_1B55_08.asm', '4F1F', 'call 0x4e81'),
    ('seg_1B55_08.asm', '4F2D', 'cmp al, 3'),
    ('seg_1B55_08.asm', '4F31', 'cmp al, 7'),
    ('seg_1B55_08.asm', '4F35', 'cmp al, 0xa'),
    ('seg_1B55_08.asm', '4F3D', 'call 0x4e81'),
    ('seg_1B55_08.asm', '4F40', 'or al, al'),
    ('seg_1B55_08.asm', '4F4B', 'cmp al, 4'),
    ('seg_1B55_08.asm', '4F4F', 'cmp al, 8'),
    ('seg_1B55_08.asm', '4F53', 'cmp al, 0xb'),
    ('seg_1B55_08.asm', '4F5A', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_1B55_08.asm', '4F61', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_08.asm', '4F6B', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_08.asm', '4F72', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_1B55_08.asm', '4FA3', 'cmp byte ptr es:[di + 8], 1'),
    ('seg_1B55_08.asm', '4FB3', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FC8', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FDD', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '4FF2', 'call far 24BC:0259'),
    ('seg_1B55_08.asm', '5023', 'call far 26C9:0C6F'),
    ('seg_1B55_08.asm', '502D', 'call far 26C9:0BFE'),
    ('seg_1B55_08.asm', '503B', 'mov ax, 0xc'),
    ('seg_1B55_08.asm', '505D', 'call 0x4f89'),
    ('seg_1B55_08.asm', '5087', 'mov al, byte ptr [di + 0xda6]'),
    ('seg_1B55_08.asm', '50A5', 'call 0x4e81'),
    ('seg_1B55_08.asm', '50AA', 'cmp word ptr [bp - 0xc], 3'),
    ('seg_1B55_08.asm', '50BA', 'shr ax, 1'),
    ('seg_1B55_08.asm', '50C2', 'cmp ax, word ptr [bp - 8]'),
    ('seg_1B55_08.asm', '50C5', 'jbe 0x50d3'),
    ('seg_0AB9_22.asm', 'EC5B', 'call 0x9cac'),
    ('seg_0AB9_22.asm', 'EC68', 'call 0x9cac'),
    ('seg_0AB9_22.asm', 'ED3D', 'call 0x9cac'),
    ('seg_0AB9_21.asm', 'E2A3', 'call 0x9cac'),
    ('seg_0AB9_21.asm', 'E2B2', 'call 0x9ef3'),
]

STYLE_EXPECT = [3, 7, 10, 4, 8, 11]
BF6 = [[1, 0], [2, 5, 1], [1, 2], [2, 1, 3], [2, 1, 4], [7, 1, 3, 4, 7, 8, 6, 5], [4, 7, 8, 5, 6],
       [5, 1, 3, 5, 6, 7], [5, 1, 4, 5, 6, 8], [4, 13, 10, 11, 9], [5, 3, 7, 9, 13, 10], [5, 4, 8, 9, 13, 11],
       [1, 12], [5, 12, 10, 11, 9, 13]]
DA6_ROW0 = [14, 11, 13, 12, 12, 9, 8, 7, 6, 5, 4, 4, 3, 2]
H_ROWS = [[1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1], [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]]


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
    if STYLE != STYLE_EXPECT:
        errs.append('DS:0D9A')
    if DS[0x1287] != 16:
        errs.append('DS:1287')
    if [DS[0x12BA + i] for i in range(3)] != [0, 1, 0]:
        errs.append('DS:12BA')
    for r in range(2):
        if [DS[0x129E + 14 * r + i] for i in range(14)] != H_ROWS[r]:
            errs.append(f'DS:129E row {r}')
    for r in range(14):
        if [DS[0xBF6 + 8 * r + i] for i in range(len(BF6[r]))] != BF6[r]:
            errs.append(f'DS:0BF6 row {r}')
    if [DS[0xDA6 + i] for i in range(14)] != DA6_ROW0:
        errs.append('DS:0DA6 row 0')
    return errs


def trunc_div(a, b):
    """The 16-bit signed `idiv`: the quotient is truncated toward zero."""
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def sbyte(x):
    return x - 256 if x > 127 else x


class Sel:
    """The selection of one club (0AB9:9CAC); `mut` names a changed reading to refuse."""

    def __init__(self, slots, n, p8, p15, mut=()):
        self.s = [None] + list(slots[:20])
        self.n, self.p8, self.p15, self.mut = n, p8, p15, set(mut)
        self.D = [0] * GROUPS

    def unavail(self, pid):          # 1B55:4F89
        if pid == 0:
            return True
        q = self.p15[pid]
        mask = 0x86 if 'mask' in self.mut else 0xA6
        return sbyte(q[8]) < 1 or (q[0xB] & mask) != 0

    def hand(self, pid):             # 1B55:4E81
        return DS[0x129E + 14 * DS[0x12BA + pid % 3] + self.p8[pid][7]]

    def mism(self, pid):             # 1B55:4F05
        a, h = self.p8[pid], self.hand(pid)
        if h != 0 and a[6] in (3, 7, 10):
            return 1
        if h == 0 and a[6] in (4, 8, 11):
            return 1
        if a[6] == 0 and a[7] != 0:
            return 1
        if a[7] == 0 and a[6] != 0:
            return 1
        return 0

    def val(self, pid, mode):        # 1B55:4B4A
        if self.unavail(pid):
            return 0
        a, q = self.p8[pid], self.p15[pid]
        v = sbyte(q[8]) + a[4] - 62
        f = sbyte(q[6])
        if f < 0x20 and 'noform' not in self.mut:
            v += f
        elif mode != 0 and a[7] == 0 and 'gkdiv' not in self.mut:
            v -= trunc_div(v, DS[0x1287])
        elif a[7] == 0 and 'gkplus' not in self.mut:
            v += 0x10
        v = 0 if v < 0 else 0x100 if v > 0x100 else v
        if self.mism(pid) and 'nohalve' not in self.mut:
            v = trunc_div(v, 2)
        return v

    def reg(self, k):                # 0AB9:99C4
        pid = self.s[k]
        if self.unavail(pid):
            return
        g = self.p8[pid][7]
        if self.D[g] != 0:
            mine, best = self.val(pid, 1), self.val(self.s[self.D[g]], 1)
            if not (mine >= best if 'ge' in self.mut else mine > best):
                return
        self.D[g] = k

    def style(self, pos):
        return STYLE.index(pos) + 1 if pos in STYLE else 0

    def find(self, pid):             # 0AB9:9882
        pos = self.p8[pid][6]
        base = 0xBF6 + 8 * pos
        idx = self.style(pos)
        r = 0
        for m in range(1, DS[base] + 1):
            s = self.D[DS[base + m]]
            if s != 0 and (idx == 0 or self.hand(self.s[s]) == (1 if idx > 3 else 0)):
                if 'first' in self.mut and r:
                    continue
                r = s
        return r

    def swap_start(self, i, r):      # 0AB9:9A67
        self.D[self.p8[self.s[r]][7]] = 0
        self.s[i], self.s[r] = self.s[r], self.s[i]
        if 'nopos' not in self.mut:
            self.p8[self.s[i]][6] = self.p8[self.s[r]][6]
            self.p8[self.s[r]][6] = self.p8[self.s[r]][7]
        self.reg(r)

    def fallback(self, pos):         # 1B55:500B
        idx = self.style(pos)
        best = bw = 0
        for k in range(12, self.n + 1):
            pid = self.s[k]
            if self.unavail(pid):
                continue
            w = DS[0xDA6 + 14 * pos + self.p8[pid][7]]
            if idx > 0 and (1 if idx > 3 else 0) != self.hand(pid) and 'nofhalf' not in self.mut:
                w >>= 1
            if w > bw or ('fblast' in self.mut and w == bw and w > 0):
                best, bw = k, w
        return best

    def starters(self):              # 0AB9:9B42
        for i in range(1, 12):
            pid = self.s[i]
            r = self.find(pid)
            a = self.p8[pid]
            swap = False
            if r != 0:
                if self.val(self.s[r], 1) > self.val(pid, 1):
                    swap = True
                elif a[7] != a[6] and self.p8[self.s[r]][7] == a[6] and 'nonat' not in self.mut:
                    swap = True
            if not swap:
                bad = self.unavail(pid) or self.mism(pid) or (i == 1 and a[7] != 0 and 'nogk1' not in self.mut)
                if bad:
                    if r != 0:
                        swap = True
                    else:
                        r = self.fallback(a[6])
                        swap = r != 0
            if swap:
                self.swap_start(i, r)

    def bench(self):                 # 0AB9:9CAC, slots 12 to 14
        for j in (13, 14):
            for k in range(15, self.n + 1):
                pj, pk = self.s[j], self.s[k]
                if self.p8[pj][7] == 0 or self.unavail(pj) or (self.p8[pk][7] != 0 and self.val(pk, 1) > self.val(pj, 1)):
                    self.s[j], self.s[k] = pk, pj
        if 'nob12' in self.mut:
            return
        for k in range(15, self.n + 1):
            pj, pk = self.s[12], self.s[k]
            if self.unavail(pj) or (self.p8[pk][7] == 0 and (self.p8[pj][7] != 0 or self.val(pk, 1) > self.val(pj, 1))):
                self.s[12], self.s[k] = pk, pj

    def run(self):
        self.D = [0] * GROUPS
        for k in range(12, self.n + 1):
            self.reg(k)
        self.starters()
        if self.n >= 15:
            self.bench()
        return self.s[1:self.n + 1]


def snap(img, c):
    r = T193.rec(img, c)
    n = r[0x32]
    sq = [r[2 * k] | r[2 * k + 1] << 8 for k in range(20)]
    p8 = {p: list(T193.p8(img, p)) for p in sq if p}
    p15 = {p: list(T197.p15(img, p)) for p in sq if p}
    p8[0], p15[0] = [0] * 8, [0] * 15
    return sq, n, p8, p15


def positions(img):
    return [img[T189.OFF['DS:D7D6'] + i] for i in range(176)]


def replay(a, b, clubs, mut=()):
    """Select each club on the earlier save's squad; compare the order and every position played with the later save's."""
    cnt = dict(clubs=0, same=0, resquad=0, replay_changes=0, saved_changes=0)
    for c in clubs:
        sqa, n, p8a, p15a = snap(a, c)
        sqb, _, p8b, _ = snap(b, c)
        if sorted(sqa) != sorted(sqb):
            cnt['resquad'] += 1
            continue
        sel = Sel(sqa, n, {k: list(v) for k, v in p8a.items()}, p15a, mut)
        out = sel.run()
        cnt['clubs'] += 1
        want = sqb[:n]
        cnt['same'] += int(out == want and all(sel.p8[p][6] == p8b[p][6] for p in want))
        cnt['replay_changes'] += int(out != sqa[:n] or any(sel.p8[p][6] != p8a[p][6] for p in sqa[:n]))
        cnt['saved_changes'] += int(want != sqa[:n] or any(p8b[p][6] != p8a[p][6] for p in want))
    return cnt


MUTATIONS = {
    'mask': 'the availability mask 0x86 for 0xA6 (4F89)',
    'noform': 'no form term in the value (4B4A)',
    'gkdiv': 'no goalkeeper divisor in the value (4B4A, mode 1)',
    'nohalve': 'no halving of a mismatched player (4B4A)',
    'ge': '>= in the registration of the best reserve (99C4)',
    'first': 'the first matching group, not the last (9882)',
    'nopos': 'the new starter keeps his position played (9A67)',
    'nonat': 'no swap for the natural position (9B42)',
    'nogk1': 'no goalkeeper rule for slot 1 (9B42)',
    'nofhalf': 'no halving of the replacement weight (500B)',
    'fblast': 'the last best replacement, not the first (500B)',
    'nob12': 'no rule for the bench slot 12 (9CAC)',
}


DATA_REFUSED = ['first', 'gkdiv', 'nob12', 'nonat', 'nopos', 'noform']


def survey(a, b, final):
    pos = positions(final)
    opp = cal(final, HUMAN, 5)[1]
    home = [pos[i] for i in range(80) if pos[i] not in (HUMAN, opp)]
    foreign = [pos[i] for i in range(80, 176)]
    out = {}
    for name, clubs in (('home', home), ('foreign', foreign)):
        out[name] = replay(a, b, clubs)
        out[name]['mutations'] = {m: replay(a, b, clubs, (m,))['same'] for m in MUTATIONS}
    return out


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T203 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T203 listing ok: {len(CITED)} cited instructions and the tables')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T203 states skipped: no saves under .cache (rule 14)')
        return
    final = path.read_bytes()
    by = {g[GAME]: g for _, g in T189.games()}
    res = survey(by[4], by[5], final)
    for name, r in res.items():
        print(f"T203 {name}: {r['same']} of {r['clubs']} clubs reproduce ({r['resquad']} excluded for a changed squad); "
              f"{r['saved_changes']} changed between the saves, {r['replay_changes']} by the replay")
        if r['same'] != r['clubs'] or r['replay_changes'] < 20 or r['saved_changes'] < 20:
            raise SystemExit(f'T203 FAILED: the {name} clubs do not reproduce')
    refused = sorted(m for m in MUTATIONS if any(r['mutations'][m] < r['same'] for r in res.values()))
    if refused != sorted(DATA_REFUSED):
        raise SystemExit(f'T203 FAILED: the data refuse {refused}, not {sorted(DATA_REFUSED)}')
    unwitnessed = sorted(set(MUTATIONS) - set(refused))
    print(f'T203 ok: the saved squads refuse {len(refused)} changed readings ({", ".join(refused)});')
    print(f'  not witnessed in the one-week window, read statically and pinned by tests/static/test_computer_selection.py: {", ".join(unwitnessed)}')
    rec = {'task': 'T203', 'counts': res, 'refused': refused, 'unwitnessed': unwitnessed, 'game4': sha(by[4]), 'game5': sha(by[5])}
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != res:
        raise SystemExit('T203 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(rec, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
