"""T648 (F643): the cash-flow screen `1B55:38EF` run whole as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended: the far pointer `DS:DCD4` (the managers' initials), a hook at the purchase routine `2B43`'s frame (the number of thousands of seats
`[bp-6]`) and the printer's two interrupts. The code is rebuilt from the committed listings; nothing is stubbed. A key is given at the key reader `24BC:0C17` through the program's own queue; the 80 x 25 cells of the
screen `[DS:DD58]` as they stand there are one capture. When the keys are used up the run stops."""
import importlib.util
import sys
from pathlib import Path

from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t648_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
BASE.REGIONS['initials'] = (0xDCD4, 0x7100)
REGIONS = BASE.REGIONS
ROUTINE = '1B55:38EF'
BUY_FRAME = 0x1B55 * 16 + 0x2B47        # the instruction after `2B43`'s `enter`
BASE.FRAMES[BUY_FRAME] = 'buy'
MAX_STEPS = 40_000_000


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        import unicorn
        self.uc.hook_add(unicorn.UC_HOOK_INTR, self.interrupt)

    def interrupt(self, uc, number, _):
        """`INT 17h` (the printer's state): not busy and selected. `INT 21h`, function 40h (the print is written to the
        printer's file): all the bytes are taken and counted."""
        ax = uc.reg_read(X.UC_X86_REG_AX)
        if number == 0x17:
            uc.reg_write(X.UC_X86_REG_AX, 0x90 << 8)
        elif number == 0x21 and ax >> 8 == 0x40:
            size = uc.reg_read(X.UC_X86_REG_CX)
            self.printed += size
            uc.reg_write(X.UC_X86_REG_AX, size)
            uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) & ~1)
        elif number not in (0x10, 0x33):
            raise RuntimeError(f'interrupt {number:02X}, AX {ax:04X}')

    def cursor(self, uc):
        """`2B43`'s own local: the thousands of seats offered, `[bp-6]`, once it has been entered."""
        if 'buy' not in self.frames:
            return {}
        return {'count': uc.mem_read(SS_SEG * 16 + ((self.frames['buy'] - 6) & 0xFFFF), 1)[0]}

    def run(self, routine, words, ds, regions, keys, patches=(), max_steps=MAX_STEPS, near=False):
        """as the base, and: the finance region, the data segment and the screen as they are left"""
        self.printed = 0
        out = super().run(routine, words, ds, regions, keys, patches=patches, near=near, max_steps=max_steps)
        base = REGIONS['screen'][1] * 16
        out['printed'] = self.printed
        out['finance'] = bytes(self.uc.mem_read(REGIONS['money'][1] * 16, SIZE))
        out['final'] = {'screen': bytes(self.uc.mem_read(base, 4000)), 'origin': [self.origin.get(base + k) for k in range(4000)]}
        return out
