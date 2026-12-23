"""T468 (from T456's harness): four routines of the club statistics screens, run as machine code (rebuilt from the committed listings): `01EF:198E` (the helper that stores a category's holder and value into
the CALLER's frame), `01EF:19B7` (the team-statistics panel), `01EF:1C5B` (the top-scorers panel) and `01EF:1D7A` (the statistics screen's entry with its gate).

Every callee but two is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack (in the order pushed) and answers AX from the script (an answer may
also carry side effects: bytes of the data segment, or one byte through a far pointer it was given); `0EC4` (the keyboard read) also records the command byte DS:DE88 as it finds it. The two callees that run for real inside `19B7` are `24BC:0222` (the fill of a range with a byte: a leaf)
and the helper `01EF:198E` itself; their entries are only watched (the words they are called with are recorded). `198E` is also an entry of its own, with a faked caller frame. `1C5B` and `19B7` are stubs in
the run of `1D7A` and code under test in their own. Each routine has its own set of stubs, all in one Unicorn instance. The stack is a whole 64 KiB segment filled with junk before the arguments are pushed, so that
every byte a routine writes (its frame, the caller's frame) shows."""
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


T256 = _load('t468_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
CS_SEG = 0x01EF
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x38640); the offsets wrap at 16 bits inside it
    'p8': (0x4000, 0x10000),            # the 8-byte player records
    'p15': (0x5000, 0x10000),           # the 15-byte player records
    'club62': (0x6000, 0x10000),        # the 62-byte club records (the first club is number 1)
    'club12': (0x7000, 0x10000),        # the 12-byte league records (the first club is number 1)
    'rec': (0x8000, 0x10000),           # the state record the statistics screen reads (the gate byte, the rows of the form panel)
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'p8': ('p8', 0xD7BA, 0x20), 'p15': ('p15', 0xD7BE, 0x40), 'club62': ('club62', 0xD7C2, 0x80), 'club12': ('club12', 0xD7C6, 0x100), 'rec': ('rec', 0xD7D2, 0x200),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, kind: 'stub' (a `ret n` at its entry) or 'watch' (the listing's bytes run, only the call is recorded))
    (0x24BC, 0x0222): ('0222', 8, 4, True, 'watch'), (0x01EF, 0x198E): ('198E', 8, 4, False, 'watch'),
    (0x1B55, 0x0EE3): ('0EE3', 6, 3, True, 'stub'), (0x232A, 0x07C9): ('07C9', 4, 4, True, 'stub'), (0x232A, 0x0283): ('0283', 0xC, 6, True, 'stub'),
    (0x26C9, 0x0C6F): ('0C6F', 2, 4, True, 'stub'), (0x232A, 0x041B): ('041B', 0xE, 7, True, 'stub'), (0x1B55, 0x44DC): ('44DC', 2, 3, True, 'stub'),
    (0x232A, 0x039D): ('039D', 0xC, 6, True, 'stub'), (0x232A, 0x0098): ('0098', 6, 3, True, 'stub'), (0x232A, 0x0085): ('0085', 0, 0, True, 'stub'),
    (0x1B55, 0x4694): ('4694', 4, 2, True, 'stub'), (0x232A, 0x052F): ('052F', 8, 4, True, 'stub'), (0x26C9, 0x0A12): ('0A12', 0xA, 5, True, 'stub'),
    (0x232A, 0x099B): ('099B', 0, 0, True, 'stub'), (0x232A, 0x0EC4): ('0EC4', 6, 3, True, 'stub'), (0x01EF, 0x1C5B): ('1C5B', 4, 2, False, 'stub'),
    (0x01EF, 0x19B7): ('19B7', 2, 1, False, 'stub'),
}
ENTRIES = {         # name: (segment, offset, far, the number of words pushed, the stubs, the watched real callees, the regions it uses, whether AX and DX are compared, the size of its frame's locals)
    '198E': (CS_SEG, 0x198E, False, 4, [], [], [], True, 0),
    '19B7': (CS_SEG, 0x19B7, False, 1, ['0EE3', '07C9', '0283'], ['0222', '198E'], ['club12', 'rec'], False, 0x12A),
    '1C5B': (CS_SEG, 0x1C5B, False, 2, ['0C6F', '041B', '44DC', '039D', '07C9', '0283', '0EE3'], [], ['p8', 'p15'], False, 0x104),
    '1D7A': (CS_SEG, 0x1D7A, True, 0, ['0098', '0085', '4694', '052F', '041B', '1C5B', '19B7', '0A12', '099B', '0EC4'], [], ['rec', 'club62'], False, 8),
}
PEEKS = {'0EC4': [0xDE88]}      # the bytes of the data segment a stub records when it is called, after the words (the command byte the keyboard read finds)
PARTS = [(CS_SEG, ['seg_01EF_03.asm']), (0x24BC, ['seg_24BC_01.asm'])]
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
            if 'ptr' in effects:                   # one byte through the far pointer (segment, offset) the call was given first
                seg, off = call[1], call[2]      # the words come first
                assert seg == SS_SEG
                uc.mem_write(SS_SEG * 16 + off, bytes([effects['ptr']]))

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=100000):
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
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_DX, 0xDEAD), (X.UC_X86_REG_CX, 0xBABE)):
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
