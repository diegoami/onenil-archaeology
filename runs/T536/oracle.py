"""T536: the finance and transfer leftovers run as machine code (rebuilt from the committed listings): `06E8:2DC6` (a player leaves a squad), `06E8:3378` (the teammate marked for sale), `06E8:3576` (a computer
club's purchase arrives), `01EF:01B2` (the week's list and the computer clubs' contracts) and `1B55:7B63` (too good for the club).

A callee is either a *stub* (a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack, the first pushed first, and the watched bytes, answers AX from the script and may
write memory; a script answer is an int or `(AX, [(linear address, bytes), ...])`) or *observed* (the same record at its entry, and then its own code runs). The memory is one flat image (the data segment, four
64 KiB segments for the tables the data segment's far pointers name, the stack segment); the instructions that execute in the routines and in the local helpers that run for real are recorded (`covered`)."""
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


T256 = _load('t536_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEGMENTS = {'p8': 0x5000, 'club': 0x6000, 'p15': 0x7000, 'game': 0x8000}       # the whole 64 KiB segments the far pointers of the cases point into
SPACES = {'ds': DS_SEG * 16, 'ss': SS_SEG * 16, **{k: v * 16 for k, v in SEGMENTS.items()}}
COMPARED = [n for n in SPACES if n != 'ss']          # the stack is compared only in the windows below: the other frames are dead stack
PARENT = 0xC000          # the frame pointer `3576` is given: it writes the seller's club into it and reads the buyer from it
WINDOWS = {'3576': (PARENT - 0x20, PARENT + 0x10)}
SIZE = 0xA0000
START = 0xFFF0
OUTSIDE = 0x4000          # the segment a far routine is called from
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
STUBS = {           # (segment, offset): (name, the words it pops, far)
    (0x1B55, 0x6170): ('1B55:6170', 3, True), (0x0AB9, 0x9882): ('0AB9:9882', 3, True), (0x1B55, 0x6557): ('1B55:6557', 1, True), (0x06E8, 0x346F): ('06E8:346F', 2, False), (0x24BC, 0x0D3F): ('24BC:0D3F', 0, True),
    (0x24BC, 0x0D1C): ('24BC:0D1C', 1, True), (0x01EF, 0x0000): ('01EF:0000', 3, False),
    (0x24BC, 0x0222): ('24BC:0222', 4, True), (0x24BC, 0x01C2): ('24BC:01C2', 5, True), (0x24BC, 0x0203): ('24BC:0203', 5, True), (0x1B55, 0x453D): ('1B55:453D', 1, True), (0x1B55, 0x7B63): ('1B55:7B63', 2, True),
    (0x06E8, 0x3378): ('06E8:3378', 1, False), (0x1B55, 0x5C6E): ('1B55:5C6E', 3, True), (0x06E8, 0x2D45): ('06E8:2D45', 1, False), (0x06E8, 0x2CEA): ('06E8:2CEA', 5, True),
}
OBSERVED = ['24BC:0222', '24BC:01C2', '24BC:0203', '1B55:453D', '1B55:7B63', '06E8:3378', '1B55:5C6E', '06E8:2D45', '06E8:2CEA']          # recorded at the entry, then their own code runs
ENTRIES = {         # name: segment, offset, kind, words pushed, the callees hooked
    '2DC6': (0x06E8, 0x2DC6, 'far', 2, ['1B55:5C6E', '06E8:2D45', '1B55:6170', '24BC:0222', '0AB9:9882', '24BC:0203', '24BC:01C2']),
    '3378': (0x06E8, 0x3378, 'near', 1, []),
    '3576': (0x06E8, 0x3576, 'near', 2, ['06E8:346F', '06E8:2CEA', '1B55:6557', '24BC:0D3F', '06E8:3378']),
    '01B2': (0x01EF, 0x01B2, 'near', 0, ['24BC:0222', '1B55:453D', '01EF:0000', '24BC:0D1C', '1B55:7B63', '1B55:6557']),
    '7B63': (0x1B55, 0x7B63, 'far', 2, []),
}
RANGES = {          # name: (segment, first instruction, last instruction): what the coverage counts
    '2DC6': (0x06E8, 0x2DC6, 0x2FAE), '3378': (0x06E8, 0x3378, 0x342C), '3576': (0x06E8, 0x3576, 0x35F8), '01B2': (0x01EF, 0x01B2, 0x03BC), '7B63': (0x1B55, 0x7B63, 0x7BAC),
    '2D45': (0x06E8, 0x2D45, 0x2DC3), '2CEA': (0x06E8, 0x2CEA, 0x2D42), '5C6E': (0x1B55, 0x5C6E, 0x5CA6), '453D': (0x1B55, 0x453D, 0x455A),
}
PARTS = [(seg, sorted(p.name for p in (ROOT / 'static/1-0-exe/code').glob(f'seg_{seg:04X}_*.asm'))) for seg in (0x06E8, 0x01EF, 0x1B55, 0x24BC)]
_IMAGE = {}
_DATA = []


def data_image():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, 0x10000))
    return _DATA[0]


