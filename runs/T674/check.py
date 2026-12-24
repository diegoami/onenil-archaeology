#!/usr/bin/env python3
"""T674 / F669: does a reload matter for play at a club abroad. `--check` needs no original: it reads the committed
record and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PINS = (
    # the internationals pass runs when the week number divides by six
    ('seg_01EF_07.asm', '4E66', 'mov cx, 6'),
    # `6D04`: a player of the club's own country is skipped before any draw; else one `random(100)`
    ('seg_1B55_10.asm', '6D85', 'cmp al, byte ptr ss:[di - 5]'),
    ('seg_1B55_10.asm', '6D89', 'je 0x6dd7'),
    ('seg_1B55_10.asm', '6D8B', 'push 0x64'),
    ('seg_1B55_10.asm', '6D8D', 'call far 232A:076D'),
)

CLAIMS = {
    'same_menu': '95eca02f',                    # T673's `job-youth` at its menu
    # visit: (week, draws of the week, its internationals draws, reads of the youth's byte by address)
    'weeks': {
        'same-session': (1, 28513, 0, {'0AB9:8E31': 1}),
        'same-reload': (1, 28513, 0, {}),
        'same-reload-set': (1, 28513, 0, {}),
        'inter-session': (6, 26740, 7, {'1B55:6D7F': 1}),
        'inter-reload': (6, 26741, 8, {'1B55:6D7F': 1}),
        'inter-reload-set': (6, 26740, 7, {'1B55:6D7F': 1}),
    },
    # against the week in the session: the tables whose bytes differ
    'differs': {'same-reload': {}, 'same-reload-set': {}, 'inter-reload': {'seed': 2}, 'inter-reload-set': {}},
    'youth_bytes': {'same': (16, 9), 'inter': (23, 9)},           # in the session, after the reload
    'offer': {'club': 30, 'offset': 25, 'was': 0},
    # answer: (the manager's club and its country after week 1 and after week 2, the draws of the two weeks)
    'offer_weeks': {'offer-yes': ((30, 16), (30, 16), 23089, 22988), 'offer-no': ((130, 9), (130, 9), 23052, 23168)},
    'asked_at': [23052],
}


def load():
    return json.loads((HERE / 'reload-r0001.json').read_text())


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def problems(record, claims=CLAIMS):
    out = pin_problems()
    found = record['scenarios']
    for name, (week, draws, inter, reads) in claims['weeks'].items():
        run = found[name]
        if run.get('failed') or run['week']['unsupported'] or run['week']['nationality_writes']:
            out.append(f'{name}: the run failed or wrote the block')
            continue
        got = run['week']
        if (got['week'], got['draws'], len(got['internationals_draws']), got['nationality_reads']) != (week, draws,
                                                                                                       inter, reads):
            out.append(f"{name}: week {got['week']}, {got['draws']} draws, {len(got['internationals_draws'])}, "
                       f"{got['nationality_reads']}")
        flow = name.split('-')[0]
        session, after = claims['youth_bytes'][flow]
        youth = run['youth']
        if youth['byte'] != session or ('session' not in name and youth['byte_after_reload'] != after):
            out.append(f'{name}: the byte {youth}')
        if flow == 'same' and not run['menu_image_sha256'].startswith(claims['same_menu']):
            out.append(f'{name}: the menu image is another')
    for name, tables in claims['differs'].items():
        if found[name]['against_session']['tables'] != tables or found[name]['against_session']['youth']:
            out.append(f"{name} against the session: {found[name]['against_session']}")
    for flow in ('same', 'inter'):
        session = found[f'{flow}-session']['week']['image_sha256']
        for name in (f'{flow}-reload', f'{flow}-reload-set'):
            same = found[name]['week']['image_sha256'] == session
            if same != (not claims['differs'][name]):
                out.append(f'{name}: the week image')
    for name, (first, second, one, two) in claims['offer_weeks'].items():
        run = found[name]
        got = [(w['at_end']['club'], w['at_end']['country']) for w in run['weeks']]
        if (got, [w['draws'] for w in run['weeks']]) != ([first, second], [one, two]):
            out.append(f"{name}: {got}, {[w['draws'] for w in run['weeks']]}")
        if (run['declared'] != claims['offer'] or run['asked'] != claims['asked_at'] or not run['answer_given']
                or run['weeks'][0]['offer_byte']):
            out.append(f"{name}: the offer {run['declared']}, asked {run['asked']}")
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T674: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the record'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
