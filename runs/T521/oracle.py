"""T521: the player panel's routines run as machine code (`0AB9:8973`, `8B0B`, `1998:0B9E`, `1B55:4C4A`, `4D0C`, `4DC2`).

The code is rebuilt from the bytes of the committed listings (T256's reader); every callee runs as listed, nothing is stubbed.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t521_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
CLUBS, P8, P15, SCREEN, NAMES = 0x5000, 0x6000, 0x7000, 0x8000, 0xA000
REGIONS = {'clubs': CLUBS, 'p8': P8, 'p15': P15, 'screen': SCREEN, 'names': NAMES}
POINTERS = {0xD7C2: ('clubs', 0), 0xD7BA: ('p8', 0), 0xD7BE: ('p15', 0), 0xDD5C: ('screen', 0), 0xD7A6: ('names', 0), 0xD7A2: ('names', 0x2000)}
ENTRY = {'8973': (0x0AB9, 0x8973), '8B0B': (0x0AB9, 0x8B0B), '0B9E': (0x1998, 0x0B9E), '4C4A': (0x1B55, 0x4C4A), '4D0C': (0x1B55, 0x4D0C), '4DC2': (0x1B55, 0x4DC2)}
NEAR = {'8973', '8B0B'}
SP0 = 0xFF00
PSTR = re.compile(r'^([0-9A-F]{4}) +pstr (.+)$')


def image():
    out = {}
    for seg, pattern in ((0x0AB9, 'seg_0AB9_*.asm'), (0x1998, 'seg_1998_*.asm'), (0x1B55, 'seg_1B55_*.asm'), (0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'),
                         (0x26C9, 'seg_26C9_*.asm')):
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
        self.uc = uc

    def run(self, routine, ds, regions, words):
        """`ds`: 64 KiB; `regions`: {name: 64 KiB}; `words`: the words pushed, first first."""
        uc = self.uc
        ds = bytearray(ds)
        for at, (region, offset) in POINTERS.items():
            ds[at:at + 4] = offset.to_bytes(2, 'little') + REGIONS[region].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, seg in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        sp = SP0
        seg, off = ENTRY[routine]
        ret = (SENTINEL, 0) if routine not in NEAR else (0,)
        for w in (*words, *ret):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        if routine in NEAR:                                        # a near call returns to an offset of its own segment: a `hlt` there
            hole = 0xFFF0
            uc.mem_write(seg * 16 + hole, b'\xf4')
            uc.mem_write(SS_SEG * 16 + sp, hole.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        until = seg * 16 + 0xFFF0 if routine in NEAR else SENTINEL * 16
        uc.emu_start(seg * 16 + off, until, count=3_000_000)
        ip, cs = uc.reg_read(X.UC_X86_REG_IP), uc.reg_read(X.UC_X86_REG_CS)
        return {'returned': cs * 16 + ip == until, 'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP),
                'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'ax': uc.reg_read(X.UC_X86_REG_AX), 'df': (uc.reg_read(X.UC_X86_REG_EFLAGS) >> 10) & 1, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'pointers': bytes(ds), **{name: bytes(uc.mem_read(seg_ * 16, 0x10000)) for name, seg_ in REGIONS.items()}}
