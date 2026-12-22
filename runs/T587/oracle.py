"""T587: the contract dialog `0AB9:C0A3` with its nested steps `BD5B` and `BEA4`, and `1998:0D79`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader, plus its double-quoted strings). Every callee runs as listed except
the screen drawings (`BBE2`, `C056`, `95B3`: run whole by F341, F274 and the roster findings), the key wait `232A:099B` and the message box
`24BC:0702`. A stub records its arguments and, for `BBE2` and `C056`, the parent's locals it is about to draw; `099B` sets `DS:DE88` from the script.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t587_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
SP0 = 0xFF00
# the pointer variables of the data segment and the segment each one names (offset 0); all lie above the 64 KiB of the data segment
REGIONS = {'p8': (0xD7BA, 0x3900), 'p15': (0xD7BE, 0x3D00), 'game': (0xD7D2, 0x4100), 'money': (0xDCC4, 0x4500), 'clubs': (0xD7C2, 0x4900),
           'staff': (0xDCC8, 0x4D00), 'names': (0xD7A2, 0x5100), 'offsets': (0xD7A6, 0x5500), 'seed': (0xDE84, 0x5900), 'screen': (0xDD58, 0x5D00),
           'back': (0xDD5C, 0x6100)}
SIZE = 0x4000
# the parent's locals a drawing sees: name, BP offset, bytes
LOCALS = (('flag', -2, 1), ('field', -0x0D, 1), ('length', -0x0E, 1), ('code', -0x0F, 1), ('round', -0x10, 1), ('most', -0x14, 2),
          ('fee', -8, 4), ('wage', -0x0C, 4))
BBE2, C056, DRAW = (0x0AB9, 0xBBE2), (0x0AB9, 0xC056), (0x0AB9, 0x95B3)
KEY, BOX = (0x232A, 0x099B), (0x24BC, 0x0702)
STUBS = {BBE2: ('near', 2), C056: ('near', 6), DRAW: ('far', 2), KEY: ('far', 0), BOX: ('far', 4)}


class Env:
    """The effects of the stubbed routines, from a script of key codes; `mem` reads and writes the guest."""

    def __init__(self, keys, mem):
        self.keys, self.used, self.mem, self.calls = tuple(keys), 0, mem, []

    def locals_of(self, bp):
        return [int.from_bytes(self.mem.read(SS_SEG, (bp + off) & 0xFFFF, n), 'little') for _, off, n in LOCALS]

    def call(self, key, args):
        """record the call and do what the routine does to memory"""
        self.calls.append([f'{key[0]:04X}:{key[1]:04X}'] + args)
        if len(self.calls) > 2000:                      # a runaway loop: no case of the code makes so many
            raise RuntimeError('runaway')
        if key == KEY:
            code = self.keys[self.used] if self.used < len(self.keys) else 2
            self.used += 1
            self.mem.write(DS_SEG, 0xDE88, bytes([code]))


_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in (0x0AB9, 0x1998, 0x1B55, 0x232A, 0x24BC, 0x26C9):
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
        self.uc.mem_write(seg * 16 + (off & 0xFFFF), bytes(data))

    def read(self, seg, off, n):
        return bytes(self.uc.mem_read(seg * 16 + (off & 0xFFFF), n))


class Machine:
    def __init__(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for address, byte in image().items():
            uc.mem_write(address, bytes([byte]))
        uc.mem_write(SENTINEL * 16, b'\xf4')
        self.uc, self.mem, self.env, self.fault = uc, Memory(uc), None, None
        for seg, off in STUBS:
            at = seg * 16 + off
            uc.hook_add(unicorn.UC_HOOK_CODE, self.stub, (seg, off), at, at)

    def stub(self, uc, address, size, key):
        try:
            sp = uc.reg_read(X.UC_X86_REG_SP)
            word = lambda off: int.from_bytes(self.mem.read(SS_SEG, off, 2), 'little')
            kind, popped = STUBS[key]
            head = 2 if kind == 'near' else 4
            back_ip, back_cs = word(sp), word(sp + 2) if kind == 'far' else uc.reg_read(X.UC_X86_REG_CS)
            if key == BBE2:
                args = self.env.locals_of(word(sp + head))
            elif key == C056:
                args = [word(sp + head + 4), word(sp + head + 2)] + self.env.locals_of(word(sp + head))
            elif key == DRAW:
                args = [word(sp + head)]
            elif key == BOX:
                off, seg = word(sp + head), word(sp + head + 2)
                args = [self.mem.read(seg, off + 1, self.mem.read(seg, off, 1)[0]).hex()]
            else:
                args = []
            self.env.call(key, args)
            uc.reg_write(X.UC_X86_REG_SP, (sp + head + popped) & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_CS, back_cs)
            uc.reg_write(X.UC_X86_REG_IP, back_ip)
        except Exception as e:                    # a fault inside a hook is lost: keep it for the run to raise
            self.fault = e
            uc.emu_stop()

    def run(self, seg, offset, words, ds, ss, regions, keys, max_steps=4_000_000):
        """far call `seg:offset` with `words` pushed in order; ds, ss and the regions are whole before the run"""
        uc = self.uc
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, ss)
        for name, (_, at) in REGIONS.items():
            uc.mem_write(at * 16, regions[name])
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        sp -= 4
        uc.mem_write(SS_SEG * 16 + sp, bytes(2) + SENTINEL.to_bytes(2, 'little'))
        for reg, value in ((X.UC_X86_REG_CS, seg), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_SS, SS_SEG),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_DX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.env, self.fault = Env(keys, self.mem), None
        uc.emu_start(seg * 16 + offset, SENTINEL * 16, count=max_steps)
        if self.fault:
            raise self.fault
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == SENTINEL * 16, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF,
                'ax': uc.reg_read(X.UC_X86_REG_AX), 'dx': uc.reg_read(X.UC_X86_REG_DX),
                'popped': (uc.reg_read(X.UC_X86_REG_SP) - sp) & 0xFFFF, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'calls': self.env.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)),
                **{name: bytes(uc.mem_read(seg * 16, SIZE)) for name, (_, seg) in REGIONS.items()}}
