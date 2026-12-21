"""T349: the match engine's per-side substitution pass `0AB9:6B2F` (for each of the two sides: a human side is offered the change window, a computer side substitutes tired players), run as machine code (as in T256 to T345: rebuilt from the committed listings).

The routine runs as the listing has it, with the runtime's `24BC:0259` (a bit test). Its callees belong to other findings or to unread routines: they are replaced by a `ret n`/`retf n` at their entry that Python watches: it records the arguments and answers from a script: `1B55:0E7A(w)`, `1B55:4F89(w)`, `1B55:4759(b)`, `232A:022E()`, the near `0AB9:6A7A(flag, side)` (T345; it leaves its answer in `DS:DE8A`: the harness writes the scripted answer's low byte there), `0AB9:D5D6(1)` and `0AB9:A94B(team, player, side, 0)`. The whole data segment (64 KiB) and the rows `DS:D7BE` points at are rewritten before each run and read back after it. The routine is entered without a trampoline (the return address is `seg:FFFF`).
"""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T256 = _load('t349_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
ROWS15_SEG, ROWS15_SIZE = 0x4400, 0x4000              # the 15-byte rows `DS:D7BE` points at
TEAMS_SEG = 0x4900                                     # the team records `DS:D7C2` points at (only its address is used: it is passed on)
POINTERS = {0xD7BE: ROWS15_SEG, 0xD7C2: TEAMS_SEG}     # DS offset: the segment of the far pointer (its offset is 0)
DS_SIZE = 0x10000
KEY = 0xDE8A
STUBS = {       # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x1B55, 0x0E7A): ('0E7A', 2, 1, True), (0x1B55, 0x4F89): ('4F89', 2, 1, True), (0x1B55, 0x4759): ('4759', 2, 1, True), (0x232A, 0x022E): ('022E', 0, 0, True),
    (0x0AB9, 0x6A7A): ('6A7A', 4, 2, False), (0x0AB9, 0xD5D6): ('D5D6', 2, 1, False), (0x0AB9, 0xA94B): ('A94B', 10, 5, False),
}
ENTRIES = {     # name: (segment, offset, far, the arguments in the order pushed)
    '6B2F': (0x0AB9, 0x6B2F, False, []),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, [f'seg_0AB9_{i:02d}.asm' for i in range(1, 23)]))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers `DS:D7BA`, `D7BE`, `D7C2` and `D7D2` set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for offset, seg in POINTERS.items():
        ds[offset:offset + 4] = (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


class Helpers:
    def __init__(self):
        self.runs = []
        data = {a: b for a, b in image().items() if a != 'data'}
        for a in sorted(data):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(data[a])
            else:
                self.runs.append((a, bytearray([data[a]])))
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        self.at = {}
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            if far:
                uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little') if pops else b'\xcb')
            else:
                uc.mem_write(address, b'\xc2' + pops.to_bytes(2, 'little') if pops else b'\xc3')
            self.at[address] = (name, count, 4 if far else 2)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name in ('4759',):
                call = (name, w[0] & 0xFF)
            elif name == '6A7A':
                call = (name, w[1] & 0xFF, w[0] & 0xFF, uc.mem_read(DS_SEG * 16 + 0xD0BA, 1)[0])      # (and the busy byte the routine set before the call)
            elif name == 'A94B':
                call = (name, w[4], w[3], w[2], w[1] & 0xFF, w[0])
            else:
                call = (name, *reversed(w))
            self.calls.append(call)
            queue = self.script.get(name, [])
            answer = queue.pop(0) if queue else 0
            if name == '6A7A':
                uc.mem_write(DS_SEG * 16 + KEY, bytes([answer & 0xFF]))
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args=(), ds=None, rows15=b'', script=None, max_steps=100000):
        """`ds` the 64 KiB data segment, `rows15` the rows `DS:D7BE` points at, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(ROWS15_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, far, spec = ENTRIES[name]
        sp = 0xFFF0
        words = []
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        end = seg * 16 + 0xFFFF
        if far:
            sp -= 2
            uc.mem_write(stack_lo + sp, seg.to_bytes(2, 'little'))
        sp -= 2
        uc.mem_write(stack_lo + sp, (0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0xE000), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF) or uc.reg_read(X.UC_X86_REG_DS) != DS_SEG:
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, ROWS15_SIZE))}
