"""T650 (F645): the season's end screens run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and given the far pointer of the history block `DS:DCBC`. The
code is rebuilt from the committed listings. The drawing is run whole; where the list of past seasons calls the viewer
(`0006:14E2`), which reads and writes files, the call is noted with the file name it is given and returned from."""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t650_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split, DECODER = BASE.LISTING, BASE.walk_block, BASE.split, BASE.DECODER
BASE.REGIONS.update({'history': (0xDCBC, 0x7100)})
REGIONS = BASE.REGIONS
VIEWER = 0x0006 * 16 + 0x14E2


class Machine(BASE.Machine):
    track = True

    def __init__(self):
        if self.track:
            super().__init__()
        else:                               # the base adds a hook on every write into the screen buffers
            real = unicorn.Uc.hook_add
            unicorn.Uc.hook_add = lambda uc, kind, *a, **k: (None if kind == unicorn.UC_HOOK_MEM_WRITE
                                                             else real(uc, kind, *a, **k))
            try:
                super().__init__()
            finally:
                unicorn.Uc.hook_add = real
        self.decoded, self.opened, self.given = set(), [], 0
        self.uc.hook_add(unicorn.UC_HOOK_CODE, self.viewer, None, VIEWER, VIEWER)

    def viewer(self, uc, address, size, _):
        """The viewer is called (a near call with a far pointer to the file name): note it and return."""
        sp = uc.reg_read(X.UC_X86_REG_SP)
        word = lambda at: int.from_bytes(uc.mem_read(SS_SEG * 16 + at, 2), 'little')
        name = word(sp + 4) * 16 + word(sp + 2)
        length = uc.mem_read(name, 1)[0]
        self.opened.append((self.given, bytes(uc.mem_read(name + 1, length)).decode('latin-1')))
        uc.reg_write(X.UC_X86_REG_IP, word(sp))
        uc.reg_write(X.UC_X86_REG_SP, sp + 6)

    def key_read(self, uc, address, size, _):
        if self.keys:
            self.given += 1
        super().key_read(uc, address, size, _)

    def write(self, uc, access, address, size, value, data):
        if DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def cursor(self, uc):
        return {}

    def run(self, *args, **kwargs):
        self.opened, self.given = [], 0
        out = super().run(*args, **kwargs)
        base = REGIONS['screen'][1] * 16
        out['after'] = (bytes(self.uc.mem_read(base, 4000)), [self.origin.get(base + k) for k in range(4000)])
        return out


class KeyMachine(Machine):
    """The same machine for the key rules alone: no cell's origin, and of each screen only its first row."""
    track = False

    def key_read(self, uc, address, size, _):
        if not self.keys:
            uc.emu_stop()
            return
        self.shots.append({'screen': bytes(uc.mem_read(REGIONS['screen'][1] * 16, 160))})
        self.given += 1
        key = self.keys.pop(0)
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))

    def run(self, *args, **kwargs):
        self.opened, self.given = [], 0
        return BASE.Machine.run(self, *args, **kwargs)
