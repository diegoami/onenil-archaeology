"""T603: the file routines `232A:1194`, `121C`, `1250` and `1284`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader, plus its double-quoted strings). Every callee runs as listed except the
DOS call `26B8:00A7`, the message box and questions (`24BC:05C8`, `066F`, `0784`, `232A:06E5`) and `Halt` (`26C9:0116`): a stub records its
arguments, pops them as the listing does and applies the effect the case scripts.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t603_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
SP0 = 0xFF00
CODE_SEG = 0x1B55
REGIONS = {'buffer': 0x5000}
SIZE = 0x2000
# (segment, offset): (kind of return, bytes popped besides the return address)
STUBS = {(0x26B8, 0x00A7): ('far', 4), (0x24BC, 0x05C8): ('near', 6), (0x24BC, 0x066F): ('far', 4), (0x24BC, 0x0784): ('far', 4),
         (0x232A, 0x06E5): ('far', 4), (0x26C9, 0x0116): ('far', 0)}


class Halt(Exception):
    """the runtime's Halt: the program ends"""


class Env:
    """The effects of the stubbed units, from a script {name: values in order}; `mem` reads and writes the guest."""

    def __init__(self, script, mem):
        self.script, self.used, self.mem, self.calls = dict(script), {}, mem, []

    def take(self, name, default):
        values = self.script.get(name, ())
        at = self.used.get(name, 0)
        self.used[name] = at + 1
        return values[at] if at < len(values) else default

    def record(self, name, *args):
        if len(self.calls) > 200:                       # a runaway loop: no case of the code makes so many
            raise RuntimeError('runaway')
        self.calls.append([name, *args])

    def text(self, seg, off):
        n = self.mem.read(seg, off, 1)[0]
        return self.mem.read(seg, off + 1, n).hex()

    def word(self, seg, off):
        return int.from_bytes(self.mem.read(seg, off, 2), 'little')

    def msdos(self, regs):
        """`MsDos(var regs)`: open or create (AH 3Dh, 3Ch), read (3Fh) or close (3Eh); the replies are the script's AX and flags, and a read's bytes"""
        seg, off = regs
        ax, bx, cx, dx, ds = (self.word(seg, off + k) for k in (0, 2, 4, 6, 14))
        function = ax >> 8
        if function in (0x3C, 0x3D):
            path = b''
            while len(path) < 90:
                c = self.mem.read(ds, dx + len(path), 1)
                if c == b'\0':
                    break
                path += c
            self.record('open', ax, cx, path.hex())
            ax, flags = self.take('open', (5, 0))
        elif function == 0x3F:
            self.record('read', bx, cx, ds, dx)
            ax, flags, data = self.take('read', (0, 0, b''))
            self.mem.write(ds, dx, data[:cx])
        else:
            self.record('close', function, bx)
            ax, flags = self.take('close', (0, 0))
        self.mem.write(seg, off, ax.to_bytes(2, 'little'))
        self.mem.write(seg, off + 18, flags.to_bytes(2, 'little'))


_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in (0x232A, 0x24BC, 0x26B8, 0x26C9):
        paths = sorted(LISTING.CODE.glob(f'seg_{seg:04X}_*.asm'))
        out.update(LISTING.listing_bytes(seg, [p.name for p in paths]))
        for path in paths:
            for line in path.read_text().splitlines():
                m = _PSTR.match(line)
                if m:
                    text = ast.literal_eval(m.group(2)).encode('latin-1')
                    for i, b in enumerate(bytes([len(text)]) + text):
                        out[seg * 16 + int(m.group(1), 16) + i] = b
    return out


class Memory:
    def __init__(self, uc):
        self.uc = uc

    def write(self, seg, off, data):
        for i, b in enumerate(data):
            self.uc.mem_write(seg * 16 + ((off + i) & 0xFFFF), bytes([b]))

    def read(self, seg, off, n):
        return bytes(self.uc.mem_read(seg * 16 + ((off + i) & 0xFFFF), 1)[0] for i in range(n))


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        self.uc, self.mem, self.env, self.halted, self.fault = uc, Memory(uc), None, False, None
        for seg, off in STUBS:
            at = seg * 16 + off
            uc.hook_add(unicorn.UC_HOOK_CODE, self.stub, (seg, off), at, at)

    def stub(self, uc, address, size, key):
        try:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            word = lambda off: int.from_bytes(self.mem.read(SS_SEG, off, 2), 'little')
            kind, popped = STUBS[key]
            head = 2 if kind == 'near' else 4
            back_ip = word(sp)
            back_cs = word(sp + 2) if kind == 'far' else uc.reg_read(X.UC_X86_REG_CS)
            top = sp + head
            far = lambda off: (word(off + 2), word(off))
            env = self.env
            if key == (0x26B8, 0x00A7):
                env.msdos(far(top))
            elif key == (0x24BC, 0x05C8):
                env.record('05C8', env.text(*far(top)), word(top + 4) & 0xFF)
            elif key == (0x24BC, 0x066F):
                env.record('066F', env.text(*far(top)))
            elif key in ((0x24BC, 0x0784), (0x232A, 0x06E5)):
                env.record(f'{key[1]:04X}', env.text(*far(top)))
                uc.reg_write(X.UC_X86_REG_AX, env.take(f'{key[1]:04X}', 0))
            else:
                env.record('halt', uc.reg_read(X.UC_X86_REG_AX))
                raise Halt
            uc.reg_write(X.UC_X86_REG_SP, (sp + head + popped) & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_CS, back_cs)
            uc.reg_write(X.UC_X86_REG_IP, back_ip)
        except Halt:
            self.halted = True
            uc.emu_stop()
        except Exception as e:                    # a fault inside a hook is lost: keep it for the run to raise
            self.fault = e
            uc.emu_stop()

    def run(self, seg, offset, far, words, ds, regions, script, max_steps=2_000_000):
        """call `seg:offset` with `words` pushed in order; ds and the regions are whole before the run"""
        uc = self.uc
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, bytes(0x10000))
        for name, at in REGIONS.items():
            uc.mem_write(at * 16, regions[name])
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        back = bytes(2) + SENTINEL.to_bytes(2, 'little') if far else HOLE.to_bytes(2, 'little')
        sp -= len(back)
        uc.mem_write(SS_SEG * 16 + sp, back)
        until = SENTINEL * 16 if far else seg * 16 + HOLE              # nothing is written at the near hole
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_SS, SS_SEG),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.env, self.halted, self.fault = Env(script, self.mem), False, None
        uc.emu_start(seg * 16 + offset, until, count=max_steps)
        if self.fault:
            raise self.fault
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == until or self.halted, 'halted': self.halted, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF,
                'popped': (uc.reg_read(X.UC_X86_REG_SP) - sp) & 0xFFFF, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'calls': self.env.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                **{name: bytes(uc.mem_read(seg * 16, SIZE)) for name, seg in REGIONS.items()}}
