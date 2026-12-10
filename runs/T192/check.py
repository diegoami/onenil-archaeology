#!/usr/bin/env python3
"""T192: when a squad slot is refilled or closed: 06E8:2DC6 with 2D45 and 1B55:5C6E (F189).

    python3 runs/T192/check.py --check       the listing and tables, then (with .cache) the saved games
    python3 runs/T192/check.py --record      write leave-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F189 cites are present.
2. The tables (committed, static/1-0-exe/data): the keeper quota DS:0370 by club level (2, 2, 1, 1, 1, 1, 2, 0).
3. The states (private, .cache/saves; rule 14): in every pair of consecutive games of the lineage (the nine season-1 saves, by
   week), a club other than the human one (F179) that lost exactly one id and gained at most one is a leave. The decision is
   `refill(size, leaver +6, keepers left, level)`; a refill makes a new id (F188), a shrink does not and takes the squad down
   by one. Counts, not a replay: the weekly pass reorders squads, so the slot order is not compared.
   L1 every predicted shrink creates no new id (all of them);
   L2 every predicted shrink without an arrival takes the squad size down by one;
   L3 a predicted refill creates a new id in all but the listed exception(s);
   L4 every club but the human one has its ids in the first `size` slots (the human club's own squad has holes).
   The survey discriminates the quota table and a bound of 16 (they change the counts); it does not discriminate the bound
   13 or 15, nor the leaver's byte +6 against +7 (no leaver in the saves has them different, and no squad is below 14): those
   rest on the listing and the unit tests.
Records hold digests and counts (rule 14).
"""
import argparse
import collections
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
DS, P8, CLUB, GAME, HUMAN = T189.DS, T189.P8, T189.CLUB, T189.GAME, T189.HUMAN
RECORD = HERE / 'leave-r0001.json'
QUOTA = [2, 2, 1, 1, 1, 1, 2, 0]

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_05.asm', '2D5F', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_05.asm', '2D76', 'cmp word ptr es:[di - 2], 0'),
    ('seg_06E8_05.asm', '2D94', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_06E8_05.asm', '2D9E', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_06E8_05.asm', '2DA7', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_06E8_05.asm', '2DAE', 'mov al, byte ptr [di + 0x370]'),
    ('seg_06E8_05.asm', '2DB4', 'cmp ax, word ptr [bp - 6]'),
    ('seg_06E8_05.asm', '2DB9', 'jbe 0x2dbc'),
    ('seg_06E8_05.asm', '2DE3', 'call far 1B55:5C6E'),
    ('seg_06E8_05.asm', '2DF7', 'mov word ptr es:[di - 2], ax'),
    ('seg_06E8_05.asm', '2DFE', 'cmp byte ptr es:[di + 0x32], 0xe'),
    ('seg_06E8_05.asm', '2E03', 'jb 0x2e22'),
    ('seg_06E8_05.asm', '2E11', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_06E8_05.asm', '2E16', 'jne 0x2e43'),
    ('seg_06E8_05.asm', '2E1B', 'call 0x2d45'),
    ('seg_06E8_05.asm', '2E20', 'je 0x2e43'),
    ('seg_06E8_05.asm', '2E3B', 'call far 1B55:6170'),
    ('seg_06E8_05.asm', '2E43', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_06E8_05.asm', '2E47', 'jbe 0x2e52'),
    ('seg_06E8_05.asm', '2E5B', 'call far 24BC:0222'),
    ('seg_06E8_05.asm', '2E9E', 'mov byte ptr [di - 0x2f8a], dl'),
    ('seg_06E8_05.asm', '2EB2', 'call far 0AB9:9882'),
    ('seg_06E8_05.asm', '2EBA', 'cmp word ptr [bp - 4], 0'),
    ('seg_06E8_05.asm', '2EE6', 'cmp word ptr es:[di - 2], 0'),
    ('seg_06E8_05.asm', '2F22', 'mov byte ptr es:[di + 6], dl'),
    ('seg_06E8_05.asm', '2F48', 'call far 24BC:0203'),
    ('seg_06E8_05.asm', '2F4D', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_06E8_05.asm', '2F5F', 'jbe 0x2f93'),
    ('seg_06E8_05.asm', '2F8E', 'call far 24BC:01C2'),
    ('seg_06E8_05.asm', '2FA2', 'mov word ptr es:[di - 2], ax'),
    ('seg_06E8_05.asm', '2FA9', 'dec byte ptr es:[di + 0x32]'),
    ('seg_1B55_09.asm', '5C8F', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_1B55_09.asm', '5C9C', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_1B55_09.asm', '5CA5', 'leave'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [] if [DS[0x370 + i] for i in range(8)] == QUOTA else ['DS:0370']


def keeper_need(level, keepers, quota=QUOTA):
    """06E8:2D45: true when the club's quota for its level is above the keepers counted (2D94: byte +7 = 0)."""
    return quota[level] > keepers


def refill(size, leaver_p6, keepers, level, bound=14, quota=QUOTA):
    """06E8:2DC6 (2DFE-2E22): `size` is the squad size before the leave (rec[0x32]), `keepers` those left in the squad (the
    leaver's word is already zero, 2DF7). A squad below `bound` is always refilled; at or above it a player whose byte +6 is not
    0 is not, and a goalkeeper is when the club needs one."""
    if size < bound:
        return True
    if leaver_p6 != 0:
        return False
    return keeper_need(level, keepers, quota)


def close(words, size, slot, picked=None):
    """06E8:2DC6 2E43-2FA9, the shrink: `words` are the 20 id words (index 0 is slot 1), `slot` (1-based) the leaver's, `picked`
    what 0AB9:9882 returns (0 or None: the last non-empty slot from 12 up). Returns (words, size, promoted slot or None), the
    promoted player inheriting the leaver's byte +6 (2F22). A starter (slot <= 11) is replaced by a player of slot 12 or more."""
    w = list(words)
    w[slot - 1] = 0
    promoted = None
    if slot > 11:
        p = slot
    else:
        p = picked or 0
        if p == 0:
            for k in range(12, size + 1):
                if w[k - 1]:
                    p = k
        if p == 0:
            raise ValueError('no substitute: the original reads the word before the record')
        promoted = p
        w[slot - 1], w[p - 1] = w[p - 1], w[slot - 1]
    if p > 11 and size > p:
        w[p - 1:size - 1] = w[p:size]
    w[size - 1] = 0
    return w, size - 1, promoted


def compacted(words, size):
    return all(words[:size]) and not any(words[size:])


def sha(x):
    return hashlib.sha256(x).hexdigest()


def words(img, c):
    rc = img[CLUB + 62 * (c - 1):CLUB + 62 * c]
    return rc, [rc[2 * k] | rc[2 * k + 1] << 8 for k in range(20)]


def p8(img, pid):
    return img[P8 + 8 * pid:P8 + 8 * pid + 8]


def survey(gs, leaver_byte=6, keeper_byte=7, bound=14, quota=QUOTA):
    """Counts and the exceptions over the consecutive pairs of games."""
    cnt = collections.Counter()
    exceptions = []
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        before = set()
        for c in range(1, 177):
            before.update(x for x in words(i0, c)[1] if x)
        for c in range(1, 177):
            if c == HUMAN:
                continue
            ra, wa = words(i0, c)
            rb, wb = words(i1, c)
            ia, ib = [x for x in wa if x], [x for x in wb if x]
            left = [x for x in ia if x not in ib]
            arr = [x for x in ib if x not in ia]
            if len(left) != 1 or len(arr) > 1:
                continue
            lv = left[0]
            keepers = sum(1 for x in ia if x != lv and p8(i0, x)[keeper_byte] == 0)
            predicted = refill(len(ia), p8(i0, lv)[leaver_byte], keepers, ra[0x37], bound, quota)
            new = [x for x in arr if x not in before]
            if predicted:
                cnt['refill'] += 1
                if new and len(ib) == len(ia):
                    cnt['refill_new_id'] += 1
                else:
                    exceptions.append(f'{n1}:{c}')
            else:
                cnt['shrink'] += 1
                if not new:
                    cnt['shrink_no_new_id'] += 1
                if not arr and len(ib) == len(ia) - 1:
                    cnt['shrink_size_down'] += 1
                if not arr:
                    cnt['shrink_no_arrival'] += 1
    return dict(cnt), exceptions


def compaction(gs):
    """(clubs checked, clubs whose ids are not in the first `size` slots - the human club only)."""
    n, bad = 0, set()
    for _, img in gs:
        for c in range(1, 177):
            rc, w = words(img, c)
            n += 1
            if not compacted(w, rc[0x32]):
                bad.add(c)
    return n, sorted(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T192 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T192 listing ok: {len(CITED)} cited instructions, the table')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T192 states skipped: no saves under .cache (rule 14)')
        return
    cnt, exc = survey(gs)
    if cnt.get('shrink', 0) != cnt.get('shrink_no_new_id', -1):
        raise SystemExit(f'T192 FAILED L1: {cnt}')
    if cnt.get('shrink_no_arrival', 0) != cnt.get('shrink_size_down', -1) or not cnt.get('shrink_no_arrival'):
        raise SystemExit(f'T192 FAILED L2: {cnt}')
    if cnt.get('refill', 0) - cnt.get('refill_new_id', 0) != len(exc) or len(exc) > 1 or not cnt.get('refill_new_id'):
        raise SystemExit(f'T192 FAILED L3: {cnt} {exc}')
    n, bad = compaction(gs)
    if bad != [HUMAN]:
        raise SystemExit(f'T192 FAILED L4: clubs {bad}')
    print(f'T192 ok: {cnt["shrink"]} shrinks make no new id ({cnt["shrink_size_down"]} take the squad down by one); '
          f'{cnt["refill_new_id"]} of {cnt["refill"]} refills make a new id (exception {exc}); '
          f'{n} club states, only club {HUMAN} not compacted')
    for label, kw in (('a bound of 16', {'bound': 16}), ('a quota of zeros', {'quota': [0] * 8}),
                      ('a quota of twos', {'quota': [2] * 8}), ('a quota one higher', {'quota': [x + 1 for x in QUOTA]})):
        if survey(gs, **kw)[0] == cnt:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T192 ok: 4 changed readings change the counts')
    rec = {'counts': cnt, 'exceptions': exc, 'club_states': n, 'not_compacted': bad,
           'games': {nm: sha(img) for nm, img in gs}}
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T192 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T192', **rec}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
