#!/usr/bin/env python3
"""T663: the claims of F658 against the record. No original file is read.

    python3 runs/T663/check.py --check

Each claim takes its rule as parameters; tests/static/test_market_endings.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, FINANCE, CLUBS = '[DS:DE84]', '[DS:DCC4]', '[DS:D7C2]'
FUNDS, OVERDRAFT, START_BID, ASKED_WAGE, FEE = 452000, 2920000, 370000, 740, 37000


def load():
    return json.loads((HERE / 'endings-r0001.json').read_text())


def said(doc):
    """The messages in order; one that stays on the screen over several keys is counted once."""
    out, before = [], []
    for step in doc['steps']:
        now = step.get('messages', [])
        out += [m for m in now if m not in before]
        before = now
    return out


def s32(rows, offset):
    """The signed value the finance record's four bytes at `offset` hold after `rows`, which held 0."""
    new = bytearray(4)
    for block, at, _, now in rows:
        if block == FINANCE and offset <= at < offset + 4:
            new[at - offset] = now
    return int.from_bytes(new, 'little', signed=True)


def quiet_week(rec, doc):
    week = doc['week']
    return week['image_sha256'] == rec['control_week']['image_sha256'] and not week['unlike_control']


def only_seed(doc):
    return all(r[0] == SEED for r in doc['changes'])


def refused_bids(rec, seed_bytes=2, second_pending=START_BID):
    """A low bid is refused and writes only the seed, the week the control's; a second, higher bid in the same visit is then taken."""
    problems = []
    low = rec['scenarios']['bid-low']
    if said(low) != ['bid-refused'] or len(low['changes']) != seed_bytes or not only_seed(low) or not quiet_week(rec, low):
        problems.append(f'bid-low: {said(low)}, {len(low["changes"])} bytes')
    again = rec['scenarios']['bid-low-then-higher']
    if said(again)[:2] != ['bid-refused', 'contract-accepted'] or s32(again['changes'], 0x32) != second_pending:
        problems.append(f'bid-low-then-higher: {said(again)}, pending {s32(again["changes"], 0x32)}')
    return problems


def bid_of(doc):
    """The offer on the screen when Return made it: 370,000 and the keys pressed after the two Returns that open it."""
    step = {'Home': 100000, 'End': -100000, 'PgUp': 10000, 'PgDn': -10000, 'Up': 1000, 'Down': -1000}
    total = START_BID
    for s in doc['steps'][2:]:
        if s['key'] == 'Return':
            return total
        total += step[s['key']]


def money(rec, slack=20000):
    """The chairman refuses a bid exactly when it is over funds + overdraft + 20,000 (3,392,000 passes, 3,393,000 does not); a bid that passes is posted as a pending purchase."""
    problems = []
    limit = FUNDS + OVERDRAFT + slack
    for name in ('bid-over-funds', 'bid-at-limit', 'bid-over-limit', 'bid-over-overdraft'):
        doc = rec['scenarios'][name]
        bid, refused = bid_of(doc), said(doc)[:1] == ['chairman-money']
        if refused != (bid > limit):
            problems.append(f'{name}: {bid} against {limit}, {said(doc)}')
        if name == 'bid-over-funds' and (s32(doc['changes'], 0x32) != bid or not bid > FUNDS):
            problems.append(f'{name}: pending {s32(doc["changes"], 0x32)}')
        if refused and not only_seed(doc):
            problems.append(f'{name}: wrote {sorted({r[0] for r in doc["changes"]})}')
    return problems


GATES = {'bid-unwilling': ('unwilling', [[CLUBS, 6560, 18, 17]]), 'squad-30': ('enough-players', None), 'squad-no-slot': ('full-squad', None)}


def gates(rec, gates_=GATES):
    """Each gate ends the entry before the bid screen opens: its message, no draw, no byte, and the week is the changed state's own."""
    problems = []
    for name, (message, declared) in gates_.items():
        doc = rec['scenarios'][name]
        if said(doc) != [message] or any(s['draws'] for s in doc['steps']) or doc['changes'] or doc['week']['unlike_control'] or (declared and doc['declared_bytes'] != declared):
            problems.append(f'{name}: {said(doc)}, draws {[s["draws"] for s in doc["steps"]]}, {len(doc["changes"])} bytes')
    under = rec['scenarios']['squad-29']
    if 'contract-accepted' not in said(under) or s32(under['changes'], 0x32) != START_BID:
        problems.append(f'squad-29: {said(under)}')
    return problems


TERMS = {'wage-660': (660, FEE, START_BID), 'wage-640': (640, FEE, START_BID), 'wage-more': (1320, FEE, START_BID), 'wage-gives-up': (480, FEE, START_BID),
         'contract-over-overdraft': (ASKED_WAGE, FEE + 50000, START_BID + 29 * 100000)}


