"""T575: ten runtime routines run as machine code: the keyboard interrupt, the error and yes/no messages, the number and string
routines.

The code is rebuilt from the bytes of the committed listings (T256's reader); every callee runs as listed. The keyboard's ports
are played by the harness and every access recorded.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t575_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
SCREEN, DATA = 0x5000, 0x6000
HOLE = 0xF000            # where a near return goes: nothing is written there, the run stops on reaching it
# name: (segment, offset, kind of return)
ENTRY = {'0784': (0x24BC, 0x0784, 'far'), '0802': (0x24BC, 0x0802, 'far'), '0AD8': (0x24BC, 0x0AD0, 'iret'), '0E82': (0x24BC, 0x0E82, 'far'),
         '101C': (0x24BC, 0x101C, 'near'), '0C9C': (0x26C9, 0x0C9C, 'far'), '0CFB': (0x26C9, 0x0CFB, 'far'), '1827': (0x26C9, 0x1827, 'near'),
         '1843': (0x26C9, 0x1843, 'near'), '190A': (0x26C9, 0x190A, 'far')}
PSTR = re.compile(r'^([0-9A-F]{4}) +pstr (.+)$')
SP0 = 0xFF00


def image():
    out = {}
    for seg, pattern in ((0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm')):
        names = sorted(p.name for p in LISTING.CODE.glob(pattern))
        out.update(LISTING.listing_bytes(seg, names))
        for name in names:                             # every `pstr` line again, as a Python literal: the shared reader skips the double-quoted ones
            for line in (LISTING.CODE / name).read_text().splitlines():
                m = PSTR.match(line)
                if m:
                    text = ast.literal_eval(m.group(2)).encode('latin-1')
                    for i, byte in enumerate(bytes([len(text)]) + text):
                        out[seg * 16 + int(m.group(1), 16) + i] = byte
    return out


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.hook_add(unicorn.UC_HOOK_INSN, self._in, None, 1, 0, X.UC_X86_INS_IN)
        uc.hook_add(unicorn.UC_HOOK_INSN, self._out, None, 1, 0, X.UC_X86_INS_OUT)
        self.uc = uc

    def _in(self, uc, port, size, _):
        value = self.ports[port]
        self.io.append(['in', port, value])
        return value

    def _out(self, uc, port, size, value, _):
        self.io.append(['out', port, value])

    def run(self, routine, ds, screen, data, words, regs=(), ports=None):
        uc = self.uc
        self.ports, self.io = ports or {}, []
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SCREEN * 16, screen)
        uc.mem_write(DATA * 16, data)
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        seg, off, kind = ENTRY[routine]
        ret = {'far': (SENTINEL, 0), 'near': (HOLE,), 'iret': (2, SENTINEL, 0)}[kind]
        sp = SP0
        for w in (*words, *ret):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, value in (('SS', SS_SEG), ('SP', sp), ('DS', DS_SEG), ('ES', DS_SEG), ('CS', seg), ('BP', 0x1234), ('EFLAGS', 2),
                           ('AX', 0), ('BX', 0), ('CX', 0), ('DX', 0), ('SI', 0), ('DI', 0), *regs):
            uc.reg_write(getattr(X, 'UC_X86_REG_' + reg), value)
        until = seg * 16 + HOLE if kind == 'near' else SENTINEL * 16
        uc.emu_start(seg * 16 + off, until, count=2_000_000)
        r = lambda name: uc.reg_read(getattr(X, 'UC_X86_REG_' + name))
        return {'returned': r('CS') * 16 + r('IP') == until, 'popped': r('SP') - sp, 'bp': r('BP'), 'ds_reg': r('DS'), 'ax': r('AX'),
                'cx': r('CX'), 'di': r('DI'), 'io': self.io, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'screen': bytes(uc.mem_read(SCREEN * 16, 0x10000)), 'data': bytes(uc.mem_read(DATA * 16, 0x10000))}
