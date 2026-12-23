"""T488 (from T484's harness): four squad routines run as machine code (rebuilt from the committed listings): `0AB9:8D6F` (the PLAYER DETAILS panel: F212, F213, F214), `1998:15FA` (the weekly loop that gives
every healthy-or-not player of a club with no fixture the injury step: F194), `1B55:20B1` (the setter of one (club, count) pair of the form state: F153) and `1B55:223F` (the per-match update of the
form counters and of the league table: F153, F159). Every callee of `8D6F` and of `15FA` is a stub: a `ret n`/`retf n` at its entry that Python watches (it records the words it reads off the stack and
answers AX from the script, and applies the effects the script names: bytes of the data segment, bytes of a region, DX). The other two routines call nothing.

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


T256 = _load('t488_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x28640 ... 0x38640) and apart from the stack segment; offsets wrap at 16 bits inside it
    'rows15': (0x4000, 0x10000),        # the 15-byte contract rows of the players (`DS:D7BE`, player 0 at the pointer)
    'rows8': (0x5000, 0x10000),         # the 8-byte player rows (`DS:D7BA`, player 0 at the pointer)
    'club62': (0x6000, 0x10000),        # the 62-byte club records (the first club is number 1)
    'rec': (0x8000, 0x10000),           # the week-state record (`DS:D7D2`)
    'init': (0xA000, 0x10000),          # the bytes of `DS:D7AA` (the initial of a player's first name, one byte for each player)
    'country': (0xB000, 0x10000),       # the bytes of `DS:D7AE` (the country of each player)
    'fix': (0xC000, 0x10000),           # the calendar of `DS:D7CA` (3 bytes for each week, 174 for each club)
    'form': (0xD000, 0x10000),          # the 46-byte form entries of `DS:DCC0` (the club's streak counters)
    't12': (0xE000, 0x10000),           # the 12-byte league table rows of `DS:D7C6`
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'club62': ('club62', 0xD7C2, 0x80), 'rows8': ('rows8', 0xD7BA, 0x40), 'rows15': ('rows15', 0xD7BE, 0x60), 'rec': ('rec', 0xD7D2, 0x200), 'init': ('init', 0xD7AA, 0x100),
    'country': ('country', 0xD7AE, 0x140), 'fix': ('fix', 0xD7CA, 0x400), 'form': ('form', 0xDCC0, 0x180), 't12': ('t12', 0xD7C6, 0x200),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x232A, 0x052F): ('232A:052F', 8, 4, True), (0x1B55, 0x724A): ('1B55:724A', 4, 2, True), (0x26C9, 0x0C6F): ('26C9:0C6F', 2, 1, True), (0x232A, 0x041B): ('232A:041B', 0xE, 7, True),
    (0x1B55, 0x44DC): ('1B55:44DC', 2, 1, True), (0x232A, 0x039D): ('232A:039D', 0xC, 6, True), (0x232A, 0x07C9): ('232A:07C9', 4, 2, True), (0x1B55, 0x483C): ('1B55:483C', 2, 1, True),
    (0x1B55, 0x4DC2): ('1B55:4DC2', 2, 1, True), (0x232A, 0x0283): ('232A:0283', 0xC, 6, True), (0x24BC, 0x04FA): ('24BC:04FA', 8, 4, True), (0x1B55, 0x4E0C): ('1B55:4E0C', 2, 1, True),
    (0x24BC, 0x034B): ('24BC:034B', 8, 4, True), (0x26C9, 0x0B53): ('26C9:0B53', 4, 2, True), (0x26C9, 0x0BD2): ('26C9:0BD2', 4, 2, True), (0x1998, 0x0B9E): ('1998:0B9E', 0xA, 5, True),
    (0x1B55, 0x4C4A): ('1B55:4C4A', 6, 3, True), (0x1B55, 0x4E81): ('1B55:4E81', 2, 1, True), (0x1B55, 0x4EBF): ('1B55:4EBF', 2, 1, True), (0x1B55, 0x0EE3): ('1B55:0EE3', 6, 3, True),
    (0x1B55, 0x485D): ('1B55:485D', 2, 1, True), (0x1B55, 0x0F95): ('1B55:0F95', 4, 2, True), (0x24BC, 0x0259): ('24BC:0259', 4, 2, True), (0x1B55, 0x5C6E): ('1B55:5C6E', 6, 3, True),
    (0x1B55, 0x4D0C): ('1B55:4D0C', 6, 3, True), (0x0AB9, 0x8B0B): ('0AB9:8B0B', 2, 1, False), (0x1998, 0x13F9): ('1998:13F9', 2, 1, False),
}
PANEL_STUBS = [name for name, *_ in STUBS.values() if name != '1998:13F9']
LONG = ('1B55:483C', '1B55:485D')          # the callees that return a long (DX:AX): their scripts always give the DX
ENTRIES = {         # name: (segment, offset, far, the number of words pushed, the stubs, the first and the last instruction address of the routine, the regions it uses, whether DX is compared, the size of its frame's locals)
    '8D6F': (0x0AB9, 0x8D6F, False, 1, PANEL_STUBS, 0x95B0, ['rows8', 'rows15', 'init', 'country'], False, 0x20C),
    '15FA': (0x1998, 0x15FA, True, 0, ['1998:13F9'], 0x16B0, ['rec', 'fix', 'club62', 'rows15'], True, 0xC),
    '20B1': (0x1B55, 0x20B1, False, 3, [], 0x210C, ['club62', 'rec'], True, 4),
    '223F': (0x1B55, 0x223F, False, 5, [], 0x22FE, ['form', 't12', 'club62'], True, 0),
}
CALLS_MAX = 3000000      # the instructions a run may take
PARTS = [(0x0AB9, ['seg_0AB9_14.asm']), (0x1998, ['seg_1998_03.asm']), (0x1B55, ['seg_1B55_04.asm'])]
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


_JUNK = {}


def junk_stack(seed):
    """The stack segment before anything is pushed: nonzero junk that depends on the seed (every byte a routine writes then differs from it, unless it writes the same byte)."""
    if seed not in _JUNK:                       # built once per seed (the generator takes milliseconds); every call gets its own copy
        _JUNK[seed] = bytes((a * 37 + seed * 101) % 251 + 1 for a in range(0x10000))
    return bytearray(_JUNK[seed])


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

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (seg, offset, far, nargs, stubs, last, regions, dx, frame) in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=seg * 16 + offset, end=seg * 16 + last, user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        return uc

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
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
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
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'ss': bytearray(uc.mem_read(SS_SEG * 16, 0x10000)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in ENTRIES[name][6]}}


DX0 = 0xDEAD     # DX at the entry of every run
