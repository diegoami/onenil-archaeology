"""T528: eight routines of the program's segment `01EF` run as machine code (rebuilt from the committed listings): `2142` (the new season's levels), `22CE` (the ranks), `232F` (the supporters' blend), `3524` (the staff browser loop),
`3B5C` and `3CB1` (the new game's staff table), `4A8F` (the European ties' draw step) and `4D08` (the week advance).

Every callee is a stub: a `ret n`/`retf n` at its entry that Python watches. It records the words it reads off the stack (the first pushed first) and the watched bytes of the memory, answers AX from the script and may write memory
(a script answer is an int or `(AX, [(linear address, bytes), ...])`). The one helper left to run is `26C9:0E1F` (the set test of the week advance, a few instructions of the library). The memory is one flat image
(the data segment, five 64 KiB segments for the tables the data segment's far pointers name, the stack segment); the instructions of each routine that execute are recorded (`covered`)."""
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


T256 = _load('t528_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEGMENTS = {'rec': 0x5000, 'club': 0x6000, 'staff': 0x7000, 'sched': 0x8000, 'alt': 0xA000}       # the whole 64 KiB segments the far pointers of the cases point into
SPACES = {'ds': DS_SEG * 16, 'ss': SS_SEG * 16, **{k: v * 16 for k, v in SEGMENTS.items()}}
COMPARED = [n for n in SPACES if n != 'ss']          # the stack is not compared: the frames are dead stack
SIZE = 0xB0000
START = 0xFFF0
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}
STUBS = {           # (segment, offset): (name, the words it pops, far)
    (0x24BC, 0x0222): ('24BC:0222', 4, True), (0x01EF, 0x1EAA): ('01EF:1EAA', 4, False), (0x01EF, 0x1FF2): ('01EF:1FF2', 5, False), (0x24BC, 0x01C2): ('24BC:01C2', 5, True), (0x01EF, 0x21F0): ('01EF:21F0', 3, False),
    (0x24BC, 0x0203): ('24BC:0203', 5, True), (0x01EF, 0x2EFA): ('01EF:2EFA', 1, False), (0x01EF, 0x3377): ('01EF:3377', 1, False), (0x01EF, 0x2FF3): ('01EF:2FF3', 2, False), (0x232A, 0x052F): ('232A:052F', 4, True),
    (0x26C9, 0x0A12): ('26C9:0A12', 5, True), (0x232A, 0x099B): ('232A:099B', 0, True), (0x232A, 0x0EC4): ('232A:0EC4', 3, True), (0x01EF, 0x32DE): ('01EF:32DE', 2, False), (0x01EF, 0x311D): ('01EF:311D', 2, False),
    (0x232A, 0x0FD7): ('232A:0FD7', 6, True), (0x232A, 0x076D): ('232A:076D', 1, True), (0x24BC, 0x04C0): ('24BC:04C0', 4, True), (0x01EF, 0x3B5C): ('01EF:3B5C', 3, False), (0x06E8, 0x1384): ('06E8:1384', 2, True),
    (0x1B55, 0x3D6D): ('1B55:3D6D', 1, True), (0x232A, 0x0085): ('232A:0085', 0, True), (0x0AB9, 0xEAB6): ('0AB9:EAB6', 1, True), (0x01EF, 0x4ACD): ('01EF:4ACD', 1, False), (0x06E8, 0x106A): ('06E8:106A', 1, True),
    (0x06E8, 0x0AD1): ('06E8:0AD1', 2, True), (0x01EF, 0x4A8F): ('01EF:4A8F', 3, False), (0x06E8, 0x067E): ('06E8:067E', 0, True), (0x1998, 0x16B1): ('1998:16B1', 1, True), (0x1998, 0x15FA): ('1998:15FA', 0, True),
    (0x01EF, 0x01B2): ('01EF:01B2', 0, False), (0x06E8, 0x3A1D): ('06E8:3A1D', 0, True), (0x1B55, 0x36B5): ('1B55:36B5', 1, True), (0x1B55, 0x378A): ('1B55:378A', 1, True), (0x1B55, 0x6E74): ('1B55:6E74', 0, True),
    (0x232A, 0x06E5): ('232A:06E5', 2, True), (0x1B55, 0x7991): ('1B55:7991', 0, True), (0x01EF, 0x29CE): ('01EF:29CE', 1, False), (0x01EF, 0x25FD): ('01EF:25FD', 0, False), (0x01EF, 0x2CD1): ('01EF:2CD1', 0, False),
    (0x01EF, 0x3A66): ('01EF:3A66', 0, False), (0x1B55, 0x7164): ('1B55:7164', 0, True), (0x01EF, 0x37A6): ('01EF:37A6', 0, False),
}
ENTRIES = {         # name: offset in 01EF, kind, words pushed, the last instruction's offset, the stubs
    '2142': (0x2142, 'far', 0, 0x21EF, ['24BC:0222', '01EF:1EAA', '01EF:1FF2']),
    '22CE': (0x22CE, 'near', 0, 0x232E, ['24BC:01C2', '01EF:21F0', '24BC:0203']),
    '232F': (0x232F, 'near', 0, 0x23B8, []),
    '3524': (0x3524, 'far', 0, 0x3621, ['01EF:2EFA', '01EF:3377', '01EF:2FF3', '232A:052F', '26C9:0A12', '232A:099B', '232A:0EC4', '01EF:32DE', '01EF:311D', '232A:0FD7']),
    '3B5C': (0x3B5C, 'near', 3, 0x3CAE, ['232A:076D', '24BC:04C0']),
    '3CB1': (0x3CB1, 'near', 0, 0x3CD9, ['01EF:3B5C']),
    '4A8F': (0x4A8F, 'near', 3, 0x4ACA, ['06E8:1384', '1B55:3D6D']),
    '4D08': (0x4D08, 'far', 0, 0x4F80, ['232A:0085', '24BC:0222', '0AB9:EAB6', '01EF:4ACD', '06E8:106A', '06E8:0AD1', '01EF:4A8F', '06E8:1384', '06E8:067E', '1998:16B1', '1998:15FA', '01EF:01B2', '06E8:3A1D', '1B55:36B5',
                                        '1B55:378A', '1B55:6E74', '232A:06E5', '1B55:7991', '01EF:29CE', '01EF:25FD', '01EF:2CD1', '01EF:3A66', '1B55:7164', '01EF:37A6']),
}
CODE_SEG = 0x01EF
PARTS = [(0x01EF, [f'seg_01EF_0{i}.asm' for i in range(1, 8)]), (0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)])]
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
    """The linear addresses a stub records at each call: the week-state record's week and manager bytes (the pointer as it was at the entry) for the week advance, the key byte for the browser loop."""
    ds = SPACES['ds']
    if name == '4D08':
        off = int.from_bytes(memory[ds + 0xD7D2:ds + 0xD7D4], 'little')
        seg = int.from_bytes(memory[ds + 0xD7D4:ds + 0xD7D6], 'little')
        return [seg * 16 + off, seg * 16 + ((off + 4) & 0xFFFF)]
    if name == '3524':
        return [ds + 0xDE88]
    return []


class Machine:
    """One emulator per routine, holding the listings and the stubs of that routine."""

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
        queue = self.script.get(stub, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            answer, writes = answer
            for at, data in writes:
                uc.mem_write(at, bytes(data))
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def run(self, name, args, memory, script, ax, max_steps=200000):
        """`args` the words pushed (already placed in `memory`), `memory` the flat image of SIZE bytes. Returns the calls, the changed bytes of the compared spaces, whether the stack is balanced, or an error."""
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
        return {'calls': self.calls, 'final': final, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'bp': uc.reg_read(X.UC_X86_REG_BP)}
