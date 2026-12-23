"""T470: three unread routines (`0AB9:ED8F`, `1B55:0055`, `1B55:0EA2`), run as machine code (as in T256 to T462: rebuilt from the committed listings).

Every routine outside the batch is replaced by a `ret n` / `retf n` at its entry that Python watches (`STUBS`): it records the stack words it pops (in the order pushed) and answers from a script (the value
in AX, DX, and optional writes to memory the words point at). A routine whose arguments are registers (the real-number library of segment `26C9`) is a stub of the kind 'R': it logs AX, BX, CX, DX, SI, DI and answers AX, BX, DX from the script. The writes to the port 0x42 (`out`) are logged in the order of the calls.
The harness's own table (`DS:D7D2` points at it) sits above the data segment's end.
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


T256 = _load('t470_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
TRAMPOLINES = {0x0AB9: 0xFE00, 0x1B55: 0xE000}          # the trampoline sits in the routine's segment, at an offset that is not code (a free part of the data segment's linear range)
LISTINGS = {0x0AB9: (22,), 0x1B55: (1, 2), 0x26C9: (2,)}      # the listing parts each code segment is rebuilt from
REGIONS = {}                      # the data segment's bytes the routines read or write (DS offset: size); set per batch by `configure`
TABLES = {}                       # the harness's own tables: segment: size
POINTERS = {}                     # DS offset: table segment (the far pointer's offset word is the caller's choice)
STUBS = {}                        # name: (segment, offset, far return, kinds of the words the stub sees, in the order pushed: 'w' a word, 'b' a byte pushed from AL (its low byte is logged), the number of them it pops
                                  # (the others stay on the stack for the routine that follows: Pascal's string results), the peeks: pairs (index of a segment word, of its offset word) whose Pascal string is logged)
ENTRIES = {}                      # name: (segment, offset, the number of words pushed, far return)
FRAMES = {}                       # name: the stack windows ((the offset in the stack segment, its size), ...) that are given at the start and compared at the end: the routine's own locals and a parent's frame, in this order
_IMAGE = {}
REGISTERS = (X.UC_X86_REG_AX, X.UC_X86_REG_BX, X.UC_X86_REG_CX, X.UC_X86_REG_DX, X.UC_X86_REG_SI, X.UC_X86_REG_DI)


def stub(segment, offset, far, kinds, pop=None, peeks=()):
    return (segment, offset, far, kinds, len(kinds) if pop is None else pop, tuple(peeks))


def configure(regions=None, tables=None, pointers=None, stubs=None, entries=None, frames=None):
    for target, value in ((REGIONS, regions), (TABLES, tables), (POINTERS, pointers), (STUBS, stubs), (ENTRIES, entries), (FRAMES, frames)):
        target.clear()
        target.update(value or {})


def image():
    if not _IMAGE:
        for seg, parts in LISTINGS.items():
            _IMAGE.update(T256.listing_bytes(seg, [f'seg_{seg:04X}_{n:02d}.asm' for n in parts]))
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
        self.stubs = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        self.at = {linear(s, o): name for name, (s, o, *_rest) in STUBS.items()}
        uc.hook_add(unicorn.UC_HOOK_INSN, self._out, None, 1, 0, X.UC_X86_INS_OUT)
        for name, (s, o, far, kinds, pop, _peeks) in STUBS.items():
            n = 2 * pop
            uc.mem_write(linear(s, o), (b'\xca' if far else b'\xc2') + n.to_bytes(2, 'little') if n else (b'\xcb' if far else b'\xc3'))
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.stubs = dict(STUBS)
        return uc

    def _out(self, uc, port, size, value, user):
        self.calls.append(('out', port, value & 0xFF if size == 1 else value))

    def _hook(self, uc, address, size, user):
        name = self.at.get(address)
        if name is None:
            return
        _s, _o, far, kinds, _pop, peeks = STUBS[name]
        if kinds == 'R':          # the arguments are in registers
            self.calls.append((name,) + tuple(uc.reg_read(r) for r in REGISTERS))
            script = self.rets.get(name)
            answer = script.pop(0) if script else {}
            for key, reg in (('ax', X.UC_X86_REG_AX), ('bx', X.UC_X86_REG_BX), ('dx', X.UC_X86_REG_DX), ('cx', X.UC_X86_REG_CX)):
                if key in answer:
                    uc.reg_write(reg, answer[key])
            for off, raw in answer.get('ds', {}).items():
                uc.mem_write(DS_SEG * 16 + off, bytes(raw))
            return
        sp = uc.reg_read(X.UC_X86_REG_SP) + (4 if far else 2)
        words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + 2 * i, 2), 'little') for i in range(len(kinds))][::-1]      # in the order pushed
        seen = ()
        for si, oi in peeks:
            at = words[si] * 16 + words[oi]
            seen += (bytes(uc.mem_read(at, 1 + uc.mem_read(at, 1)[0])),)
        self.calls.append((name,) + tuple(w & 0xFF if k == 'b' else w for w, k in zip(words, kinds)) + seen)
        script = self.rets.get(name)
        answer = script.pop(0) if script else 0
        if isinstance(answer, dict):         # {'ax', 'dx', 'mem': [(index of the segment word, index of the offset word, bytes)], 'ssrel': [(index of a word, offset added to it, bytes)], 'ds': {offset: bytes}}
            for si, oi, raw in answer.get('mem', ()):
                uc.mem_write(words[si] * 16 + words[oi], bytes(raw))
            for idx, delta, raw in answer.get('ssrel', ()):      # bytes at the stack offset `words[idx] + delta` (a frame pointer the callee is given, and a local of that frame)
                uc.mem_write(SS_SEG * 16 + words[idx] + delta, bytes(raw))
            for off, raw in answer.get('ds', {}).items():
                uc.mem_write(DS_SEG * 16 + off, bytes(raw))
            uc.reg_write(X.UC_X86_REG_DX, answer.get('dx', 0))
            answer = answer.get('ax', 0)
        uc.reg_write(X.UC_X86_REG_AX, answer)

    def run(self, name, args=(), regions=None, tables=None, pointers=None, frame=b'', rets=None, ax0=0xBEEF, max_steps=400000):
        """`args` the words pushed, `regions` {DS offset: bytes} of REGIONS' windows, `tables` {segment: bytes}, `pointers` {DS offset: pointer offset word} (the segment is POINTERS'),
        `frame` the stack window FRAMES[name] at the start, `rets` {stub: [answers]}."""
        if self.uc is None or self.stubs != STUBS:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.rets = [], {k: list(v) for k, v in (rets or {}).items()}
        ds = DS_SEG * 16
        for lo, size in REGIONS.items():
            uc.mem_write(ds + lo, bytes((regions or {}).get(lo, bytes(size))))
        for at, seg in POINTERS.items():
            uc.mem_write(ds + at, ((pointers or {}).get(at, 0)).to_bytes(2, 'little') + seg.to_bytes(2, 'little'))
        for seg, size in TABLES.items():
            uc.mem_write(seg * 16, bytes((tables or {}).get(seg, b'')).ljust(size, b'\0'))
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        seg, offset, count, far = ENTRIES[name]
        windows = FRAMES.get(name, ())
        cursor = 0
        for lo, size in windows:
            uc.mem_write(stack_lo + lo, bytes(frame[cursor:cursor + size]).ljust(size, b'\0'))
            cursor += size
        sp = 0xFFF0
        words = (list(args) + [0] * count)[:count]
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t = seg * 16 + TRAMPOLINES[seg]
        if far:                                    # a far call to the routine, which ends in `retf n`
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (TRAMPOLINES[seg] + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, ax0), (X.UC_X86_REG_DX, 0xDEAD), (X.UC_X86_REG_BX, 0), (X.UC_X86_REG_CX, 0), (X.UC_X86_REG_SI, 0), (X.UC_X86_REG_DI, 0)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': self.calls,
                'regions': {lo: bytes(uc.mem_read(ds + lo, size)) for lo, size in REGIONS.items()},
                'tables': {seg: bytes(uc.mem_read(seg * 16, size)) for seg, size in TABLES.items()},
                'frame': b''.join(bytes(uc.mem_read(stack_lo + lo, size)) for lo, size in windows)}
