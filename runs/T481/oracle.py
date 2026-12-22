"""T481: the player-club gate `1B55:7B19(player, club)` and the message routine `232A:0098(flag, message)` run as machine code, as in T256 to T477: rebuilt from the committed listings.

`7B19` runs with `1B55:265B` (the club's rank, F218 item 7) stubbed: the stub answers the scripted word and records its argument. `0098` runs with `24BC:0702` (the message display) stubbed: the stub records the far pointer it is given and the Pascal string read there. The data segment (64 KiB) is rewritten before each run and read back after it.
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


T256 = _load('t481_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {'players': (0xD7BA, 0x5000, 0x2000), 'message': (None, 0x6000, 0x400)}
POINTERS = {off: seg for off, seg, size in REGIONS.values() if off is not None}
DS_SIZE = 0x10000
STUBS = {(0x1B55, 0x265B): ('265B', 2, 1), (0x24BC, 0x0702): ('0702', 4, 2)}
ENTRIES = {'7B19': (0x1B55, 0x7B19, [1, 1]), '0098': (0x232A, 0x0098, [0, 0x6000, 0])}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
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
            if name == '265B':
                queue = self.script.get(name, [])
                if not queue:
                    self.exhausted = True
                self.calls.append((name, *w))
                uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)
            else:                                           # 0702: the far pointer (offset, segment) and the Pascal string it names
                n = uc.mem_read(w[1] * 16 + w[0], 1)[0]
                self.calls.append((name, *w, (n, *bytes(uc.mem_read(w[1] * 16 + w[0] + 1, n)))))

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
