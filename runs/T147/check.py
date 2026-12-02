#!/usr/bin/env python3
"""T147: authenticate the statistics panels' computation and the tie rule (F147).

The mechanism (F147, from the committed listing): the statistics screen's
entry 01EF:1D7A gates on byte 0 of the record at [0xD7D2] (below 9 the
witnessed prerequisite, at 9+ the populated draw). The team-statistics panel
(sub_19B7) walks the division's clubs in the roster-slot order, reads the
12-byte league records (D7C6 block: +2 home wins, +3 away wins, +6 home
losses, +7 away losses, +8 goals for, +0xA goals against), and keeps per
category the extreme under STRICT comparisons (jbe/jae skip on equality) —
on a tie the first-encountered club holds the row. The re-derivation below
proves the roster-slot order is the league table's position order.

--check re-derives the eight recorded W056 team-statistics rows from the
committed automatic table (step-0118's counts, in its position order) via
the decoded comparator and requires equality with both the recorded panel
(step-0124) and the pinned record.
--mutation flips the comparator to non-strict in memory; the witnessed ties
(Worst attack Sheffield Wed/Arsenal, both 2) then flip the row and the
verification must fail.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = Path(__file__).resolve().parent / 'stats-panels-r0001.json'
TABLE_STEP = ROOT / 'runs/T54/session-r0001/step-0118.json'
PANEL_STEP = ROOT / 'runs/T54/session-r0001/step-0124.json'
CATEGORIES = [
    ('Best attack', 'max', 'F'),
    ('Worst attack', 'min', 'F'),
    ('Best defence', 'min', 'A'),
    ('Worst defence', 'max', 'A'),
    ('Most home wins', 'max', 'HW'),
    ('Most home defeats', 'max', 'HL'),
    ('Most away wins', 'max', 'AW'),
    ('Most away defeats', 'max', 'AL'),
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_table(text):
    """The automatic table's rows in position order (step-0118)."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.split('│')]
        if len(cells) >= 13 and cells[1].isdigit():
            try:
                nums = [int(c) for c in cells[3:13]]
            except ValueError:
                continue
            rows.append({
                'position': int(cells[1]),
                'name': cells[2].rstrip('-').strip(),
                'P': nums[0], 'HW': nums[1], 'HDR': nums[2], 'HL': nums[3],
                'AW': nums[4], 'ADR': nums[5], 'AL': nums[6],
                'F': nums[7], 'A': nums[8], 'PTS': nums[9],
            })
    return rows


def parse_panel(text):
    """The recorded team-statistics rows (step-0124)."""
    cats = {}
    for line in text.splitlines():
        m = re.search(
            r'(Best attack|Worst attack|Best defence|Worst defence|Most home wins|'
            r'Most home defeats|Most away wins|Most away defeats)\s+(.+?)-*\s+(\d+)\s*$', line)
        if m:
            cats[m.group(1)] = {'club': m.group(2).rstrip('-').strip(), 'count': int(m.group(3))}
    return cats


def derive(rows, strict=True):
    """The decoded comparator: the roster-order walk with strict extremes."""
    vals = {label: (0 if sense == 'max' else 10 ** 9) for label, sense, _ in CATEGORIES}
    hold = {label: None for label, _, _ in CATEGORIES}
    for row in rows:
        for label, sense, field in CATEGORIES:
            v = row[field]
            if strict:
                better = v > vals[label] if sense == 'max' else v < vals[label]
            else:
                better = v >= vals[label] if sense == 'max' else v <= vals[label]
            if better:
                vals[label] = v
                hold[label] = row
    return {label: ({'club': hold[label]['name'], 'count': vals[label]} if hold[label] else None)
            for label, _, _ in CATEGORIES}


def ties(rows):
    """The witnessed tie sets: the clubs sharing an extreme count, with positions."""
    out = {}
    for label, _, field in CATEGORIES:
        counts = {}
        for row in rows:
            counts.setdefault(row[field], []).append({'position': row['position'], 'club': row['name']})
        for count, clubs in sorted(counts.items()):
            if len(clubs) > 1:
                out.setdefault(label, []).append({'count': count, 'clubs': clubs})
    return out


def build():
    table_text = json.loads(TABLE_STEP.read_text())['text']
    panel_text = json.loads(PANEL_STEP.read_text())['text']
    rows = parse_table(table_text)
    if len(rows) != 16:
        raise SystemExit(f'expected 16 table rows, parsed {len(rows)}')
    recorded = parse_panel(panel_text)
    if len(recorded) != 8:
        raise SystemExit(f'expected 8 panel rows, parsed {len(recorded)}')
    derived = derive(rows)
    return {
        'schema': 'stats-panels/1',
        'sources': {
            'table_step': {'path': str(TABLE_STEP.relative_to(ROOT)), 'sha256': sha256(TABLE_STEP)},
            'panel_step': {'path': str(PANEL_STEP.relative_to(ROOT)), 'sha256': sha256(PANEL_STEP)},
            'session': 'runs/T54/session-r0001 (the original\'s own league campaign)',
        },
        'table': rows,
        'recorded': recorded,
        'derived': derived,
        'tie_sets': ties(rows),
    }


def check(mutation):
    pinned = json.loads(RECORD.read_text())
    built = build()
    if pinned['schema'] != 'stats-panels/1':
        raise SystemExit('record schema differs')
    for key in ('table_step', 'panel_step'):
        if pinned['sources'][key]['sha256'] != built['sources'][key]['sha256']:
            raise SystemExit(f'source digest differs: {key}')
    if mutation:
        # the comparator made non-strict: the witnessed ties flip the rows
        flipped = derive(built['table'], strict=False)
        flipped_vs_recorded = flipped != built['recorded']
        strict_vs_recorded = built['derived'] == built['recorded']
        if strict_vs_recorded and flipped_vs_recorded:
            print('mutation refused: the non-strict comparator flips the witnessed ties '
                  '(the recorded rows demand the strict first-encountered rule)')
            return
        raise SystemExit('mutation NOT refused: the strict/non-strict distinction did not separate')
    if pinned['table'] != built['table']:
        raise SystemExit('the parsed table differs from the pinned record')
    if pinned['tie_sets'] != built['tie_sets']:
        raise SystemExit('the tie sets differ from the pinned record')
    if built['derived'] != built['recorded']:
        raise SystemExit('the decoded comparator does not reproduce the recorded rows')
    if pinned['recorded'] != built['recorded'] or pinned['derived'] != built['derived']:
        raise SystemExit('the record\'s rows differ from the committed steps')
    wa = built['tie_sets'].get('Worst attack', [])
    if not any(t['count'] == 2 and {c['club'] for c in t['clubs']} == {'Sheffield Wed', 'Arsenal'}
               for t in wa):
        raise SystemExit('the witnessed Worst attack tie (Sheffield Wed/Arsenal, 2) is missing')
    print('stats panels: ready')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true',
                    help='flip the comparator to non-strict in memory; the verification must fail')
    ap.add_argument('--record', action='store_true',
                    help='write the record from the committed sources')
    args = ap.parse_args()
    if args.record:
        RECORD.write_text(json.dumps(build(), indent=1, sort_keys=True) + '\n')
        print(f'record written: {RECORD}')
        return
    if args.check:
        check(args.mutation)
        return
    ap.print_help()


if __name__ == '__main__':
    main()
