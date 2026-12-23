"""T643 (F638): the match view's drawing routines run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended with the far pointers the match view uses: the
buffer `DS:D092` (the view as built at the start), the saved screen `DS:DD60` (`DS:D096` names it too, `ED8F`), the
calendar `DS:D7CA` and the options `DS:D0C0`. `DS:D08A`/`D09A` name the screen, `DS:D08E` the back buffer (`ED8F`).
The code is rebuilt from the committed listings and nothing is stubbed.

The cells' origin: the pitch puts a background cell back through a register (`mov cx, [DS:D092 cell]`, then a store),
which T629's copy tracking does not see. A word stored into the screen that equals the word of `DS:D092` at the same
offset takes that word's origin, so that a cell of a stored screen is never taken for a printed one."""
import importlib.util
import sys
from pathlib import Path

from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load('t643_t629_oracle', ROOT / 'runs/T629/oracle.py')
DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
BASE.REGIONS.update({'saved': (0xDD60, 0x7100), 'base': (0xD092, 0x7500), 'cal': (0xD7CA, 0x7900),
                     'options': (0xD0C0, 0x7D00)})
REGIONS = BASE.REGIONS
ALIASES = {0xD08A: 'screen', 0xD09A: 'screen', 0xD08E: 'back', 0xD096: 'saved'}
SCREEN, BACKGROUND, SAVED, BACK = (REGIONS[n][1] * 16 for n in ('screen', 'base', 'saved', 'back'))


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        import unicorn
        uc = self.uc
        uc.hook_add(unicorn.UC_HOOK_INTR, lambda uc, n, _: None)          # `INT 10h`/`33h`: screen mode, mouse
        for base in (BACKGROUND, SAVED):
            self.tracked.append((base, SIZE))
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + SIZE - 1)

    def write(self, uc, access, address, size, value, data):
        super().write(uc, access, address, size, value, data)
        if size == 2 and SCREEN <= address < SCREEN + 4000:
            source = BACKGROUND + address - SCREEN
            if int.from_bytes(uc.mem_read(source, 2), 'little') == value & 0xFFFF:
                for k in range(2):
                    origin = self.origin.get(source + k)
                    if origin is None:
                        self.origin.pop(address + k, None)
                    else:
                        self.origin[address + k] = origin

    def start(self, ds, regions, patches=()):
        """Load the code, the data segment and the regions; the calls that follow keep what each leaves."""
        uc = self.uc
        for address, data in self.runs:
            uc.mem_write(address, bytes(data))
        uc.mem_write(BASE.SENTINEL * 16, b'\xf4')
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        for name, (_, seg) in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        for address, data in patches:
            uc.mem_write(address, bytes(data))
        self.origin, self.frames, self.block, self.keys, self.shots = {}, {}, None, [], []

    def call(self, routine, words=(), near=False, max_steps=4_000_000):
        """One call of `routine` ('SSSS:OOOO') with `words` pushed in order, on the memory as it stands."""
        uc = self.uc
        seg, off = (int(part, 16) for part in routine.split(':'))
        sp = BASE.SP0
        for word in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        if near:
            stop = seg * 16 + 0xFFF0
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (0xFFF0).to_bytes(2, 'little'))
        else:
            stop = BASE.SENTINEL * 16
            sp -= 4
            uc.mem_write(SS_SEG * 16 + sp, bytes(2) + BASE.SENTINEL.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234),
                           (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(seg * 16 + off, stop, count=max_steps)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        if at != stop:
            raise RuntimeError(f'{routine} did not return: at {at:05X}')

    def read(self, address, n):
        return bytes(self.uc.mem_read(address, n))

    def poke(self, address, data):
        self.uc.mem_write(address, bytes(data))

    def origins(self, base):
        return [self.origin.get(base + k) for k in range(4000)]

    def capture(self, base=SCREEN):
        """The 80 x 25 cells of a buffer as `split` keeps them (mask, printed cells, stored screens by offset)."""
        return split(self.read(base, 4000), self.origins(base))
