"""T544 (from T540's harness): nine routines of the segment `1B55` run as machine code (rebuilt from the committed listings): the amount with its commas (`0F95`), the big digit writer (`101E`), the match line (`167D`),
the second-leg line (`18BB`), the middle box's dispatcher (`345A`), the cup prize posting (`34B1`), the chairman's test (`3875`), the first free squad slot (`5CA9`) and the club's best-player records (`6447`).

The text printers of `232A` (`030C`, `039D`, `041B`, `0283`), the stored-screen call `052F`, the club's colour `0EA2`, the message `24BC:0702`, the three views `2EFA`/`1F46`/`3323`, the manager's log `6350` and the
facility `364E` are stubs: a `retf n` at their entry that Python watches (it records the words read off the stack, the string a pointer points at, and the colour word `DS:DD64` the unpainted printers use; `030C` and
`041B` write `DS:DD64` as their code does). Everything else the routines call runs as machine code: the local helpers `0F3B`, `0EE3`, `1542`, `15CF`, `17F9`, `185D`, `3673`, `6308`, the runtime's strings,
number conversion and 32-bit product (`26C9`), `232A:0098`, `01C5`, `01E3` and `07C9`.

The stack is a whole 64 KiB segment filled with junk before the arguments are pushed. The instructions executed are recorded (`covered`)."""
import importlib.util
import re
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


T256 = _load('t544_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment apart from the data and stack segments
    'buf': 0x4000,       # where a pointer argument points (the string of `0F95`, the row of `18BB`, the table of `5CA9`)
    'cal': 0x5000,       # the calendar, `DS:D7CA`
    'score': 0x6000,     # the scores, `DS:D7CE`
    'names': 0x7000,     # the clubs' names, `DS:D7B2`
    'p8': 0x8000,        # the players' 8-byte records, `DS:D7BA`
    'p15': 0xA000,       # the players' 15-byte records, `DS:D7BE`
    'nclass': 0xB000,    # the name classes, `DS:D7AA`
    'clubs': 0xC000,     # the clubs' history records, `DS:DCC0`
    'fin': 0xD000,       # the finance records, `DS:DCC4`
}
POINTERS = {'cal': 0xD7CA, 'score': 0xD7CE, 'names': 0xD7B2, 'p8': 0xD7BA, 'p15': 0xD7BE, 'nclass': 0xD7AA, 'clubs': 0xDCC0, 'fin': 0xDCC4}          # the data segment's offset of each region's far pointer
DS_SIZE = 0x10000
START = 0xFFF0
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, what else it records)
    (0x232A, 0x030C): ('232A:030C', 14, 7, 'paint'), (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint'),
    (0x232A, 0x039D): ('232A:039D', 12, 6, 'write'), (0x232A, 0x0283): ('232A:0283', 12, 6, 'write'),
    (0x232A, 0x052F): ('232A:052F', 8, 4, None), (0x1B55, 0x0EA2): ('1B55:0EA2', 2, 1, None), (0x24BC, 0x0702): ('24BC:0702', 4, 2, 'str'),
    (0x1B55, 0x2EFA): ('1B55:2EFA', 4, 2, 'view'), (0x1B55, 0x1F46): ('1B55:1F46', 2, 1, None), (0x1B55, 0x3323): ('1B55:3323', 2, 1, None),
    (0x1B55, 0x6350): ('1B55:6350', 8, 4, None), (0x1B55, 0x364E): ('1B55:364E', 2, 1, None),
}
PRINTERS = ['232A:030C', '232A:041B', '232A:039D', '232A:0283']
NAMES_ALL = ['1B55:0EA2']
ENTRIES = {         # name: offset in 1B55, the number of words pushed, the stubs, the last instruction address of the routine, the regions it uses, the bytes its `retf` pops
    '0F95': (0x0F95, 4, [], 0x101B, ['buf'], 4),
    '101E': (0x101E, 4, ['232A:041B'], 0x10AA, [], 8),
    '167D': (0x167D, 4, PRINTERS + NAMES_ALL, 0x1732, ['cal', 'score', 'names'], 8),
    '18BB': (0x18BB, 6, PRINTERS + NAMES_ALL, 0x19CA, ['buf', 'cal', 'score'], 12),
    '345A': (0x345A, 2, ['232A:052F', '1B55:2EFA', '1B55:1F46', '1B55:3323'], 0x34AE, [], 4),
    '34B1': (0x34B1, 3, [], 0x3578, ['cal', 'fin'], 6),
    '3875': (0x3875, 3, ['1B55:364E', '24BC:0702'], 0x38C7, ['fin'], 6),
    '5CA9': (0x5CA9, 2, [], 0x5CE2, ['buf'], 4),
    '6447': (0x6447, 5, ['1B55:6350'], 0x6504, ['p8', 'p15', 'nclass', 'clubs'], 10),
}
CS = 0x1B55
PARTS = [(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]), (0x232A, [f'seg_232A_{i:02d}.asm' for i in range(1, 3)]), (0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)])]
MAX_STEPS = 20000
_IMAGE = {}
_DATA = []


