"""T537: ten routines of segment `1B55` run as machine code (Unicorn), rebuilt from the committed listings.

Real: each other where one calls another (`1E90`, `1D7E`, `2700`, `311E`, `321F`, `35F5`), the runtime's string,
character and 32-bit routines (`26C9`), and the library's signed minimum, maximum and bit test (`24BC`). Stubbed,
their arguments (and the strings they are given) recorded: the screen routines of `232A`, and `1B55:0EE3`, `0F3B`,
`101E`, `357B`, `364E`, `50EB`, `10AF`, `265B`, `485D`, `4F89`, `4E0C`, whose answers the script gives.
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t537_t256', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T256)
DS, SS, CS = T256.DS_SEG, 0x9000, 0x1B55
REGIONS = {'ds': (DS, 0x10000), 'club': (0x4000, 0x3000), 'p8': (0x5000, 0x1000), 'p15': (0x5800, 0x1000),
           'game': (0x6000, 0x100), 'staff': (0x6100, 0x1000), 'names': (0x6200, 0x3000), 'd0': (0x6500, 0x400),
           'd4': (0x6580, 0x400), 'managers': (0x6600, 0x400), 'd7b6': (0x6680, 0x200), 'screen': (0x7800, 0x100)}
POINTERS = {0xD7C2: 'club', 0xD7BA: 'p8', 0xD7BE: 'p15', 0xD7D2: 'game', 0xDCC8: 'staff', 0xDCCC: 'names',
            0xDCD0: 'd0', 0xDCD4: 'd4', 0xDCC4: 'managers', 0xD7B6: 'd7b6', 0xDD5C: 'screen'}
ENTRIES = {'1D7E': 0x1D7E, '1E90': 0x1E90, '1F46': 0x1F46, '2700': 0x2700, '2EFA': 0x2EFA, '311E': 0x311E,
           '321F': 0x321F, '3323': 0x3323, '35F5': 0x35F5, '38CA': 0x38CA}
# (segment, offset): (name, the bytes the stub pops)
STUBS = {(0x232A, 0x052F): ('052F', 8), (0x232A, 0x0283): ('0283', 0xC), (0x232A, 0x041B): ('041B', 0xE),
         (0x232A, 0x0203): ('0203', 6), (0x232A, 0x07C9): ('07C9', 4), (CS, 0x0EE3): ('0EE3', 6),
         (CS, 0x0F3B): ('0F3B', 6), (CS, 0x101E): ('101E', 8), (CS, 0x357B): ('357B', 2), (CS, 0x364E): ('364E', 2),
         (CS, 0x50EB): ('50EB', 6), (CS, 0x10AF): ('10AF', 2), (CS, 0x265B): ('265B', 2), (CS, 0x485D): ('485D', 2),
         (CS, 0x4F89): ('4F89', 2), (CS, 0x4E0C): ('4E0C', 2)}
_CODE, _SHARED = {}, []


def code():
    if not _CODE:
        _CODE.update(T256.listing_bytes(CS, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _CODE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_{i:02d}.asm' for i in range(1, 5)]))
        _CODE.update(T256.listing_bytes(0x26C9, [f'seg_26C9_{i:02d}.asm' for i in range(1, 4)]))
    return _CODE


def _hook(uc, address, size, name):
    _SHARED[1]._stub(uc, name)


def _build():
    uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
    uc.mem_map(0, 0x100000)
    for address, byte in code().items():
        uc.mem_write(address, bytes([byte]))
    for (seg, off), (name, pops) in STUBS.items():
        uc.mem_write(seg * 16 + off, b'\xca' + pops.to_bytes(2, 'little'))
        uc.hook_add(unicorn.UC_HOOK_CODE, _hook, user_data=name, begin=seg * 16 + off, end=seg * 16 + off)
    return uc


class Machine:
    def __init__(self):
        self.calls, self.script = [], {}

    def _words(self, uc, count):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        return list(struct.unpack(f'<{count}H', bytes(uc.mem_read(SS * 16 + sp + 4, 2 * count))))

    def _string(self, uc, segment, offset):
        n = uc.mem_read(segment * 16 + offset, 1)[0]
        return bytes(uc.mem_read(segment * 16 + offset + 1, n))

    def _put(self, uc, segment, offset, text):
        uc.mem_write(segment * 16 + offset, bytes([len(text)]) + text)

    def _long(self, uc, value):
        uc.reg_write(X.UC_X86_REG_AX, value & 0xFFFF)
        uc.reg_write(X.UC_X86_REG_DX, (value >> 16) & 0xFFFF)

    def _stub(self, uc, name):
        if name == '052F':
            off, seg, src_off, src_seg = self._words(uc, 4)
            self.calls.append((name, src_seg, src_off, seg, off))
        elif name == '0283':
            off, seg, column, row, text_off, text_seg = self._words(uc, 6)
            self.calls.append((name, self._string(uc, text_seg, text_off), row & 0xFF, column & 0xFF))
        elif name == '041B':
            off, seg, last, six, text_off, text_seg, first = self._words(uc, 7)
            self.calls.append((name, first & 0xFF, self._string(uc, text_seg, text_off), six, last & 0xFF))
        elif name == '0203':
            value, column, row = self._words(uc, 3)
            self.calls.append((name, row, column, value))
        elif name == '07C9':
            low, high, off, seg = self._words(uc, 4)
            value = low | high << 16
            self.calls.append((name, value))
            self._put(uc, seg, off, b'N%d' % value)
        elif name in ('0EE3', '0F3B'):
            column, row, club = self._words(uc, 3)
            self.calls.append((name, club, row, column))
        elif name == '101E':
            column, row, low, high = self._words(uc, 4)
            self.calls.append((name, low | high << 16, row, column))
        elif name in ('357B', '364E'):
            club = self._words(uc, 1)[0]
            self.calls.append((name, club))
            self._long(uc, self.script[name])
        elif name == '265B':
            club = self._words(uc, 1)[0]
            self.calls.append((name, club))
            uc.reg_write(X.UC_X86_REG_AX, self.script[name] & 0xFFFF)
        elif name == '50EB':
            flag, one, club = self._words(uc, 3)
            self.calls.append((name, club, one, flag))
        elif name == '10AF':
            club, off, seg = self._words(uc, 3)
            self.calls.append((name, club))
            self._put(uc, seg, off, self.script[name])
        else:
            player = self._words(uc, 1)[0]
            self.calls.append((name, player))
            if name == '485D':
                self._long(uc, self.script[name].get(player, player * 7))
            else:
                uc.reg_write(X.UC_X86_REG_AX, self.script[name].get(player, 0))

    def run(self, name, words, memory, script=()):
        """Run a routine (all are far) with `words` as they are pushed; `script` answers the stubs."""
        if not _SHARED:
            _SHARED.extend([_build(), self])
        uc = _SHARED[0]
        _SHARED[1] = self
        self.calls, self.script = [], dict(script)
        for region, (segment, size) in REGIONS.items():
            uc.mem_write(segment * 16, bytes(memory[region]))
        uc.mem_write(SS * 16, bytes(0x10000))
        offset = ENTRIES[name]
        sp = 0xE000
        for word in words:
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word & 0xFFFF))
        top = sp + 2 * len(words)
        for word in (CS, 0xFFFF):
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word))
        for reg, v in ((X.UC_X86_REG_SS, SS), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_ES, DS),
                       (X.UC_X86_REG_CS, CS), (X.UC_X86_REG_BP, 0xD000), (X.UC_X86_REG_AX, 0xBEEF),
                       (X.UC_X86_REG_DX, 0xBEEF), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        uc.emu_start(CS * 16 + offset, CS * 16 + 0xFFFF, count=2000000)
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (CS, 0xFFFF):
            raise ValueError(f'{name} did not return')
        out = {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX),
               'sp': uc.reg_read(X.UC_X86_REG_SP) - top, 'ds_register': uc.reg_read(X.UC_X86_REG_DS),
               'calls': list(self.calls)}
        out['memory'] = {region: bytes(uc.mem_read(segment * 16, size))
                         for region, (segment, size) in REGIONS.items()}
        return out
