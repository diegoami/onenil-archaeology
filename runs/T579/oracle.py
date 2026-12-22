"""T579: the weekly finance `06E8:067E` and its steps, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader); every callee runs as listed except the statement
screen `1B55:38EF`, which is recorded.
"""
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t579_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
REGIONS = {'game': 0x4000, 'money': 0x5000, 'clubs': 0x6000, 'p15': 0x7000, 'schedule': 0x8000, 'results': 0xA000, 'staff': 0xB000, 'seed': 0xC000, 'p8': 0xD000}
POINTERS = {0xD7D2: 'game', 0xDCC4: 'money', 0xD7C2: 'clubs', 0xD7BE: 'p15', 0xD7CA: 'schedule', 0xD7CE: 'results', 0xDCC8: 'staff', 0xDE84: 'seed', 0xD7BA: 'p8'}
ENTRY = {'067E': (0x067E, 'far'), '0030': (0x0030, 'near'), '021A': (0x021A, 'near'), '0278': (0x0278, 'near'), '0380': (0x0380, 'near'), '04DB': (0x04DB, 'near'),
         '051B': (0x051B, 'near'), '0596': (0x0596, 'near')}
STATEMENT = (0x1B55, 0x38EF)
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x06E8, 'seg_06E8_*.asm'), (0x1B55, 'seg_1B55_*.asm'), (0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm')):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(pattern))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        at = STATEMENT[0] * 16 + STATEMENT[1]
        uc.mem_write(at, b'\xcb')                  # retf
        uc.hook_add(unicorn.UC_HOOK_CODE, self._statement, begin=at, end=at)
        self.uc = uc

    def _statement(self, uc, address, size, _):
        self.calls.append(['38EF', uc.mem_read(REGIONS['game'] * 16 + 4, 1)[0]])

    def run(self, routine, ds, regions, words):
        uc = self.uc
        self.calls = []
        ds = bytearray(ds)
        for at, name in POINTERS.items():
            ds[at:at + 4] = (0).to_bytes(2, 'little') + REGIONS[name].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, seg in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        off, kind = ENTRY[routine]
        sp = SP0
        for w in (*words, *((HOLE,) if kind == 'near' else (SENTINEL, 0))):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, 0x06E8), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        until = 0x06E8 * 16 + HOLE if kind == 'near' else SENTINEL * 16
        uc.emu_start(0x06E8 * 16 + off, until, count=3_000_000)
        r = lambda name: uc.reg_read(getattr(X, 'UC_X86_REG_' + name))
        return {'returned': r('CS') * 16 + r('IP') == until, 'popped': r('SP') - sp, 'bp': r('BP'), 'ds_reg': r('DS'), 'ax': r('AX'), 'dx': r('DX'), 'calls': self.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'pointers': bytes(ds),
                **{name: bytes(uc.mem_read(seg * 16, 0x10000)) for name, seg in REGIONS.items()}}
