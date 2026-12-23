"""The 26C9 runtime routines run as machine code (T256's method): the segment rebuilt from its committed listings, the data segment from its hex, Unicorn in 16-bit real mode.

Stubs (a `ret`/`retf n` written over the routine's first bytes, watched by a code hook) stand in for what a routine only calls: each call is an event `(name, words)`. The INT 21h vector points at a hooked `iret`;
the run-time error entry `26C9:011A` stops the run (an event `('runerror', ax, cx, bx)`).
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


T256 = _load('t503_t256_oracle', ROOT / 'runs/T256/oracle.py')
CS, DS, SS = 0x26C9, T256.DS_SEG, T256.SS_SEG
SEGS = (0x4000, 0x5000, 0x6000)           # three 64 KiB test segments
HANDLER_SEG, SENT_SEG = 0xF100, 0xF000
FN_OFF = 0x0004                            # (T503's near target; not used here) (the code segment has no free offset: the data segment starts at CS:19B0)
NEAR_END = 0x0001                          # the return address of a near call: a `hlt` over the start-up code's second byte
ERR_ENTRY = 0x011A
_IMAGE, _DATA = {}, []


def int_addresses():
    """the offsets of the `int 21h` instructions in the segment's listings"""
    out = []
    for i in (1, 2, 3):
        for line in (T256.CODE / f'seg_26C9_{i:02d}.asm').read_text().splitlines():
            m = T256._INSTR.match(line)
            if m and m.group(2).upper().startswith('CD21'.replace(' ', '')) or (m and m.group(2).replace(' ', '').upper() == 'CD21'):
                out.append(int(m.group(1), 16))
    return out


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(CS, [f'seg_26C9_{i:02d}.asm' for i in (1, 2, 3)]))
    return _IMAGE


def data():
    if not _DATA:
        _DATA.append(bytes(T256.data_bytes(0, 0x10000)))
    return _DATA[0]


REGS = {'ax': X.UC_X86_REG_AX, 'bx': X.UC_X86_REG_BX, 'cx': X.UC_X86_REG_CX, 'dx': X.UC_X86_REG_DX, 'si': X.UC_X86_REG_SI, 'di': X.UC_X86_REG_DI, 'bp': X.UC_X86_REG_BP,
        'es': X.UC_X86_REG_ES, 'ds': X.UC_X86_REG_DS, 'ss': X.UC_X86_REG_SS, 'sp': X.UC_X86_REG_SP, 'cs': X.UC_X86_REG_CS, 'flags': X.UC_X86_REG_EFLAGS}


