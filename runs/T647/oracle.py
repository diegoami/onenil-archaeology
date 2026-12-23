"""T647 (F642): the league table `01EF:4743` run whole as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended: the far pointer `DS:D7C6` (the table's records),
a hook at `4743`'s frame (the page byte `[bp-1]`), one at `01EF:47C3` (the key as `06E8:0000` hands it back) and the
printer's interrupt. The code is rebuilt from the committed listings; nothing is stubbed. A key is given at the key
reader `24BC:0C17` through the program's own queue; the 80 x 25 cells of the screen `[DS:DD58]` as they stand there are
one capture. When the keys are used up the run stops."""
import importlib.util
import sys
from pathlib import Path

from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t647_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
BASE.REGIONS['table'] = (0xD7C6, 0x7100)
REGIONS = BASE.REGIONS
ROUTINE = '01EF:4743'
FRAME = 0x01EF * 16 + 0x4747            # the instruction after `4743`'s `enter`
MAPPED = 0x01EF * 16 + 0x47C3           # the instruction after `call 06E8:0000`
BASE.FRAMES[FRAME] = 'league'
MAX_STEPS = 40_000_000


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        import unicorn
        self.uc.hook_add(unicorn.UC_HOOK_CODE, self.mapped, None, MAPPED, MAPPED)
        self.uc.hook_add(unicorn.UC_HOOK_INTR, self.interrupt)

    def mapped(self, uc, address, size, _):
        self.handed.append(int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDE88, 2), 'little'))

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
        """`4743`'s own local: the page `[bp-1]`."""
        at = SS_SEG * 16 + ((self.frames['league'] - 1) & 0xFFFF)
        return {'page': uc.mem_read(at, 1)[0]}

    def run(self, routine, words, ds, regions, keys, patches=(), max_steps=MAX_STEPS, near=False):
        self.handed, self.printed = [], 0
        out = super().run(routine, words, ds, regions, keys, patches=patches, near=near, max_steps=max_steps)
        out['handed'], out['printed'] = self.handed, self.printed
        return out
