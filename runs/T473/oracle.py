"""T473: the player-name printer `1B55:1FF1(player, row, column)` run as machine code, as in T256 to T469: rebuilt from the committed listings.

The routine runs as the listing has it, with the runtime's one-character string `26C9:0C6F`. Its callees are stubbed (a `retf n` at the entry watched by Python, which records the arguments and the string it was handed): `1B55:724A(player, class)` (answers a word from the script), `1B55:44DC(string, player)` (writes the player's name, a Pascal string from the script, into the string it is
handed and leaves the pointer on the stack), `232A:041B` (text out of a string and a word) and `232A:039D` (text out of a string). The whole data segment (64 KiB) and the regions the far pointers in it name (the 8-byte player records `D7BA`, the table of first letters `D7AA`) are rewritten before each run and read back after it.
The routine is entered without a trampoline.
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


T256 = _load('t473_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {'records': (0xD7BA, 0x5000, 0x2000), 'initials': (0xD7AA, 0x5400, 0x400)}
POINTERS = {off: seg for off, seg, size in REGIONS.values() if off is not None}
DS_SIZE = 0x10000
STUBS = {(0x1B55, 0x724A): ('724A', 4, 2), (0x1B55, 0x44DC): ('44DC', 2, 3), (0x232A, 0x041B): ('041B', 0xE, 7), (0x232A, 0x039D): ('039D', 0xC, 6)}
ENTRIES = {'1FF1': (0x1B55, 0x1FF1, [1, 4, 60])}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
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
            def text(off, seg):
                n = uc.mem_read(seg * 16 + off, 1)[0]
                return tuple(uc.mem_read(seg * 16 + off, n + 1))
            if name == '041B':
                self.calls.append((name, *w, text(w[4], w[5])))
            elif name == '039D':
                self.calls.append((name, *w, text(w[4], w[5])))
            else:
                self.calls.append((name, *w))
            answer = 0
            if name == '724A':
                queue = self.script.get(name, [])
                if not queue:
                    self.exhausted = True
                answer = queue.pop(0) if queue else 0
            elif name == '44DC':
                queue = self.script.get(name, [])
                if not queue:
                    self.exhausted = True
                name_bytes = bytes(queue.pop(0)) if queue else b''
                uc.mem_write(w[2] * 16 + w[1], bytes([len(name_bytes)]) + name_bytes)       # the string the caller handed over (its pointer is under the player word)
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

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
