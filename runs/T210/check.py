#!/usr/bin/env python3
"""T210: the contract postings of the weekly statement: the signing fee of the contract screen 0AB9:C0A3, the pay-off of a release 0AB9:A0A4 and the bonus of a staff hire 01EF:31EF, all into the pending contracts R+0x3A, behind the affordability test 1B55:3875 (F207).

    python3 runs/T210/check.py --check       the listing and the tables (committed), the committed screens, then (with .cache) the ten saves
    python3 runs/T210/check.py --record      write contract-r0002.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F207 cites are present.
2. The tables (committed, static data dump): the wage words DS:9828 (F203) and the fee-step words DS:0CB2 are pinned by digest.
3. The screens (committed, `runs/*/session-*/step-*.json`): in the 61 distinct CASH FLOW statements the Contracts row is 0 (57) or one of four values; three are 100 times a wage word (the signing fee), the
   fourth (29,928) is no fee: it is 58 times 516, the cost per game of the scout hired in T52 (F125, F129), the staff hire's bonus.
4. The saves (private, .cache/saves; rule 14): in the ten saves the human squad's contract counters (15-byte byte +0xC) fall by one a week and rise to 58 exactly twice (a renewal of the length 1); the wage code of a
   renewed player is his 8-byte byte +4 at that time, the pending contracts of the renewal's week are 100 times that code's wage word (190,000), and the affordability test holds.
Records hold decoded numbers and digests (rule 13, 14).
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


T209 = _load(209)
T208, T207, T206, T205, T204 = T209.T208, T209.T207, T209.T206, T209.T205, T209.T204
T201, T193, T189 = T209.T201, T209.T193, T209.T189
T197 = T206.T197
DS, GAME, HUMAN = T189.DS, T189.GAME, T189.HUMAN
RECORD = HERE / 'contract-r0002.json'
TABLE_SHAS = {
    (0x9828, 512): '42c09d00a85bb2f60c2aa6222849933ce8c8d849138482b25f6cfe8ac57455f5',
    (0xCB2, 32): '55251900c320b2abe9465206df424a83f1c4c2d4d4781cb3c01388f8c03b5a84',
}
WAGE_WORDS = [DS[0x9828 + 2 * c] | DS[0x9828 + 2 * c + 1] << 8 for c in range(256)]
STEP_WORDS = [DS[0xCB2 + 2 * k] | DS[0xCB2 + 2 * k + 1] << 8 for k in range(16)]
FEE_FACTOR = 100            # 1998:0D79: the wage word times the long multiply by 0x64
WEEKS_PER_YEAR = 0x3A       # the term unit: the length index times 58 (C301, BF42)
FEE_MAX = 1_000_000         # BE32-BE43: the fee is clamped to 0 ... 0xF4240
LIMIT_EXTRA = 20_000        # 3875 (388E): the overdraft facility plus 20,000
DEMAND_SHARE = 4            # BF2A: the demand's fee counts a quarter
HIRE_WEEKS = 0x3A           # 01EF:2DC0: a staff hire's bonus is 58 times the new staff's cost per game
SCOUT_COST_PER_GAME = 516   # F129: Z Szulc's cost per game, T52's hire (the 4,236 statement)

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_18.asm', 'C0A3', 'enter 0x118, 0'),
    ('seg_0AB9_18.asm', 'C0A7', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_0AB9_18.asm', 'C0AB', 'jne 0xc0b0'),
    ('seg_0AB9_18.asm', 'C0AD', 'jmp 0xc335'),
    ('seg_0AB9_18.asm', 'C0B0', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C0B3', 'shl ax, 3'),
    ('seg_0AB9_18.asm', 'C0B6', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_18.asm', 'C0BA', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C0BC', 'mov word ptr [bp - 0x18], di'),
    ('seg_0AB9_18.asm', 'C0BF', 'mov word ptr [bp - 0x16], es'),
    ('seg_0AB9_18.asm', 'C0C2', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_18.asm', 'C0C6', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_0AB9_18.asm', 'C0CB', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'C0CD', 'jae 0xc0d0'),
    ('seg_0AB9_18.asm', 'C0CF', 'inc ax'),
    ('seg_0AB9_18.asm', 'C0D0', 'push ax'),
    ('seg_0AB9_18.asm', 'C0D1', 'lea di, [bp - 0x118]'),
    ('seg_0AB9_18.asm', 'C0D5', 'push ss'),
    ('seg_0AB9_18.asm', 'C0D6', 'push di'),
    ('seg_0AB9_18.asm', 'C0D7', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C0DA', 'call far 1B55:44DC'),
    ('seg_0AB9_18.asm', 'C0DF', 'mov di, 0xc094'),
    ('seg_0AB9_18.asm', 'C0E2', 'push cs'),
    ('seg_0AB9_18.asm', 'C0E3', 'push di'),
    ('seg_0AB9_18.asm', 'C0E4', 'call far 26C9:0BD2'),
    ('seg_0AB9_18.asm', 'C0E9', 'call far 232A:0098'),
    ('seg_0AB9_18.asm', 'C0EE', 'or al, al'),
    ('seg_0AB9_18.asm', 'C0F0', 'je 0xc0f5'),
    ('seg_0AB9_18.asm', 'C0F2', 'jmp 0xc335'),
    ('seg_0AB9_18.asm', 'C0F5', 'mov byte ptr [0x9a2a], 0'),
    ('seg_0AB9_18.asm', 'C0FA', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C0FD', 'push cs'),
    ('seg_0AB9_18.asm', 'C0FE', 'call 0x95b3'),
    ('seg_0AB9_18.asm', 'C101', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_18.asm', 'C104', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_18.asm', 'C108', 'cmp al, byte ptr es:[di + 2]'),
    ('seg_0AB9_18.asm', 'C10C', 'jbe 0xc114'),
    ('seg_0AB9_18.asm', 'C10E', 'mov byte ptr [bp - 0xe], 1'),
    ('seg_0AB9_18.asm', 'C112', 'jmp 0xc11e'),
    ('seg_0AB9_18.asm', 'C114', 'push 4'),
    ('seg_0AB9_18.asm', 'C116', 'call far 232A:076D'),
    ('seg_0AB9_18.asm', 'C11B', 'mov byte ptr [bp - 0xe], al'),
    ('seg_0AB9_18.asm', 'C11E', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_0AB9_18.asm', 'C122', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'C126', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C128', 'cmp byte ptr es:[di + 0xc], 0xa'),
    ('seg_0AB9_18.asm', 'C12D', 'jbe 0xc15a'),
    ('seg_0AB9_18.asm', 'C12F', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_0AB9_18.asm', 'C133', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'C137', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C139', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_18.asm', 'C13D', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C13F', 'xor dx, dx'),
    ('seg_0AB9_18.asm', 'C141', 'push dx'),
    ('seg_0AB9_18.asm', 'C142', 'push ax'),
    ('seg_0AB9_18.asm', 'C143', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_18.asm', 'C146', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'C14A', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C14C', 'xor dx, dx'),
    ('seg_0AB9_18.asm', 'C14E', 'push dx'),
    ('seg_0AB9_18.asm', 'C14F', 'push ax'),
    ('seg_0AB9_18.asm', 'C150', 'call far 24BC:04C0'),
    ('seg_0AB9_18.asm', 'C155', 'mov byte ptr [bp - 0xf], al'),
    ('seg_0AB9_18.asm', 'C158', 'jmp 0xc164'),
    ('seg_0AB9_18.asm', 'C15A', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_18.asm', 'C15D', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'C161', 'mov byte ptr [bp - 0xf], al'),
    ('seg_0AB9_18.asm', 'C164', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_0AB9_18.asm', 'C168', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'C16C', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C16E', 'cmp byte ptr es:[di + 0xc], 0xa'),
    ('seg_0AB9_18.asm', 'C173', 'jbe 0xc196'),
    ('seg_0AB9_18.asm', 'C175', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C178', 'call far 1B55:49D7'),
    ('seg_0AB9_18.asm', 'C17D', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C17F', 'xor dx, dx'),
    ('seg_0AB9_18.asm', 'C181', 'push dx'),
    ('seg_0AB9_18.asm', 'C182', 'push ax'),
    ('seg_0AB9_18.asm', 'C183', 'mov al, byte ptr [bp - 0xf]'),
    ('seg_0AB9_18.asm', 'C186', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C188', 'xor dx, dx'),
    ('seg_0AB9_18.asm', 'C18A', 'push dx'),
    ('seg_0AB9_18.asm', 'C18B', 'push ax'),
    ('seg_0AB9_18.asm', 'C18C', 'call far 24BC:04C0'),
    ('seg_0AB9_18.asm', 'C191', 'mov word ptr [bp - 0x14], ax'),
    ('seg_0AB9_18.asm', 'C194', 'jmp 0xc1a3'),
    ('seg_0AB9_18.asm', 'C196', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C199', 'call far 1B55:49D7'),
    ('seg_0AB9_18.asm', 'C19E', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C1A0', 'mov word ptr [bp - 0x14], ax'),
    ('seg_0AB9_18.asm', 'C1A3', 'push 1'),
    ('seg_0AB9_18.asm', 'C1A5', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_0AB9_18.asm', 'C1A9', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'C1AD', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C1AF', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_18.asm', 'C1B3', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C1B5', 'push ax'),
    ('seg_0AB9_18.asm', 'C1B6', 'call far 24BC:0259'),
    ('seg_0AB9_18.asm', 'C1BB', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_18.asm', 'C1BE', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_0AB9_18.asm', 'C1C2', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'C1C6', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C1C8', 'cmp byte ptr es:[di + 0xc], 0x3a'),
    ('seg_0AB9_18.asm', 'C1CD', 'jb 0xc1f9'),
    ('seg_0AB9_18.asm', 'C1CF', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'C1D3', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'C1D7', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C1D9', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'C1DB', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_18.asm', 'C1DF', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_18.asm', 'C1E2', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_18.asm', 'C1E5', 'jne 0xc1f9'),
    ('seg_0AB9_18.asm', 'C1E7', 'xor ax, ax'),
    ('seg_0AB9_18.asm', 'C1E9', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_18.asm', 'C1EC', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_18.asm', 'C1EF', 'xor ax, ax'),
    ('seg_0AB9_18.asm', 'C1F1', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0AB9_18.asm', 'C1F4', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_18.asm', 'C1F7', 'jmp 0xc21c'),
    ('seg_0AB9_18.asm', 'C1F9', 'les di, ptr [bp - 0x18]'),
    ('seg_0AB9_18.asm', 'C1FC', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'C200', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C202', 'push ax'),
    ('seg_0AB9_18.asm', 'C203', 'call far 1998:0D79'),
    ('seg_0AB9_18.asm', 'C208', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_18.asm', 'C20B', 'mov word ptr [bp - 6], dx'),
    ('seg_0AB9_18.asm', 'C20E', 'push word ptr [bp - 0x14]'),
    ('seg_0AB9_18.asm', 'C211', 'call far 1998:0D79'),
    ('seg_0AB9_18.asm', 'C216', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0AB9_18.asm', 'C219', 'mov word ptr [bp - 0xa], dx'),
    ('seg_0AB9_18.asm', 'C21C', 'mov byte ptr [bp - 0x10], 0'),
    ('seg_0AB9_18.asm', 'C220', 'push 3'),
    ('seg_0AB9_18.asm', 'C222', 'call far 232A:076D'),
    ('seg_0AB9_18.asm', 'C227', 'inc ax'),
    ('seg_0AB9_18.asm', 'C228', 'inc ax'),
    ('seg_0AB9_18.asm', 'C229', 'mov byte ptr [bp - 0x11], al'),
    ('seg_0AB9_18.asm', 'C22C', 'inc byte ptr [bp - 0x10]'),
    ('seg_0AB9_18.asm', 'C22F', 'mov byte ptr [bp - 0xd], 1'),
    ('seg_0AB9_18.asm', 'C233', 'push bp'),
    ('seg_0AB9_18.asm', 'C234', 'call 0xbbe2'),
    ('seg_0AB9_18.asm', 'C237', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_18.asm', 'C23B', 'push es'),
    ('seg_0AB9_18.asm', 'C23C', 'push di'),
    ('seg_0AB9_18.asm', 'C23D', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_18.asm', 'C241', 'push es'),
    ('seg_0AB9_18.asm', 'C242', 'push di'),
    ('seg_0AB9_18.asm', 'C243', 'push 0xfa0'),
    ('seg_0AB9_18.asm', 'C246', 'call far 26C9:0A12'),
    ('seg_0AB9_18.asm', 'C24B', 'call far 232A:099B'),
    ('seg_0AB9_18.asm', 'C250', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_18.asm', 'C253', 'cmp al, 0xd'),
    ('seg_0AB9_18.asm', 'C255', 'jne 0xc26d'),
    ('seg_0AB9_18.asm', 'C257', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_18.asm', 'C25C', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'C25E', 'jne 0xc261'),
    ('seg_0AB9_18.asm', 'C260', 'inc ax'),
    ('seg_0AB9_18.asm', 'C261', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_18.asm', 'C264', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C267', 'push cs'),
    ('seg_0AB9_18.asm', 'C268', 'call 0x95b3'),
    ('seg_0AB9_18.asm', 'C26B', 'jmp 0xc2b0'),
    ('seg_0AB9_18.asm', 'C26D', 'cmp al, 2'),
    ('seg_0AB9_18.asm', 'C26F', 'jne 0xc28a'),
    ('seg_0AB9_18.asm', 'C271', 'cmp byte ptr [bp - 0xd], 5'),
    ('seg_0AB9_18.asm', 'C275', 'je 0xc288'),
    ('seg_0AB9_18.asm', 'C277', 'mov byte ptr [0xde88], 6'),
    ('seg_0AB9_18.asm', 'C27C', 'lea di, [bp - 0xd]'),
    ('seg_0AB9_18.asm', 'C27F', 'push ss'),
    ('seg_0AB9_18.asm', 'C280', 'push di'),
    ('seg_0AB9_18.asm', 'C281', 'push 5'),
    ('seg_0AB9_18.asm', 'C283', 'call far 232A:0E60'),
    ('seg_0AB9_18.asm', 'C288', 'jmp 0xc2b0'),
    ('seg_0AB9_18.asm', 'C28A', 'cmp al, 1'),
    ('seg_0AB9_18.asm', 'C28C', 'jne 0xc2ac'),
    ('seg_0AB9_18.asm', 'C28E', 'cmp byte ptr [bp - 0xd], 1'),
    ('seg_0AB9_18.asm', 'C292', 'jne 0xc299'),
    ('seg_0AB9_18.asm', 'C294', 'jmp 0xc335'),
    ('seg_0AB9_18.asm', 'C299', 'mov byte ptr [0xde88], 5'),
    ('seg_0AB9_18.asm', 'C29E', 'lea di, [bp - 0xd]'),
    ('seg_0AB9_18.asm', 'C2A1', 'push ss'),
    ('seg_0AB9_18.asm', 'C2A2', 'push di'),
    ('seg_0AB9_18.asm', 'C2A3', 'push 5'),
    ('seg_0AB9_18.asm', 'C2A5', 'call far 232A:0E60'),
    ('seg_0AB9_18.asm', 'C2AA', 'jmp 0xc2b0'),
    ('seg_0AB9_18.asm', 'C2AC', 'push bp'),
    ('seg_0AB9_18.asm', 'C2AD', 'call 0xbd5b'),
    ('seg_0AB9_18.asm', 'C2B0', 'cmp byte ptr [bp - 0xd], 5'),
    ('seg_0AB9_18.asm', 'C2B4', 'je 0xc2b9'),
    ('seg_0AB9_18.asm', 'C2B6', 'jmp 0xc233'),
    ('seg_0AB9_18.asm', 'C2B9', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_18.asm', 'C2BE', 'je 0xc2c3'),
    ('seg_0AB9_18.asm', 'C2C0', 'jmp 0xc233'),
    ('seg_0AB9_18.asm', 'C2C3', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C2C6', 'push bp'),
    ('seg_0AB9_18.asm', 'C2C7', 'call 0xbea4'),
    ('seg_0AB9_18.asm', 'C2CA', 'or al, al'),
    ('seg_0AB9_18.asm', 'C2CC', 'jne 0xc2d9'),
    ('seg_0AB9_18.asm', 'C2CE', 'mov al, byte ptr [bp - 0x10]'),
    ('seg_0AB9_18.asm', 'C2D1', 'cmp al, byte ptr [bp - 0x11]'),
    ('seg_0AB9_18.asm', 'C2D4', 'je 0xc2d9'),
    ('seg_0AB9_18.asm', 'C2D6', 'jmp 0xc22c'),
    ('seg_0AB9_18.asm', 'C2D9', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_18.asm', 'C2DC', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_18.asm', 'C2DF', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_18.asm', 'C2E3', 'jne 0xc2f0'),
    ('seg_0AB9_18.asm', 'C2E5', 'mov di, 0x1660'),
    ('seg_0AB9_18.asm', 'C2E8', 'push ds'),
    ('seg_0AB9_18.asm', 'C2E9', 'push di'),
    ('seg_0AB9_18.asm', 'C2EA', 'push bp'),
    ('seg_0AB9_18.asm', 'C2EB', 'call 0xc056'),
    ('seg_0AB9_18.asm', 'C2EE', 'jmp 0xc335'),
    ('seg_0AB9_18.asm', 'C2F0', 'mov di, 0x16c0'),
    ('seg_0AB9_18.asm', 'C2F3', 'push ds'),
    ('seg_0AB9_18.asm', 'C2F4', 'push di'),
    ('seg_0AB9_18.asm', 'C2F5', 'push bp'),
    ('seg_0AB9_18.asm', 'C2F6', 'call 0xc056'),
    ('seg_0AB9_18.asm', 'C2F9', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_18.asm', 'C2FC', 'mov al, byte ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'C2FF', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C301', 'imul ax, ax, 0x3a'),
    ('seg_0AB9_18.asm', 'C304', 'push ax'),
    ('seg_0AB9_18.asm', 'C305', 'mov al, byte ptr [bp - 0xf]'),
    ('seg_0AB9_18.asm', 'C308', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C30A', 'push ax'),
    ('seg_0AB9_18.asm', 'C30B', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_18.asm', 'C30E', 'push ax'),
    ('seg_0AB9_18.asm', 'C30F', 'call far 1B55:6507'),
    ('seg_0AB9_18.asm', 'C314', 'mov cx, word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'C317', 'mov bx, word ptr [bp - 6]'),
    ('seg_0AB9_18.asm', 'C31A', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'C31E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'C322', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'C324', 'imul ax, ax, 0x5e'),
    ('seg_0AB9_18.asm', 'C327', 'les di, ptr [0xdcc4]'),
    ('seg_0AB9_18.asm', 'C32B', 'add di, ax'),
    ('seg_0AB9_18.asm', 'C32D', 'add word ptr es:[di - 0x24], cx'),
    ('seg_0AB9_18.asm', 'C331', 'adc word ptr es:[di - 0x22], bx'),
    ('seg_0AB9_18.asm', 'C335', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_18.asm', 'C338', 'leave'),
    ('seg_0AB9_18.asm', 'C339', 'retf 6'),
    ('seg_0AB9_18.asm', 'BD5B', 'push bp'),
    ('seg_0AB9_18.asm', 'BD5C', 'mov bp, sp'),
    ('seg_0AB9_18.asm', 'BD5E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BD61', 'mov al, byte ptr ss:[di - 0xd]'),
    ('seg_0AB9_18.asm', 'BD65', 'cmp al, 1'),
    ('seg_0AB9_18.asm', 'BD67', 'jne 0xbd96'),
    ('seg_0AB9_18.asm', 'BD69', 'cmp byte ptr [0xde88], 7'),
    ('seg_0AB9_18.asm', 'BD6E', 'jne 0xbd77'),
    ('seg_0AB9_18.asm', 'BD70', 'mov byte ptr [0xde88], 5'),
    ('seg_0AB9_18.asm', 'BD75', 'jmp 0xbd83'),
    ('seg_0AB9_18.asm', 'BD77', 'cmp byte ptr [0xde88], 8'),
    ('seg_0AB9_18.asm', 'BD7C', 'jne 0xbd83'),
    ('seg_0AB9_18.asm', 'BD7E', 'mov byte ptr [0xde88], 6'),
    ('seg_0AB9_18.asm', 'BD83', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BD86', 'add di, 0xfff2'),
    ('seg_0AB9_18.asm', 'BD8A', 'push ss'),
    ('seg_0AB9_18.asm', 'BD8B', 'push di'),
    ('seg_0AB9_18.asm', 'BD8C', 'push 4'),
    ('seg_0AB9_18.asm', 'BD8E', 'call far 232A:0EC4'),
    ('seg_0AB9_18.asm', 'BD93', 'jmp 0xbe49'),
    ('seg_0AB9_18.asm', 'BD96', 'cmp al, 2'),
    ('seg_0AB9_18.asm', 'BD98', 'jne 0xbdc8'),
    ('seg_0AB9_18.asm', 'BD9A', 'cmp byte ptr [0xde88], 5'),
    ('seg_0AB9_18.asm', 'BD9F', 'jne 0xbda8'),
    ('seg_0AB9_18.asm', 'BDA1', 'mov byte ptr [0xde88], 6'),
    ('seg_0AB9_18.asm', 'BDA6', 'jmp 0xbdb4'),
    ('seg_0AB9_18.asm', 'BDA8', 'cmp byte ptr [0xde88], 6'),
    ('seg_0AB9_18.asm', 'BDAD', 'jne 0xbdb4'),
    ('seg_0AB9_18.asm', 'BDAF', 'mov byte ptr [0xde88], 5'),
    ('seg_0AB9_18.asm', 'BDB4', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BDB7', 'add di, 0xfff1'),
    ('seg_0AB9_18.asm', 'BDBB', 'push ss'),
    ('seg_0AB9_18.asm', 'BDBC', 'push di'),
    ('seg_0AB9_18.asm', 'BDBD', 'push 0xff'),
    ('seg_0AB9_18.asm', 'BDC0', 'call far 232A:0EC4'),
    ('seg_0AB9_18.asm', 'BDC5', 'jmp 0xbe49'),
    ('seg_0AB9_18.asm', 'BDC8', 'cmp al, 3'),
    ('seg_0AB9_18.asm', 'BDCA', 'jne 0xbddf'),
    ('seg_0AB9_18.asm', 'BDCC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BDCF', 'cmp byte ptr ss:[di - 2], 0'),
    ('seg_0AB9_18.asm', 'BDD4', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BDD6', 'jne 0xbdd9'),
    ('seg_0AB9_18.asm', 'BDD8', 'inc ax'),
    ('seg_0AB9_18.asm', 'BDD9', 'mov byte ptr ss:[di - 2], al'),
    ('seg_0AB9_18.asm', 'BDDD', 'jmp 0xbe49'),
    ('seg_0AB9_18.asm', 'BDDF', 'cmp al, 4'),
    ('seg_0AB9_18.asm', 'BDE1', 'jne 0xbe49'),
    ('seg_0AB9_18.asm', 'BDE3', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_18.asm', 'BDE6', 'cmp al, 5'),
    ('seg_0AB9_18.asm', 'BDE8', 'jb 0xbe49'),
    ('seg_0AB9_18.asm', 'BDEA', 'cmp al, 0xc'),
    ('seg_0AB9_18.asm', 'BDEC', 'ja 0xbe49'),
    ('seg_0AB9_18.asm', 'BDEE', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_18.asm', 'BDF1', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BDF3', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BDF5', 'shl di, 1'),
    ('seg_0AB9_18.asm', 'BDF7', 'mov ax, word ptr [di + 0xcb2]'),
    ('seg_0AB9_18.asm', 'BDFB', 'cdq'),
    ('seg_0AB9_18.asm', 'BDFC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BDFF', 'add word ptr ss:[di - 8], ax'),
    ('seg_0AB9_18.asm', 'BE03', 'adc word ptr ss:[di - 6], dx'),
    ('seg_0AB9_18.asm', 'BE07', 'cmp word ptr ss:[di - 6], 0'),
    ('seg_0AB9_18.asm', 'BE0C', 'jl 0xbe17'),
    ('seg_0AB9_18.asm', 'BE0E', 'jg 0xbe26'),
    ('seg_0AB9_18.asm', 'BE10', 'cmp word ptr ss:[di - 8], 0'),
    ('seg_0AB9_18.asm', 'BE15', 'jae 0xbe26'),
    ('seg_0AB9_18.asm', 'BE17', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BE1A', 'xor ax, ax'),
    ('seg_0AB9_18.asm', 'BE1C', 'mov word ptr ss:[di - 8], ax'),
    ('seg_0AB9_18.asm', 'BE20', 'mov word ptr ss:[di - 6], ax'),
    ('seg_0AB9_18.asm', 'BE24', 'jmp 0xbe49'),
    ('seg_0AB9_18.asm', 'BE26', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BE29', 'cmp word ptr ss:[di - 6], 0xf'),
    ('seg_0AB9_18.asm', 'BE2E', 'jg 0xbe3a'),
    ('seg_0AB9_18.asm', 'BE30', 'jl 0xbe49'),
    ('seg_0AB9_18.asm', 'BE32', 'cmp word ptr ss:[di - 8], 0x4240'),
    ('seg_0AB9_18.asm', 'BE38', 'jbe 0xbe49'),
    ('seg_0AB9_18.asm', 'BE3A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BE3D', 'mov word ptr ss:[di - 8], 0x4240'),
    ('seg_0AB9_18.asm', 'BE43', 'mov word ptr ss:[di - 6], 0xf'),
    ('seg_0AB9_18.asm', 'BE49', 'leave'),
    ('seg_0AB9_18.asm', 'BE4A', 'ret 2'),
    ('seg_0AB9_18.asm', 'BEA4', 'enter 0xa, 0'),
    ('seg_0AB9_18.asm', 'BEA8', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_0AB9_18.asm', 'BEAC', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_18.asm', 'BEB0', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BEB2', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BEB5', 'shl ax, 3'),
    ('seg_0AB9_18.asm', 'BEB8', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_18.asm', 'BEBC', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BEBE', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_18.asm', 'BEC1', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_18.asm', 'BEC4', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'BEC8', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'BECC', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BECE', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BED0', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_18.asm', 'BED4', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_18.asm', 'BED7', 'cmp al, byte ptr es:[di]'),
    ('seg_0AB9_18.asm', 'BEDA', 'jne 0xbefd'),
    ('seg_0AB9_18.asm', 'BEDC', 'push word ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BEDF', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'BEE3', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'BEE7', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BEE9', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BEEB', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_18.asm', 'BEEF', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BEF1', 'push ax'),
    ('seg_0AB9_18.asm', 'BEF2', 'call 0xbaf6'),
    ('seg_0AB9_18.asm', 'BEF5', 'or al, al'),
    ('seg_0AB9_18.asm', 'BEF7', 'je 0xbefd'),
    ('seg_0AB9_18.asm', 'BEF9', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BEFB', 'jmp 0xbeff'),
    ('seg_0AB9_18.asm', 'BEFD', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'BEFF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BF02', 'mov byte ptr ss:[di - 3], al'),
    ('seg_0AB9_18.asm', 'BF06', 'cmp byte ptr ss:[di - 3], 0'),
    ('seg_0AB9_18.asm', 'BF0B', 'jne 0xbf15'),
    ('seg_0AB9_18.asm', 'BF0D', 'mov al, byte ptr ss:[di - 0x11]'),
    ('seg_0AB9_18.asm', 'BF11', 'mov byte ptr ss:[di - 0x10], al'),
    ('seg_0AB9_18.asm', 'BF15', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BF18', 'cmp byte ptr ss:[di - 3], 0'),
    ('seg_0AB9_18.asm', 'BF1D', 'jne 0xbf22'),
    ('seg_0AB9_18.asm', 'BF1F', 'jmp 0xc034'),
    ('seg_0AB9_18.asm', 'BF22', 'mov ax, word ptr ss:[di - 0xc]'),
    ('seg_0AB9_18.asm', 'BF26', 'mov dx, word ptr ss:[di - 0xa]'),
    ('seg_0AB9_18.asm', 'BF2A', 'mov cx, 4'),
    ('seg_0AB9_18.asm', 'BF2D', 'xor bx, bx'),
    ('seg_0AB9_18.asm', 'BF2F', 'call far 26C9:0A67'),
    ('seg_0AB9_18.asm', 'BF34', 'push dx'),
    ('seg_0AB9_18.asm', 'BF35', 'push ax'),
    ('seg_0AB9_18.asm', 'BF36', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BF39', 'push word ptr ss:[di - 0x14]'),
    ('seg_0AB9_18.asm', 'BF3D', 'call far 1B55:483C'),
    ('seg_0AB9_18.asm', 'BF42', 'mov cx, 0x3a'),
    ('seg_0AB9_18.asm', 'BF45', 'xor bx, bx'),
    ('seg_0AB9_18.asm', 'BF47', 'call far 26C9:0A2A'),
    ('seg_0AB9_18.asm', 'BF4C', 'pop cx'),
    ('seg_0AB9_18.asm', 'BF4D', 'pop bx'),
    ('seg_0AB9_18.asm', 'BF4E', 'add ax, cx'),
    ('seg_0AB9_18.asm', 'BF50', 'adc dx, bx'),
    ('seg_0AB9_18.asm', 'BF52', 'push dx'),
    ('seg_0AB9_18.asm', 'BF53', 'push ax'),
    ('seg_0AB9_18.asm', 'BF54', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BF57', 'mov al, byte ptr ss:[di - 0xe]'),
    ('seg_0AB9_18.asm', 'BF5B', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BF5D', 'xor dx, dx'),
    ('seg_0AB9_18.asm', 'BF5F', 'mov cx, ax'),
    ('seg_0AB9_18.asm', 'BF61', 'mov bx, dx'),
    ('seg_0AB9_18.asm', 'BF63', 'mov ax, word ptr ss:[di - 8]'),
    ('seg_0AB9_18.asm', 'BF67', 'mov dx, word ptr ss:[di - 6]'),
    ('seg_0AB9_18.asm', 'BF6B', 'call far 26C9:0A67'),
    ('seg_0AB9_18.asm', 'BF70', 'push dx'),
    ('seg_0AB9_18.asm', 'BF71', 'push ax'),
    ('seg_0AB9_18.asm', 'BF72', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BF75', 'mov al, byte ptr ss:[di - 0xf]'),
    ('seg_0AB9_18.asm', 'BF79', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BF7B', 'push ax'),
    ('seg_0AB9_18.asm', 'BF7C', 'call far 1B55:483C'),
    ('seg_0AB9_18.asm', 'BF81', 'mov cx, 0x3a'),
    ('seg_0AB9_18.asm', 'BF84', 'xor bx, bx'),
    ('seg_0AB9_18.asm', 'BF86', 'call far 26C9:0A2A'),
    ('seg_0AB9_18.asm', 'BF8B', 'pop cx'),
    ('seg_0AB9_18.asm', 'BF8C', 'pop bx'),
    ('seg_0AB9_18.asm', 'BF8D', 'add ax, cx'),
    ('seg_0AB9_18.asm', 'BF8F', 'adc dx, bx'),
    ('seg_0AB9_18.asm', 'BF91', 'pop cx'),
    ('seg_0AB9_18.asm', 'BF92', 'pop bx'),
    ('seg_0AB9_18.asm', 'BF93', 'cmp dx, bx'),
    ('seg_0AB9_18.asm', 'BF95', 'jl 0xbfa1'),
    ('seg_0AB9_18.asm', 'BF97', 'jg 0xbf9d'),
    ('seg_0AB9_18.asm', 'BF99', 'cmp ax, cx'),
    ('seg_0AB9_18.asm', 'BF9B', 'jb 0xbfa1'),
    ('seg_0AB9_18.asm', 'BF9D', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BF9F', 'jmp 0xbfa3'),
    ('seg_0AB9_18.asm', 'BFA1', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'BFA3', 'push ax'),
    ('seg_0AB9_18.asm', 'BFA4', 'mov di, 0xbe4d'),
    ('seg_0AB9_18.asm', 'BFA7', 'push cs'),
    ('seg_0AB9_18.asm', 'BFA8', 'push di'),
    ('seg_0AB9_18.asm', 'BFA9', 'call far 232A:0098'),
    ('seg_0AB9_18.asm', 'BFAE', 'or al, al'),
    ('seg_0AB9_18.asm', 'BFB0', 'jne 0xc027'),
    ('seg_0AB9_18.asm', 'BFB2', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_18.asm', 'BFB5', 'cmp byte ptr es:[di + 4], 0xb4'),
    ('seg_0AB9_18.asm', 'BFBA', 'jbe 0xbfd0'),
    ('seg_0AB9_18.asm', 'BFBC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BFBF', 'cmp byte ptr ss:[di - 2], 0'),
    ('seg_0AB9_18.asm', 'BFC4', 'jne 0xbfd0'),
    ('seg_0AB9_18.asm', 'BFC6', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_18.asm', 'BFC9', 'cmp byte ptr es:[di + 5], 8'),
    ('seg_0AB9_18.asm', 'BFCE', 'jne 0xbfd4'),
    ('seg_0AB9_18.asm', 'BFD0', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BFD2', 'jmp 0xbfd6'),
    ('seg_0AB9_18.asm', 'BFD4', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'BFD6', 'push ax'),
    ('seg_0AB9_18.asm', 'BFD7', 'mov di, 0xbe70'),
    ('seg_0AB9_18.asm', 'BFDA', 'push cs'),
    ('seg_0AB9_18.asm', 'BFDB', 'push di'),
    ('seg_0AB9_18.asm', 'BFDC', 'call far 232A:0098'),
    ('seg_0AB9_18.asm', 'BFE1', 'or al, al'),
    ('seg_0AB9_18.asm', 'BFE3', 'jne 0xc027'),
    ('seg_0AB9_18.asm', 'BFE5', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'BFE9', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_18.asm', 'BFED', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BFEF', 'push ax'),
    ('seg_0AB9_18.asm', 'BFF0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BFF3', 'mov al, byte ptr ss:[di - 0xf]'),
    ('seg_0AB9_18.asm', 'BFF7', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BFF9', 'push ax'),
    ('seg_0AB9_18.asm', 'BFFA', 'call far 1B55:483C'),
    ('seg_0AB9_18.asm', 'BFFF', 'mov cx, 0x3a'),
    ('seg_0AB9_18.asm', 'C002', 'xor bx, bx'),
    ('seg_0AB9_18.asm', 'C004', 'call far 26C9:0A2A'),
    ('seg_0AB9_18.asm', 'C009', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'C00C', 'add ax, word ptr ss:[di - 8]'),
    ('seg_0AB9_18.asm', 'C010', 'adc dx, word ptr ss:[di - 6]'),
    ('seg_0AB9_18.asm', 'C014', 'add ax, word ptr ss:[di + 6]'),
    ('seg_0AB9_18.asm', 'C018', 'adc dx, word ptr ss:[di + 8]'),
    ('seg_0AB9_18.asm', 'C01C', 'push dx'),
    ('seg_0AB9_18.asm', 'C01D', 'push ax'),
    ('seg_0AB9_18.asm', 'C01E', 'call far 1B55:3875'),
    ('seg_0AB9_18.asm', 'C023', 'or al, al'),
    ('seg_0AB9_18.asm', 'C025', 'je 0xc02b'),
    ('seg_0AB9_18.asm', 'C027', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'C029', 'jmp 0xc02d'),
    ('seg_0AB9_18.asm', 'C02B', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'C02D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'C030', 'mov byte ptr ss:[di - 3], al'),
    ('seg_0AB9_18.asm', 'C034', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'C037', 'mov al, byte ptr ss:[di - 3]'),
    ('seg_0AB9_18.asm', 'C03B', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_18.asm', 'C03E', 'cmp byte ptr ss:[di - 3], 0'),
    ('seg_0AB9_18.asm', 'C043', 'je 0xc04f'),
    ('seg_0AB9_18.asm', 'C045', 'mov di, 0xbe92'),
    ('seg_0AB9_18.asm', 'C048', 'push cs'),
    ('seg_0AB9_18.asm', 'C049', 'push di'),
    ('seg_0AB9_18.asm', 'C04A', 'call far 24BC:0702'),
    ('seg_0AB9_18.asm', 'C04F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_18.asm', 'C052', 'leave'),
    ('seg_0AB9_18.asm', 'C053', 'ret 4'),
    ('seg_0AB9_16.asm', 'A116', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_16.asm', 'A119', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_0AB9_16.asm', 'A11E', 'ja 0xa123'),
    ('seg_0AB9_16.asm', 'A120', 'jmp 0xa1df'),
    ('seg_0AB9_16.asm', 'A123', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_16.asm', 'A127', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A129', 'push ax'),
    ('seg_0AB9_16.asm', 'A12A', 'call far 1B55:483C'),
    ('seg_0AB9_16.asm', 'A12F', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_16.asm', 'A132', 'mov word ptr [bp - 2], dx'),
    ('seg_0AB9_16.asm', 'A135', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_16.asm', 'A138', 'mov al, byte ptr es:[di + 0xc]'),
    ('seg_0AB9_16.asm', 'A13C', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A13E', 'xor dx, dx'),
    ('seg_0AB9_16.asm', 'A140', 'mov cx, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A143', 'mov bx, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A146', 'call far 26C9:0A2A'),
    ('seg_0AB9_16.asm', 'A14B', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_16.asm', 'A14E', 'mov word ptr [bp - 2], dx'),
    ('seg_0AB9_16.asm', 'A151', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A154', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A156', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A159', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A15B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A15F', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A162', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A166', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A168', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_16.asm', 'A16B', 'cmp al, byte ptr [0xdcba]'),
    ('seg_0AB9_16.asm', 'A16F', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A171', 'je 0xa174'),
    ('seg_0AB9_16.asm', 'A173', 'inc ax'),
    ('seg_0AB9_16.asm', 'A174', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A176', 'inc ax'),
    ('seg_0AB9_16.asm', 'A177', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_16.asm', 'A17A', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_16.asm', 'A17E', 'push ss'),
    ('seg_0AB9_16.asm', 'A17F', 'push di'),
    ('seg_0AB9_16.asm', 'A180', 'mov di, 0xa08d'),
    ('seg_0AB9_16.asm', 'A183', 'push cs'),
    ('seg_0AB9_16.asm', 'A184', 'push di'),
    ('seg_0AB9_16.asm', 'A185', 'call far 26C9:0B53'),
    ('seg_0AB9_16.asm', 'A18A', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_16.asm', 'A18E', 'push ss'),
    ('seg_0AB9_16.asm', 'A18F', 'push di'),
    ('seg_0AB9_16.asm', 'A190', 'push word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A193', 'push word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A196', 'call far 232A:07C9'),
    ('seg_0AB9_16.asm', 'A19B', 'call far 26C9:0BD2'),
    ('seg_0AB9_16.asm', 'A1A0', 'mov di, 0xa09f'),
    ('seg_0AB9_16.asm', 'A1A3', 'push cs'),
    ('seg_0AB9_16.asm', 'A1A4', 'push di'),
    ('seg_0AB9_16.asm', 'A1A5', 'call far 26C9:0BD2'),
    ('seg_0AB9_16.asm', 'A1AA', 'call far 232A:06E5'),
    ('seg_0AB9_16.asm', 'A1AF', 'or al, al'),
    ('seg_0AB9_16.asm', 'A1B1', 'je 0xa1c5'),
    ('seg_0AB9_16.asm', 'A1B3', 'push word ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A1B6', 'push word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A1B9', 'push word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A1BC', 'call far 1B55:3875'),
    ('seg_0AB9_16.asm', 'A1C1', 'or al, al'),
    ('seg_0AB9_16.asm', 'A1C3', 'je 0xa1c7'),
    ('seg_0AB9_16.asm', 'A1C5', 'jmp 0xa238'),
    ('seg_0AB9_16.asm', 'A1C7', 'mov cx, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A1CA', 'mov bx, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A1CD', 'imul ax, word ptr [bp - 6], 0x5e'),
    ('seg_0AB9_16.asm', 'A1D1', 'les di, ptr [0xdcc4]'),
    ('seg_0AB9_16.asm', 'A1D5', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A1D7', 'add word ptr es:[di - 0x24], cx'),
    ('seg_0AB9_16.asm', 'A1DB', 'adc word ptr es:[di - 0x22], bx'),
    ('seg_0AB9_16.asm', 'A1DF', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A1E2', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A1E4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A1E7', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A1E9', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A1ED', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_16.asm', 'A1F1', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_16.asm', 'A1F5', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A1F7', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A1F9', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_16.asm', 'A1FD', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A1FF', 'push ax'),
    ('seg_0AB9_16.asm', 'A200', 'push 0'),
    ('seg_0AB9_16.asm', 'A202', 'push word ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A205', 'push 0'),
    ('seg_0AB9_16.asm', 'A207', 'call far 1B55:6447'),
    ('seg_0AB9_16.asm', 'A20C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A20F', 'push es'),
    ('seg_0AB9_16.asm', 'A210', 'push di'),
    ('seg_0AB9_16.asm', 'A211', 'push word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A214', 'call far 1B55:67BD'),
    ('seg_0AB9_16.asm', 'A219', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_16.asm', 'A21D', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_16.asm', 'A221', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A223', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A225', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_16.asm', 'A229', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A22B', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_16.asm', 'A22E', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A232', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A234', 'dec byte ptr es:[di - 0xc]'),
    ('seg_0AB9_16.asm', 'A238', 'leave'),
    ('seg_0AB9_16.asm', 'A239', 'ret 6'),
    ('seg_1998_02.asm', '0D79', 'enter 8, 0'),
    ('seg_1998_02.asm', '0D7D', 'mov di, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0D80', 'shl di, 1'),
    ('seg_1998_02.asm', '0D82', 'mov ax, word ptr [di - 0x67d8]'),
    ('seg_1998_02.asm', '0D86', 'xor dx, dx'),
    ('seg_1998_02.asm', '0D88', 'mov word ptr [bp - 8], ax'),
    ('seg_1998_02.asm', '0D8B', 'mov word ptr [bp - 6], dx'),
    ('seg_1998_02.asm', '0D8E', 'mov ax, word ptr [bp - 8]'),
    ('seg_1998_02.asm', '0D91', 'mov dx, word ptr [bp - 6]'),
    ('seg_1998_02.asm', '0D94', 'mov cx, 0x64'),
    ('seg_1998_02.asm', '0D97', 'xor bx, bx'),
    ('seg_1998_02.asm', '0D99', 'call far 26C9:0A2A'),
    ('seg_1998_02.asm', '0D9E', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '0DA1', 'mov word ptr [bp - 2], dx'),
    ('seg_1998_02.asm', '0DA4', 'mov ax, word ptr [bp - 4]'),
    ('seg_1998_02.asm', '0DA7', 'mov dx, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0DAA', 'leave'),
    ('seg_1998_02.asm', '0DAB', 'retf 2'),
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
    ('seg_1B55_07.asm', '49D7', 'enter 8, 0'),
    ('seg_1B55_07.asm', '49DB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '49DE', 'shl ax, 3'),
    ('seg_1B55_07.asm', '49E1', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_07.asm', '49E5', 'add di, ax'),
    ('seg_1B55_07.asm', '49E7', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_07.asm', '49EA', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_07.asm', '49ED', 'push 6'),
    ('seg_1B55_07.asm', '49EF', 'call far 232A:076D'),
    ('seg_1B55_07.asm', '49F4', 'push ax'),
    ('seg_1B55_07.asm', '49F5', 'push 6'),
    ('seg_1B55_07.asm', '49F7', 'call far 232A:076D'),
    ('seg_1B55_07.asm', '49FC', 'neg ax'),
    ('seg_1B55_07.asm', '49FE', 'mov dx, ax'),
    ('seg_1B55_07.asm', '4A00', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4A03', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_07.asm', '4A07', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4A09', 'add ax, dx'),
    ('seg_1B55_07.asm', '4A0B', 'pop dx'),
    ('seg_1B55_07.asm', '4A0C', 'add ax, dx'),
    ('seg_1B55_07.asm', '4A0E', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '4A11', 'cmp word ptr [bp - 4], 0xff'),
    ('seg_1B55_07.asm', '4A16', 'jle 0x4a1f'),
    ('seg_1B55_07.asm', '4A18', 'mov word ptr [bp - 4], 0xff'),
    ('seg_1B55_07.asm', '4A1D', 'jmp 0x4a2a'),
    ('seg_1B55_07.asm', '4A1F', 'cmp word ptr [bp - 4], 4'),
    ('seg_1B55_07.asm', '4A23', 'jge 0x4a2a'),
    ('seg_1B55_07.asm', '4A25', 'mov word ptr [bp - 4], 4'),
    ('seg_1B55_07.asm', '4A2A', 'mov al, byte ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4A2D', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_07.asm', '4A30', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_07.asm', '4A33', 'leave'),
    ('seg_1B55_07.asm', '4A34', 'retf 2'),
    ('seg_24BC_01.asm', '0259', 'enter 2, 0'),
    ('seg_24BC_01.asm', '025D', 'mov ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0260', 'dec ax'),
    ('seg_24BC_01.asm', '0261', 'mov dx, ax'),
    ('seg_24BC_01.asm', '0263', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0266', 'mov cx, dx'),
    ('seg_24BC_01.asm', '0268', 'shr ax, cl'),
    ('seg_24BC_01.asm', '026A', 'and ax, 1'),
    ('seg_24BC_01.asm', '026D', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_01.asm', '0270', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_01.asm', '0273', 'leave'),
    ('seg_24BC_01.asm', '0274', 'retf 4'),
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
    ('seg_1B55_06.asm', '3673', 'enter 8, 0'),
    ('seg_1B55_06.asm', '3677', 'imul ax, word ptr [bp + 6], 0x5e'),
    ('seg_1B55_06.asm', '367B', 'les di, ptr [0xdcc4]'),
    ('seg_1B55_06.asm', '367F', 'add di, ax'),
    ('seg_1B55_06.asm', '3681', 'add di, 0xffa2'),
    ('seg_1B55_06.asm', '3685', 'mov ax, word ptr es:[di + 0x52]'),
    ('seg_1B55_06.asm', '3689', 'mov dx, word ptr es:[di + 0x54]'),
    ('seg_1B55_06.asm', '368D', 'sub ax, word ptr es:[di + 0x32]'),
    ('seg_1B55_06.asm', '3691', 'sbb dx, word ptr es:[di + 0x34]'),
    ('seg_1B55_06.asm', '3695', 'sub ax, word ptr es:[di + 0x3a]'),
    ('seg_1B55_06.asm', '3699', 'sbb dx, word ptr es:[di + 0x3c]'),
    ('seg_1B55_06.asm', '369D', 'add ax, word ptr es:[di + 0x2a]'),
    ('seg_1B55_06.asm', '36A1', 'adc dx, word ptr es:[di + 0x2c]'),
    ('seg_1B55_06.asm', '36A5', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '36A8', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '36AB', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '36AE', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '36B1', 'leave'),
    ('seg_1B55_06.asm', '36B2', 'retf 2'),
    ('seg_1B55_06.asm', '3875', 'enter 2, 0'),
    ('seg_1B55_06.asm', '3879', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '387C', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_06.asm', '3880', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3882', 'push ax'),
    ('seg_1B55_06.asm', '3883', 'push cs'),
    ('seg_1B55_06.asm', '3884', 'call 0x364e'),
    ('seg_1B55_06.asm', '3887', 'not dx'),
    ('seg_1B55_06.asm', '3889', 'neg ax'),
    ('seg_1B55_06.asm', '388B', 'sbb dx, -1'),
    ('seg_1B55_06.asm', '388E', 'sub ax, 0x4e20'),
    ('seg_1B55_06.asm', '3891', 'sbb dx, 0'),
    ('seg_1B55_06.asm', '3894', 'push dx'),
    ('seg_1B55_06.asm', '3895', 'push ax'),
    ('seg_1B55_06.asm', '3896', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3899', 'push cs'),
    ('seg_1B55_06.asm', '389A', 'call 0x3673'),
    ('seg_1B55_06.asm', '389D', 'sub ax, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '38A0', 'sbb dx, word ptr [bp + 8]'),
    ('seg_1B55_06.asm', '38A3', 'pop cx'),
    ('seg_1B55_06.asm', '38A4', 'pop bx'),
    ('seg_1B55_06.asm', '38A5', 'cmp dx, bx'),
    ('seg_1B55_06.asm', '38A7', 'jl 0x38b3'),
    ('seg_1B55_06.asm', '38A9', 'jg 0x38af'),
    ('seg_1B55_06.asm', '38AB', 'cmp ax, cx'),
    ('seg_1B55_06.asm', '38AD', 'jb 0x38b3'),
    ('seg_1B55_06.asm', '38AF', 'mov al, 0'),
    ('seg_1B55_06.asm', '38B1', 'jmp 0x38b5'),
    ('seg_1B55_06.asm', '38B3', 'mov al, 1'),
    ('seg_1B55_06.asm', '38B5', 'push ax'),
    ('seg_1B55_06.asm', '38B6', 'mov di, 0x384f'),
    ('seg_1B55_06.asm', '38B9', 'push cs'),
    ('seg_1B55_06.asm', '38BA', 'push di'),
    ('seg_1B55_06.asm', '38BB', 'call far 232A:0098'),
    ('seg_1B55_06.asm', '38C0', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_06.asm', '38C3', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_06.asm', '38C6', 'leave'),
    ('seg_1B55_06.asm', '38C7', 'retf 6'),
    ('seg_01EF_01.asm', '00CC', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '00CF', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '00D4', 'ja 0xd9'),
    ('seg_01EF_01.asm', '00D6', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '00D9', 'dec byte ptr es:[di + 0xc]'),
    ('seg_01EF_01.asm', '00DD', 'cmp byte ptr es:[di + 0xc], 0xa'),
    ('seg_01EF_01.asm', '00E2', 'jne 0x11f'),
    ('seg_01EF_01.asm', '00E4', 'mov di, 0x44e4'),
    ('seg_01EF_01.asm', '00E7', 'push ds'),
    ('seg_01EF_01.asm', '00E8', 'push di'),
    ('seg_01EF_01.asm', '00E9', 'mov di, 0x222e'),
    ('seg_01EF_01.asm', '00EC', 'push ds'),
    ('seg_01EF_01.asm', '00ED', 'push di'),
    ('seg_01EF_01.asm', '00EE', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '00F1', 'shl ax, 1'),
    ('seg_01EF_01.asm', '00F3', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '00F6', 'add di, ax'),
    ('seg_01EF_01.asm', '00F8', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '00FC', 'call far 06E8:3082'),
    ('seg_01EF_01.asm', '0101', 'or al, al'),
    ('seg_01EF_01.asm', '0103', 'je 0x11c'),
    ('seg_01EF_01.asm', '0105', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0108', 'shl ax, 1'),
    ('seg_01EF_01.asm', '010A', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '010D', 'add di, ax'),
    ('seg_01EF_01.asm', '010F', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0113', 'push 0'),
    ('seg_01EF_01.asm', '0115', 'push 0'),
    ('seg_01EF_01.asm', '0117', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '011C', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '011F', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0122', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '0127', 'jne 0x1a5'),
    ('seg_01EF_01.asm', '0129', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_01.asm', '012C', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_01EF_01.asm', '0131', 'jae 0x178'),
    ('seg_01EF_01.asm', '0133', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0136', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0138', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '013B', 'add di, ax'),
    ('seg_01EF_01.asm', '013D', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0141', 'call far 06E8:3B6B'),
    ('seg_01EF_01.asm', '0146', 'or al, al'),
    ('seg_01EF_01.asm', '0148', 'jne 0x178'),
    ('seg_01EF_01.asm', '014A', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '014D', 'push es'),
    ('seg_01EF_01.asm', '014E', 'push di'),
    ('seg_01EF_01.asm', '014F', 'push word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0152', 'call far 1B55:67BD'),
    ('seg_01EF_01.asm', '0157', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '015B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '015F', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0161', 'mov di, ax'),
    ('seg_01EF_01.asm', '0163', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0167', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0169', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '016C', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '0170', 'add di, ax'),
    ('seg_01EF_01.asm', '0172', 'dec byte ptr es:[di - 0xc]'),
    ('seg_01EF_01.asm', '0176', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '0178', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_01.asm', '017B', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_01EF_01.asm', '0180', 'jbe 0x1a5'),
    ('seg_01EF_01.asm', '0182', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0185', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0187', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '018A', 'add di, ax'),
    ('seg_01EF_01.asm', '018C', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0190', 'push 0'),
    ('seg_01EF_01.asm', '0192', 'push 0'),
    ('seg_01EF_01.asm', '0194', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '0199', 'or al, al'),
    ('seg_01EF_01.asm', '019B', 'jne 0x1a5'),
    ('seg_01EF_01.asm', '019D', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '01A0', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_01EF_01.asm', '01A5', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_01EF_01.asm', '01A9', 'je 0x1ae'),
    ('seg_01EF_01.asm', '01AB', 'jmp 0xb'),
    ('seg_01EF_01.asm', '01AE', 'leave'),
    ('seg_01EF_01.asm', '01AF', 'ret 6'),
    ('seg_01EF_01.asm', '07CC', 'enter 0x10c, 0'),
    ('seg_01EF_01.asm', '07D0', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '07D3', 'mov ax, word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '07D7', 'shl ax, 3'),
    ('seg_01EF_01.asm', '07DA', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '07DE', 'add di, ax'),
    ('seg_01EF_01.asm', '07E0', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_01.asm', '07E3', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_01.asm', '07E6', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '07EA', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '07EE', 'xor ah, ah'),
    ('seg_01EF_01.asm', '07F0', 'mov di, ax'),
    ('seg_01EF_01.asm', '07F2', 'mov al, byte ptr [di + 0x11f]'),
    ('seg_01EF_01.asm', '07F6', 'xor ah, ah'),
    ('seg_01EF_01.asm', '07F8', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '07FB', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_01.asm', '07FE', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '0801', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '0804', 'cmp al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0808', 'jne 0x841'),
    ('seg_01EF_01.asm', '080A', 'lea di, [bp - 0x10c]'),
    ('seg_01EF_01.asm', '080E', 'push ss'),
    ('seg_01EF_01.asm', '080F', 'push di'),
    ('seg_01EF_01.asm', '0810', 'mov di, 0x7bc'),
    ('seg_01EF_01.asm', '0813', 'push cs'),
    ('seg_01EF_01.asm', '0814', 'push di'),
    ('seg_01EF_01.asm', '0815', 'call far 26C9:0B53'),
    ('seg_01EF_01.asm', '081A', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '081D', 'shl ax, 1'),
    ('seg_01EF_01.asm', '081F', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0823', 'add di, ax'),
    ('seg_01EF_01.asm', '0825', 'imul ax, word ptr es:[di + 3], 0xb'),
    ('seg_01EF_01.asm', '082A', 'les di, ptr [0xdccc]'),
    ('seg_01EF_01.asm', '082E', 'add di, ax'),
    ('seg_01EF_01.asm', '0830', 'push es'),
    ('seg_01EF_01.asm', '0831', 'push di'),
    ('seg_01EF_01.asm', '0832', 'call far 26C9:0BD2'),
    ('seg_01EF_01.asm', '0837', 'call far 232A:06E5'),
    ('seg_01EF_01.asm', '083C', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '083F', 'jmp 0x868'),
    ('seg_01EF_01.asm', '0841', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0844', 'mov ax, word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '0848', 'mov dx, word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '084C', 'cmp dx, word ptr ss:[di - 2]'),
    ('seg_01EF_01.asm', '0850', 'jg 0x85e'),
    ('seg_01EF_01.asm', '0852', 'jl 0x85a'),
    ('seg_01EF_01.asm', '0854', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_01EF_01.asm', '0858', 'jae 0x85e'),
    ('seg_01EF_01.asm', '085A', 'mov al, 0'),
    ('seg_01EF_01.asm', '085C', 'jmp 0x860'),
    ('seg_01EF_01.asm', '085E', 'mov al, 1'),
    ('seg_01EF_01.asm', '0860', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '0863', 'xor ax, ax'),
    ('seg_01EF_01.asm', '0865', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_01.asm', '0868', 'cmp byte ptr [bp - 2], 0'),
    ('seg_01EF_01.asm', '086C', 'jne 0x87f'),
    ('seg_01EF_01.asm', '086E', 'mov di, 0x171e'),
    ('seg_01EF_01.asm', '0871', 'push ds'),
    ('seg_01EF_01.asm', '0872', 'push di'),
    ('seg_01EF_01.asm', '0873', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0876', 'push ds'),
    ('seg_01EF_01.asm', '0877', 'push di'),
    ('seg_01EF_01.asm', '0878', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '087D', 'jmp 0x89e'),
    ('seg_01EF_01.asm', '087F', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0882', 'push word ptr ss:[di + 4]'),
    ('seg_01EF_01.asm', '0886', 'push word ptr ss:[di - 6]'),
    ('seg_01EF_01.asm', '088A', 'push word ptr ss:[di - 8]'),
    ('seg_01EF_01.asm', '088E', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '0893', 'mov byte ptr [bp - 2], al'),
    ('seg_01EF_01.asm', '0896', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '0899', 'mov byte ptr ss:[di - 9], 1'),
    ('seg_01EF_01.asm', '089E', 'cmp byte ptr [bp - 2], 0'),
    ('seg_01EF_01.asm', '08A2', 'jne 0x8a7'),
    ('seg_01EF_01.asm', '08A4', 'jmp 0xb12'),
    ('seg_01EF_01.asm', '08A7', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_05.asm', '30CB', 'push bp'),
    ('seg_06E8_05.asm', '30CC', 'mov bp, sp'),
    ('seg_06E8_05.asm', '30CE', 'mov di, 0x211a'),
    ('seg_06E8_05.asm', '30D1', 'push ds'),
    ('seg_06E8_05.asm', '30D2', 'push di'),
    ('seg_06E8_05.asm', '30D3', 'mov di, 0x222e'),
    ('seg_06E8_05.asm', '30D6', 'push ds'),
    ('seg_06E8_05.asm', '30D7', 'push di'),
    ('seg_06E8_05.asm', '30D8', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_05.asm', '30DB', 'push cs'),
    ('seg_06E8_05.asm', '30DC', 'call 0x3082'),
    ('seg_06E8_05.asm', '30DF', 'or al, al'),
    ('seg_06E8_05.asm', '30E1', 'jne 0x3100'),
    ('seg_06E8_05.asm', '30E3', 'les di, ptr [bp + 6]'),
    ('seg_06E8_05.asm', '30E6', 'push es'),
    ('seg_06E8_05.asm', '30E7', 'push di'),
    ('seg_06E8_05.asm', '30E8', 'push word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '30EB', 'call far 1B55:67BD'),
    ('seg_06E8_05.asm', '30F0', 'imul ax, word ptr [bp + 0xc], 0x3e'),
    ('seg_06E8_05.asm', '30F4', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '30F8', 'add di, ax'),
    ('seg_06E8_05.asm', '30FA', 'dec byte ptr es:[di - 0xc]'),
    ('seg_06E8_05.asm', '30FE', 'jmp 0x311f'),
    ('seg_06E8_05.asm', '3100', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_05.asm', '3103', 'push 0'),
    ('seg_06E8_05.asm', '3105', 'push 0'),
    ('seg_06E8_05.asm', '3107', 'call far 0AB9:C0A3'),
    ('seg_06E8_05.asm', '310C', 'or al, al'),
    ('seg_06E8_05.asm', '310E', 'jne 0x311f'),
    ('seg_06E8_05.asm', '3110', 'imul ax, word ptr [bp + 0xa], 0xf'),
    ('seg_06E8_05.asm', '3114', 'les di, ptr [0xd7be]'),
    ('seg_06E8_05.asm', '3118', 'add di, ax'),
    ('seg_06E8_05.asm', '311A', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_06E8_05.asm', '311F', 'leave'),
    ('seg_06E8_05.asm', '3120', 'ret 0xa'),
    ('seg_01EF_05.asm', '31EF', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '31F2', 'call 0x2d98'),
    ('seg_01EF_05.asm', '31F5', 'mov cx, ax'),
    ('seg_01EF_05.asm', '31F7', 'mov bx, dx'),
    ('seg_01EF_05.asm', '31F9', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '31FC', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '3200', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3202', 'imul ax, ax, 0x5e'),
    ('seg_01EF_05.asm', '3205', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_05.asm', '3209', 'add di, ax'),
    ('seg_01EF_05.asm', '320B', 'add word ptr es:[di - 0x24], cx'),
    ('seg_01EF_05.asm', '320F', 'adc word ptr es:[di - 0x22], bx'),
    ('seg_01EF_05.asm', '3213', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '2D98', 'enter 8, 0'),
    ('seg_01EF_04.asm', '2D9C', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2D9F', 'shl ax, 2'),
    ('seg_01EF_04.asm', '2DA2', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '2DA6', 'add di, ax'),
    ('seg_01EF_04.asm', '2DA8', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '2DAC', 'jne 0x2db8'),
    ('seg_01EF_04.asm', '2DAE', 'xor ax, ax'),
    ('seg_01EF_04.asm', '2DB0', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2DB3', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_04.asm', '2DB6', 'jmp 0x2dd0'),
    ('seg_01EF_04.asm', '2DB8', 'push word ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2DBB', 'call far 06E8:01DF'),
    ('seg_01EF_04.asm', '2DC0', 'mov cx, 0x3a'),
    ('seg_01EF_04.asm', '2DC3', 'xor bx, bx'),
    ('seg_01EF_04.asm', '2DC5', 'call far 26C9:0A2A'),
    ('seg_01EF_04.asm', '2DCA', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2DCD', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_04.asm', '2DD0', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2DD3', 'mov dx, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '2DD6', 'leave'),
    ('seg_01EF_04.asm', '2DD7', 'ret 2'),
    ('seg_06E8_01.asm', '01DF', 'enter 0xa, 0'),
    ('seg_06E8_01.asm', '01E3', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_01.asm', '01E6', 'shl ax, 2'),
    ('seg_06E8_01.asm', '01E9', 'les di, ptr [0xdcc8]'),
    ('seg_06E8_01.asm', '01ED', 'add di, ax'),
    ('seg_06E8_01.asm', '01EF', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_01.asm', '01F3', 'xor ah, ah'),
    ('seg_06E8_01.asm', '01F5', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_01.asm', '01F8', 'mov al, byte ptr es:[di + 3]'),
    ('seg_06E8_01.asm', '01FC', 'cwde'),
    ('seg_06E8_01.asm', '01FD', 'mov di, ax'),
    ('seg_06E8_01.asm', '01FF', 'mov al, byte ptr [di + 0x2dc]'),
    ('seg_06E8_01.asm', '0203', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0205', 'mul word ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0208', 'xor dx, dx'),
    ('seg_06E8_01.asm', '020A', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_01.asm', '020D', 'mov word ptr [bp - 2], dx'),
    ('seg_06E8_01.asm', '0210', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '0213', 'mov dx, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0216', 'leave'),
    ('seg_06E8_01.asm', '0217', 'retf 2'),
]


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


w32, trunc_div = T207.w32, T207.trunc_div


def wage(code, words=None):
    """1B55:483C: the weekly wage, twice the word of DS:9828 (F203)."""
    return (words or WAGE_WORDS)[code] * 2


def fee(code, words=None, factor=FEE_FACTOR):
    """1998:0D79: the signing fee, the word of DS:9828 times 100 (fifty weeks of the wage)."""
    return w32((words or WAGE_WORDS)[code] * factor)


def signing_fee(code, counter, own_club, words=None):
    """C1C8-C1F7: nothing if the contract has 0x3A weeks or more left and the player is of the human's club (C1CD-C1E5), else fee(code)."""
    return 0 if counter >= WEEKS_PER_YEAR and own_club else fee(code, words)


