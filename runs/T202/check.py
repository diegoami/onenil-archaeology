#!/usr/bin/env python3
"""T202: the league week's tail: the random bookings, sendings-off and injuries of 0AB9:9840, and the dummy results of the 96 clubs without a league
(0AB9:ECD8-ED8C) (F199).

    python3 runs/T202/check.py --check       the listing and the table, then (with .cache) the saved season
    python3 runs/T202/check.py --record      write league-tail-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F199 cites are present.
2. The table (committed, static/1-0-exe/data): the level bases DS:0BEF[1..5] = 0, 16, 32, 48, 64 and the week kinds DS:A26A (30 league weeks up to 56).
3. The season (private, .cache/saves; rule 14): the `post-league30` game (week 56) and the nine earlier saves of the same season. In them:
   S1 the clubs at list positions 1-80 (the home country's five levels) have a fixture in every league week up to 56 and the 96 at positions 81-176
      have none;
   S2 in the windows between two saves in which none of the 96 plays any fixture, the goals of each of their squads (the word p15[2..3] summed over the
      squad) rise by 0 to 6 per league week, 3 on average (the sum of two draws of `random(4) - 1`): no club-window leaves the bound, the mean is within
      0.2 of 3, and the one-week window reaches both ends (0 and 6).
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


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T201 = _load(201)
T197 = _load(197)
T193 = T201.T193
T189 = T201.T189
DS, GAME, cal = T189.DS, T189.GAME, T201.cal
LIST = T189.OFF['DS:D7D6']
RECORD = HERE / 'league-tail-r0001.json'
LEVEL_BASE = [0, 16, 32, 48, 64]

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_22.asm', 'ECD8', 'mov di, word ptr [bp + 6]'),
    ('seg_0AB9_22.asm', 'ECDB', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_0AB9_22.asm', 'ECE0', 'je 0xece5'),
    ('seg_0AB9_22.asm', 'ECE2', 'jmp 0xed62'),
    ('seg_0AB9_22.asm', 'ECE5', 'call 0x9840'),
    ('seg_0AB9_22.asm', 'ECE8', 'mov word ptr [bp - 2], 0x51'),
    ('seg_0AB9_22.asm', 'ED00', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_0AB9_22.asm', 'ED16', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_22.asm', 'ED1B', 'jne 0xed5b'),
    ('seg_0AB9_22.asm', 'ED1D', 'push 4'),
    ('seg_0AB9_22.asm', 'ED1F', 'call far 232A:076D'),
    ('seg_0AB9_22.asm', 'ED24', 'dec ax'),
    ('seg_0AB9_22.asm', 'ED25', 'mov byte ptr [0xd086], al'),
    ('seg_0AB9_22.asm', 'ED28', 'push 4'),
    ('seg_0AB9_22.asm', 'ED2A', 'call far 232A:076D'),
    ('seg_0AB9_22.asm', 'ED2F', 'dec ax'),
    ('seg_0AB9_22.asm', 'ED30', 'mov byte ptr [0xd087], al'),
    ('seg_0AB9_22.asm', 'ED3D', 'call 0x9cac'),
    ('seg_0AB9_22.asm', 'ED56', 'call far 1998:1897'),
    ('seg_0AB9_22.asm', 'ED5B', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_0AB9_22.asm', 'ED60', 'jne 0xecef'),
    ('seg_0AB9_22.asm', 'ED62', 'cmp byte ptr [0xd084], 0'),
    ('seg_0AB9_22.asm', 'ED7D', 'mov di, word ptr [bp + 6]'),
    ('seg_0AB9_22.asm', 'ED80', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_0AB9_22.asm', 'ED87', 'push bp'),
    ('seg_0AB9_22.asm', 'ED88', 'call 0xe87a'),
    ('seg_0AB9_15.asm', '9858', 'push 5'),
    ('seg_0AB9_15.asm', '985B', 'call 0x9804'),
    ('seg_0AB9_15.asm', '985E', 'cmp word ptr [bp - 4], 1'),
    ('seg_0AB9_15.asm', '9865', 'call 0x97e6'),
    ('seg_0AB9_15.asm', '9868', 'cmp word ptr [bp - 4], 3'),
    ('seg_0AB9_15.asm', '986E', 'push 6'),
    ('seg_0AB9_15.asm', '9871', 'call 0x9804'),
    ('seg_0AB9_15.asm', '9878', 'jne 0x9855'),
    ('seg_0AB9_15.asm', '987A', 'cmp word ptr [bp - 2], 5'),
    ('seg_0AB9_15.asm', '974B', 'push 0x10'),
    ('seg_0AB9_15.asm', '974D', 'call far 232A:076D'),
    ('seg_0AB9_15.asm', '975B', 'mov al, byte ptr [di + 0xbef]'),
    ('seg_0AB9_15.asm', '9771', 'call far 1B55:0E7A'),
    ('seg_0AB9_15.asm', '9778', 'jne 0x97cf'),
    ('seg_0AB9_15.asm', '9781', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_15.asm', '97A3', 'call far 1998:1B99'),
    ('seg_0AB9_15.asm', '97AC', 'push 0xa'),
    ('seg_0AB9_15.asm', '97AE', 'call far 232A:076D'),
    ('seg_0AB9_15.asm', '97C4', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_15.asm', '97CB', 'mov word ptr ss:[di - 6], ax'),
    ('seg_0AB9_15.asm', '97FB', 'call far 1998:1394'),
    ('seg_0AB9_15.asm', '980B', 'call 0x973e'),
    ('seg_0AB9_15.asm', '981A', 'imul ax, word ptr ss:[di - 6], 0xf'),
    ('seg_0AB9_15.asm', '9825', 'add di, 0xb'),
    ('seg_0AB9_15.asm', '982B', 'call far 232A:00D5'),
    ('seg_0AB9_15.asm', '9837', 'call far 1998:12BE'),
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
    if [DS[0xBEF + i] for i in range(1, 6)] != LEVEL_BASE:
        errs.append('DS:0BEF')
    league = [w for w in range(1, 57) if DS[0xA26A + w] == 0]
    if len(league) != 30 or league[0] != 5 or league[-1] != 56:
        errs.append('DS:A26A')
    return errs


def league_weeks(lo, hi):
    return [w for w in range(lo + 1, hi + 1) if DS[0xA26A + w] == 0]


def club_goals(img, club):
    """The goals of a squad: p15[2..3] (a word) summed over the squad."""
    return sum(T197.p15(img, p)[2] | T197.p15(img, p)[3] << 8 for p in T193.squad(img, club))


def positions(img):
    return [img[LIST + i] for i in range(176)]


def fixtures_survey(img):
    """S1: a league week's fixture of the clubs at the list positions 1-80 and 81-176."""
    pos = positions(img)
    weeks = league_weeks(0, 56)
    return {'league_weeks': len(weeks),
            'home_without': sum(int(not cal(img, pos[i], w)[1]) for i in range(80) for w in weeks),
            'foreign_with': sum(int(bool(cal(img, pos[i], w)[1])) for i in range(80, 176) for w in weeks)}


