"""T509: five routines of segment `1B55` run as machine code (Unicorn), rebuilt from the committed listings.

Real: the runtime's string and set routines (`26C9`), the copy `24BC:01C2` and `1B55:0E7A`. Stubbed, their
arguments recorded: `1B55:3B99`, `3C82`, `232A:052F`, `232A:0C5C` (writes the
script's name into the string it is given) and `24BC:14EE` (writes the script's directory and name).
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t509_t256', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T256)
DS, SS, CS = T256.DS_SEG, 0x9000, 0x1B55
REGIONS = {'ds': (DS, 0x10000), 'club': (0x4000, 0x3000), 'game': (0x6000, 0x100), 'calendar': (0x6800, 0x8000),
           'screen': (0x7800, 0x1000), 'backup': (0x7A00, 0x1000)}
POINTERS = {0xD7C2: 'club', 0xD7D2: 'game', 0xD7CA: 'calendar', 0xDD5C: 'screen', 0xDD58: 'backup'}
ENTRIES = {'0000': (0x0000, True), '0AE5': (0x0AE5, False), '2A7C': (0x2A7C, True), '3F0F': (0x3F0F, False),
           '4019': (0x4019, True)}
# (segment, offset): (name, the bytes the stub pops, near or far)
STUBS = {(CS, 0x3B99): ('3B99', 0xA, 'far'), (CS, 0x3C82): ('3C82', 0, 'near'), (0x232A, 0x052F): ('052F', 8, 'far'), (0x232A, 0x0C5C): ('0C5C', 0xC, 'far'),
         (0x24BC, 0x14EE): ('14EE', 8, 'far')}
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
    for (seg, off), (name, pops, kind) in STUBS.items():
        op = {('far', True): b'\xca', ('far', False): b'\xcb', ('near', False): b'\xc3'}[(kind, bool(pops))]
        uc.mem_write(seg * 16 + off, op + (pops.to_bytes(2, 'little') if pops else b''))
        uc.hook_add(unicorn.UC_HOOK_CODE, _hook, user_data=name, begin=seg * 16 + off, end=seg * 16 + off)
    return uc


class Machine:
    def __init__(self):
        self.calls, self.script = [], {}

    def _words(self, uc, count, skip):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        return list(struct.unpack(f'<{count}H', bytes(uc.mem_read(SS * 16 + sp + skip, 2 * count))))

    def _string(self, uc, segment, offset):
        n = uc.mem_read(segment * 16 + offset, 1)[0]
        return bytes(uc.mem_read(segment * 16 + offset + 1, n))

    def _put(self, uc, segment, offset, text):
        uc.mem_write(segment * 16 + offset, bytes([len(text)]) + text)

    def _stub(self, uc, name):
        if name == '3B99':
            words = self._words(uc, 5, 4)
            self.calls.append((name, *[w & 0xFF for w in reversed(words)]))
        elif name == '3C82':
            self.calls.append((name,))
        elif name == '052F':
            off, seg, src_off, src_seg = self._words(uc, 4, 4)
            self.calls.append((name, src_seg, src_off, seg, off))
        elif name == '0C5C':
            a, b, c, limit, off, seg = self._words(uc, 6, 4)
            self.calls.append((name, self._string(uc, seg, off), seg, off, limit, c, b, a))
            self._put(uc, seg, off, self.script['typed'])
        else:
            off, seg, path_off, path_seg = self._words(uc, 4, 4)
            self.calls.append((name, self._string(uc, path_seg, path_off), seg, off))
            self._put(uc, seg, off, self.script['directory'])
            self._put(uc, DS, 0xD731, self.script['file'])

    def run(self, name, words, memory, script=()):
        """Run a routine with `words` as they are pushed, on the regions of `memory`; `script` answers the stubs."""
        if not _SHARED:
            _SHARED.extend([_build(), self])
        uc = _SHARED[0]
        _SHARED[1] = self
        self.calls, self.script = [], dict(script)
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
        uc.emu_start(CS * 16 + offset, CS * 16 + 0xFFFF, count=4000000)
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (CS, 0xFFFF):
            raise ValueError(f'{name} did not return')
        out = {'ax': uc.reg_read(X.UC_X86_REG_AX), 'sp': uc.reg_read(X.UC_X86_REG_SP) - top,
               'ds_register': uc.reg_read(X.UC_X86_REG_DS), 'calls': list(self.calls)}
        out['memory'] = {region: bytes(uc.mem_read(segment * 16, size))
                         for region, (segment, size) in REGIONS.items()}
        return out
