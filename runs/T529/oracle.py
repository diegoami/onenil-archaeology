"""T529: ten routines of segments `0AB9` and `1B55` run as machine code (Unicorn), from the committed listings.

Real: the runtime's string, move and 32-bit arithmetic routines (`26C9`), the library's bit test, signed minimum
and maximum, attribute writer (`24BC`) and copy (`01C2`), and `8A0F` under `8A62`. Stubbed, their arguments
recorded: the screen and number routines of `232A` (`039D`, `052F`, `07C9`, `076D`), the runtime's `Str`
(`26C9:190A`, which the stub writes as a right-aligned decimal), and the routines of `1B55` the two callers
`791E` and `7991` use (`421A`, `7826`, `795A`, `00C1`, `0DE2`).
"""
import importlib.util
import struct
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t529_t256', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T256)
DS, SS = T256.DS_SEG, 0x9000
# the far pointers of the data segment and the segments they name, with the sizes compared
REGIONS = {'ds': (DS, 0x10000), 'club': (0x4000, 0x3000), 'p8': (0x5000, 0x1000), 'p15': (0x5800, 0x1000),
           'game': (0x6000, 0x200), 'calendar': (0x6800, 0x8000), 'screen': (0x7800, 0x1000),
           'history': (0xA000, 0x8000), 'codes': (0xB000, 0x400), 'out': (0xB800, 0x200)}
POINTERS = {0xD7C2: 'club', 0xD7BA: 'p8', 0xD7BE: 'p15', 0xD7D2: 'game', 0xD7CA: 'calendar', 0xDD5C: 'screen',
            0xDCE2: 'history', 0xD7AA: 'codes'}
ENTRIES = {  # name: (segment, offset, far)
    '8A0F': (0x0AB9, 0x8A0F, False), '8A62': (0x0AB9, 0x8A62, False), 'E5EF': (0x0AB9, 0xE5EF, False),
    '2735': (0x1B55, 0x2735, False), '478C': (0x1B55, 0x478C, True), '5634': (0x1B55, 0x5634, True),
    '6308': (0x1B55, 0x6308, False), '6350': (0x1B55, 0x6350, True), '791E': (0x1B55, 0x791E, True),
    '7991': (0x1B55, 0x7991, True)}
# (segment, offset): (name, the bytes the stub pops, the kind of return)
STUBS = {(0x232A, 0x039D): ('039D', 0xC, 'far'), (0x232A, 0x052F): ('052F', 8, 'far'),
         (0x232A, 0x07C9): ('07C9', 4, 'far'), (0x232A, 0x076D): ('076D', 2, 'far'),
         (0x26C9, 0x190A): ('190A', 0xC, 'far'), (0x1B55, 0x421A): ('421A', 2, 'far'),
         (0x1B55, 0x7826): ('7826', 6, 'near'), (0x1B55, 0x795A): ('795A', 0, 'far'),
         (0x1B55, 0x00C1): ('00C1', 2, 'far'), (0x1B55, 0x0DE2): ('0DE2', 0, 'far')}
_CODE, _SHARED = {}, []


def code():
    if not _CODE:
        _CODE.update(T256.listing_bytes(0x0AB9, ['seg_0AB9_14.asm', 'seg_0AB9_21.asm']))
        _CODE.update(T256.listing_bytes(0x1B55, [f'seg_1B55_{i:02d}.asm' for i in range(1, 13)]))
        _CODE.update(T256.listing_bytes(0x24BC, [f'seg_24BC_{i:02d}.asm' for i in range(1, 6)
                                                 if (ROOT / f'static/1-0-exe/code/seg_24BC_{i:02d}.asm').exists()]))
        _CODE.update(T256.listing_bytes(0x26C9, ['seg_26C9_01.asm', 'seg_26C9_02.asm', 'seg_26C9_03.asm']))
    return _CODE


def _build():
    uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
    uc.mem_map(0, 0x100000)
    for address, byte in code().items():
        uc.mem_write(address, bytes([byte]))
    for (seg, off), (name, pops, kind) in STUBS.items():
        op = {('far', True): b'\xca', ('far', False): b'\xcb', ('near', True): b'\xc2'}[(kind, bool(pops))]
        uc.mem_write(seg * 16 + off, op + (pops.to_bytes(2, 'little') if pops else b''))
        uc.hook_add(unicorn.UC_HOOK_CODE, _hook, user_data=name, begin=seg * 16 + off, end=seg * 16 + off)
    return uc


