"""T649 (F644): the cup screens run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and given the far pointers the cup screens read besides its
own: the calendar `DS:D7CA`, the score bytes `DS:D7CE` and the group records `DS:DCB6`. The code is rebuilt from the
committed listings; nothing is stubbed. The screens are read at every key the routine takes."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t649_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split, DECODER = BASE.LISTING, BASE.walk_block, BASE.split, BASE.DECODER
# the calendar is 174 bytes a club for 176 clubs, longer than the other regions: it ends below the stack's segment
CALENDAR_SIZE = 174 * 176
BASE.REGIONS.update({'scores': (0xD7CE, 0x7100), 'records': (0xDCB6, 0x7500), 'cal': (0xD7CA, 0x8000)})
REGIONS = BASE.REGIONS
assert REGIONS['cal'][1] * 16 + CALENDAR_SIZE <= SS_SEG * 16


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        self.decoded = set()

    def write(self, uc, access, address, size, value, data):
        from unicorn import x86_const as X
        if DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def cursor(self, uc):
        """What the cup screen holds besides the grid: the game week (byte 0 of the game record)."""
        return {'week': uc.mem_read(REGIONS['game'][1] * 16, 1)[0]}
