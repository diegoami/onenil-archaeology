"""T508 (from T504's harness): seven routines of the library segment 24BC run as machine code (rebuilt from the committed listings): the two string-drawing routines (`1C96` the linear screen's, `1CEC` the choice between the linear and the planar
screen), the video refresh switch (`1D87`), the processor and video test (`1DDA`), the shut-down screen (`1E4F`), the exit procedure (`1E8A`) and the library's initialisation (`1EEE`).
Every callee is a stub: a `ret n`/`retf n` at its entry that Python watches (it records the words it reads off the stack, answers AX from the script). A stub of the interrupt wrapper (`26B8:00B2`) also records the four first words of the
register record it is passed and may write the record (AX, BX, CX, DX, the flags word); a stub may also set the zero flag (`26C9:0C44`, the string comparison: its caller tests it) or write the two words the clock call stores (`26C9:181A`).
The processor and the video memory of `1DDA` are inputs: `cpu` ('386', '286' or '8086': AX is set to what that processor gives at the compare of the two processor tests, `HOOKS`) and `vga` (False: the byte stored at `ES:[DI-0x100]` reads back complemented).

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


T256 = _load('t508_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size): every region is a whole 64 KiB segment above the data segment and apart from the stack segment; offsets wrap at 16 bits inside it
    'str': (0x5000, 0x10000),           # where a string passed by a far pointer may lie
    'screen': (0xA000, 0x10000),        # where the far pointer `DS:E0E0` points (the graphics buffer)
}
POINTERS = {'screen': ('screen', 0xE0E0, 0x1234)}         # name: (region, the data segment's offset of the far pointer, the offset it holds by default): set only for the routines that use the region
DS_SIZE = 0x10000
START = 0xFFF0
INIT = {'bx': 0xB0B1, 'cx': 0xBABE, 'dx': 0xDEAD, 'si': 0x5151, 'di': 0xD1D1, 'es': 0xE5E5, 'bp': 0x1357}      # the registers at the entry (AX is a parameter of the case)
STUBS = {           # (segment, offset): (name, the bytes it pops, the words it records, far, what else it records: 'rec' the four first words of the register record the last two words point to)
    (0x26B8, 0x0094): ('26B8:0094', 6, 3, True, None), (0x26B8, 0x00B2): ('26B8:00B2', 6, 3, True, 'rec'), (0x24BC, 0x06BE): ('24BC:06BE', 4, 2, True, None), (0x24BC, 0x1BE8): ('24BC:1BE8', 0x12, 9, False, None),
    (0x24BC, 0x1B83): ('24BC:1B83', 2, 1, True, None), (0x24BC, 0x1B97): ('24BC:1B97', 0x14, 10, False, None), (0x24BC, 0x1C96): ('24BC:1C96', 0xE, 7, True, None), (0x24BC, 0x1D87): ('24BC:1D87', 2, 1, True, None),
    (0x24BC, 0x19ED): ('24BC:19ED', 0, 0, True, None), (0x24BC, 0x1AB7): ('24BC:1AB7', 0, 0, True, None), (0x24BC, 0x036D): ('24BC:036D', 0, 0, True, None), (0x24BC, 0x0D5F): ('24BC:0D5F', 4, 2, True, None),
    (0x24BC, 0x1991): ('24BC:1991', 0, 0, True, None), (0x24BC, 0x1E4F): ('24BC:1E4F', 0, 0, True, None), (0x24BC, 0x1485): ('24BC:1485', 6, 3, True, None), (0x24BC, 0x141F): ('24BC:141F', 0, 0, True, None),
    (0x24BC, 0x092B): ('24BC:092B', 4, 2, True, None), (0x24BC, 0x0CA0): ('24BC:0CA0', 0, 0, False, None), (0x24BC, 0x1A45): ('24BC:1A45', 0, 0, True, None), (0x24BC, 0x1DDA): ('24BC:1DDA', 0, 0, False, None),
    (0x26C9, 0x0878): ('26C9:0878', 6, 3, True, None), (0x26C9, 0x07E5): ('26C9:07E5', 4, 2, True, None), (0x26C9, 0x08A4): ('26C9:08A4', 2, 1, True, None), (0x26C9, 0x0C44): ('26C9:0C44', 8, 4, True, None),
    (0x26C9, 0x0B6D): ('26C9:0B6D', 0xA, 5, True, None), (0x26C9, 0x0A12): ('26C9:0A12', 0xA, 5, True, None), (0x26C9, 0x181A): ('26C9:181A', 0, 0, True, None),
}
EFFECTS = {         # name: what the elements of a tuple answer are, in order: 'AX' register, 'R0'..'R3' words 0 to 3 of the register record (AX, BX, CX, DX), 'FLAGS' the record's flags word (+0x12) and AX, 'ZF' the zero flag
                    # (set when the value is not 0), 'TC', 'TD' the words `DS:A51C`, `DS:A51E` (the clock call's CX and DX), None leaves it
    '26B8:00B2': ('R0', 'R1', 'R2', 'R3', 'FLAGS'), '26C9:0C44': ('ZF',), '26C9:181A': ('TC', 'TD'),
}
ENTRIES = {         # name: segment, offset, kind, the number of words pushed, the stubs, the last instruction address of the routine, the regions it uses, the size of its frame's locals, the instructions a run may take
    '1C96': (0x24BC, 0x1C96, 'far', 7, ['24BC:1BE8'], 0x1CE9, ['str'], 0x52, 3000),
    '1CEC': (0x24BC, 0x1CEC, 'far', 6, ['24BC:1C96', '24BC:1B83', '24BC:1B97'], 0x1D84, ['str'], 0x52, 3000),
    '1D87': (0x24BC, 0x1D87, 'far', 1, ['26B8:00B2'], 0x1DAC, [], 0x14, 3000),
    '1DDA': (0x24BC, 0x1DDA, 'near', 0, ['24BC:06BE', '24BC:1D87', '26B8:00B2', '24BC:19ED'], 0x1E4E, ['screen'], 0x16, 3000),
    '1E4F': (0x24BC, 0x1E4F, 'far', 0, ['24BC:1AB7', '24BC:19ED', '24BC:036D', '24BC:0D5F', '26C9:0878', '26C9:07E5'], 0x1E84, [], 0, 3000),
    '1E8A': (0x24BC, 0x1E8A, 'far', 0, ['24BC:1991', '26B8:0094', '26C9:08A4', '26C9:0C44', '24BC:1E4F'], 0x1ED4, [], 0x100, 3000),
    '1EEE': (0x24BC, 0x1EEE, 'far', 0, ['24BC:1485', '26C9:181A', '24BC:141F', '26C9:0B6D', '26C9:0A12', '24BC:1DDA', '24BC:092B', '24BC:0CA0', '24BC:1A45'], 0x1FBD, [], 0x100, 3000),
}
FIELDS = ('ENTRY_SEG', 'ENTRY_OFF', 'KIND', 'NARGS', 'STUBS', 'LAST', 'REGIONS', 'FRAME', 'STEPS')
PARTS = [(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)])]
HOOKS = {           # the processor and the video memory (`1DDA`): the address of the instruction whose input the oracle sets
    'cpu8086': (0x24BC, 0x1DE4),        # the `cmp ax, sp` after `push sp; pop ax`: an 8086 pushes SP less 2, so AX is SP - 2 (not SP)
    'cpu286': (0x24BC, 0x1DF1),         # the `test ax, 0x3000` after `popf; pushf; pop ax`: a 286 keeps bits 12 to 15 of the flags 0 (AX has them 0)
    'novga': (0x24BC, 0x1E2E),          # the `cmp byte ptr es:[di - 0x100], 0x7a`: without video memory the byte reads back complemented
}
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
    runs only inside the routines' own address ranges (it records the addresses executed) and at the stubs' entries and the three addresses of `HOOKS`."""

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
        self.cpu = '386'
        self.vga = True

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, entry in ENTRIES.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=entry[0] * 16 + entry[1], end=entry[0] * 16 + entry[5], user_data=name)
        for (seg, off) in STUBS:
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        for key, (seg, off) in HOOKS.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._machine, begin=seg * 16 + off, end=seg * 16 + off, user_data=key)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = intno
        uc.emu_stop()

    def _cover(self, uc, address, size, name):
        if name == self.current:
            self.covered[name].add(address - ENTRIES[name][0] * 16)

    def _flag(self, uc, mask, value):
        flags = uc.reg_read(X.UC_X86_REG_EFLAGS)
        uc.reg_write(X.UC_X86_REG_EFLAGS, flags | mask if value else flags & ~mask)

    def _machine(self, uc, address, size, key):
        """The processor and the video memory the case asks for."""
        if key == 'cpu8086' and self.cpu == '8086':
            uc.reg_write(X.UC_X86_REG_AX, uc.reg_read(X.UC_X86_REG_AX) - 2 & 0xFFFF)
        elif key == 'cpu286' and self.cpu == '286':
            uc.reg_write(X.UC_X86_REG_AX, uc.reg_read(X.UC_X86_REG_AX) & 0x0FFF)
        elif key == 'novga' and not self.vga:
            cell = uc.reg_read(X.UC_X86_REG_ES) * 16 + (uc.reg_read(X.UC_X86_REG_DI) - 0x100 & 0xFFFF)
            uc.mem_write(cell, bytes([uc.mem_read(cell, 1)[0] ^ 0xFF]))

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
                elif target == 'ZF':
                    self._flag(uc, 0x40, value)
                elif target in ('TC', 'TD'):
                    uc.mem_write(DS_SEG * 16 + (0xA51C if target == 'TC' else 0xA51E), (value & 0xFFFF).to_bytes(2, 'little'))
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

    def run(self, name, args, ds, regions, ss, script=None, offsets=None, ax=0xBEEF, max_steps=None, cpu='386', vga=True, cx=None):
        """`args` the words in the order pushed (already placed in `ss` by `place_args`), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `ss` the 64 KiB stack image, `script` {stub: [answers]},
        `offsets` {pointer: offset of its far pointer}, `ax` and `cx` the values of AX and CX at the entry, `cpu` and `vga` the processor and the video memory (`HOOKS`)."""
        if self.fault is not None:
            self.uc = None          # the emulator that stopped in a fault is not used again (its state is in the middle of the exception): a new one is built
        if self.uc is None:
            self.stub_addresses = [seg * 16 + off for seg, off in STUBS]
            self.uc = self._build()
        uc = self.uc
        self._stubs(uc, name)
        self.current = name
        self.fault = None
        self.cpu, self.vga = cpu, vga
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
        if kind == 'near':
            uc.mem_write(seg * 16 + t0, b'\xe8' + (offset - (t0 + 3) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
            end = seg * 16 + t0 + 3
        else:
            uc.mem_write(seg * 16 + t0, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = seg * 16 + t0 + 5
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, INIT['es']), (X.UC_X86_REG_CS, seg),
                       (X.UC_X86_REG_BP, INIT['bp']), (X.UC_X86_REG_AX, ax), (X.UC_X86_REG_BX, INIT['bx']), (X.UC_X86_REG_CX, INIT['cx'] if cx is None else cx), (X.UC_X86_REG_DX, INIT['dx']), (X.UC_X86_REG_SI, INIT['si']),
                       (X.UC_X86_REG_DI, INIT['di'])):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + t0, end, count=ENTRIES[name][8] if max_steps is None else max_steps)
        except unicorn.UcError as e:
            if self.fault is None:
                return {'error': str(e)}
        out = {'calls': list(self.calls), 'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)), 'ss': bytearray(uc.mem_read(SS_SEG * 16, 0x10000)),
               'regions': {key: bytes(uc.mem_read(REGIONS[key][0] * 16, REGIONS[key][1])) for key in used}}
        if self.fault is not None:
            return {**out, 'fault': self.fault, 'regs': None, 'balanced': None}
        landed = (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP))
        if landed != (seg, end - seg * 16):
            return {'error': 'did not return'}
        regs = [uc.reg_read(r) for r in (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX, X.UC_X86_REG_SI, X.UC_X86_REG_DI, X.UC_X86_REG_ES, X.UC_X86_REG_DS, X.UC_X86_REG_BP)]
        return {**out, 'fault': None, 'regs': regs, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == sp + 2 * nargs}
