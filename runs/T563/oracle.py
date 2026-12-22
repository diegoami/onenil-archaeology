"""T563: eleven list, message-line, string and file-search routines run as machine code with every routine they call.

The code is rebuilt from the bytes of the committed listings (T256's reader). Nothing is stubbed; DOS is answered (int 21h: set DTA,
find first and next, read), and the calls are recorded.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t563_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SCREEN, DATA = 0x5000, 0x6000
ENTRY = {'0FD7': (0x232A, 0x0FD7), '0555': (0x232A, 0x0555), '1208': (0x232A, 0x1208), '042B': (0x24BC, 0x042B), '0637': (0x24BC, 0x0637),
         '066F': (0x24BC, 0x066F), '11E1': (0x24BC, 0x11E1), 'FIRST': (0x26B8, 0x0000), 'NEXT': (0x26B8, 0x003E), '0B91': (0x26C9, 0x0B91),
         '0E1F': (0x26C9, 0x0E1F)}
SP0 = 0xFF00
PSTR = re.compile(r'^([0-9A-F]{4}) +pstr (.+)$')


def image():
    out = {}
    for seg, pattern in ((0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm'), (0x26B8, 'seg_26B8*.asm')):
        names = sorted(p.name for p in LISTING.CODE.glob(pattern))
        out.update(LISTING.listing_bytes(seg, names))
        for name in names:                             # every `pstr` line again, as a Python literal: the shared reader skips the double-quoted ones
            for line in (LISTING.CODE / name).read_text().splitlines():
                m = PSTR.match(line)
                if m:
                    text = ast.literal_eval(m.group(2)).encode('latin-1')
                    for i, byte in enumerate(bytes([len(text)]) + text):
                        out[seg * 16 + int(m.group(1), 16) + i] = byte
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
        ah = ax >> 8
        if number != 0x21 or ah not in (0x1A, 0x3F, 0x4E, 0x4F):
            raise RuntimeError(f'int {number:02X} ah={ah:02X}')
        if ah == 0x1A:
            self.dta = (r('DS'), r('DX'))
            self.calls.append(['1A', *self.dta])
            return
        if ah == 0x3F:
            self.calls.append(['3F', r('BX'), r('CX'), r('DS'), r('DX')])
        elif ah == 0x4E:
            linear, name = r('DS') * 16 + r('DX'), b''
            while True:
                byte = bytes(uc.mem_read(linear + len(name), 1))
                if byte == b'\0' or len(name) > 200:
                    break
                name += byte
            self.calls.append(['4E', r('CX'), name.hex()])
        else:
            self.calls.append(['4F'])
        answer, carry = self.answer
        uc.reg_write(X.UC_X86_REG_AX, answer)
        uc.reg_write(X.UC_X86_REG_EFLAGS, (r('EFLAGS') & ~1) | carry)
        if ah != 0x3F and not carry and self.found is not None:
            uc.mem_write(self.dta[0] * 16 + self.dta[1] + 0x1E, self.found + b'\0')

    def run(self, routine, ds, screen, data, words, answer=(0, 0), found=None, regs=()):
        uc = self.uc
        self.calls, self.answer, self.found, self.dta = [], answer, found, None
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SCREEN * 16, screen)
        uc.mem_write(DATA * 16, data)
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        sp = SP0
        for w in (*words, SENTINEL, 0):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        seg, off = ENTRY[routine]
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        for name, value in regs:
            uc.reg_write(getattr(X, 'UC_X86_REG_' + name), value)
        uc.emu_start(seg * 16 + off, SENTINEL * 16, count=2_000_000)
        return {'returned': (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) == (SENTINEL, 0),
                'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP), 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'df': (uc.reg_read(X.UC_X86_REG_EFLAGS) >> 10) & 1,
                'calls': self.calls, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'screen': bytes(uc.mem_read(SCREEN * 16, 0x10000)),
                'data': bytes(uc.mem_read(DATA * 16, 0x10000))}