def payoff(code, counter, words=None):
    """0AB9:A123-A14E: the release pay-off, the wage times the weeks left (the long multiply); nothing when no week is left (A119)."""
    return 0 if counter == 0 else w32(wage(code, words) * counter)


def base_code(p15_9, p8_4, counter):
    """C128-C155: the offered wage code starts at the 8-byte byte +4, or (above 10 weeks left) the larger of it and the 15-byte byte +9."""
    return max(p15_9, p8_4) if counter > 10 else p8_4


def demand_code(p8_4, r1, r2, base, counter):
    """1B55:49D7 (the first draw r1 is added, the second r2 subtracted, clamped to 4 ... 255) and, above 10 weeks left, its maximum with the base code (C164-C191)."""
    d = min(255, max(4, p8_4 + r1 - r2))
    return max(d, base) if counter > 10 else d


def default_length(age, rating, draw4):
    """C104-C11B: 1 when the age exceeds the rating byte, else the draw of 4."""
    return 1 if age > rating else draw4


def offer_value(code, fee_offered, length):
    """BF71-BF8F: the wage of the offered code times 58 plus the fee spread over the length (the signed divide)."""
    return w32(wage(code) * WEEKS_PER_YEAR + trunc_div(fee_offered, length))


def demand_value(code, demand_fee):
    """BF22-BF4E: the wage of the demanded code times 58 plus a quarter of its fee."""
    return w32(wage(code) * WEEKS_PER_YEAR + trunc_div(demand_fee, DEMAND_SHARE))


