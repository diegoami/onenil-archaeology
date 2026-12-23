"""T564 (from T560's and T552's harnesses): ten routines of the segment `01EF` and two of the segment `1B55` run as machine code (rebuilt from the committed listings): the scout's result rows (`01EF:0626`),
the club-minimum refusal (`06A2`), the scout's six tests (`1043`, `10B1`, `113B`, `119D`, `1207`, `1278`), the filter (`1324`), the walk (`13BD`) and the chairman's squad limit (`1B55:5D5D`, `5DC7`).

The screen copier `052F`, the string printer `041B`, the player row printer `1B55:1FF1`, the rating `1B55:4E0C` and the price `1B55:485D` are stubs: a `retf n` at their entry that Python watches (it records the
words read off the stack and the string a pointer points at, and applies the scripted answer: `4E0C`'s AL, `485D`'s DX:AX, by player id or in call order). Everything else the routines call runs as machine code:
`1B55:0E7A`, `453D`, `5D5D` and, inside `1324` and `13BD`, the tests themselves.

The stack is a whole 64 KiB segment filled with junk before the arguments are pushed. The instructions executed are recorded (`covered`)."""
import importlib.util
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


T256 = _load('t564_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment
    'scr': 0x4000,       # the screen buffer, `DS:DD5C` (only its pointer is read: the printers are stubs)
    'p8': 0x5000,        # the players' 8-byte records, `DS:D7BA`
    'p15': 0x6000,       # the players' 15-byte records, `DS:D7BE`
    'clubs': 0x7000,     # the clubs' 62-byte records, `DS:D7C2`
    'game': 0xB000,      # the week-state record, `DS:D7D2`
    'nat': 0xC000,       # one byte a player, `DS:D7AE`
    'staff': 0xF000,     # the staff's 4-byte entries, `DS:DCC8`
}
POINTERS = {'scr': 0xDD5C, 'p8': 0xD7BA, 'p15': 0xD7BE, 'clubs': 0xD7C2, 'game': 0xD7D2, 'nat': 0xD7AE, 'staff': 0xDCC8}
DS_SIZE = 0x10000
START = 0xFFF0
FRAME = 0x8000                    # the parent's frame pointer in the stack segment (`1043`..`1324`, `13BD`, `5D5D` take it as an argument)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, words read, what else it does, near)
STUBS = {
    (0x232A, 0x052F): ('232A:052F', 8, 4, None, False), (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint', False), (0x1B55, 0x1FF1): ('1B55:1FF1', 6, 3, None, False),
    (0x1B55, 0x4E0C): ('1B55:4E0C', 2, 1, 'al', False), (0x1B55, 0x485D): ('1B55:485D', 2, 1, 'long', False),
}
ENTRIES = {         # name: segment, offset, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops, far, whether AL is an answer
    '0626': (0x01EF, 0x0626, 2, ['232A:052F', '232A:041B', '1B55:1FF1'], 0x069F, ['scr'], 4, False, False),
    '06A2': (0x01EF, 0x06A2, 1, [], 0x0709, ['p8', 'clubs'], 2, False, True),
    '1043': (0x01EF, 0x1043, 1, [], 0x10AE, ['game', 'nat'], 2, False, True),
    '10B1': (0x01EF, 0x10B1, 1, [], 0x1138, ['game', 'p8'], 2, False, True),
    '113B': (0x01EF, 0x113B, 1, ['1B55:4E0C'], 0x119A, ['game'], 2, False, True),
    '119D': (0x01EF, 0x119D, 1, [], 0x1204, ['game', 'p15'], 2, False, True),
    '1207': (0x01EF, 0x1207, 1, [], 0x1275, ['game', 'p15'], 2, False, True),
    '1278': (0x01EF, 0x1278, 1, ['1B55:485D'], 0x1321, ['game', 'p8'], 2, False, True),
    '1324': (0x01EF, 0x1324, 2, ['1B55:4E0C', '1B55:485D'], 0x13BA, ['game', 'p8', 'p15', 'nat'], 4, False, True),
    '13BD': (0x01EF, 0x13BD, 1, ['1B55:4E0C', '1B55:485D'], 0x1521, ['game', 'p8', 'p15', 'nat', 'clubs'], 2, False, False),
    '5D5D': (0x1B55, 0x5D5D, 3, [], 0x5DC4, ['p8', 'p15', 'clubs'], 6, False, False),
    '5DC7': (0x1B55, 0x5DC7, 1, [], 0x5E59, ['p8', 'p15', 'clubs', 'game', 'staff'], 2, True, True),
}
TESTS = ('1043', '10B1', '113B', '119D', '1207', '1278')
INSIDE = {'1324': TESTS, '13BD': TESTS + ('1324',), '5DC7': ('5D5D',)}      # the routines that run for real inside another: their instructions count there too
PARTS = [(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]), (0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)])]
MAX_STEPS = 30000000
_IMAGE = {}
_DATA = []


