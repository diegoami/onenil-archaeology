"""T624: the whole of the bid screen `01EF:0B1F` and of the library's signed 32-bit division `26C9:0A67`, run as machine code (rebuilt from the committed listings, T256's loader).

`Machine.screen` runs `01EF:0B1F` with the routines of the price (`070C`, `49D7`, `485D`, `265B`, `342F`, `0A2A`, `0A67`, `04C0`, `04FA`) as the listings have them; the other callees are a `ret n` at their
entry that Python watches (`STUBS`): the words they pop are recorded, the key reader `232A:099B` writes the next scripted key to `DS:DE88`, the chairman test `1B55:3875` and the club's answer `01EF:07CC` answer from
scripts (`07CC` also writes the parent's flag `[bp - 9]` when its script says so, as its `0896`-`0899` do, and records the parent's price and bid).
`Machine.divide` calls `26C9:0A67` with the registers as given; a divide by zero (or the 386 path's overflow exception) runs the listing's runtime error handler up to the DOS exit (`int 21h` AH=4C)."""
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


T256 = _load('t624_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
ROWS8_SEG, ROWS15_SEG, CLUBS_SEG, REC_SEG = 0x3A00, 0x3C00, 0x3E00, 0x4000      # what `DS:D7BA`, `D7BE`, `D7C2` and `D7D2` point at
TABLE_SEGS = (ROWS8_SEG, ROWS15_SEG, CLUBS_SEG, REC_SEG)
TABLE_SIZE = 0x2000
DS_SIZE = 0x10000
START = 0xFFF0
BP0 = 0x1357
TRAMPOLINE = 0xFE00
MAX_STEPS = 3_000_000
PARTS = [(0x01EF, [f'seg_01EF_{i:02d}.asm' for i in range(1, 8)]), (0x06E8, ['seg_06E8_05.asm']), (0x1B55, ['seg_1B55_04.asm', 'seg_1B55_07.asm']),
         (0x24BC, ['seg_24BC_01.asm']), (0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)])]
# name: (segment, offset, far return, the number of words popped)
STUBS = {
    '076D': (0x232A, 0x076D, True, 1), '95B3': (0x0AB9, 0x95B3, True, 1), '052F': (0x232A, 0x052F, True, 4), '101E': (0x1B55, 0x101E, True, 4), '0A12': (0x26C9, 0x0A12, True, 5),
    '099B': (0x232A, 0x099B, True, 0), '3875': (0x1B55, 0x3875, True, 3), '07CC': (0x01EF, 0x07CC, False, 1),
}
ANSWER_STUBS = {'052F': STUBS['052F'], 'C0A3': (0x0AB9, 0xC0A3, True, 3)}          # the club's answer `07CC` with a computer seller: the message and the contract screen
# the instructions of the two routines: (segment, first address, last address)
SPANS = {'0B1F': (0x01EF, 0x0B1F, 0x0CFF), '0A67': (0x26C9, 0x0A67, 0x0B0C)}
ERROR_ENTRY = 0x010C          # the runtime's handler of the interrupt 0 (set at 26C9:0067-006D): `mov ax, 0xc8`, then the runtime error routine
_IMAGE = {}


def image():
    if not _IMAGE:
        for seg, parts in PARTS:
            _IMAGE.update(T256.listing_bytes(seg, parts))
    return _IMAGE


def lin(seg, off):
    return seg * 16 + off


