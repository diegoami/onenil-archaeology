"""T490: `24BC:141F` and `26C9:092C`, run as machine code.

The code is rebuilt from the bytes of the committed listings (as in T256, whose reader this uses); the three string routines
of `26C9` that `141F` calls run as they are listed, and only DOS is answered: int 21h AH=19h (the current drive) and AH=47h
(the current directory of a drive).
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t490_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
DEST = 0xC000           # where the result string goes (DS:C000)
ENTRY = {'141F': (0x24BC, 0x141F), '092C': (0x26C9, 0x092C)}
SP0 = 0xFF00


def image():
    out = LISTING.listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)])
    out.update(LISTING.listing_bytes(0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)]))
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
        ax = uc.reg_read(X.UC_X86_REG_AX)
        flags = uc.reg_read(X.UC_X86_REG_EFLAGS)
        if number != 0x21 or ax >> 8 not in (0x19, 0x47):
            raise RuntimeError(f'int {number:02X} ah={ax >> 8:02X}')
        if ax >> 8 == 0x19:
            self.calls.append(('19',))
            uc.reg_write(X.UC_X86_REG_AX, (ax & 0xFF00) | self.drive)
            return
        ds, si = uc.reg_read(X.UC_X86_REG_DS), uc.reg_read(X.UC_X86_REG_SI)
        self.calls.append(('47', uc.reg_read(X.UC_X86_REG_DX) & 0xFF))
        if self.path is None:
            uc.reg_write(X.UC_X86_REG_AX, 15)
            uc.reg_write(X.UC_X86_REG_EFLAGS, flags | 1)
        else:
            uc.mem_write(ds * 16 + si, self.path + b'\0')
            uc.reg_write(X.UC_X86_REG_AX, 0x100)
            uc.reg_write(X.UC_X86_REG_EFLAGS, flags & ~1)

    def run(self, routine, path, current, drive=0, maxlen=0x44, fill=0):
        """`path`: what DOS answers to AH=47h (None: it fails); `current`: what it answers to AH=19h; `drive`, `maxlen`: the
        arguments of `092C` (`141F` takes none); `fill`: the byte the stack and the destination hold before."""
        uc = self.uc
        self.path, self.drive, self.calls = path, current, []
        uc.mem_write(SS_SEG * 16, bytes([fill]) * 0x10000)
        uc.mem_write(DS_SEG * 16 + DEST, bytes([fill]) * 0x200)
        words = [drive, DS_SEG, DEST, maxlen, SENTINEL, 0] if routine == '092C' else [DS_SEG, DEST, SENTINEL, 0]
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        seg, off = ENTRY[routine]
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(seg * 16 + off, SENTINEL * 16, count=2_000_000)
        dest = bytes(uc.mem_read(DS_SEG * 16 + DEST, 0x200))
        return {'returned': (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) == (SENTINEL, 0),
                'string': dest[1:1 + dest[0]], 'past': dest[1 + dest[0]:], 'calls': self.calls,
                'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'ds': uc.reg_read(X.UC_X86_REG_DS), 'bp': uc.reg_read(X.UC_X86_REG_BP)}
