"""T556 (from T548's harness): the offer for a human club's player (`06E8:36EA`), the season end's contract question (`06E8:30CB`), the club's history screen (`06E8:1E98`), the chairman's funds and debt test
(`1B55:3673`, `36B5`) and the fixtures screen of a game week (`1B55:42D7`), run as machine code (rebuilt from the committed listings).

The screens, the text printers, the key readers, the questions, the draws, the list builders and the other findings' routines are stubs: a `retf n` or `ret n` at their entry that Python watches (it records the words
read off the stack and the string a pointer points at, and applies the scripted answer). Everything else the routines call runs as machine code: the offer text `35FB` and `342F`, the debt test with `364E` and `35F5`, the
sale's bookkeeping (`6447`, `6308`, `6350`, `3576`, `346F`, `2CEA`, `3378`, `5C6E`), `1D4F`, `1D94`, `1E05`, `0098` and the runtime's copies, strings, set test and long arithmetic.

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


T256 = _load('t556_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: segment: every region is a whole 64 KiB segment (two names share a segment only where no routine uses both)
    'p8': 0x4000,        # the players' 8-byte records, `DS:D7BA`
    'cal': 0x4000,       # the calendar, `DS:D7CA`
    'p15': 0x5000,       # the players' 15-byte records, `DS:D7BE`
    'clubs': 0x6000,     # the clubs' 62-byte records, `DS:D7C2`
    'game': 0x7000,      # the week-state record, `DS:D7D2`
    'fin': 0x8000,       # the finance records, `DS:DCC4`
    'log': 0xA000,       # the transfer logs, `DS:DCE2`
    'rec': 0xB000,       # the clubs' 46-byte best-player records, `DS:DCC0`
    'region': 0xC000,    # the four-byte records `364E` reads, `DS:DCC8`
    'nat': 0xD000,       # the players' nationality letters, `DS:D7AA`
    'names': 0xE000,     # the clubs' names, `DS:D7B2`
    'scr': 0xF000,       # the screen buffers, `DS:DD5C`, `DD60`, `DD58`
}
POINTERS = {'p8': 0xD7BA, 'cal': 0xD7CA, 'p15': 0xD7BE, 'clubs': 0xD7C2, 'game': 0xD7D2, 'fin': 0xDCC4, 'log': 0xDCE2, 'rec': 0xDCC0, 'region': 0xDCC8, 'nat': 0xD7AA, 'names': 0xD7B2}
SCREENS = {'dd5c': 0xDD5C, 'dd60': 0xDD60, 'dd58': 0xDD58}          # the three screen pointers: all in the region `scr`
DS_SIZE = 0x10000
START = 0xFFF0
FRAME = 0x8000                    # the caller's frame pointer in the stack segment (the second argument of `36EA`)
INIT = {'ax': 0xBEEF, 'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
# (segment, offset): (name, bytes popped, words read, what else it does, near)
STUBS = {
    (0x232A, 0x052F): ('232A:052F', 8, 4, None, False), (0x232A, 0x030C): ('232A:030C', 14, 7, 'paint', False), (0x232A, 0x041B): ('232A:041B', 14, 7, 'paint', False),
    (0x232A, 0x039D): ('232A:039D', 12, 6, 'write', False), (0x232A, 0x0283): ('232A:0283', 12, 6, 'write', False), (0x232A, 0x099B): ('232A:099B', 0, 0, 'key', False),
    (0x232A, 0x0FD7): ('232A:0FD7', 12, 6, 'pager', False), (0x232A, 0x0167): ('232A:0167', 10, 5, None, False), (0x24BC, 0x0702): ('24BC:0702', 4, 2, 'str', False),
    (0x24BC, 0x0D3F): ('24BC:0D3F', 0, 0, 'al', False), (0x0AB9, 0x95B3): ('0AB9:95B3', 2, 1, 'panel', False), (0x0AB9, 0xC0A3): ('0AB9:C0A3', 6, 3, 'al', False),
    (0x1B55, 0x0EE3): ('1B55:0EE3', 6, 3, 'colour', False), (0x1B55, 0x1542): ('1B55:1542', 6, 3, 'colour', False), (0x1B55, 0x44DC): ('1B55:44DC', 2, 1, 'surname', False),
    (0x1B55, 0x724A): ('1B55:724A', 4, 2, 'al', False), (0x1B55, 0x101E): ('1B55:101E', 8, 4, None, False), (0x1B55, 0x485D): ('1B55:485D', 2, 1, 'value', False),
    (0x1B55, 0x49D7): ('1B55:49D7', 2, 1, 'al', False), (0x232A, 0x076D): ('232A:076D', 2, 1, 'ax', False), (0x1B55, 0x265B): ('1B55:265B', 2, 1, 'ax', False),
    (0x1B55, 0x6557): ('1B55:6557', 2, 1, None, False), (0x1B55, 0x67BD): ('1B55:67BD', 6, 3, None, False), (0x06E8, 0x3082): ('06E8:3082', 10, 5, 'al', False),
    (0x1B55, 0x142B): ('1B55:142B', 4, 2, 'label', False), (0x1B55, 0x167D): ('1B55:167D', 8, 4, None, False), (0x1B55, 0x421A): ('1B55:421A', 2, 1, 'list', False),
    (0x1B55, 0x791E): ('1B55:791E', 2, 1, 'list', False), (0x1B55, 0x4119): ('1B55:4119', 2, 1, None, False),
}
SCREEN = ['232A:052F']
PRINTERS = ['232A:030C', '232A:041B', '232A:039D', '232A:0283']
OFFER = SCREEN + PRINTERS + ['232A:099B', '24BC:0702', '24BC:0D3F', '0AB9:95B3', '1B55:0EE3', '1B55:44DC', '1B55:724A', '1B55:101E', '1B55:485D', '1B55:49D7', '232A:076D', '1B55:265B', '1B55:6557']
ENTRIES = {         # name: (segment, offset, near, the number of words pushed, the stubs, the last instruction address, the regions it uses, the bytes its `ret` pops)
    '36EA': (0x06E8, 0x36EA, True, 2, OFFER, 0x3A1A, ['p8', 'p15', 'clubs', 'game', 'fin', 'log', 'rec', 'region', 'nat', 'scr'], 4),
    '30CB': (0x06E8, 0x30CB, True, 5, ['06E8:3082', '1B55:67BD', '0AB9:C0A3'], 0x3120, ['p15', 'clubs'], 10),
    '1E98': (0x06E8, 0x1E98, False, 1, SCREEN + PRINTERS + ['1B55:0EE3', '1B55:1542', '1B55:44DC'], 0x2204, ['p8', 'p15', 'clubs', 'game', 'rec', 'nat', 'names', 'scr'], 2),
    '3673': (0x1B55, 0x3673, False, 1, [], 0x36B2, ['fin'], 2),
    '36B5': (0x1B55, 0x36B5, False, 1, ['1B55:265B'], 0x3711, ['fin', 'clubs', 'region'], 2),
    '42D7': (0x1B55, 0x42D7, False, 1, SCREEN + PRINTERS + ['232A:099B', '232A:0FD7', '232A:0167', '1B55:142B', '1B55:167D', '1B55:421A', '1B55:791E', '1B55:4119'], 0x44D9,
             ['cal', 'clubs', 'game', 'scr'], 2),
}
PARTS = [(0x06E8, [f'seg_06E8_{i:02d}.asm' for i in range(1, 7)]), (0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]), (0x232A, [f'seg_232A_{i:02d}.asm' for i in range(1, 3)]),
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
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=entry[0] * 16 + entry[1], end=entry[0] * 16 + entry[5], user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        for entry_name, entry in ENTRIES.items():       # (`36EA` also runs `3673` and `36B5`: the instructions count for the routine they belong to)
            if entry[0] * 16 + entry[1] <= address <= entry[0] * 16 + entry[5]:
                self.covered[entry_name].add(address - entry[0] * 16)

    def _stubs(self, uc, routine):
        self.at = {}
        for (seg, off), (name, pops, count, extra, near) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][4]:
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
            self._put(uc, ds + 0xDE88, [1 if answer is None else answer])
        elif extra == 'pager':           # (far pointer to the cursor byte, far pointer to the top word, 16, the number of rows): writes both
            cursor_at, top_at = words[0] * 16 + words[1], words[2] * 16 + words[3]
            cursor, top = uc.mem_read(cursor_at, 1)[0], self._word(uc, top_at)
            words = [cursor, top, words[4], words[5]]
            if answer is not None:
                self._put(uc, cursor_at, [answer[0]])
                self._put(uc, top_at, answer[1].to_bytes(2, 'little'))
        elif extra == 'panel':           # the player's panel is drawn into the buffer DS:DD5C points at: a scripted (offset, byte)
            if answer is not None:
                off, seg = self._word(uc, ds + 0xDD5C), self._word(uc, ds + 0xDD5E)
                self._put(uc, seg * 16 + (off + answer[0] & 0xFFFF), [answer[1]])
        elif extra == 'str':
            words = [self._pstr(uc, words[0], words[1])]
        elif extra == 'colour':          # (values, row, column): the callee leaves a colour in DS:DD64
            self._put(uc, ds + 0xDD64, (answer or 0).to_bytes(2, 'little'))
        elif extra in ('label', 'surname'):          # the result pointer lies under the arguments the callee pops
            popped = {'label': 2, 'surname': 1}[extra]
            off, seg = self._word(uc, SS_SEG * 16 + sp + 4 + 2 * popped), self._word(uc, SS_SEG * 16 + sp + 6 + 2 * popped)
            self._write_pstr(uc, seg, off, bytes(answer or b''))
            words = [words[0] & 0xFF, words[1] & 0xFF] if extra == 'label' else words
        elif extra == 'al':
            uc.reg_write(X.UC_X86_REG_AX, (uc.reg_read(X.UC_X86_REG_AX) & 0xFF00) | (answer or 0))
            if name == '1B55:724A':                  # the position byte is pushed with AH stale
                words = [words[0], words[1] & 0xFF]
        elif extra == 'ax':
            uc.reg_write(X.UC_X86_REG_AX, 1 if answer is None else answer)
        elif extra == 'value':           # the transfer value in DX:AX; the player's byte +4 at the call is recorded
            value = 0 if answer is None else answer
            uc.reg_write(X.UC_X86_REG_AX, value & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_DX, value >> 16 & 0xFFFF)
            off, seg = self._word(uc, ds + 0xD7BA), self._word(uc, ds + 0xD7BC)
            words = [words[0], uc.mem_read(seg * 16 + (off + 8 * words[0] + 4 & 0xFFFF), 1)[0]]
        elif extra == 'list':            # the list builders write the number of clubs DS:D686 and the clubs from DS:D4FC
            clubs = answer or []
            self._put(uc, ds + 0xD686, len(clubs).to_bytes(2, 'little'))
            self._put(uc, ds + 0xD4FC, bytes(clubs))
        self.calls.append((name, *words))

    def _free(self, seg):
        for t in range(0x2000, 0xF000, 0x10):
            if not any(seg * 16 + t + i in self.image for i in range(8)):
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
        seg, offset, near, nargs, _, _, used, pops = ENTRIES[name]
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for key in used:
            uc.mem_write(REGIONS[key] * 16, bytes(regions[key]))
        back = self._free(seg)
        frame = back.to_bytes(2, 'little') + (b'' if near else seg.to_bytes(2, 'little'))       # the return address: near, or far into the same segment
        sp = START - 2 * nargs - len(frame)
        uc.mem_write(SS_SEG * 16, bytes(ss))
        uc.mem_write(SS_SEG * 16 + sp, frame)
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, seg),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, INIT['ax']), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']),
                       (X.UC_X86_REG_SI, INIT['si']), (X.UC_X86_REG_DI, INIT['di']), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, seg * 16 + back, count=MAX_STEPS)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        if self.fault is not None:
            return {'error': f'the interrupt {self.fault}'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, back):
            return {'error': 'did not return'}
        return {'calls': list(self.calls), 'ds': bytes(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key] * 16, 0x10000)) for key in used},
                'ss': bytes(uc.mem_read(SS_SEG * 16 + FRAME - 0x10, 0x10)),
                'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + len(frame) + pops}
