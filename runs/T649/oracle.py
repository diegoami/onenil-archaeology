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


# the page drawers the cup screen calls (F256): the address, whether the call is far, where the kind lies above SP
DRAWERS = {0x06E8 * 16 + 0x15E2: ('first', 6), 0x06E8 * 16 + 0x1615: ('first', 6), 0x06E8 * 16 + 0x1B31: ('second', 6),
           0x01EF * 16 + 0x487C: ('tables', None)}
PAGE_OF_KIND = {3: 1, 4: 3, 8: 5, 7: 7, 6: 9}          # the first page of each cup


class Machine(BASE.Machine):
    track = True

    def __init__(self):
        import unicorn
        if not self.track:                  # the base adds a hook on every write into the screen buffers
            real = unicorn.Uc.hook_add
            unicorn.Uc.hook_add = lambda uc, kind, *a, **k: None if kind == unicorn.UC_HOOK_MEM_WRITE else real(uc, kind, *a, **k)
            try:
                super().__init__()
            finally:
                unicorn.Uc.hook_add = real
        else:
            super().__init__()
        self.decoded, self.pages = set(), []
        for address in DRAWERS:
            self.uc.hook_add(unicorn.UC_HOOK_CODE, self.drawer, DRAWERS[address], address, address)

    def drawer(self, uc, address, size, found):
        """A page drawer is entered: the page it draws (1 ... 11)."""
        from unicorn import x86_const as X
        name, at = found
        if name == 'tables':
            self.pages.append(11)
            return
        sp = uc.reg_read(X.UC_X86_REG_SP)
        kind = uc.mem_read(SS_SEG * 16 + sp + at, 1)[0]
        self.pages.append(PAGE_OF_KIND[kind] + (name == 'second'))

    def run(self, *args, **kwargs):
        self.pages = []
        return super().run(*args, **kwargs)

    def write(self, uc, access, address, size, value, data):
        from unicorn import x86_const as X
        if DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def cursor(self, uc):
        """What the cup screen holds besides the grid: the game week (byte 0 of the game record)."""
        return {'week': uc.mem_read(REGIONS['game'][1] * 16, 1)[0]}


class KeyMachine(Machine):
    """The same machine for the key rules alone: it keeps no cell's origin and takes no capture, it only gives the
    keys and notes the page drawers."""

    track = False

    def write(self, uc, access, address, size, value, data):
        pass

    def key_read(self, uc, address, size, _):
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))
        self.shots.append(None)
