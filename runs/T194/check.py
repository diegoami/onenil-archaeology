#!/usr/bin/env python3
"""T194: the club's best-player records: 1B55:6447 with 6308 (F191).

    python3 runs/T194/check.py --check       the listing, then (with .cache) the saved games
    python3 runs/T194/check.py --record      write records-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F191 cites are present.
2. The states (private, .cache/saves; rule 14): the block [DS:DCC0] holds 46 bytes a club; its three 6-byte entries (pid word,
   value word, name-class byte, position byte) at +0x1C, +0x22 and +0x28 are written by 6308. In the nine season-1 games:
   K1 the entry's name-class byte is `[DS:D7AA] + pid` of its player (6318-6324), every entry;
   K2 its position byte is the player's byte +7 (6341-6348), every entry;
   K3 an entry at +0x1C (the byte +5 record) is never a goalkeeper's (64AF: byte +7 = 0 skips it) and its value is at most 0xFF;
   K4 the three record values (+0x1E, +0x24, +0x2A) never decrease from one game to the next, for any club (the compares
      6475, 64C4, 64EA are strict `>`);
   K5 within the season no entry's player is still in the squad of the club whose entry it is (all of them left: the entries
      are written as a player leaves, 3A1D 3AF6 before the move);
   K6 in the week-0 game of the next season (`new-season`, after the season-end pass 1D4F over every squad): every club has
      the three entries, and its +0x2A value is at least the largest 15-byte word +0 of its squad (176 of 176), the holder
      being, in most clubs, still in the squad (the counts are recorded).
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t189_check', ROOT / 'runs/T189/check.py')
T189 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T189)
P8, GAME = T189.P8, T189.GAME
BLOCK = T189.OFF['[DS:DCC0]']
NAMES = T189.OFF['[DS:D7AA]']
RECORD = HERE / 'records-r0001.json'
SLOTS = (0x1C, 0x22, 0x28)          # the three entries; their values are compared at +0x1E, +0x24, +0x2A

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_10.asm', '644B', 'imul ax, word ptr [bp + 0xc], 0x2e'),
    ('seg_1B55_10.asm', '6455', 'add di, 0xffd2'),
    ('seg_1B55_10.asm', '645F', 'imul ax, word ptr [bp + 0xe], 0xf'),
    ('seg_1B55_10.asm', '6475', 'cmp ax, word ptr es:[di + 0x2a]'),
    ('seg_1B55_10.asm', '6479', 'jbe 0x648d'),
    ('seg_1B55_10.asm', '647B', 'add di, 0x28'),
    ('seg_1B55_10.asm', '648A', 'call 0x6308'),
    ('seg_1B55_10.asm', '64AF', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_10.asm', '64B4', 'jne 0x64b8'),
    ('seg_1B55_10.asm', '64BB', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_10.asm', '64C4', 'cmp ax, word ptr es:[di + 0x1e]'),
    ('seg_1B55_10.asm', '64C8', 'jbe 0x64e0'),
    ('seg_1B55_10.asm', '64CA', 'add di, 0x1c'),
    ('seg_1B55_10.asm', '64DD', 'call 0x6308'),
    ('seg_1B55_10.asm', '64E3', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '64EA', 'cmp ax, word ptr es:[di + 0x24]'),
    ('seg_1B55_10.asm', '64EE', 'jbe 0x6503'),
    ('seg_1B55_10.asm', '64F0', 'add di, 0x22'),
    ('seg_1B55_10.asm', '6500', 'call 0x6308'),
    ('seg_1B55_10.asm', '6318', 'les di, ptr [0xd7aa]'),
    ('seg_1B55_10.asm', '6324', 'mov byte ptr es:[di + 4], al'),
    ('seg_1B55_10.asm', '632B', 'mov word ptr es:[di], ax'),
    ('seg_1B55_10.asm', '6331', 'mov word ptr es:[di + 2], ax'),
    ('seg_1B55_10.asm', '6341', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_10.asm', '6348', 'mov byte ptr es:[di + 5], al'),
    ('seg_06E8_03.asm', '1D85', 'call far 1B55:6447'),
    ('seg_01EF_01.asm', '08EF', 'call far 1B55:6447'),
    ('seg_06E8_06.asm', '3AF6', 'call far 1B55:6447'),
    ('seg_0AB9_16.asm', 'A207', 'call far 1B55:6447'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def improves(candidate, best):
    """6475, 64C4, 64EA: a candidate replaces the entry only when strictly above the record (`jbe` skips an equal one)."""
    return candidate > best


def tracked(p8_rec, p15_rec):
    """6447: the three candidates of one player: (the +0x28 entry: 15-byte word +0, the +0x1C entry: byte +5, only for
    a player whose byte +7 is not 0, the +0x22 entry: 15-byte word +2)."""
    w = lambda o: p15_rec[o] | p15_rec[o + 1] << 8
    return {0x28: w(0), 0x1C: p8_rec[5] if p8_rec[7] else None, 0x22: w(2)}


def entry(img, c, slot):
    r = img[BLOCK + 46 * (c - 1):BLOCK + 46 * c]
    return {'pid': r[slot] | r[slot + 1] << 8, 'value': r[slot + 2] | r[slot + 3] << 8, 'ncl': r[slot + 4], 'pos': r[slot + 5]}


def survey(gs, ncl_shift=0, pos_byte=7, decrease_ok=False):
    """K1-K4 counts."""
    cnt = {'entries': 0, 'k1': 0, 'k2': 0, 'k3_goalkeepers': 0, 'k3_over_255': 0, 'k4_decreases': 0, 'k4_pairs': 0,
           'k5_holders_in_club': 0}
    for n, img in gs:
        sq = squads(img)
        for c in range(1, 177):
            for s in SLOTS:
                e = entry(img, c, s)
                if not e['pid']:
                    continue
                cnt['entries'] += 1
                p8 = img[P8 + 8 * e['pid']:P8 + 8 * e['pid'] + 8]
                cnt['k1'] += int(img[NAMES + e['pid'] + ncl_shift] == e['ncl'])
                cnt['k2'] += int(p8[pos_byte] == e['pos'])
                cnt['k5_holders_in_club'] += int(e['pid'] in sq[c])
                if s == 0x1C:
                    cnt['k3_goalkeepers'] += int(e['pos'] == 0)
                    cnt['k3_over_255'] += int(e['value'] > 0xFF)
    for (n0, a), (n1, b) in zip(gs, gs[1:]):
        for c in range(1, 177):
            for s in SLOTS:
                cnt['k4_pairs'] += 1
                cnt['k4_decreases'] += int(entry(b, c, s)['value'] < entry(a, c, s)['value'])
    return cnt


def squads(img):
    w = lambda b, o: b[o] | b[o + 1] << 8
    return {c: [x for x in (w(img, T189.CLUB + 62 * (c - 1) + 2 * k) for k in range(20)) if x] for c in range(1, 177)}


def season_start(img):
    """K6 counts for the week-0 game of the next season."""
    sq = squads(img)
    cnt = {'clubs_with_three_entries': 0, 'value_at_least_squad_max': 0}
    for s in SLOTS:
        cnt[f'holder_in_squad_{s:#x}'] = 0
    for c in range(1, 177):
        es = [entry(img, c, s) for s in SLOTS]
        cnt['clubs_with_three_entries'] += int(all(e['pid'] for e in es))
        mx = max(img[T189.P15 + 15 * x] | img[T189.P15 + 15 * x + 1] << 8 for x in sq[c])
        cnt['value_at_least_squad_max'] += int(es[2]['value'] >= mx)
        for s, e in zip(SLOTS, es):
            cnt[f'holder_in_squad_{s:#x}'] += int(e['pid'] in sq[c])
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T194 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T194 listing ok: {len(CITED)} cited instructions')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T194 states skipped: no saves under .cache (rule 14)')
        return
    cnt = survey(gs)
    if not cnt['entries'] or cnt['k1'] != cnt['entries'] or cnt['k2'] != cnt['entries'] or cnt['k3_goalkeepers'] \
            or cnt['k3_over_255'] or cnt['k4_decreases'] or cnt['k5_holders_in_club']:
        raise SystemExit(f'T194 FAILED: {cnt}')
    print(f'T194 ok: {cnt["entries"]} entries, name class and position as 6308 writes them; '
          f'no record value falls in {cnt["k4_pairs"]} comparisons')
    ns = T189.SAVES / 'new-season' / 'SAVE1.1-0'
    start = season_start(ns.read_bytes()) if ns.exists() else None
    if start is not None:
        if start['clubs_with_three_entries'] != 176 or start['value_at_least_squad_max'] != 176:
            raise SystemExit(f'T194 FAILED K6: {start}')
        print(f'T194 ok: at the next season\'s start every club has three entries and a value at least its squad\'s largest '
              f'({start})')
    for label, kw in (('a name class of the next player', {'ncl_shift': 1}), ('the position read from byte +6', {'pos_byte': 6}),
                      ('the position read from byte +1', {'pos_byte': 1})):
        if survey(gs, **kw) == cnt:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T194 ok: 3 changed readings are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T194 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T194', 'counts': cnt, 'season_start': start, 'games': {n: sha(img) for n, img in gs}},
                                     indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
