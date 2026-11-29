#!/usr/bin/env python3
"""T125: the transfer purchase's charge posting.

`--check` validates the committed session (chain, digests, producer identity)
and re-derives the week statement from its own text: every row, both totals,
the club funds and the arithmetic that binds them to the pre-week 452,000.

`parse_statement`/`verify` are importable so the tests can mutate a parsed
grid and watch the derivation refuse it - the check must not accept a
statement whose rows stop adding up.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT/'runs/T125/session-r0004'
REFUSED = 'BID REFUSED'
CONTRACT = 'PLAYER CONTRACT'
ACCEPTED = 'CONTRACT ACCEPTED'
# the grid wraps the words: the acknowledgement line reads
# 'CONTRACT DISCUSSIONS' above 'AGREEMENT....'
AGREEMENT = 'AGREEMENT'

# [confirmed:T125 session-r0004] the witnessed purchase's own numbers
FEE = 370_000
SIGNING_ON = 37_000
WEEKLY_WAGE = 740
FUNDS_BEFORE = 452_000
# [confirmed:T81] the same friendly week without the purchase
NO_PURCHASE_OUT = 69_270

IN_ROWS = ('Gate receipts', 'Prize money', 'TV coverage', 'Radio coverage',
           'Players sold', 'Sponsorship', 'Directors hand-out')
OUT_ROWS = ('Player salaries', 'Win bonuses', 'Staff salaries',
            'Ground maintenance', 'Players bought', 'Contracts', 'Interest',
            'Sundries')
LABELS = IN_ROWS + OUT_ROWS + ('TOTAL IN', 'TOTAL OUT', 'Club funds')
# the funds row's second panel is not a statement row, but its digits must
# not be read into the funds
CUTS = LABELS + ('Overdraft facility',)


def _value(line, label):
    """The digits of a row, read from the grid's own cells: box characters
    and gutters sit between digit groups, so the digits are collected and the
    value ends at the next label on the same line."""
    after = line.split(label, 1)[1]
    for other in CUTS:
        if other == label:
            continue
        head, sep, _ = after.partition(other)
        if sep:
            after = head
    digits = re.sub(r'[^0-9,]', '', after).strip(',')
    return int(digits.replace(',', '')) if digits else 0


def parse_statement(text):
    rows = {}
    for label in LABELS:
        for line in text.split('\n'):
            if label in line:
                rows[label] = _value(line, label)
                break
        else:
            raise ValueError(f'missing row {label!r}')
    return rows


def verify(rows):
    for label in IN_ROWS + OUT_ROWS:
        if rows[label] < 0:
            raise ValueError(f'{label} is negative')
    if sum(rows[label] for label in IN_ROWS) != rows['TOTAL IN']:
        raise ValueError('the cash-in rows do not sum to TOTAL IN')
    if sum(rows[label] for label in OUT_ROWS) != rows['TOTAL OUT']:
        raise ValueError('the cash-out rows do not sum to TOTAL OUT')
    if FUNDS_BEFORE + rows['TOTAL IN'] - rows['TOTAL OUT'] != rows['Club funds']:
        raise ValueError('the totals do not reconcile with the club funds')
    if rows['Gate receipts'] != rows['TOTAL IN']:
        raise ValueError('this week\'s only cash in is the gate')
    if rows['Players bought'] != FEE:
        raise ValueError(f'players bought {rows["Players bought"]} != {FEE}')
    if rows['Contracts'] != SIGNING_ON:
        raise ValueError(f'contracts {rows["Contracts"]} != {SIGNING_ON}')
    if rows['TOTAL OUT'] - (FEE + SIGNING_ON + WEEKLY_WAGE) != NO_PURCHASE_OUT:
        raise ValueError('the purchase delta is not fee + signing fee + wage')
    return rows


def _validator():
    spec = importlib.util.spec_from_file_location(
        'manual_session', ROOT/'runtime/driver/manual_session.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check():
    validator = _validator()
    # the producer identity is the session's own code_commit; a shallow CI
    # clone may not carry that commit, so it is required when reachable and
    # reported when not, never silently dropped
    import subprocess
    header = json.loads((SESSION/'session.json').read_text())
    reachable = subprocess.run(
        ['git', '-C', str(ROOT), 'cat-file', '-e', header['code_commit']],
        capture_output=True).returncode == 0
    steps = validator.validate(SESSION, source=reachable)
    if not reachable:
        print(f'producer {header["code_commit"][:12]} not in this clone: '
              f'chain and digests checked, source identity skipped')
    by_id = {}
    for step in steps:
        by_id.setdefault(step['id'], []).append(step)
    for needle, label in ((REFUSED, 'refused bid'), (CONTRACT, 'contract screen'),
                          (ACCEPTED, 'accepted contract'), (AGREEMENT, 'agreement')):
        if not any(needle in step['text'] for step in steps):
            raise ValueError(f'missing {label}')
    menu = [step for step in steps if 'PLAY NEXT GAME' in step['text']
            and f'{FUNDS_BEFORE:,}' in step['text']]
    if not menu:
        raise ValueError('no main menu showing the 452,000 funds')
    statement = [step for step in steps if 'CASH FLOW FOR' in step['text']]
    if not statement:
        raise ValueError('missing the week statement')
    if statement[0]['number'] < menu[0]['number']:
        raise ValueError('the statement precedes the purchase')
    rows = verify(parse_statement(statement[0]['text']))
    print(f'purchase: {REFUSED!r} then {ACCEPTED!r}, funds still '
          f'{FUNDS_BEFORE:,} at the menu')
    for label in ('Gate receipts', 'Player salaries', 'Staff salaries',
                  'Ground maintenance', 'Players bought', 'Contracts'):
        print(f'  {label:<20} {rows[label]:>9,}')
    print(f'  {"TOTAL IN":<20} {rows["TOTAL IN"]:>9,}')
    print(f'  {"TOTAL OUT":<20} {rows["TOTAL OUT"]:>9,}')
    print(f'  {"Club funds":<20} {rows["Club funds"]:>9,}')
    print('purchase posting: ready')
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        return check()
    parser.error('nothing to do: pass --check')


if __name__ == '__main__':
    sys.exit(main())
