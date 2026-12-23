"""T634: `01EF:29CE` run whole as machine code from the committed listings (Unicorn, no emulator of the machine, no original file).

The listing bytes and the data segment's initialised bytes are loaded by `runs/T256/oracle.py`; `1B55:26BD` runs as the listing has it. `01EF:291E` (the manager's leaving screen, F280) is a stand-in: a
`ret 2` at its entry, at which Python clears the byte `DS:DCB9 + i` as `291E` does (`29BF`) and notes the call. From that moment every byte read of `DS:DCB9 .. DS:E0A1` is noted, in order.
"""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


LISTING = _load('t634_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = LISTING.DS_SEG, LISTING.SS_SEG
SEGMENT, ENTRY, LEAVING = 0x01EF, 0x29CE, 0x291E
LOW, HIGH = 0xDCB9, 0xE0A1                        # the bytes a person id 0 .. 1000 reaches
SP0 = 0xFFF0
RETURN = 0x0900                                   # a place in segment 01EF for the `call` and the `hlt` after it
# every region lies above the data segment (linear 0x38640 .. 0x48640): {name: (segment, the far pointer's offset, the far pointer's address, size)}
REGIONS = {'game': (0x5000, 0x0114, 0xD7D2, 0x1000), 'teams': (0x5400, 0x0130, 0xD7C2, 0x4000), 'staff': (0x5C00, 0x0110, 0xDCC8, 0x1000)}


class Machine:
    def __init__(self):
        image = dict(LISTING.listing_bytes(SEGMENT, ['seg_01EF_04.asm']))
        image.update(LISTING.listing_bytes(0x1B55, ['seg_1B55_04.asm']))
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image.items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SEGMENT * 16 + LEAVING, b'\xc2\x02\x00')
        here = SEGMENT * 16 + RETURN
        assert not any(here + k in image for k in range(4))
        uc.mem_write(here, b'\xe8' + ((ENTRY - (RETURN + 3)) & 0xFFFF).to_bytes(2, 'little') + b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._leaving, begin=SEGMENT * 16 + LEAVING, end=SEGMENT * 16 + LEAVING)
        uc.hook_add(unicorn.UC_HOOK_MEM_READ, self._read, begin=DS_SEG * 16 + LOW, end=DS_SEG * 16 + HIGH)
        self.uc = uc
        self.left, self.reads = [], []

    def _leaving(self, uc, address, size, user):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        who = int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2, 2), 'little')
        self.left.append(who)
        uc.mem_write(DS_SEG * 16 + ((LOW + who) & 0xFFFF), b'\0')

    def _read(self, uc, access, address, size, value, user):
        if self.left:
            self.reads += [address - DS_SEG * 16 + k for k in range(size)]

    def run(self, ds, stack, sp, regions, limit):
        uc = self.uc
        self.left, self.reads = [], []
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, stack)
        for name, (segment, _, _, _) in REGIONS.items():
            uc.mem_write(segment * 16, regions[name])
        for register, value in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                                (X.UC_X86_REG_CS, SEGMENT), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(register, value)
        uc.emu_start(SEGMENT * 16 + RETURN, SEGMENT * 16 + RETURN + 3, count=limit)
        return {'returned': uc.reg_read(X.UC_X86_REG_IP) == RETURN + 3 and uc.reg_read(X.UC_X86_REG_SP) == sp + 2, 'left': list(self.left), 'reads': list(self.reads),
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                'regions': {name: bytes(uc.mem_read(segment * 16, size)) for name, (segment, _, _, size) in REGIONS.items()}}
