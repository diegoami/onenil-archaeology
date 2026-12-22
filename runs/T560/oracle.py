"""T560 (from T548's and T552's harnesses): five routines of the segment `0006` and one of the segment `1B55` run as machine code (rebuilt from the committed listings): the manager's name prompt (`0006:0002`),
the viewer of a past season (`0006:14E2`), the history page's round name (`0006:16B7`), its club field (`0006:175A`) and the page itself (`0006:17DC`), and the load of a game file by name (`1B55:7A5D`).

The line editor `0C5C`, the open test `1250`, the game file's writer and loader, the screen decoder, the printers, the menu and the menu's screens, the name-field drawer `0EE3` and the key wait `0702` are
stubs: a `retf n` or `ret n` at their entry that Python watches (it records the words read off the stack and the string a pointer points at, and applies the scripted answer: the text the editor leaves,
the open test's answer, the menu's row and key, the bytes a load leaves). Everything else the routines call runs as machine code: `232A:0098` and `07C9`, `1B55:00C1`, and the runtime's strings, the
character routines and the number conversion (`26C9`); `17DC` runs `175A` and `16B7` for real.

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


T256 = _load('t560_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment
    'scr': 0x4000,       # the screen buffer, `DS:DD5C` (only its pointer is read: the printers are stubs)
    'ini': 0x5000,       # the managers' initials, `DS:DCD4`
    'game': 0x6000,      # the week-state record, `DS:D7D2`
    'nat': 0x7000,       # the managers' nationality bytes, `DS:DCD0`
    'names': 0xB000,     # the clubs' names, `DS:D7B2`
    'pool': 0xC000,      # the managers' names, `DS:DCCC`
    'hist': 0xF000,      # the history block, `DS:DCBC`
}
POINTERS = {'scr': 0xDD5C, 'ini': 0xDCD4, 'game': 0xD7D2, 'nat': 0xDCD0, 'names': 0xD7B2, 'pool': 0xDCCC, 'hist': 0xDCBC}
SHOWN = (0xDD58, 0xB800)          # the far pointer of the shown screen: only its value is read
DS_SIZE = 0x10000
START = 0xFFF0
FRAME = 0x8000                    # the grandparent's frame pointer in the stack segment (the argument of `16B7`, `175A`, `17DC`: the cursor is the byte below it)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, words read, what else it does, near)
STUBS = {
    (0x232A, 0x0C5C): ('232A:0C5C', 12, 6, 'editor', False), (0x232A, 0x1250): ('232A:1250', 4, 2, 'open', False), (0x24BC, 0x0702): ('24BC:0702', 4, 2, 'str', False),
    (0x1B55, 0x0DE2): ('1B55:0DE2', 0, 0, None, False), (0x1B55, 0x7A5D): ('1B55:7A5D', 4, 2, 'name', False), (0x232A, 0x052F): ('232A:052F', 8, 4, None, False),
    (0x1B55, 0x795A): ('1B55:795A', 0, 0, 'path', False), (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint', False), (0x232A, 0x030C): ('232A:030C', 14, 7, 'paint', False),
    (0x232A, 0x039D): ('232A:039D', 12, 6, 'write', False), (0x232A, 0x0203): ('232A:0203', 6, 3, None, False), (0x0006, 0x1197): ('0006:1197', 0, 0, None, True),
    (0x232A, 0x0507): ('232A:0507', 14, 7, None, False), (0x0006, 0x144B): ('0006:144B', 0, 0, None, True), (0x1B55, 0x345A): ('1B55:345A', 4, 2, None, False),
    (0x232A, 0x0F8B): ('232A:0F8B', 6, 3, 'menu', False), (0x1B55, 0x3108): ('1B55:3108', 0, 0, None, False), (0x01EF, 0x4743): ('01EF:4743', 2, 1, None, False),
    (0x01EF, 0x48DB): ('01EF:48DB', 0, 0, None, False), (0x01EF, 0x1D7A): ('01EF:1D7A', 0, 0, None, False), (0x0006, 0x07A1): ('0006:07A1', 2, 1, None, False),
    (0x0006, 0x0F7B): ('0006:0F7B', 0, 0, None, True), (0x24BC, 0x1054): ('24BC:1054', 0, 0, None, False), (0x1B55, 0x0EE3): ('1B55:0EE3', 6, 3, 'colour', False),
    (0x1B55, 0x0C3A): ('1B55:0C3A', 4, 2, 'load', False), (0x232A, 0x1194): ('232A:1194', 2, 1, 'al', False),
}
VIEWER = ['232A:1250', '24BC:0702', '1B55:0DE2', '1B55:7A5D', '232A:052F', '1B55:795A', '232A:041B', '232A:0203', '0006:1197', '232A:0507', '0006:144B', '1B55:345A', '232A:0F8B', '1B55:3108',
          '01EF:4743', '01EF:48DB', '0006:07A1', '01EF:1D7A', '0006:0F7B', '24BC:1054']
ENTRIES = {         # name: segment, offset, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops, far
    '0002': (0x0006, 0x0002, 6, ['232A:0C5C'], 0x010F, ['pool', 'ini', 'nat'], 12, False),
    '14E2': (0x0006, 0x14E2, 2, VIEWER, 0x16B4, ['game'], 4, False),
    '16B7': (0x0006, 0x16B7, 5, [], 0x1757, ['hist', 'game'], 6, False),
    '175A': (0x0006, 0x175A, 5, ['1B55:0EE3', '232A:039D'], 0x17D7, ['hist', 'game', 'names'], 10, False),
    '17DC': (0x0006, 0x17DC, 1, ['232A:041B', '232A:030C', '232A:039D', '1B55:0EE3'], 0x1A2C, ['hist', 'game', 'names'], 2, False),
    '7A5D': (0x1B55, 0x7A5D, 2, ['1B55:0C3A', '232A:1194'], 0x7B16, [], 4, True),
}
INSIDE = {'17DC': ('175A', '16B7')}       # the routines that run for real inside another: their instructions count there too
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
        for name, (seg, off, _, _, last, _, _, _) in ENTRIES.items():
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

    def _put(self, uc, linear, data):
        uc.mem_write(linear, bytes(data))

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(n + 1))      # the offset wraps at 16 bits

    def _write(self, uc, seg, off, data):
        for i, b in enumerate(data):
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
        al = lambda v: uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | v)
        if extra == 'paint':             # (colour, string, row, column, buffer pointer): the colour goes to DS:DD64
            words = [words[0] & 0xFF, self._pstr(uc, words[1], words[2]), words[3] & 0xFF, words[4] & 0xFF, words[5], words[6]]
            self._put(uc, ds + 0xDD64, [words[0], 0])
        elif extra == 'write':           # (string, row, column, buffer pointer): painted in the colour DS:DD64
            words = [self._word(uc, ds + 0xDD64), self._pstr(uc, words[0], words[1]), words[2] & 0xFF, words[3] & 0xFF, words[4], words[5]]
        elif extra == 'editor':          # (the buffer's pointer, the length, the column, the end column, the row): the script writes the buffer's bytes
            seg, off = words[0], words[1]
            words = [self._pstr(uc, seg, off), words[2], words[3] & 0xFF, words[4], words[5] & 0xFF]
            if answer is not None:
                self._write(uc, seg, off, answer)
        elif extra == 'open':            # the open test: the name, AL the answer
            words = [self._pstr(uc, words[0], words[1])]
            al(1 if answer is None else answer)
        elif extra == 'name':            # the load by name, inside the viewer: the script writes byte +4 of the week-state record
            words = [self._pstr(uc, words[0], words[1]), uc.mem_read(ds + 0x8606, 1)[0]]
            if answer is not None:
                self._put(uc, self._word(uc, ds + 0xD7D4) * 16 + (self._word(uc, ds + 0xD7D2) + 4 & 0xFFFF), [answer])
        elif extra == 'str':
            words = [self._pstr(uc, words[0], words[1])]
        elif extra == 'path':            # the result pointer lies under what the callee pops: a string written there
            off, seg = self._word(uc, SS_SEG * 16 + sp + 4), self._word(uc, SS_SEG * 16 + sp + 6)
            text = answer or b''
            self._write(uc, seg, off, bytes([len(text)]) + text)
        elif extra == 'menu':            # the menu moves the row DS:(its argument) and leaves the key; the viewer's flag DS:8606 is noted
            flag = uc.mem_read(ds + 0x8606, 1)[0]
            row, key = (uc.mem_read(words[0] * 16 + words[1], 1)[0], 1) if answer is None else answer
            self._put(uc, words[0] * 16 + words[1], [row])
            self._put(uc, ds + 0xDE88, [key, 0])
            words = words + [flag]
        elif extra == 'colour':          # (values, row, column): the callee leaves a colour in DS:DD64
            self._put(uc, ds + 0xDD64, (answer or 0).to_bytes(2, 'little'))
        elif extra == 'load':            # 0C3A(1, 0): the names it sees, the bytes {address: byte} it leaves in DS, AL the success
            words = words + [self._pstr(uc, DS_SEG, 0xD73E), self._pstr(uc, DS_SEG, 0xD731)]
            ok, bytes_ = (1, {}) if answer is None else answer
            for at, v in bytes_.items():
                self._put(uc, ds + at, [v])
            al(ok)
        elif extra == 'al':
            al(answer or 0)
        self.calls.append((name, *words))

    def _tramp(self, cs):
        for t in range(0x2000, 0xD000, 0x10):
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
        cs, offset, nargs, _, _, used, pops, far = ENTRIES[name]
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
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
