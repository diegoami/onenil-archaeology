#!/usr/bin/env python3
"""T195: the arrival of a computer club's purchase: 06E8:3576 with 2CEA, 3378 and 346F (F192).

    python3 runs/T195/check.py --check       the listing, then (with .cache) the saved games
    python3 runs/T195/check.py --record      write arrivals-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F192 cites are present.
2. The states (private, .cache/saves; rule 14): the 75 players who moved between two computer clubs in the nine season-1 games
   (T193), seen in the later game:
   A1 the arrival's club byte is the buyer's (2D29) and his 15-byte byte +0xD is 0 (6557 clears it after 2CEA; a flag of 2
      is the listing mark, F187 item 9), for all of them;
   A2 before the move 69 of them carried the mark 2 (the market sells marked players; the producer of the list is not read);
   A3 a goalkeeper's arrival leaves the buyer with a goalkeeper marked 2 (3378 always runs for position 0): all those with another
      goalkeeper; an outfield arrival marks a same-position teammate in about half the buyers (a coin flip, 35E8), against
      8 % of the (club, position) groups of a game that carry any mark.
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
_spec = importlib.util.spec_from_file_location('t193_check', ROOT / 'runs/T193/check.py')
T193 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T193)
T189 = T193.T189
P15, GAME = T189.P15, T189.GAME
RECORD = HERE / 'arrivals-r0001.json'

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_05.asm', '2D0F', 'mov word ptr es:[di - 2], dx'),
    ('seg_06E8_05.asm', '2D16', 'inc byte ptr es:[di + 0x32]'),
    ('seg_06E8_05.asm', '2D29', 'mov byte ptr es:[di], dl'),
    ('seg_06E8_05.asm', '2D38', 'mov word ptr es:[di], ax'),
    ('seg_06E8_05.asm', '2D3D', 'mov word ptr es:[di + 2], ax'),
    ('seg_06E8_05.asm', '3388', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '33A0', 'mov al, byte ptr es:[di + 0x32]'),
    ('seg_06E8_05.asm', '33C0', 'cmp word ptr es:[di - 2], 0'),
    ('seg_06E8_05.asm', '33D5', 'cmp ax, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3401', 'mov al, byte ptr es:[di + 7]'),
    ('seg_06E8_05.asm', '3405', 'cmp al, dl'),
    ('seg_06E8_05.asm', '341E', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_06E8_05.asm', '3476', 'inc word ptr ss:[di - 0xe]'),
    ('seg_06E8_05.asm', '349F', 'mov word ptr [bp - 2], 3'),
    ('seg_06E8_05.asm', '34C1', 'cmp word ptr [bp - 2], 0xe'),
    ('seg_06E8_05.asm', '34CA', 'mov word ptr ss:[di - 2], 2'),
    ('seg_06E8_05.asm', '34D3', 'cmp word ptr ss:[di - 2], 0xe'),
    ('seg_06E8_05.asm', '358D', 'mov word ptr ss:[di - 8], ax'),
    ('seg_06E8_05.asm', '3595', 'call 0x346f'),
    ('seg_06E8_05.asm', '35CA', 'call 0x2cea'),
    ('seg_06E8_05.asm', '35D0', 'call far 1B55:6557'),
    ('seg_06E8_05.asm', '35E1', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_06E8_05.asm', '35E6', 'je 0x35f1'),
    ('seg_06E8_05.asm', '35E8', 'call far 24BC:0D3F'),
    ('seg_06E8_05.asm', '35EF', 'je 0x35f7'),
    ('seg_06E8_05.asm', '35F1', 'push word ptr [bp + 6]'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def arrives(words, size, pid):
    """2CEA (2D0F-2D16): the player's id goes into the slot after the last (`size + 1`), the size is raised."""
    w = list(words)
    w[size] = pid
    return w, size + 1


def displaced(words, size, pid, position_of):
    """3378 (33A0-341E): scanning the squad from its last slot down, the first player other than `pid` with the same position
    byte +7 is the one marked (byte +0xD := 2); None if there is none."""
    for k in range(size, 0, -1):
        x = words[k - 1]
        if x == 0 or x == pid:
            continue
        if position_of(x) == position_of(pid):
            return x
    return None


