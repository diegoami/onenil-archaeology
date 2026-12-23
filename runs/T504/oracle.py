"""T504 (from T500's harness): twelve routines of the library segment 24BC run as machine code (rebuilt from the committed listings): the timer-tick handler (`18FF`, entered at its register saves `18F7`, left by `iret`), the vector
restore (`194F`), the timer-rate set (`197C`), the timer reset (`1991`), the wait (`19A6`), the text mode (`19ED`), the palette set-up (`1A45`, `1AB7`, `1AD5`) and the VGA graphics-controller writes (`1B08`, `1B1C`, `1B30`).
Every callee is a stub: a `ret n`/`retf n` at its entry that Python watches (it records the words it reads off the stack, answers AX from the script). A stub of the interrupt wrapper (`26B8:00B2`) also records the four first
words of the register record it is passed and may write the record (AX, BX, CX, DX, the flags word); a stub that sets a word of the data segment or advances the clock longword takes a tuple answer (`EFFECTS`). The port writes (`out`)
are hooked and recorded in order with the stub calls: ('OUT', port, value).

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


T256 = _load('t504_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment and apart from the stack segment; offsets wrap at 16 bits inside it
    'tick': (0x5000, 0x10000),          # where the far pointer `DS:DE26` points (the clock longword)
}
POINTERS = {'tick': ('tick', 0xDE26, 0x40)}         # name: (region, the data segment's offset of the far pointer, the offset it holds by default)
DS_SIZE = 0x10000
START = 0xFFF0
RET_AT = 0x0800                 # the `hlt` the handler's `iret` returns to (segment 0: no listing, no region, no stack there)
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357, 'ds_handler': 0x1234}      # the registers at the entry (AX is a parameter of the case)
KIND = {'far': 0, 'near': 1, 'handler': 2}
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, what else it records: 'rec' the four first words of the register record the last two words point to)
    (0x26B8, 0x0094): ('26B8:0094', 6, 3, True, None), (0x26B8, 0x00B2): ('26B8:00B2', 6, 3, True, 'rec'), (0x24BC, 0x0C58): ('24BC:0C58', 0, 0, True, None), (0x24BC, 0x0D5F): ('24BC:0D5F', 4, 2, True, None),
    (0x24BC, 0x01C2): ('24BC:01C2', 10, 5, True, None), (0x24BC, 0x1AD5): ('24BC:1AD5', 4, 2, True, None), (0x24BC, 0x0222): ('24BC:0222', 8, 4, True, None),
}
EFFECTS = {         # name: what the elements of a tuple answer are, in order: 'AX' register, 'R0'..'R3' words 0 to 3 of the register record (AX, BX, CX, DX), 'FLAGS' the record's flags word (+0x12) and AX,
                    # 'TICK' an amount added to the clock longword `DS:DE26` points at (32 bits, wrapping), None leaves it
    '26B8:00B2': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '24BC:0C58': ('AX', 'TICK'),
}
ENTRIES = {         # name: segment, offset, kind, the number of words pushed, the stubs, the last instruction address of the routine, the regions it uses, the size of its frame's locals, the instructions a run may take
    '18FF': (0x24BC, 0x18F7, 'handler', 3, [], 0x194E, ['tick'], 0, 3000),
    '194F': (0x24BC, 0x194F, 'near', 1, ['26B8:0094'], 0x1979, [], 0, 3000),
    '197C': (0x24BC, 0x197C, 'far', 1, [], 0x198E, [], 0, 3000),
    '1991': (0x24BC, 0x1991, 'far', 0, ['26B8:0094'], 0x19A5, [], 0, 3000),
    '19A6': (0x24BC, 0x19A6, 'far', 1, ['24BC:0C58'], 0x19EA, ['tick'], 4, 3000),
    '19ED': (0x24BC, 0x19ED, 'far', 0, ['26B8:00B2', '24BC:0D5F'], 0x1A44, [], 0x14, 3000),
    '1A45': (0x24BC, 0x1A45, 'far', 0, ['26B8:00B2', '24BC:01C2', '24BC:1AD5'], 0x1AB6, [], 0x14, 3000),
    '1AB7': (0x24BC, 0x1AB7, 'far', 0, ['26B8:00B2'], 0x1AD4, [], 0x14, 3000),
    '1AD5': (0x24BC, 0x1AD5, 'far', 2, ['26B8:00B2'], 0x1B05, [], 0x14, 3000),
    '1B08': (0x24BC, 0x1B08, 'far', 1, [], 0x1B19, [], 0, 3000),
    '1B1C': (0x24BC, 0x1B1C, 'far', 1, [], 0x1B2D, [], 0, 3000),
    '1B30': (0x24BC, 0x1B30, 'far', 3, ['24BC:0222'], 0x1B80, [], 0, 3000),
}
FIELDS = ('ENTRY_SEG', 'ENTRY_OFF', 'KIND', 'NARGS', 'STUBS', 'LAST', 'REGIONS', 'FRAME', 'STEPS')
PARTS = [(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)])]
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
    runs only inside the routines' own address ranges (it records the addresses executed) and at the stubs' entries; `out` is hooked and recorded."""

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
        uc.hook_add(unicorn.UC_HOOK_INSN, self._out, None, 1, 0, X.UC_X86_INS_OUT)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _out(self, uc, port, size, value, user):
        self.calls.append(('OUT', port, value & 0xFF if size == 1 else value))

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
        record = None
        if extra == 'rec':
            record = words[-2] * 16 + words[-1]          # the far pointer (segment, offset) of the register record
            words += [self._word(uc, record + 2 * i) for i in range(4)]
        self.calls.append((name, *words))
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            ax = 0
            for target, value in zip(EFFECTS[name], answer):
                if value is None:
                    continue
                if target == 'AX':
                    ax = value
                elif target == 'TICK':
                    off, seg = self._word(uc, DS_SEG * 16 + 0xDE26), self._word(uc, DS_SEG * 16 + 0xDE28)
                    low = self._word(uc, seg * 16 + off)
                    high = self._word(uc, seg * 16 + (off + 2 & 0xFFFF))
                    total = (high << 16 | low) + value & 0xFFFFFFFF
                    uc.mem_write(seg * 16 + off, (total & 0xFFFF).to_bytes(2, 'little'))
                    uc.mem_write(seg * 16 + (off + 2 & 0xFFFF), (total >> 16).to_bytes(2, 'little'))
                elif target == 'FLAGS':
                    uc.mem_write(record + 0x12, (value & 0xFFFF).to_bytes(2, 'little'))
                    ax = value
                else:
                    uc.mem_write(record + 2 * int(target[1]), (value & 0xFFFF).to_bytes(2, 'little'))
            answer = ax
        uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF)

    def _tramp(self, seg):
        """A place in the segment (free of the listing's bytes and of the stubs) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image or any(a <= base + i < a + 4 for a in self.stub_addresses) for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=None):
        """`args` the words in the order pushed (already placed in `ss` by `place_args`), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `ss` the 64 KiB stack image, `script` {stub: [answers]},
        `offsets` {pointer: offset of its far pointer}, `ax` the value of AX at the entry. A handler is started at its first save with the three words of an interrupt's return (flags, cs, ip) on the stack."""
        if self.fault is not None:
            self.uc = None          # the emulator that stopped in a fault is not used again (its state is in the middle of the exception): a new one is built
        if self.uc is None:
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds, offsets)))
        regions = regions or {}
        for key in ENTRIES[name][6]:
            seg, size = REGIONS[key]
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        seg, offset, kind, nargs = ENTRIES[name][:4]
        sp = START - 2 * nargs
        handler = kind == 'handler'
        if handler:
            t0, end = offset, RET_AT
            uc.mem_write(RET_AT, b'\xf4')
        else:
            t0 = self._tramp(seg)
            if kind == 'near':
                uc.mem_write(seg * 16 + t0, b'\xe8' + (offset - (t0 + 3) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
                end = seg * 16 + t0 + 3
            else:
                uc.mem_write(seg * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
                end = seg * 16 + t0 + 5
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, INIT['ds_handler'] if handler else DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, seg),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx']), (X.UC_X86_REG_DX, INIT['dx']), (X.UC_X86_REG_SI, INIT['si']),
                       (X.UC_X86_REG_DI, INIT['di'])):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + t0, end, count=ENTRIES[name][8] if max_steps is None else max_steps)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        out = {'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'ss': bytearray(uc.mem_read(SS_SEG * 16, 0x10000)),
               'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in ENTRIES[name][6]}}
        if self.fault is not None:
            return {**out, 'fault': self.fault, 'regs': None, 'balanced': None}
        landed = (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP))
        if landed != ((0, RET_AT) if handler else (seg, end - seg * 16)):
            return {'error': 'did not return'}
        regs = [uc.reg_read(r) for r in (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX, X.UC_X86_REG_SI, X.UC_X86_REG_DI, X.UC_X86_REG_ES, X.UC_X86_REG_DS, X.UC_X86_REG_BP)]
        if handler:
            regs.append(uc.reg_read(X.UC_X86_REG_EFLAGS) & 0xFFFF)
        return {**out, 'fault': None, 'regs': regs, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs}
