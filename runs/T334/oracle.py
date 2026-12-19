"""T334: the match's goal scheduler `0AB9:DD02` (the minutes of the goals the score still needs, the scorer chosen by draws, the goal routine `5083`, the tail), run as machine code (as in T256 to T330:
rebuilt from the committed listings)

Every routine that is not `DD02` is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the arguments it was called with (the words it pops, in the order pushed) and
answers from a script (the value in AX; a draw `232A:076D(n)` answers a value the script gives) and may write bytes of the routine's own frame (`('bp', offset, byte)`). The tables the routine reaches through
far pointers in the data segment (`DS:D7BE` the 15-byte rows, `D7C2` the 62-byte club rows, `D7D2` the bank, `D7CE` a table whose address is only passed on) are the harness's own, above the data segment's
end (linear 0x38640). The routine's stack frame is zero when it is entered (the harness clears the stack), as the memory fill `24BC:0222` of its 22 bytes needs.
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


T256 = _load('t334_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEG = 0x0AB9
TRAMPOLINE = 0xFE00
ROWS15_SEG, CLUBS_SEG, BANK_SEG, PASS_SEG = 0x3C00, 0x3E00, 0x3D00, 0x3F80      # what `DS:D7BE`, `D7C2`, `D7D2` and `D7CE` point at
TABLE_SIZE = 0x2000
BANK_SIZE = 0x10
REGIONS = {0x0CD0: 0x110, 0xCC00: 0x5E0, 0xD6D0: 0x40, 0xDD50: 0x20}      # the data segment's bytes the routine reads or writes (DS offset: size)
# name: (segment, offset, far return, the words popped in the order pushed: 'w' a word, 'b' a byte pushed from AL (the stub logs its low byte))
STUBS = {
    '0A12': (0x26C9, 0x0A12, True, 'wwwww'), '0222': (0x24BC, 0x0222, True, 'wwww'), '50EB': (0x1B55, 0x50EB, True, 'www'), 'D983': (0x0AB9, 0xD983, False, 'w'), '076D': (0x232A, 0x076D, True, 'w'),
    '4F89': (0x1B55, 0x4F89, True, 'w'), '5C6E': (0x1B55, 0x5C6E, True, 'www'), '5083': (0x0AB9, 0x5083, False, 'www'), '01C5': (0x232A, 0x01C5, True, 'www'), '00D6': (0x0AB9, 0x00D6, False, 'ww'),
    '02DF': (0x1998, 0x02DF, True, 'ww'), '1CA1': (0x0AB9, 0x1CA1, True, 'ww'), '093F': (0x1998, 0x093F, True, 'ww'), 'DBC6': (0x0AB9, 0xDBC6, False, 'w'), '6B2F': (0x0AB9, 0x6B2F, False, ''),
    '045C': (0x1998, 0x045C, True, 'ww'), '52B6': (0x0AB9, 0x52B6, False, ''), '78B7': (0x0AB9, 0x78B7, False, ''),
}
ENTRIES = {'DD02': (0xDD02, 0)}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(SEG, [f'seg_0AB9_{n:02d}.asm' for n in (21,)]))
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
        script = self.rets.get(name)
        uc.reg_write(X.UC_X86_REG_AX, script.pop(0) if script else 0)
        queue = self.effects.get(name)
        if queue:
            bp = uc.reg_read(X.UC_X86_REG_BP)
            for kind, off, byte in queue.pop(0):
                if kind == 'bp':
                    uc.mem_write(SS_SEG * 16 + ((bp + off) & 0xFFFF), bytes([byte]))
                else:
                    uc.mem_write(DS_SEG * 16 + off, bytes([byte]))

    def run(self, name, args=(), regions=None, rows15=b'', clubs=b'', bank=b'', rets=None, effects=None, ax0=0xBEEF, max_steps=800000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `rows15` / `clubs` / `bank` the tables `DS:D7BE` / `D7C2` / `D7D2` point at; `rets` {stub: [AX values]};
        `effects` {stub: [[('bp', frame offset, byte) | ('ds', DS offset, byte), ...], ...]} the bytes of the routine's frame or of the data segment a stub writes at its successive calls."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        self.effects = {k: [list(e) for e in v] for k, v in (effects or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for off, seg in ((0xD7BE, ROWS15_SEG), (0xD7C2, CLUBS_SEG), (0xD7D2, BANK_SEG), (0xD7CE, PASS_SEG)):
            uc.mem_write(ds + off, (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        uc.mem_write(ROWS15_SEG * 16, bytes(rows15).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(CLUBS_SEG * 16, bytes(clubs).ljust(TABLE_SIZE, b'\0'))
        uc.mem_write(BANK_SEG * 16, bytes(bank).ljust(BANK_SIZE, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        offset, count = ENTRIES[name]
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = SEG * 16 + TRAMPOLINE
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
