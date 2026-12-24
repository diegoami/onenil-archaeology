"""T695 (F690): T649's machine (`runs/T649/oracle.py`), loaded as a module of its own, for the eleven callers of the status colour `1B55:724A`.

Added: the initials' far pointer `[DS:D7AA]`; the screen of a routine that reads no key (its back buffer `[DS:DD5C]` as it returns, or as it starts the timed delay
`24BC:19A6`, where the run ends); and `answers`, `724A` itself run for every fitness byte, status byte and position. The code is rebuilt from the committed listings;
nothing is stubbed."""
import functools
import importlib.util
import struct
import sys
from pathlib import Path

from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t695_t649_oracle', ROOT / 'runs/T649/oracle.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

BASE = T649.BASE
BASE.image = functools.lru_cache(None)(BASE.image)          # the listings are read once, not for every machine
BASE.REGIONS.update({'initials': (0xD7AA, 0x8C00)})
REGIONS, DS_SEG, SS_SEG, SIZE, LISTING, walk_block, split = T649.REGIONS, T649.DS_SEG, T649.SS_SEG, T649.SIZE, T649.LISTING, T649.walk_block, T649.split
COLOUR = '1B55:724A'
DELAY = 0x24BC * 16 + 0x19A6
# the fourteen call sites of `724A`: site -> (the caller, the address patched, the bytes there). A site is "tinted" by putting 5Bh, a colour no screen has, in place of
# the call's answer (`pop cx` twice for the two words pushed, then the value): the cells that then change are the ones that answer colours, those printed after it
# in the colour the printers kept (`DS:DD64`) included
TINT = 0x5B
_FAR = bytes.fromhex('9a4a72551b')
_FAR_TINT = bytes([0x59, 0x59, 0xB8, TINT, 0x00])
SITES = {f'{segment:04X}:{offset:04X}': (caller, segment * 16 + offset, _FAR, _FAR_TINT) for segment, caller, offset in (
    (0x06E8, '06E8:2FB1', 0x2FFF), (0x06E8, '06E8:346F', 0x34FA), (0x06E8, '06E8:35FB', 0x369C), (0x06E8, '06E8:36EA', 0x37F6), (0x06E8, '06E8:3B6B', 0x3C01),
    (0x0AB9, '0AB9:8B0B', 0x8C9F), (0x0AB9, '0AB9:8D6F', 0x8DC0), (0x0AB9, '0AB9:8D6F', 0x932D), (0x0AB9, '0AB9:8D6F', 0x9360), (0x0AB9, '0AB9:ADD0', 0xAE11),
    (0x0AB9, '0AB9:ADD0', 0xAE49), (0x0AB9, '0AB9:C4CD', 0xC5BE), (0x1998, '1998:045C', 0x0531))}
# the one near call, `push cs` and `call 724A` (201D-2020)
SITES['1B55:201E'] = ('1B55:1FF1', 0x1B55 * 16 + 0x201D, bytes.fromhex('0ee82952'), bytes([0x59, 0x59, 0xB0, TINT]))


def tint(site):
    """The patch of one site; the bytes it replaces must be the listing's call."""
    _, address, was, patch = SITES[site]
    code = BASE.image()
    assert bytes(code[address + k] for k in range(len(was))) == was, site
    return [(address, patch)]


class Machine(T649.Machine):
    def __init__(self):
        super().__init__()
        import unicorn
        self.uc.hook_add(unicorn.UC_HOOK_CODE, lambda uc, *_: uc.emu_stop(), None, DELAY, DELAY)

    def run(self, *args, **kwargs):
        result = super().run(*args, **kwargs)
        if not result['shots']:
            base = REGIONS['back'][1] * 16
            result['shots'].append({'screen': bytes(self.uc.mem_read(base, 4000)), 'origin': [self.origin.get(base + k) for k in range(4000)],
                                    'key': None, 'cursor': {}})
        return result


def position_colours():
    """The bytes `DS:8708 + position` of the listing's data segment, positions 0 ... 13."""
    return bytes(LISTING.data_bytes(0, 0x10000)[0x8708:0x8708 + 14])


def answers(cases):
    """`724A(1, b)` for each (fitness, status byte, b) of `cases`: AL."""
    m = Machine()
    uc = m.uc
    ds = bytearray(LISTING.data_bytes(0, 0x10000))
    ds[0xD7BA:0xD7BE] = struct.pack('<HH', 0, REGIONS['p8'][1])
    ds[0xD7BE:0xD7C2] = struct.pack('<HH', 0, REGIONS['p15'][1])
    for address, data in m.runs:
        uc.mem_write(address, bytes(data))
    uc.mem_write(DS_SEG * 16, bytes(ds))
    record, out = REGIONS['p15'][1] * 16 + 15, []
    stop = BASE.SENTINEL * 16
    for fitness, status, b in cases:
        uc.mem_write(record + 8, bytes([fitness]))
        uc.mem_write(record + 0x0B, bytes([status]))
        uc.mem_write(SS_SEG * 16 + 0xFEF8, struct.pack('<HHHH', 0, BASE.SENTINEL, b, 1))      # return address, b, the player
        for reg, value in ((X.UC_X86_REG_CS, 0x1B55), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, 0xFEF8),
                           (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        uc.emu_start(0x1B55 * 16 + 0x724A, stop, count=1000)
        assert uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) == stop
        out.append(uc.reg_read(X.UC_X86_REG_AX) & 0xFF)
    return out
