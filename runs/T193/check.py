#!/usr/bin/env python3
"""T193: the AI's buyer search for a listed player: 06E8:2BA1 with 2B23, and the attempt loop of 06E8:3A1D (F190).

    python3 runs/T193/check.py --check       the listing and tables, then (with .cache) the saved games
    python3 runs/T193/check.py --record      write buyers-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F190 cites are present.
2. The tables (committed, static/1-0-exe/data): the squad capacity DS:A262 (19, 18, 17, 16, 15, 14, 18), the position quota DS:0362
   (3, 3, 5, 3, 3, 4, 4, 3, 3, 4, 3, 3, 4, 4), the attempt table DS:0378 (0, 2), the formation rows DS:9404 (rows 1..26: 13 bytes).
3. The states (private, .cache/saves; rule 14): every player who is in a club's squad (neither club the human one, F179) in
   one game of the lineage and in another club's squad in the next game was bought, by 2BA1 or by a path this task does not
   read. For each, with the buyer's squad as the earlier game had it:
   B1 the buyer has room: `DS:A262[level] >= size` (2C01-2C0C);
   B2 the rating window: `|0xB1 - rank - (p8[4] - 0x50)| < 12` (2C11-2C40; the club's rank byte +0x33, F180);
   B3 the player's position `p8[7]` is one of the 13 bytes of the buyer's formation row (the substring search 2CA8-2CC7);
   B4 the position quota: `DS:0362[p8[7]]` is above the buyer's players of that position (2B23).
   And a random (player, club) pair passes all four in a small fraction (the baseline, a fixed-seed draw): the four are selective.
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t189_check', ROOT / 'runs/T189/check.py')
T189 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T189)
DS, P8, CLUB, GAME, HUMAN = T189.DS, T189.P8, T189.CLUB, T189.GAME, T189.HUMAN
RECORD = HERE / 'buyers-r0001.json'
CAPACITY = [19, 18, 17, 16, 15, 14, 18, 0]
QUOTA = [3, 3, 5, 3, 3, 4, 4, 3, 3, 4, 3, 3, 4, 4]
ATTEMPTS = [0, 2]

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_04.asm', '2BBC', 'push 0xb0'),
    ('seg_06E8_04.asm', '2BBF', 'call far 232A:076D'),
    ('seg_06E8_04.asm', '2BCF', 'cmp ax, word ptr [bp - 4]'),
    ('seg_06E8_04.asm', '2BDA', 'call far 1B55:0E7A'),
    ('seg_06E8_04.asm', '2C01', 'mov al, byte ptr [di - 0x5d9e]'),
    ('seg_06E8_04.asm', '2C08', 'cmp al, byte ptr es:[di + 0x32]'),
    ('seg_06E8_04.asm', '2C0C', 'jae 0x2c11'),
    ('seg_06E8_04.asm', '2C1A', 'sub ax, 0x50'),
    ('seg_06E8_04.asm', '2C29', 'mov al, byte ptr es:[di - 0xb]'),
    ('seg_06E8_04.asm', '2C31', 'mov ax, 0xb1'),
    ('seg_06E8_04.asm', '2C3D', 'cmp ax, 0xc'),
    ('seg_06E8_04.asm', '2C40', 'jl 0x2c45'),
    ('seg_06E8_04.asm', '2C48', 'mov al, byte ptr [di - 0x277b]'),
    ('seg_06E8_04.asm', '2C4E', 'imul di, ax, 0xe'),
    ('seg_06E8_04.asm', '2C51', 'lea ax, [di - 0x6bfc]'),
    ('seg_06E8_04.asm', '2C9D', 'push 0xa'),
    ('seg_06E8_04.asm', '2C9F', 'call far 24BC:0D1C'),
    ('seg_06E8_04.asm', '2CB6', 'call far 26C9:0C6F'),
    ('seg_06E8_04.asm', '2CC0', 'call far 26C9:0BFE'),
    ('seg_06E8_04.asm', '2CD6', 'call 0x2b23'),
    ('seg_06E8_04.asm', '2CE0', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_04.asm', '2B76', 'cmp ax, word ptr [bp + 4]'),
    ('seg_06E8_04.asm', '2B89', 'mov al, byte ptr [di + 0x362]'),
    ('seg_06E8_04.asm', '2B8F', 'cmp ax, word ptr [bp - 6]'),
    ('seg_06E8_04.asm', '2B94', 'jbe 0x2b97'),
    ('seg_06E8_06.asm', '3A66', 'call far 1B55:0E7A'),
    ('seg_06E8_06.asm', '3A74', 'mov word ptr [bp - 0xa], 9'),
    ('seg_06E8_06.asm', '3A7F', 'cmp byte ptr es:[di], 5'),
    ('seg_06E8_06.asm', '3A8B', 'mov al, byte ptr [di + 0x378]'),
    ('seg_06E8_06.asm', '3A9D', 'call 0x2ba1'),
    ('seg_06E8_06.asm', '3AA3', 'inc word ptr [bp - 0xc]'),
    ('seg_06E8_06.asm', '3AB2', 'jb 0x3a94'),
    ('seg_06E8_06.asm', '3ACA', 'call 0x36ea'),
    ('seg_06E8_06.asm', '3AF6', 'call far 1B55:6447'),
    ('seg_06E8_06.asm', '3B05', 'call 0x3576'),
    ('seg_06E8_06.asm', '3B15', 'call 0x2dc6'),
    ('seg_06E8_06.asm', '3B2E', 'mov byte ptr es:[di + 6], al'),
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
    errs = []
    if [DS[0xA262 + i] for i in range(8)] != CAPACITY:
        errs.append('DS:A262')
    if [DS[0x362 + i] for i in range(14)] != QUOTA:
        errs.append('DS:0362')
    if [DS[0x378 + i] for i in range(2)] != ATTEMPTS:
        errs.append('DS:0378')
    for r in range(1, 27):
        if DS[0x9404 + 14 * r] != 13:
            errs.append(f'DS:9404 row {r}')
    return errs


def has_room(level, size, capacity=CAPACITY, strict=False):
    """2C01-2C0C: the buyer's capacity for its level is at least its squad size (`jae`)."""
    return capacity[level] > size if strict else capacity[level] >= size


