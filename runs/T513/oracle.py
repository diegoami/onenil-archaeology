"""T513: `1B55:6284` and `1B55:56E7`, run as machine code with every routine they call.

The code is rebuilt from the bytes of the committed listings (T256's reader); nothing is stubbed. The harness places the club,
player and seed regions, points the data segment's far pointers at them and runs the routine.
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t513_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SEGS = {'clubs': 0x5000, 'p8': 0x6000, 'p15': 0x7000, 'seed': 0x8000}
SIZES = {'clubs': 0x3000, 'p8': 0x8000, 'p15': 0xF000, 'seed': 2}
POINTERS = {'clubs': 0xD7C2, 'p8': 0xD7BA, 'p15': 0xD7BE, 'seed': 0xDE84}
ENTRY = {'6284': 0x6284, '56E7': 0x56E7}
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x1B55, 'seg_1B55_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x232A, 'seg_232A_*.asm')):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(pattern))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        self.uc = uc

    def run(self, routine, ds, regions, args):
        """`ds`: the 64 KiB data segment (the pointers are set here); `regions`: {name: bytes}; `args`: the words pushed."""
        uc = self.uc
        ds = bytearray(ds)
        for name, at in POINTERS.items():
            ds[at:at + 4] = (0).to_bytes(2, 'little') + SEGS[name].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, seg in SEGS.items():
            uc.mem_write(seg * 16, bytes(regions[name]))
        sp = SP0
        for w in (*args, SENTINEL, 0):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, 0x1B55), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(0x1B55 * 16 + ENTRY[routine], SENTINEL * 16, count=200_000_000)
        return {'returned': (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) == (SENTINEL, 0),
                'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP), 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'ds_changed': bytes(uc.mem_read(DS_SEG * 16, 0x10000)) != bytes(ds),
                **{name: bytes(uc.mem_read(seg * 16, SIZES[name])) for name, seg in SEGS.items()}}
