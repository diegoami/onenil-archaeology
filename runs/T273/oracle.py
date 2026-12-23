"""T273: the routines of segment `0AB9` at `A5BE` ... `E532`, `0AB9:0060`, `0020` and of segment `1998` (`0085`, `0273`), run as machine code (as in T256 to T277: rebuilt from the committed listings).

The routines run as the listing has them, with the runtime's `232A:0098`, `01C5`, `01E3`, `026C` and `24BC:0222`, `0243` (a fill of bytes and one of words). What belongs to other findings or to the DOS layer is replaced by a
`ret n`/`retf n` at its entry that Python watches: it records the arguments and answers from a script: `1B55:4F89(id)` and `1B55:36B5(n)` (answers), `0AB9:10B9()` (near), `0AB9:C0A3(p, 0, 0)`, `24BC:0702(msg)` (the
message of `232A:0098`, recorded as its text) and `26B8:007C(0x1C, ptr)` (the DOS call that reads an interrupt vector). The whole data segment (64 KiB) and the regions the far pointers of the data segment point at
are rewritten before each run and read back after it.
"""
import importlib.util
import re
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


T256 = _load('t273_t256_oracle', ROOT / 'runs/T256/oracle.py')
DS_SEG, SS_SEG = T256.DS_SEG, T256.SS_SEG
REGIONS = {         # name: (segment, size, the offset the data segment's far pointer holds, the data segment's offset of that pointer): every region lies above the data segment (linear 0x38640)
    'rows': (0x4400, 0x800, 0x24, 0xD7BA),            # 8-byte rows (byte +6 the role, +1 and +7 more)
    'rows15': (0x4800, 0x1000, 0x38, 0xD7BE),         # 15-byte rows
    'teams': (0x4C00, 0x1000, 0x100, 0xD7C2),      # 0x3E-byte team records
    'lineup': (0x5000, 0x2000, 0x100, 0xD7CA),     # 0xAE bytes a team, 3 bytes a slot
    'table': (0x5400, 0x100, 0x14, 0xD7D2),           # the record `C358` reads its byte +4 from
    'club': (0x5800, 0x2000, 0x100, 0xDCC0),       # 0x2E bytes a club
}
LIST = (0x5C00, 0x40, 0x10)                        # the 11 words of the ids a frame's far pointer at `bp + 6` names: (segment, size, offset)
FILL = (0x6000, 0x800, 0x40)                       # the words `0060` and `0020` write: the far pointer at `bp - 0xA`
OUT_SEG = 0x6800                                   # unused: kept free
FRAME, FRAME2 = 0xF000, 0xE000                     # the parent's frame and its child's (stack offsets of `bp`)
FRAME_LOW, FRAME_HIGH = 0x20, 0x20                 # the bytes kept below and above each
DS_SIZE = 0x10000
STUBS = {           # (segment, offset): (name, the bytes it pops, the words read off the stack, far)
    (0x1B55, 0x4F89): ('4F89', 2, 1, True), (0x1B55, 0x36B5): ('36B5', 2, 1, True), (0x24BC, 0x0702): ('0702', 4, 2, True), (0x26B8, 0x007C): ('007C', 6, 3, True),
    (0x0AB9, 0xC0A3): ('C0A3', 6, 3, True), (0x0AB9, 0x10B9): ('10B9', 0, 0, False),
}
ENTRIES = {         # name: (segment, offset, far, the arguments in the order pushed: 'W' a word from the arguments, 'F' the frame pointer, 'F2' the child's, 'Q' a far pointer into the club region (its offset the argument))
    'A5BE': (0x0AB9, 0xA5BE, False, ['F']), 'A613': (0x0AB9, 0xA613, False, ['W', 'F']), 'A741': (0x0AB9, 0xA741, False, ['F']), 'A7BB': (0x0AB9, 0xA7BB, False, ['F']),
    'AC52': (0x0AB9, 0xAC52, False, ['W']), 'B52C': (0x0AB9, 0xB52C, False, ['W', 'F']), 'C358': (0x0AB9, 0xC358, False, ['W']), 'C4B3': (0x0AB9, 0xC4B3, False, ['W', 'W']),
    'E4CA': (0x0AB9, 0xE4CA, False, ['Q', 'F2']), 'E532': (0x0AB9, 0xE532, False, ['W', 'F']), '0060': (0x0AB9, 0x0060, False, ['W', 'W', 'F']), '0020': (0x0AB9, 0x0020, False, ['W', 'F']),
    '1998:0085': (0x1998, 0x0085, False, []), '1998:0273': (0x1998, 0x0273, True, ['W', 'W']),
}
_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(T256.listing_bytes(0x0AB9, ['seg_0AB9_01.asm', 'seg_0AB9_16.asm', 'seg_0AB9_17.asm', 'seg_0AB9_18.asm', 'seg_0AB9_19.asm', 'seg_0AB9_21.asm']))
        for line in (ROOT / 'static/1-0-exe/code/seg_0AB9_18.asm').read_text().splitlines():          # the loader reads only single-quoted `pstr` lines: this one has an apostrophe
            m = re.match(r'^([0-9A-F]{4}) +pstr "(.*)"$', line)
            if m:
                text = m.group(2).encode('latin-1')
                for i, b in enumerate(bytes([len(text)]) + text):
                    _IMAGE[0x0AB9 * 16 + int(m.group(1), 16) + i] = b
        _IMAGE.update(T256.listing_bytes(0x1998, ['seg_1998_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x232A, ['seg_232A_01.asm']))
        _IMAGE.update(T256.listing_bytes(0x24BC, ['seg_24BC_01.asm']))
        _IMAGE['data'] = T256.data_bytes(0, DS_SIZE)
    return _IMAGE


def initial_data():
    """The initialised data of the data segment (the listing's hex), 64 KiB."""
    return bytearray(image()['data'])


def with_pointers(ds):
    """The data segment with the far pointers of the regions set (the harness writes them before each run: the model's copy carries them too)."""
    ds = bytearray(ds)
    for seg, _, off, at in REGIONS.values():
        ds[at:at + 4] = off.to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    return ds


def with_frames(frame, frame2=None):
    """The two frame windows as the harness writes them: the pointer to the list at `bp + 6` and to the fill region at `bp - 0xA` of the first are the caller's to put (`frame_bytes`)."""
    return bytes(frame), bytes(frame2 if frame2 is not None else bytes(FRAME_LOW + FRAME_HIGH))


class Helpers:
    def __init__(self):
        data = {a: b for a, b in image().items() if a != 'data'}
        self.runs = []
        for a in sorted(data):
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(data[a])
            else:
                self.runs.append((a, bytearray([data[a]])))
        self.image = data
        self.uc = None

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        self.at = {}
        for (seg, off), (name, pops, count, far) in STUBS.items():
            address = seg * 16 + off
            uc.mem_write(address, (b'\xca' if far else b'\xc2') + pops.to_bytes(2, 'little') if pops else (b'\xcb' if far else b'\xc3'))
            self.at[address] = (name, count, 4 if far else 2)
        for address in self.at:                             # at the stubs' entries only (a hook on every instruction is slow)
            uc.hook_add(unicorn.UC_HOOK_CODE, self._hook, begin=address, end=address)
        return uc

    def _hook(self, uc, address, size, user):
        if address in self.at:
            name, count, skip = self.at[address]
            sp = uc.reg_read(X.UC_X86_REG_SP)
            words = [int.from_bytes(uc.mem_read(SS_SEG * 16 + sp + skip + 2 * i, 2), 'little') for i in range(count)]      # the lowest address first: the last pushed
            if name == '0702':
                off, seg = words
                base = seg * 16 + off
                n = uc.mem_read(base, 1)[0]
                call = (name, bytes(uc.mem_read(base + 1, n)).decode('latin-1'))
            elif name == '007C':
                off, seg, w = words
                call = (name, w & 0xFF, ('ds', off) if seg == DS_SEG else ('?', seg, off))
            elif name == 'C0A3':
                call = (name, words[2], words[1], words[0])
            elif name == '10B9':
                call = (name,)
            else:
                call = (name, words[0])
            self.calls.append(call)
            queue = self.script.get(name, [])
            uc.reg_write(X.UC_X86_REG_AX, (queue.pop(0) if queue else 0) & 0xFFFF)

    def _tramp(self, seg, far, offset):
        """A place in the segment (free of the listing's bytes) for the instruction that calls the routine and the `hlt` after it."""
        for t in range(0x0800, 0xE000, 0x10):
            base = seg * 16 + t
            if base + 8 <= DS_SEG * 16 and not any(base + i in self.image for i in range(8)):
                return t
        raise RuntimeError('no place')

    def run(self, name, args=(), ds=None, regions=None, frame=bytes(FRAME_LOW + FRAME_HIGH), frame2=bytes(FRAME_LOW + FRAME_HIGH), lst=b'', fill=b'', script=None, max_steps=100000):
        """`args` the words in the order pushed (the frames and the far pointer are implied), `ds` the 64 KiB data segment, `regions` {name: bytes} (REGIONS), `frame`/`frame2` the windows of the two frames,
        `lst` the bytes at the list, `fill` the bytes at the fill region, `script` {stub: [answers]}."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        self.calls, self.script = [], {k: list(v) for k, v in (script or {}).items()}
        uc.mem_write(DS_SEG * 16, bytes(with_pointers(ds)))
        regions = regions or {}
        for key, (seg, size, _, _) in REGIONS.items():
            uc.mem_write(seg * 16, bytes(regions.get(key, b'')).ljust(size, b'\0'))
        uc.mem_write(LIST[0] * 16, bytes(lst).ljust(LIST[1], b'\0'))
        uc.mem_write(FILL[0] * 16, bytes(fill).ljust(FILL[1], b'\0'))
        seg, offset, far, spec = ENTRIES[name]
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes(0x10000))
        uc.mem_write(stack_lo + FRAME - FRAME_LOW, bytes(frame))
        uc.mem_write(stack_lo + FRAME2 - FRAME_LOW, bytes(frame2))
        sp = 0xFFF0
        words, given = [], list(args)
        for kind in spec:
            if kind == 'F':
                words.append(FRAME)
            elif kind == 'F2':
                words.append(FRAME2)
            elif kind == 'Q':
                words += [REGIONS['club'][0], given.pop(0)]
            else:
                words.append(given.pop(0))
        for word in words:
            sp -= 2
            uc.mem_write(stack_lo + sp, (word & 0xFFFF).to_bytes(2, 'little'))
        start = sp
        t0 = self._tramp(seg, far, offset)
        t = seg * 16 + t0
        if far:
            uc.mem_write(t, b'\x9a' + offset.to_bytes(2, 'little') + seg.to_bytes(2, 'little') + b'\xf4')
            end = t + 5
        else:
            rel = (offset - (t0 + 3)) & 0xFFFF
            uc.mem_write(t, b'\xe8' + rel.to_bytes(2, 'little') + b'\xf4')
            end = t + 3
        for reg, v in ((X.UC_X86_REG_SS, SS_SEG), (X.UC_X86_REG_SP, sp), (X.UC_X86_REG_DS, DS_SEG), (X.UC_X86_REG_ES, DS_SEG),
                       (X.UC_X86_REG_CS, seg), (X.UC_X86_REG_BP, 0), (X.UC_X86_REG_AX, 0xBEEF), (X.UC_X86_REG_DX, 0xDEAD)):
            uc.reg_write(reg, v)
        try:
            uc.emu_start(t, end, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        if (uc.reg_read(X.UC_X86_REG_CS), uc.reg_read(X.UC_X86_REG_IP)) != (seg, end - seg * 16):
            return {'error': 'did not return'}
        return {'ax': uc.reg_read(X.UC_X86_REG_AX), 'balanced': uc.reg_read(X.UC_X86_REG_SP) == start + len(words) * 2, 'calls': list(self.calls),
                'frame': bytes(uc.mem_read(stack_lo + FRAME - FRAME_LOW, FRAME_LOW + FRAME_HIGH)), 'frame2': bytes(uc.mem_read(stack_lo + FRAME2 - FRAME_LOW, FRAME_LOW + FRAME_HIGH)),
                'ds': bytearray(uc.mem_read(DS_SEG * 16, DS_SIZE)),
                'regions': {key: bytes(uc.mem_read(seg_ * 16, size)) for key, (seg_, size, _, _) in REGIONS.items()},
                'lst': bytes(uc.mem_read(LIST[0] * 16, LIST[1])), 'fill': bytes(uc.mem_read(FILL[0] * 16, FILL[1]))}
