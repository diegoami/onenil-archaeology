"""T547: the stored-screen call, the key read, the text printers, the number string and the selection bar, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader). Every callee runs as listed; the one stub is
`24BC:126D` (the printer status through the BIOS), which is recorded and answered "not ready".
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t547_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SCREEN, DATA = 0x5000, 0x6000           # a screen segment, and a segment for pictures and strings
ENTRY = {'052F': 0x052F, '099B': 0x099B, '041B': 0x041B, '07C9': 0x07C9, '039D': 0x039D, '0203': 0x0203}
STATUS = (0x24BC, 0x126D)
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm')):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(pattern))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        uc.mem_write(STATUS[0] * 16 + STATUS[1], b'\xb0\x00\xcb')       # mov al, 0; retf
        at = STATUS[0] * 16 + STATUS[1]
        uc.hook_add(unicorn.UC_HOOK_CODE, self._status, begin=at, end=at)
        self.uc = uc

    def _status(self, uc, address, size, _):
        self.calls.append('126D')

    def run(self, routine, ds, screen, data, words):
        """`ds`, `screen`, `data`: 64 KiB each; `words`: the words pushed, first first."""
        uc = self.uc
        self.calls = []
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SCREEN * 16, screen)
        uc.mem_write(DATA * 16, data)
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
                'calls': self.calls, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'screen': bytes(uc.mem_read(SCREEN * 16, 0x10000)),
                'data': bytes(uc.mem_read(DATA * 16, 0x10000))}