class Machine:
    def __init__(self, stubs=STUBS):
        self.uc = None
        self.stubs = stubs
        self.at = {lin(s, o): name for name, (s, o, f, n) in stubs.items()}
        self.covered = {name: set() for name in SPANS}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, b in image().items():
            uc.mem_write(a, bytes([b]))
        for s, o, far, n in self.stubs.values():
            uc.mem_write(lin(s, o), (b'\xca' if far else b'\xc2') + (2 * n).to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        for name, (seg, lo, hi) in SPANS.items():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._cover, begin=lin(seg, lo), end=lin(seg, hi), user_data=name)
        for s, o, far, n in self.stubs.values():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._stub, begin=lin(s, o), end=lin(s, o))
        uc.hook_add(unicorn.UC_HOOK_INTR, self._interrupt)
        return uc

    def _cover(self, uc, address, size, name):
        self.covered[name].add(address - SPANS[name][0] * 16)

    def word(self, seg, off):
        return int.from_bytes(self.uc.mem_read(lin(seg, off), 2), 'little')

    def _stub(self, uc, address, size, _):
        name = self.at[address]
        _s, _o, far, n = self.stubs[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [self.word(SS_SEG, sp + 2 * i) for i in range(n)][::-1]      # in the order pushed
        ax = 0
        if name == '07CC':
            bp = words[0]
            self.calls.append((name, self.word(SS_SEG, bp - 4) | self.word(SS_SEG, bp - 2) << 16, self.word(SS_SEG, bp - 8) | self.word(SS_SEG, bp - 6) << 16))
            al, flag = self.answers.pop(0)
            ax = al
            if flag:
                uc.mem_write(lin(SS_SEG, bp - 9), b'\x01')
        else:
            self.calls.append((name,) + tuple(words))
            if name == '076D':
                ax = self.draws.pop(0)
            elif name == '3875':
                ax = self.chairman.pop(0)
            elif name == '099B':
                uc.mem_write(lin(DS_SEG, 0xDE88), (self.keys.pop(0) if self.keys else 1).to_bytes(2, 'little'))      # the script out: Escape
        uc.reg_write(X.UC_X86_REG_AX, ax)

    def _interrupt(self, uc, number, _):
        if number == 0:                                       # the divide exception: the CPU pushes the flags, CS and the faulting IP
            sp = uc.reg_read(X.UC_X86_REG_SP)
            for value in (uc.reg_read(X.UC_X86_REG_EFLAGS), uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)):
                sp -= 2
                uc.mem_write(lin(SS_SEG, sp), (value & 0xFFFF).to_bytes(2, 'little'))
            uc.reg_write(X.UC_X86_REG_SP, sp)
            self.faulted = True
            uc.emu_stop()
            return
        ah = uc.reg_read(X.UC_X86_REG_AX) >> 8 & 0xFF
        if number == 0x21 and ah == 0x06:
            self.text.append(uc.reg_read(X.UC_X86_REG_DX) & 0xFF)
        elif number == 0x21 and ah == 0x4C:
            self.exit_code = uc.reg_read(X.UC_X86_REG_AX) & 0xFF
            uc.emu_stop()
        else:
            assert number == 0x21 and ah == 0x25, (number, ah)       # the handler restores the vectors

    def _start(self, ds, tables, ss):
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        uc.mem_write(lin(DS_SEG, 0), bytes(ds))
        for seg in TABLE_SEGS:
            uc.mem_write(seg * 16, bytes(tables.get(seg, bytes(TABLE_SIZE))))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_BP, BP0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        self.calls, self.text, self.exit_code, self.faulted = [], [], None, False
        return uc

    def screen(self, ds, tables, ss, player, keys, chairman, answers, draws):
        """Run `01EF:0B1F(player)` (a near call)."""
        uc = self._start(ds, tables, ss)
        self.keys, self.chairman, self.answers, self.draws = list(keys), list(chairman), [tuple(a) for a in answers], list(draws)
        sp = START - 2
        uc.mem_write(lin(SS_SEG, sp), player.to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SP, sp)
        t = lin(0x01EF, TRAMPOLINE)
        rel = (0x0B1F - (TRAMPOLINE + 3)) & 0xFFFF
        uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
        uc.reg_write(X.UC_X86_REG_CS, 0x01EF)
        try:
            uc.emu_start(t, t + 3, count=MAX_STEPS)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if uc.reg_read(X.UC_X86_REG_IP) != TRAMPOLINE + 3:
            return {'error': 'did not return'}
        return {'calls': self.calls, 'balanced': uc.reg_read(X.UC_X86_REG_SP) == START, 'bp': uc.reg_read(X.UC_X86_REG_BP), 'dsreg': uc.reg_read(X.UC_X86_REG_DS),
                'ds': bytes(uc.mem_read(lin(DS_SEG, 0), DS_SIZE)), 'tables': {seg: bytes(uc.mem_read(seg * 16, TABLE_SIZE)) for seg in TABLE_SEGS}}

    def answer(self, ds, tables, player, price, bid):
        """`01EF:07CC`, the club's answer, on a machine of `ANSWER_STUBS`: the parent's frame holds the player, the price and the bid; the contract screen `0AB9:C0A3` answers 0 (no contract)."""
        uc = self._start(ds, tables, bytes(0x10000))
        parent = 0x8000
        for at, value in ((4, player), (-4, price & 0xFFFF), (-2, price >> 16), (-8, bid & 0xFFFF), (-6, bid >> 16)):
            uc.mem_write(lin(SS_SEG, parent + at), value.to_bytes(2, 'little'))
        sp = START - 2
        uc.mem_write(lin(SS_SEG, sp), parent.to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SP, sp)
        t = lin(0x01EF, TRAMPOLINE)
        uc.mem_write(t, b'\xe8' + ((0x07CC - (TRAMPOLINE + 3)) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
        uc.reg_write(X.UC_X86_REG_CS, 0x01EF)
        try:
            uc.emu_start(t, t + 3, count=MAX_STEPS)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if uc.reg_read(X.UC_X86_REG_IP) != TRAMPOLINE + 3:
            return {'error': 'did not return'}
        return {'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'flag': uc.mem_read(lin(SS_SEG, parent - 9), 1)[0], 'calls': [c[0] for c in self.calls],
                'balanced': uc.reg_read(X.UC_X86_REG_SP) == START}

    def divide(self, dividend, divisor, cpu):
        """`26C9:0A67` with `DS:A52A` = `cpu`, the dividend in DX:AX and the divisor in BX:CX (a far call from `26C9:FE00`)."""
        ds = bytearray(DS_SIZE)
        ds[0xA52A] = cpu
        uc = self._start(ds, {}, bytes(0x10000))
        uc.reg_write(X.UC_X86_REG_SP, START)
        t = lin(0x26C9, TRAMPOLINE)
        uc.mem_write(t, b'\x9a\x67\x0a\xc9\x26\xf4')
        for reg, v in ((X.UC_X86_REG_CS, 0x26C9), (X.UC_X86_REG_AX, dividend & 0xFFFF), (X.UC_X86_REG_DX, dividend >> 16 & 0xFFFF),
                       (X.UC_X86_REG_CX, divisor & 0xFFFF), (X.UC_X86_REG_BX, divisor >> 16 & 0xFFFF)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, t + 5, count=MAX_STEPS)
            if self.faulted:                                   # the exception handler
                uc.reg_write(X.UC_X86_REG_CS, 0x26C9)
                uc.emu_start(lin(0x26C9, ERROR_ENTRY), t + 5, count=MAX_STEPS)
        except unicorn.UcError as e:
            return {'error': str(e)}
        finally:
            if self.faulted:                                   # Unicorn keeps the exception as pending: the next divide exception would be a double fault (interrupt 8)
                self.uc = None
        if self.exit_code is not None:
            return {'exit': self.exit_code, 'text': bytes(self.text).decode('latin-1')}
        if uc.reg_read(X.UC_X86_REG_IP) != TRAMPOLINE + 5:
            return {'error': 'did not return'}
        reg = uc.reg_read
        return {'quotient': reg(X.UC_X86_REG_DX) << 16 & 0xFFFF0000 | reg(X.UC_X86_REG_AX) & 0xFFFF, 'remainder': (reg(X.UC_X86_REG_BX) & 0xFFFF) << 16 | reg(X.UC_X86_REG_CX) & 0xFFFF,
                'balanced': reg(X.UC_X86_REG_SP) == START, 'bp': reg(X.UC_X86_REG_BP), 'dsreg': reg(X.UC_X86_REG_DS)}
