"""T256: the original's path splitter `24BC:14EE`, run as machine code.

The code is not read from the executable (which is never in git): it is rebuilt from the bytes of the committed
listings (`static/1-0-exe/code/seg_24BC_0*.asm`, `seg_26C9_0*.asm`) and the one table it reads from the data
segment (the set at `DS:A4AC`, `static/1-0-exe/data/ds_2864_*.hex`). Unicorn (already in requirements.txt) runs the routine
in 16-bit real mode on a path and a record, and returns what the routine stored: the directory part and the name part.

The addresses are image paragraphs before relocation (the listings' own convention): the linear address of `SEG:OFF`
is `SEG * 16 + OFF`, and the far calls inside the listing (`call far 26C9:0B6D`) hold the same paragraphs, so the code
runs where the listing puts it.
"""
import ast
import re
from pathlib import Path

import unicorn
from unicorn import x86_const as X

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / 'static/1-0-exe/code'
DATA = ROOT / 'static/1-0-exe/data'
DS_SEG = 0x2864        # the data segment's paragraph (the data listing's header: image offsets 28640..)
SS_SEG = 0x9000
SENTINEL_SEG = 0xF000  # the return address of the far call: a `hlt` there ends the run
ENTRY = (0x24BC, 0x14EE)
PATH = 0xC000          # where the test puts the path string (a Pascal string at DS:C000)
RECORD = 0xD6EC        # the game's path record (F242)
CWD = 0xE080           # DS:E080, the current directory with its drive and trailing '\' (141F, 1EEE)
DEFAULT_NAME = 0xE0C5  # DS:E0C5, the default name `*.*` (1EEE: 1F46-1F52)
SET_AT = 0xA4AC        # the set of characters a file name may hold (32 bytes)
EXT_AT = 0xA3F2        # the default extension: a string, length 0 in the image

_INSTR = re.compile(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)')
_DB = re.compile(r'^([0-9A-F]{4}) +db ((?:[0-9A-F]{2} ?)+)')
_PSTR = re.compile(r"^([0-9A-F]{4}) +pstr (.*)$")      # the generator writes the string with `%r` (tools/static/listing.py): single quotes, or double quotes when it holds an apostrophe (T516)


def listing_bytes(seg, parts):
    """{linear address: byte} of a code segment from its listing files (instructions, `db` lines, `pstr` lines)."""
    out = {}
    for part in parts:
        for line in (CODE / part).read_text().splitlines():
            if line.startswith(';') or not line.strip():
                continue
            m = _INSTR.match(line)
            if m:
                data = bytes.fromhex(m.group(2))
            else:
                m = _DB.match(line)
                if m:
                    data = bytes.fromhex(m.group(2).replace(' ', ''))
                else:
                    m = _PSTR.match(line)
                    if not m:
                        continue
                    text = ast.literal_eval(m.group(2)).encode('latin-1')
                    data = bytes([len(text)]) + text
            base = seg * 16 + int(m.group(1), 16)
            for i, b in enumerate(data):
                out[base + i] = b
    return out


def data_bytes(lo, hi):
    """The data segment's initialised bytes `lo` .. `hi - 1` from the hex listings ('*' repeats the row above)."""
    rows = {}
    for path in sorted(DATA.glob('ds_2864_*.hex')):
        prev = None
        pending = False
        for line in path.read_text().splitlines():
            if line.startswith(';') or not line.strip():
                continue
            if line.startswith('*'):
                pending = True
                continue
            m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} ){32})', line)
            if not m:
                continue
            addr = int(m.group(1), 16)
            row = bytes.fromhex(m.group(2))
            if pending and prev is not None:
                for a in range(prev[0] + 32, addr, 32):
                    rows[a] = prev[1]
            pending = False
            rows[addr] = row
            prev = (addr, row)
    out = bytearray()
    for a in range(lo, hi):
        row = rows.get(a & ~31)
        out.append(row[a & 31] if row else 0)
    return bytes(out)


_IMAGE = {}


