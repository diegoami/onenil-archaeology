"""T505: seven routines of segment `1B55` run as machine code (Unicorn), rebuilt from the committed listings.

Real: the near helpers `1B55:20B1` (with `210F`), `453D`, `455D`, `463B` and the runtime's copy `24BC:01C2`.
Stubbed: `1B55:6DE4` (it copies the squad it is given into its parent's frame, here with the words in reverse order,
so that what `6E40` copies back can be seen) and `6D04` (its arguments and the parent's two locals are recorded).
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t505_t256', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T256)
DS, SS, CS = T256.DS_SEG, 0x9000, 0x1B55
# the far pointers of the data segment and the segments they point at, with the sizes compared
REGIONS = {'ds': (DS, 0x10000), 'club': (0x4000, 0x3000), 'p8': (0x5000, 0x1000), 'p15': (0x6000, 0x1000),
           'game': (0x7000, 0x10000), 'streak': (0x8000, 0x2100), 'staff': (0x1000, 0x400), 'manager': (0x1100, 0x200)}
POINTERS = {0xD7C2: 'club', 0xD7BA: 'p8', 0xD7BE: 'p15', 0xD7D2: 'game', 0xDCC0: 'streak', 0xDCC8: 'staff',
            0xD7B6: 'manager'}
# name: (offset, far)
ENTRIES = {'210F': (0x210F, False), '455D': (0x455D, False), '463B': (0x463B, False), '4694': (0x4694, True),
           '4A37': (0x4A37, True), '6E40': (0x6E40, False), '6E74': (0x6E74, True)}
STUBS = {0x6DE4: ('6DE4', 6), 0x6D04: ('6D04', 6)}
_CODE = {}


def code():
    if not _CODE:
        _CODE.update(T256.listing_bytes(CS, [f'seg_1B55_{i:02d}.asm' for i in (4, 7, 11)]))
        _CODE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
    return _CODE


class Machine:
    def __init__(self):
        self.uc = None
        self.calls = []

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in code().items():
            uc.mem_write(address, bytes([byte]))
        self.at = {}
        for off, (name, pops) in STUBS.items():
            uc.mem_write(CS * 16 + off, b'\xc2' + pops.to_bytes(2, 'little'))       # ret n (near)
            self.at[CS * 16 + off] = name
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=CS * 16 + off, end=CS * 16 + off)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        sp = uc.reg_read(X.UC_X86_REG_SP)
        frame, off, seg = struct.unpack('<3H', bytes(uc.mem_read(SS * 16 + sp + 2, 6)))
        if name == '6DE4':
            words = struct.unpack('<20H', bytes(uc.mem_read(seg * 16 + off, 40)))
            uc.mem_write(SS * 16 + ((frame - 0x2E) & 0xFFFF), struct.pack('<20H', *reversed(words)))
            self.calls.append((name, seg, off))
        else:
            excluded = uc.mem_read(SS * 16 + ((frame - 5) & 0xFFFF), 1)[0]
            counter = struct.unpack('<H', bytes(uc.mem_read(SS * 16 + ((frame - 2) & 0xFFFF), 2)))[0]
            self.calls.append((name, seg, off, excluded, counter))

    def run(self, name, words, memory):
        """Run a routine with `words` as they are pushed, on the regions of `memory` (name: bytes)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls = []
        for region, (segment, size) in REGIONS.items():
            uc.mem_write(segment * 16, bytes(memory[region]))
        uc.mem_write(SS * 16, bytes(0x10000))
        offset, far = ENTRIES[name]
        sp = 0xE000
        for word in words:
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word & 0xFFFF))
        top = sp + 2 * len(words)
        for word in reversed([0xFFFF, CS] if far else [0xFFFF]):
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word))
        for reg, v in ((X.UC_X86_REG_SS, SS), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_ES, DS),
                       (X.UC_X86_REG_CS, CS), (X.UC_X86_REG_BP, 0xD000), (X.UC_X86_REG_AX, 0xBEEF),
                       (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        uc.emu_start(CS * 16 + offset, CS * 16 + 0xFFFF, count=2000000)
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (CS, 0xFFFF):
            raise ValueError(f'{name} did not return')
        out = {'ax': uc.reg_read(X.UC_X86_REG_AX), 'sp': uc.reg_read(X.UC_X86_REG_SP) - top,
               'ds_register': uc.reg_read(X.UC_X86_REG_DS), 'calls': list(self.calls)}
        out['memory'] = {region: bytes(uc.mem_read(segment * 16, size))
                         for region, (segment, size) in REGIONS.items()}
        return out
