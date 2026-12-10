#!/usr/bin/env python3
"""T196: the computer clubs' weekly contract pass and market list: 01EF:01B2 with 7B63 (F193).

    python3 runs/T196/check.py --check       the listing, then (with .cache) the saved games
    python3 runs/T196/check.py --record      write contracts-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F193 cites are present.
2. The states (private, .cache/saves; rule 14): in each pair of consecutive games of the nine season-1 lineage, for the players of
   the computer clubs (not 130, F179) who are in the same club in both, with `a` the earlier and `b` the later 15-byte byte +0xC
   and `g` the weeks between:
   C1 `a > g`: `b = a - g` (the weekly decrement, 0348), every such player;
   C2 `0 < a <= g` (the contract ended in the gap): the player is either marked (byte +0xD = 2) or renewed; a renewed player
      never satisfies `p8[4] - 0x60 > 0xB1 - rank` (7B63), every one; the marked players satisfy it or are the 1-in-`size`
      draw (0D1C): the marked who do not are a few per cent of those who do not satisfy it;
   C3 `a = 0`: `b = 0` (0341-0346 skip an ended contract);
   C4 a player who moved between computer clubs (T193) had byte +8 above 0 (signed) before the move (02EB-02F0), every one.
Records hold digests and counts (rule 13, 14).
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
_spec = importlib.util.spec_from_file_location('t193_check', ROOT / 'runs/T193/check.py')
T193 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T193)
T189 = T193.T189
P15, GAME, HUMAN = T189.P15, T189.GAME, T189.HUMAN
RECORD = HERE / 'contracts-r0001.json'

CITED = [   # (file, address, the listing's text)
    ('seg_01EF_01.asm', '01C1', 'call far 24BC:0222'),
    ('seg_01EF_01.asm', '01CD', 'mov byte ptr [bp + di - 0xb6], 0'),
    ('seg_01EF_01.asm', '01D9', 'mov byte ptr [bp + di - 0xb6], 0'),
    ('seg_01EF_01.asm', '01E0', 'mov word ptr [0xd686], ax'),
    ('seg_01EF_01.asm', '021C', 'cmp word ptr [di - 0x2ebe], 0'),
    ('seg_01EF_01.asm', '022C', 'call far 1B55:453D'),
    ('seg_01EF_01.asm', '029D', 'cmp byte ptr [bp + di - 0xb6], 0'),
    ('seg_01EF_01.asm', '02E4', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_01EF_01.asm', '02E9', 'jne 0x33d'),
    ('seg_01EF_01.asm', '02EB', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_01EF_01.asm', '02F0', 'jle 0x33d'),
    ('seg_01EF_01.asm', '02F6', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '02F9', 'shr al, 1'),
    ('seg_01EF_01.asm', '031A', 'mov al, byte ptr es:[di + 5]'),
    ('seg_01EF_01.asm', '031E', 'shr al, 1'),
    ('seg_01EF_01.asm', '0325', 'cmp al, dl'),
    ('seg_01EF_01.asm', '0327', 'jne 0x33d'),
    ('seg_01EF_01.asm', '0338', 'call far 1B55:453D'),
    ('seg_01EF_01.asm', '0341', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '0346', 'jbe 0x3a8'),
    ('seg_01EF_01.asm', '0348', 'dec byte ptr es:[di + 0xc]'),
    ('seg_01EF_01.asm', '034C', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '0351', 'jne 0x3a8'),
    ('seg_01EF_01.asm', '035E', 'call far 24BC:0D1C'),
    ('seg_01EF_01.asm', '0365', 'jne 0x389'),
    ('seg_01EF_01.asm', '0380', 'call far 1B55:7B63'),
    ('seg_01EF_01.asm', '0387', 'je 0x394'),
    ('seg_01EF_01.asm', '038D', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_01EF_01.asm', '03A3', 'call far 1B55:6557'),
    ('seg_1B55_12.asm', '7B83', 'mov al, byte ptr es:[di - 0xb]'),
    ('seg_1B55_12.asm', '7B8B', 'mov ax, 0xb1'),
    ('seg_1B55_12.asm', '7B95', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_12.asm', '7B9B', 'add ax, 0xffa0'),
    ('seg_1B55_12.asm', '7B9E', 'cmp ax, dx'),
    ('seg_1B55_12.asm', '7BA2', 'jle 0x7ba5'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def too_good(rating, rank, shift=0x60, centre=0xB1):
    """1B55:7B63 (7B83-7BA2): `p8[4] - 0x60 > 0xB1 - rank`: the player is above what the club's rank asks."""
    return rating - shift > centre - rank


