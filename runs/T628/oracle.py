"""T628 (the harness of T256 and T568): the main menu `0006:1B52` and the season viewer `0006:14E2` run as machine code, rebuilt from the committed listings' bytes (static/1-0-exe/code, data/).

Two ways of running one pass:
- `calls`: the routines the two call are stubs (a return at the entry that records the words read off the stack and applies the scripted answer); `232A:052F` runs (the block's address is recorded), as do
  `26C9:1986` (the upper-caser), the left panel `0006:1197` and the small screen `0006:144B`;
- `draw`: nothing that prints is a stub: the printers, the block decoder, the panel `1B55:2EFA` behind `1B55:345A` and everything they call run as machine code, up to the first read of a key
  (`232A:0F8B`). For every byte written in the buffer behind `DS:DD5C` the harness keeps whether the block decoder `24BC:0000` wrote it last, and from which block.

The pass of `1B52` ends where its loop jumps back to `1B60` the second time; the viewer's when its routine returns. A `calls` run of a row's routine alone stops at its first call (or a named one)."""
import importlib.util
import sys
from pathlib import Path

import unicorn
from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T256 = _load('t628_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
DS_SIZE = 0x10000
START, FRAME = 0xFFF0, 0x8000
REGIONS = {'clubs': 0x4000, 'teams': 0x5000, 'names': 0x6000, 'fin': 0x7000, 'cal': 0x8000, 'game': 0xF000, 'screen': 0xA000, 'video': 0xB000, 'staff': 0xC000, 'lands': 0xD000,
           'country': 0xE000}
POINTERS = {'clubs': 0xD7C2, 'teams': 0xD7B2, 'names': 0xDCCC, 'fin': 0xDCC4, 'cal': 0xD7CA, 'game': 0xD7D2, 'screen': 0xDD5C, 'video': 0xDD58, 'staff': 0xDCC8, 'lands': 0xD7B6,
            'country': 0xDCD0}
PARTS = [(0x0006, 3), (0x01EF, 7), (0x06E8, 6), (0x0AB9, 21), (0x1B55, 12), (0x232A, 2), (0x24BC, 2), (0x26C9, 3)]
MENU, VIEWER, TOP = 0x1B52, 0x14E2, 0x1B60
DECODER = (0x24BC * 16, 0x24BC * 16 + 0x0057)          # `24BC:0000`, the block decoder: its first and last instruction
MAX_STEPS = 4000000
RETURN = 0x1E87
# name: (segment, offset, bytes popped, near, the parameters in the order pushed: 'w' a word, 'b' a word whose low byte is read, 's' a far pointer to a string, 'p' a far pointer, answer)
STUBS = {name: (seg, off, pops, near, params, extra) for name, seg, off, pops, near, params, extra in (
    ('041B', 0x232A, 0x041B, 14, False, 'bpbbp', None), ('039D', 0x232A, 0x039D, 12, False, 'pbbp', None), ('0283', 0x232A, 0x0283, 12, False, 'pbbp', None), ('030C', 0x232A, 0x030C, 14, False, 'wwwwwww', None),
    ('0203', 0x232A, 0x0203, 6, False, 'www', None), ('0507', 0x232A, 0x0507, 14, False, 'wwwwwww', None), ('07C9', 0x232A, 0x07C9, 4, False, 'ww', None), ('0F8B', 0x232A, 0x0F8B, 6, False, 'pw', 'menu'),
    ('0783', 0x232A, 0x0783, 2, False, 'b', None), ('0098', 0x232A, 0x0098, 6, False, 'bs', 'al'), ('1250', 0x232A, 0x1250, 4, False, 'p', 'al'), ('0085', 0x232A, 0x0085, 0, False, '', None),
    ('099B', 0x232A, 0x099B, 0, False, '', 'key'), ('0EC4', 0x232A, 0x0EC4, 6, False, 'pw', None), ('06E8', 0x06E8, 0x0000, 0, False, '', 'key'),
    ('0A12', 0x26C9, 0x0A12, 10, False, 'ppw', None), ('0BD2', 0x26C9, 0x0BD2, 4, False, 'ww', None), ('1054', 0x24BC, 0x1054, 0, False, '', None),
    ('0DE2', 0x1B55, 0x0DE2, 0, False, '', None), ('7A5D', 0x1B55, 0x7A5D, 4, False, 'p', None), ('795A', 0x1B55, 0x795A, 0, False, '', None), ('791E', 0x1B55, 0x791E, 2, False, 'w', None),
    ('00C1', 0x1B55, 0x00C1, 2, False, 'w', None), ('0E40', 0x1B55, 0x0E40, 0, False, '', None), ('0EE3', 0x1B55, 0x0EE3, 6, False, 'www', None), ('0F95', 0x1B55, 0x0F95, 4, False, 'ww', None),
    ('142B', 0x1B55, 0x142B, 4, False, 'ww', None), ('3108', 0x1B55, 0x3108, 0, False, '', None), ('345A', 0x1B55, 0x345A, 4, False, 'ww', None), ('38EF', 0x1B55, 0x38EF, 0, False, '', None),
    ('40DF', 0x1B55, 0x40DF, 4, False, 'ww', 'ax'), ('42D7', 0x1B55, 0x42D7, 2, False, 'w', None), ('4694', 0x1B55, 0x4694, 4, False, 'ww', None),
    ('966F', 0x0AB9, 0x966F, 2, False, 'w', None), ('CBF0', 0x0AB9, 0xCBF0, 2, False, 'w', None), ('AD43', 0x0AB9, 0xAD43, 6, False, 'pw', None),
    ('07A1', 0x0006, 0x07A1, 2, False, 'w', None), ('0F7B', 0x0006, 0x0F7B, 0, True, '', None), ('10BF', 0x0006, 0x10BF, 0, True, '', None), ('1A67', 0x0006, 0x1A67, 0, True, '', None),
    ('4D08', 0x01EF, 0x4D08, 0, False, '', None), ('0EA4', 0x01EF, 0x0EA4, 0, False, '', None), ('1569', 0x01EF, 0x1569, 0, False, '', None), ('3524', 0x01EF, 0x3524, 0, False, '', None),
    ('4743', 0x01EF, 0x4743, 2, False, 'w', None), ('3EE3', 0x01EF, 0x3EE3, 4, False, 'ww', None), ('48DB', 0x01EF, 0x48DB, 0, False, '', None), ('1D7A', 0x01EF, 0x1D7A, 0, False, '', None),
    ('0E7D', 0x01EF, 0x0E7D, 2, True, 'w', None), ('467A', 0x01EF, 0x467A, 2, True, 'w', None), ('3DD9', 0x01EF, 0x3DD9, 4, True, 'ww', None),
    ('1C5B', 0x01EF, 0x1C5B, 4, True, 'ww', None), ('19B7', 0x01EF, 0x19B7, 2, True, 'w', None))}
# the routines a row or a key calls, run alone: name: (segment, offset, far, the number of words pushed, the bytes popped)
GATES = {'0EA4': (0x01EF, 0x0EA4, True, 0, 0), '1569': (0x01EF, 0x1569, True, 0, 0), '38EF': (0x1B55, 0x38EF, True, 0, 0), '4743': (0x01EF, 0x4743, True, 1, 2), '3EE3': (0x01EF, 0x3EE3, True, 2, 4),
         '1D7A': (0x01EF, 0x1D7A, True, 0, 0), '0F98': (0x01EF, 0x0F98, True, 1, 2)}
STOPS = {'4743': '467A', '3EE3': '3DD9', '1D7A': '041B', '0F98': 'AD43'}       # the call a gate run stops at (the others stop at their first call)
DRAW_STUBS = ('0F8B', '1250', '0DE2', '7A5D', '1054')                        # the disk and the keyboard: all a `draw` run does not run
_IMAGE = {}
_DATA = []


def data_image():
    if not _DATA:
        _DATA.append(T256.data_bytes(0, DS_SIZE))
    return _DATA[0]


def image():
    if not _IMAGE:
        for seg, n in PARTS:
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def initial_data():
    return bytearray(data_image())


class Machine:
    """One emulator holding the listings; before each run the stubs that run needs replace the entries of those routines."""

    def __init__(self):
        self.image = dict(image())
        self.runs = []
        for a in sorted(self.image):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(self.image[a])
            else:
                self.runs.append((a, bytearray([self.image[a]])))
        self.uc = None
        self.fault = None
        self.at = {}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x110000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for seg, off, _, _, _, _ in STUBS.values():
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=seg * 16 + off, end=seg * 16 + off)
        for address, hook in ((0x232A * 16 + 0x052F, self._blocks), (0x0006 * 16 + TOP, self._top)):
            uc.hook_add(unicorn.UC_HOOK_CODE, hook, begin=address, end=address)
        base = REGIONS['screen'] * 16
        uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, self._write, begin=base, end=base + 0xFFFF)
        uc.hook_add(unicorn.UC_HOOK_INTR, self._intr)
        return uc

    def _intr(self, uc, intno, user):
        self.fault = f'the interrupt {intno}'
        uc.emu_stop()

    def _write(self, uc, access, address, size, value, user):
        pc = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        source = self.block if DECODER[0] <= pc <= DECODER[1] else 'printed'
        for k in range(size):
            self.written[address - REGIONS['screen'] * 16 + k] = source

    def _word(self, uc, linear):
        return int.from_bytes(uc.mem_read(linear, 2), 'little')

    def _pstr(self, uc, seg, off):
        n = uc.mem_read(seg * 16 + off, 1)[0]
        return bytes(uc.mem_read(seg * 16 + (off + i & 0xFFFF), 1)[0] for i in range(1, n + 1))

    def _blocks(self, uc, address, size, user):
        sp = uc.reg_read(X.UC_X86_REG_SP)
        self.block = self._word(uc, SS_SEG * 16 + sp + 8)       # the offset of the block given (above the return address and the buffer)
        self.calls.append(('052F', self.block))

    def _top(self, uc, address, size, user):
        self.tops += 1
        if self.tops == 2:
            self.stopped = True
            uc.emu_stop()

    def _hook(self, uc, address, size, user):
        if address not in self.at:
            return
        name, params, extra, near = self.at[address]
        sp = uc.reg_read(X.UC_X86_REG_SP)
        first = sp + (2 if near else 4)
        count = sum({'w': 1, 'b': 1, 's': 2, 'p': 2}[p] for p in params)
        words = [self._word(uc, SS_SEG * 16 + first + 2 * i) for i in range(count)]
        words.reverse()
        got, i = [], 0
        for p in params:
            if p == 'w':
                got.append(words[i])
            elif p == 'b':
                got.append(words[i] & 0xFF)
            elif p == 's':
                got.append(self._pstr(uc, words[i], words[i + 1]))
            else:                                       # a far pointer: the offset (None for one into the stack)
                got.append(None if words[i] == SS_SEG else words[i + 1])
            i += 2 if p in 'sp' else 1
        self.calls.append((name, *got))
        if self.first or name == self.stop:
            self.stopped = True
            uc.emu_stop()
            return
        if extra == 'menu':                             # the menu leaves the row in the byte given and the key in DS:DE88
            if self.draw:
                self.stopped = True
                uc.emu_stop()
                return
            row, key = self.script['menu'].pop(0)
            if row is not None:
                uc.mem_write(DS_SEG * 16 + got[0], bytes([row]))
            uc.mem_write(DS_SEG * 16 + 0xDE88, bytes([key]))
        elif extra == 'key':
            uc.mem_write(DS_SEG * 16 + 0xDE88, bytes([1]))
        elif extra:
            answers = self.script.get(name, [])
            answer = answers.pop(0) if answers else (got[0] if name == '0098' else 1)
            ax = uc.reg_read(X.UC_X86_REG_AX)
            uc.reg_write(X.UC_X86_REG_AX, answer & 0xFFFF if extra == 'ax' else (ax & 0xFF00) | answer & 0xFF)

    def run(self, entry, ds, regions, ss, stubs, draw=False, script=None, stop=None, first=False):
        """`entry` (segment, offset, far, the words pushed, the bytes popped); `ds`, `ss` 64 KiB images, `regions` {name: bytes}; `stubs` the names of STUBS that replace their routine;
        `draw`: the run ends at the first menu; `stop`/`first`: it ends at the named call, or at the first call of a stub."""
        if self.fault is not None:
            self.uc = None
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        seg, offset, far, pushed, pops = entry
        self.at = {}
        for name, (s, o, popped, near, params, extra) in STUBS.items():
            address = s * 16 + o
            uc.mem_write(address, bytes(self.image.get(address + k, 0) for k in range(3)))
            if name in stubs and (s, o) != (seg, offset):
                uc.mem_write(address, (b'\xc2' if near else b'\xca') + popped.to_bytes(2, 'little'))
                self.at[address] = (name, params, extra, near)
        uc.ctl_flush_tb()
        self.fault, self.calls, self.written, self.tops, self.stopped, self.block = None, [], {}, 0, False, None
        self.draw, self.stop, self.first = draw, stop, first
        self.script = {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(ds))
        for name, data in regions.items():
            uc.mem_write(REGIONS[name] * 16, bytes(data))
        uc.mem_write(SS_SEG * 16, bytes(ss))
        back = RETURN.to_bytes(2, 'little') + (0x0006).to_bytes(2, 'little') * far      # the return address the routine finds: nothing runs there (`0006:1E87` is data)
        words = b''.join(w.to_bytes(2, 'little') for w in reversed(pushed))
        sp = START - len(back) - len(words)
        uc.mem_write(SS_SEG * 16 + sp, back + words)
        end = 0x0006 * 16 + RETURN
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, 0xE5E5), (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, FRAME),
                       (X.UC_X86_REG_AX, 0xBE00), (X.UC_X86_REG_BX, 0xB0B1), (X.UC_X86_REG_CX, 0xBABE), (X.UC_X86_REG_DX, 0xDEAD), (X.UC_X86_REG_SI, 0x5151),
                       (X.UC_X86_REG_DI, 0xD1D1), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + offset, end, count=MAX_STEPS)
        except unicorn.UcError as e:
            if self.fault is None:
                self.fault = str(e)
        if self.fault is not None:
            return {'error': self.fault}
        returned = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP) == end
        if not returned and not self.stopped:
            return {'error': 'did not end'}
        return {'calls': list(self.calls), 'returned': returned, 'ds': bytes(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'game': bytes(uc.mem_read(REGIONS['game'] * 16, 0x10000)), 'screen': bytes(uc.mem_read(REGIONS['screen'] * 16, 0x10000)), 'written': dict(self.written)}
