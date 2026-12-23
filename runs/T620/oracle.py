"""T620: the store of a league result `1B55:2301`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader). Nothing is stubbed: `223F`, `210F`, `20B1` and `232A:01E3` run as listed.
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t620_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SEG, ENTRY = 0x1B55, 0x2301
SP0 = 0xFF00
REGIONS = {'game': 0x4000, 'clubs': 0x5000, 'form': 0x6000, 'table': 0x7000, 'schedule': 0x8000, 'results': 0xA000}
POINTERS = {0xD7D2: 'game', 0xD7C2: 'clubs', 0xDCC0: 'form', 0xD7C6: 'table', 0xD7CA: 'schedule', 0xD7CE: 'results'}


def image():
    out = {}
    for seg in (0x1B55, 0x232A):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(f'seg_{seg:04X}_*.asm'))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        self.seen = set()                       # (segment, offset) of every instruction executed
        for lo, hi in ((0x1B55 * 16 + 0x2000, 0x1B55 * 16 + 0x24FF), (0x232A * 16 + 0x0100, 0x232A * 16 + 0x02FF)):
            uc.hook_add(unicorn.UC_HOOK_CODE, self._seen, begin=lo, end=hi)
        self.uc = uc

    def _seen(self, uc, address, size, _):
        cs = uc.reg_read(X.UC_X86_REG_CS)
        self.seen.add((cs, address - cs * 16))

    def run(self, ds, ss, sp, regions):
        """`ss` is the whole stack segment with the arguments already placed at `sp`; the far return address is pushed here."""
        uc = self.uc
        ds = bytearray(ds)
        for at, name in POINTERS.items():
            ds[at:at + 4] = (0).to_bytes(2, 'little') + REGIONS[name].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, seg in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        uc.mem_write(SS_SEG * 16, bytes(ss))
        for w in (SENTINEL, 0):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(SEG * 16 + ENTRY, SENTINEL * 16, count=100_000)
        r = lambda name: uc.reg_read(getattr(X, 'UC_X86_REG_' + name))
        return {'returned': r('CS') * 16 + r('IP') == SENTINEL * 16, 'popped': r('SP') - sp, 'bp': r('BP'), 'ds_reg': r('DS'),
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'pointers': bytes(ds),
                **{name: bytes(uc.mem_read(seg * 16, 0x10000)) for name, seg in REGIONS.items()}}
