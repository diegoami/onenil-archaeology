"""T456 (from T452's harness): five routines that draw from the random generator, run as machine code (rebuilt from the committed listings): `06E8:2BA1` (the buyer search: one candidate club per call),
`1B55:535B` (the rating byte of a new player), `1B55:5C2F` (the three fitness-like bytes of a new player), `1B55:5E5C` (the name class) and `1B55:6170` (the refill of a slot).

Every callee is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack (in the order pushed) and answers AX from the script. The generator's
draw `232A:076D` (random(n), F175) is such a stub: its answer is the draw, scripted. A callee that pops fewer words than were pushed for it (`26C9:0C6F`: the string result pointer stays on the stack for
`26C9:0BFE`, which pops it with its own two words) is recorded with all the words it reads, as F435 does. `535B`, `5C2F` and `5E5C` are code under test in their own runs and stubs in the run of `6170`.
Each routine has its own machine (its listing, its stub set), all in one Unicorn instance."""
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


T256 = _load('t452_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment (linear 0x38640); the offsets wrap at 16 bits inside it
    'p8': (0x4000, 0x10000),            # the 8-byte player records
    'p15': (0x5000, 0x10000),           # the 15-byte player records
    'club': (0x6000, 0x10000),          # the club records (0x3E bytes a club, the first club is number 1)
    'plist': (0x7000, 0x10000),         # the name class, one byte a player
    'geo': (0x8000, 0x10000),           # the club country bytes and the player nationality bytes (two pointers into one table)
}
POINTERS = {        # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
    'p8': ('p8', 0xD7BA, 0x20), 'p15': ('p15', 0xD7BE, 0x40), 'club': ('club', 0xD7C2, 0x80), 'plist': ('plist', 0xD7AA, 0x10),
    'cnty': ('geo', 0xD7B6, 0x100), 'nat': ('geo', 0xD7AE, 0x4000),
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x232A, 0x076D): ('076D', 2, 1, True), (0x1B55, 0x0E7A): ('0E7A', 2, 1, True), (0x24BC, 0x0D1C): ('0D1C', 2, 1, True), (0x26C9, 0x0C6F): ('0C6F', 2, 3, True),
    (0x26C9, 0x0BFE): ('0BFE', 8, 4, True), (0x06E8, 0x2B23): ('2B23', 4, 2, False),
    (0x1B55, 0x5B7E): ('5B7E', 2, 1, False), (0x1B55, 0x5E5C): ('5E5C', 0, 0, False), (0x24BC, 0x0222): ('0222', 8, 4, True), (0x1B55, 0x535B): ('535B', 2, 1, True),
    (0x1B55, 0x5284): ('5284', 2, 1, True), (0x1B55, 0x5C2F): ('5C2F', 2, 1, False), (0x1B55, 0x6557): ('6557', 2, 1, True), (0x1B55, 0x53FB): ('53FB', 2, 1, True),
}
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed ('W' a word), the listing files, the stubs, the regions it uses, whether it answers a value in AX)
    '2BA1': (0x06E8, 0x2BA1, False, ['W'], ['seg_06E8_04.asm'], ['076D', '0E7A', '0D1C', '0C6F', '0BFE', '2B23'], ['p8', 'club', 'geo'], True),
    '535B': (0x1B55, 0x535B, True, ['W'], ['seg_1B55_08.asm'], ['076D'], ['p8'], False),
    '5C2F': (0x1B55, 0x5C2F, False, ['W'], ['seg_1B55_09.asm'], ['076D'], ['p15'], False),
    '5E5C': (0x1B55, 0x5E5C, False, [], ['seg_1B55_09.asm'], ['076D'], [], True),
    '6170': (0x1B55, 0x6170, True, ['W', 'W', 'W'], ['seg_1B55_09.asm'], ['5B7E', '5E5C', '0222', '076D', '535B', '5284', '5C2F', '6557', '53FB'], ['p8', 'club', 'plist'], False),
}
_IMAGE = {}
_DATA = []


def data_image():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, DS_SIZE))
    return _DATA[0]


def image(name):
    seg = ENTRIES[name][0]
    if name not in _IMAGE:
        _IMAGE[name] = T256.listing_bytes(seg, ENTRIES[name][4])
    return _IMAGE[name]


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(data_image())


def with_pointers(ds, offsets=None):
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too); `offsets` {pointer: the offset it holds} replaces the
    default offset of a pointer (the offsets wrap at 16 bits inside the whole 64 KiB segment)."""
    ds = bytearray(ds)
    for key, (region, at, off) in POINTERS.items():
        off = (offsets or {}).get(key, off)
        ds[at:at + 4] = off.to_bytes(2, 'little') + REGIONS[region][0].to_bytes(2, 'little')
    return ds


class Helpers:
    """One emulator holding the listings of all three routines; before each run the stubs of that routine replace the entries of its callees (and the other stubs' entries hold the listing's bytes again)."""

    def __init__(self):
        self.image = {}
        for name in ENTRIES:
            self.image.update(image(name))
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
        """The entries of the stubs of `routine` hold `ret n`; every other stub's entry holds the listing's bytes (or zeros)."""
        self.at = {}
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in ENTRIES[routine][5]:
                uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                self.at[address] = (name, count, 4 if far else 2)
        uc.ctl_flush_tb()          # a translated block of an earlier stub set must not run

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            call = (name, *reversed(words))
            queue = self.script.get(name, [])
            ax = (queue.pop(0) if queue else 0) & 0xFFFF
            self.calls.append(call)
            uc.reg_write(X.UC_X86_REG_AX, ax)

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, script=None, offsets=None, ax=0xBEEF, max_steps=200000):
        """`args` the words in the order pushed, `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `script` {stub: [answers]}, `offsets` {region: offset of its far pointer}, `ax` the value of AX at the entry."""
        if self.uc is None:
            self.uc = self._build()
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
        uc = self.uc
        self._stubs(uc, name)
        self.name = name
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds, offsets)))
        regions = regions or {}
        for key, (seg, size) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        seg, offset, far, spec = ENTRIES[name][:4]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = START
        words = list(args)
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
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
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in ENTRIES[name][6]}}
