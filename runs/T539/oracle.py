"""T539: the squad browser's drawing routine and the stored-screen wrapper run by Unicorn (T256's method: the segments rebuilt from the committed listings, the data segment from its hex, 16-bit real mode).

Stubbed for `0AB9:AC87`: the list drawer `0AB9:9FD0`, the player panel `0AB9:95B3` and the bar `232A:0203`; the decoder `24BC:0000` and its wrapper `232A:052F` run as listed. A call is an event `(name, words)`, the words on the stack top first."""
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


T256 = _load('t539_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SEGS = (0x4000, 0x5000, 0x6000)                  # three 64 KiB test segments
SENT_SEG, HOLE = 0xF000, 0x3000
PARTS = {0x0AB9: ['seg_0AB9_17.asm'], 0x232A: ['seg_232A_01.asm'], 0x24BC: ['seg_24BC_01.asm']}
STUBS = {'list': (0x0AB9, 0x9FD0, b'\xca\x04\x00', 2), 'panel': (0x0AB9, 0x95B3, b'\xca\x02\x00', 1), 'bar': (0x232A, 0x0203, b'\xca\x06\x00', 3)}
_IMAGE, _DATA = {}, []


def image():
    if not _IMAGE:
        for seg, files in PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, files))
    return _IMAGE


def data():
    if not _DATA:
        _DATA.append(bytes(T256.data_bytes(0, 0x10000)))
    return _DATA[0]


class Runner:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a in sorted(image()):
            uc.mem_write(a, bytes([image()[a]]))
        self.stubs = {}
        for name, (seg, off, code, n) in STUBS.items():
            uc.mem_write(seg * 16 + off, code)
            self.stubs[seg * 16 + off] = (name, n)
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        hit = self.stubs.get(address)
        if hit is None:
            return
        name, n = hit
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + 4
        self.events.append((name, tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))))

    def run(self, seg, off, near, args, regs, mem):
        uc = self.uc
        self.events = []
        uc.mem_write(DS_SEG * 16, data())
        for s in SEGS:
            uc.mem_write(s * 16, bytes(0x10000))
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        for a, raw in mem.items():
            uc.mem_write(a, bytes(raw))
        sp = 0xF000
        ret = [HOLE] if near else [SENT_SEG, 0]
        if near:
            uc.mem_write(seg * 16 + HOLE, b"\xf4")
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        full = {X.UC_X86_REG_SS: SS_SEG, X.UC_X86_REG_SP: sp, X.UC_X86_REG_DS: DS_SEG, X.UC_X86_REG_ES: DS_SEG, X.UC_X86_REG_CS: seg, X.UC_X86_REG_BP: 0x1000,
                X.UC_X86_REG_AX: regs.get('ax', 0), X.UC_X86_REG_DX: regs.get('dx', 0), X.UC_X86_REG_BX: regs.get('bx', 0), X.UC_X86_REG_CX: regs.get('cx', 0)}
        for reg, v in full.items():
            uc.reg_write(reg, v)
        try:
            uc.emu_start(seg * 16 + off, seg * 16 + HOLE if near else SENT_SEG * 16, count=1000000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'dx': uc.reg_read(X.UC_X86_REG_DX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP),
               'ds_bytes': bytes(uc.mem_read(DS_SEG * 16, 0x10000))}
        out['seg_bytes'] = [bytes(uc.mem_read(s * 16, 0x10000)) for s in SEGS]
        return out


_CACHE = []


def call(**kw):
    if not _CACHE:
        _CACHE.append(Runner())
    return _CACHE[0].run(**kw)
