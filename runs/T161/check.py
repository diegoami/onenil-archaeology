#!/usr/bin/env python3
"""T161: the substitution rule - how many, for whom, where it is enforced (F161).

    python3 runs/T161/check.py --check       the listing's rule and the sessions' screens
    python3 runs/T161/check.py --mutation    the alternative rules must be refused
    python3 runs/T161/check.py --record      write subs-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/, both editions): the instructions F161 cites are present
   byte for byte, and the allowance table DS:0D58 holds 09 02.
2. The rule F161 reads from them: a match whose calendar kind is 1, 2 or 9 (D6DD = 0) allows
   table[0] substitutions; any other allows table[1] outfield substitutions plus one goalkeeper
   substitution, so the screen's "Remaining subs" starts at table[D6DD] + D6DD.
3. The committed sessions: every pre-match/bench screen showing "Remaining subs N" with its
   match header. A friendly never shows more than the rule's friendly start and a competitive
   match never more than its start, and both starts are shown. Needs no .cache and no lock.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = HERE / 'subs-r0001.json'
REMAINING = re.compile(r'Remaining subs *(\d+)')
HEADER = re.compile(r'^│(League match|Friendly|Testimonial|League Cup|FA Cup|Eurpn Cup|Cup Win|UEFA Cup)'
                    r'[^│]*│', re.M)

# (edition, file, address, the listing's line from the address on): F161's citations
LISTING = {
    '96': ('static/1-0-exe/code', 'static/1-0-exe/data/ds_2864_01.hex'),
    '95': ('static/1-095-exe/code', 'static/1-095-exe/data/ds_2854_01.hex'),
}
CITED = [   # (96 file, 96 line, 95 file, 95 line): the bytes and the instruction
    ('seg_0AB9_21.asm', 'E622  26 80 3D 01     cmp byte ptr es:[di], 1', 'seg_0AB5_21.asm', 'E61C  26 80 3D 01     cmp byte ptr es:[di], 1'),
    ('seg_0AB9_21.asm', 'E628  26 80 3D 02     cmp byte ptr es:[di], 2', 'seg_0AB5_21.asm', 'E622  26 80 3D 02     cmp byte ptr es:[di], 2'),
    ('seg_0AB9_21.asm', 'E62E  26 80 3D 09     cmp byte ptr es:[di], 9', 'seg_0AB5_21.asm', 'E628  26 80 3D 09     cmp byte ptr es:[di], 9'),
    ('seg_0AB9_21.asm', 'E63A  A2 DD D6        mov byte ptr [0xd6dd], al', 'seg_0AB5_21.asm', 'E634  A2 DD D6        mov byte ptr [0xd6dd], al'),
    ('seg_0AB9_14.asm', '87F1  8A 95 58 0D     mov dl, byte ptr [di + 0xd58]', 'seg_0AB5_14.asm', '87F1  8A 95 58 0D     mov dl, byte ptr [di + 0xd58]'),
    ('seg_0AB9_14.asm', '87FB  88 95 E0 D6     mov byte ptr [di - 0x2920], dl', 'seg_0AB5_14.asm', '87FB  88 95 E0 D6     mov byte ptr [di - 0x2920], dl'),
    ('seg_0AB9_14.asm', '8805  C6 85 DE D6 00  mov byte ptr [di - 0x2922], 0', 'seg_0AB5_14.asm', '8805  C6 85 DE D6 00  mov byte ptr [di - 0x2922], 0'),
    ('seg_1B55_07.asm', '4763  8A 85 DE D6     mov al, byte ptr [di - 0x2922]', None, None),
    ('seg_1B55_07.asm', '476B  A0 DD D6        mov al, byte ptr [0xd6dd]', None, None),
    ('seg_1B55_07.asm', '4778  8A 85 E0 D6     mov al, byte ptr [di - 0x2920]', None, None),
    ('seg_1B55_07.asm', '4780  2B C1           sub ax, cx', None, None),
    ('seg_0AB9_17.asm', 'B021  26 80 7D 07 00  cmp byte ptr es:[di + 7], 0', None, None),
    ('seg_0AB9_17.asm', 'B028  80 3E DD D6 00  cmp byte ptr [0xd6dd], 0', None, None),
    ('seg_0AB9_17.asm', 'B035  80 BD DE D6 00  cmp byte ptr [di - 0x2922], 0', None, None),
    ('seg_0AB9_17.asm', 'B042  C6 85 DE D6 01  mov byte ptr [di - 0x2922], 1', None, None),
    ('seg_0AB9_17.asm', 'B04F  FE 8D E0 D6     dec byte ptr [di - 0x2920]', None, None),
    ('seg_0AB9_19.asm', 'CCF9  9A 59 47 55 1B  call far 1B55:4759', None, None),
    ('seg_0AB9_19.asm', 'CD04  BF 7C CB        mov di, 0xcb7c', None, None),
    ('seg_0AB9_19.asm', 'C8A7  80 BD E0 D6 00  cmp byte ptr [di - 0x2920], 0', None, None),
    ('seg_0AB9_19.asm', 'C8CB  26 80 7D 06 00  cmp byte ptr es:[di + 6], 0', None, None),
    ('seg_0AB9_19.asm', 'C8D9  BF E3 C7        mov di, 0xc7e3', None, None),
]
STRINGS = [('seg_0AB9_19.asm', "C7E3                  pstr 'Your final substitute must be a goalkeeper'"),
           ('seg_0AB9_19.asm', "CB7C                  pstr 'NO MORE SUBS  '")]


def table(edition):
    """DS:0D58 and 0D59: the allowance by D6DD, from the committed data dump."""
    for line in (ROOT / LISTING[edition][1]).read_text().splitlines():
        if line.startswith('0D40  '):
            b = [int(x, 16) for x in line[6:6 + 32 * 3].split()]
            return b[0x18], b[0x19]
    raise SystemExit(f'T161 FAILED: no DS:0D40 row in the {edition} data dump')


def listing_errors():
    """The cited lines in 96 (and, where F161 names one, in 95's segment file at the same offset)."""
    errs = []
    wanted = [('96', f96, l96) for f96, l96, _, _ in CITED] + [('96', f, s) for f, s in STRINGS] + \
             [('95', f95, l95) for _, _, f95, l95 in CITED if f95]
    for edition, name, line in wanted:
        p = ROOT / LISTING[edition][0] / name
        if not p.exists() or line not in p.read_text():
            errs.append(f'{edition} {name}: {line}')
    for edition in LISTING:
        if table(edition) != (9, 2):
            errs.append(f'{edition} DS:0D58 holds {table(edition)}, not (9, 2)')
    return errs


def screens():
    """(kind, remaining) for every committed session step that shows both."""
    out = []
    for p in sorted(ROOT.glob('runs/*/session-r*/step-*.json')):
        try:
            text = json.loads(p.read_text()).get('text', '')
        except (ValueError, UnicodeDecodeError):
            continue
        m, h = REMAINING.search(text), HEADER.search(text)
        if m and h:
            out.append(('/'.join(p.relative_to(ROOT).parts[1:3]), h.group(1), int(m.group(1))))
    return out


def start(kind, tab, keeper_slot=True):
    """The rule: the first 'Remaining subs' of a match of this kind."""
    friendly = kind in ('Friendly', 'Testimonial')         # calendar kinds 1, 2 and 9: D6DD = 0
    d6dd = 0 if friendly else 1
    return tab[d6dd] + (d6dd if keeper_slot else 0)


def screen_errors(seen, tab, keeper_slot=True):
    errs, shown = [], set()
    for task, kind, n in seen:
        s = start(kind, tab, keeper_slot)
        if n > s:
            errs.append(f'{task}: {kind} shows Remaining subs {n} > {s}')
        if n == s:
            shown.add('friendly' if kind == 'Friendly' else 'competitive')
    for k in ('friendly', 'competitive'):
        if k not in shown:
            errs.append(f'no {k} match shows its starting allowance')
    return errs


def summary(seen):
    c = Counter((kind, n) for _, kind, n in seen)
    return {'screens': len(seen), 'sessions': len({t for t, _, _ in seen}),
            'by_kind': {k: {str(n): c[(k, n)] for n in sorted({n for kk, n in c if kk == k})}
                        for k in sorted({k for k, _ in c})}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    seen = screens()
    if a.check or a.record:
        errs = listing_errors() + screen_errors(seen, table('96'))
        if errs:
            raise SystemExit('T161 FAILED:\n  ' + '\n  '.join(errs[:20]))
        got = summary(seen)
        if RECORD.exists() and json.loads(RECORD.read_text())['sessions_summary'] != got:
            raise SystemExit('T161 FAILED: the committed sessions no longer give the record\'s summary')
        print(f'T161 ok: {len(CITED)} cited instructions in 96 (the 95 table and D6DD writer too); '
              f'DS:0D58 = {table("96")}; {got["screens"]} screens in {got["sessions"]} sessions within '
              f'the rule (friendly start {start("Friendly", table("96"))}, competitive '
              f'{start("League match", table("96"))}, both shown)')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T161', 'table_96': table('96'), 'table_95': table('95'),
                                      'sessions_summary': summary(seen)}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if a.mutation:
        for name, tab, slot in (('one allowance for every match (2, 2)', (2, 2), True),
                                ('no goalkeeper slot', table('96'), False),
                                ('a larger competitive allowance (9, 3)', (9, 3), True),
                                ('a smaller friendly allowance (7, 2)', (7, 2), True)):
            errs = screen_errors(seen, tab, slot)
            if not errs:
                raise SystemExit(f'mutation NOT refused: {name}')
            print(f'mutation refused ({name}): {errs[0]}')


if __name__ == '__main__':
    main()
