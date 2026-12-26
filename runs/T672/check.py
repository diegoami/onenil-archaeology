#!/usr/bin/env python3
"""T672 / F667: the week's questions answered the other way. `--check` needs no original: it reads the committed records
and listings, holds a model of each rule (`RULES`) against what the runs wrote and holds the values (`CLAIMS`)."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PINS = (
    # the wage box 06E8:3B6B: status, the offered code, the keys, the unsigned compare, the written wage
    ('seg_06E8_06.asm', '3B95', 'mov byte ptr es:[di + 0xd], 1'),
    ('seg_06E8_06.asm', '3BAB', 'call far 1B55:49D7'),
    ('seg_06E8_06.asm', '3C64', 'cmp byte ptr [0xde88], 1'),
    ('seg_06E8_06.asm', '3CBD', 'jae 0x3cc0'),
    ('seg_06E8_06.asm', '3CFB', 'mov byte ptr es:[di + 9], al'),
    # the caller releases him when the box answers 0
    ('seg_01EF_01.asm', '0152', 'call far 1B55:67BD'),
    # the season's end: a signed youth of 18 or more is asked about
    ('seg_06E8_05.asm', '3237', 'jbe 0x3265'),
    ('seg_06E8_05.asm', '323C', 'cmp byte ptr es:[di + 0xd], 1'),
    ('seg_06E8_05.asm', '30EB', 'call far 1B55:67BD'),
    ('seg_06E8_05.asm', '3107', 'call far 0AB9:C0A3'),
    ('seg_06E8_05.asm', '311A', 'mov byte ptr es:[di + 0xd], 2'),
    # the job question: the move, then the offer byte is cleared
    ('seg_01EF_05.asm', '3ABD', 'call 0x38c0'),
    ('seg_01EF_05.asm', '3AC8', 'mov byte ptr es:[di + 0x18], 0'),
    ('seg_01EF_04.asm', '2849', 'call far 24BC:04C0'),
)

UP_KEYS, DOWN_KEYS = (5, 8), (6, 7)


def step(code, key, rules):
    if key in (9, 11):  # Home, PgUp (F648 §2)
        return 1
    if key in (10, 12):  # End, PgDn (F648 §2)
        return 255
    if key in rules['up_keys']:
        return code % 255 + 1
    if key in rules['down_keys']:
        return (code - 2) % 255 + 1
    return code


def signed(byte):
    return byte - 256 if byte > 127 else byte


def halved(byte):
    """`27E1`: max(1, the signed byte / 2), towards zero."""
    return max(1, int(signed(byte) / 2))


RULES = {
    'up_keys': UP_KEYS, 'down_keys': DOWN_KEYS,
    'accepts': lambda offered, demanded: offered >= demanded,
    'esc_releases': True,
    'halve': halved,
    'weeks_per_year': 58,
    'fee_weeks': 50,
    'offer_cleared_on_no': True,
}


def box(start, demand, keys, rules):
    """The wage box over its keys: ([offered, demanded] at each Return, the accepted code or None, the codes drawn)."""
    code, at, returns, drawn = start, 0, [], [start]
    while at < len(keys):
        key = keys[at]
        at += 1
        if key == 1:
            return returns, None, drawn
        code = step(code, key, rules)
        if key == 2:
            returns.append([code, demand])
            at += 1  # the message's key
            if rules['accepts'](code, demand):
                return returns, code, drawn
        drawn.append(code)
    raise ValueError('the keys end inside the box')


# scenario: (record, draws of each week)
CLAIMS = {
    'weeks': {
        'trial-escape': ('weeks-r0001', [23018, 22636]),
        'trial-proposed': ('weeks-r0001', [23018, 22636]),
        'trial-other': ('weeks-r0001', [23018, 22636]),
        'trial-low': ('weeks-r0001', [23018, 22636]),
        'offer-no': ('weeks-r0001', [15656, 21430]),
        'offer-yes': ('weeks-r0001', [15666, 21430]),
        't704-trial-retry': ('weeks-r0004', [21706]),
        'keep-no': ('weeks-r0002', [9267, 10713, 23156]),
        'keep-yes': ('weeks-r0002', [9267, 10717, 23276]),
    },
    # scenario: (player, the code shown first, the code demanded, the code accepted)
    'boxes': {
        'trial-escape': (3532, 73, 73, None),
        'trial-proposed': (3532, 73, 73, 73),
        'trial-other': (3532, 73, 73, 83),
        'trial-low': (3532, 73, 73, 73),
        't704-trial-retry': (3590, 39, 38, 255),
        'keep-no': (3872, 58, 62, 62),
        'keep-yes': (3872, 58, 62, 62),
    },
    # the wage shown for a code (2 W[code], F203)
    'wages': {1: 2, 39: 78, 255: 38000, 58: 116, 62: 124, 63: 126, 73: 156, 83: 176},
    # the contract of the kept youth: weeks, the wage code, the fee posted
    'contract': (174, 58, 5800),
    'offer': {'old': 130, 'new': 122, 'new_person': 177, 'funds': 496000, 'bytes': 112,
              # the changes inside names: (block, offset, length, bytes changed); the two swaps; the new player's place
              'text': [('[DS:DCD4]', 177, 1, 1), ('[DS:DCD4]', 330, 1, 1), ('[DS:DCCC]', 1947, 11, 8),
                       ('[DS:DCCC]', 3630, 11, 8), ('[DS:D7AA]', 2139, 1, 1)],
              'exchanged': [['[DS:DCD4]', 177, 330], ['[DS:DCCC]', 1947, 3630]], 'move_draws': 10},
    # r0003 runs three arms again and names the draws inside each question: (size, the routine that asks)
    'draws': {
        ('trial-proposed', 0): [(6, '1B55:49F4'), (6, '1B55:49FC')],
        ('keep-yes', 1): [(4, '0AB9:C11B'), (6, '1B55:49F4'), (6, '1B55:49FC'), (3, '0AB9:C227')],
        ('offer-yes', 0): [(21, '1B55:5E6B'), (16, '1B55:6203'), (3, '1B55:6211'), (2, '1B55:6219'), (3, '1B55:5378'),
                           (3, '1B55:5380'), (32, '1B55:5C4A'), (16, '1B55:5C58'), (3, '1B55:65FF'), (199, '01EF:2E7E')],
    },
    # arms whose weeks are one image
    'same_images': [('trial-proposed', 'trial-low')],
}


# where the names are, as a byte list's table writes a place (rule 14): no record may give a value there
TEXT_TABLES = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')


def in_text(table, row, offset):
    if table in TEXT_TABLES:
        return True
    if table == 'best':  # `[DS:DCC0]`: the initial of each best-player entry
        return offset in (32, 38, 44)
    if table == '[DS:DCE2]':  # the transfer log: the initial of each entry
        return offset % 0x233A % 18 == 0
    return False


TEXT_KEYS = {'block', 'offset', 'length', 'changed'}


def digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def text_problems(records):
    """No value in a name, no screen line: every byte list is outside the names, every change inside them is a place,
    a length and digests, and a team repair keeps only the digest of the line it answered."""
    out = []
    for name, data in records.items():
        for scenario_name, s in data['scenarios'].items():
            where = f'{name} {scenario_name}'
            lists = [s.get('visit', {}).get('changes', [])]
            texts = list(s.get('visit', {}).get('changes_text', []))
            for week in s['weeks']:
                for q in week['questions']:
                    lists += q.get('written', {}).values()
                    for entries in q.get('written_text', {}).values():
                        texts += entries
                for t in week['team_selections']:
                    if 'refusal' in t or not digest(t.get('refusal_sha256')):
                        out.append(f'{where}: a screen line in a team repair')
            for table, row, offset, *_ in (r for rows in lists for r in rows):
                if in_text(table, row, offset):
                    out.append(f'{where}: a value inside a name, {table} {row}+{offset}')
            for entry in texts:
                digests = set(entry) - TEXT_KEYS
                expected = {'sha256_before', 'sha256_after'} if entry['length'] > 1 else \
                    {'block_sha256_before', 'block_sha256_after'}
                if digests != expected or not all(digest(entry[k]) for k in digests):
                    out.append(f"{where}: a change inside a name carries {sorted(digests)}")
    return out


def load():
    records = {name: json.loads((HERE / f'{name}.json').read_text())
               for name in ('weeks-r0001', 'weeks-r0002', 'weeks-r0003', 'weeks-r0004')}
    return records


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def scenario(records, claims, name):
    return records[claims['weeks'][name][0]]['scenarios'][name]


def keys_of(week, routine):
    return [key for who, key, *_ in week['keys'] if who == routine]


def run_problems(records, claims):
    out = []
    for name, (_, draws) in claims['weeks'].items():
        s = scenario(records, claims, name)
        if not s.get('done'):
            out.append(f'{name}: not finished')
            continue
        if [w['draws'] for w in s['weeks']] != draws:
            out.append(f"{name}: draws {[w['draws'] for w in s['weeks']]}")
        for n, (week, plan) in enumerate(zip(s['weeks'], s['plan']['weeks']), 1):
            if week['unused_keys'] or week['unsupported']:
                out.append(f'{name} week {n}: keys left or an unsupported service')
            for routine, keys in plan.items():
                if keys_of(week, routine) != keys:
                    out.append(f'{name} week {n}: {routine} took other keys than planned')
        if s['menu_keys'] and [k[1] for k in s['menu_keys']] != s['plan']['visit']:
            out.append(f'{name}: other menu keys')
        control = s['control']
        if control:
            c = scenario(records, claims, control)
            if c['start_image_sha256'] != s['start_image_sha256'] or \
                    c['weeks'][0]['first_draw'] != s['weeks'][0]['first_draw']:
                out.append(f'{name}: not from the start of {control}')
    retry = scenario(records, claims, 't704-trial-retry')
    t704 = json.loads((ROOT / 'runs/T704/weeks2/week-09.json').read_text())
    if retry['start_image_sha256'] != t704['actions'][0]['image_sha256']:
        out.append('T704 trial: start does not match the hire')
    if retry['weeks'][0]['image_sha256'] != '9bf40bc47fc6e06c27d1a82809ede378864ca4b46ecf70753deb3999faa369af':
        out.append('T704 trial: the signed week image differs')
    for a, b in claims['same_images']:
        left, right = (scenario(records, claims, n)['weeks'] for n in (a, b))
        if [w['image_sha256'] for w in left] != [w['image_sha256'] for w in right]:
            out.append(f'{a} and {b}: other images')
    images = {}
    for name in claims['weeks']:
        week = scenario(records, claims, name)['weeks'][0]
        images[name] = week['image_sha256']
    for name in claims['weeks']:
        control = scenario(records, claims, name)['control']
        if control and not name.startswith('keep') and images[name] == images[control]:
            out.append(f'{name}: the answer leaves the control\'s week')
    return out


def released_rows(rows, player, before_count):
    """The release `67BD` and the count: both rows of the player cleared, the list word gone, the count one less."""
    problems = []
    for table, row, offset, before, after in rows:
        if table in ('players8', 'players15'):
            if row != player or after:
                problems.append(f'{table} {row}+{offset} is not cleared')
        elif table == 'clubs':
            if (offset, before, after) != (50, before_count, before_count - 1):
                problems.append(f'club {row}+{offset}: {before} to {after}')
        elif table == 'game':
            if offset not in (88, 89) or after or before != (player >> 8 * (offset - 88) & 255):
                problems.append(f'game+{offset}: {before} to {after}')
        else:
            problems.append(f'{table} written')
    if {r[0] for r in rows} != {'players8', 'players15', 'clubs', 'game'}:
        problems.append(f'the release writes {sorted({r[0] for r in rows})}')
    return problems


def box_problems(records, claims, rules):
    out, wages = [], {}
    for name, (player, start, demand, accepted) in claims['boxes'].items():
        week = scenario(records, claims, name)['weeks'][0]
        q = week['questions'][0]
        values = q['values']
        if q['routine'] != '3B6B' or (values['player'], values['code'], values['demand_code']) != (player, start, demand):
            out.append(f'{name}: another box {values}')
            continue
        if values['age'] > 17 or (values['status'], values['weeks']) != (3, 0):
            out.append(f'{name}: not a trialist whose weeks ran out')
        try:
            returns, got, drawn = box(start, demand, keys_of(week, '3B6B'), rules)
        except ValueError as error:
            out.append(f'{name}: {error}')
            continue
        if returns != values.get('return_pressed', []) or got != accepted or values['answer'] != (got is not None):
            out.append(f'{name}: the model answers {got} after {returns}')
        if len(drawn) != len(values['wage_shown']):
            out.append(f"{name}: {len(values['wage_shown'])} boxes drawn, the model {len(drawn)}")
        for code, wage in zip(drawn, values['wage_shown']):
            if wages.setdefault(code, wage) != wage:
                out.append(f'{name}: code {code} shows two wages')
        if q['draws']['first-wait'] - q['draws']['entry'] != 2:
            out.append(f'{name}: the demand is not two draws before the first key')
        opened, answered, done = (q['written'][k] for k in ('entry to first-wait', 'first-wait to returned',
                                                            'returned to slot-done'))
        if [r for r in opened if r[0] != 'seed'] != [['players15', player, 13, 3, 1]]:
            out.append(f'{name}: opening the box writes {opened}')
        released = rules['esc_releases'] and got is None
        expected = [] if got is None else [['players15', player, 9, 20, got]]
        if answered != expected:
            out.append(f'{name}: the answer writes {answered}')
        if released:
            count = next((r[3] for r in done if r[0] == 'clubs'), 0)
            out += [f'{name}: {p}' for p in released_rows(done, player, count)]
        elif done:
            out.append(f'{name}: the caller writes {len(done)} bytes')
    for code, wage in claims['wages'].items():
        if wages.get(code) != wage:
            out.append(f'code {code}: wage {wages.get(code)}, not {wage}')
    ordered = [wages[c] for c in sorted(wages)]
    if ordered != sorted(ordered):
        out.append('the wage does not rise with the code')
    return out


def word(rows, table, row, offset, width):
    """(before, after) of a field from its differing bytes; a byte that did not differ counts 0 on both sides."""
    by = {o: (a, b) for t, r, o, a, b in rows if t == table and r == row}
    return tuple(sum(by.get(offset + k, (0, 0))[side] << 8 * k for k in range(width)) for side in (0, 1))


def keep_problems(records, claims, rules):
    out = []
    no = scenario(records, claims, 'keep-no')['weeks'][1]['questions'][0]
    yes = scenario(records, claims, 'keep-yes')['weeks'][1]['questions'][0]
    player = claims['boxes']['keep-no'][0]
    for name, q in (('keep-no', no), ('keep-yes', yes)):
        v = q['values']
        if q['routine'] != '30CB' or (v['player'], v['age'], v['status']) != (player, 18, 1):
            out.append(f'{name}: another question {v}')
    if no['values']['keep_answer'] != 0 or yes['values']['keep_answer'] != 1:
        out.append('the keep answers are not no and yes')
    if 'contract-opened' in no['draws']:
        out.append('a refused youth opens the dialog')
    done = no['written']['asked to returned']
    out += [f'keep-no: {p}' for p in released_rows(done, player, next((r[3] for r in done if r[0] == 'clubs'), 0))]
    if yes['values'].get('contract_answer') != 1:
        out.append('the dialog does not accept')
    signed_rows = yes['written']['contract-opened to contract-returned']
    weeks, code, fee = claims['contract']
    found = {(t, o): (a, b) for t, r, o, a, b in signed_rows if t == 'players15' and r == player}
    if found.get(('players15', 12)) != (0, weeks) or weeks % rules['weeks_per_year'] or \
            found.get(('players15', 13)) != (1, 0) or found.get(('players15', 9), (0, 0))[1] != code:
        out.append(f'the signed contract is {found}')
    if word(signed_rows, 'finance', 0, 58, 4) != (0, fee) or fee != rules['fee_weeks'] * claims['wages'][code]:
        out.append(f"the fee is {word(signed_rows, 'finance', 0, 58, 4)}")
    if yes['draws']['contract-returned'] - yes['draws']['contract-opened'] != 4:
        out.append('the dialog takes another number of draws')
    for key in ('entry to first-wait', 'first-wait to asked', 'asked to contract-opened', 'contract-returned to returned'):
        if yes['written'][key]:
            out.append(f'keep-yes writes {key}')
    return out


def refused_then_escape_problems(records):
    """The first plan of the keep runs signs at the wage shown: refused, then the oracle's Escape."""
    out = []
    for name in ('keep-no', 'keep-yes'):
        s = records['weeks-r0001']['scenarios'][name]
        first, second = s['weeks'][0], s['weeks'][1]
        v = first['questions'][0]['values']
        if v['return_pressed'] != [[58, 62]] or v['answer'] != 0 or \
                'Escape' not in [a for a, *_ in first['oracle_keys']] or second['questions']:
            out.append(f'r0001 {name}: not a refused wage followed by the release')
    return out


