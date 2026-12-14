"""T258: the Insert key, `1B55:3108`, run as machine code (as in T256 and T257: the code is rebuilt from the committed listings, never from the executable).

`insert(view, last_key)` sets the byte `DS:0D90` (the main screen's middle-box view) and the key byte `DS:DE88`, calls `3108` and
returns the two bytes afterwards (and the stack pointer).
"""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load_t256():
    spec = importlib.util.spec_from_file_location('t258_t256_oracle', ROOT / 'runs/T256/oracle.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T256 = _load_t256()
DS_SEG, SS_SEG, SENTINEL_SEG = T256.DS_SEG, T256.SS_SEG, T256.SENTINEL_SEG
VIEW, KEY = 0x0D90, 0xDE88
ENTRY = (0x1B55, 0x3108)
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm', 'seg_232A_02.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]))
    return _IMAGE


class Insert:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        return uc

    def press(self, view, last_key=0xD, key_high=0, max_steps=100000):
        """Run `3108` with `DS:0D90 = view`, the key word `DS:DE88 = last_key` (+ `key_high` * 256, the byte after it)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        ds = DS_SEG * 16
        uc.mem_write(ds + VIEW, bytes([view]))
        uc.mem_write(ds + KEY, bytes([last_key, key_high]))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for w in (SENTINEL_SEG, 0):             # the far return address (CS, IP): the routine takes no argument
            sp -= 2
            uc.mem_write(stack_lo + sp, w.to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SS, SS_SEG)
        uc.reg_write(X.UC_X86_REG_SP, sp)
        uc.reg_write(X.UC_X86_REG_DS, DS_SEG)
        uc.reg_write(X.UC_X86_REG_ES, DS_SEG)
        uc.reg_write(X.UC_X86_REG_CS, ENTRY[0])
        uc.reg_write(X.UC_X86_REG_BP, 0)
        try:
            uc.emu_start(ENTRY[0] * 16 + ENTRY[1], SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SENTINEL_SEG, 0):
            return {'error': 'did not return'}
        after = bytes(uc.mem_read(ds + KEY, 2))
        return {'view': bytes(uc.mem_read(ds + VIEW, 1))[0], 'key': after[0], 'key_high': after[1], 'sp': uc.reg_read(X.UC_X86_REG_SP)}