def image():
    if not _IMAGE:
        for seg, parts in PARTS:
            _IMAGE.update(T256.listing_bytes(seg, parts))
    return _IMAGE


class Machine:
    """One emulator per routine, holding the listings and the callee hooks of that routine."""

    def __init__(self):
        self.ucs = {}
        self.covered = {name: set() for name in RANGES}

    def _build(self, name):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, b in image().items():
            uc.mem_write(a, bytes([b]))
        hooked = ENTRIES[name][4]
        for (seg, off), (stub, words, far) in STUBS.items():
            if stub in hooked:
                address = seg * 16 + off
                pops = 2 * words
                if stub not in OBSERVED:
                    uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                uc.hook_add(unicorn.UC_HOOK_CODE, self._stub, begin=address, end=address, user_data=(stub, words, far))
        for part, (seg, first, last) in RANGES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=seg * 16 + first, end=seg * 16 + last, user_data=(part, seg))
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, user):
        part, seg = user
        self.covered[part].add(address - seg * 16)

    def _stub(self, uc, address, size, user):
        stub, count, far = user
        sp = uc.reg_read(X.UC_X86_REG_SP)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + ((sp + (4 if far else 2) + 2 * i) & 0xFFFF), 2), 'little') for i in range(count)]
        words.reverse()
        self.calls.append([stub, words, [uc.mem_read(a, 1)[0] for a in self.watch]])
        if stub in OBSERVED:
            return
        queue = self.script.get(stub, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            answer, writes = answer
            for at, data in writes:
                uc.mem_write(at, bytes(data))
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args, memory, script, ax, watch, max_steps=3000000):
        """`args` the words pushed (already placed in `memory`), `memory` the flat image of SIZE bytes, `watch` the linear addresses recorded at every callee. Returns the calls, the bytes of the compared
        spaces and windows, AL, whether the stack is balanced, or an error."""
        if name not in self.ucs:
            self.ucs[name] = self._build(name)
        uc = self.ucs[name]
        seg, offset, kind, nargs = ENTRIES[name][:4]
        for space, base in SPACES.items():
            uc.mem_write(base, bytes(memory[base:base + 0x10000]))
        self.watch = watch
        self.calls, self.script, self.fault = [], {k: list(v) for k, v in script.items()}, None
        if kind == 'near':
            cs, t0 = seg, 0xF000          # a place after the listings' code for the call and the `hlt`
            uc.mem_write(cs * 16 + t0, b'\xe8' + ((offset - t0 - 3) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
            end = t0 + 3
        else:
            cs, t0 = OUTSIDE, 0
            uc.mem_write(cs * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t0 + 5
        sp = START - 2 * nargs
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, cs), (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, ax),
                       (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']), (X.UC_X86_REG_SI, INIT['si']), (X.UC_X86_REG_DI, INIT['di'])):
            uc.reg_write(reg, v)
        uc.ctl_flush_tb()
        try:
            uc.emu_start(cs * 16 + t0, cs * 16 + end, count=max_steps)
        except unicorn.UcError as e:
            self.ucs.pop(name)
            return {'error': str(e)}
        if self.fault is not None:
            self.ucs.pop(name)
            return {'error': f'interrupt {self.fault}'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (cs, end):
            return {'error': 'did not return'}
        final = {space: bytes(uc.mem_read(base, 0x10000)) for space, base in SPACES.items() if space in COMPARED}
        lo, hi = WINDOWS.get(name, (0, 0))
        window = bytes(uc.mem_read(SPACES['ss'] + lo, hi - lo)) if hi else b''
        return {'calls': self.calls, 'final': final, 'window': window, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs,
                'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'bp': uc.reg_read(X.UC_X86_REG_BP)}
