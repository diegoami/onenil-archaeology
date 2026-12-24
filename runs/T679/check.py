#!/usr/bin/env python3
"""T679 / F674: international duty from the call-up to the return. Reads committed files only (no `.cache`).

    python3 runs/T679/check.py --check

1. The listing: the sites that can reach the flags byte are derived again (`sites.py`) and compared with the list
   F674 gives, and the instructions its rules cite are present.
2. The records (`duty-*.json`, pinned by digest): the call-up and the clear hold in every recorded week, the named
   cases come out as F674 says, and no instruction but a listed site touched the byte in any run."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

_spec = importlib.util.spec_from_file_location('t679_sites', HERE / 'sites.py')
SITES = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SITES)

# record -> sha256 (first 16 characters)
DIGESTS = {
    'duty-abroad-long-r0001.json': '18b57f432815b859',
    'duty-abroad-r0001.json': '42e04c1303978f45',
    'duty-contract-flagged-r0001.json': '623c498630446a04',
    'duty-friendly-r0001.json': 'a21866200276d407',
    'duty-injured-r0001.json': '04583235b1916b3f',
    'duty-into-eleven-r0001.json': '64d237437e4f3eb6',
    'duty-list-r0001.json': '02b94aad5a080f14',
    'duty-long-r0001.json': 'b93ce3d9fdb17970',
    'duty-look-cleared-r0001.json': '549c2cda1150b109',
    'duty-look-cleared-r0002.json': 'a105aa959897f8dc',
    'duty-look-r0001.json': '2378e24f21ff75bc',
    'duty-look-r0002.json': 'ea4b6882885c504b',
    'duty-moved-r0001.json': 'a2059c9b32904603',
    'duty-natural-r0001.json': '641b437ee0870836',
    'duty-no-match-place-100-r0001.json': '17bb7a0b80641004',
    'duty-no-match-r0001.json': '16e4a44550c43e4c',
    'duty-own-match-r0001.json': '24e60d881616eccc',
    'duty-own-no-match-r0001.json': 'd6ba0e5fac22b579',
    'duty-own4-match-r0001.json': '1301c300ed9b0852',
    'duty-own4-no-match-r0001.json': 'cd7cf753286318c9',
    'duty-r0001.json': '27e9218c5cc48fc0',
    'duty-rating-duty-r0001.json': 'c018701689af3b7b',
    'duty-rating-free-r0001.json': '9a9072a1d76180ec',
    'duty-release-r0001.json': 'cbd8744e8374651c',
    'duty-season-long-r0001.json': '793e7c88f59e68e2',
    'duty-season-r0001.json': 'eac611e4a383461d',
    'duty-suspended-r0001.json': '1359ac484570682e',
    'duty-twice-certain-r0001.json': '652f7b06d683063a',
    'duty-twice-no-match-r0001.json': '919d75d8f70bff88',
    'duty-twice-r0001.json': '3f88887ba94759b0',
    'duty-twice-seed1-r0001.json': '05598002b1da7719',
    'duty-twice-seed2-r0001.json': '1f263028ca5978e2',
    'duty-twice-seed3-r0001.json': '4d60dd009d49a3ee',
    'duty-twice-week24-r0001.json': '85ca2cce9649bb50',
    'duty-twice-week6-r0001.json': '401b609ecea02264',
}

A, B = 2583, 2585
CLASSES = 'runs/T427/weeks-r0001.json'

# ---- item 5: every site, as F674 lists them ------------------------------------------------------------------------
READS = {   # the instruction that loads the byte: (routine, bit tested)
    **{s: ('0AB9:10B9', 7) for s in ('0AB9:116C', '0AB9:123B', '0AB9:130B', '0AB9:1329')},
    '0AB9:69E8': ('0AB9:69B8', 5), '0AB9:6C1C': ('0AB9:6B2F', 6), '0AB9:8A98': ('0AB9:8A62', 7),
    '0AB9:8D03': ('0AB9:8B0B', 7),
    **{f'0AB9:{s}': ('0AB9:8D6F', b) for s, b in (('9394', 4), ('93BC', 8), ('93E4', 2), ('9429', 3), ('9451', 5),
                                                  ('9479', 6), ('94A1', 1), ('9547', 3))},
    '0AB9:B177': ('0AB9:B0F5', 7), '0AB9:C1AF': ('0AB9:C0A3', 1), '0AB9:CA77': ('0AB9:C866', 6),
    '1998:0F9D': ('1998:0F7E', 3), '1998:12F4': ('1998:12BE', 6), '1998:1329': ('1998:12BE', 5),
    '1998:133E': ('1998:12BE', 4), '1998:157C': ('1998:154E', 2), '1998:18FB': ('1998:1897', 3),
    '1B55:4FAC': ('1B55:4F89', 8), '1B55:4FC1': ('1B55:4F89', 6), '1B55:4FD6': ('1B55:4F89', 2),
    '1B55:4FEB': ('1B55:4F89', 3), '1B55:6DB0': ('1B55:6D04', 1), '1B55:727F': ('1B55:724A', 8),
    '1B55:7294': ('1B55:724A', 6), '1B55:72AF': ('1B55:724A', 2),
}
BIT_OPS = {  # the call of the set or clear helper: (routine, operation, bit)
    '0AB9:6439': ('0AB9:63E3', 'set', 5), '0AB9:6565': ('0AB9:6549', 'set', 6), '0AB9:6575': ('0AB9:6549', 'clear', 5),
    '0AB9:982B': ('0AB9:9804', 'set', 'argument'), '0AB9:AEDF': ('0AB9:AEB8', 'set', 3),
    '0AB9:B148': ('0AB9:B0F5', 'clear', 7), '0AB9:B215': ('0AB9:B0F5', 'clear', 7), '0AB9:B227': ('0AB9:B0F5', 'set', 7),
    '1998:12DA': ('1998:12BE', 'clear', 2), '1998:12EA': ('1998:12BE', 'clear', 8), '1998:130F': ('1998:12BE', 'set', 8),
    '1998:131F': ('1998:12BE', 'clear', 6), '1998:1359': ('1998:12BE', 'set', 4), '1998:136B': ('1998:12BE', 'set', 8),
    '1998:137B': ('1998:12BE', 'clear', 4), '1998:138B': ('1998:12BE', 'clear', 5),
    '1998:198D': ('1998:1897', 'clear', 3), '1B55:592C': ('1B55:56E7', 'set', 1), '1B55:653C': ('1B55:6507', 'set', 1),
    '1B55:654E': ('1B55:6507', 'clear', 1), '1B55:6DCB': ('1B55:6D04', 'set', 2),
}
WHOLE = {
    '1B55:0999': ('1B55:091D', 'block read or written (the save)'),
    '1B55:5FB2': ('1B55:5E79', 'fill 15 bytes with 0'),
    '1B55:61B5': ('1B55:6170', 'fill 15 bytes with 0'),
    '1B55:67B4': ('1B55:678A', 'fill 15 bytes with 0'),
}
# the instructions the rules of F674 rest on beyond the survey: (file, text)
CITED = [
    ('seg_0AB9_21.asm', 'E7F9  9A 97 18 98 19  call far 1998:1897'),
    ('seg_0AB9_21.asm', 'E819  9A 97 18 98 19  call far 1998:1897'),
    ('seg_0AB9_22.asm', 'ECDB  80 BD 6A A2 00  cmp byte ptr [di - 0x5d96], 0'),
    ('seg_0AB9_22.asm', 'ECE8  C7 46 FE 51 00  mov word ptr [bp - 2], 0x51'),
    ('seg_0AB9_22.asm', 'ED16  26 80 7D 01 00  cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_22.asm', 'ED56  9A 97 18 98 19  call far 1998:1897'),
    ('seg_0AB9_22.asm', 'ED5B  81 7E FE B0 00  cmp word ptr [bp - 2], 0xb0'),
    ('seg_1998_03.asm', '1574  80 7E 04 00     cmp byte ptr [bp + 4], 0'),
    ('seg_1998_03.asm', '16F1  26 80 BD 50 FF 00 cmp byte ptr es:[di - 0xb0], 0'),
    ('seg_1998_03.asm', '181C  74 41           je 0x185f'),
    ('seg_1998_03.asm', '185C  E8 5F FA        call 0x12be'),
    ('seg_1998_03.asm', '1A18  26 80 7D 01 13  cmp byte ptr es:[di + 1], 0x13'),
    ('seg_1998_03.asm', '1A41  E8 7A F8        call 0x12be'),
    ('seg_0AB9_15.asm', '9837  9A BE 12 98 19  call far 1998:12BE'),
    ('seg_01EF_07.asm', '4E21  9A B1 16 98 19  call far 1998:16B1'),
    ('seg_01EF_07.asm', '4E70  9A 74 6E 55 1B  call far 1B55:6E74'),
]

# ---- the rules the records are held to -----------------------------------------------------------------------------
RULES = {
    'every': 6,                 # call-ups after weeks that are a multiple of this
    'rest_from_place': 81,      # the rest block passes clubs from this order place on ...
    'rest_class': 0,            # ... in weeks of this class
    'clears_without_match': False,
    'own_list_needs_match': True,
    'callable_bit': 1,          # the clause's bit
    'duty_bit': 2,
    'duty_rates_as_played': True,
}


def load(directory=HERE):
    """{scenario: row}, the newest record of each."""
    out, seen = {}, {}
    for path in sorted(directory.glob('duty*.json')):
        data = path.read_bytes()
        seen[path.name] = hashlib.sha256(data).hexdigest()[:16]
        for name, row in json.loads(data)['scenarios'].items():
            if row.get('done') or row.get('stopped_by_hand'):
                out[name] = row
    return out, seen


def weeks(row):
    return [s for s in row['steps'] if s['kind'] == 'week' and 'after' in s]


def classes():
    return json.loads((ROOT / CLASSES).read_text())['classes']


def static_problems(sites=None, cited=None):
    found = SITES.survey() if sites is None else sites
    out = []
    for key, want in (('reads', READS), ('bit_ops', BIT_OPS), ('whole', WHOLE)):
        if found[key] != want:
            out.append(f'{key}: the listing gives {sorted(set(found[key].items()) ^ set(want.items()))[:6]}')
    if len(found['loads']) != 117 or len(found['names']) != 118:
        out.append(f'the pointer is named {len(found["names"])} times, {len(found["loads"])} loads')
    if found['writes_direct'] or found['escapes'] or set(found['other_offsets']) != {0, 10, 11}:
        out.append('a direct write of the byte, a kept pointer or another offset handed on')
    for name, line in cited or CITED:
        if line not in (SITES.CODE / name).read_text():
            out.append(f'{name}: {line}')
    return out


def week_problems(name, row, rules):
    """The call-up and the clear in every recorded week."""
    out, table = [], classes()
    for s in weeks(row):
        w, club = s['week'], s['club']
        opponent = s['calendar'][1] if s['calendar'] else 0
        rest = s['place'] >= rules['rest_from_place'] and table[w] == rules['rest_class']
        cleared = {e[2] for e in s['events'] if e[0] == 'clear' and e[1] == rules['duty_bit'] and e[3] & 2 and not e[4] & 2}
        for pid in s['before']['flagged']:
            if pid in s['before']['squad']:
                moved = pid not in s['after']['squad']
                expect = opponent != 0 or rest or rules['clears_without_match'] or (moved and name == 'moved')
            elif pid in s['before']['own']:
                expect = opponent != 0 or not rules['own_list_needs_match']
                if pid not in s['after']['own'] and not expect:
                    continue
            else:
                continue
            if (pid in cleared) != expect:
                out.append(f'{name} week {w}: player {pid} {"not " if expect else ""}cleared')
        for e in s['events']:
            if e[0] == 'set' and e[1] == rules['duty_bit'] and e[5] == '1B55:6DD0':
                pid, before = e[2], e[3]
                player = s['players'].get(str(pid))
                if w % rules['every']:
                    out.append(f'{name} week {w}: a call-up outside every {rules["every"]}th week')
                if not before & (1 << (rules['callable_bit'] - 1)):
                    out.append(f'{name} week {w}: player {pid} called without the clause bit')
                if player and player['nationality'] == 9 and s['after']['club'] == 130:
                    out.append(f'{name} week {w}: a player of the club\'s own country called')
        for c in s['calls']:
            if c[0] == '6D04':
                pid, flags, rating, draw = c[1], c[2], c[3], c[4]
                called = any(e[0] == 'set' and e[2] == pid and e[5] == '1B55:6DD0' for e in s['events'])
                if called and rating <= 180 + draw:
                    out.append(f'{name} week {w}: player {pid} called at rating {rating}, draw {draw}')
            elif c[0] == '154E':
                pid, played, flags, was, now = c[1], c[2], c[3], c[4], c[5]
                if not played and flags & 2 and now == was - 1 and was < 217 and rules['duty_rates_as_played']:
                    out.append(f'{name} week {w}: player {pid} on duty lost a point')
    return out


def step(rows, name, n):
    return rows[name]['steps'][n - 1]


def week_of(rows, name, n=0):
    return weeks(rows[name])[n]


def rating(rows, name, pid, n=1):
    return next([c[2], c[3], c[4], c[5]] for c in week_of(rows, name, n)['calls'] if c[0] == '154E' and c[1] == pid)


def screen_lines(rows, name, n):
    return [s[2] for s in step(rows, name, n)['screens'] if s[2]]


def reasons(rows, name, n=1):
    selections = week_of(rows, name, n)['team_selections']
    return {int(p): v['reasons'] for t in selections for p, v in t['players'].items()}


def chosen(rows, name, n=1):
    return [(c['outgoing_player'], c['incoming_player']) for t in week_of(rows, name, n)['team_selections'] for c in t['choices']]


def called(rows, name, n=0):
    return sorted(e[2] for e in week_of(rows, name, n)['events'] if e[0] == 'set' and e[1] == 2 and e[5] == '1B55:6DD0')


def flagged(rows, name, n=0):
    return week_of(rows, name, n)['after']['flagged']


def clear_sites(rows, name, n):
    return sorted({c[3] for c in week_of(rows, name, n)['calls'] if c[0] == '12BE' and c[2] & 2})


def visit_change(rows, name, n=1):
    return [c for c in step(rows, name, n)['changes'] if c[:2] == ['players15', B] and c[2] == 11]


DUTY = ['international duty']
# what F674 says of each case: name -> (how it is read off the records, the value)
CLAIMS = {
    'call-up at week 18': (lambda r: (week_of(r, 'natural')['week'], flagged(r, 'natural'), week_of(r, 'natural')['draws']), (18, [A, B], 16540)),
    'refused at week 19': (lambda r: reasons(r, 'natural'), {A: DUTY, B: DUTY}),
    'repair at week 19': (lambda r: chosen(r, 'natural'), [(A, 2592)]),
    'return at week 19': (lambda r: (flagged(r, 'natural', 1), clear_sites(r, 'natural', 1)), ([], ['1998:1A44'])),
    'week 20 as before': (lambda r: (week_of(r, 'natural', 2)['week'], week_of(r, 'natural', 2)['team_selections'], flagged(r, 'natural', 2)), (20, [], [])),
    'no call-up screen': (lambda r: [i for i, (x, y) in enumerate(zip(week_of(r, 'natural')['screens'], week_of(r, 'clause-off-both')['screens'])) if x != y] + [len(week_of(r, 'natural')['screens']), len(week_of(r, 'clause-off-both')['screens'])], [12, 13, 13]),
    'clause kept': (lambda r: (called(r, 'clause-yes'), week_of(r, 'clause-yes')['draws'], visit_change(r, 'clause-yes')), ([A, B], 16540, [])),
    'clause switched off': (lambda r: (called(r, 'clause-no'), week_of(r, 'clause-no')['draws'], visit_change(r, 'clause-no')), ([A], 16540, [['players15', B, 11, 1, 0]])),
    'clause same screens': (lambda r: week_of(r, 'clause-yes')['screens'] == week_of(r, 'clause-no')['screens'], True),
    'clause off both': (lambda r: called(r, 'clause-off-both'), []),
    'details tick': (lambda r: ('international √' in screen_lines(r, 'look', 2)[0], 'international √' in screen_lines(r, 'look-cleared', 4)[0]), (True, False)),
    'formation without them': (lambda r: (step(r, 'look', 2)['menu'], step(r, 'look-cleared', 4)['menu']), (['formation 2-5-2'], ['formation 3-5-2'])),
    'into the eleven': (lambda r: (B in step(r, 'into-eleven', 2)['screens'][-1][3][:11], step(r, 'into-eleven', 2)['menu'], reasons(r, 'into-eleven')), (True, ['formation 2-5-1'], {A: DUTY, B: DUTY})),
    'release': (lambda r: ([c for c in step(r, 'release', 2)['changes'] if c[:2] == ['players15', B]][:1], flagged(r, 'release', 1)), ([['players15', B, 0, 73, 0]], [])),
    'listed': (lambda r: (step(r, 'list', 2)['changes'], flagged(r, 'list', 1)), ([['players15', B, 13, 0, 2]], [])),
    'contract': (lambda r: (step(r, 'contract-flagged', 2)['players'][str(B)]['flags'], step(r, 'contract-flagged', 2)['players'][str(B)]['games_left']), (3, 116)),
    'injured': (lambda r: (reasons(r, 'injured')[A], flagged(r, 'injured', 1)), (['fitness 0'] + DUTY, [])),
    'suspended': (lambda r: (reasons(r, 'suspended')[A], flagged(r, 'suspended', 1), week_of(r, 'suspended', 1)['players'][str(A)]['flags']), (['suspended'] + DUTY, [], 1)),
    'moved': (lambda r: (flagged(r, 'moved', 1), [c[3] for c in week_of(r, 'moved', 1)['calls'] if c[1] == B]), ([], ['1998:1A44'])),
    'friendly': (lambda r: (week_of(r, 'friendly', 1)['calendar'][0], flagged(r, 'friendly', 1)), (1, [])),
    'no match keeps it': (lambda r: (flagged(r, 'no-match', 1), week_of(r, 'no-match', 1)['draws'], flagged(r, 'no-match', 2)), ([A, B], 15098, [])),
    'no match from place 81': (lambda r: (week_of(r, 'no-match-place-100', 1)['place'], flagged(r, 'no-match-place-100', 1), week_of(r, 'no-match-place-100', 1)['draws'], clear_sites(r, 'no-match-place-100', 1)), (100, [], 15098, ['1998:1A44'])),
    'own list with a match': (lambda r: (clear_sites(r, 'own4-match', 0), flagged(r, 'own4-match')), (['1998:185F'], [A, B])),
    'own list without': (lambda r: (clear_sites(r, 'own4-no-match', 0), flagged(r, 'own4-no-match')), ([], [B, 3584])),
    'season week 55': (lambda r: (week_of(r, 'season')['week'], week_of(r, 'season')['before']['flagged'], flagged(r, 'season'), reasons(r, 'season', 0)[A], rating(r, 'season', A, 0)), (55, [A, B], [], DUTY, [0, 3, 212, 213])),
    'rating on duty': (lambda r: (rating(r, 'rating-duty', B), week_of(r, 'rating-duty', 1)['draws']), ([0, 3, 200, 201], 21276)),
    'rating without': (lambda r: (rating(r, 'rating-free', B), week_of(r, 'rating-free', 1)['draws']), ([0, 1, 200, 200], 21442)),
    'called again': (lambda r: [c[1:5] for c in week_of(r, 'twice-week6')['calls'] if c[0] == '6D04' and c[1] == A], [[A, 3, 255, 45]]),
    'abroad return at week 19': (lambda r: (week_of(r, 'abroad-long', 5)['week'], week_of(r, 'abroad-long', 5)['calendar'][1], flagged(r, 'abroad-long', 5), rating(r, 'abroad-long', 2436, 5)), (19, 100, [], [0, 3, 198, 199])),
    'season end': (lambda r: [(w['week'], w['calendar'][1], w['before']['flagged'], w['after']['flagged']) for w in weeks(r['season-long'])[2:5]], [(57, 0, [A], [A]), (58, 0, [A], [A]), (1, 92, [A], [])]),
    'the same images without the delays': (lambda r: [week_of(r, a, i)['image_sha256'] == week_of(r, b, i)['image_sha256'] for a, b, n in (('long', 'natural', 3), ('season-long', 'season', 1), ('abroad-long', 'abroad', 5)) for i in range(n)], [True] * 9),
    'abroad call-up': (lambda r: (week_of(r, 'abroad', 4)['week'], week_of(r, 'abroad', 4)['after']['club'], flagged(r, 'abroad', 4)), (18, 122, [2436])),
}


def claim_problems(rows):
    out = []
    for name, (read, value) in CLAIMS.items():
        try:
            got = read(rows)
        except (KeyError, IndexError, StopIteration) as error:
            out.append(f'{name}: {type(error).__name__}')
            continue
        if got != value:
            out.append(f'{name}: the records give {got}')
    return out


def site_problems(rows, reads=None):
    allowed = {('read', s) for s in (READS if reads is None else reads)}
    allowed |= {('read', '232A:00EA'), ('read', '232A:010F'), ('write', '232A:00F1'), ('write', '232A:0116'),
                ('write', '24BC:0237')}
    return [f'{name}: {kind} at {site}' for name, row in rows.items() for kind, site, _ in row.get('sites', [])
            if (kind, site) not in allowed]


def problems(rows, rules=RULES):
    out = claim_problems(rows) + site_problems(rows)
    for name, row in rows.items():
        out += week_problems(name, row, rules)
    return out


def main():
    rows, seen = load()
    out = static_problems() + problems(rows)
    if seen != DIGESTS:
        out.append(f'records changed, added or missing: {sorted(set(seen.items()) ^ set(DIGESTS.items()))[:6]}')
    if out:
        raise SystemExit('T679 FAILED:\n  ' + '\n  '.join(out[:30]))
    print(f'T679 ok: {len(READS)} reads, {len(BIT_OPS)} sets and clears, {len(WHOLE)} whole-record sites; '
          f'{len(rows)} scenarios, {sum(len(weeks(r)) for r in rows.values())} weeks, {len(CLAIMS)} claims')


if __name__ == '__main__':
    main()