def data_image():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, DS_SIZE))
    return _DATA[0]


def image():
    """{linear address: byte} of the listings; T256's reader skips the strings written in double quotes (a name with an apostrophe), so those are read here."""
    if not _IMAGE:
        for seg, parts in PARTS:
            _IMAGE.update(T256.listing_bytes(seg, parts))
            for part in parts:
                for line in (T256.CODE / part).read_text().splitlines():
                    m = re.match(r'^([0-9A-F]{4}) +pstr "(.*)"', line)
                    if m:
                        text = m.group(2).encode('latin-1')
                        for i, b in enumerate(bytes([len(text)]) + text):
                            _IMAGE[seg * 16 + int(m.group(1), 16) + i] = b
    return _IMAGE


def initial_data():
    return bytearray(data_image())


def junk_stack(seed):
    """A 64 KiB segment of nonzero junk that depends on the seed."""
    period = bytes((a * 37 + seed * 101) % 251 + 1 for a in range(251))
    return bytearray((period * 262)[:0x10000])


class Helpers:
    """One emulator holding the listings; before each run the stubs of that routine replace the entries of its callees."""

    def __init__(self):
        self.image = dict(image())
        self.runs = []
        for a in sorted(self.image):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(self.image[a])
            else:
                self.runs.append((a, bytearray([self.image[a]])))
        self.uc = None
        self.at = {}
        self.covered = {name: set() for name in ENTRIES}
        self.current = None
        self.fault = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, entry in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=CS * 16 + entry[0], end=CS * 16 + entry[3], user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        if name == self.current:
            self.covered[name].add(address - CS * 16)

    def _stubs(self, uc, routine):
        self.at = {}
        for (seg, off), (name, pops, count, extra) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][2]:
                uc.mem_write(address, b'\xca' + pops.to_bytes(2, 'little'))
                self.at[address] = (name, count, extra)
        uc.ctl_flush_tb()

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(n + 1))      # the offset wraps at 16 bits

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, count, extra = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        words = [self._word(uc, SS_SEG * 16 + sp + 4 + 2 * i) for i in range(count)]      # the lowest address first: the last pushed
        words.reverse()
        if extra == 'paint':             # (colour, string, row, column, buffer pointer): the colour goes to DS:DD64
            words = [words[0] & 0xFF, self._pstr(uc, words[1], words[2]), words[3] & 0xFF, words[4] & 0xFF, words[5], words[6]]
            uc.mem_write(DS_SEG * 16 + 0xDD64, bytes([words[0], 0]))
        elif extra == 'write':           # (string, row, column, buffer pointer): painted in the colour DS:DD64
            words = [self._word(uc, DS_SEG * 16 + 0xDD64), self._pstr(uc, words[0], words[1]), words[2] & 0xFF, words[3] & 0xFF, words[4], words[5]]
        elif extra == 'str':
            words = [self._pstr(uc, words[0], words[1])]
        elif extra == 'view':
            words = [words[0], words[1] & 0xFF]
        self.calls.append((name, *words))
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            uc.reg_write(X.UC_X86_REG_DX, answer[1] & 0xFFFF)
            answer = answer[0]
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def _tramp(self):
        for t in range(0x0800, 0xD000, 0x10):
            base = CS * 16 + t
            if not any(base + i in self.image for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None):
        """`args` the words in the order pushed (already placed in `ss`), `ds` the 64 KiB data segment (pointers set), `regions` {name: 64 KiB}, `ss` the 64 KiB stack image, `script` {stub: [answers]}."""
        if self.fault is not None:
            self.uc = None
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        offset, nargs, _, _, used, pops = ENTRIES[name]
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for key in used:
            uc.mem_write(REGIONS[key] * 16, bytes(regions[key]))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        sp = START - 2 * nargs
        t0 = self._tramp()
        uc.mem_write(CS * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + CS.to_bytes(2, 'little') + b'\xf4')
        end = CS * 16 + t0 + 5
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, CS),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, INIT['ax']), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']),
                       (X.UC_X86_REG_SI, INIT['si']), (X.UC_X86_REG_DI, INIT['di']), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(CS * 16 + t0, end, count=MAX_STEPS)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        if self.fault is not None:
            return {'error': f'the interrupt {self.fault}'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (CS, end - CS * 16):
            return {'error': 'did not return'}
        return {'calls': list(self.calls), 'ds': bytes(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key] * 16, 0x10000)) for key in used},
                'ax': uc.reg_read(X.UC_X86_REG_AX), 'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