def terms(rec, per_wage=1, divisor=None, slack=20000):
    """An offer is offer = wage + fee // length against the player's demand, then the chairman against wage + fee + bid; the message and the writes follow."""
    problems = []
    for name, (wage, fee, bid) in TERMS.items():
        doc = rec['scenarios'][name]
        for o in doc['offers']:
            share = o['fee'] if name != 'contract-over-overdraft' else fee
            want = wage * 58 * per_wage + share // (divisor or o['length'])
            if o['offer'] != want:
                problems.append(f'{name}: offer {o["offer"]} is not {want}')
                continue
            enough = o['offer'] >= o['demand']
            if not enough:
                if 'chairman_cost' in o:
                    problems.append(f'{name}: the chairman was asked about a refused offer')
                continue
            cost = wage * 58 + share + bid
            if o['chairman_cost'] != cost or bool(o['chairman_refuses']) != (cost > FUNDS + OVERDRAFT + slack):
                problems.append(f'{name}: chairman {o["chairman_cost"]} {o["chairman_refuses"]}')
        accepted = 'contract-accepted' in said(doc)
        last = doc['offers'][-1]
        if accepted != (last['offer'] >= last['demand'] and not last['chairman_refuses']) or accepted != bool(s32(doc['changes'], 0x32)):
            problems.append(f'{name}: {said(doc)}')
        if not accepted and not only_seed(doc):
            problems.append(f'{name}: wrote {sorted({r[0] for r in doc["changes"]})}')
    return problems


def giving_up(rec, more=0):
    """The player refuses as many offers as the rounds drawn, then the discussions end; the week is the control's."""
    doc = rec['scenarios']['wage-gives-up']
    rounds = doc['offers'][0]['rounds'] + more
    problems = []
    if said(doc) != ['player-rejects'] * rounds + ['disagreement'] or [o['round'] for o in doc['offers']] != list(range(1, rounds + 1)) or not quiet_week(rec, doc):
        problems.append(f'wage-gives-up: {said(doc)}')
    return problems


def sale(rec, price=975000, mark=2):
    """Yes moves the player and books the price at once, and the next week pays it; no writes nothing and leaves him listed."""
    problems = []
    yes, no = rec['sale']['y'], rec['sale']['n']
    for answer, doc in (('y', yes), ('n', no)):
        listed = [r for r in doc['listing_changes'] if r[0] == '[DS:D7BE]']
        if [r[2:] for r in listed] != [[0, mark]] or doc['offer']['week'] != 3 or 'sell-question' not in doc['offer']['messages']:
            problems.append(f'{answer}: listing {listed}, offer {doc["offer"]["week"]}')
    if yes['offer']['draws'] != no['offer']['draws']:
        problems.append('the offer is not at the same draw in both')
    after = {w['week']: w for w in yes['weeks']}
    want = {3: (False, 17, price, 0), 4: (False, 17, 0, price)}
    for week, (in_squad, count, pending, sold) in want.items():
        got = after[week]
        if (got['in_squad'], got['count'], got['pending_sales'], got['sold']) != (in_squad, count, pending, sold):
            problems.append(f'y week {week}: {got}')
    if [r for r in yes['offer']['writes'] if r[0] == FINANCE and r[1] in (0x52, 0x53)]:
        problems.append('y: the funds move at the answer')
    if no['offer']['writes']:
        problems.append(f'n: {len(no["offer"]["writes"])} bytes written at the answer')
    for w in no['weeks']:
        if (w['in_squad'], w['count'], w['mark'], w['pending_sales'], w['sold']) != (True, 18, mark, 0, 0):
            problems.append(f'n week {w["week"]}: {w}')
    return problems


def keeper_sold(rec, first='too-few-players', after='no-goalkeeper'):
    """With the goalkeeper sold the next week does not start: PLAY GAME answers `first` once, then `after` every time."""
    doc = rec['keeper_sold']
    shown = [p['messages'][0] for p in doc['prematch'] if p['messages']]
    ok = doc['stopped_in_week'] == 4 and [w['week'] for w in doc['weeks']] == [1, 2, 3] and shown[:1] == [first] and len(shown) > 2 and set(shown[1:]) == {after}
    return [] if ok else [f'keeper: week {doc["stopped_in_week"]}, {shown}']


def own_draws(rec, subtract=True):
    """A week's own draws are the record's less the visit's; where no byte differs from the control's week they are the control's."""
    problems = []
    for name, doc in rec['scenarios'].items():
        week = doc['week']
        if not week or week['unlike_control']:
            continue
        own = week['draws'] - (sum(s['draws'] for s in doc['steps']) if subtract else 0)
        control = week.get('control_draws', rec['control_week']['draws'])
        if own != control:
            problems.append(f'{name}: {own} draws of its own, the control {control}')
    return problems


def all_problems():
    rec = load()
    return refused_bids(rec) + money(rec) + gates(rec) + terms(rec) + giving_up(rec) + sale(rec) + keeper_sold(rec) + own_draws(rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T663 ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
