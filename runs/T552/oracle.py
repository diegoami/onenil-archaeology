"""T552 (from T548's harness): six transfer routines of the segment `01EF` run as machine code (rebuilt from the committed listings): the club's answer to a bid (`07CC`), the scout's result page (`0DB2`),
the scout's conditions screen (`1569`) and the three staff routines, the sack (`2DDA`), the hire (`2E1C`) and the pool draw (`2E68`).

The screen decoder, the printers, the blit, the key reader, the navigators, the draw, the yes/no screen, the contract screen, the transfer bookkeeping (`6447`, `6350`, `2DC6`), the scout's walk (`13BD`) and the bid
gates (`0D49`) are stubs: a `retf n` or `ret n` at their entry that Python watches (it records the words read off the stack and the string a pointer points at, and applies the scripted answer: the key, the answer
in AL or AX, the cursor and page a navigator writes, the list the walk builds). `1B55:5CA9`, `5C6E`, `06E8:2CEA`, `232A:0098`, the runtime's strings and, inside `1569`, `0DB2` itself run as machine code.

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


T256 = _load('t552_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment (every region is a whole 64 KiB segment)
    'scr': 0x4000,       # the screen buffer, `DS:DD5C`
    'game': 0x6000,      # the week-state record, `DS:D7D2`
    'clubs': 0x7000,     # the clubs' 62-byte records, `DS:D7C2`
    'staff': 0x8000,     # the staff entries of 4 bytes, `DS:DCC8`
    'players': 0xB000,   # the players' 8-byte records, `DS:D7BA`
    'values': 0xA000,    # the players' 15-byte records, `DS:D7BE`
    'pool': 0xC000,      # the managers' names, `DS:DCCC`
    'fin': 0xD000,       # the finance records, `DS:DCC4`
    'log': 0xE000,       # the transfer logs, `DS:DCE2`
}
POINTERS = {'scr': 0xDD5C, 'game': 0xD7D2, 'clubs': 0xD7C2, 'staff': 0xDCC8, 'players': 0xD7BA, 'values': 0xD7BE, 'pool': 0xDCCC, 'fin': 0xDCC4, 'log': 0xDCE2}
SHOWN = (0xDD58, 0xB800)          # the far pointer of the shown screen: only its value is read (the blit is a stub)
DS_SIZE = 0x10000
CS = 0x01EF
START = 0xFFF0
FRAME = 0x8000                    # the caller's frame pointer in the stack segment (the argument of `07CC`)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, words read, what else it does, near)
STUBS = {
    (0x232A, 0x052F): ('232A:052F', 8, 4, None, False), (0x232A, 0x06E5): ('232A:06E5', 4, 2, 'ask', False), (0x0AB9, 0xC0A3): ('0AB9:C0A3', 6, 3, 'al', False),
    (0x1B55, 0x6447): ('1B55:6447', 10, 5, None, False), (0x1B55, 0x6350): ('1B55:6350', 8, 4, None, False), (0x06E8, 0x2DC6): ('06E8:2DC6', 4, 2, None, False),
    (0x01EF, 0x0626): ('01EF:0626', 4, 2, None, True), (0x232A, 0x0167): ('232A:0167', 10, 5, None, False), (0x232A, 0x0203): ('232A:0203', 6, 3, None, False),
    (0x0AB9, 0x95B3): ('0AB9:95B3', 2, 1, None, False), (0x26C9, 0x0A12): ('26C9:0A12', 10, 5, None, False), (0x232A, 0x099B): ('232A:099B', 0, 0, 'key', False),
    (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint', False), (0x232A, 0x0EC4): ('232A:0EC4', 6, 3, 'nav', False), (0x232A, 0x0FD7): ('232A:0FD7', 12, 6, 'pager', False),
    (0x24BC, 0x0702): ('24BC:0702', 4, 2, 'str', False), (0x01EF, 0x13BD): ('01EF:13BD', 2, 1, 'walk', True), (0x01EF, 0x0D49): ('01EF:0D49', 2, 1, 'bid', True),
    (0x232A, 0x076D): ('232A:076D', 2, 1, 'ax', False),
}
ENTRIES = {         # name: offset in 01EF, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops, far
    '07CC': (0x07CC, 1, ['232A:052F', '232A:06E5', '0AB9:C0A3', '1B55:6447', '1B55:6350', '06E8:2DC6'], 0x0B1C, ['scr', 'game', 'clubs', 'players', 'values', 'pool', 'fin', 'log'], 2, False),
    '0DB2': (0x0DB2, 5, ['232A:052F', '01EF:0626', '232A:0167', '232A:0203', '0AB9:95B3', '26C9:0A12', '232A:099B'], 0x0E7A, ['scr'], 10, False),
    '1569': (0x1569, 0, ['232A:052F', '232A:041B', '232A:0203', '26C9:0A12', '232A:099B', '232A:0EC4', '232A:0FD7', '24BC:0702', '01EF:13BD', '01EF:0D49', '01EF:0626', '232A:0167', '0AB9:95B3'],
             0x198D, ['scr', 'game', 'clubs', 'players'], 0, True),
    '2DDA': (0x2DDA, 2, [], 0x2E19, ['clubs', 'staff'], 4, False),
    '2E1C': (0x2E1C, 2, [], 0x2E65, ['clubs', 'staff'], 4, False),
    '2E68': (0x2E68, 1, ['232A:076D'], 0x2EF7, ['game', 'staff'], 2, False),
}
PARTS = [(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]), (0x06E8, [f'seg_06E8_{i:02d}.asm' for i in range(1, 7)]), (0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]),
         (0x232A, [f'seg_232A_{i:02d}.asm' for i in range(1, 3)]), (0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)])]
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
            parts = [p for p in parts if (ROOT / 'static/1-0-exe/code' / p).exists()]
            _IMAGE.update(T256.listing_bytes(seg, parts))
            for part in parts:                       # (the loader reads only single-quoted `pstr` lines; a string holding an apostrophe is written in double quotes)
                for m in re.finditer(r'^([0-9A-F]{4}) +pstr "(.*)"', (ROOT / 'static/1-0-exe/code' / part).read_text(), re.M):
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
        uc.mem_map(0, 0x110000)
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
        # the instructions of `0DB2` also count when it runs inside `1569`
        if name == self.current or (name == '0DB2' and self.current == '1569'):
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

    def _put_word(self, uc, linear, value):
        uc.mem_write(linear, (value & 0xFFFF).to_bytes(2, 'little'))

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
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else None
        ds = DS_SEG * 16
        if extra == 'paint':             # (colour, string, row, column, buffer pointer)
            words = [words[0] & 0xFF, self._pstr(uc, words[1], words[2]), words[3] & 0xFF, words[4] & 0xFF, words[5], words[6]]
        elif extra == 'key':             # the key reader leaves the key in DS:DE88
            uc.mem_write(ds + 0xDE88, bytes([1 if answer is None else answer, 0]))
        elif extra == 'ask':             # the yes/no screen: the string, the answer in AL; it leaves DS:DE88 = 0
            words = [self._pstr(uc, words[0], words[1])]
            uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | (answer or 0))
            uc.mem_write(ds + 0xDE88, b'\x00')
        elif extra == 'al':
            uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | (answer or 0))
        elif extra == 'ax':
            uc.reg_write(X.UC_X86_REG_AX, 1 if answer is None else answer)
        elif extra == 'str':
            words = [self._pstr(uc, words[0], words[1])]
        elif extra == 'nav':             # (the cursor's pointer, the count): the navigator writes the cursor byte
            if answer is not None:
                uc.mem_write(words[0] * 16 + words[1], bytes([answer]))
        elif extra == 'pager':           # (the cursor's pointer, the page's pointer, 20, the count): writes the row byte and the page word
            if answer is not None:
                uc.mem_write(words[0] * 16 + words[1], bytes([answer[0]]))
                self._put_word(uc, words[2] * 16 + words[3], answer[1])
        elif extra == 'walk':            # 13BD(bp): the count DS:D686 and the list, the caller's page word at bp-6 and the cursor DS:01E3 set to 1
            count_, players = (0, []) if answer is None else answer
            self._put_word(uc, ds + 0xD686, count_)
            for i, pid in enumerate(players):
                self._put_word(uc, ds + 0xD1DA + 2 * (i + 1), pid)
            self._put_word(uc, SS_SEG * 16 + (words[0] - 6 & 0xFFFF), 1)
            uc.mem_write(ds + 0x1E3, b'\x01')
        elif extra == 'bid':             # the gates and the bid screen: the scripted answer is the club byte the player ends with (None: unchanged)
            if answer is not None:
                seg, off = REGIONS['players'], self._word(uc, ds + 0xD7BA)
                uc.mem_write(seg * 16 + (off + 8 * words[0] & 0xFFFF), bytes([answer]))
        self.calls.append((name, *words))

    def _tramp(self, far):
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
        offset, nargs, _, _, used, pops, far = ENTRIES[name]
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for key in used:
            uc.mem_write(REGIONS[key] * 16, bytes(regions[key]))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        sp = START - 2 * nargs
        t0 = self._tramp(far)
        if far:
            code = b'\x9a' + offset.to_bytes(2, 'little') + CS.to_bytes(2, 'little') + b'\xf4'
        else:
            code = b'\xe8' + ((offset - (t0 + 3)) & 0xFFFF).to_bytes(2, 'little') + b'\xf4'
        uc.mem_write(CS * 16 + t0, code)
        end = CS * 16 + t0 + len(code) - 1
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
        return {'calls': list(self.calls), 'ax': uc.reg_read(X.UC_X86_REG_AX), 'ds': bytes(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key] * 16, 0x10000)) for key in used}, 'ss': bytes(uc.mem_read(SS_SEG * 16, 0x10000)),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + pops}