def _hook(uc, address, size, name):
    _SHARED[1]._stub(uc, name)


class Machine:
    def __init__(self):
        self.calls = []
        self.script = {}

    def _words(self, uc, count, skip):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        return list(struct.unpack(f'<{count}H', bytes(uc.mem_read(SS * 16 + sp + skip, 2 * count))))

    def _string(self, uc, segment, offset):
        n = uc.mem_read(segment * 16 + offset, 1)[0]
        return bytes(uc.mem_read(segment * 16 + offset + 1, n))

    def _put(self, uc, segment, offset, text):
        uc.mem_write(segment * 16 + offset, bytes([len(text)]) + text)

    def _stub(self, uc, name):
        near = name == '7826'
        skip = 2 if near else 4
        if name == '039D':
            off, seg, col, row, text_off, text_seg = self._words(uc, 6, skip)
            self.calls.append((name, self._string(uc, text_seg, text_off), col, row, seg, off))
        elif name == '052F':
            off, seg, src_off, src_seg = self._words(uc, 4, skip)
            self.calls.append((name, src_seg, src_off, seg, off))
        elif name == '07C9':
            low, high, off, seg = self._words(uc, 4, skip)
            value = low | high << 16
            self.calls.append((name, value))
            self._put(uc, seg, off, b'L%d' % value)
        elif name == '076D':
            bound = self._words(uc, 1, skip)[0]
            self.calls.append((name, bound))
            uc.reg_write(X.UC_X86_REG_AX, self.script['draw'])
        elif name == '190A':
            limit, off, seg, width, low, high = self._words(uc, 6, skip)
            value = low | high << 16
            value -= (value & 0x80000000) << 1
            self.calls.append((name, value, width, limit))
            self._put(uc, seg, off, str(value).rjust(width).encode()[:limit])
        elif name == '421A':
            self.calls.append((name, self._words(uc, 1, skip)[0]))
        elif name == '7826':
            frame, second, first = self._words(uc, 3, skip)
            self.calls.append((name, first, second))
        elif name == '795A':
            off, seg = self._words(uc, 2, skip)
            self.calls.append((name,))
            self._put(uc, seg, off, self.script['name'])
        elif name == '00C1':
            number, off, seg = self._words(uc, 3, skip)
            self.calls.append((name, number))
            self._put(uc, seg, off, b'%d' % number)
        else:
            path = self._string(uc, DS, 0xD73E)
            self.calls.append((name, path, self._string(uc, DS, 0xD731), uc.mem_read(REGIONS['game'][0] * 16, 1)[0]))

    def run(self, name, words, memory, script=(), stack=()):
        """Run a routine with `words` as they are pushed, on the regions of `memory`; `script` answers the stubs."""
        if not _SHARED:
            _SHARED.extend([_build(), self])
        uc = _SHARED[0]
        _SHARED[1] = self
        self.calls, self.script = [], dict(script)
        for region, (segment, size) in REGIONS.items():
            uc.mem_write(segment * 16, bytes(memory[region]))
        uc.mem_write(SS * 16, bytes(0x10000))
        for offset, content in stack:
            uc.mem_write(SS * 16 + offset, content)
        seg, offset, far = ENTRIES[name]
        sp = 0xE000
        for word in words:
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word & 0xFFFF))
        top = sp + 2 * len(words)
        for word in reversed([0xFFFF, seg] if far else [0xFFFF]):
            sp -= 2
            uc.mem_write(SS * 16 + sp, struct.pack('<H', word))
        for reg, v in ((X.UC_X86_REG_SS, SS), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS), (X.UC_X86_REG_ES, DS),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0xD000), (X.UC_X86_REG_AX, 0xBEEF),
                       (X.UC_X86_REG_DX, 0xBEEF), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        uc.emu_start(seg * 16 + offset, seg * 16 + 0xFFFF, count=2000000)
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, 0xFFFF):
            raise ValueError(f'{name} did not return')
        out = {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX),
               'sp': uc.reg_read(X.UC_X86_REG_SP) - top, 'ds_register': uc.reg_read(X.UC_X86_REG_DS),
               'calls': list(self.calls)}
        out['memory'] = {region: bytes(uc.mem_read(segment * 16, size))
                         for region, (segment, size) in REGIONS.items()}
        out['frame'] = bytes(uc.mem_read(SS * 16 + 0xF000 - 16, 16))
        return out