class Machine:
    def __init__(self, stubs):
        """stubs: {name: (cs offset, return bytes, number of words to record)}"""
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
        for name, (off, code, n) in stubs.items():
            uc.mem_write(CS * 16 + off, code)
            self.stubs[CS * 16 + off] = (name, n)
        uc.mem_write(FN_OFF + CS * 16, b'\xc3')
        self.stubs[CS * 16 + FN_OFF] = ('fn', 0)
        uc.mem_write(HANDLER_SEG * 16, b'\xca\x04\x00')
        self.stubs[HANDLER_SEG * 16] = ('handler', 0)
        uc.mem_write(HANDLER_SEG * 16 + 0x10, b'\xca\x04\x00')           # the file's flush function (+0x18) is a second stub
        self.stubs[HANDLER_SEG * 16 + 0x10] = ('flushfn', 0)
        for at in int_addresses():
            uc.mem_write(CS * 16 + at, b'\x90\x90')          # every `int 21h` of the segment: two `nop`s watched by the hook, the code after them stays
            self.stubs[CS * 16 + at] = ('int21', 0)
        uc.mem_write(HANDLER_SEG * 16 + 0x20, b'\xca\x02\x00')           # the heap error function named at DS:A508 (`retf 2`: it takes the size)
        self.stubs[HANDLER_SEG * 16 + 0x20] = ('heaperror', 1)
        uc.mem_write(SENT_SEG * 16, b'\xf4')
        self.stubs[CS * 16 + ERR_ENTRY] = ('runerror', 0)
        uc.reg_write(X.UC_X86_REG_IDTR, (0, 0, 0x3FF, 0))      # the real-mode interrupt table at 0000:0000
        uc.hook_add(unicorn.UC_HOOK_CODE, self._hook)
        self.uc = uc

    def _asciiz(self, seg, off):
        raw = bytes(self.uc.mem_read((seg * 16 + off) & 0xFFFFF, 0x90))
        return raw.split(b'\0')[0] if b'\0' in raw else raw

    def reg(self, name):
        return self.uc.reg_read(REGS[name]) & 0xFFFF

    def _hook(self, uc, address, size, user):
        hit = self.stubs.get(address)
        if hit is None:
            return
        name, n = hit
        sp = self.reg('sp')
        base = self.reg('ss') * 16 + sp
        words = tuple(int.from_bytes(uc.mem_read(base + 2 * k, 2), 'little') for k in range(n + 2))
        regs = {r: self.reg(r) for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es', 'ds')}
        if name == 'runerror':
            self.events.append(('runerror', regs['ax'], regs['cx'], regs['bx']))
            uc.emu_stop()
            return
        ev = {k: regs[k] for k in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es', 'ds')}
        if name == 'int21':
            ev['ah'], ev['al'], ev['dl'] = regs['ax'] >> 8, regs['ax'] & 0xFF, regs['dx'] & 0xFF
            ev['str'] = self._asciiz(regs['ds'], regs['dx'])
        self.events.append((name, ev, words[:n + 2]))
        queue = self.script.get(name)
        fx = queue.pop(0) if queue else {}
        if 'dsi' in fx:                   # a string the call leaves at DS:SI
            uc.mem_write(regs['ds'] * 16 + regs['si'], bytes(fx['dsi']) + b'\0')
        for r, v in fx.get('regs', {}).items():
            uc.reg_write(REGS[r], v & 0xFFFF)
        for a, b in fx.get('mem', {}).items():
            uc.mem_write(a, bytes(b))
        if 'carry' in fx:             # a near stub: CF as the caller tests it after the return
            f = uc.reg_read(X.UC_X86_REG_EFLAGS)
            uc.reg_write(X.UC_X86_REG_EFLAGS, (f | 1) if fx['carry'] else (f & ~1))
            self.carry = fx['carry']

    def run(self, entry, regs, mem, args, far=True, script=None, hooks=None, count=2000000):
        """mem: {linear address: bytes} written first; args: words pushed (the first at the highest address); returns a dict of the registers, the events, the memory regions."""
        uc = self.uc
        self.events, self.script, self.carry = [], {k: list(v) for k, v in (script or {}).items()}, None
        uc.mem_write(DS * 16, data())
        for seg in SEGS:
            uc.mem_write(seg * 16, bytes(0x10000))
        uc.mem_write(SS * 16, bytes(0x10000))
        for a, raw in mem.items():
            uc.mem_write(a, bytes(raw))
        sp = 0xFFF0
        ret = [SENT_SEG, 0] if far else [0]
        for w in list(args) + ret:
            sp -= 2
            uc.mem_write(SS * 16 + sp, (w & 0xFFFF).to_bytes(2, 'little'))
        full = {'ss': SS, 'sp': sp, 'ds': DS, 'es': DS, 'cs': CS, 'bp': 0x1000, 'ax': 0, 'bx': 0, 'cx': 0, 'dx': 0, 'si': 0, 'di': 0, 'flags': 0x202}
        full.update(regs)
        for r, v in full.items():
            uc.reg_write(REGS[r], v & (0xFFFFFFFF if r == 'flags' else 0xFFFF))
        if not far:
            uc.mem_write(CS * 16 + NEAR_END, b'\xf4')
            uc.mem_write(SS * 16 + sp, NEAR_END.to_bytes(2, 'little'))
        until = SENT_SEG * 16 if far else CS * 16 + NEAR_END
        self.hooks = []
        for at, fn in (hooks or {}).items():
            self.hooks.append(uc.hook_add(unicorn.UC_HOOK_CODE, lambda u, a, s, f, fn=fn: fn(u), None, CS * 16 + at, CS * 16 + at))
        try:
            uc.emu_start(CS * 16 + entry, until, count=count)
        except unicorn.UcError as e:
            for h in self.hooks:
                uc.hook_del(h)
            return {'error': str(e), 'events': self.events}
        for h in self.hooks:
            uc.hook_del(h)
        out = {'events': self.events, 'carry': self.carry, 'flags': uc.reg_read(X.UC_X86_REG_EFLAGS)}
        for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es', 'ds', 'sp', 'bp'):
            out[r] = self.reg(r)
        out['ds_bytes'] = bytes(uc.mem_read(DS * 16, 0x10000))
        out['seg_bytes'] = [bytes(uc.mem_read(s * 16, 0x10000)) for s in SEGS]
        out['ss_bytes'] = bytes(uc.mem_read(SS * 16, 0x10000))
        return out


_CACHE = {}


def machine(names):
    key = tuple(sorted(names))
    if key not in _CACHE:
        _CACHE[key] = Machine({n: STUBS[n] for n in key})
    return _CACHE[key]


STUBS = {      # name: (offset in 26C9, return instruction, words recorded)
    'flush': (0x0821, b'\xc3', 0),           # near: the text file's flush, es:bx the file (T523's)
    'check353': (0x0353, b'\xc3', 0),        # near: sets CF on error, the caller tests it
}
