"""T527: the routines that hold draw sites no finding had run as machine code, run by Unicorn (T256's method: rebuilt from the committed listings and the data segment's hex, 16-bit real mode).

Callees are stubbed (a `ret`/`retf n` over the first bytes, watched by a hook: each call is an event `(name, words)`, the words on the stack top first, its answer and effects from a script queue);
the runtime's own helpers (`26C9:0A2A`, `0A67`, `0E1F`, `24BC:0222`) and `01EF:25BC` run for real.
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


T256 = _load('t527_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
SENT_SEG, HOLE = 0xF000, 0x9000
REGIONS = {'clubs': (0xD7C2, 0x4000), 'staff': (0xDCC8, 0x5000), 'p8': (0xD7BA, 0x6000), 'p15': (0xD7BE, 0x7000), 'country': (0xD7B6, 0x8000)}
PARTS = {0x01EF: 6, 0x06E8: 5, 0x1B55: 12, 0x26C9: 3, 0x24BC: 4}
STUBS = {       # name: (segment, offset, the return instruction, argument words, how it is called)
    'rand': (0x232A, 0x076D, b'\xca\x02\x00', 1, 'far'),
    'f23b9': (0x01EF, 0x23B9, b'\xc2\x02\x00', 1, 'near'),
    'clamp': (0x24BC, 0x04C0, b'\xca\x08\x00', 4, 'far'),
    'home': (0x1B55, 0x1B8E, b'\xca\x02\x00', 1, 'far'),
    'weight': (0x1B55, 0x0000, b'\xca\x02\x00', 1, 'far'),
    'rank': (0x01EF, 0x22CE, b'\xc3', 0, 'near'),
    'reset': (0x1B55, 0x54A6, b'\xca\x02\x00', 1, 'farnear'),
    'penalty': (0x1B55, 0x5284, b'\xca\x02\x00', 1, 'farnear'),
    'tell': (0x06E8, 0x2FB1, b'\xc2\x0a\x00', 5, 'near'),
    'keep': (0x06E8, 0x30CB, b'\xc2\x0a\x00', 5, 'near'),
    'refill': (0x1B55, 0x6170, b'\xca\x06\x00', 3, 'farnear'),
    'f678a': (0x1B55, 0x678A, b'\xca\x02\x00', 1, 'farnear'),
    'f67bd': (0x1B55, 0x67BD, b'\xca\x06\x00', 3, 'farnear'),
    'value': (0x1B55, 0x485D, b'\xca\x02\x00', 1, 'farnear'),
    'mark': (0x1B55, 0x724A, b'\xca\x04\x00', 2, 'farnear'),
    'name': (0x1B55, 0x44DC, b'\xca\x02\x00', 1, 'farnear'),
    'copy': (0x232A, 0x052F, b'\xca\x08\x00', 4, 'far'),
    'message': (0x232A, 0x041B, b'\xca\x0e\x00', 7, 'far'),
    'offer': (0x06E8, 0x342F, b'\xca\x06\x00', 3, 'farnear'),
}
_IMAGE, _DATA = {}, []


def image():
    if not _IMAGE:
        for seg, n in PARTS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{i:02d}.asm' for i in range(1, n + 1)]))
    return _IMAGE


def data():
    if not _DATA:
        _DATA.append(bytes(T256.data_bytes(0, 0x10000)))
    return _DATA[0]


class Runner:
    def __init__(self, drop):
        runs = []
        for a in sorted(image()):
            if runs and runs[-1][0] + len(runs[-1][1]) == a:
                runs[-1][1].append(image()[a])
            else:
                runs.append((a, bytearray([image()[a]])))
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in runs:
            uc.mem_write(a, bytes(run))
        self.stubs = {}
        for name, (seg, off, code, n, kind) in STUBS.items():
            if name not in drop:
                uc.mem_write(seg * 16 + off, code)
                self.stubs[seg * 16 + off] = name
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _hook(self, uc, address, size, user):
        name = self.stubs.get(address)
        if name is None:
            return
        seg, off, code, n, kind = STUBS[name]
        base = SS_SEG * 16 + uc.reg_read(X.UC_X86_REG_SP) + {'far': 4, 'near': 2, 'farnear': 4}[kind]
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n))
        if name == 'rank':                  # `22CE` ranks the bytes +0x34, which `25FD` clears right after: the event carries all 176
            clubs = REGIONS['clubs'][1] * 16
            words = tuple(uc.mem_read(clubs + (k - 1) * 0x3E + 0x34, 1)[0] for k in range(1, 177))
        self.events.append((name, words))
        queue = self.script.get(name)
        if queue:
            fx = queue(words) if callable(queue) else queue.pop(0)
            if 'ax' in fx:
                uc.reg_write(X.UC_X86_REG_AX, fx['ax'] & 0xFFFF)
            if 'dx' in fx:
                uc.reg_write(X.UC_X86_REG_DX, fx['dx'] & 0xFFFF)
        if len(self.events) > 5000:
            uc.emu_stop()

    def run(self, seg, off, near, args, frame, mem, ds, script, fill=0, extra=None):
        uc = self.uc
        self.events, self.script = [], {k: (v if callable(v) else list(v)) for k, v in script.items()}
        uc.mem_write(DS_SEG * 16, data())
        uc.mem_write(DS_SEG * 16 + 0xA52A, b'\x02')                  # the processor probe's answer on a 386 (`00B1`, F498)
        for name, (ptr, rseg) in REGIONS.items():
            uc.mem_write(rseg * 16, bytes(mem.get(name, bytes(0x10000))))
            uc.mem_write(DS_SEG * 16 + ptr, (0).to_bytes(2, 'little') + rseg.to_bytes(2, 'little'))
        for a, raw in ds.items():
            uc.mem_write(DS_SEG * 16 + a, bytes(raw))
        uc.mem_write(SS_SEG * 16, bytes([fill]) * 0x10000)
        for a, raw in frame.items():
            uc.mem_write(SS_SEG * 16 + a, bytes(raw))
        for a, raw in (extra or {}).items():
            uc.mem_write(a, bytes(raw))
        sp = 0xF000
        ret = [HOLE] if near else [SENT_SEG, 0]
        uc.mem_write(seg * 16 + HOLE, b'\xf4')
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0x8000)):
            uc.reg_write(reg, v)
        until = seg * 16 + HOLE if near else SENT_SEG * 16
        try:
            uc.emu_start(seg * 16 + off, until, count=5000000)
        except unicorn.UcError as e:
            return {'error': str(e), 'events': self.events}
        out = {'events': self.events, 'ax': uc.reg_read(X.UC_X86_REG_AX) & 0xFFFF, 'sp': uc.reg_read(X.UC_X86_REG_SP), 'sp0': sp,
               'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'ss': bytes(uc.mem_read(SS_SEG * 16, 0x10000))}
        for name, (ptr, rseg) in REGIONS.items():
            out[name] = bytes(uc.mem_read(rseg * 16, 0x10000))
        return out


_CACHE = {}


def call(drop, **kw):
    kw.setdefault('extra', None)
    key = tuple(sorted(drop))
    if key not in _CACHE:
        _CACHE[key] = Runner(set(drop))
    return _CACHE[key].run(**kw)
