"""T482: the runtime routines of segment 26C9 (the Pascal Real arithmetic: add, subtract, multiply, divide, longint to real, real to integer, the comparisons) run as machine code (as in T256 to T474:
rebuilt from the committed listings `seg_26C9_02.asm`, `seg_26C9_03.asm`).

The routines take their numbers in registers (a Real is AL = exponent, AH = low mantissa byte, BX = the middle word, DX = the high word with the sign in bit 15; the second operand is CL, CH, SI, DI). The harness gives
the registers, runs the routine to its `ret` / `retf` and returns the registers and the flags CF, ZF, SF; a run that ends in the runtime's halt (`26C9:010F`, the routines' error exit: `mov ax, 0xCD / 0xC8 / 0xCF; jmp 0x10F`)
is recorded as `halt` with the AX it was given. Nothing outside the batch is stubbed: the multiply `1078` and `1174`, the normaliser `1159` ... run for real.
"""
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


T256 = _load('t482_t256_oracle', ROOT / 'runs/T256/oracle.py')
SEG = 0x26C9
SS_SEG = T256.SS_SEG
DS_SEG = T256.DS_SEG
HALT = 0x010F
TRAMPOLINE = 0xF000        # past the code, in the same segment
ENTRIES = {'0FB1': (0x0FB1, False), '0FB5': (0x0FB5, False), '117B': (0x117B, False), '11F2': (0x11F2, False), '1209': (0x1209, False), '121C': (0x121C, False), '1258': (0x1258, False),
           '12C6': (0x12C6, True), '12D8': (0x12D8, True), '12DE': (0x12DE, True), '12EC': (0x12EC, True), '12F8': (0x12F8, True), '1312': (0x1312, False), '131C': (0x131C, False), '1330': (0x1330, False)}
REGS = ('ax', 'bx', 'cx', 'dx', 'si', 'di')
_REG = {'ax': X.UC_X86_REG_AX, 'bx': X.UC_X86_REG_BX, 'cx': X.UC_X86_REG_CX, 'dx': X.UC_X86_REG_DX, 'si': X.UC_X86_REG_SI, 'di': X.UC_X86_REG_DI, 'bp': X.UC_X86_REG_BP}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_26C9_02.asm', 'seg_26C9_03.asm']))
    return _IMAGE


class Scene:
    def __init__(self):
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        mem = image()
        runs, last = [], None
        for a in sorted(mem):
            if last is not None and a == last + 1:
                runs[-1][1].append(mem[a])
            else:
                runs.append((a, bytearray([mem[a]])))
            last = a
        for a, raw in runs:
            uc.mem_write(a, bytes(raw))
        uc.mem_write(SEG * 16 + HALT, b'\xf4')            # the runtime's halt: a `hlt`; the run is told apart by its address
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=SEG * 16 + HALT, end=SEG * 16 + HALT)
        return uc

    def _hook(self, uc, address, size, user):
        self.halt = uc.reg_read(X.UC_X86_REG_AX)
        uc.emu_stop()

    def run(self, name, regs, bp=0xBABE):
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        offset, far = ENTRIES[name]
        self.halt = None
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        t = SEG * 16 + TRAMPOLINE
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + SEG.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        sp = 0xFFF0
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, bp)):
            uc.reg_write(reg, v)
        for k in REGS:
            uc.reg_write(_REG[k], regs.get(k, 0))
        uc.reg_write(X.UC_X86_REG_EFLAGS, 0x202)
        try:
            uc.emu_start(t, end, count=100000)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if self.halt is not None:
            return {'halt': self.halt}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SEG, end - SEG * 16):
            return {'error': 'did not return'}
        fl = uc.reg_read(X.UC_X86_REG_EFLAGS)
        out = {k: uc.reg_read(_REG[k]) for k in REGS}
        out.update({'cf': fl & 1, 'zf': fl >> 6 & 1, 'sf': fl >> 7 & 1, 'bp': uc.reg_read(X.UC_X86_REG_BP), 'sp': uc.reg_read(X.UC_X86_REG_SP) == sp})
        return out
