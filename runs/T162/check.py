#!/usr/bin/env python3
"""T162: international duty - who is called up, when, how the absence is set and cleared (F162).

    python3 runs/T162/check.py --check       the listing's rule, then (with .cache) every state
    python3 runs/T162/check.py --mutation    the alternative rules must be refused
    python3 runs/T162/check.py --record      write duty-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F162 cites are present byte for byte.
2. The states (private, .cache): the 96 saves of the corpus and the oracle's week images
   (T160's chain, .cache/oracle/*/week-*.1-0; each is the original's state after a week). In each:
   a. a player is flagged on international duty (bit 2, value 2, of byte +0xB of his 15-byte
      [DS:D7BE] record) only after a call-up (after the matchday of a week that is a multiple of
      6) and while his club has played no fixture since it (the flag is cleared after its match);
   b. he is in a human club's 20-player squad, at most 5 per human manager;
   c. he is a capped international (bit 1 of +0xB), fit (signed +8 > 0), his 8-byte record's
      byte +4 exceeds 181 (the rule is rating > 180 + random(100), the draw 1..100: F175), and his nationality ([DS:D7AE], the league file) is not his club's
      country ([DS:D7B6]).
   The per-manager lists at game state +0x58 and +0x80 are empty in every state.
Records hold digests and counts. Skips the states without .cache (rule 14).
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
RECORD = HERE / 'duty-r0001.json'
LEAGUE = CACHE / 'One-Nil96' / 'ENGL-95.DAT'
SIZE = 194426
R26, R27, R28, R30, R32, HUMANS = 3, 31371, 90186, 103210, 144042, 144577   # tools/data/save.py
NATIONALITY, COUNTRY = (54137, 3921), (2934, 176)                    # league file R15, R07
DUTY, CAPPED = 2, 1
MAX_PER_MANAGER = 5
# 1B55:6D8B-6DA2: rating > 180 + random(100), and random(n) is 1..n (F175): 181 is never called and
# 182 is the first rating that can be, so the rule is rating > 181.
CALLUP_MIN = 181

CITED = [   # (file under static/1-0-exe/code, the listing's line)
    ('seg_01EF_07.asm', '4E66  B9 06 00        mov cx, 6'),
    ('seg_01EF_07.asm', '4E69  F7 F9           idiv cx'),
    ('seg_01EF_07.asm', '4E70  9A 74 6E 55 1B  call far 1B55:6E74'),
    ('seg_1B55_11.asm', '6E85  80 BD B9 DC 00  cmp byte ptr [di - 0x2347], 0'),
    ('seg_1B55_11.asm', '6EA0  26 8A 45 FF     mov al, byte ptr es:[di - 1]'),
    ('seg_1B55_11.asm', '6EC0  E8 7D FF        call 0x6e40'),
    ('seg_1B55_11.asm', '6ECD  81 C7 30 00     add di, 0x30'),
    ('seg_1B55_11.asm', '6ED4  E8 69 FF        call 0x6e40'),
    ('seg_1B55_11.asm', '6E4C  E8 95 FF        call 0x6de4'),
    ('seg_1B55_11.asm', '6E58  E8 A9 FE        call 0x6d04'),
    ('seg_1B55_11.asm', '6E6B  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_1B55_11.asm', '6DF8  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_1B55_11.asm', '6E31  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_1B55_11.asm', '6E36  83 7E FE 0A     cmp word ptr [bp - 2], 0xa'),
    ('seg_1B55_10.asm', '6D29  36 83 7D FE 05  cmp word ptr ss:[di - 2], 5'),
    ('seg_1B55_10.asm', '6D79  C4 3E AE D7     les di, ptr [0xd7ae]'),
    ('seg_1B55_10.asm', '6D85  36 3A 45 FB     cmp al, byte ptr ss:[di - 5]'),
    ('seg_1B55_10.asm', '6D8B  6A 64           push 0x64'),
    ('seg_1B55_10.asm', '6D92  05 B4 00        add ax, 0xb4'),
    ('seg_1B55_10.asm', '6D9A  26 8A 45 04     mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_10.asm', '6DA7  26 80 7D 08 00  cmp byte ptr es:[di + 8], 0'),
    ('seg_1B55_10.asm', '6DAE  6A 01           push 1'),
    ('seg_1B55_10.asm', '6DC0  6A 02           push 2'),
    ('seg_1B55_10.asm', '6DCB  9A D5 00 2A 23  call far 232A:00D5'),
    ('seg_1B55_10.asm', '6DD3  36 FF 45 FE     inc word ptr ss:[di - 2]'),
    ('seg_1B55_10.asm', '6DD7  83 7E FE 14     cmp word ptr [bp - 2], 0x14'),
    ('seg_1B55_08.asm', '4FA3  26 80 7D 08 01  cmp byte ptr es:[di + 8], 1'),
    ('seg_1B55_08.asm', '4FD1  6A 02           push 2'),
    ('seg_1B55_08.asm', '4FFF  B0 01           mov al, 1'),
    ('seg_1998_02.asm', '12D2  6A 02           push 2'),
    ('seg_1998_02.asm', '12DA  9A F8 00 2A 23  call far 232A:00F8'),
    ('seg_1998_03.asm', '1857  26 FF 75 2E     push word ptr es:[di + 0x2e]'),
    ('seg_1998_03.asm', '185C  E8 5F FA        call 0x12be'),
    ('seg_1998_03.asm', '185F  83 7E FE 14     cmp word ptr [bp - 2], 0x14'),
    ('seg_232A_01.asm', '00EF  0B C2           or ax, dx'),
    ('seg_232A_01.asm', '0108  F7 D0           not ax'),
    ('seg_24BC_01.asm', '0268  D3 E8           shr ax, cl'),
]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def listing_errors():
    errs = []
    for name, line in CITED:
        hits = [p for p in (ROOT / 'static/1-0-exe/code').glob(name) if line in p.read_text()]
        if not hits:
            errs.append(f'{name}: {line}')
    return errs


def states():
    """{label: bytes} - the corpus saves and the oracle's week images (96, 194,426 bytes)."""
    out = {}
    for p in sorted(CACHE.glob('saves/*/SAVE*.1-0')) + [CACHE / 'One-Nil96/SAVE1.1-0'] + \
            sorted(CACHE.glob('oracle/*/week-*.1-0')):
        if p.exists() and p.stat().st_size == SIZE:
            out[str(p.relative_to(CACHE))] = p.read_bytes()
    return out


