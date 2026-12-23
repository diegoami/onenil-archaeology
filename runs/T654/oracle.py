"""T654 (F649): the staff message's routines run whole as machine code, the 80 x 25 cells taken at every key read.

The harness is T629's (`runs/T629/oracle.py`: the listings' bytes, their own printers and stored-screen decoder, the key given
through the program's queue), loaded as a private copy. Added: words put on the stack (a caller's frame), the screen and its
cells' origins carried over from an earlier call (what stays on screen around the message), and the staff tables at each key
read. Nothing is stubbed."""
import functools
import importlib.util
import sys
from pathlib import Path

from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t654_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

BASE.LISTING.data_bytes = functools.lru_cache(maxsize=None)(BASE.LISTING.data_bytes)      # every world starts from it (a private copy)
LISTING, REGIONS, SIZE, DS_SEG, SS_SEG, SENTINEL = BASE.LISTING, BASE.REGIONS, BASE.SIZE, BASE.DS_SEG, BASE.SS_SEG, BASE.SENTINEL
split, walk_block = BASE.split, BASE.walk_block
CALLER_FRAME = 0x8000           # the frame pointer of a caller, in the stack segment


class Machine(BASE.Machine):
    def __init__(self):
        super().__init__()
        self.uc.hook_add(BASE.unicorn.UC_HOOK_INTR, self.interrupt)

    def interrupt(self, uc, number, _):
        raise RuntimeError(f'interrupt {number:02X}, AX {uc.reg_read(X.UC_X86_REG_AX):04X}')

    def key_read(self, uc, address, size, _):
        tables = {name: bytes(uc.mem_read(REGIONS[name][1] * 16, SIZE)) for name in ('clubs', 'staff')}
        super().key_read(uc, address, size, _)
        self.shots[-1].update(tables)

    def call(self, routine, words, ds, regions, keys, near=False, frame=(), patches=(), max_steps=5_000_000):
        """call `routine` ('SSSS:OOOO') with `words` pushed in order and `frame` [(back, word)] under the caller's frame"""
        uc = self.uc
        for address, data in self.runs:
            uc.mem_write(address, bytes(data))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        uc.mem_write(DS_SEG * 16, ds)
        for address, data in patches:
            uc.mem_write(address, bytes(data))
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        for back, value in frame:
            uc.mem_write(SS_SEG * 16 + CALLER_FRAME - back, (value & 0xFFFF).to_bytes(2, 'little'))
        for name, (_, seg) in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        seg, off = (int(part, 16) for part in routine.split(':'))
        sp = BASE.SP0
        for word in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        if near:
            stop, back = seg * 16 + 0xFFF0, (0xFFF0).to_bytes(2, 'little')
        else:
            stop, back = SENTINEL * 16, bytes(2) + SENTINEL.to_bytes(2, 'little')
        sp -= len(back)
        uc.mem_write(SS_SEG * 16 + sp, back)
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234),
                           (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.keys, self.shots, self.origin, self.frames, self.block = list(keys), [], {}, {}, None
        uc.emu_start(seg * 16 + off, stop, count=max_steps)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        screen = REGIONS['screen'][1] * 16
        return {'returned': at == stop, 'shots': self.shots, 'used': len(keys) - len(self.keys),
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'regions': {name: bytes(uc.mem_read(seg * 16, SIZE)) for name, (_, seg) in REGIONS.items()},
                'screen': bytes(uc.mem_read(screen, 4000)), 'origin': [self.origin.get(screen + k) for k in range(4000)]}
