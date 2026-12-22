"""T551: nine `232A` screen, key and file-write routines run as machine code with every routine they call.

The code is rebuilt from the bytes of the committed listings (T256's reader). Nothing is stubbed; only DOS is answered (int 21h
AH=40h, write to a handle, reached through `26B8:00A7`), and the call is recorded.
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t551_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SCREEN, DATA = 0x5000, 0x6000
ENTRY = {'0EC4': 0x0EC4, '0283': 0x0283, '030C': 0x030C, '06E5': 0x06E5, '0795': 0x0795, '0F8B': 0x0F8B, '0507': 0x0507, '0783': 0x0783, '11E3': 0x11E3}
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm'), (0x26B8, 'seg_26B8*.asm')):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(pattern))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_INTR, self._int)
        self.uc = uc

    def _int(self, uc, number, _):
        r = lambda name: uc.reg_read(getattr(X, 'UC_X86_REG_' + name))
        ax = r('AX')
        if number != 0x21 or ax >> 8 != 0x40:
            raise RuntimeError(f'int {number:02X} ah={ax >> 8:02X}')
        self.calls.append([0x40, r('BX'), r('CX'), r('DS'), r('DX')])
        answer, carry = self.answer
        uc.reg_write(X.UC_X86_REG_AX, answer)
        uc.reg_write(X.UC_X86_REG_EFLAGS, (r('EFLAGS') & ~1) | carry)

    def run(self, routine, ds, screen, data, words, answer=(0, 0)):
        uc = self.uc
        self.calls, self.answer = [], answer
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SCREEN * 16, screen)
        uc.mem_write(DATA * 16, data)
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        sp = SP0
        for w in (*words, SENTINEL, 0):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, 0x232A), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(0x232A * 16 + ENTRY[routine], SENTINEL * 16, count=2_000_000)
        return {'returned': (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) == (SENTINEL, 0),
                'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP), 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'df': (uc.reg_read(X.UC_X86_REG_EFLAGS) >> 10) & 1, 'calls': self.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'screen': bytes(uc.mem_read(SCREEN * 16, 0x10000)),
                'data': bytes(uc.mem_read(DATA * 16, 0x10000))}