def s8(x):
    return x - 256 if x > 127 else x


def squads(b):
    return {c: [int.from_bytes(b[R28 + (c - 1) * 62 + 2 * k:R28 + (c - 1) * 62 + 2 * k + 2], 'little')
                for k in range(20)] for c in range(1, 177)}


def player(b, lf, pid, club):
    rec = b[R27 + pid * 15:R27 + pid * 15 + 15]
    return {'status': rec[0xB], 'fit': s8(rec[8]) > 0, 'rating': b[R26 + pid * 8 + 4],
            'foreign': lf[NATIONALITY[0] + pid] != lf[COUNTRY[0] + club - 1]}


def facts(b, lf):
    week = b[R32]
    humans = [c for c in b[HUMANS:HUMANS + 2] if c]
    sq = squads(b)
    club_of = {p: c for c, ps in sq.items() for p in ps if p}
    flagged = [p for p in club_of if b[R27 + p * 15 + 0xB] & DUTY]
    lists = [b[R32 + m * 40 + 0x30:R32 + m * 40 + 0x30 + 40] for m in (1, 2)]
    candidates = {}                       # every club's players the rule would consider
    for p, c in club_of.items():
        q = player(b, lf, p, c)
        if q['status'] & CAPPED and q['fit'] and q['foreign'] and q['rating'] > CALLUP_MIN:
            candidates[p] = (c, q['rating'])
    return {'week': week, 'humans': humans, 'flagged': flagged, 'club_of': club_of,
            'lists_empty': all(not any(x) for x in lists), 'candidates': candidates}


def played_in(b, club, week):
    """The club's calendar entry for the week is a played fixture (R30: an opponent, status 4)."""
    e = b[R30 + (club - 1) * 174 + (week - 1) * 3:R30 + (club - 1) * 174 + week * 3]
    return e[1] != 0 and e[2] >> 4 == 4


