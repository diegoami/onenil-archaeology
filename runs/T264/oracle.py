"""T264: the European Cup group tables page `01EF:487C` (with `47EE`, `44D1` and the key translator `06E8:0000`), run as machine code (as in T256 to T263: rebuilt from the committed listings)

The routines they call that draw or wait are replaced by a `retf` at their entry that Python watches and records: the stored-screen decoder (`232A:052F`), the name printer
(`1B55:0EE3`), the decimal conversion (`232A:07C9`), the right-aligned print (`232A:0283`), the buffer copy (`26C9:0A12`) and the key reader (`232A:099B`). The page routine, the group
table, the row and the key translator run as the listing has them.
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


T256 = _load('t264_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG, SENTINEL_SEG = T256.DS_SEG, T256.SS_SEG, T256.SENTINEL_SEG
KEY, GROUPS, ORDERS, RECORDS = 0xDE88, 0xDCA5, 0xDCAD, 0xDCB6   # the key word; DS:DCA5 + 1 ... 8 the clubs; DS:DCAD + 1 ... 8 the positions; the far pointer to the records
RECORD_SEG, RECORD_OFF = 0x4000, 0x0100
TRAMPOLINE = 0xFE00                            # the harness's `call near; hlt` in the routines' segment
TABLE = (0x02BC, 0x02BE)                       # DS:02BC / 02BD: the first row of group B / of group A
STUBS = {       # name: (segment, offset, the return instruction)
    'screen': (0x232A, 0x052F, b'\xca\x08\x00'),
    'name': (0x1B55, 0x0EE3, b'\xca\x06\x00'),
    'num': (0x232A, 0x07C9, b'\xca\x08\x00'),
    'cell': (0x232A, 0x0283, b'\xca\x08\x00'),
    'copy': (0x26C9, 0x0A12, b'\xca\x0a\x00'),
    'key': (0x232A, 0x099B, b'\xcb'),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x06E8, ['seg_06E8_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x01EF, ['seg_01EF_06.asm', 'seg_01EF_07.asm']))
    return _IMAGE


class Tables:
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
        self.at = {}
        for name, (seg, off, code) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.at[seg * 16 + off] = name
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _w(self, uc, k):
        """The k-th word from the top of the stack above the far return address (k = 0: the last pushed)."""
        return int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4 + 2 * k, 2), 'little')

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        w, ev = (lambda k: self._w(uc, k)), self.events
        if name == 'screen':
            ev.append(('screen', w(2)))                                         # the source's offset (the pushes: the source, the buffer)
        elif name == 'name':
            ev.append(('name', w(2), w(1), w(0)))                               # (club, row, column)
        elif name == 'num':
            ev.append(('num', (w(1) << 16) + w(0)))                             # the long value (dx:ax)
        elif name == 'cell':
            ev.append(('cell', w(3) & 0xFF, w(2)))                              # (row, column): the row is pushed from `al` with a stale high byte
        elif name == 'copy':
            ev.append(('copy',))
        elif name == 'key':
            if not self.keys:
                ev.append(('out of keys',))
                uc.emu_stop()
                return
            uc.mem_write(DS_SEG * 16 + KEY, self.keys.pop(0).to_bytes(2, 'little'))

    def run(self, entry, args, clubs, orders, records, keys=(), base=0, max_steps=3000000):
        """`entry` (segment, offset) of a routine, `args` pushed first to last; `clubs` the 8 bytes at `DS:DCA5 + 1`, `orders` the 8 at `DS:DCAD + 1`, `records` the 12-byte records
        (`records[12 p:12 p + 12]` the record of the position p = 0 ... 8, the far pointer `DS:DCB6` pointing at the position 1; `base` the byte at `DS:DCA5`)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.events, self.keys = [], list(keys)
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        uc.mem_write(ds + GROUPS, bytes([base]) + bytes(clubs))
        uc.mem_write(ds + ORDERS + 1, bytes(orders))
        uc.mem_write(ds + RECORDS, RECORD_OFF.to_bytes(2, 'little') + RECORD_SEG.to_bytes(2, 'little'))
        uc.mem_write(RECORD_SEG * 16 + RECORD_OFF - 12, bytes(records))
        uc.mem_write(ds + KEY, (0).to_bytes(2, 'little'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for word in args:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        assert not any(a in image() for a in range(entry[0] * 16 + TRAMPOLINE, entry[0] * 16 + TRAMPOLINE + 4)), 'the trampoline lies on loaded code'
        rel = (entry[1] - (TRAMPOLINE + 3)) & 0xFFFF
        uc.mem_write(entry[0] * 16 + TRAMPOLINE, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')     # call near entry; hlt (the routines are near: they return into the segment)
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(entry[0] * 16 + TRAMPOLINE, entry[0] * 16 + TRAMPOLINE + 3, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        if self.events and self.events[-1] == ('out of keys',):
            return {'error': 'out of keys', 'events': self.events}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (entry[0], TRAMPOLINE + 3):
            return {'error': 'did not return', 'events': self.events}
        return {'events': self.events, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + 2 * len(args), 'keys_left': len(self.keys)}

    def page(self, flag, clubs, orders, records, keys=(), base=0):
        """`01EF:487C(flag)`: the page of the group tables (a near routine)."""
        return self.run((0x01EF, 0x487C), [flag], clubs, orders, records, keys, base)
