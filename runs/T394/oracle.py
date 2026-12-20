"""T394: the last uncited routines of the week graph, `0AB9:ADD0` (the screen above the offer, two player names and a flag, redrawn), `1B55:0258` (a line of the save and load screen) and `1B55:02A9` (the
loop that draws such lines until a count or a key), run as machine code (as in T256 to T402: rebuilt from the committed listings)

Every routine that is not one of the three is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed), answers from a script
(the value in AX) and may write bytes of the data segment (`effects`); the call `26B8:0000` also logs the 13 bytes at the stack address it is given (the string `02A9` built). The memory the routines reach
through far pointers (the Pascal string `02A9` copies, the 8-byte rows `DS:D7BA`) is the harness's own, above the data segment's end (linear 0x38640); the parent's frame `02A9` and `0258` work in is
in the stack segment.
"""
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


T256 = _load('t394_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
TABLE_SIZE = 0x2000
REGIONS = {0xDD58: 0x10, 0xF920: 0x8}      # the data segment's bytes the routines read (DS offset: size)
WORDS_SEG, ROWS_SEG = 0x3C00, 0x3E00      # the harness's Pascal string (`02A9`'s far pointer) and the 8-byte rows `DS:D7BA` points at
FRAME = 0x42, 0x44      # the parent's frame `02A9` and `0258` work in: the bytes from the pointer - 0x42 up to the pointer + 2
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '01C2': (0x24BC, 0x01C2, True, 'wwwww'), '052F': (0x232A, 0x052F, True, 'wwww'), '724A': (0x1B55, 0x724A, True, 'ww'), '44DC': (0x1B55, 0x44DC, True, 'w'), '030C': (0x232A, 0x030C, True, 'wwwwwww'),
    '041B': (0x232A, 0x041B, True, 'wwwwwww'), '19A6': (0x24BC, 0x19A6, True, 'w'), '0C58': (0x24BC, 0x0C58, True, ''), '099B': (0x232A, 0x099B, True, ''),
    '0BFE': (0x26C9, 0x0BFE, True, 'wwww'), '0B91': (0x26C9, 0x0B91, True, 'wwww'), '0B6D': (0x26C9, 0x0B6D, True, 'wwwww'), '26B8:0000': (0x26B8, 0x0000, True, 'wwwww'), '26B8:003E': (0x26B8, 0x003E, True, 'ww'),
}
ENTRIES = {'ADD0': (0x0AB9, 0xADD0, 2, False), '0258': (0x1B55, 0x0258, 1, False), '02A9': (0x1B55, 0x02A9, 3, False)}      # name: (segment, offset, the number of words pushed, far return)
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, ['seg_0AB9_17.asm']))
        _IMAGE.update(T256.listing_bytes(0x1B55, ['seg_1B55_01.asm']))
    return _IMAGE


def linear(seg, off):
    return seg * 16 + off


class Scene:
    def __init__(self):
        self.runs = []
        for a in sorted(image()):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(image()[a])
            else:
                self.runs.append((a, bytearray([image()[a]])))
        self.uc = None
        self.at = {linear(s, o): name for name, (s, o, f, k) in STUBS.items()}

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        for name, (s, o, far, kinds) in STUBS.items():
            n = 2 * len(kinds)
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        return uc

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds = STUBS[name]
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2 * i, 2), 'little') for i in range(len(kinds))][::-1]      # in the order pushed
        self.calls.append((name,) + tuple(0 if k == 'x' else w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        if name == '26B8:0000':                      # the string `02A9` built at the stack address in the call's second word
            self.calls[-1] += (bytes(uc.mem_read(SS_SEG * 16 + words[1], 13)).hex(),)
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                uc.mem_write(DS_SEG * 16 + off, bytes([byte]))

    def run(self, name, args=(), regions=None, frame=b'', words=b'', rows8=b'', rets=None, effects=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `frame` the parent's frame bytes (FRAME) around the pointer the nested routines are given, `words` / `rows8` the memory at
        WORDS_SEG / ROWS_SEG (the last is what `DS:D7BA` points at); `rets` {stub: [AX values]}; `effects` {stub: [[(DS offset, byte), ...], ...]} the bytes of the data segment a stub writes at its successive calls."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        self.effects = {k: [list(e) for e in v] for k, v in (effects or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        uc.mem_write(ds + 0xD7BA, (0).to_bytes(2, 'little') + ROWS_SEG.to_bytes(2, 'little'))
        for seg, raw in ((WORDS_SEG, words), (ROWS_SEG, rows8)):
            uc.mem_write(seg * 16, bytes(raw).ljust(TABLE_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, count, far = ENTRIES[name]
        if name != 'ADD0':
            uc.mem_write(stack_lo + args[-1] - FRAME[0], bytes(frame).ljust(FRAME[1], b'\0'))      # the parent's frame pointer is the last word pushed
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = seg * 16 + TRAMPOLINE
        if far:                                    # a far call to the routine, which ends in `retf n`
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax0), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'frame': bytes(uc.mem_read(stack_lo + args[-1] - FRAME[0], FRAME[1])) if name != 'ADD0' else b'',
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
