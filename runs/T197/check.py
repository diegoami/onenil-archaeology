#!/usr/bin/env python3
"""T197: the weekly fitness and injury step: 1998:14A5, 13F9 and 11EC, with 15FA's loop (F194).

    python3 runs/T197/check.py --check       the listing and tables, then (with .cache) the saved games
    python3 runs/T197/check.py --record      write fitness-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F194 cites are present.
2. The tables (committed, static/1-0-exe/data): the caps DS:0D72 (32, 25).
3. The states (private, .cache/saves; rule 14), the nine season-1 games, every player of every club:
   H1 an uninjured player (15-byte byte +0xE = 0) has byte +8 equal to byte +7; an injured one has byte +8 = 0 (14A5 sets +8 from +7
      only while +8 > 0 or when 13F9 reports the injury over);
   H2 byte +7 lies in 1 ..= the cap of 11EC: 32, or 25 when the age (8-byte byte +1) is above the rating (byte +2) + 3; and, for an
      age above 19, at most 27 + (the club's physio rating >> 5) (club record word +0x2C, `DS:DCC8` entries of 4 bytes, byte +2); the few
      players above it are listed (the physio changes after the pass);
   H3 the cap is tight: a good share of the players sit exactly on it, so its constants are pinned by the saves;
   H5 an injured player who is still injured has byte +7 fall by 2.97 a week over the 16 such cases (13F9: r2 - r8, mean -3), and never rise
      by more than the weeks between the games (the largest step up is 1);
   H4 an injured player's counter (+0xE) falls by at most (physio >> 5) + 1 a week (13F9: random(n) runs 1 ..= n), and rises between two games only when it could have
      reached 0 meanwhile (a new injury after recovery).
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
DS, P15, GAME = T189.DS, T189.P15, T189.GAME
STAFF = T189.OFF['[DS:DCC8]']
RECORD = HERE / 'fitness-r0001.json'
CAPS = [32, 25]

CITED = [   # (file, address, the listing's text)
    ('seg_1998_02.asm', '1202', 'cmp byte ptr [bp + 4], 1'),
    ('seg_1998_02.asm', '1208', 'mov byte ptr [bp + 4], 1'),
    ('seg_1998_02.asm', '121A', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '122A', 'mov al, byte ptr [di + 0xd72]'),
    ('seg_1998_02.asm', '1238', 'jle 0x125f'),
    ('seg_1998_02.asm', '125C', 'mov byte ptr [bp + 4], al'),
    ('seg_1998_02.asm', '1262', 'cmp byte ptr es:[di + 1], 0x13'),
    ('seg_1998_02.asm', '1267', 'jbe 0x12b1'),
    ('seg_1998_02.asm', '1277', 'mov ax, word ptr es:[di - 0x12]'),
    ('seg_1998_02.asm', '127B', 'shl ax, 2'),
    ('seg_1998_02.asm', '1284', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '128A', 'shr ax, 5'),
    ('seg_1998_02.asm', '128D', 'add ax, 0x1b'),
    ('seg_1998_02.asm', '12A9', 'jbe 0x12b1'),
    ('seg_1998_03.asm', '1424', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1431', 'neg ax'),
    ('seg_1998_03.asm', '1443', 'call 0x11ec'),
    ('seg_1998_03.asm', '146B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_03.asm', '1471', 'shr ax, 5'),
    ('seg_1998_03.asm', '1474', 'inc ax'),
    ('seg_1998_03.asm', '147E', 'sub byte ptr es:[di + 0xe], al'),
    ('seg_1998_03.asm', '1489', 'mov byte ptr es:[di + 0xe], 0'),
    ('seg_1998_03.asm', '1498', 'jne 0x149b'),
    ('seg_1998_03.asm', '14B9', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1998_03.asm', '14BE', 'jle 0x152b'),
    ('seg_1998_03.asm', '14C0', 'cmp byte ptr [bp + 4], 0'),
    ('seg_1998_03.asm', '14C9', 'push 2'),
    ('seg_1998_03.asm', '14D1', 'push 8'),
    ('seg_1998_03.asm', '14E8', 'call 0x11ec'),
    ('seg_1998_03.asm', '14F7', 'push 3'),
    ('seg_1998_03.asm', '14FF', 'push 2'),
    ('seg_1998_03.asm', '1516', 'call 0x11ec'),
    ('seg_1998_03.asm', '1520', 'cmp byte ptr es:[di + 7], 0x19'),
    ('seg_1998_03.asm', '1527', 'inc byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '152E', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1998_03.asm', '1533', 'jg 0x153f'),
    ('seg_1998_03.asm', '1538', 'call 0x13f9'),
    ('seg_1998_03.asm', '1546', 'mov byte ptr es:[di + 8], al'),
    ('seg_1998_02.asm', '13D2', 'mov byte ptr es:[di + 8], 0'),
    ('seg_1998_02.asm', '13F1', 'mov byte ptr es:[di + 0xe], al'),
    ('seg_1998_03.asm', '1626', 'cmp byte ptr es:[di - 0xb0], 0'),
    ('seg_1998_03.asm', '162C', 'jne 0x16a5'),
    ('seg_1998_03.asm', '1678', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1998_03.asm', '168D', 'call 0x13f9'),
    ('seg_1998_03.asm', '169B', 'mov byte ptr es:[di + 8], al'),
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
    return [] if [DS[0xD72 + i] for i in range(2)] == CAPS else ['DS:0D72']


def clamp(v, age, rating, physio, caps=CAPS, young=19, base=0x1B, shift=5):
    """1998:11EC: at least 1; at most DS:0D72[age > rating + 3] (32 or 25); for an age above 19 at most 27 + (physio >> 5)."""
    v = max(v, 1)
    v = min(v, caps[1 if age > rating + 3 else 0])
    if age > young:
        v = min(v, base + (physio >> shift))
    return v


def rest_step(v, age, rating, physio, r3, r2):
    """1998:14A5 (14F4-1527), the branch with the argument 0: `v + r2 - r3` (r3 = random(3) drawn first, r2 = random(2)), clamped,
    then one more if below 0x19."""
    v = clamp(v + r2 - r3, age, rating, physio)
    return v + 1 if v < 0x19 else v


def play_step(v, age, rating, physio, r2, r8):
    """1998:14A5 (14C6-14EE), the branch with an argument other than 0: `v + r8 - r2` (r2 = random(2) drawn first), clamped."""
    return clamp(v + r8 - r2, age, rating, physio)


def injury_step(v, injury, age, rating, physio, r2, r8, rd):
    """1998:13F9: fitness `v - r8 + r2` (r2 drawn first), clamped; the injury counter falls by `rd = random((physio >> 5) + 1)` (1 ..= that),
    not below 0; returns (v, injury, recovered)."""
    v = clamp(v - r8 + r2, age, rating, physio)
    injury = max(injury - rd, 0)
    return v, injury, injury == 0


def p15(img, pid):
    return img[P15 + 15 * pid:P15 + 15 * pid + 15]


def survey(gs, caps=CAPS, young=19, base=0x1B, shift=5, plus=1):
    cnt = {'players': 0, 'h1_fit': 0, 'h1_injured': 0, 'h1_bad': 0, 'h2_over': 0, 'h2_under': 0, 'on_cap': 0,
           'h4_pairs': 0, 'h4_too_fast': 0, 'h4_rises': 0, 'h4_rises_unexplained': 0,
           'h5_stayers': 0, 'h5_weeks': 0, 'h5_fall': 0, 'h5_rise_over_g': 0}
    over = []
    for n, img in gs:
        for c in range(1, 177):
            r = T193.rec(img, c)
            physio = img[STAFF + 4 * (r[0x2C] | r[0x2D] << 8) + 2]
            for x in T193.squad(img, c):
                q, f = T193.p8(img, x), p15(img, x)
                cnt['players'] += 1
                if f[0xE] == 0:
                    cnt['h1_fit'] += 1
                    cnt['h1_bad'] += int(f[8] != f[7])
                else:
                    cnt['h1_injured'] += 1
                    cnt['h1_bad'] += int(f[8] != 0)
                cap = clamp(255, q[1], q[2], physio, caps, young, base, shift)
                if f[7] < 1:
                    cnt['h2_under'] += 1
                if f[7] > cap:
                    cnt['h2_over'] += 1
                    over.append(f'{n}:{x}')
                cnt['on_cap'] += int(f[7] == cap)
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        g = i1[GAME] - i0[GAME]
        for c in range(1, 177):
            s1 = set(T193.squad(i1, c))
            r = T193.rec(i1, c)
            physio = max(i0[STAFF + 4 * (T193.rec(i0, c)[0x2C] | T193.rec(i0, c)[0x2D] << 8) + 2],
                         i1[STAFF + 4 * (r[0x2C] | r[0x2D] << 8) + 2])
            top = g * ((physio >> shift) + plus)
            for x in T193.squad(i0, c):
                a, b = p15(i0, x)[0xE], p15(i1, x)[0xE]
                if x in s1 and a > 0:
                    cnt['h4_pairs'] += 1
                    # 13F9 takes at most (physio >> 5) + 1 off the counter in a week (random(n) runs 1 ..= n); a counter still above 0 is therefore at least a - g * that,
                    # unless the player recovered and was injured again (which needs a <= g * that)
                    if 0 < b < a:
                        cnt['h4_too_fast'] += int(a - b > top)
                        # H5: an injured player's fitness takes 13F9's step (r2 - r8, mean -3) each week
                        fa, fb = p15(i0, x)[7], p15(i1, x)[7]
                        cnt['h5_stayers'] += 1
                        cnt['h5_weeks'] += g
                        cnt['h5_fall'] += fa - fb
                        cnt['h5_rise_over_g'] += int(fb - fa > g)
                    if b > a:
                        cnt['h4_rises'] += 1
                        cnt['h4_rises_unexplained'] += int(a > top)
    return cnt, over


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T197 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T197 listing ok: {len(CITED)} cited instructions, the table')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T197 states skipped: no saves under .cache (rule 14)')
        return
    cnt, over = survey(gs)
    if cnt['h1_bad'] or cnt['h2_under'] or cnt['h2_over'] > 5 or cnt['h4_too_fast'] or cnt['h4_rises_unexplained'] or cnt['h5_rise_over_g'] \
            or not 2.5 <= cnt['h5_fall'] / cnt['h5_weeks'] <= 3.5 or cnt['on_cap'] < 1000:
        raise SystemExit(f'T197 FAILED: {cnt} {over}')
    print(f'T197 ok: {cnt["players"]} players: byte +8 = byte +7 for {cnt["h1_fit"]} fit ones and 0 for {cnt["h1_injured"]} injured; '
          f'byte +7 within the cap for all but {cnt["h2_over"]} ({over}); {cnt["on_cap"]} sit on it; of '
          f'{cnt["h4_pairs"]} injured stayers none falls faster than the staff allows and {cnt["h4_rises"]} rose, a re-injury after recovery; '
          f'{cnt["h5_stayers"]} still injured lose {cnt["h5_fall"] / cnt["h5_weeks"]:.2f} fitness a week')
    for label, kw in (('a cap of 31', {'caps': [31, 25]}), ('a cap of 24 for the older', {'caps': [32, 24]}),
                      ('a base of 26', {'base': 26}), ('a base of 28', {'base': 28}),
                      ('a young age of 20', {'young': 20}), ('a counter falling by physio >> 5 only', {'plus': 0})):
        c2, _ = survey(gs, **kw)
        ok = (c2['h2_over'] <= 5 and c2['on_cap'] >= 1000 and not c2['h4_too_fast'] and not c2['h4_rises_unexplained'])
        if ok and c2 == cnt:
            raise SystemExit(f'mutation NOT refused: {label}')
        if ok and (c2['h2_over'], c2['on_cap']) == (cnt['h2_over'], cnt['on_cap']) and kw.keys() != {'plus'}:
            raise SystemExit(f'mutation NOT refused: {label}')
        if kw.keys() == {'plus'} and ok:
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T197 ok: 6 changed readings of the cap and the counter are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T197 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T197', 'counts': cnt, 'over_cap': over,
                                      'games': {n: sha(img) for n, img in gs}}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
