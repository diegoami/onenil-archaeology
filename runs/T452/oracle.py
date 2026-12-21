"""T452 (from T448's harness): two routines that earlier tasks stubbed, run as machine code (rebuilt from the committed listings): `0AB9:78B7` (the key loop step of the cup/league screen: the text line, one key
read and the action it selects) and `1B55:3B99` (the writer of a fixture's two calendar entries).

Every callee of `78B7` is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack (in the order pushed) and answers AX from the script. `3B99` has no
callee: it runs as the listing has it. A callee that pops fewer words than were pushed for it (`232A:07C9`, `26C9:0BD2`: the string result pointer stays on the stack for `232A:041B`, which pops seven
words) is recorded with all the words it reads, as F435 does. Unlike F435's `2FB1` the key read `232A:099B` has no effect here: the key is the data segment's byte `DS:DE88` the routine reads after it
(the harness sets it). One stub answers through a register as well as the stack: `26C9:0116` (`Halt`-like, called with AX = 0): its AX at the entry is recorded as a word of the call.
Each routine has its own machine (its listing, its stub set), both in one Unicorn instance."""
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
REGIONS = {         # name: (segment, size, the offset the data segment's far pointer holds, the data segment's offset of that pointer): every region is a whole 64 KiB segment above the data segment (linear 0x38640)
    'cfg': (0x4000, 0x10000, 0x30, 0xD7D2),         # the record whose byte +2 `78B7` reads and steps (the number on the text line)
    'cal': (0x6000, 0x10000, 0x40, 0xD7CA),         # the calendar block: 0xAE bytes a club, 3 bytes a week (F323)
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x232A, 0x041B): ('041B', 0xE, 7, True), (0x232A, 0x07C9): ('07C9', 4, 5, True), (0x26C9, 0x0BD2): ('0BD2', 4, 5, True), (0x24BC, 0x0C58): ('0C58', 0, 0, True),
    (0x232A, 0x022E): ('022E', 0, 0, True), (0x232A, 0x099B): ('099B', 0, 0, True), (0x26C9, 0x1986): ('1986', 2, 1, True), (0x24BC, 0x048C): ('048C', 0xA, 5, True),
    (0x232A, 0x0256): ('0256', 0, 0, True), (0x1998, 0x00AB): ('00AB', 0, 0, True), (0x26C9, 0x0116): ('0116', 0, 0, True),
    (0x0AB9, 0x0B53): ('0B53', 0, 0, False), (0x0AB9, 0x03BB): ('03BB', 0, 0, False), (0x0AB9, 0xD5D6): ('D5D6', 2, 1, False), (0x0AB9, 0xDB68): ('DB68', 0, 0, False),
}
REGARGS = {'0116'}  # the stubs whose AX at the entry is recorded as a last word of the call
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed ('W' a word), the listing files, the stubs)
    '78B7': (0x0AB9, 0x78B7, False, [], ['seg_0AB9_13.asm'], ['041B', '07C9', '0BD2', '0C58', '022E', '099B', '1986', '048C', '0256', '00AB', '0116', '0B53', '03BB', 'D5D6', 'DB68']),
    '3B99': (0x1B55, 0x3B99, True, ['W', 'W', 'W', 'W', 'W'], ['seg_1B55_06.asm'], []),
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
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too); `offsets` {region: the offset its pointer holds} replaces the
    default offset of a region (the offsets wrap at 16 bits inside the whole 64 KiB segment)."""
    ds = bytearray(ds)
    for key, (seg, _, off, at) in REGIONS.items():
        off = (offsets or {}).get(key, off)
        ds[at:at + 4] = off.to_bytes(2, 'little') + seg.to_bytes(2, 'little')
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
            if name in REGARGS:
                call += (uc.reg_read(X.UC_X86_REG_AX),)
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
        for key, (seg, size, _, _) in REGIONS.items():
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
                'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()}}