def week_step(contract):
    """01EF:01B2 (0341-0351): a contract above 0 falls by one; the result (0 = just ended) is returned with the 'ended' flag."""
    if contract == 0:
        return 0, False
    return contract - 1, contract == 1


def ends_listed(rating, rank, chance):
    """0351-0389: at the end of a contract the player is marked 2 when `random(size) = 1` (`chance`, 0D1C) or `too_good`
    (7B63); otherwise the contract is renewed (6557)."""
    return bool(chance) or too_good(rating, rank)


def listed_this_week(week, byte5):
    """02F6-0338: a marked player with byte +8 above 0 is put on the list in the weeks whose parity is that of his byte +5."""
    return (week & 1) == (byte5 & 1)


def p15(img, pid):
    return img[P15 + 15 * pid:P15 + 15 * pid + 15]


def signed(b):
    return b - 256 if b > 127 else b


def survey(gs, shift=0x60, step=1):
    cnt = {'stay': 0, 'c1': 0, 'c1_bad': 0, 'ended': 0, 'renewed': 0, 'renewed_too_good': 0, 'marked_too_good': 0,
           'marked_other': 0, 'c3': 0, 'c3_bad': 0, 'moves': 0, 'moves_byte8_positive': 0}
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        g = i1[GAME] - i0[GAME]
        for c in range(1, 177):
            if c == HUMAN:
                continue
            rank = T193.rec(i0, c)[0x33]
            s1 = set(T193.squad(i1, c))
            for x in T193.squad(i0, c):
                if x not in s1:
                    continue
                a, b = p15(i0, x)[0xC], p15(i1, x)[0xC]
                cnt['stay'] += 1
                if a > g:
                    cnt['c1'] += 1
                    cnt['c1_bad'] += int(b != a - g * step)
                elif a == 0:
                    cnt['c3'] += 1
                    cnt['c3_bad'] += int(b != 0)
                else:
                    cnt['ended'] += 1
                    strong = too_good(T193.p8(i0, x)[4], rank, shift)
                    if p15(i1, x)[0xD] == 2:
                        cnt['marked_too_good' if strong else 'marked_other'] += 1
                    else:
                        cnt['renewed'] += 1
                        cnt['renewed_too_good'] += int(strong)
    for n0, i0, pid, a, b in T193.transfers(gs):
        cnt['moves'] += 1
        cnt['moves_byte8_positive'] += int(signed(p15(i0, pid)[8]) > 0)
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
        raise SystemExit('T196 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T196 listing ok: {len(CITED)} cited instructions')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T196 states skipped: no saves under .cache (rule 14)')
        return
    cnt = survey(gs)
    rest = cnt['renewed'] + cnt['marked_other']
    rate = cnt['marked_other'] / rest if rest else 0
    if cnt['c1'] < 10000 or cnt['c1_bad'] or cnt['c3_bad'] or cnt['renewed_too_good'] or not cnt['marked_too_good'] \
            or not 0.03 <= rate <= 0.09 or cnt['moves_byte8_positive'] != cnt['moves']:
        raise SystemExit(f'T196 FAILED: {cnt} {rate:.3f}')
    print(f'T196 ok: {cnt["c1"]} contracts fall by the weeks gone, {cnt["c3"]} ended ones stay at 0; of {cnt["ended"]} that ended '
          f'in a gap {cnt["renewed"]} renewed (none too good for the club), {cnt["marked_too_good"]} marked as too good, '
          f'{cnt["marked_other"]} marked by the draw ({rate:.1%} of the others); {cnt["moves"]} sold players all had byte +8 above 0')
    for label, kw in (('a threshold of 0x5F', {'shift': 0x5F}), ('a threshold of 0x61', {'shift': 0x61}),
                      ('a decrement of two a week', {'step': 2})):
        if survey(gs, **kw) == cnt:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T196 ok: 3 changed readings change the counts')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T196 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T196', 'counts': cnt, 'games': {n: sha(img) for n, img in gs}},
                                     indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
