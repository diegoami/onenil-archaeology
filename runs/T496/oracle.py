"""T496 (from T492's harness): three routines of the squad screen run as machine code (rebuilt from the committed listings): `1B55:5A60` (the screen that follows `5975`: F274), `1B55:5B3C` (the scan for a free player row: F156) and
`1B55:5E79` (the generator of a new player for a club, named by F172 and F462).
Every callee is a stub: a `ret n`/`retf n` at its entry that Python watches (it records the words it reads off the stack, answers AX from the script). The stub of `232A:0EC4` (the screen's key read) may also set two bytes of the
data segment, `DS:DE88` and `DS:12E0`: a script answer that is a tuple (AX, the byte of `DE88`, the byte of `12E0`). A divide fault is caught by an interrupt hook that stops the run: the run then answers {'fault': the vector}.

The stack is a whole 64 KiB segment filled with junk before the arguments are pushed, so that every byte a routine writes (its frame) shows. The instructions each routine executes are recorded (`covered`)."""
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


T256 = _load('t496_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x40000 ... 0xD0000) and apart from the stack segment; offsets wrap at 16 bits inside it
    'rows15': (0x4000, 0x10000),        # the 15-byte contract rows of the players (`DS:D7BE`, player 0 at the pointer)
    'rows8': (0x5000, 0x10000),         # the 8-byte player rows (`DS:D7BA`, player 0 at the pointer)
    'club62': (0x6000, 0x10000),        # the 62-byte club records (the first club is number 1)
    'b6': (0x7000, 0x10000),            # the byte table by club (`DS:D7B6`, the club 1 at the pointer)
    'rec': (0x8000, 0x10000),           # the week-state record (`DS:D7D2`, 40 bytes for each manager)
    'ae': (0xA000, 0x10000),            # the byte table by player (`DS:D7AE`)
    'aa': (0xB000, 0x10000),            # the byte table by player (`DS:D7AA`: the name class)
    'c8': (0xC000, 0x10000),            # the table of 4-byte entries (`DS:DCC8`)
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'club62': ('club62', 0xD7C2, 0x80), 'rows8': ('rows8', 0xD7BA, 0x40), 'rows15': ('rows15', 0xD7BE, 0x60), 'rec': ('rec', 0xD7D2, 0x200), 'b6': ('b6', 0xD7B6, 0x30), 'ae': ('ae', 0xD7AE, 0x50),
    'aa': ('aa', 0xD7AA, 0x70), 'c8': ('c8', 0xDCC8, 0x90),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x232A, 0x076D): ('232A:076D', 2, 1, True), (0x232A, 0x0098): ('232A:0098', 6, 3, True), (0x232A, 0x052F): ('232A:052F', 8, 4, True), (0x232A, 0x041B): ('232A:041B', 0xE, 7, True),
    (0x232A, 0x0203): ('232A:0203', 6, 3, True), (0x26C9, 0x0A12): ('26C9:0A12', 0xA, 5, True), (0x232A, 0x099B): ('232A:099B', 0, 0, True), (0x232A, 0x0EC4): ('232A:0EC4', 6, 3, True),
    (0x26C9, 0x0C6F): ('26C9:0C6F', 2, 1, True), (0x26C9, 0x0BFE): ('26C9:0BFE', 8, 4, True), (0x24BC, 0x0222): ('24BC:0222', 8, 4, True), (0x24BC, 0x0D1C): ('24BC:0D1C', 2, 1, True),
    (0x1B55, 0x59C1): ('1B55:59C1', 2, 1, False), (0x1B55, 0x5CFB): ('1B55:5CFB', 2, 1, True), (0x1B55, 0x5A60): ('1B55:5A60', 2, 1, True), (0x1B55, 0x5B3C): ('1B55:5B3C', 0, 0, False),
    (0x1B55, 0x4E81): ('1B55:4E81', 2, 1, True), (0x1B55, 0x1B8E): ('1B55:1B8E', 2, 1, True), (0x1B55, 0x5E5C): ('1B55:5E5C', 0, 0, False), (0x1B55, 0x5CA9): ('1B55:5CA9', 4, 2, True),
    (0x1B55, 0x535B): ('1B55:535B', 2, 1, True), (0x1B55, 0x5284): ('1B55:5284', 2, 1, True), (0x1B55, 0x5C2F): ('1B55:5C2F', 2, 1, False), (0x1B55, 0x53FB): ('1B55:53FB', 2, 1, True),
}
EFFECTS = {'232A:0EC4': (0xDE88, 0x12E0)}       # the bytes of the data segment a stub's answer may set: a script answer that is a tuple (AX, the first byte, the second byte)
ENTRIES = {         # name: (segment, offset, far, the number of words pushed, the stubs, the last instruction address of the routine, the regions it uses, whether DX is compared, the size of its frame's locals, the instructions a run may take)
    '5A60': (0x1B55, 0x5A60, True, 1, ['1B55:59C1', '232A:0098', '232A:052F', '232A:041B', '232A:0203', '26C9:0A12', '232A:099B', '232A:0EC4'], 0x5B39, [], True, 6, 30000),
    '5B3C': (0x1B55, 0x5B3C, False, 0, ['232A:076D'], 0x5B7D, ['rows8'], True, 4, 60000),
    '5E79': (0x1B55, 0x5E79, True, 2, ['1B55:5CFB', '1B55:5A60', '1B55:5B3C', '232A:076D', '26C9:0C6F', '26C9:0BFE', '1B55:4E81', '1B55:1B8E', '1B55:5E5C', '24BC:0222', '1B55:5CA9', '1B55:535B', '24BC:0D1C',
                                          '1B55:5284', '1B55:5C2F', '1B55:53FB'], 0x616D, ['rows8', 'rows15', 'club62', 'rec', 'b6', 'ae', 'aa', 'c8'], True, 0x10C, 30000),
}
PARTS = [(0x1B55, ['seg_1B55_09.asm'])]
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
    """One emulator holding the listings; before each run the stubs of that routine replace the entries of its callees (and the other stubs' entries hold the listing's bytes again). The instruction hook
    runs only inside the routines' own address ranges (it records the addresses executed) and at the stubs' entries."""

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
        for name, (seg, offset, far, nargs, stubs, last, regions, dx, frame, steps) in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=seg * 16 + offset, end=seg * 16 + last, user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        if name == self.current:
            self.covered[name].add(address - ENTRIES[name][0] * 16)

    def _stubs(self, uc, routine):
        """The entries of the stubs of `routine` hold `ret n`; every other stub's entry holds the listing's bytes (zero where there is none)."""
        self.at = {}
        entry = ENTRIES[routine]
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in entry[4]:
                uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                self.at[address] = (name, count, 4 if far else 2)
        uc.ctl_flush_tb()          # a translated block of an earlier stub set must not run

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, count, skip = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
        self.calls.append((name, *reversed(words)))
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else 0
        if name in EFFECTS and isinstance(answer, (tuple, list)):
            for at, value in zip(EFFECTS[name], answer[1:]):
                uc.mem_write(DS_SEG * 16 + at, bytes([value & 0xFF]))
            answer = answer[0]
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=None):
        """`args` the words in the order pushed (already placed in `ss` by `place_args`), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `ss` the 64 KiB stack image, `script` {stub: [answers]},
        `offsets` {region: offset of its far pointer}, `ax` the value of AX at the entry."""
        if self.fault is not None:
            self.uc = None          # the emulator that stopped in a fault is not used again (its state is in the middle of the exception): a new one is built
        if self.uc is None:
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds, offsets)))
        regions = regions or {}
        for key in ENTRIES[name][6]:
            seg, size = REGIONS[key]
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
            uc.emu_start(t, end, count=ENTRIES[name][9] if max_steps is None else max_steps)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        out = {'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'ss': bytearray(uc.mem_read(SS_SEG * 16, 0x10000)),
               'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in ENTRIES[name][6]}}
        if self.fault is not None:
            return {**out, 'fault': self.fault, 'ax': None, 'dx': None, 'balanced': None}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {**out, 'fault': None, 'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs}


DX0 = 0xDEAD     # DX at the entry of every run
