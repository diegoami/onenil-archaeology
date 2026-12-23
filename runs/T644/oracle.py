"""T644 (F639): the tactics screen and the screens around it run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended: the far pointers of the data segment the team
screen in play reads (the saved-screen buffers `DS:D092` and `DS:DD60`, the calendar `DS:D7CA`, the tick counter
`DS:DE26`), their writes tracked for the cells' origin, and the interrupts of the screen print (`INT 17h`: the
printer's status; `INT 21h` 40h: the write to the printer, whose bytes are counted and dropped). The code is rebuilt
from the committed listings; nothing is stubbed."""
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


BASE = _load('t644_t629_oracle', ROOT / 'runs/T629/oracle.py')
DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
BASE.REGIONS.update({'saved': (0xDD60, 0x7100), 'base': (0xD092, 0x7500), 'cal': (0xD7CA, 0x7900),
                     'ticks': (0xDE26, 0x7D00)})
REGIONS = BASE.REGIONS
# pointers that name a buffer another pointer also names
ALIASES = {0xD08A: 'screen', 0xD09A: 'screen', 0xD08E: 'back', 0xD096: 'saved'}
TACTICS = 0x0AB9 * 16 + 0x966F                          # the tactics screen's entry


class Machine(BASE.Machine):
    printer = 0x90                # the printer's status byte as `INT 17h` answers it (not busy and selected)
    printed = 0                   # bytes written to the printer
    write_fails = False           # the write to the printer answers with an error
    clubs = (3, 5)

    def __init__(self):
        super().__init__()
        import unicorn
        self.uc.hook_add(unicorn.UC_HOOK_INTR, self.interrupt)
        self.uc.hook_add(unicorn.UC_HOOK_CODE, self.opened, None, TACTICS, TACTICS)
        self.decoded, self.entries, self.given = set(), [], 0
        for name in ('saved', 'base'):
            base = REGIONS[name][1] * 16
            self.tracked.append((base, SIZE))
            self.uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + SIZE - 1)

    def run(self, *args, **kwargs):
        self.entries, self.given, self.printed = [], 0, 0
        return super().run(*args, **kwargs)

    def opened(self, uc, address, size, _):
        """The tactics screen is entered: (the keys given so far, the club it was given)."""
        sp = uc.reg_read(X.UC_X86_REG_SP)
        self.entries.append((self.given, int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 4, 2), 'little')))

    def write(self, uc, access, address, size, value, data):
        if BASE.DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= BASE.DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def cursor(self, uc):
        """The cursors as they stand: the tactics screen's row `DS:0BEE`, the main menu's row `DS:00E0`, the main
        screen's view `DS:0D90`, the tactics byte `+39h` of each of the two made-up clubs, and the team screen's item and side (locals of `D5D6`)."""
        byte = lambda at: uc.mem_read(at, 1)[0]
        clubs = REGIONS['clubs'][1] * 16
        out = {'row': byte(DS_SEG * 16 + 0x0BEE), 'main': byte(DS_SEG * 16 + 0x00E0), 'view': byte(DS_SEG * 16 + 0x0D90),
               'tactics': [byte(clubs + 62 * (club - 1) + 0x39) for club in self.clubs]}
        if 'menu' in self.frames:
            local = lambda off: byte(SS_SEG * 16 + ((self.frames['menu'] + off) & 0xFFFF))
            out['item'], out['side'] = local(-5), local(-2)
        return out

    def key_read(self, uc, address, size, _):
        if int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDE8E, 2), 'little'):      # a key already waits: no wait
            return
        base = REGIONS['screen'][1] * 16
        self.shots.append({'screen': bytes(uc.mem_read(base, 4000)), 'cursor': self.cursor(uc),
                           'origin': [self.origin.get(base + k) for k in range(4000)], 'key': None,
                           'printed': self.printed})
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        if isinstance(key, tuple):                  # (the row, the club's tactics byte, the key): set before it is read
            row, byte, key = key
            uc.mem_write(DS_SEG * 16 + 0x0BEE, bytes([row]))
            uc.mem_write(REGIONS['clubs'][1] * 16 + 62 * (self.clubs[0] - 1) + 0x39, bytes([byte]))
        self.given += 1
        self.shots[-1]['key'] = key
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))

    def interrupt(self, uc, number, _):
        if number == 0x17:
            uc.reg_write(X.UC_X86_REG_AX, self.printer << 8)
        elif number == 0x21 and uc.reg_read(X.UC_X86_REG_AX) >> 8 == 0x40 and self.write_fails:
            uc.reg_write(X.UC_X86_REG_AX, 5)
            uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) | 1)
        elif number == 0x21 and uc.reg_read(X.UC_X86_REG_AX) >> 8 == 0x40:
            count = uc.reg_read(X.UC_X86_REG_CX)
            self.printed += count
            uc.reg_write(X.UC_X86_REG_AX, count)
            uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) & ~1)
        elif number not in (0x10, 0x33):
            raise RuntimeError(f'interrupt {number:02X}')
