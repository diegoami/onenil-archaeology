"""T599: the season list `1B55:05D8` and the opening question `1B55:0CF2`, run as machine code.

The code is rebuilt from the bytes of the committed listings (T256's reader, plus its double-quoted strings). `05D8` runs with its search
`0541`, `04BB`, `050B`, `00C1` and the runtime's helpers; the screen, file and DOS units are stubs. `0CF2` runs with `0098`; its yes/no prompt, name
entry, season list, transfer, retry question and player-count question are stubs (the transfer and the question are run by F578). A stub records its
arguments, pops them as the listing does and applies the effect the case scripts.
"""
import ast
import importlib.util
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t599_listing', ROOT / 'runs/T256/oracle.py')
LISTING = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LISTING)

DS_SEG, SS_SEG, SENTINEL = LISTING.DS_SEG, 0x9000, 0xF000
HOLE = 0xF000                # where a near return goes: nothing is written there, the run stops on reaching it
SP0 = 0xFF00
CODE_SEG = 0x1B55
# the pointer variables of the data segment and the segment each one names (offset 0); all lie above the 64 KiB of the data segment
BLOCK_POINTERS = [0xD7AA, 0xD7BA, 0xD7BE, 0xD7C2, 0xD7C6, 0xD7CA, 0xD7CE, 0xD7D2, 0xDCB6, 0xDCBC, 0xDCC0, 0xDCC4, 0xDCC8, 0xDCCC, 0xDCD0,
                  0xDCD4, 0xDCDC, 0xDCE2, 0xDE84]
POINTERS = {at: 0x4000 + 0x100 * i for i, at in enumerate(BLOCK_POINTERS)}
POINTERS.update({0xDD58: 0x6000, 0xDD5C: 0x7000})
REGIONS = {('screen' if seg == 0x6000 else 'back' if seg == 0x7000 else 'game' if at == 0xD7D2 else f'block_{at:04X}'): seg for at, seg in POINTERS.items()}

# name, offset: the stack arguments in push order (s a pointer to a string, p a pointer, w a word)
STUBS = {(0x232A, 0x0555): 'wsp', (0x232A, 0x041B): 'wswwp', (0x232A, 0x052F): 'pp', (0x232A, 0x0203): 'www', (0x232A, 0x099B): '',
         (0x232A, 0x0FD7): 'ppww', (0x232A, 0x0F8B): 'pw', (0x232A, 0x1208): 'pw', (0x232A, 0x11E3): 'pw', (0x232A, 0x121C): 's',
         (0x232A, 0x1250): 's', (0x24BC, 0x0702): 's', (0x24BC, 0x1054): '', (0x24BC, 0x14EE): 'sp', (0x26B8, 0x0000): 'swp',
         (0x26B8, 0x003E): 'p', (0x26C9, 0x0116): '', (0x232A, 0x06E5): 's', (0x232A, 0x1194): 'w', (0x1B55, 0x0AE5): '', (0x1B55, 0x0BA1): '',
         (0x1B55, 0x0730): 'w', (0x1B55, 0x0C3A): 'ww'}
NEAR = {(0x1B55, 0x0AE5), (0x1B55, 0x0BA1)}                    # near routines: the return address is a word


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

    def call(self, key, args, ax=0):
        """record the call and do what the unit does to memory; returns AL where the unit returns one"""
        name = f'{key[0]:04X}:{key[1]:04X}'
        if key == (0x232A, 0x041B):
            args = [args[0], args[1], args[2] & 0xFF, args[3], args[4]]        # the row's byte: AH is stale in the second write
        if len(self.calls) > 2000:                      # a runaway loop: no case of the code makes so many
            raise RuntimeError('runaway')
        self.calls.append([name] + [a.hex() if isinstance(a, bytes) else list(a) if isinstance(a, tuple) else a for a in args])
        if key == (0x26C9, 0x0116):
            self.calls[-1].append(ax)
            raise Halt
        if key in ((0x26B8, 0x0000), (0x26B8, 0x003E)):
            record = args[-1]
            error, text = self.take('find', (18, b''))
            self.mem.write(DS_SEG, 0xF924, bytes([error & 0xFF, error >> 8]))
            self.mem.write(record[0], record[1] + 0x1E, bytes([len(text)]) + text)
        elif key == (0x232A, 0x1208):
            data = self.take('1208', b'')
            self.mem.write(args[0][0], args[0][1], data[:args[1]])
        elif key == (0x232A, 0x11E3):
            return self.take('11E3', 1)
        elif key in ((0x232A, 0x121C), (0x232A, 0x1250)):
            return self.take(f'{key[1]:04X}', 0)
        elif key in ((0x232A, 0x06E5), (0x232A, 0x1194), (0x1B55, 0x0C3A)):
            return self.take(f'{key[1]:04X}', 0)
        elif key == (0x232A, 0x0FD7):
            row, top, code = self.take('0FD7', (0, 1, 2))
            self.mem.write(DS_SEG, 0x0EAA, bytes([row]))
            self.mem.write(DS_SEG, 0x0EAC, bytes([top & 0xFF, top >> 8]))
            self.mem.write(DS_SEG, 0xDE88, bytes([code]))
        elif key == (0x232A, 0x0F8B):
            choice, code = self.take('0F8B', (1, 2))
            self.mem.write(DS_SEG, 0x0F04, bytes([choice]))
            self.mem.write(DS_SEG, 0xDE88, bytes([code]))
        elif key == (0x24BC, 0x14EE):
            text = self.take('14EE', b'X')
            self.mem.write(args[1][0], args[1][1], bytes([len(text)]) + text)
        return 0