def refuses_money(offer, demand):
    """BF93-BFA1: refused (the text at BE4D) when the offer is below the demand, a signed 32-bit comparison."""
    return offer < demand


def refuses_internationals(p8_4, clause, p8_5):
    """BFB2-BFD6: refused (the text at BE70) when the code exceeds 0xB4, the clause is off and the 8-byte byte +5 is not 8."""
    return p8_4 > 0xB4 and not clause and p8_5 != 8


def step_fee(current, key):
    """BDE3-BE43: the keys 5 ... 12 add the signed word DS:0CB2 + 2 key to the fee, clamped to 0 ... 1,000,000."""
    word = STEP_WORDS[key]
    word = word - 65536 if word & 0x8000 else word
    return max(0, min(FEE_MAX, current + word))


def available(funds, bought, contracts, sold):
    """1B55:3673: the funds less the pending purchases and contracts plus the pending sales."""
    return w32(funds - bought - contracts + sold)


def unaffordable(cost, funds, bought, contracts, sold, overdraft):
    """1B55:3875: refused when the available money less the cost is below minus (the overdraft facility plus 20,000)."""
    return available(funds, bought, contracts, sold) - cost < -(overdraft + LIMIT_EXTRA)


def renewal_cost(code, offered_fee, length, extra=0):
    """C00C-C01E: what 3875 is asked: the wage of the offered code times 58, the fee and the transfer fee the caller passes."""
    return w32(wage(code) * WEEKS_PER_YEAR + offered_fee + extra)


