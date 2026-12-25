#!/usr/bin/env python3
"""T696 / F691 part 2: a youth hired abroad before 1043 and 2BA1. `--check` needs no original: it reads this task's record."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EIGHT = [128, 140, 152, 157, 159, 161, 164, 171]
CLAIMS = {
    'youth': [3700, 30, 16, 9],
    'seed_word': 'c558',
    'session': {'byte': 16, 'domestic': 0, 'foreign': 1, 'returned': [], 'second_draw': [42, *EIGHT]},
    'reload': {'byte': 9, 'domestic': 1, 'foreign': 0, 'returned': EIGHT, 'second_draw': [42]},
    'english': EIGHT,
}


def load():
    return json.loads((HERE / 'youth-r0001.json').read_text())


def problems(data, claims=CLAIMS):
    out = []

    def same(name, got, want):
        if got != want:
            out.append(f'{name}: {got!r} is not {want!r}')

    for part in ('session', 'reload'):
        m, want = data[part], claims[part]
        rows = m['buyers_club_country_ax_draws']
        same(f'{part} youth', [data['youth'], m['youth_club'], m['youth_club_country'], m['league_country']], claims['youth'])
        same(f'{part} seed', m['seed_word'], claims['seed_word'])
        same(f'{part} byte', m['youth_byte'], want['byte'])
        same(f'{part} scout', [m['scout_test'][k]['passes'] for k in ('domestic', 'foreign')], [want['domestic'], want['foreign']])
        same(f'{part} scout draws', [m['scout_test'][k]['draws'] for k in ('domestic', 'foreign')], [0, 0])
        same(f'{part} clubs called', [r[0] for r in rows], list(range(1, 177)))
        same(f'{part} returned', [r[0] for r in rows if r[2]], want['returned'])
        same(f'{part} answers are the club', [r[0] for r in rows if r[2] not in (0, r[0])], [])
        same(f'{part} second draw', [r[0] for r in rows if r[3] == 2], want['second_draw'])
        same(f'{part} draw counts', sorted({r[3] for r in rows}), [1, 2])
        same(f'{part} the eight are of country 9', [r[1] for r in rows if r[0] in claims['english']], [9] * len(claims['english']))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    bad = problems(load())
    print('\n'.join(bad) if bad else 'T696: the record holds what F691 states')
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
