"""T484 (from T476's harness): four finance routines of segment 06E8, run as machine code (rebuilt from the committed listings): `06E8:021A` (the sum of the cost per game of the four staff of the manager's
club: the weekly staff salaries of F129), `06E8:2B23` (does the club have room for another player of a position: F190 item 7), `06E8:2D45` (does the club need a goalkeeper: F189 item 3) and `06E8:3B6B` (the
young player's contract screen: F207, F326). `06E8:01DF` (the cost per game of one staff entry), which `021A` calls, runs for real and is checked here too (as an entry of its own); every callee of `3B6B` is
a stub: a `ret n`/`retf n` at its entry that Python watches (it records the words it reads off the stack and answers AX from the script, and applies the effects the script names: bytes of the data segment, bytes
of a region, DX, a byte through the far pointer the call is given).

The stack is a whole 64 KiB segment filled with junk before the arguments are pushed, so that every byte a routine writes (its frame) shows."""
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


T256 = _load('t484_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
CS_SEG = 0x06E8
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x38640) and below the stack segment; the offsets wrap at 16 bits inside it
    'rows15': (0x4000, 0x10000),        # the 15-byte contract rows of the players (`DS:D7BE`, player 0 at the pointer)
    'rows8': (0x5000, 0x10000),         # the 8-byte player rows (`DS:D7BA`, player 0 at the pointer)
    'club62': (0x6000, 0x10000),        # the 62-byte club records (the first club is number 1)
    'staff': (0x7000, 0x10000),         # the 4-byte staff entries (`DS:DCC8`, entry 0 at the pointer)
    'rec': (0x8000, 0x10000),           # the state record (byte +4 the manager shown)
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'club62': ('club62', 0xD7C2, 0x80), 'rows8': ('rows8', 0xD7BA, 0x40), 'rows15': ('rows15', 0xD7BE, 0x60), 'rec': ('rec', 0xD7D2, 0x200), 'staff': ('staff', 0xDCC8, 0x300),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, kind: 'stub' (a `ret n` at its entry) or 'watch' (the listing's bytes run, only the call is recorded))
    (0x06E8, 0x01DF): ('06E8:01DF', 2, 1, True, 'watch'),       # called near after `push cs`: a far return
    (0x1B55, 0x49D7): ('1B55:49D7', 2, 1, True, 'stub'), (0x232A, 0x052F): ('232A:052F', 8, 4, True, 'stub'), (0x0AB9, 0x95B3): ('0AB9:95B3', 2, 1, True, 'stub'),
    (0x1B55, 0x724A): ('1B55:724A', 4, 2, True, 'stub'), (0x1B55, 0x44DC): ('1B55:44DC', 2, 1, True, 'stub'), (0x232A, 0x041B): ('232A:041B', 0xE, 7, True, 'stub'),
    (0x1B55, 0x483C): ('1B55:483C', 2, 1, True, 'stub'), (0x232A, 0x07C9): ('232A:07C9', 4, 2, True, 'stub'), (0x26C9, 0x0A12): ('26C9:0A12', 0xA, 5, True, 'stub'),
    (0x232A, 0x099B): ('232A:099B', 0, 0, True, 'stub'), (0x232A, 0x0EC4): ('232A:0EC4', 6, 3, True, 'stub'), (0x232A, 0x0098): ('232A:0098', 6, 3, True, 'stub'),
}
YOUNG_STUBS = ['1B55:49D7', '232A:052F', '0AB9:95B3', '1B55:724A', '1B55:44DC', '232A:041B', '1B55:483C', '232A:07C9', '26C9:0A12', '232A:099B', '232A:0EC4', '232A:0098']
ENTRIES = {         # name: (segment, offset, far, the number of words pushed, the stubs, the watched real callees, the regions it uses, whether AX and DX are compared, the size of its frame's locals)
    '021A': (CS_SEG, 0x021A, False, 0, [], ['06E8:01DF'], ['club62', 'rec', 'staff'], True, 0xE),
    '01DF': (CS_SEG, 0x01DF, True, 1, [], [], ['staff'], True, 0xA),
    '2B23': (CS_SEG, 0x2B23, False, 2, [], [], ['club62', 'rows8'], True, 0x10),
    '2D45': (CS_SEG, 0x2D45, False, 1, [], [], ['club62', 'rows8'], True, 0xA),
    '3B6B': (CS_SEG, 0x3B6B, True, 1, YOUNG_STUBS, [], ['rows8', 'rows15'], True, 0x10C),
}
ROW15_PEEKS = {'1B55:49D7': (9, 0xD)}      # the bytes of the contract row of the player (`DS:D7BE` + 15 * the first word) a stub records after its words and peeks
PEEKS = {'232A:0EC4': (0xDE88, 0x9A2A)}      # the bytes of the data segment a stub records when it is called, after the words: the key and the toggled byte `0EC4` is called with
DX0 = 0xDEAD     # DX at the entry of every run
CALLS_MAX = 3000000      # the instructions a run may take
PARTS = [(CS_SEG, ['seg_06E8_01.asm', 'seg_06E8_04.asm', 'seg_06E8_05.asm', 'seg_06E8_06.asm'])]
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
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(data_image())