def posting(pending, offered_fee, accepted):
    """C314-C331: an accepted contract adds the offered fee (not the wage) to the pending contracts."""
    return w32(pending + offered_fee) if accepted else pending


def staff_cost(role_byte, rating):
    """06E8:01DF (01EF-0210): the role table byte DS:02DC[slot] times the staff entry's rating byte, an unsigned word product (the high word is dropped, 0208)."""
    return (role_byte * rating) & 0xFFFF


def staff_bonus(cost_per_game, hired=True):
    """01EF:2D98 (2DA8-2DCD): 58 times the cost per game, 0 for an empty entry; posted at 31EF-320F when the human confirms the hire."""
    return w32(cost_per_game * HIRE_WEEKS) if hired else 0


def squad_players(img):
    f, r = T206.squad_ids(img)
    return [p for p in f + r if p]


def season_survey(games):
    """The consecutive saves of the season: the counter rule, the renewals, the pending contracts, the affordability."""
    games = sorted(games, key=lambda t: t[1][GAME])
    cnt = dict(pairs=0, players=0, counter_ok=0, gone=[], renewals=[], pending=[], code_changed=[], afford=[])
    mut = dict(counter_dec_2=0, fee_x2=0, fee_old_code=0, fee_wage_word=0, pending_other_week=0)
    for (_, a), (_, b) in zip(games, games[1:]):
        wa, wb = a[GAME], b[GAME]
        cnt['pairs'] += 1
        in_b = set(squad_players(b))
        renewed_at_wb = []
        for p in squad_players(a):
            ca = T197.p15(a, p)[0xC]
            if p not in in_b:
                cnt['gone'].append((wa, wb, p, ca))
                continue
            cb = T197.p15(b, p)[0xC]
            cnt['players'] += 1
            expected = max(0, ca - (wb - wa))
            if cb == expected:
                cnt['counter_ok'] += 1
                mut['counter_dec_2'] += int(cb != max(0, ca - 2 * (wb - wa)))
                continue
            e = T193.p8(b, p)
            week = wb - (WEEKS_PER_YEAR - cb)
            cnt['renewals'].append(dict(player=p, pair=(wa, wb), before=ca, after=cb, week=week, age_over_rating=int(e[1] > e[2]),
                                        code_after=T197.p15(b, p)[9], code_before=T197.p15(a, p)[9], rating_code=e[4]))
            if week == wb:
                renewed_at_wb.append(p)
        for p in renewed_at_wb:
            e = T193.p8(b, p)
            want = fee(e[4])
            rec = T204.record_of(b)
            cnt['pending'].append((wb, p, rec[0x3A], want))
            mut['fee_x2'] += int(rec[0x3A] != 2 * want)
            mut['fee_old_code'] += int(rec[0x3A] != fee(T197.p15(a, p)[9]))
            mut['fee_wage_word'] += int(rec[0x3A] != wage(e[4]))
        # a pending contracts posting in a save without a renewal in its week
        rec = T204.record_of(b)
        if not renewed_at_wb:
            cnt['pending'].append((wb, 0, rec[0x3A], 0))
            mut['pending_other_week'] += int(rec[0x3A] != 0)
    for _, img in games:
        rec = T204.record_of(img)
        chairman, rating, rec33, place, byte5 = T207.values(img)
        value = T207.club_value(rating, rec33, T207.place_term(place, byte5))
        ovd = T207.overdraft(value)
        cnt['afford'].append(not unaffordable(0, rec[0x52], rec[0x32], rec[0x3A], rec[0x2A], ovd))
    cnt['saves'] = len(games)
    cnt['mutations'] = mut
    return cnt


