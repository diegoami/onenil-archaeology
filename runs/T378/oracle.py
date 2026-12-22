"""T378: the routine `0AB9:AEB8(side, cell, x)` (a cell of the table at `DS:CCEF` is set up after a change of player: bits, strings, the bookkeeping of the two sides), run as machine code (as in T256 to T374:
rebuilt from the committed listing)

Every routine that is not `AEB8` is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed; kind 'b' a word pushed from AL with a
stale AH: the low byte is logged) and answers from a script (the value in AX). The routines called with `push cs; call near` are far routines (`retf n`). The tables the routine reaches through far pointers in
the data segment (`DS:D7C2` the 62-byte club rows, `D7BA` the 8-byte rows, `D7BE` the 15-byte rows) are the harness's own, above the data segment's end (linear 0x38640); the 15-byte rows are written.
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


T256 = _load('t378_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SIZE = 0x2000
REGIONS = {0x0D2C: 0x8, 0x0D56: 0x2, 0xD070: 0x8, 0xD140: 0x60, 0xD6DC: 0x10, 0xCCE0: 0x240, 0xCF50: 0x30}      # the data segment's bytes the routine reads or writes (DS offset: size)
CLUBS_SEG, ROWS_SEG, ROWS15_SEG = 0x3A00, 0x3C00, 0x3E00      # what `DS:D7C2` (the club rows), `D7BA` (the 8-byte rows) and `D7BE` (the 15-byte rows) point at
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '00D5': (0x232A, 0x00D5, True, 'www'), '0E7A': (0x1B55, 0x0E7A, True, 'w'), '022E': (0x232A, 0x022E, True, ''), 'ADD0': (0x0AB9, 0xADD0, False, 'ww'), '0F94': (0x0AB9, 0x0F94, False, 'bwww'),
    '8663': (0x0AB9, 0x8663, True, 'www'), '67D0': (0x0AB9, 0x67D0, True, 'wwww'), '53FB': (0x1B55, 0x53FB, True, 'w'), '186C': (0x1998, 0x186C, True, 'w'), '4F89': (0x1B55, 0x4F89, True, 'w'),
    '164F': (0x0AB9, 0x164F, False, ''),
}
ENTRIES = {'AEB8': (0xAEB8, 3)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (17,)]))
    return _IMAGE


def linear(seg, off):
    return seg * 16 + off


class Scene:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None
        self.at = {linear(s, o): name for name, (s, o, f, k) in STUBS.items()}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (s, o, far, kinds) in STUBS.items():
            n = 2 * len(kinds)
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds = STUBS[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2 * i, 2), 'little') for i in range(len(kinds))][::-1]      # in the order pushed
        self.seen.append(tuple(int.from_bytes(uc.mem_read(DS_SEG * 16 + a, 2), 'little') for a in (0xCF5E, 0xCF68)))      # the two words the callee would see
        self.calls.append((name,) + tuple(0 if k == 'x' else w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)

    def run(self, name, args=(), regions=None, clubs=b'', rows8=b'', rows15=b'', rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `clubs` / `rows8` / `rows15` the tables `DS:D7C2` / `D7BA` / `D7BE` point at; `rets` {stub: [AX values]}; the result holds the 15-byte rows after the call."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.seen, self.rets = [], [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7C2, CLUBS_SEG), (0xD7BA, ROWS_SEG), (0xD7BE, ROWS15_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(CLUBS_SEG * 16, bytes(clubs).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(ROWS_SEG * 16, bytes(rows8).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(TABLE_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count = ENTRIES[name]
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
        uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
        end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax0), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SEG, end - SEG * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls, 'seen': self.seen,
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, TABLE_SIZE)),
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
