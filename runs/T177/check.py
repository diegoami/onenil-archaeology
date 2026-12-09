#!/usr/bin/env python3
"""T177: where F171's stray decrement lands (F176).

    python3 runs/T177/check.py --check       the listing's layout and arithmetic, then (with .cache) the
                                             week-56 and week-0 saves of the season end
    python3 runs/T177/check.py --record      write stray-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F176 cites are present, and the allocation
   sequence of routine 2317:0000 is read from it (each `mov di, <pointer>; push <size>; call 24BC:1485`).
   The heap manager (26C9) hands out 8-byte-granular blocks one after another from the heap top.
2. The arithmetic: the heap's pointers are flat (26C9:03D6-03DB: add al, 0xf0 / adc dx, 0 / and al, 0xf keep
   the offset below 16 and carry the paragraphs into the segment), so with 8-byte blocks the offset of
   [DS:D7C2] is 0 or 8, and `dec byte ptr es:[di - 0xc]` wraps at 64 KB: it writes 0x10000 - 12 bytes
   past the first byte of the [DS:D7C2] block, whatever di is.
3. The states (private, .cache): the shipped week-56 save (post-league30) and the week-0 save
   (new-season) around the human club's retirement at the season end: in the staff table [DS:DCC8]
   (a saved block, R42), the only byte other than +2 that differs is the predicted one, lowered by 1.
Records hold digests and decoded values (rule 14).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'stray-r0001.json'
SAVES = ROOT / '.cache/saves'
R42, R42_SIZE = 154635, 4004                     # tools/data/save.py: [DS:DCC8], 1001 x 4 bytes
SOURCE, TARGET = 'post-league30', 'new-season'   # the season end of the T61 session
STRAY = 'D7C2'                                   # the pointer whose block the decrement is relative to
WRAP = 0x10000 - 0xC                             # 65,524: the wrapped offset of di - 0xc, from the block's first byte

CITED = [   # (file under static/1-0-exe/code, the listing's line)
    ('seg_06E8_05.asm', '32C1  C4 7E F4        les di, ptr [bp - 0xc]'),
    ('seg_06E8_05.asm', '32C4  26 8A 05        mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '32C9  6B C0 3E        imul ax, ax, 0x3e'),
    ('seg_06E8_05.asm', '32CC  C4 3E C2 D7     les di, ptr [0xd7c2]'),
    ('seg_06E8_05.asm', '32D2  26 FE 4D F4     dec byte ptr es:[di - 0xc]'),
    ('seg_26C9_01.asm', '04DC  05 07 00        add ax, 7'),
    ('seg_26C9_01.asm', '04E9  25 08 00        and ax, 8'),
    ('seg_26C9_01.asm', '03D2  03 C7           add ax, di'),
    ('seg_26C9_01.asm', '03D6  04 F0           add al, 0xf0'),
    ('seg_26C9_01.asm', '03D8  83 D2 00        adc dx, 0'),
    ('seg_26C9_01.asm', '03DB  24 0F           and al, 0xf'),
    ('seg_26C9_01.asm', '03F1  A3 F8 A4        mov word ptr [0xa4f8], ax'),
    ('seg_24BC_03.asm', '14BE  9A 8A 02 C9 26  call far 26C9:028A'),
]
LINE = re.compile(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$')


def listing(name):
    out = {}
    for ln in (CODE / name).read_text().splitlines():
        m = LINE.match(ln)
        if m:
            out[m.group(1)] = m.group(3)
    return out


def listing_errors():
    errs = []
    for name, line in CITED:
        want = LINE.match(line)
        if not want or listing(name).get(want.group(1)) != want.group(3):
            errs.append(f'{name}: {line}')
    return errs


def allocations():
    """[(pointer address, size)] in the order routine 2317:0000 allocates them."""
    out, ptr, size = [], None, None
    for ln in (CODE / 'seg_2317_01.asm').read_text().splitlines():
        m = LINE.match(ln)
        if not m:
            continue
        text = m.group(3)
        if text.startswith('mov di, 0x'):
            ptr = text.split()[-1][2:].upper()
        elif re.fullmatch(r'push (0x[0-9a-f]+|\d+)', text):
            size = int(text.split()[1], 0)
        elif text == 'call far 24BC:1485':
            out.append((ptr, size))
    return out


def rounded(size):
    return (size + 7) & ~7                         # 26C9:04DC: 8-byte granularity


def landing(allocs=None, base=STRAY, wrap=WRAP):
    """(pointer name, byte offset into its block) of the byte `wrap` bytes after the first byte of `base`."""
    allocs = allocs or allocations()
    start = {}
    pos = 0
    for ptr, size in allocs:
        start[ptr] = (pos, size)
        pos += rounded(size)
    target = start[base][0] + wrap
    for ptr, (s, size) in start.items():
        if s <= target < s + size:
            return ptr, target - s
    return None, target


def sha(b):
    return hashlib.sha256(b).hexdigest()


def staff_diff(a, b, entry_size=4):
    """[(entry, byte, before, after)] over [DS:DCC8], the bytes other than +2 (the ratings)."""
    A, B = a[R42:R42 + R42_SIZE], b[R42:R42 + R42_SIZE]
    return [(i // entry_size, i % entry_size, A[i], B[i]) for i in range(R42_SIZE)
            if A[i] != B[i] and i % entry_size != 2]


def holds(sb, tb, off):
    """The staff table's only byte other than +2 that changed is the one at `off` of the block, lowered by 1."""
    entry, byte = divmod(off, 4)
    return staff_diff(sb, tb) == [(entry, byte, sb[R42 + off], sb[R42 + off] - 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T177 FAILED (listing):\n  ' + '\n  '.join(errs))
    allocs = allocations()
    ptr, off = landing(allocs)
    entry, byte = divmod(off, 4)
    assert ptr == 'DCC8' and off == 1260 and (entry, byte) == (315, 0), (ptr, off)
    assert landing(allocs, wrap=WRAP + 4) == (ptr, off + 4)     # one entry further names the next cell
    print(f'T177 listing ok: {len(CITED)} cited instructions, {len(allocs)} allocations; the stray decrement '
          f'lands in the [DS:{ptr}] block, {off} bytes in: entry {entry}, byte +{byte}')
    src, dst = SAVES / SOURCE / 'SAVE1.1-0', SAVES / TARGET / 'SAVE1.1-0'
    if not (src.exists() and dst.exists()):
        print('T177 states skipped: no season-end saves under .cache (rule 14)')
        return
    sb, tb = src.read_bytes(), dst.read_bytes()
    diff = staff_diff(sb, tb)
    if not holds(sb, tb, off):
        raise SystemExit(f'T177 FAILED: the staff table bytes other than +2 differ as {diff}, '
                         f'not by 1 at entry {entry} byte +{byte}')
    for wrong in (off + 4, off - 4, off + 1):       # mutation: a neighbouring cell must be refused
        if holds(sb, tb, wrong):
            raise SystemExit(f'mutation NOT refused: offset {wrong}')
    row = {'source': SOURCE, 'source_sha256': sha(sb), 'target': TARGET, 'target_sha256': sha(tb),
           'block': 'DCC8', 'entry': entry, 'byte': byte, 'before': diff[0][2], 'after': diff[0][3],
           'differing_bytes_other_than_2': len(diff)}
    print(f'T177 ok: {SOURCE} -> {TARGET}: staff entry {entry} byte +{byte} {row["before"]} -> {row["after"]}, '
          f'the only byte of the table other than the ratings that changed')
    if RECORD.exists():
        rec = json.loads(RECORD.read_text())
        if {k: rec[k] for k in ('source_sha256', 'target_sha256', 'entry', 'byte', 'before', 'after')} != \
                {k: row[k] for k in ('source_sha256', 'target_sha256', 'entry', 'byte', 'before', 'after')}:
            raise SystemExit('T177 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T177', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
