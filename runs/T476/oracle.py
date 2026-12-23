"""T476 (from T472's harness): three season routines, run as machine code (rebuilt from the committed listings): `01EF:2AB4` (the human managers of the season end: the leaving screen or the
manager's screen for each, by the level of his club), `01EF:2CD1` (the new-season head: the week and the season counter of the state record, the season's steps in order, the working byte +0x38
of every club of the list) and `01EF:2EFA` (the order of the staff list `DS:D1DA`: the clubs' staff by the clubs' rank, then the free entries of the group).

Every callee outside the three is a stub: a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack and answers AX from the script (and applies the effects
the script names: bytes of the data segment, bytes of a region, the fill of `24BC:0222`). `2AB4` is a real callee of `2CD1`: its entry is watched and it runs for real (with its own callees stubbed).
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


T256 = _load('t476_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
CS_SEG = 0x01EF
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x38640); the offsets wrap at 16 bits inside it
    'club62': (0x6000, 0x10000),        # the 62-byte club records (the first club is number 1)
    'staff': (0x7000, 0x10000),         # the 4-byte staff entries (`DS:DCC8`, entry 1 at +4)
    'rec': (0x8000, 0x10000),           # the state record (byte 0 the week count, byte 1 the season counter, byte 3 the number of human managers)
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'club62': ('club62', 0xD7C2, 0x80), 'rec': ('rec', 0xD7D2, 0x200), 'staff': ('staff', 0xDCC8, 0x300),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, kind: 'stub' (a `ret n` at its entry) or 'watch' (the listing's bytes run, only the call is recorded))
    (0x01EF, 0x291E): ('01EF:291E', 2, 1, False, 'stub'), (0x1B55, 0x6F7F): ('1B55:6F7F', 4, 2, True, 'stub'),
    (0x06E8, 0x26C3): ('06E8:26C3', 0, 0, True, 'stub'), (0x26C9, 0x181A): ('26C9:181A', 0, 0, True, 'stub'), (0x06E8, 0x0E75): ('06E8:0E75', 0, 0, True, 'stub'),
    (0x06E8, 0x2B01): ('06E8:2B01', 0, 0, True, 'stub'), (0x1B55, 0x4019): ('1B55:4019', 0, 0, True, 'stub'),
    (0x01EF, 0x2142): ('01EF:2142', 0, 0, True, 'stub'),       # called near after `push cs`: a far return
    (0x01EF, 0x2AB4): ('01EF:2AB4', 0, 0, False, 'watch'),
    (0x1B55, 0x6284): ('1B55:6284', 0, 0, True, 'stub'), (0x06E8, 0x32E3): ('06E8:32E3', 0, 0, True, 'stub'), (0x06E8, 0x0AD1): ('06E8:0AD1', 4, 2, True, 'stub'),
    (0x01EF, 0x232F): ('01EF:232F', 0, 0, False, 'stub'), (0x1B55, 0x2A7C): ('1B55:2A7C', 0, 0, True, 'stub'), (0x01EF, 0x24E4): ('01EF:24E4', 0, 0, False, 'stub'),
    (0x01EF, 0x2B18): ('01EF:2B18', 0, 0, False, 'stub'),
    (0x232A, 0x0085): ('232A:0085', 0, 0, True, 'stub'), (0x24BC, 0x0222): ('24BC:0222', 8, 4, True, 'stub'), (0x1B55, 0x453D): ('1B55:453D', 2, 1, True, 'stub'),
}
HEAD_STUBS = ['06E8:26C3', '26C9:181A', '06E8:0E75', '06E8:2B01', '1B55:4019', '01EF:2142', '1B55:6284', '06E8:32E3', '06E8:0AD1', '01EF:232F', '1B55:2A7C', '01EF:24E4', '01EF:2B18']
MANAGER_STUBS = ['01EF:291E', '1B55:6F7F']
ENTRIES = {         # name: (segment, offset, far, the number of words pushed, the stubs, the watched real callees, the regions it uses, whether AX and DX are compared, the size of its frame's locals)
    '2AB4': (CS_SEG, 0x2AB4, False, 0, MANAGER_STUBS, [], ['club62', 'rec'], True, 0xC),
    '2CD1': (CS_SEG, 0x2CD1, False, 0, HEAD_STUBS + MANAGER_STUBS, ['01EF:2AB4'], ['club62', 'rec'], True, 6),
    '2EFA': (CS_SEG, 0x2EFA, False, 1, ['232A:0085', '24BC:0222', '1B55:453D'], [], ['club62', 'staff'], True, 6),
}
PEEKS = {}      # the bytes of the data segment a stub records when it is called, after the words (none here)
DX0 = 0xDEAD     # DX at the entry of every run
CALLS_MAX = 3000000      # the instructions a run may take
PARTS = [(CS_SEG, ['seg_01EF_03.asm', 'seg_01EF_04.asm'])]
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
            for key, bytes_ in effects.get('regions', {}).items():       # bytes of a region, by their offsets in it
                for a, v in bytes_.items():
                    uc.mem_write(REGIONS[key][0] * 16 + a, bytes([v]))
            if 'fill' in effects:                  # `24BC:0222(segment, offset, count, value)`: the bytes it fills (the harness does what the routine's `rep stos` does)
                seg, off, count, value = call[1:5]
                uc.mem_write(seg * 16 + off, bytes([value & 0xFF]) * count)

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
