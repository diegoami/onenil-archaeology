"""T287: the match clock chain `0AB9:7A02` (the tick of the 22 players), `72BB` (one player's action by kind) and `60CA` (the action of kind 0xB), run as machine code (as in T256 to T284:
rebuilt from the committed listings)

Every routine that is not one of the three is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with, answers from a script (the
value in AX) and may write bytes of the data segment (`effects`: a routine that waits for a flag another routine sets needs this). `72BB` and `60CA` end in `retf 4` (their callers push CS and
make a near call): the trampoline here does the same (`FAR_ENTRIES`).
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


T256 = _load('t287_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
ROWS15_SEG, BANK_SEG = 0x3B00, 0x3D00          # what `DS:D7BE` (the 15-byte rows) and `DS:D7D2` (the bank) point at
TABLE_SIZE = 0x400
BANK_SIZE = 0x10
TABLE = (0xA338, 0xA33A)
REGIONS = {0x0A80: 0x310, 0xCC00: 0x5E0, 0xD680: 0x80}      # the data segment's bytes the routines read or write (DS offset: size); `CC00` holds the 22 actors (0x19 bytes each from `CCEF`), `CF46` ..., `D09F` ...
# name: (segment, offset, far return, the arguments in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '1ECC': (0x0AB9, 0x1ECC, True, 'ww'), '7423': (0x0AB9, 0x7423, True, 'ww'), '21D7': (0x0AB9, 0x21D7, False, ''), '1CD6': (0x0AB9, 0x1CD6, False, ''),
    '1FB6': (0x0AB9, 0x1FB6, True, 'ww'), '207F': (0x0AB9, 0x207F, True, 'www'), '46D4': (0x0AB9, 0x46D4, False, ''), '4DFF': (0x0AB9, 0x4DFF, True, 'ww'),
    '1CA1': (0x0AB9, 0x1CA1, True, 'ww'), '79ED': (0x0AB9, 0x79ED, False, ''), '78B7': (0x0AB9, 0x78B7, False, ''), '0A16': (0x1998, 0x0A16, True, 'ww'),
    '448C': (0x0AB9, 0x448C, True, 'ww'), '4613': (0x0AB9, 0x4613, True, 'ww'), '561E': (0x0AB9, 0x561E, True, 'ww'), '56EE': (0x0AB9, 0x56EE, True, 'ww'),
    '5728': (0x0AB9, 0x5728, True, 'ww'), '4EAA': (0x0AB9, 0x4EAA, True, 'ww'), '5BC2': (0x0AB9, 0x5BC2, True, 'ww'), '5DA3': (0x0AB9, 0x5DA3, True, 'ww'),
    '5CA1': (0x0AB9, 0x5CA1, True, 'ww'), '5EB3': (0x0AB9, 0x5EB3, True, 'ww'), '70D5': (0x0AB9, 0x70D5, False, 'w'), '1DE2': (0x0AB9, 0x1DE2, False, 'w'),
    '6F6E': (0x0AB9, 0x6F6E, True, 'ww'), '6E28': (0x0AB9, 0x6E28, True, 'ww'), '5FAB': (0x0AB9, 0x5FAB, False, 'w'), '1E4E': (0x0AB9, 0x1E4E, True, 'ww'),
    '1E9F': (0x0AB9, 0x1E9F, True, 'ww'), '1F99': (0x0AB9, 0x1F99, True, 'ww'), '3977': (0x0AB9, 0x3977, True, 'ww'), '0D3F': (0x24BC, 0x0D3F, True, ''),
}
# the routines run for real, entered from the trampoline: name: (offset, the number of words pushed, far return)
ENTRIES = {'7A02': (0x7A02, 0, False), '72BB': (0x72BB, 2, True), '60CA': (0x60CA, 2, True)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (10, 12, 13)]))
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
        self.calls.append((name,) + tuple(w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)))
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                uc.mem_write(DS_SEG * 16 + off, bytes([byte]))

    def run(self, name, args=(), regions=None, rows15=b'', bank=b'', rets=None, effects=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `rows15` / `bank` the tables `DS:D7BE` / `D7D2` point at; `rets` {stub: [AX values]};
        `effects` {stub: [[(DS offset, byte), ...], ...]} the bytes a stub writes at its successive calls."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        self.effects = {k: [list(e) for e in v] for k, v in (effects or {}).items()}
        ds = DS_SEG * 16
        uc.mem_write(ds + TABLE[0], T256.data_bytes(*TABLE))
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BE, ROWS15_SEG), (0xD7D2, BANK_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count, far = ENTRIES[name]
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
        if far:
            rel = (offset - (TRAMPOLINE + 4)) & 0xFFFF
            uc.mem_write(t, b'\x0e\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 4
        else:
            rel = (offset - (TRAMPOLINE + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, SEG), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax0), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (SEG, end - SEG * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'rows15': bytes(uc.mem_read(ROWS15_SEG * 16, TABLE_SIZE))[:len(rows15)],
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()}}