def window_survey(games, final, top=3):
    """S2: the windows between two saves (in game order) in which none of the 96 plays: each club's rise in goals against 0 .. 2 x top per league week."""
    pos = positions(final)
    out = {'windows': 0, 'club_weeks': 0, 'sum': 0, 'violations': 0, 'one_week_max': -1, 'one_week_min': 99}
    for (_, a), (_, b) in zip(games, games[1:]):
        wa, wb = a[GAME], b[GAME]
        if any(cal(final, pos[i], w)[1] for i in range(80, 176) for w in range(wa + 1, wb + 1)):
            continue
        n = len(league_weeks(wa, wb))
        rises = [club_goals(b, pos[i]) - club_goals(a, pos[i]) for i in range(80, 176)]
        out['windows'] += 1
        out['club_weeks'] += 96 * n
        out['sum'] += sum(rises)
        out['violations'] += sum(int(r < 0 or r > 2 * top * n) for r in rises)
        if n == 1:
            out['one_week_max'], out['one_week_min'] = max(rises), min(rises)
    return out


def refused(cnt, top=3):
    bad = []
    if cnt['league_weeks'] != 30 or cnt['home_without'] or cnt['foreign_with']:
        bad.append('S1')
    if cnt['windows'] < 2 or cnt['club_weeks'] < 384 or cnt['violations']:
        bad.append('S2')
    elif abs(cnt['sum'] / cnt['club_weeks'] - top) > 0.2 or cnt['one_week_max'] != 2 * top or cnt['one_week_min'] != 0:
        bad.append('S2mean')
    return bad


def survey(games, final, top=3):
    cnt = fixtures_survey(final)
    cnt.update(window_survey(games, final, top))
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T202 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T202 listing ok: {len(CITED)} cited instructions, the level bases and the week kinds')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T202 states skipped: no saves under .cache (rule 14)')
        return
    final = path.read_bytes()
    games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
    cnt = survey(games, final)
    bad = refused(cnt)
    if bad:
        raise SystemExit(f'T202 FAILED: {bad} {cnt}')
    print(f'T202 ok: the 80 home clubs have a fixture in each of {cnt["league_weeks"]} league weeks and the 96 others in none; in the {cnt["windows"]} windows without '
          f'a fixture of theirs their squads gain {cnt["sum"] / cnt["club_weeks"]:.2f} goals per league week over {cnt["club_weeks"]} club-weeks (bound 0-6, {cnt["violations"]} violations, '
          f'the one-week window {cnt["one_week_min"]}-{cnt["one_week_max"]})')
    for label, top in (('goals drawn from 0 to 2', 2), ('goals drawn from 0 to 4', 4)):
        if not refused(survey(games, final, top), top):
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T202 ok: dummy goals drawn from 0 to 2 and from 0 to 4 are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T202 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T202', 'counts': cnt, 'game': sha(final)}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
