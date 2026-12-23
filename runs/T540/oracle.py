"""T540 (from T508's harness): six helper routines of the library segment 24BC run as machine code (rebuilt from the committed listings): the attribute painter (`034B`), the save and restore of the 25th screen row (`0568`,
`0598`), the message with a key wait (`0702`), the keypress test (`0C58`) and the close of the current file (`1054`).
Every callee is a stub (a `ret n`/`retf n` at its entry that Python watches: it records the words it reads off the stack and answers AX from the script), but the block move `24BC:01C2` of `0568`/`0598` and the runtime's string
routines `26C9:0B53`, `0BD2`, `0B6D` of `0702`, which run as machine code. The string-drawing callee `0637` records the Pascal string its far pointer points at; the interrupt wrapper `26B8:00A7` also records the four words of the
register record it is passed; the mouse/key poll `098F` may set the words `DS:DE8C` and `DS:DE8E` (a tuple answer).

The stack is a whole 64 KiB segment filled with junk before the arguments are pushed. The instructions each routine executes are recorded (`covered`)."""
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


T256 = _load('t540_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment apart from the data and stack segments; offsets wrap at 16 bits inside it
    'buf': (0x5000, 0x10000),           # where a far pointer argument points (the cells of `034B`, the message of `0702`)
    'screen': (0xB800, 0x10000),        # the text screen: the far pointer `DS:DE1E` (its offset and segment words) points at it
}
POINTERS = {'screen': ('screen', 0xDE1E, 0)}         # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
DS_SIZE = 0x10000
START = 0xFFF0
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}      # the registers at the entry (AX and DF are parameters of the case)
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, what else it records: 'rec' the four first words of the register record, 'str' the Pascal string at the far pointer)
    (0x24BC, 0x0568): ('24BC:0568', 0, 0, True, None), (0x24BC, 0x0598): ('24BC:0598', 0, 0, True, None), (0x24BC, 0x0637): ('24BC:0637', 4, 2, True, 'str'), (0x24BC, 0x0C17): ('24BC:0C17', 0, 0, True, None),
    (0x24BC, 0x098F): ('24BC:098F', 4, 2, True, None), (0x26B8, 0x00A7): ('26B8:00A7', 4, 2, True, 'rec'),
}
EFFECTS = {         # name: what the elements of a tuple answer are: 'AX' the register, 'DE8C' and 'DE8E' the words of the data segment
    '24BC:098F': ('AX', 'DE8C', 'DE8E'),
}
ENTRIES = {         # name: segment, offset, kind, the number of words pushed, the stubs, the last instruction address of the routine, the regions it uses, the size of its frame's locals, the instructions a run may take
    '034B': (0x24BC, 0x034B, 'far', 4, [], 0x036A, ['buf', 'screen'], 0, 400000),
    '0568': (0x24BC, 0x0568, 'far', 0, [], 0x0597, ['screen'], 0, 3000),
    '0598': (0x24BC, 0x0598, 'far', 0, [], 0x05C7, ['screen'], 0, 3000),
    '0702': (0x24BC, 0x0702, 'far', 2, ['24BC:0568', '24BC:0637', '24BC:0C17', '24BC:0598'], 0x0779, ['buf'], 0x152, 3000),
    '0C58': (0x24BC, 0x0C58, 'far', 0, ['24BC:098F'], 0x0C80, [], 2, 3000),
    '1054': (0x24BC, 0x1054, 'far', 0, ['26B8:00A7'], 0x1076, [], 0x14, 3000),
}
PARTS = [(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]), (0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)])]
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


def with_pointers(ds, regions, offsets=None):
    """The data segment with the far pointers of the routine's regions set (the harness writes them before each run); `offsets` {pointer: the offset it holds} replaces the default offset of a pointer."""
    ds = bytearray(ds)
    for key, (region, at, off) in POINTERS.items():
        if region in regions:
            off = (offsets or {}).get(key, off)
            ds[at:at + 4] = off.to_bytes(2, 'little') + REGIONS[region][0].to_bytes(2, 'little')
    return ds


def junk_stack(seed):
    """The stack segment before anything is pushed: nonzero junk that depends on the seed (every byte a routine writes then differs from it, unless it writes the same byte)."""
    period = bytes((a * 37 + seed * 101) % 251 + 1 for a in range(251))
    return bytearray((period * 262)[:0x10000])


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
        for name, entry in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=entry[0] * 16 + entry[1], end=entry[0] * 16 + entry[5], user_data=name)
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
        for (seg, off), (name, pops, count, far, extra) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in entry[4]:
                uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
                self.at[address] = (name, count, 4 if far else 2, extra)
        uc.ctl_flush_tb()          # a translated block of an earlier stub set must not run

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, count, skip, extra = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        words = [self._word(uc, SS_SEG * 16 + sp + skip + 2 * i) for i in range(count)]      # the lowest address first: the last pushed
        words.reverse()
        if extra == 'str':
            at = words[-2] * 16 + words[-1]
            words = [bytes(uc.mem_read(at, uc.mem_read(at, 1)[0] + 1))]
        if extra == 'rec':
            record = words[-2] * 16 + words[-1]          # the far pointer (segment, offset) of the register record
            words += [self._word(uc, record + 2 * i) for i in range(4)]
        self.calls.append((name, *words))
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            ax = 0
            for target, value in zip(EFFECTS[name], answer):
                if target == 'AX':
                    ax = value
                else:
                    uc.mem_write(DS_SEG * 16 + int(target, 16), (value & 0xFFFF).to_bytes(2, 'little'))
            answer = ax
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=None, df=0):
        """`args` the words in the order pushed (already placed in `ss`), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `ss` the 64 KiB stack image, `script` {stub: [answers]}, `offsets` {pointer:
        offset of its far pointer}, `ax` and `df` the value of AX and the direction flag at the entry."""
        if self.fault is not None:
            self.uc = None          # the emulator that stopped in a fault is not used again: a new one is built
        if self.uc is None:
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        used = ENTRIES[name][6]
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds, used, offsets)))
        regions = regions or {}
        for key in used:
            seg, size = REGIONS[key]
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        seg, offset, kind, nargs = ENTRIES[name][:4]
        sp = START - 2 * nargs
        t0 = self._tramp(seg)
        uc.mem_write(seg * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
        end = seg * 16 + t0 + 5
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, seg),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']), (X.UC_X86_REG_SI, INIT['si']),
                       (X.UC_X86_REG_DI, INIT['di']), (X.UC_X86_REG_EFLAGS, 2 | (0x400 if df else 0))):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + t0, end, count=ENTRIES[name][8] if max_steps is None else max_steps)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        out = {'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
               'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in used}}
        if self.fault is not None:
            return {**out, 'fault': self.fault, 'regs': None, 'balanced': None}
        landed = (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP))
        if landed != (seg, end - seg * 16):
            return {'error': 'did not return'}
        regs = [uc.reg_read(r) for r in (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX, X.UC_X86_REG_SI, X.UC_X86_REG_DI, X.UC_X86_REG_ES, X.UC_X86_REG_DS, X.UC_X86_REG_BP)]
        regs.append(uc.reg_read(X.UC_X86_REG_EFLAGS) >> 10 & 1)
        return {**out, 'fault': None, 'regs': regs, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs}
