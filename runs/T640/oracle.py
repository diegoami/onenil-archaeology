"""T640 (F635): the screens of a watched match run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended: more far pointers of the data segment (the two
saved-screen buffers `DS:D092` and `DS:DD60`, the calendar `DS:D7CA`, the tick counter `DS:DE26`, the line-up buffers),
their writes tracked for the cells' origin, and one more place where the screen is taken: the entry of the timed delay
`24BC:19A6` (the notice window stands while it waits). The code is rebuilt from the committed listings; nothing is
stubbed."""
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


BASE = _load('t640_t629_oracle', ROOT / 'runs/T629/oracle.py')
DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
# extra far pointers of the data segment: name -> (where the pointer stands, the segment it names)
BASE.REGIONS.update({'saved': (0xDD60, 0x7100), 'base': (0xD092, 0x7500), 'cal': (0xD7CA, 0x7900),
                     'ticks': (0xDE26, 0x7D00)})
REGIONS = BASE.REGIONS
# pointers that name a buffer another pointer also names
ALIASES = {0xD08A: 'screen', 0xD09A: 'screen', 0xD08E: 'back', 0xD096: 'saved'}
DELAY = 0x24BC * 16 + 0x19A6
DELAY_LOOP = 0x24BC * 16 + 0x19CA
LEAVES = {0x0AB9 * 16 + 0xD1D9: 'list', 0x0AB9 * 16 + 0x8252: 'order', 0x0AB9 * 16 + 0xD900: 'menu'}        # where a routine leaves its frame
# routines whose frame holds a cursor: (the address after `enter`, name)
BASE.FRAMES.update({0x0AB9 * 16 + 0xCBF4: 'list', 0x0AB9 * 16 + 0x7EF4: 'order'})


def local(uc, frames, name, off, n=1):
    return int.from_bytes(uc.mem_read(SS_SEG * 16 + ((frames[name] + off) & 0xFFFF), n), 'little')


class Machine(BASE.Machine):
    presses = []                  # keys given while a timed delay waits, one a delay (none: it runs out)
    pokes = {}                    # linear address of an entry -> [(address, bytes)] written there (a nested routine's frame)
    stops = ()                    # linear addresses where the run is ended (a routine entered in its middle)
    printer = 0x90                # the printer's status byte as `INT 17h` answers it (not busy and selected)

    def __init__(self, track_stack=True):
        """`track_stack`: carry the cells' origin through copies on the stack too (the records need it; the model's
        comparison reads only the message line and does without, three times faster)."""
        super().__init__()
        uc = self.uc
        import unicorn
        self.hooked, self.stopped = set(), False
        uc.hook_add(unicorn.UC_HOOK_INTR, self.interrupt)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.delay_wait, None, DELAY, DELAY)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.delay_loop, None, DELAY_LOOP, DELAY_LOOP)
        for address, name in LEAVES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, lambda uc, a, n, which: self.frames.pop(which, None), name, address, address)
        # the stack too: `6A7A` and the message box save rows of the screen there and put them back
        for base in [REGIONS[name][1] * 16 for name in ('saved', 'base')] + [SS_SEG * 16] * track_stack:
            self.tracked.append((base, SIZE if base != SS_SEG * 16 else 0x10000))
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + self.tracked[-1][1] - 1)

    def cursor(self, uc):
        """The cursors as they stand: the list's row `DS:037E` and the player screen's item `DS:0CD4`; the menu's item
        and side (locals of `D5D6`); the list's picked row and whether one is picked (locals of `CBF0`)."""
        ds = lambda off, n: int.from_bytes(uc.mem_read(DS_SEG * 16 + off, n), 'little')
        out = {'DS:037E': ds(0x037E, 2), 'DS:0CD4': ds(0x0CD4, 1)}
        if 'menu' in self.frames:
            out['item'] = local(uc, self.frames, 'menu', -5)
            out['side'] = local(uc, self.frames, 'menu', -2)
        if 'order' in self.frames:
            side = local(uc, self.frames, 'order', 4, 2)          # the link argument
            byte = lambda off: uc.mem_read(SS_SEG * 16 + ((side + off) & 0xFFFF), 1)[0]
            out['selection'] = local(uc, self.frames, 'order', -5)
            string = -0x1A + 12 * byte(-0x1F)
            out['picked'] = [byte(string + 1 + k) for k in range(byte(string))]
        if 'list' in self.frames:
            out['picked'] = local(uc, self.frames, 'list', -0x0A)
            out['first'] = local(uc, self.frames, 'list', -0x0C)
        return out

    def delay_loop(self, uc, address, size, _):
        """No key: the tick counter goes past the delay's end."""
        if self.waiting:
            uc.mem_write(REGIONS['ticks'][1] * 16, (0x10000000).to_bytes(4, 'little'))

    decoded = None                # every stored screen the block decoder has written from (for the leak check)

    def write(self, uc, access, address, size, value, data):
        if self.decoded is None:
            self.decoded = set()
        if BASE.DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= BASE.DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def watch(self, addresses):
        """A hook at each of these addresses (once), for `pokes` and `stops`."""
        import unicorn
        for address in addresses:
            if address not in self.hooked:
                self.hooked.add(address)
                self.uc.hook_add(unicorn.UC_HOOK_CODE, self.entry, None, address, address)

    def entry(self, uc, address, size, _):
        for at, data in self.pokes.get(address, ()):
            uc.mem_write(at, bytes(data))
        if address in self.stops:
            self.stopped = True
            uc.emu_stop()

    def interrupt(self, uc, number, _):
        """`INT 17h` (the printer's status) answers `printer`; `INT 10h` and `INT 33h` (screen mode, mouse) do nothing."""
        if number == 0x17:
            uc.reg_write(X.UC_X86_REG_AX, self.printer << 8)
        elif number not in (0x10, 0x33):
            raise RuntimeError(f'interrupt {number:02X}')

    def take(self, uc, key):
        base = REGIONS['screen'][1] * 16
        self.shots.append({'screen': bytes(uc.mem_read(base, 4000)), 'cursor': self.cursor(uc),
                           'origin': [self.origin.get(base + k) for k in range(4000)], 'key': key,
                           'n': uc.mem_read(REGIONS['game'][1] * 16 + 2, 1)[0]})

    def key_read(self, uc, address, size, _):
        if int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDE8E, 2), 'little'):      # a key already waits: it is read, no wait
            return
        caller = uc.mem_read(SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP), 4)
        self.take(uc, None)
        self.shots[-1]['caller'] = f'{int.from_bytes(caller[2:], "little"):04X}:{int.from_bytes(caller[:2], "little"):04X}'
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        self.shots[-1]['key'] = key
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))

    def delay_wait(self, uc, address, size, _):
        """The timed delay: the window stands now. A key waiting ends it (`24BC:0C58`); with none the delay runs out
        (`delay_loop`)."""
        uc.mem_write(REGIONS['ticks'][1] * 16, bytes(4))
        self.take(uc, None)
        self.shots[-1]['caller'] = 'delay'
        key = self.presses.pop(0) if self.presses else None
        self.shots[-1]['key'] = key
        self.waiting = key is None
        if key is None:
            uc.mem_write(DS_SEG * 16 + 0xDE8E, bytes(2))
        else:
            uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
            uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))
