"""T645 (F640): the captain and set-piece screens run as machine code (the harness of T629, extended).

`runs/T629/oracle.py` is loaded as a module of its own and extended: the saved-screen buffer `DS:DD60`, the tick counter
`DS:DE26`, and the timed delay `24BC:19A6`. The code is rebuilt from the committed listings; nothing is stubbed.

The keys of a run are a list: `(ticks, key)` is given to a timed delay after that many ticks of waiting (the screen is
taken as the wait begins), and a bare number to a wait that does not end by itself (`24BC:0C17`, the screen taken there).
A delay with no `(ticks, key)` left runs out, its ticks counted one at a time."""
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


BASE = _load('t645_t629_oracle', ROOT / 'runs/T629/oracle.py')
DS_SEG, SS_SEG, SIZE = BASE.DS_SEG, BASE.SS_SEG, BASE.SIZE
LISTING, walk_block, split = BASE.LISTING, BASE.walk_block, BASE.split
BASE.REGIONS.update({'saved': (0xDD60, 0x7100), 'ticks': (0xDE26, 0x7D00), 'cal': (0xD7CA, 0x7900)})
REGIONS = BASE.REGIONS
DELAY = 0x24BC * 16 + 0x19A6
DELAY_LOOP = 0x24BC * 16 + 0x19CA
DELAY_END = 0x24BC * 16 + 0x19E9
BASE.FRAMES.update({0x0AB9 * 16 + 0xB6C1: 'pick'})          # B6BD's frame (after `enter`)
MAX_STEPS = 40_000_000


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        import unicorn
        uc = self.uc
        uc.hook_add(unicorn.UC_HOOK_CODE, self.delay_start, None, DELAY, DELAY)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.delay_loop, None, DELAY_LOOP, DELAY_LOOP)
        uc.hook_add(unicorn.UC_HOOK_CODE, self.delay_end, None, DELAY_END, DELAY_END)
        uc.hook_add(unicorn.UC_HOOK_INTR, self.interrupt)
        for base in [REGIONS['saved'][1] * 16]:
            self.tracked.append((base, SIZE))
            uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + SIZE - 1)
        self.decoded = set()

    def write(self, uc, access, address, size, value, data):
        if BASE.DECODER[0] <= uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) <= BASE.DECODER[1]:
            self.decoded.add(self.block)
        super().write(uc, access, address, size, value, data)

    def interrupt(self, uc, number, _):
        """`INT 17h` (the printer, for the print-screen key): not busy and selected; `INT 33h` (mouse) does nothing."""
        if number == 0x17:
            uc.reg_write(X.UC_X86_REG_AX, 0x90 << 8)
        elif number not in (0x10, 0x33):
            raise RuntimeError(f'interrupt {number:02X}')

    def cursor(self, uc):
        """`B6BD`'s own locals: the selected place `[bp-4]`, the answer so far `[bp-6]`, the panel `DS:9A2A`."""
        ds = lambda off, n: int.from_bytes(uc.mem_read(DS_SEG * 16 + off, n), 'little')
        out = {'DS:9A2A': ds(0x9A2A, 1)}
        if 'pick' in self.frames:
            local = lambda off, n: int.from_bytes(uc.mem_read(SS_SEG * 16 + ((self.frames['pick'] + off) & 0xFFFF), n), 'little')
            out['selection'] = local(-4, 1)
            out['answer'] = local(-6, 2)
        return out

    def take(self, uc, kind):
        base = REGIONS['screen'][1] * 16
        self.shots.append({'screen': bytes(uc.mem_read(base, 4000)), 'cursor': self.cursor(uc),
                           'origin': [self.origin.get(base + k) for k in range(4000)], 'kind': kind, 'key': None,
                           'ticks': None})

    def queue(self, uc, key):
        uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
        uc.mem_write(DS_SEG * 16 + 0xDE90, key.to_bytes(2, 'little'))

    def delay_start(self, uc, address, size, _):
        uc.mem_write(REGIONS['ticks'][1] * 16, bytes(4))
        self.take(uc, 'delay')
        self.waited, self.pending = -1, None
        if self.keys and isinstance(self.keys[0], tuple):
            self.pending = self.keys.pop(0)

    def delay_loop(self, uc, address, size, _):
        """One pass of the waiting loop is one tick: a key due now is queued, else the tick counter goes on."""
        self.waited += 1
        if self.pending and self.waited == self.pending[0]:
            self.queue(uc, self.pending[1])
            self.shots[-1]['key'] = self.pending[1]
        else:
            uc.mem_write(REGIONS['ticks'][1] * 16, max(self.waited, 0).to_bytes(4, 'little'))

    def delay_end(self, uc, address, size, _):
        if self.shots and self.shots[-1]['kind'] == 'delay' and self.shots[-1]['ticks'] is None:
            self.shots[-1]['ticks'] = self.waited

    def key_read(self, uc, address, size, _):
        if int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xDE8E, 2), 'little'):      # a key already waits
            return
        self.take(uc, 'wait')
        if not self.keys:
            uc.emu_stop()
            return
        key = self.keys.pop(0)
        self.shots[-1]['key'] = key
        self.queue(uc, key)