def screen_survey(seen, words=None, factor=FEE_FACTOR):
    values = {}
    for key in seen:
        v = dict(key)['Contracts']
        values[v] = values.get(v, 0) + 1
    out = dict(statements=len(seen), values=dict(sorted(values.items())), as_fee={}, as_hire={})
    for v in sorted(values):
        if v == 0:
            continue
        out['as_fee'][v] = [c for c in range(256) if fee(c, words, factor) == v]
        out['as_hire'][v] = v // HIRE_WEEKS if v % HIRE_WEEKS == 0 else None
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
        raise SystemExit('T210 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T210 listing ok: {len(CITED)} cited instructions and the two tables')
    seen = T205.screens()
    sc = screen_survey(seen)
    fee_only = [v for v, cs in sc['as_fee'].items() if cs]
    pay_only = [v for v, cs in sc['as_fee'].items() if not cs]
    f50 = screen_survey(seen, factor=50)
    refused = sum(1 for cs in f50['as_fee'].values() if not cs)
    if sc['statements'] < 61 or sorted(sc['values']) != [0, 29928, 37000, 75000, 190000] or sc['values'][0] != 57 or pay_only != [29928] or sorted(fee_only) != [37000, 75000, 190000]:
        raise SystemExit(f'T210 FAILED: the screens: {sc}')
    if sc['as_fee'][190000] != [215] or sc['as_fee'][75000] != [176] or sc['as_fee'][37000] != [141]:
        raise SystemExit(f'T210 FAILED: the fee codes: {sc["as_fee"]}')
    if wage(141) != 740:                       # F125: the purchase of T125 showed Wage 740 beside the Signing-on fee 37,000
        raise SystemExit(f'T210 FAILED: the wage of code 141 is {wage(141)}, T125 saw 740')
    if sc['as_hire'][29928] != SCOUT_COST_PER_GAME:
        raise SystemExit(f'T210 FAILED: the hire bonus of 29,928: {sc["as_hire"]}')
    sc['fee_factor_50_refuted_values'] = refused
    print(f"T210 screens ok: {sc['statements']} statements, Contracts {sc['values']}: 37,000, 75,000 and 190,000 are 100 times the wage words of the codes 141, 176 and 215; 29,928 is no fee, it is 58 x 516, the scout hire's bonus; factor 50 leaves {refused} values undecodable")
    out = {'screens': json.loads(json.dumps(sc, default=str))}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T210 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        ren = [(r['player'], r['pair'], r['before'], r['after'], r['week']) for r in ss['renewals']]
        if (ss['saves'], ss['pairs']) != (10, 9) or ren != WANT_RENEWALS or ss['players'] - ss['counter_ok'] != len(WANT_RENEWALS):
            raise SystemExit(f'T210 FAILED: {ss}')
        if not all(r['age_over_rating'] for r in ss['renewals']):
            raise SystemExit(f'T210 FAILED: a renewal without age over rating: {ss["renewals"]}')
        if not all(ss['afford']) or [p for p in ss['pending'] if p[2] != p[3]]:
            raise SystemExit(f'T210 FAILED: the postings: {ss}')
        if any(v == 0 for k, v in ss['mutations'].items() if k in ('counter_dec_2', 'fee_x2', 'fee_old_code', 'fee_wage_word')) or ss['mutations']['pending_other_week']:
            raise SystemExit(f'T210 FAILED: a changed reading is not refused: {ss["mutations"]}')
        print(f"T210 ok: {ss['saves']} saves: {ss['counter_ok']} of {ss['players']} contract counters fall by one a week; the others are the renewals {ren}; "
              f"the week-5 pending contracts equal the fee 100 x wage word of the renewed code ({ss['pending']}); affordability holds in all; readings contradicted by {ss['mutations']}")
        out['season'] = json.loads(json.dumps(ss, default=str))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T210 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T210', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


WANT_RENEWALS = [(2596, (4, 5), 1, 58, 5), (2592, (25, 32), 2, 53, 27)]


if __name__ == '__main__':
    sys.exit(main())
