#!/usr/bin/env python3
"""T666: no squad screen stands between `8434`'s entry and the first kick. `--check` needs no original: it reads this
task's record, two earlier records and the listings."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PINS = (
    ('seg_0AB9_14.asm', '846F', 'cmp byte ptr [0xd1cb], 0'),       # the message only when DS:D1CB is set
    ('seg_0AB9_14.asm', '847B', 'call far 24BC:0702'),
    ('seg_0AB9_14.asm', '84CB', 'call 0x7ef0'),
    ('seg_0AB9_13.asm', '80C6', 'call far 232A:099B'),             # 7EF0's one wait
    ('seg_0AB9_13.asm', '81F0', 'cmp byte ptr ss:[di - 0x1a], 0'),  # Escape does nothing with nobody taken
)

CLAIMS = {
    # (routines entered since the wait before, what the screen says, key) for the waits given a key
    'waits': [(['CBF0'], ['make-substitution', 'esc-exit'], 'Escape'),
              ([], ['play-game'], 'Return'),
              (['E0F4', '8434', '847B'], ['shoot-out-message', 'any-key'], 'space'),
              (['8256', '7EF0'], ['order', 'esc-undo'], 'Return')] + [([], ['order', 'esc-undo'], 'Return')] * 9,
    'draws_at_squad_and_shootout': (8561, 8635),
    # T638's run A, a week played whole: the keys at the shoot-out's draw count
    'run_a': (236279, ['space'] + ['Return'] * 10),
}


def load():
    return {'waits': json.loads((HERE / 'waits-r0001.json').read_text()),
            'run_a': json.loads((ROOT / 'runs/T638/run-A-r0001.json').read_text()),
            'shoot': json.loads((ROOT / 'runs/T641/shoot-r0001.json').read_text())}


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def problems(records, claims=CLAIMS):
    out = pin_problems()
    waits = records['waits']['waits']
    keyed = [([name for name, _ in w['entered']], w['says'], w['key']) for w in waits if w.get('key')]
    if keyed != [(a, b, c) for a, b, c in claims['waits']]:
        out.append(f'the waits given a key: {keyed}')
    if (waits[0]['draws'], waits[-1]['draws']) != claims['draws_at_squad_and_shootout']:
        out.append('the draws at the squad screen and in the shoot-out')
    if [name for name, _ in records['waits']['first_kick_after']] != ['8354']:
        out.append('the record does not end at the first kick')
    draws, keys = claims['run_a']
    found = [key for at, key, _ in records['run_a']['screens'] if at == draws]
    if found != keys:
        out.append(f'run A at {draws} draws: {found}')
    # T641: forked at 7EF0's entry, the Escape of its scripts leaves the screen as it was
    for name, variant in records['shoot']['variants'].items():
        first, second = variant['waits'][:2]
        if first['key'] != 'Escape' or first['screen_sha256'] != second['screen_sha256']:
            out.append(f'T641 {name}: the first Escape changed the screen')
        if first['screen_sha256'] != next(w['screen_sha256'] for w in waits if '7EF0' in dict(w['entered'])):
            out.append(f'T641 {name}: its first wait is not the order screen')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T666: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
