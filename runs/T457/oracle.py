"""T457: four routines of the match area run as machine code: `1B55:4759(side)` (the substitution allowance reader), `1998:186C(player)` (the appearance counters), `1B55:24C3(week, club)` (the group table's row update from a result) and
`1B55:500B(role, last, row)` (the best player of a role among a club's players), as in T256 to T405: rebuilt from the committed listings.

The routines run as the listing has them, with the runtime's `232A:01E3` (a byte split into its two nibbles), `26C9:0C6F` and `26C9:0BFE` (a one-character string and Pos). `1B55:4F89(player)` and `1B55:4E81(player)` are stubbed: a `retf 2` at the entry watched by Python, which records the argument and answers from a script.
The whole data segment (64 KiB) and the regions the far pointers in it name (the player records `D7BE`, the 8-byte records `D7BA`, the results `D7CE`, the calendar `D7CA`, the group table `DCB6`) and the caller's row are rewritten before each run and read back after it.
The routine is entered without a trampoline (the return address is `seg:FFFF`).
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


T256 = _load('t457_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {   # name: (far pointer offset in DS or None, segment, size)
    'players': (0xD7BE, 0x5000, 0x4000),      # 15 bytes a player
    'records': (0xD7BA, 0x5400, 0x2000),      # 8 bytes a player
    'results': (0xD7CE, 0x5600, 0x2000),      # 0x3A bytes a club (a byte a week)
    'calendar': (0xD7CA, 0x5800, 0x1000),     # 0xAE bytes a club (3 a week)
    'table': (0xDCB6, 0x5900, 0x100),         # 12 bytes a row, 8 rows
    'row': (None, 0x5A00, 0x100),             # the caller's row of player words (500B's far pointer argument)
}
POINTERS = {off: seg for off, seg, size in REGIONS.values() if off is not None}
DS_SIZE = 0x10000
STUBS = {(0x1B55, 0x4F89): ('4F89', 2, 1), (0x1B55, 0x4E81): ('4E81', 2, 1)}
ANSWERING = ('4F89', '4E81')
ENTRIES = {   # name: (segment, offset, the arguments in the order pushed, by default)
    '4759': (0x1B55, 0x4759, [0]),
    '186C': (0x1998, 0x186C, [0]),
    '24C3': (0x1B55, 0x24C3, [1, 1]),
    '500B': (0x1B55, 0x500B, [0x5A00, 0, 12, 0]),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _IMAGE.update(T256.listing_bytes(0x1998, [f'seg_1998_{i:02d}.asm' for i in range(1, 4)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x26C9, ['seg_26C9_02.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    return bytearray(image()['data'])


def with_pointers(ds):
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
        for (seg, off), (name, pops, count) in STUBS.items():
            uc.mem_write(seg * 16 + off, b'\xca' + pops.to_bytes(2, 'little'))
            self.at[seg * 16 + off] = (name, count)
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            w = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4 + 2 * i, 2), 'little') for i in range(count)]
            self.calls.append((name, *w))
            queue = self.script.get(name, [])
            if not queue:
                self.exhausted = True
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def run(self, name, args=None, ds=None, regions=None, script=None, max_steps=400000):
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script, self.exhausted = [], {k: list(v) for k, v in (script or {}).items()}, False
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        for key, (off, seg, size) in REGIONS.items():
            uc.mem_write(seg * 16, bytes((regions or {}).get(key, b'')).ljust(size, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, default = ENTRIES[name]
        sp = 0xFFF0
        words = list(default if args is None else args)
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        sp -= 2
        uc.mem_write(stack_lo + sp, seg.to_bytes(2, 'little'))
        sp -= 2
        uc.mem_write(stack_lo + sp, (0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0xE000), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, seg * 16 + 0xFFFF, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF) or uc.reg_read(X.UC_X86_REG_DS) != DS_SEG:
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {k: bytes(uc.mem_read(seg_ * 16, size)) for k, (off_, seg_, size) in REGIONS.items()}, 'exhausted': self.exhausted}