def runs_displace(position, coin):
    """3576 (35E1-35F1): 3378 runs for a goalkeeper (byte +7 = 0) and, for the others, when the coin flip 24BC:0D3F is 1."""
    return position == 0 or bool(coin)


def p15(img, pid):
    return img[P15 + 15 * pid:P15 + 15 * pid + 15]


def survey(gs, position_byte=7, flag_byte=0xD):
    found = T193.transfers(gs)
    nxt = {n: img for (n, _), (_, img) in zip(gs, gs[1:])}
    cnt = {'n': 0, 'club_is_buyer': 0, 'flag_cleared': 0, 'flag_before': 0,
           'keeper': 0, 'keeper_with_mate': 0, 'keeper_mate_marked': 0,
           'outfield': 0, 'outfield_with_mate': 0, 'outfield_mate_marked': 0}
    for n0, i0, pid, a, b in found:
        i1 = nxt[n0]
        q = T193.p8(i1, pid)
        cnt['n'] += 1
        cnt['club_is_buyer'] += int(q[0] == b)
        cnt['flag_cleared'] += int(p15(i1, pid)[flag_byte] == 0)
        cnt['flag_before'] += int(p15(i0, pid)[0xD] == 2)
        mates = [x for x in T193.squad(i1, b) if x != pid and T193.p8(i1, x)[position_byte] == q[position_byte]]
        kind = 'keeper' if q[7] == 0 else 'outfield'
        cnt[kind] += 1
        if mates:
            cnt[kind + '_with_mate'] += 1
            cnt[kind + '_mate_marked'] += int(any(p15(i1, x)[0xD] == 2 for x in mates))
    return cnt


def baseline(img):
    """(club, position) groups of one game carrying any mark 2, and all groups."""
    ok = tot = 0
    for c in range(1, 177):
        sq = T193.squad(img, c)
        for pos in {T193.p8(img, x)[7] for x in sq}:
            grp = [x for x in sq if T193.p8(img, x)[7] == pos]
            tot += 1
            ok += int(any(p15(img, x)[0xD] == 2 for x in grp))
    return ok, tot


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T195 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T195 listing ok: {len(CITED)} cited instructions')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T195 states skipped: no saves under .cache (rule 14)')
        return
    cnt = survey(gs)
    ok, tot = baseline(gs[len(gs) // 2][1])
    rate = cnt['outfield_mate_marked'] / cnt['outfield_with_mate']
    if cnt['club_is_buyer'] != cnt['n'] or cnt['flag_cleared'] != cnt['n'] or cnt['flag_before'] < 0.8 * cnt['n']:
        raise SystemExit(f'T195 FAILED A1/A2: {cnt}')
    if not cnt['keeper_with_mate'] or cnt['keeper_mate_marked'] != cnt['keeper_with_mate']:
        raise SystemExit(f'T195 FAILED A3 (goalkeepers): {cnt}')
    if not 0.30 <= rate <= 0.65 or ok / tot > 0.15:
        raise SystemExit(f'T195 FAILED A3 (outfield): {rate:.2f} {ok}/{tot}')
    print(f'T195 ok: {cnt["n"]} arrivals: club = buyer and mark cleared in all, {cnt["flag_before"]} marked before; '
          f'{cnt["keeper_mate_marked"]} of {cnt["keeper_with_mate"]} keeper arrivals mark a keeper, '
          f'{cnt["outfield_mate_marked"]} of {cnt["outfield_with_mate"]} outfield arrivals mark a teammate '
          f'(a group carries a mark {ok} of {tot})')
    for label, kw in (('the position read from byte +6', {'position_byte': 6}), ('the position read from byte +1', {'position_byte': 1}),
                      ('the mark read from byte +0xC', {'flag_byte': 0xC})):
        c2 = survey(gs, **kw)
        if c2 == cnt:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T195 ok: 3 changed readings change the counts')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T195 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T195', 'counts': cnt, 'baseline': [ok, tot],
                                      'games': {n: sha(img) for n, img in gs}}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