def data_image():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, DS_SIZE))
    return _DATA[0]


def image():
    if not _IMAGE:
        for seg, parts in PARTS:
            _IMAGE.update(T256.listing_bytes(seg, parts))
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
        uc.mem_map(0, 0x110000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (seg, off, _, _, last, _, _, _, _) in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=seg * 16 + off, end=seg * 16 + last, user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        if name == self.current or name in INSIDE.get(self.current, ()):
            self.covered[name].add(address - ENTRIES[name][0] * 16)

    def _stubs(self, uc, routine):
        self.at = {}
        for (seg, off), (name, pops, count, extra, near) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][3]:
                uc.mem_write(address, (b'\xc2' if near else b'\xca') + pops.to_bytes(2, 'little'))
                self.at[address] = (name, count, extra, near)
        uc.ctl_flush_tb()

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(n + 1))      # the offset wraps at 16 bits

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, count, extra, near = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        first = sp + (2 if near else 4)
        words = [self._word(uc, SS_SEG * 16 + first + 2 * i) for i in range(count)]      # the lowest address first: the last pushed
        words.reverse()
        if extra == 'paint':             # (colour, string, row, column, buffer pointer): the colour goes to DS:DD64
            words = [words[0] & 0xFF, self._pstr(uc, words[1], words[2]), words[3] & 0xFF, words[4] & 0xFF, words[5], words[6]]
            uc.mem_write(DS_SEG * 16 + 0xDD64, bytes([words[0], 0]))
        elif extra in ('al', 'long'):
            answers = self.script.get(name, {})
            if isinstance(answers, dict):
                answer = answers.get(words[0], 0)
            else:
                answer = answers.pop(0) if answers else 0
            if extra == 'al':
                uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | answer)
            else:
                uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)
                uc.reg_write(X.UC_X86_REG_DX, answer >> 16 & 0xFFFF)
        self.calls.append((name, *words))

    def _tramp(self, cs):
        for t in range(0x2000, 0xF000, 0x10):
            base = cs * 16 + t
            if not any(base + i in self.image for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None):
        """`args` the words in the order pushed (already placed in `ss`), `ds` the 64 KiB data segment (pointers set), `regions` {name: 64 KiB}, `ss` the 64 KiB stack image, `script` {stub: {id: answer} or [answers]}."""
        if self.fault is not None:
            self.uc = None
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.calls, self.script = [], {k: (dict(v) if isinstance(v, dict) else list(v)) for k, v in (script or {}).items()}
        cs, offset, nargs, _, _, used, pops, far, answers = ENTRIES[name]
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for key in used:
            uc.mem_write(REGIONS[key] * 16, bytes(regions[key]))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        sp = START - 2 * nargs
        t0 = self._tramp(cs)
        if far:
            code = b'\x9a' + offset.to_bytes(2, 'little') + cs.to_bytes(2, 'little') + b'\xf4'
        else:
            code = b'\xe8' + ((offset - (t0 + 3)) & 0xFFFF).to_bytes(2, 'little') + b'\xf4'
        uc.mem_write(cs * 16 + t0, code)
        end = cs * 16 + t0 + len(code) - 1
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, cs),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, INIT['ax']), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']),
                       (X.UC_X86_REG_SI, INIT['si']), (X.UC_X86_REG_DI, INIT['di']), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(cs * 16 + t0, end, count=MAX_STEPS)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        if self.fault is not None:
            return {'error': f'the interrupt {self.fault}'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (cs, end - cs * 16):
            return {'error': 'did not return'}
        return {'calls': list(self.calls), 'ds': bytes(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key] * 16, 0x10000)) for key in used}, 'ss': bytes(uc.mem_read(SS_SEG * 16, 0x10000)),
                'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF if answers else None,
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
