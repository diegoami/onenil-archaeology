"""T555: six routines of the menus and the transfer gates, run as machine code (`0AB9:95B3`, `966F`, `01EF:23B9`, `0D49`, `3EE3`, `4743`).

The code is rebuilt from the bytes of the committed listings (T256's reader). The callees run as listed except the screens and the
message boxes in `STUBS`, which are recorded with the words they pop and write nothing.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t555_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
CLUBS, P8, P15, SCREEN, HEAP = 0x5000, 0x6000, 0x7000, 0x8000, 0xA000
REGIONS = {'clubs': CLUBS, 'p8': P8, 'p15': P15, 'screen': SCREEN, 'heap': HEAP}
# the far pointers of the data segment: offset of the variable -> (region, offset in it)
POINTERS = {0xD7C2: ('clubs', 0), 0xD7BA: ('p8', 0), 0xD7BE: ('p15', 0), 0xDD5C: ('screen', 0), 0xDD58: ('screen', 0x2000),
            0xDCC8: ('heap', 0), 0xDCCC: ('heap', 0x1000), 0xDCD0: ('heap', 0x4000), 0xDCD4: ('heap', 0x4400), 0xD7D2: ('heap', 0x5000),
            0xD7A6: ('heap', 0x6000), 0xD7A2: ('heap', 0x8000)}
ENTRY = {'95B3': (0x0AB9, 0x95B3), '966F': (0x0AB9, 0x966F), '23B9': (0x01EF, 0x23B9), '0D49': (0x01EF, 0x0D49), '3EE3': (0x01EF, 0x3EE3), '4743': (0x01EF, 0x4743)}
NEAR = {'23B9', '0D49'}
# name: (segment, offset, far return, bytes popped)
STUBS = {
    '478C': (0x1B55, 0x478C, True, 2), '8D6F': (0x0AB9, 0x8D6F, False, 2), '3323': (0x1B55, 0x3323, True, 2), '10B9': (0x0AB9, 0x10B9, False, 0),
    '791E': (0x1B55, 0x791E, True, 2), '0B1F': (0x01EF, 0x0B1F, False, 2), '467A': (0x01EF, 0x467A, False, 2), '3DD9': (0x01EF, 0x3DD9, False, 4),
    '0702': (0x24BC, 0x0702, True, 4),
}
SP0 = 0xFF00
PSTR = re.compile(r'^([0-9A-F]{4}) +pstr (.+)$')


def image():
    out = {}
    for seg, pattern in ((0x0AB9, 'seg_0AB9_*.asm'), (0x01EF, 'seg_01EF_*.asm'), (0x06E8, 'seg_06E8_*.asm'), (0x1B55, 'seg_1B55_*.asm'),
                         (0x232A, 'seg_232A_*.asm'), (0x24BC, 'seg_24BC_*.asm'), (0x26C9, 'seg_26C9_*.asm')):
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
        uc.mem_write(SENTINEL * 16, b'\xf4')
        for name, (seg, off, far, pops) in STUBS.items():
            at = seg * 16 + off
            code = bytes([0xCA if far else 0xC2]) + pops.to_bytes(2, 'little') if pops else bytes([0xCB if far else 0xC3])
            uc.mem_write(at, code)
            uc.hook_add(unicorn.UC_HOOK_CODE, self._stub, begin=at, end=at, user_data=(name, far, pops))
        self.uc = uc

    def _stub(self, uc, address, size, data):
        name, far, pops = data
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + ((sp + 2 * i) & 0xFFFF), 2), 'little') for i in range(pops // 2)][::-1]    # in the order pushed
        if name == '0702':                                        # the message: the text, not its address
            linear = words[0] * 16 + words[1]
            n = uc.mem_read(linear, 1)[0]
            words = [bytes(uc.mem_read(linear + 1, n)).hex()]
        self.calls.append([name, *words])

    def run(self, routine, ds, regions, words):
        """`ds`: 64 KiB; `regions`: {name: 64 KiB}; `words`: the words pushed, first first."""
        uc = self.uc
        self.calls = []
        ds = bytearray(ds)
        for at, (region, offset) in POINTERS.items():
            ds[at:at + 4] = offset.to_bytes(2, 'little') + REGIONS[region].to_bytes(2, 'little')
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, seg in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        sp = SP0
        seg, off = ENTRY[routine]
        ret = (SENTINEL, 0) if routine not in NEAR else (0,)
        for w in (*words, *ret):
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        if routine in NEAR:                                        # a near call returns to an offset of its own segment: a `hlt` there
            hole = 0xFFF0
            uc.mem_write(seg * 16 + hole, b'\xf4')
            uc.mem_write(SS_SEG * 16 + sp, hole.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                           (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        until = seg * 16 + 0xFFF0 if routine in NEAR else SENTINEL * 16
        uc.emu_start(seg * 16 + off, until, count=3_000_000)
        ip, cs = uc.reg_read(X.UC_X86_REG_IP), uc.reg_read(X.UC_X86_REG_CS)
        return {'returned': cs * 16 + ip == until, 'popped': uc.reg_read(X.UC_X86_REG_SP) - sp, 'bp': uc.reg_read(X.UC_X86_REG_BP),
                'ds_reg': uc.reg_read(X.UC_X86_REG_DS), 'calls': self.calls, 'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'pointers': bytes(ds), **{name: bytes(uc.mem_read(seg_ * 16, 0x10000)) for name, seg_ in REGIONS.items()}}
