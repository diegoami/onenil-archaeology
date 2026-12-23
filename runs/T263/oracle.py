"""T263: the cups' second pages `06E8:1B31` (with `188E`, `192D`, `1AAA`, `1746`, `16EF`, `1650`, `19F3` and `1B55:1798`), run as machine code (as in T256 to T262: rebuilt from the committed listings).

The routines they call that draw or wait are replaced by a `retf` at their entry that Python watches and records: the buffer fill (`232A:0507`), the
title's text (`1B55:12B1`, `232A:041B`), the match line of a tie (`1B55:167D`), the second-leg line (`1B55:18BB`), the stored-screen decoder (`232A:052F`),
the buffer copy (`26C9:0A12`) and the key reader (`232A:099B`). The page routines, the round box, the tie line, the neutral-venue fix-up, the group rounds, `1798` and the key translator `06E8:0000` run as the listing has them.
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


T256 = _load('t263_t256_oracle', ROOT / 'runs/T256/oracle.py')
T257 = _load('t263_t257_oracle', ROOT / 'runs/T257/oracle.py')
DS_SEG, SS_SEG, SENTINEL_SEG = T256.DS_SEG, T256.SS_SEG, T256.SENTINEL_SEG
KEY, ORDER, GROUPS = 0xDE88, 0xD7D5, 0xDCA5          # the key word; the table of the clubs' order, DS:D7D5 + 1 ... 176
CLUBS = 176
TABLES = [(0x033C, 0x0358), (0xA25B, 0xA2A7)]
STUBS = {       # name: (segment, offset, the return instruction)
    'clear': (0x232A, 0x0507, b'\xca\x0e\x00'),
    'label': (0x1B55, 0x12B1, b'\xca\x04\x00'),
    'text': (0x232A, 0x041B, b'\xca\x0e\x00'),
    'line': (0x1B55, 0x167D, b'\xca\x08\x00'),
    'second': (0x1B55, 0x18BB, b'\xca\x0c\x00'),
    'copy': (0x26C9, 0x0A12, b'\xca\x0a\x00'),
    'screen': (0x232A, 0x052F, b'\xca\x08\x00'),
    'key': (0x232A, 0x099B, b'\xcb'),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x06E8, [f'seg_06E8_{i:02d}.asm' for i in range(1, 4)]))
        _IMAGE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
    return _IMAGE


class Rounds:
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
        for address in self.at:                             # at the stubs' entries only (a hook on every instruction is slow)
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        return uc

    def _w(self, uc, k):
        """The k-th word from the top of the stack above the far return address (k = 0: the last pushed)."""
        return int.from_bytes(uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4 + 2 * k, 2), 'little')

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        w, ev = (lambda k: self._w(uc, k)), self.events
        if name == 'clear':
            ev.append(('clear', w(6), w(5), w(4), w(3), w(2)))                  # the pushes in order: 0, 1, 0x50, 1, 0x18
        elif name == 'label':
            ev.append(('label', w(1) & 0xFF, w(0) & 0xFF))                      # (kind, week): `mov al, ..; push ax` leaves the high byte stale, the low byte is the argument
        elif name == 'text':
            ev.append(('text', w(6), w(3) & 0xFF, w(2) & 0xFF))                 # (attribute, row, column): the row and the column are pushed from `al` with a stale high byte
        elif name == 'line':
            ev.append(('line', w(3), w(2), w(1), w(0)))                         # (club, week, row, column)
        elif name == 'second':
            row = int.from_bytes(uc.mem_read(w(2) * 16 + w(1), 2), 'little')    # the row is passed by pointer (ss:off)
            ev.append(('second', w(5), w(4), w(3), row, w(0)))                  # (club, week, flag, row, column)
        elif name == 'copy':
            ev.append(('copy',))
        elif name == 'screen':
            ev.append(('screen', w(2)))                                         # the source's offset
        elif name == 'key':
            if not self.keys:
                ev.append(('out of keys',))
                uc.emu_stop()
                return
            uc.mem_write(DS_SEG * 16 + KEY, self.keys.pop(0).to_bytes(2, 'little'))

    def run(self, entry, args, order, calendar, keys=(), week=0, flag_02d6=0, groups=(), max_steps=3000000):
        """`entry` (segment, offset) of a far routine, `args` pushed first to last; `order` the 176 clubs of `DS:D7D5`; `calendar` {(club, week): (kind, opponent, status)}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.events, self.keys = [], list(keys)
        ds = DS_SEG * 16
        uc.mem_write(ds + T257.POINTERS['calendar'], T257.CAL_OFF.to_bytes(2, 'little') + T257.CAL_SEG.to_bytes(2, 'little'))
        cal = bytearray(CLUBS * 174)
        for (c, wk), entry3 in calendar.items():
            base = 174 * (c - 1) + 3 * (wk - 1)
            cal[base:base + 3] = bytes(entry3)
        uc.mem_write(T257.CAL_SEG * 16 + T257.CAL_OFF, bytes(cal))
        uc.mem_write(ds + ORDER + 1, bytes(order))
        for lo, hi in TABLES:
            uc.mem_write(ds + lo, T256.data_bytes(lo, hi))              # the tables of the data image: the rounds' weeks and boxes, the groups' weeks, the classes of the weeks
        uc.mem_write(ds + 0x02D6, bytes([flag_02d6]))
        uc.mem_write(ds + GROUPS + 1, bytes(groups) + bytes(8 - len(groups)))     # DS:DCA5 + 1 ...: the clubs of the groups
        uc.mem_write(T257.GAME_SEG * 16 + T257.GAME_OFF, bytes([week]) + bytes(15))
        uc.mem_write(ds + T257.POINTERS['game'], T257.GAME_OFF.to_bytes(2, 'little') + T257.GAME_SEG.to_bytes(2, 'little'))
        uc.mem_write(ds + KEY, (0).to_bytes(2, 'little'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = 0xFFF0
        for word in list(args) + [SENTINEL_SEG, 0]:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, entry[0]), (X.UC_X86_REG_BP, 0)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(entry[0] * 16 + entry[1], SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        if self.events and self.events[-1] == ('out of keys',):
            return {'error': 'out of keys', 'events': self.events}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SENTINEL_SEG, 0):
            return {'error': 'did not return', 'events': self.events}
        return {'events': self.events, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'keys_left': len(self.keys),
                'calendar': bytes(uc.mem_read(T257.CAL_SEG * 16 + T257.CAL_OFF, CLUBS * 174))}

    def second_page(self, kind, flag, order, calendar, keys=(), **state):
        """`06E8:1B31(kind, flag)`: the second page of a cup (the pages of the kinds 3 and 4 by `188E`, 6 by `1AAA`, the others by `192D`)."""
        return self.run((0x06E8, 0x1B31), [kind, flag], order, calendar, keys, **state)