def rule_errors(label, f, lf, b, nationality_equal=False, period=6):
    errs = []
    last = f['week'] - f['week'] % period                # the last call-up: after week `last`'s matchday
    for p in f['flagged']:
        c = f['club_of'][p]
        played = [w for w in range(last + 1, f['week'] + 1) if played_in(b, c, w)]
        if last < period or played:
            errs.append(f'{label}: player {p} flagged in week {f["week"]} although club {c} '
                        f'{"has had no call-up" if last < 6 else f"played in week {played[0]}"}')
    if not f['lists_empty']:
        errs.append(f'{label}: a manager list at game state +0x58/+0x80 is not empty')
    per = {}
    for p in f['flagged']:
        c = f['club_of'][p]
        per[c] = per.get(c, 0) + 1
        if c not in f['humans']:
            errs.append(f'{label}: player {p} of computer club {c} flagged')
        q = player(b, lf, p, c)
        foreign = q['foreign'] if not nationality_equal else not q['foreign']
        if not (q['status'] & CAPPED and q['fit'] and q['rating'] > CALLUP_MIN and foreign):
            errs.append(f'{label}: player {p} flagged outside the rule {q}')
    errs += [f'{label}: {n} flagged at club {c}' for c, n in per.items() if n > MAX_PER_MANAGER]
    return errs


def ai_zero_probability(f):
    """If computer clubs were called up too: the chance that none of their candidates is
    (each called with probability (rating - 181) / 100 at most, before the five-per-club cap)."""
    logp = 0.0
    for p, (c, rating) in f['candidates'].items():
        if c not in f['humans']:
            logp += math.log(max(1e-12, 1 - min(1.0, (rating - CALLUP_MIN) / 100)))
    return math.exp(logp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T162 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T162 listing ok: {len(CITED)} cited instructions')
    st = states()
    if not st or not LEAGUE.exists():
        print('T162 states skipped: no 96 saves or league file under .cache (rule 14)')
        return
    lf = LEAGUE.read_bytes()
    rows, errs, fx = [], [], {}
    for label, b in st.items():
        f = fx[label] = facts(b, lf)
        errs += rule_errors(label, f, lf, b)
        rows.append({'state': label if label.startswith(('saves/', 'One-Nil96/')) else
                     'oracle/' + label.split('/')[-1], 'sha256': sha(b), 'week': f['week'],
                     'flagged': len(f['flagged']), 'human_candidates':
                     sum(1 for c, _ in f['candidates'].values() if c in f['humans'])})
    if errs:
        raise SystemExit('T162 FAILED:\n  ' + '\n  '.join(errs[:20]))
    six = [r for r in rows if r['week'] and r['week'] % 6 == 0]
    if not any(r['flagged'] for r in six):
        raise SystemExit('T162 FAILED: no state of a sixth week holds a call-up')
    if RECORD.exists():
        rec = {r['sha256']: r for r in json.loads(RECORD.read_text())['states']}
        for r in rows:
            if r['sha256'] in rec and {k: rec[r['sha256']][k] for k in ('week', 'flagged')} != \
                    {k: r[k] for k in ('week', 'flagged')}:
                raise SystemExit(f'T162 FAILED: {r["state"]} differs from the record')
    print(f'T162 ok: {len(rows)} states ({len(six)} of sixth weeks, '
          f'{sum(r["flagged"] for r in rows)} call-ups) within the rule')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T162', 'league_sha256': sha(lf),
                                      'states': sorted(rows, key=lambda r: (r['week'], r['state']))},
                                     indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if a.mutation:
        flagged = [(k, f) for k, f in fx.items() if f['flagged']]
        bad = [e for k, f in flagged for e in rule_errors(k, f, lf, st[k], nationality_equal=True)]
        if not bad:
            raise SystemExit('mutation NOT refused: players of the club\'s own country')
        print(f'mutation refused (own country): {bad[0]}')
        p = min(ai_zero_probability(f) for k, f in fx.items() if f['week'] and f['week'] % 6 == 0)
        if p > 1e-6:
            raise SystemExit(f'mutation NOT refused: computer clubs too (P(no call-up) = {p:.2g})')
        print(f'mutation refused (computer clubs too): a sixth-week state with no computer club '
              f'call-up has P = {p:.2g} under it')
        bad = [e for k, f in flagged for e in rule_errors(k, f, lf, st[k], period=5)]
        if not bad:
            raise SystemExit('mutation NOT refused: a call-up every fifth week')
        print(f'mutation refused (every fifth week): {bad[0]}')


if __name__ == '__main__':
    main()
