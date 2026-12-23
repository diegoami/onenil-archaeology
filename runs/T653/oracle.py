"""T653 (F648): the week's boxes and questions run whole as machine code, the 80 x 25 cells taken at every key read.

The harness is T629's (`runs/T629/oracle.py`: the listings' bytes, their own printers and stored-screen decoder, the key given
through the program's queue), loaded as a private copy and extended by the regions these routines also read, the third screen
buffer `DS:DD60`, and words put on the stack (a caller's frame). Nothing is stubbed.
"""
import functools
import importlib.util
import sys
from pathlib import Path

from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t653_t629_oracle', ROOT / 'runs/T629/oracle.py')
BASE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BASE)

BASE.REGIONS.update({'nat': (0xD7AA, 0x7100), 'records': (0xDCC0, 0x7500), 'saved': (0xDD60, 0x7900)})
BASE.LISTING.data_bytes = functools.lru_cache(maxsize=None)(BASE.LISTING.data_bytes)      # every world starts from it (a private copy)
LISTING, REGIONS, SIZE, DS_SEG, SS_SEG, SENTINEL = BASE.LISTING, BASE.REGIONS, BASE.SIZE, BASE.DS_SEG, BASE.SS_SEG, BASE.SENTINEL
split, walk_block, image = BASE.split, BASE.walk_block, BASE.image
CALLER_FRAME = 0x8000           # the frame pointer of a caller, in the stack segment


# `06E8:3B6B` after its `enter`: its frame holds the offered wage code at bp-2 and the demanded one at bp-3
YOUTH_FRAME = 0x06E8 * 16 + 0x3B6F
PAGE = 0x9A2A                   # the byte Insert toggles: which page the player's panel shows


class Machine(BASE.Machine):
    def __init__(self, tracking=True):
        """`tracking` False leaves the cells' origins unfollowed (no hook on the screen's writes), for the key comparisons:
        each capture then has the stored screens decoded so far instead."""
        uc = BASE.unicorn.Uc(BASE.unicorn.UC_ARCH_X86, BASE.unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        self.runs = []
        for address, byte in sorted(image().items()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == address:
                self.runs[-1][1].append(byte)
            else:
                self.runs.append((address, bytearray([byte])))
        self.uc, self.keys, self.shots, self.tracking = uc, [], [], tracking
        hook = BASE.unicorn.UC_HOOK_CODE
        uc.hook_add(hook, self.key_read, None, BASE.KEY_READ, BASE.KEY_READ)
        uc.hook_add(hook, self.load_block, None, BASE.LOAD_BLOCK, BASE.LOAD_BLOCK)
        uc.hook_add(hook, self.youth_frame, None, YOUTH_FRAME, YOUTH_FRAME)
        uc.hook_add(BASE.unicorn.UC_HOOK_INTR, self.interrupt)
        self.tracked = [(REGIONS[n][1] * 16, SIZE) for n in ('screen', 'back', 'saved')] + [BASE.SAVED_LINE]
        if tracking:
            for base, size in self.tracked:
                uc.hook_add(BASE.unicorn.UC_HOOK_MEM_WRITE, self.write, None, base, base + size - 1)

    def load_block(self, uc, address, size, _):
        super().load_block(uc, address, size, _)
        self.loaded.append(self.block)

    def youth_frame(self, uc, address, size, _):
        self.frames['youth'] = uc.reg_read(X.UC_X86_REG_BP)

    def cursor(self, uc):
        out = {'page': uc.mem_read(DS_SEG * 16 + PAGE, 1)[0]}
        if 'youth' in self.frames:
            at = SS_SEG * 16 + self.frames['youth']
            out['code'], out['demand'] = uc.mem_read(at - 2, 1)[0], uc.mem_read(at - 3, 1)[0]
        return out

    def key_read(self, uc, address, size, _):
        if self.tracking:
            super().key_read(uc, address, size, _)
        else:
            base = REGIONS['screen'][1] * 16
            self.shots.append({'cursor': self.cursor(uc), 'last_row': bytes(uc.mem_read(base + 24 * 160, 160))[::2], 'key': None})
            if self.keys:
                self.shots[-1]['key'] = self.keys.pop(0)
                uc.mem_write(DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little'))
                uc.mem_write(DS_SEG * 16 + 0xDE90, self.shots[-1]['key'].to_bytes(2, 'little'))
            else:
                uc.emu_stop()
        self.shots[-1]['loaded'], self.loaded = self.loaded, []

    def interrupt(self, uc, number, _):
        """`INT 17h` (the printer's state): not busy and selected; `INT 21h` 40h (the print is written to the printer's
        file): all the bytes are taken and counted. Both only behind the key F5's print question."""
        ax = uc.reg_read(X.UC_X86_REG_AX)
        if number == 0x17:
            uc.reg_write(X.UC_X86_REG_AX, 0x90 << 8)
        elif number == 0x21 and ax >> 8 == 0x40:
            size = uc.reg_read(X.UC_X86_REG_CX)
            self.printed += size
            uc.reg_write(X.UC_X86_REG_AX, size)
            uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) & ~1)
        elif number not in (0x10, 0x33):
            raise RuntimeError(f'interrupt {number:02X}, AX {ax:04X}')

    def call(self, routine, words, ds, regions, keys, near=False, frame=(), patches=(), max_steps=20_000_000):
        """call `routine` ('SSSS:OOOO') with `words` pushed in order, `frame` [(back, word)] put under the caller's frame;
        returns the captures, how it ended and the memory it left"""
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
        self.keys, self.shots, self.origin, self.frames, self.block, self.printed = list(keys), [], {}, {}, None, 0
        self.loaded = []
        uc.emu_start(seg * 16 + off, stop, count=max_steps)
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        screen = REGIONS['screen'][1] * 16
        return {'returned': at == stop, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF, 'shots': self.shots,
                'used': len(keys) - len(self.keys), 'printed': self.printed, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'regions': {name: bytes(uc.mem_read(seg * 16, SIZE)) for name, (_, seg) in REGIONS.items()},
                'final': (bytes(uc.mem_read(screen, 4000)), [self.origin.get(screen + k) for k in range(4000)])}
