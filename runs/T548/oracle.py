"""T548 (from T544's harness): six routines of the segment `0006` run as machine code (rebuilt from the committed listings): the club's fixture list (`02CA`), the manager's nationality prompt (`0AA0`), the transfer
log screen (`0C1E`), the game configuration box (`10BF`), the main screen's left panel (`1197`) and the seasonal history loop (`1A67`).

The screen decoder `052F`, the text printers `030C`, `039D`, `041B` and `0283`, the blit `26C9:0A12`, the key readers (`099B`, `0F8B`), the cursor step `0E60`, the message `24BC:0702`, the other screens and the
line editor are stubs: a `retf n` or `ret n` at their entry that Python watches (it records the words read off the stack and the string a pointer points at, and applies the scripted answer: the key codes, the text a
formatter writes, the colour word `DS:DD64` a callee leaves). Everything else the routines call runs as machine code: `0006:108F`, `1B55:0F95` and `00C1`, `24BC:034B` and `04FA`, `232A:0098`, `0203`, `07C9` and the runtime's strings,
number conversion and 32-bit product (`26C9`).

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


T256 = _load('t548_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment (two names share a segment only where no routine uses both)
    'scr': 0x4000,       # the screen buffer, `DS:DD5C`
    'cal': 0x5000,       # the calendar, `DS:D7CA`
    'nat': 0x5000,       # the nationality bytes, `DS:DCD0`
    'game': 0x6000,      # the week-state record, `DS:D7D2`
    'clubs': 0x7000,     # the clubs' 62-byte records, `DS:D7C2`
    'att': 0x8000,       # the attendance records, `DS:DCDC`
    'score': 0xA000,     # the scores, `DS:D7CE`
    'names': 0xB000,     # the clubs' names, `DS:D7B2`
    'pool': 0xC000,      # the managers' pool, `DS:DCCC`
    'fin': 0xD000,       # the finance records, `DS:DCC4`
    'log': 0xE000,       # the transfer logs, `DS:DCE2`
    'hist': 0xF000,      # the history block, `DS:DCBC`
}
POINTERS = {'scr': 0xDD5C, 'cal': 0xD7CA, 'nat': 0xDCD0, 'game': 0xD7D2, 'clubs': 0xD7C2, 'att': 0xDCDC, 'score': 0xD7CE, 'names': 0xD7B2, 'pool': 0xDCCC, 'fin': 0xDCC4, 'log': 0xDCE2, 'hist': 0xDCBC}
SHOWN = (0xDD58, 0xB800)          # the far pointer of the shown screen: only its value is read (the blit is a stub)
DS_SIZE = 0x10000
CS = 0x0006
START = 0xFFF0
FRAME = 0x8000                    # the caller's frame pointer in the stack segment (the argument of `0C1E`)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, words read, what else it does, near)
STUBS = {
    (0x232A, 0x052F): ('232A:052F', 8, 4, None, False), (0x232A, 0x030C): ('232A:030C', 14, 7, 'paint', False), (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint', False),
    (0x232A, 0x039D): ('232A:039D', 12, 6, 'write', False), (0x232A, 0x0283): ('232A:0283', 12, 6, 'write', False), (0x26C9, 0x0A12): ('26C9:0A12', 10, 5, None, False),
    (0x232A, 0x099B): ('232A:099B', 0, 0, 'key', False), (0x232A, 0x0F8B): ('232A:0F8B', 6, 3, 'menu', False), (0x232A, 0x0E60): ('232A:0E60', 6, 3, 'step', False),
    (0x24BC, 0x0702): ('24BC:0702', 4, 2, 'str', False), (0x1B55, 0x3B02): ('1B55:3B02', 6, 3, 'colour', False), (0x1B55, 0x142B): ('1B55:142B', 4, 2, 'label', False),
    (0x1B55, 0x0EE3): ('1B55:0EE3', 6, 3, 'colour', False), (0x1B55, 0x1542): ('1B55:1542', 6, 3, 'colour', False), (0x1B55, 0x44DC): ('1B55:44DC', 2, 1, 'surname', False),
    (0x1B55, 0x40DF): ('1B55:40DF', 4, 2, 'al', False), (0x1B55, 0x1C99): ('1B55:1C99', 2, 1, 'al', False), (0x1B55, 0x795A): ('1B55:795A', 0, 2, 'path', False),
    (0x1998, 0x0B9E): ('1998:0B9E', 10, 5, None, False), (0x0006, 0x0002): ('0006:0002', 12, 6, 'editor', True), (0x0006, 0x14E2): ('0006:14E2', 4, 2, 'viewer', True),
    (0x0006, 0x17DC): ('0006:17DC', 2, 1, 'page', True),
}
SCREEN = ['232A:052F']
PRINTERS = ['232A:030C', '232A:041B', '232A:039D', '232A:0283']
ENTRIES = {         # name: offset in 0006, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops
    '02CA': (0x02CA, 1, SCREEN + PRINTERS + ['1B55:3B02', '1B55:142B', '1B55:0EE3', '1B55:1542'], 0x053D, ['scr', 'cal', 'game', 'clubs', 'att', 'score'], 2),
    '0AA0': (0x0AA0, 1, SCREEN + ['26C9:0A12', '0006:0002', '1B55:1C99'], 0x0B54, ['nat'], 2),
    '0C1E': (0x0C1E, 1, SCREEN + PRINTERS + ['1B55:44DC', '1998:0B9E'], 0x0F78, ['scr', 'game', 'log', 'names'], 2),
    '10BF': (0x10BF, 0, SCREEN + PRINTERS + ['232A:0F8B'], 0x1194, ['scr', 'game'], 0),
    '1197': (0x1197, 0, SCREEN + PRINTERS + ['1B55:0EE3', '1B55:142B', '1B55:40DF'], 0x144A, ['scr', 'cal', 'game', 'clubs', 'pool', 'fin'], 0),
    '1A67': (0x1A67, 0, SCREEN + ['26C9:0A12', '232A:099B', '232A:0E60', '24BC:0702', '1B55:795A', '0006:14E2', '0006:17DC'], 0x1B3F, ['scr', 'hist'], 0),
}
PARTS = [(0x0006, [f'seg_0006_{i:02d}.asm' for i in range(1, 4)]), (0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]), (0x232A, [f'seg_232A_{i:02d}.asm' for i in range(1, 3)]),
         (0x24BC, [f'seg_24BC_{i:02d}.asm' for i in range(1, 5)]), (0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)])]
MAX_STEPS = 2000000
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
        for name, entry in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=CS * 16 + (0x108F if name == '10BF' else entry[0]), end=CS * 16 + entry[3], user_data=name)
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
        for (seg, off), (name, pops, count, extra, near) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][2]:
                uc.mem_write(address, (b'\xc2' if near else b'\xca') + pops.to_bytes(2, 'little'))
                self.at[address] = (name, count, extra, near)
        uc.ctl_flush_tb()

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _put(self, uc, linear, data):
        uc.mem_write(linear, bytes(data))

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(n + 1))      # the offset wraps at 16 bits

    def _write_pstr(self, uc, seg, off, data):
        for i, b in enumerate(bytes([len(data)]) + bytes(data)):
            uc.mem_write(seg * 16 + (off + i & 0xFFFF), bytes([b]))

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, count, extra, near = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        first = sp + (2 if near else 4)
        words = [self._word(uc, SS_SEG * 16 + first + 2 * i) for i in range(count)]      # the lowest address first: the last pushed
        words.reverse()
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else None
        ds = DS_SEG * 16
        if extra == 'paint':             # (colour, string, row, column, buffer pointer): the colour goes to DS:DD64
            words = [words[0] & 0xFF, self._pstr(uc, words[1], words[2]), words[3] & 0xFF, words[4] & 0xFF, words[5], words[6]]
            self._put(uc, ds + 0xDD64, [words[0], 0])
        elif extra == 'write':           # (string, row, column, buffer pointer): painted in the colour DS:DD64
            words = [self._word(uc, ds + 0xDD64), self._pstr(uc, words[0], words[1]), words[2] & 0xFF, words[3] & 0xFF, words[4], words[5]]
        elif extra == 'key':             # the key reader leaves the key in DS:DE88
            self._put(uc, ds + 0xDE88, [1 if answer is None else answer, 0])
            words = []
        elif extra == 'menu':            # the menu moves the row DS:(its argument) and leaves the key
            cursor, key = (uc.mem_read(words[0] * 16 + words[1], 1)[0], 1) if answer is None else answer
            self._put(uc, words[0] * 16 + words[1], [cursor])
            self._put(uc, ds + 0xDE88, [key, 0])
        elif extra == 'step':            # the cursor step writes the byte its argument points at
            target = words[0] * 16 + words[1]
            cursor = uc.mem_read(target, 1)[0]
            words = [words[2] & 0xFF, cursor]
            if answer is not None:
                self._put(uc, target, [answer])
        elif extra == 'str':
            words = [self._pstr(uc, words[0], words[1])]
        elif extra == 'colour':          # (values, row, column): the callee leaves a colour in DS:DD64
            self._put(uc, ds + 0xDD64, (answer or 0).to_bytes(2, 'little'))
        elif extra in ('label', 'surname', 'path'):          # the result pointer lies under the arguments the callee pops
            popped = {'label': 2, 'surname': 1, 'path': 0}[extra]
            off, seg = self._word(uc, SS_SEG * 16 + sp + 4 + 2 * popped), self._word(uc, SS_SEG * 16 + sp + 6 + 2 * popped)
            self._write_pstr(uc, seg, off, bytes(answer or b''))
            words = [] if extra == 'path' else [words[0] & 0xFF, words[1]] if extra == 'label' else words      # (the kind is pushed in AL with AH stale)
        elif extra == 'al':
            uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | (answer or 0))
            if name == '1B55:1C99':                  # the byte is pushed with AH stale
                words = [words[0] & 0xFF]
        elif extra == 'editor':          # (id, row, column, the pstr pointer, the flag)
            words = [words[0], words[1], words[2], self._pstr(uc, words[3], words[4]), words[5]]
        elif extra == 'viewer':          # the viewer leaves the key code (0 after a normal return)
            words = [self._pstr(uc, words[0], words[1])]
            self._put(uc, ds + 0xDE88, [answer or 0, 0])
        elif extra == 'page':            # the drawing of a record: the caller's frame; the cursor is the byte at bp-1
            words = [uc.mem_read(SS_SEG * 16 + (words[0] - 1 & 0xFFFF), 1)[0]]
        self.calls.append((name, *words))

    def _tramp(self):
        for t in range(0x2000, 0xD000, 0x10):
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
        rel = (offset - (t0 + 3)) & 0xFFFF
        uc.mem_write(CS * 16 + t0, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
        end = CS * 16 + t0 + 3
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
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
