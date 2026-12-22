"""T532: nine routines of the program's segment `06E8` run as machine code (rebuilt from the committed listings): `0C23` (a club enters a cup), `0E75` (the new season's cup entrants), `2207` (the history record's cup clubs),
`246E` (the champions), `24E9` (the clubs' best points and goals), `25E7` (the managers' entries), `26C3` (the history record), `2B01` (the list reorder) and `32E3` (the season's ageing).

A callee is either a *stub* (a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack, the first pushed first, and the watched bytes, answers AX from the script and may write memory;
a script answer is an int or `(AX, [(linear address, bytes), ...])`) or *observed* (the same record at its entry, and then its own code runs: the runtime's fill `24BC:0222` and move `24BC:01C2`). The routine `0C23`,
which `0E75` calls, runs for real. The memory is one flat image (the data segment, five 64 KiB segments for the tables the data segment's far pointers name, the stack segment); the instructions of each routine that
execute are recorded (`covered`)."""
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


T256 = _load('t532_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEGMENTS = {'rec': 0x5000, 'club': 0x6000, 'hist': 0x7000, 'cal': 0x8000, 'alt': 0xA000}       # the whole 64 KiB segments the far pointers of the cases point into
SPACES = {'ds': DS_SEG * 16, 'ss': SS_SEG * 16, **{k: v * 16 for k, v in SEGMENTS.items()}}
COMPARED = [n for n in SPACES if n != 'ss']          # the stack is compared only in the windows below: the other frames are dead stack
PARENT = 0xC000          # the frame pointer `0C23` is given when it is run on its own
WINDOWS = {'0C23': (PARENT - 0x140, PARENT + 0x100)}          # the parent frame `0C23` writes into
SIZE = 0xB0000
START = 0xFFF0
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
STUBS = {           # (segment, offset): (name, the words it pops, far)
    (0x1B55, 0x74AF): ('1B55:74AF', 0, True), (0x24BC, 0x0222): ('24BC:0222', 4, True), (0x24BC, 0x01C2): ('24BC:01C2', 5, True), (0x06E8, 0x0DCC): ('06E8:0DCC', 3, False), (0x1B55, 0x1735): ('1B55:1735', 2, True),
    (0x1B55, 0x1ADA): ('1B55:1ADA', 3, True), (0x06E8, 0x2593): ('06E8:2593', 3, False), (0x06E8, 0x24E9): ('06E8:24E9', 1, False), (0x06E8, 0x2207): ('06E8:2207', 1, False), (0x06E8, 0x246E): ('06E8:246E', 1, False),
    (0x06E8, 0x25E7): ('06E8:25E7', 1, False), (0x06E8, 0x1D4F): ('06E8:1D4F', 3, False), (0x06E8, 0x1C86): ('06E8:1C86', 0, False), (0x06E8, 0x2836): ('06E8:2836', 1, False), (0x06E8, 0x2A76): ('06E8:2A76', 1, False),
    (0x1B55, 0x0E7A): ('1B55:0E7A', 1, True), (0x06E8, 0x3123): ('06E8:3123', 3, False),
}
OBSERVED = ['24BC:0222', '24BC:01C2']          # recorded at the entry, then their own code runs
ENTRIES = {         # name: offset in 06E8, kind, words pushed, the last instruction's offset, the callees hooked
    '0C23': (0x0C23, 'near', 3, 0x0C65, []),
    '0E75': (0x0E75, 'far', 0, 0x102D, ['1B55:74AF', '24BC:0222', '24BC:01C2', '06E8:0DCC']),
    '2207': (0x2207, 'near', 1, 0x246B, ['1B55:1735', '1B55:1ADA']),
    '246E': (0x246E, 'near', 1, 0x24E6, ['24BC:01C2']),
    '24E9': (0x24E9, 'near', 1, 0x2590, []),
    '25E7': (0x25E7, 'near', 1, 0x26C0, ['06E8:2593']),
    '26C3': (0x26C3, 'far', 0, 0x27A9, ['24BC:01C2', '24BC:0222', '06E8:24E9', '06E8:2207', '06E8:246E', '06E8:25E7', '06E8:1D4F']),
    '2B01': (0x2B01, 'far', 0, 0x2B22, ['06E8:1C86', '24BC:01C2', '06E8:2836', '06E8:2A76']),
    '32E3': (0x32E3, 'far', 0, 0x3377, ['1B55:0E7A', '06E8:3123']),
}
CODE_SEG = 0x06E8
PARTS = [(0x06E8, [f'seg_06E8_0{i}.asm' for i in range(1, 7)]), (0x24BC, sorted(p.name for p in (ROOT / 'static/1-0-exe/code').glob('seg_24BC_*.asm')))]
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


def watched(name, memory):
    """The linear addresses a callee hook records at each call: the frame's counters and flags and the cup's slots for `0E75`, the human flag byte of the frame for `32E3`."""
    bp = SPACES['ss'] + START - 6
    if name == '0E75':
        slots = SPACES['ds'] + 0xD4FC          # and the thirty-two slots of the cup being filled, which `0DCC` reads
        return list(range(bp - 0x138, bp - 4)) + list(range(slots, slots + 32))          # below bp-0x138 the pushes overwrite
    if name == '32E3':
        return [bp - 3]
    return []


class Machine:
    """One emulator per routine, holding the listings and the callee hooks of that routine."""

    def __init__(self):
        self.ucs = {}
        self.covered = {name: set() for name in ENTRIES}

    def _build(self, name):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, b in image().items():
            uc.mem_write(a, bytes([b]))
        offset, kind, nargs, last, stubs = ENTRIES[name]
        for (seg, off), (stub, words, far) in STUBS.items():
            if stub in stubs:
                address = seg * 16 + off
                pops = 2 * words
                if stub not in OBSERVED:
                    uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                uc.hook_add(unicorn.UC_HOOK_CODE, self._stub, begin=address, end=address, user_data=(stub, words, far))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=CODE_SEG * 16 + offset, end=CODE_SEG * 16 + last, user_data=name)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        self.covered[name].add(address - CODE_SEG * 16)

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

    def run(self, name, args, memory, script, ax, max_steps=3000000):
        """`args` the words pushed (already placed in `memory`), `memory` the flat image of SIZE bytes. Returns the calls, the bytes of the compared spaces and windows, whether the stack is balanced, or an error."""
        if name not in self.ucs:
            self.ucs[name] = self._build(name)
        uc = self.ucs[name]
        offset, kind, nargs = ENTRIES[name][:3]
        for space, base in SPACES.items():
            uc.mem_write(base, bytes(memory[base:base + 0x10000]))
        self.watch = watched(name, memory)
        self.calls, self.script, self.fault = [], {k: list(v) for k, v in script.items()}, None
        t0 = 0xF000          # a place after the listings' code for the call and the `hlt`
        if kind == 'near':
            uc.mem_write(CODE_SEG * 16 + t0, b'\xe8' + ((offset - t0 - 3) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
            end = t0 + 3
        else:
            uc.mem_write(CODE_SEG * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + CODE_SEG.to_bytes(2, 'little') + b'\xf4')
            end = t0 + 5
        sp = START - 2 * nargs
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, CODE_SEG), (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, ax),
                       (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']), (X.UC_X86_REG_SI, INIT['si']), (X.UC_X86_REG_DI, INIT['di'])):
            uc.reg_write(reg, v)
        uc.ctl_flush_tb()
        try:
            uc.emu_start(CODE_SEG * 16 + t0, CODE_SEG * 16 + end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if self.fault is not None:
            self.ucs.pop(name)
            return {'error': f'interrupt {self.fault}'}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (CODE_SEG, end):
            return {'error': 'did not return'}
        final = {space: bytes(uc.mem_read(base, 0x10000)) for space, base in SPACES.items() if space in COMPARED}
        lo, hi = WINDOWS.get(name, (0, 0))
        window = bytes(uc.mem_read(SPACES['ss'] + lo, hi - lo)) if hi else b''
        return {'calls': self.calls, 'final': final, 'window': window, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'bp': uc.reg_read(X.UC_X86_REG_BP)}
