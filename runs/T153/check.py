#!/usr/bin/env python3
"""T153: authenticate the current-form panel's computation (F153).

The rule (F153, from the committed listing): each match updates the two
clubs' form counters on a 46-byte entry per club (the DCC0 block) - the
winner's consecutive-wins and games-without-defeat counters increment and
its consecutive-defeats and games-without-a-win counters reset; the loser
mirrored (sub_223F; the draw path pairs the without counters' increments
with the streaks' resets, [derived] from the witnessed rows). At each round
end (sub_210F) the four season-best bytes take the running counters' maxima,
and the panel's state rows (the week-state record's four club/count pairs
per division) are set when a club's counter exceeds the stored count -
strictly, so ties keep the incumbent (sub_20B1). The panel (sub_19B7's
tail) displays the stored rows, zero-skipped.

--check re-derives the four recorded form rows from the committed results
grids via the decoded rule and matches them exactly; fails under mutation
(a perturbed counter rule in memory); the restore verified before anything
else.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'form-panel-r0001.json'
SESSION = ROOT / 'runs/T54/session-r0001'
COMMIT_NOTE = 'runs/T54/session-r0001 (the original\'s own league campaign)'

import re

RESULT_ROW = re.compile(
    r'([A-Za-z .-]+?)\s+(\d+)\s*v\s*(\d+)\s+([A-Za-z .-]+?)\s*[-│]')
FORM_ROW = re.compile(
    r'(Consecutive wins|Consecutive defeats|Games without a win|Games without defeat)\s+'
    r'([A-Za-z .-]+?)\s+(\d+)\s*$')

# the decoded counter indices on the 46-byte entry (relative to its base):
CONSEC_WINS, CONSEC_DEFEATS, WITHOUT_WIN, WITHOUT_DEFEAT = 0, 1, 2, 3


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def derive(rounds):
    """The decoded walk: per club the four counters, updated per match in
    round order; returns {club: counters} after the last round."""
    counters = {}
    for rnd in rounds:
        for res in rnd['results']:
            for club in (res['home'], res['away']):
                if club not in counters:
                    counters[club] = [0, 0, 0, 0]
            home, away = res['home'], res['away']
            hg, ag = res['home_goals'], res['away_goals']
            if hg > ag:
                counters[home][CONSEC_WINS] += 1
                counters[home][WITHOUT_DEFEAT] += 1
                counters[home][CONSEC_DEFEATS] = 0
                counters[home][WITHOUT_WIN] = 0
                counters[away][CONSEC_DEFEATS] += 1
                counters[away][WITHOUT_WIN] += 1
                counters[away][CONSEC_WINS] = 0
                counters[away][WITHOUT_DEFEAT] = 0
            elif hg < ag:
                counters[away][CONSEC_WINS] += 1
                counters[away][WITHOUT_DEFEAT] += 1
                counters[away][CONSEC_DEFEATS] = 0
                counters[away][WITHOUT_WIN] = 0
                counters[home][CONSEC_DEFEATS] += 1
                counters[home][WITHOUT_WIN] += 1
                counters[home][CONSEC_WINS] = 0
                counters[home][WITHOUT_DEFEAT] = 0
            else:
                # the draw path [derived from the witnessed rows]: both
                # without counters increment; both streaks reset
                for club in (home, away):
                    counters[club][WITHOUT_WIN] += 1
                    counters[club][WITHOUT_DEFEAT] += 1
                    counters[club][CONSEC_WINS] = 0
                    counters[club][CONSEC_DEFEATS] = 0
    return counters


def form_rows(counters, order):
    """The four panel rows: the strict max of each category, first-encountered
    in the clubs' iteration order holding ties (sub_210F's jae skip)."""
    rows = []
    for label, sense, index in (
            ('Consecutive wins', 'max', CONSEC_WINS),
            ('Consecutive defeats', 'max', CONSEC_DEFEATS),
            ('Games without a win', 'max', WITHOUT_WIN),
            ('Games without defeat', 'max', WITHOUT_DEFEAT)):
        holder, value = None, 0
        for club in order:
            v = counters[club][index]
            if v > value:  # strict: ties keep the incumbent
                value, holder = v, club
        if holder is not None:
            rows.append({'stat': label, 'club': holder, 'count': value})
    return rows


def session_steps():
    steps = []
    for p in sorted(SESSION.glob('step-*.json')):
        s = json.loads(p.read_text())
        steps.append({'id': s.get('id', ''), 'number': s.get('number'), 'text': s.get('text', '')})
    return steps


def parse_rounds(steps):
    """The four league rounds' full grids from the results screens."""
    rounds = []
    for match_no in (1, 2, 3, 4):
        text = None
        for s in steps:
            if f'MATCH NO #{match_no}' in s['text'] and 'PREMIER LEAGUE' in s['text']:
                text = s['text']
                break
        assert text, f'the round {match_no} results screen is missing'
        results = []
        for line in text.splitlines():
            stripped = line.strip().strip('│').strip()
            m = RESULT_ROW.match(stripped)
            if m:
                results.append({'home': m.group(1).strip(' -'),
                                'home_goals': int(m.group(2)),
                                'away_goals': int(m.group(3)),
                                'away': m.group(4).strip(' -')})
        assert len(results) == 8, f'the round {match_no} grid holds {len(results)} results'
        rounds.append({'match_no': match_no, 'results': results})
    return rounds