def in_window(rank, rating, centre=0xB1, width=12, base=0x50):
    """2C11-2C40: `|0xB1 - rank - (rating - 0x50)| < 12`."""
    return abs(centre - rank - (rating - base)) < width


def wanted_position(row, q):
    """2CA8-2CC7: `Pos(chr(q), row)` over the 13 bytes of the buyer's formation row `DS:9404 + 14 row`."""
    return q in bytes(DS[0x9404 + 14 * row + k] for k in range(1, 14))


def quota_free(q, count, quota=QUOTA, strict=True):
    """2B23 (2B89-2B97): `DS:0362[q] > count` of the buyer's players with byte +7 = q."""
    return quota[q] > count if strict else quota[q] >= count


def attempts(human, week):
    """06E8:3A1D (3A66-3AB2): a player of the human club is offered nine times; any other once, twice in the weeks below 5
    (`DS:0378[week < 5]`; the loop is a do-while, so the count is at least one)."""
    if human:
        return 9
    return max(1, ATTEMPTS[1 if week < 5 else 0])


def sha(x):
    return hashlib.sha256(x).hexdigest()


def rec(img, c):
    return img[CLUB + 62 * (c - 1):CLUB + 62 * c]


def squad(img, c):
    r = rec(img, c)
    return [x for x in (r[2 * k] | r[2 * k + 1] << 8 for k in range(20)) if x]


def p8(img, pid):
    return img[P8 + 8 * pid:P8 + 8 * pid + 8]


def formation_row(img, c):
    return T189.club_row(lambda i: p8(img, i), c)


def verdict(img, pid, buyer, **kw):
    """The four predicates for player `pid` and club `buyer` in game `img`."""
    q, rb, sq = p8(img, pid), rec(img, buyer), squad(img, buyer)
    row = formation_row(img, buyer)
    return {
        'B1': has_room(rb[0x37], len(sq), **{k: v for k, v in kw.items() if k in ('capacity', 'strict')}),
        'B2': in_window(rb[0x33], q[4], **{k: v for k, v in kw.items() if k in ('centre', 'width', 'base')}),
        'B3': row is not None and wanted_position(row, q[7]),
        'B4': quota_free(q[7], sum(1 for x in sq if p8(img, x)[7] == q[7]),
                         **{k: v for k, v in kw.items() if k in ('quota',)}),
    }


def transfers(gs):
    """(game, player, seller, buyer) for every player in a non-human squad in a game and in another non-human squad in the next."""
    out = []
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        o0 = {x: c for c in range(1, 177) for x in squad(i0, c)}
        o1 = {x: c for c in range(1, 177) for x in squad(i1, c)}
        for pid, a in o0.items():
            b = o1.get(pid)
            if b and b != a and HUMAN not in (a, b):
                out.append((n0, i0, pid, a, b))
    return out


def survey(found, **kw):
    cnt = {'B1': 0, 'B2': 0, 'B3': 0, 'B4': 0, 'all': 0}
    for n0, i0, pid, a, b in found:
        v = verdict(i0, pid, b, **kw)
        for k, x in v.items():
            cnt[k] += int(bool(x))
        cnt['all'] += int(all(v.values()))
    cnt['n'] = len(found)
    return cnt


def baseline(gs, n=4000, seed=1):
    """Pass rate of all four predicates for random (player, club) pairs of one game (a fixed-seed draw)."""
    n0, img = gs[len(gs) // 2]
    pairs = [(c, x) for c in range(1, 177) if c != HUMAN for x in squad(img, c)]
    rng = random.Random(seed)
    ok = tot = 0
    while tot < n:
        a, pid = rng.choice(pairs)
        b = rng.randrange(1, 177)
        if b in (a, HUMAN):
            continue
        tot += 1
        ok += int(all(verdict(img, pid, b).values()))
    return ok, tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T193 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T193 listing ok: {len(CITED)} cited instructions, the tables')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T193 states skipped: no saves under .cache (rule 14)')
        return
    found = transfers(gs)
    cnt = survey(found)
    if not found or any(cnt[k] != cnt['n'] for k in ('B1', 'B2', 'B3', 'B4', 'all')):
        raise SystemExit(f'T193 FAILED: {cnt}')
    ok, tot = baseline(gs)
    if not 0.04 <= ok / tot <= 0.14:
        raise SystemExit(f'T193 FAILED: baseline {ok}/{tot}')
    print(f'T193 ok: all {cnt["n"]} transfers between computer clubs satisfy B1-B4; a random pair passes all four {ok} of {tot}')
    for label, kw in (('a window of 11', {'width': 11}), ('a window centre one lower', {'centre': 0xB0}),
                      ('a strict room test', {'strict': True})):
        if survey(found, **kw)['all'] == cnt['all']:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T193 ok: 3 changed readings are refused')
    rows = {f'{n0}:{pid}': {'game': sha(i0), 'seller': s, 'buyer': b} for n0, i0, pid, s, b in found}
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T193 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T193', 'counts': cnt, 'baseline': [ok, tot], 'transfers': rows},
                                     indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