_PSTR = re.compile(r'^([0-9A-F]{4}) +pstr ("(?:[^"\\]|\\.)*")\s*$')


def image():
    out = {}
    for seg in (0x1B55, 0x232A, 0x26B8, 0x26C9):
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
            if key in NEAR:
                back_ip, back_cs, at, args = word(sp), uc.reg_read(X.UC_X86_REG_CS), sp + 2, []
            else:
                back_ip, back_cs, at, args = word(sp), word(sp + 2), sp + 4, []
            for kind in reversed(STUBS[key]):
                if kind == 'w':
                    args.append(word(at))
                    at += 2
                    continue
                off, seg = word(at), word(at + 2)
                at += 4
                if kind == 'p':
                    args.append((seg, off))
                else:
                    n = self.mem.read(seg, off, 1)[0]
                    args.append(self.mem.read(seg, off + 1, n))
            al = self.env.call(key, args[::-1], uc.reg_read(X.UC_X86_REG_AX))
            uc.reg_write(X.UC_X86_REG_AX, al)
            uc.reg_write(X.UC_X86_REG_SP, at & 0xFFFF)
            uc.reg_write(X.UC_X86_REG_CS, back_cs)
            uc.reg_write(X.UC_X86_REG_IP, back_ip)
        except Halt:
            self.halted = True
            uc.emu_stop()
        except Exception as e:                    # a fault inside a hook is lost: keep it for the run to raise
            self.fault = e
            uc.emu_stop()

    def run(self, offset, far, words, ds, ss, regions, script, max_steps=4_000_000):
        """call `1B55:offset` with `words` pushed in order; ds and ss are the whole segments before the run"""
        uc = self.uc
        uc.mem_write(DS_SEG * 16, ds)
        uc.mem_write(SS_SEG * 16, ss)
        for name, seg in REGIONS.items():
            uc.mem_write(seg * 16, regions[name])
        sp = SP0
        for w in words:
            sp -= 2
            uc.mem_write(SS_SEG * 16 + sp, w.to_bytes(2, 'little'))
        ret = (bytes(2) + SENTINEL.to_bytes(2, 'little')) if far else HOLE.to_bytes(2, 'little')
        sp -= len(ret)
        uc.mem_write(SS_SEG * 16 + sp, ret)
        for reg, value in ((X.UC_X86_REG_CS, CODE_SEG), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG), (X.UC_X86_REG_SS, SS_SEG),
                           (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_BP, 0x1234), (X.UC_X86_REG_AX, 0), (X.UC_X86_REG_EFLAGS, 2)):
            uc.reg_write(reg, value)
        self.env, self.halted, self.fault = Env(script, self.mem), False, None
        until = SENTINEL * 16 if far else CODE_SEG * 16 + HOLE
        uc.emu_start(CODE_SEG * 16 + offset, until, count=max_steps)
        if self.fault:
            raise self.fault
        at = uc.reg_read(X.UC_X86_REG_CS) * 16 + uc.reg_read(X.UC_X86_REG_IP)
        return {'returned': at == until or self.halted, 'halted': self.halted, 'al': uc.reg_read(X.UC_X86_REG_AX) & 0xFF,
                'popped': (uc.reg_read(X.UC_X86_REG_SP) - sp) & 0xFFFF, 'ds_reg': uc.reg_read(X.UC_X86_REG_DS),
                'bp': uc.reg_read(X.UC_X86_REG_BP), 'calls': self.env.calls,
                'ds': bytes(uc.mem_read(DS_SEG * 16, 0x10000)), 'ss': bytes(uc.mem_read(SS_SEG * 16, 0x10000)),
                **{name: bytes(uc.mem_read(seg * 16, 0x1000)) for name, seg in REGIONS.items()}}