def image():
    if not _IMAGE:
        _IMAGE.update(listing_bytes(0x24BC, [f'seg_24BC_0{i}.asm' for i in range(1, 5)]))
        _IMAGE.update(listing_bytes(0x26C9, [f'seg_26C9_0{i}.asm' for i in range(1, 4)]))
        _IMAGE['set'] = data_bytes(SET_AT, SET_AT + 32)
    return _IMAGE


def pstr(text, size=0):
    raw = text.encode('latin-1')
    return bytes([len(raw)]) + raw + bytes(max(0, size - len(raw) - 1))


class Splitter:
    """One emulator holding the listing's code and the data segment; `split` runs the routine on a path."""

    def __init__(self, cwd='C:\\ONENIL\\', fill=0, ext='', set_bytes=None):
        self.cwd, self.fill, self.ext = cwd, fill, ext
        self.uc = None
        img = image()
        self.set_bytes = set_bytes if set_bytes is not None else img['set']
        addrs = sorted(a for a in img if a != 'set')
        self.runs = []      # contiguous runs of the listing's bytes: (linear address, bytes)
        for a in addrs:
            if self.runs and self.runs[-1][0] + len(self.runs[-1][1]) == a:
                self.runs[-1][1].append(img[a])
            else:
                self.runs.append((a, bytearray([img[a]])))

    def _build(self):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        uc.mem_map(0, 0x100000)
        for a, run in self.runs:
            uc.mem_write(a, bytes(run))
        uc.mem_write(SENTINEL_SEG * 16, b'\xf4')
        uc.mem_write(DS_SEG * 16 + SET_AT, self.set_bytes)
        uc.mem_write(DS_SEG * 16 + EXT_AT, pstr(self.ext, 13))
        uc.mem_write(DS_SEG * 16 + CWD, pstr(self.cwd, 0x45))
        uc.mem_write(DS_SEG * 16 + DEFAULT_NAME, pstr('*.*', 13))
        return uc

    def split(self, path, max_steps=300000):
        """Run the routine on `path` (one emulator per Splitter, its variable memory rewritten each time)."""
        if self.uc is None:
            self.uc = self._build()
        uc = self.uc
        ds = DS_SEG * 16
        uc.mem_write(ds + PATH, pstr(path, 256))
        uc.mem_write(ds + RECORD, bytes([0xEE]) * 0x52)
        stack_lo = SS_SEG * 16
        uc.mem_write(stack_lo, bytes([self.fill]) * 0x10000)      # the routine's frame reads the stale bytes of a string's tail
        sp = 0xFFF0
        # the pushes of a caller: the path (segment, offset), the record (segment, offset), then the far return address
        for w in (DS_SEG, PATH, DS_SEG, RECORD, SENTINEL_SEG, 0):
            sp -= 2
            uc.mem_write(stack_lo + sp, w.to_bytes(2, 'little'))
        uc.reg_write(X.UC_X86_REG_SS, SS_SEG)
        uc.reg_write(X.UC_X86_REG_SP, sp)
        uc.reg_write(X.UC_X86_REG_DS, DS_SEG)
        uc.reg_write(X.UC_X86_REG_ES, DS_SEG)
        uc.reg_write(X.UC_X86_REG_CS, ENTRY[0])
        uc.reg_write(X.UC_X86_REG_BP, 0)
        try:
            uc.emu_start(ENTRY[0] * 16 + ENTRY[1], SENTINEL_SEG * 16, count=max_steps)
        except unicorn.UcError as e:
            return {'error': str(e)}
        ip = uc.reg_read(X.UC_X86_REG_IP)
        cs = uc.reg_read(X.UC_X86_REG_CS)
        if (cs, ip) != (SENTINEL_SEG, 0):
            return {'error': 'did not return', 'at': f'{cs:04X}:{ip:04X}'}
        rec = bytes(uc.mem_read(ds + RECORD, 0x52))
        d_len = rec[0]
        n_len = rec[0x45]
        return {
            'dir': rec[1:1 + d_len].decode('latin-1'),
            'name': rec[0x46:0x46 + n_len].decode('latin-1'),
            'dir_len': d_len, 'name_len': n_len,
            'sp_after': uc.reg_read(X.UC_X86_REG_SP),
        }
