"""T571: the text field `232A:0C5C` with its helpers, the scroll marks `0167` and the byte stepper `0E60`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader); every callee runs as listed. For the blinking cursor
`09BF` alone, the harness plays the timer and the key's arrival at each pass of its loop and records each word written.
"""
import hashlib
import importlib.util
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t571_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SCREEN, DATA, CLOCK = 0x5000, 0x6000, 0x7000
ENTRY = {'0C5C': 0x0C5C, '09BF': 0x09BF, '0167': 0x0167, '0E60': 0x0E60}
NEAR = {'09BF'}
HOLE = 0xF000           # where a near return goes: nothing is written there, the run stops on reaching it (it lies past the code)
LOOP = 0x09DF           # the head of the cursor's loop
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm')):
        out.update(LISTING.listing_bytes(seg, sorted(p.name for p in LISTING.CODE.glob(pattern))))
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        at = 0x232A * 16 + LOOP
        uc.hook_add(unicorn.UC_HOOK_CODE, self._pass, begin=at, end=at)
        cursor = 0x232A * 16 + 0x09BF
        uc.hook_add(unicorn.UC_HOOK_CODE, self._frame, begin=cursor, end=cursor)
        uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self._write, begin=SCREEN * 16, end=SCREEN * 16 + 0xFFFF)
        self.uc = uc

    def _pass(self, uc, address, size, _):
        if self.ticks is None:
            return
        i = self.passes
        self.passes += 1
        if i < len(self.ticks):
            uc.mem_write(CLOCK * 16, self.ticks[i].to_bytes(4, 'little'))
        else:
            uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))

    def _frame(self, uc, address, size, _):
        """at each entry of the cursor routine: the screen as drawn and where the cursor goes"""
        sp = uc.reg_read(X.UC_X86_REG_SP)
        word = lambda k: int.from_bytes(uc.mem_read(SS_SEG * 16 + ((sp + k) & 0xFFFF), 2), 'little')
        self.frames.append([hashlib.sha256(bytes(uc.mem_read(SCREEN * 16, 0x10000))).hexdigest(), word(6), word(4)])

    def _write(self, uc, access, address, size, value, _):
        if self.ticks is not None:
            self.writes.append([address - SCREEN * 16, value & 0xFFFF])

    def run(self, routine, ds, screen, data, words, ticks=None):
        uc = self.uc
        self.ticks, self.passes, self.writes, self.frames = ticks, 0, [], []
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SCREEN * 16, screen)
        uc.mem_write(DATA * 16, data)
        uc.mem_write(CLOCK * 16, bytes(4))
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        near = routine in NEAR
        sp = SP0
        for w in (*words, *((HOLE,) if near else (SENTINEL, 0))):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, 0x232A), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        until = 0x232A * 16 + HOLE if near else SENTINEL * 16
        uc.emu_start(0x232A * 16 + ENTRY[routine], until, count=3_000_000)
        ip, cs = uc.reg_read(X.UC_X86_REG_IP), uc.reg_read(X.UC_X86_REG_CS)
        return {'returned': cs * 16 + ip == until, 'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP),
                'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'writes': self.writes, 'frames': self.frames, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'screen': bytes(uc.mem_read(SCREEN * 16, 0x10000)), 'data': bytes(uc.mem_read(DATA * 16, 0x10000))}