def offer_problems(records, claims, rules):
    out = []
    c = claims['offer']
    no, yes = (scenario(records, claims, n)['weeks'][0] for n in ('offer-no', 'offer-yes'))
    q_no, q_yes = no['questions'][0], yes['questions'][0]
    cleared = [['game', 0, 25, c['new'], 0]]
    for name, q in (('offer-no', q_no), ('offer-yes', q_yes)):
        if q['written']['entry to first-wait'] or q['written']['first-wait to answered']:
            out.append(f'{name}: written before the answer')
        if q['written']['moved to returned'] != (cleared if rules['offer_cleared_on_no'] or name == 'offer-yes' else []):
            out.append(f"{name}: after the answer writes {q['written']['moved to returned']}")
    if q_no['written']['answered to moved'] or q_no['values']['answer'] != 0 or q_yes['values']['answer'] != 1:
        out.append('no moves something, or the answers are wrong')
    if yes['draws'] - no['draws'] != c['move_draws'] or \
            q_yes['draws']['moved'] - q_yes['draws']['answered'] != c['move_draws']:
        out.append('the move takes another number of draws')
    rows = q_yes['written']['answered to moved']
    text = q_yes['written_text']['answered to moved']
    total = len(rows) + sum(e['changed'] for e in text)
    if total != c['bytes']:
        out.append(f'the move writes {total} bytes')
    if [(e['block'], e['offset'], e['length'], e['changed']) for e in text] != c['text']:
        out.append('the move changes other places of the names')
    if q_yes['exchanged'] != c['exchanged']:
        out.append(f"the names exchanged are {q_yes['exchanged']}")
    swapped = {e['offset']: (e.get('sha256_before'), e.get('sha256_after')) for e in text if e['block'] == '[DS:DCCC]'}
    if len(swapped) != 2 or list(swapped.values())[0] != list(swapped.values())[1][::-1]:
        out.append('the two surnames do not change places')
    by = {(t, r, o): (a, b) for t, r, o, a, b in rows}
    old, new, person = c['old'], c['new'], c['old']
    expected = {
        ('DS:DCBA', 0, 0): (old, new),
        ('staff', person, 0): (old, new), ('staff', person, 1): (0, old),
        ('staff', new, 0): (new, 0), ('staff', new, 1): (0, new),
        ('staff', c['new_person'], 0): (0, old),
        ('clubs', new - 1, 40): (new, person), ('clubs', old - 1, 40): (person, c['new_person']),
        ('game', 0, 27): (64, 60), ('game', 0, 28): (14, 0), ('game', 0, 29): (1, yes['week_byte_after'] + 1),
    }
    out += [f'the move: {k} {by.get(k)}, not {v}' for k, v in expected.items() if by.get(k) != v]
    finance = {o: b for t, r, o, a, b in rows if t == 'finance' and r == 0}
    if any(b for o, b in finance.items() if not 82 <= o < 86):
        out.append('the finance record is not cleared but for the funds')
    funds = word(rows, 'finance', 0, 82, 4)[1]
    if funds != c['funds']:
        out.append(f'the new funds are {funds}')
    keys = [(r, a, b) for t, r, o, a, b in rows if t == 'players15' and o == 6 and r != 2139]
    bad = [(r, a, b) for r, a, b in keys if rules['halve'](a) != b]
    if len(keys) < 15 or bad:
        out.append(f'the new squad is not halved: {bad[:3]}')
    return out


def again_problems(records, claims):
    """The third run repeats the earlier weeks' images and names the draws."""
    out = []
    again = records['weeks-r0003']['scenarios']
    for name, s in again.items():
        first = scenario(records, claims, name)
        if [w['image_sha256'] for w in s['weeks']] != [w['image_sha256'] for w in first['weeks']]:
            out.append(f'r0003 {name}: other weeks')
    for (name, number), expected in claims['draws'].items():
        calls = [(n, callers[2]) for n, callers in again[name]['weeks'][number]['questions'][0]['draw_calls']]
        if calls != expected:
            out.append(f'{name} week {number + 1}: the draws are {calls}')
    return out


def problems(records, claims=CLAIMS, rules=RULES):
    return (pin_problems() + text_problems(records) + run_problems(records, claims) + box_problems(records, claims, rules)
            + keep_problems(records, claims, rules) + offer_problems(records, claims, rules)
            + refused_then_escape_problems(records) + again_problems(records, claims))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T672: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
