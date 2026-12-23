"""T568 (from T564's harness): eleven staff routines of the segment `01EF` run as machine code (rebuilt from the committed listings): the signing-on bonus (`2D98`), the browser's panel (`2FF3`), the hire
(`311D`), the sack (`32DE`), the next and previous role (`3332`, `3352`), the list frame (`3377`), the staff exchange (`37A6` with its event `36E5`), the league results screen (`3DD9`) and the league table
screen (`467A`).

The screen printers, the message and question boxes, the club level test `1B55:265B`, the random draw `232A:076D` and the callees that change the staff tables (`2DDA`, `2E1C`, `2E68`, `23B9`), the match
line `1B55:167D`, the table row `01EF:44D1` and the screen copy `26C9:0A12` are stubs: a return at their entry that Python watches (it records the words read off the stack, or the string a pointer points
at, and applies the scripted answer). Everything else the routines call runs as machine code: `06E8:01DF`, `26C9:0A2A`, `0B53`, `0BD2`, `0C6F`, `1B55:0E7A`, `0EA2`, `01EF:28E1` and, inside the others, `2D98`,
`3332`, `3352`, `36E5`.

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


T256 = _load('t568_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment
    'names': 0x4000,     # the staff's 11-byte names, `DS:DCCC`
    'country': 0x5000,   # one byte a staff member, `DS:DCD0`
    'initials': 0x6000,  # one byte a staff member, `DS:DCD4`
    'clubs': 0x7000,     # the clubs' 62-byte records, `DS:D7C2`
    'teams': 0x8000,     # the clubs' 16-byte names, `DS:D7B2`
    'fin': 0xA000,       # the managers' 0x5E-byte finance records, `DS:DCC4`
    'game': 0xB000,      # the week-state record, `DS:D7D2`
    'fix': 0xC000,       # the fixtures, `DS:D7CA`
    'table': 0xD000,     # the table records, `DS:D7C6`
    'staff': 0xF000,     # the staff's 4-byte entries, `DS:DCC8`
}
POINTERS = {'names': 0xDCCC, 'country': 0xDCD0, 'initials': 0xDCD4, 'clubs': 0xD7C2, 'teams': 0xD7B2, 'fin': 0xDCC4, 'game': 0xD7D2, 'fix': 0xD7CA, 'table': 0xD7C6, 'staff': 0xDCC8}
DS_SIZE = 0x10000
START = 0xFFF0
FRAME = 0x8000                    # the parent's frame pointer in the stack segment (`3377` and `36E5` use it)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, the parameters in the order pushed: 'w' a word, 'b' a word whose low byte is read, 's' a far pointer to a string (its content), 'p' a far pointer, 'l' a long; answer; near)
STUBS = {
    (0x232A, 0x052F): ('232A:052F', 8, 'pp', None, False), (0x232A, 0x041B): ('232A:041B', 14, 'bsbbp', 'paint', False), (0x232A, 0x039D): ('232A:039D', 12, 'sbbp', None, False),
    (0x232A, 0x0283): ('232A:0283', 12, 'sbbp', None, False), (0x232A, 0x0203): ('232A:0203', 6, 'www', None, False), (0x232A, 0x0167): ('232A:0167', 10, 'wwwww', None, False),
    (0x232A, 0x0098): ('232A:0098', 6, 'bs', 'flag', False), (0x232A, 0x06E5): ('232A:06E5', 4, 's', 'al', False), (0x232A, 0x076D): ('232A:076D', 2, 'w', 'ax', False),
    (0x1B55, 0x1E90): ('1B55:1E90', 6, 'wbb', None, False), (0x1B55, 0x1D7E): ('1B55:1D7E', 6, 'wbb', None, False), (0x1B55, 0x0F3B): ('1B55:0F3B', 6, 'wbb', None, False),
    (0x1B55, 0x101E): ('1B55:101E', 8, 'lbb', None, False), (0x1B55, 0x265B): ('1B55:265B', 2, 'w', 'ax', False), (0x1B55, 0x167D): ('1B55:167D', 8, 'wwww', None, False),
    (0x24BC, 0x0702): ('24BC:0702', 4, 's', None, False), (0x26C9, 0x0A12): ('26C9:0A12', 10, 'ppw', None, False),
    (0x01EF, 0x2DDA): ('01EF:2DDA', 4, 'ww', None, True), (0x01EF, 0x2E1C): ('01EF:2E1C', 4, 'ww', None, True), (0x01EF, 0x2E68): ('01EF:2E68', 2, 'b', 'ax', True),
    (0x01EF, 0x23B9): ('01EF:23B9', 2, 'w', None, True), (0x01EF, 0x44D1): ('01EF:44D1', 8, 'pww', None, True),
}
WORDS = {'w': 1, 'b': 1, 's': 2, 'p': 2, 'l': 2}
ENTRIES = {         # name: segment, offset, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops, far, the answer (None, 'al', 'long')
    '2D98': (0x01EF, 0x2D98, 1, [], 0x2DD7, ['staff'], 2, False, 'long'),
    '2FF3': (0x01EF, 0x2FF3, 2, ['1B55:1E90', '232A:0283', '1B55:1D7E', '1B55:0F3B', '1B55:101E'], 0x30DE, ['staff', 'country', 'clubs'], 4, False, None),
    '311D': (0x01EF, 0x311D, 2, ['1B55:265B', '232A:0098', '232A:06E5', '01EF:2DDA', '01EF:2E1C', '01EF:2E68'], 0x32D5, ['staff', 'names', 'clubs', 'game', 'fin'], 4, False, None),
    '32DE': (0x01EF, 0x32DE, 2, ['232A:06E5', '01EF:2DDA'], 0x332F, ['names', 'game'], 4, False, None),
    '3332': (0x01EF, 0x3332, 1, [], 0x334F, [], 2, False, 'al'),
    '3352': (0x01EF, 0x3352, 1, [], 0x336F, [], 2, False, 'al'),
    '3377': (0x01EF, 0x3377, 1, ['232A:052F', '232A:041B', '232A:039D', '232A:0203', '232A:0167'], 0x3521, ['staff', 'names', 'initials', 'clubs', 'game'], 2, False, None),
    '36E5': (0x01EF, 0x36E5, 4, ['24BC:0702', '01EF:2DDA', '01EF:2E1C', '01EF:2E68', '01EF:23B9'], 0x37A3, ['teams'], 8, False, None),
    '37A6': (0x01EF, 0x37A6, 0, ['232A:076D', '24BC:0702', '01EF:2DDA', '01EF:2E1C', '01EF:2E68', '01EF:23B9'], 0x38BF, ['clubs', 'staff', 'teams'], 0, False, None),
    '3DD9': (0x01EF, 0x3DD9, 2, ['232A:052F', '232A:041B', '1B55:167D'], 0x3EC7, ['clubs', 'fix'], 4, False, None),
    '467A': (0x01EF, 0x467A, 1, ['232A:052F', '232A:041B', '01EF:44D1', '26C9:0A12'], 0x4740, ['clubs', 'table'], 2, False, None),
}
INSIDE = {'2FF3': ('2D98',), '311D': ('2D98',), '3377': ('3332', '3352'), '37A6': ('36E5',)}      # the routines that run for real inside another: their instructions count there too
PARTS = [(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]), (0x06E8, [f'seg_06E8_{i:02d}.asm' for i in range(1, 7)]), (0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]),
         (0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)])]
MAX_STEPS = 3000000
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
        for (seg, off), (name, pops, params, extra, near) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][3]:
                uc.mem_write(address, (b'\xc2' if near else b'\xca') + pops.to_bytes(2, 'little'))
                self.at[address] = (name, params, extra, near)
        uc.ctl_flush_tb()

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(n + 1))      # the offset wraps at 16 bits

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, params, extra, near = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        first = sp + (2 if near else 4)
        count = sum(WORDS[p] for p in params)
        words = [self._word(uc, SS_SEG * 16 + first + 2 * i) for i in range(count)]      # the lowest address first: the last pushed
        words.reverse()
        got, i = [], 0
        for p in params:
            if p == 'w':
                got.append(words[i])
            elif p == 'b':
                got.append(words[i] & 0xFF)
            elif p == 's':
                got.append(self._pstr(uc, words[i], words[i + 1]))
            elif p == 'p':
                got += words[i:i + 2]
            else:                       # a long: DX pushed first
                got.append(words[i] << 16 | words[i + 1])
            i += WORDS[p]
        if extra == 'paint':            # `041B` puts its colour in DS:DD64 (before it prints)
            uc.mem_write(DS_SEG * 16 + 0xDD64, bytes([got[0], 0]))
        elif extra is not None:
            answers = self.script.get(name, [])
            answer = answers.pop(0) if answers else (got[0] if extra == 'flag' else 0)
            ax = uc.reg_read(X.UC_X86_REG_AX)
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF if extra == 'ax' else (ax & 0xFF00) | answer & 0xFF)
        self.calls.append((name, self._word(uc, DS_SEG * 16 + 0xDD64), *got))      # with the colour word it would print in

    def _tramp(self, cs):
        for t in range(0x2000, 0xF000, 0x10):
            base = cs * 16 + t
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
                'answer': None if answers is None else uc.reg_read(X.UC_X86_REG_AX) & 0xFF if answers == 'al' else uc.reg_read(X.UC_X86_REG_DX) << 16 | uc.reg_read(X.UC_X86_REG_AX),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