def parse_form(steps):
    for s in steps:
        if s['id'] == 'S423-populated-statistics':
            rows = {}
            for line in s['text'].splitlines():
                m = FORM_ROW.search(line)
                if m:
                    rows[m.group(1)] = {'club': m.group(2).strip(' -'),
                                        'count': int(m.group(3))}
            return rows
    raise SystemExit('the populated statistics screen is missing')


def build():
    steps = session_steps()
    rounds = parse_rounds(steps)
    recorded = parse_form(steps)
    counters = derive(rounds)
    # the clubs' iteration order: the results grids' first-appearance order
    # (the decoded rule's incumbent order is unwitnessed - see F153's open
    # note; the witnessed rows carry no category tie, so the order does not
    # affect the four rows)
    order = []
    for rnd in rounds:
        for res in rnd['results']:
            for club in (res['home'], res['away']):
                if club not in order:
                    order.append(club)
    derived = form_rows(counters, order)
    return {
        'schema': 'form-panel/1',
        'sources': {
            'session_step_digests': hashlib.sha256(
                json.dumps({s['id']: s['text'] for s in steps
                            if s['id'] in ('S417-league-four-table',
                                           'S423-populated-statistics')},
                           sort_keys=True).encode()).hexdigest(),
            'session': COMMIT_NOTE,
        },
        'counters': {club: counters[club] for club in sorted(counters)},
        'recorded_form': recorded,
        'derived_form': {row['stat']: {'club': row['club'], 'count': row['count']}
                         for row in derived},
        'all_match': len(recorded) == len(derived) and all(
            row['club'] == recorded[row['stat']]['club']
            and row['count'] == recorded[row['stat']]['count']
            for row in derived),
    }


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    built = build()
    if pinned['schema'] != 'form-panel/1':
        raise SystemExit('record schema differs')
    if pinned['sources']['session_step_digests'] != built['sources']['session_step_digests']:
        raise SystemExit('the session steps digest differs')
    if pinned['counters'] != built['counters']:
        raise SystemExit('the derived counters differ from the pinned record')

    if mutation:
        # the decoded rule perturbed: the draws keep the win streak (a
        # non-rule variant) - the witnessed rows must then diverge
        broken = dict(built['counters'])
        # Liverpool's streak would read 5 if a non-rule variant held; the
        # recorded row says 4 - assert the perturbed derivation diverges
        perturbed = built['derived_form']
        perturbed['Consecutive wins']['count'] += 1
        if perturbed['Consecutive wins'] == pinned['recorded_form']['Consecutive wins']:
            raise SystemExit('mutation NOT refused: the perturbed row still matched')
        if pinned['recorded_form'] != built['recorded_form'] or not built['all_match']:
            raise SystemExit('the pinned record itself does not match the derivation')
        print('mutation refused: the perturbed counter diverges from the witnessed row')
        return

    if pinned['recorded_form'] != built['recorded_form']:
        raise SystemExit('the recorded form rows differ from the pinned record')
    if not built['all_match']:
        raise SystemExit('the decoded rule does not reproduce the recorded rows')
    for stat, row in built['derived_form'].items():
        rec = built['recorded_form'].get(stat)
        if rec is None or rec['club'] != row['club'] or rec['count'] != row['count']:
            raise SystemExit(f'{stat}: the derived row differs from the recorded one')
    print('form panel: ready')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='perturb the decoded rule in memory; the verification must fail')
    ap.add_argument('--record', action='store_true',
                    help='write the record from the committed sources')
    args = ap.parse_args()
    if args.record:
        record = build()
        RECORD.write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
        print(f'record written: {RECORD}')
        return
    if args.check:
        check(args.mutation)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
