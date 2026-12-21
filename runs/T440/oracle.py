"""T440 (from T384's harness): six routines that earlier tasks stubbed, run as machine code (rebuilt from the committed listings): `06E8:2FB1` (the player-card / bid screen loop), `1998:1394`,
`1B55:3CE5`, `1B55:724A`, `1B55:53FB` and `24BC:0D3F` (the generator's coin).

Every callee of a routine is replaced by a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack (in the order pushed) and answers AX from the script.
A callee that pops fewer words than were pushed for it (`26C9:0C6F`, `44DC`, `0D94`: the Pascal-style string result pointer stays on the stack for the next call) is recorded with all the words it
reads. One stub has an effect: the key read `232A:099B` stores the next scripted key into `DS:DE88` (its own post-condition: it loops while that byte is 0xCD). Each routine has its own machine: its own
listing, its own stub set (`724A` is a stub of `2FB1` and the code under test in its own run)."""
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


T256 = _load('t440_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size, the offset the data segment's far pointer holds, the data segment's offset of that pointer): every region lies above the data segment (linear 0x38640)
    'players': (0x6000, 0x2000, 0x20, 0xD7BA),      # 8-byte player records
    'extra': (0x6400, 0x2000, 0x40, 0xD7BE),       # 0xF-byte player records
    'plist': (0x5800, 0x400, 0x10, 0xD7AA),         # one byte per player
    'cfg': (0x5000, 0x400, 0x10, 0xD7D2),           # the record that 3CE5 tests at +0xF5
}
DS_SIZE = 0x10000
START = 0xFFF0
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far)
    (0x0AB9, 0x95B3): ('95B3', 2, 1, True), (0x232A, 0x052F): ('052F', 8, 4, True), (0x1B55, 0x724A): ('724A', 4, 2, True), (0x26C9, 0x0C6F): ('0C6F', 2, 4, True),
    (0x232A, 0x041B): ('041B', 0xE, 7, True), (0x1B55, 0x44DC): ('44DC', 2, 3, True), (0x232A, 0x039D): ('039D', 0xC, 6, True), (0x26C9, 0x0A12): ('0A12', 0xA, 5, True),
    (0x232A, 0x099B): ('099B', 0, 0, True), (0x1B55, 0x4E0C): ('4E0C', 2, 1, True), (0x232A, 0x076D): ('076D', 2, 1, True), (0x24BC, 0x0568): ('0568', 0, 0, True),
    (0x1B55, 0x0F3B): ('0F3B', 6, 3, True), (0x1B55, 0x0EE3): ('0EE3', 6, 3, True), (0x1B55, 0x3B02): ('3B02', 6, 3, True), (0x24BC, 0x01C2): ('01C2', 0xA, 5, True),
    (0x26C9, 0x0D94): ('0D94', 2, 3, True), (0x232A, 0x0795): ('0795', 4, 2, True), (0x24BC, 0x0598): ('0598', 0, 0, True), (0x1B55, 0x53C6): ('53C6', 2, 1, True),
    (0x232A, 0x00D5): ('00D5', 6, 3, True), (0x24BC, 0x0259): ('0259', 4, 2, True), (0x24BC, 0x0CDC): ('0CDC', 6, 3, True),
}
EFFECTS = {'099B': 0xDE88}      # the stub stores the next scripted byte (script['099B:key']) at this data-segment address
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'W' a word, 'M' a far pointer (a pair: segment, offset), the listing files, the stubs)
    '2FB1': (0x06E8, 0x2FB1, False, ['M', 'M', 'W'], ['seg_06E8_05.asm'], ['95B3', '052F', '724A', '0C6F', '041B', '44DC', '039D', '0A12', '099B']),
    '1394': (0x1998, 0x1394, True, ['W'], ['seg_1998_02.asm'], ['4E0C', '076D']),
    '3CE5': (0x1B55, 0x3CE5, False, ['W', 'W', 'W'], ['seg_1B55_06.asm'], ['0568', '052F', '0F3B', '0EE3', '3B02', '01C2', '0D94', '0795', '0598']),
    '724A': (0x1B55, 0x724A, True, ['W', 'W'], ['seg_1B55_11.asm'], ['0259']),
    '53FB': (0x1B55, 0x53FB, True, ['W'], ['seg_1B55_08.asm'], ['4E0C', '53C6', '00D5']),
    '0D3F': (0x24BC, 0x0D3F, True, [], ['seg_24BC_02.asm'], ['0CDC']),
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


def with_pointers(ds):
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for seg, _, off, at in REGIONS.values():
        ds[at:at + 4] = off.to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


def frame_pointer(name):
    """The value of BP inside the routine after `enter`: the arguments, the return address and the saved BP below `START`."""
    words = sum(2 if k == 'M' else 1 for k in ENTRIES[name][3])
    return START - 2 * words - (4 if ENTRIES[name][2] else 2) - 2


class Helpers:
    """One emulator holding the listings of all six routines; before each run the stubs of that routine replace the entries of its callees (and the other stubs' entries hold the listing's bytes again)."""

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
            if name in EFFECTS:
                keys = self.script.get(name + ':key', [])
                if keys:
                    uc.mem_write(DS_SEG * 16 + EFFECTS[name], bytes([keys.pop(0) & 0xFF]))

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, script=None, ax=0xBEEF, max_steps=200000):
        """`args` the words in the order pushed (a far pointer as a pair), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `script` {stub: [answers]}, `ax` the value of AX at the entry."""
        if self.uc is None:
            self.uc = self._build()
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
        uc = self.uc
        self._stubs(uc, name)
        self.name = name
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        regions = regions or {}
        for key, (seg, size, _, _) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        seg, offset, far, spec = ENTRIES[name][:4]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        sp = START
        words, given = [], list(args)
        for kind in spec:
            if kind == 'M':
                words += list(given.pop(0))                  # (segment, offset): the segment is pushed first
            else:
                words.append(given.pop(0))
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
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()}}
