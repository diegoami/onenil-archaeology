"""T493: nine routines of the library unit `24BC` run as machine code (Unicorn), rebuilt from the committed listings.

Real: the unit's own `0222`, `034B`, `0277`, `0243`, `0534` and the runtime's Pascal string routines `26C9:0B53`,
`0B6D`, `0BD2`. Stubbed (their arguments are recorded): `24BC:1CEC`, `1B30`, `066F`, `26B8:00B2` (the DOS
interrupt call) and `26C9:0116` (the program exit: the run stops there).
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t493_t256', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T256)
DS, SS = T256.DS_SEG, 0x9000
LIB = 0x24BC
TEXT, OUT, SCREEN = 0x6000, 0x7000, 0x5000           # the segments of the input string, the output string, the screen
SIZES = {TEXT: 0x200, OUT: 0x200, SCREEN: 0x1400}
# name: (offset, far, words popped by the caller's convention: the words pushed)
ENTRIES = {'00E4': (0x00E4, True), '0294': (0x0294, True), '02B2': (0x02B2, True), '036D': (0x036D, True),
           '039D': (0x039D, True), '0534': (0x0534, True), '06BE': (0x06BE, True), '08C0': (0x08C0, True),
           '08E5': (0x08E5, False)}
STUBS = {(LIB, 0x1CEC): ('1CEC', 0xC), (LIB, 0x1B30): ('1B30', 6), (LIB, 0x066F): ('066F', 4),
         (0x26B8, 0x00B2): ('00B2', 6)}
EXIT = (0x26C9, 0x0116)
_CODE = {}


def code():
    if not _CODE:
        _CODE.update(T256.listing_bytes(LIB, ['seg_24BC_01.asm', 'seg_24BC_02.asm']))
        _CODE.update(T256.listing_bytes(0x26C9, ['seg_26C9_01.asm', 'seg_26C9_02.asm', 'seg_26C9_03.asm']))
    return _CODE


_AT = {seg * 16 + off: name for (seg, off), (name, _) in STUBS.items()}
_SHARED = []                # one machine: each Unicorn instance holds a large translator buffer


class Machine:
    def __init__(self):
        self.calls = []

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in code().items():
            uc.mem_write(address, bytes([byte]))
        for (seg, off), (name, pops) in STUBS.items():
            uc.mem_write(seg * 16 + off, b'\xca' + pops.to_bytes(2, 'little'))
        uc.hook_add(unicorn.UC_HOOK_CODE, lambda u, a, n, user: _SHARED[0][1]._hook(u, a, n, user))
        return uc

    def _words(self, uc, count):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        return list(struct.unpack(f'<{count}H', bytes(uc.mem_read(SS * 16 + sp + 4, 2 * count))))

    def _string(self, uc, offset, segment):
        n = uc.mem_read(segment * 16 + offset, 1)[0]
        return bytes(uc.mem_read(segment * 16 + offset, n + 1))

    def _hook(self, uc, address, size, user):
        if address == self.exit_at:
            self.calls.append(('0116', uc.reg_read(X.UC_X86_REG_AX)))
            self.exited = True
            uc.emu_stop()
            return
        name = self.at.get(address)
        if name == '1CEC':                     # (col, row, high, low, string far): first pushed is deepest
            col, row, high, low, off, seg = self._words(uc, 6)
            self.calls.append((name, self._string(uc, off, seg), low, high, row, col))
        elif name == '066F':
            off, seg = self._words(uc, 2)
            self.calls.append((name, self._string(uc, off, seg)))
        elif name == '1B30':
            self.calls.append((name, *self._words(uc, 3)))
        elif name == '00B2':                   # the registers' far pointer, then the interrupt number
            off, seg, number = self._words(uc, 3)
            self.calls.append((name, number, bytes(uc.mem_read(seg * 16 + off, 8))))

    def run(self, name, words, ds_words=(), text=b'', screen=b'', df=False):
        """Run a routine with `words` as they are pushed; `ds_words` are (offset, value) words of the data segment;
        `df` is the direction flag on entry."""
        if not _SHARED:
            _SHARED.append([self._build(), self])
        uc = _SHARED[0][0]
        _SHARED[0][1] = self
        self.at, self.exit_at = _AT, EXIT[0] * 16 + EXIT[1]
        self.calls, self.exited = [], False
        uc.mem_write(DS * 16, bytes(0x10000))
        for offset, value in ds_words:
            uc.mem_write(DS * 16 + offset, struct.pack('<H', value))
        for seg, size in SIZES.items():
            content = text if seg == TEXT else screen if seg == SCREEN else b''
            uc.mem_write(seg * 16, bytes(content).ljust(size, b'\0'))
        uc.mem_write(SS * 16, bytes(0x10000))
        offset, far = ENTRIES[name]
        sp = 0xF000
        for word in words:
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word & 0xFFFF))
        top = sp + 2 * len(words)
        ret = [0xFFFF, LIB] if far else [0xFFFF]
        for word in reversed(ret):
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word))
        for reg, v in ((X.UC_X86_REG_SS, SS), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_ES, DS),
                       (X.UC_X86_REG_CS, LIB), (X.UC_X86_REG_BP, 0xE000), (X.UC_X86_REG_AX, 0xBEEF),
                       (X.UC_X86_REG_EFLAGS, 0x402 if df else 2)):
            uc.reg_write(reg, v)
        uc.emu_start(LIB * 16 + offset, LIB * 16 + 0xFFFF, count=400000)
        out = {'calls': list(self.calls), 'exited': self.exited}
        if not self.exited:
            if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (LIB, 0xFFFF):
                raise ValueError(f'{name} did not return')
            out['ax'] = uc.reg_read(X.UC_X86_REG_AX) & 0xFF
            out['sp'] = uc.reg_read(X.UC_X86_REG_SP) - top       # 0: the pushed words were all popped
            out['df'] = bool(uc.reg_read(X.UC_X86_REG_EFLAGS) & 0x400)
            out['ds'] = uc.reg_read(X.UC_X86_REG_DS)
        out['data'] = bytes(uc.mem_read(DS * 16, 0x10000))
        out['text'] = bytes(uc.mem_read(TEXT * 16, SIZES[TEXT]))
        out['out'] = bytes(uc.mem_read(OUT * 16, SIZES[OUT]))
        out['screen'] = bytes(uc.mem_read(SCREEN * 16, SIZES[SCREEN]))
        return out
