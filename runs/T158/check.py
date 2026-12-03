#!/usr/bin/env python3
"""T158: the form panel's tie order, as the listing gives it (F158).

The rows are cleared at the start of every league week (01EF:4D34-4D53) and rebuilt during
the matchday. 1B55:421A lists the fixtures - the home clubs in the round-start table order
DS:D7D6 - and 0AB9:EAB6 processes them in two passes (review #338): first the fixtures with a
flagged club (byte 0x3A: the human clubs every week; week.md step 13), shown through 0AB9:E1F2,
then the rest; each pass in list order. Per fixture the result routine 1B55:2301 updates the two
clubs' counters and runs sub_210F for the home club, then the away club; a row is taken only by
a strictly greater count (sub_210F's `jae` skip).

--check rebuilds round 4 of the T54 session (the committed grids; the round-3 table, step-0090,
as the order the F41 re-sort leaves in D7D6; the human club's match, the round's one shown match
at step-0114, in the first pass) and must reproduce the four recorded rows of step-0124 exactly,
and its self-test must show the pass split acting on a tie (the witness has none across it).
--mutation must refuse the alternatives: the round-4 grid's display order, a non-strict
comparison, and (with the private league file) native T154's club-id order.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT / 'runs/T54/session-r0001'
spec = importlib.util.spec_from_file_location('t153', ROOT / 'runs/T153/check.py')
t153 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t153)

TABLE_ROW = re.compile(r'│\s*(\d+)│ (.+?)-* │')
HUMAN = 'Blackburn R'        # T54's managed club (step-0112's TEAM screen); byte 0x3A is set for it
SHOWN = 114                  # round 4's one shown match at half time (Coventry City v Blackburn R)
CATEGORIES = (('Consecutive wins', t153.CONSEC_WINS), ('Consecutive defeats', t153.CONSEC_DEFEATS),
              ('Games without a win', t153.WITHOUT_WIN), ('Games without defeat', t153.WITHOUT_DEFEAT))


def table_order(step):
    text = json.loads((SESSION / f'step-{step:04d}.json').read_text())['text']
    return [m.group(2).strip('-').strip() for m in TABLE_ROW.finditer(text)]


def processing_order(last, order, flagged):
    """0AB9:EAB6: the fixtures of 1B55:421A's list (home clubs in D7D6 order), those with a
    flagged club first (pass 2, shown), then the rest (pass 3); each pass in list order."""
    listed = sorted(last, key=lambda r: order.index(r['home']))
    shown = [r for r in listed if r['home'] in flagged or r['away'] in flagged]
    return shown + [r for r in listed if r not in shown]


def rebuild(rounds, order, strict=True, fixture_order=None, flagged=(HUMAN,)):
    """The form rows after the last round: the counters over every round (sub_223F, order-
    independent), the rows rebuilt during the last round in processing order, home then away."""
    last = rounds[-1]['results']
    before = t153.derive(rounds[:-1])
    fixtures = (fixture_order(last) if fixture_order
                else processing_order(last, order, flagged))
    counters = {c: list(v) for c, v in before.items()}
    rows = {label: (None, 0) for label, _ in CATEGORIES}       # cleared at the week's start
    for res in fixtures:                                       # 0AB9:E679 -> 1B55:2301, per fixture
        for club in (res['home'], res['away']):
            counters.setdefault(club, [0, 0, 0, 0])
        _apply(counters, res)
        for club in (res['home'], res['away']):                # sub_210F: home, then away
            for label, index in CATEGORIES:
                holder, value = rows[label]
                v = counters[club][index]
                if v > value or (not strict and v >= value and v > 0):
                    rows[label] = (club, v)
    return {label: {'club': c, 'count': v} for label, (c, v) in rows.items() if c}


def _apply(counters, res):
    """One match's counter update, exactly T153's derive() for a single result."""
    one = t153.derive([{'results': [res]}])
    for club in (res['home'], res['away']):
        c, o = counters[club], one[club]
        for i in range(4):
            c[i] = c[i] + 1 if o[i] else 0


def self_test():
    """The pass split acts: a synthetic round of two home wins from nothing, the human club's
    match listed second, ties on consecutive wins; the split gives the row to the human club,
    the plain list order to the other."""
    res = lambda h, a: {'home': h, 'away': a, 'home_goals': 1, 'away_goals': 0}
    rounds = [{'results': [res('A', 'B'), res(HUMAN, 'C')]}]
    order = ['A', 'B', HUMAN, 'C']
    split = rebuild(rounds, order)['Consecutive wins']['club']
    plain = rebuild(rounds, order, flagged=())['Consecutive wins']['club']
    if (split, plain) != (HUMAN, 'A'):
        raise SystemExit(f'T158 self-test FAILED: split {split}, plain {plain}')


def club_ids():
    """The clubs' ids (the league file's name order + 1), only for the id-order mutation; skips
    without the private league file."""
    dat = (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes()
    return {dat[118 + 16 * i + 1:118 + 16 * i + 1 + dat[118 + 16 * i]].decode('latin1'): i + 1
            for i in range(176)}


def run(mutation=None):
    steps = t153.session_steps()
    rounds = t153.parse_rounds(steps)
    recorded = t153.parse_form(steps)
    order = table_order(90)                                    # the round-3 table (F41's D7D6)
    if len(order) != 16:
        raise SystemExit(f'the round-3 table holds {len(order)} clubs')
    shown = [r for r in rounds[-1]['results'] if HUMAN in (r['home'], r['away'])]
    text = json.loads((SESSION / f'step-{SHOWN:04d}.json').read_text())['text'].upper()
    if len(shown) != 1 or 'LEAGUE MATCH #4' not in text or '---- HALF TIME ----' not in text or \
            not all(c.upper() in text for c in (shown[0]['home'], shown[0]['away'])):
        raise SystemExit(f'step-{SHOWN:04d} is not the human club\'s round-4 match {shown}')
    if mutation == 'display order':
        return recorded, rebuild(rounds, order, fixture_order=lambda last: list(last))
    if mutation == 'club id order':                        # native T154's fitted order
        ids = club_ids()
        counters = t153.derive(rounds)
        rows = {}
        for label, index in CATEGORIES:
            holder, value = None, 0
            for club in sorted(counters, key=lambda c: ids[c]):
                if counters[club][index] > value:
                    holder, value = club, counters[club][index]
            if holder:
                rows[label] = {'club': holder, 'count': value}
        return recorded, rows
    if mutation == 'non-strict':
        return recorded, rebuild(rounds, order, strict=False)
    return recorded, rebuild(rounds, order)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true')
    a = ap.parse_args()
    recorded, derived = run()
    if derived != recorded:
        raise SystemExit(f'T158 FAILED: derived {derived} != recorded {recorded}')
    self_test()
    print('T158 ok: the four form rows rebuilt in processing order (the human club\'s match first, '
          'then home clubs in the round-3 table order; home then away; strict) equal step-0124; '
          'the pass split acts on a synthetic tie')
    if a.mutation:
        muts = ['display order', 'non-strict']
        if (ROOT / '.cache/One-Nil96/ENGL-95.DAT').exists():
            muts.append('club id order')
        else:
            print('club id order mutation skipped: no league file under .cache')
        for m in muts:
            rec, der = run(m)
            if der == rec:
                raise SystemExit(f'mutation NOT refused: {m}')
            diff = {k: der.get(k) for k in rec if der.get(k) != rec[k]}
            print(f'mutation refused ({m}): {diff}')


if __name__ == '__main__':
    main()