def with_pointers(ds, offsets=None):
    """The data segment with the far pointers of the regions set (the harness writes them before each run); `offsets` {pointer: the offset it holds} replaces the default offset of a pointer."""
    ds = bytearray(ds)
    for key, (region, at, off) in POINTERS.items():
        off = (offsets or {}).get(key, off)
        ds[at:at + 4] = off.to_bytes(2, 'little') + REGIONS[region][0].to_bytes(2, 'little')
    return ds


def junk_stack(seed):
    """The stack segment before anything is pushed: nonzero junk that depends on the seed (every byte a routine writes then differs from it, unless it writes the same byte)."""
    return bytearray((a * 37 + seed * 101) % 251 + 1 for a in range(0x10000))


def place_args(ss, args):
    """Push the words `args` (in the order pushed) into the stack image from START down; returns the stack pointer."""
    sp = START
    for word in args:
        sp -= 2
        ss[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')
    return sp


class Helpers:
    """One emulator holding the listings; before each run the stubs of that routine replace the entries of its callees (and the other stubs' entries hold the listing's bytes again)."""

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

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _stubs(self, uc, routine):
        """The entries of the stubs of `routine` hold `ret n`; every other stub's entry holds the listing's bytes; the watched callees' entries are only watched."""
        self.at = {}
        entry = ENTRIES[routine]
        for (seg, off), (name, pops, count, far, kind) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if kind == 'stub' and name in entry[4]:
                uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                self.at[address] = (name, count, 4 if far else 2, True)
            elif kind == 'watch' and name in entry[5]:
                self.at[address] = (name, count, 4 if far else 2, False)
        uc.ctl_flush_tb()          # a translated block of an earlier stub set must not run

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip, stub = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            call = (name, *reversed(words), *(uc.mem_read(DS_SEG * 16 + a, 1)[0] for a in PEEKS.get(name, ())))
            if name in ROW15_PEEKS:
                row = (int.from_bytes(uc.mem_read(DS_SEG * 16 + 0xD7BE, 2), 'little') + 15 * call[1]) & 0xFFFF
                call += tuple(uc.mem_read(REGIONS['rows15'][0] * 16 + ((row + k) & 0xFFFF), 1)[0] for k in ROW15_PEEKS[name])
            self.calls.append(call)
            if not stub:
                return
            queue = self.script.get(name, [])
            answer = queue.pop(0) if queue else 0
            effects = {}
            if isinstance(answer, tuple):
                answer, effects = answer
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)
            for a, v in effects.get('ds', {}).items():
                uc.mem_write(DS_SEG * 16 + a, bytes([v]))
            for key, bytes_ in effects.get('regions', {}).items():       # bytes of a region, by their offsets in it
                for a, v in bytes_.items():
                    uc.mem_write(REGIONS[key][0] * 16 + a, bytes([v]))
            if 'dx' in effects:                    # the callee leaves DX (a function that returns a long)
                uc.reg_write(X.UC_X86_REG_DX, effects['dx'] & 0xFFFF)
            if 'poke' in effects:                  # `232A:0EC4(segment, offset, max)`: the byte it steps through the far pointer it is given
                uc.mem_write(call[1] * 16 + call[2], bytes([effects['poke'] & 0xFF]))

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=CALLS_MAX):
        """`args` the words in the order pushed (already placed in `ss` by `place_args`), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `ss` the 64 KiB stack image, `script` {stub: [answers]},
        `offsets` {region: offset of its far pointer}, `ax` the value of AX at the entry."""
        if self.uc is None:
            self.uc = self._build()
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
        uc = self.uc
        self._stubs(uc, name)
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds, offsets)))
        regions = regions or {}
        for key, (seg, size) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        seg, offset, far, nargs = ENTRIES[name][:4]
        sp = START - 2 * nargs
        t0 = self._tramp(seg)
        t = seg * 16 + t0
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (t0 + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_DX, DX0), (X.UC_X86_REG_CX, 0xBABE)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'ss': bytearray(uc.mem_read(SS_SEG * 16, 0x10000)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in ENTRIES[name][6]}}
