#!/usr/bin/env python3
"""T690 (F685): the records against each other, T677's records and VALUES.md. Reads tracked files only.

    python3 runs/T690/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    finding = (ROOT / 'findings/F685.md').read_text()
    values = (HERE / 'VALUES.md').read_text()
    h = read(HERE / 'half-time-r0001.json')
    need(h['differences'] == [] and h['image_sha256_7E4C'] == h['image_sha256_7E4F'] and h['7E4C'] == h['7E4F'], 'half time: a change')
    need(f"`{h['image_sha256_7E4C'][:8]}…`" in finding and h['7E4C']['draw'] == 82689, 'half time in the finding')
    for half, polls in (('first', (20307, 20320)), ('second', (60783, 60784))):
        one = read(ROOT / f'runs/T677/r-{half}-run-r0001.json')
        t = read(HERE / f'twice-{half}-r0001.json')
        added = [k for k in t['keys'] if k['key'] == 'R']
        need(t['stopped'] is None and not t['unreached'] and [k['poll'] for k in added] == list(polls) and all(k['taken'] for k in added), f'twice {half}: the two presses')
        need([x['poll'] for x in t['at_R']] == list(polls) and all(x['after_step'] for x in t['at_R']), f'twice {half}: the bytes at each press')
        need((t['image_sha256'], t['draws']) == (one['image_sha256'], one['draws_total']), f'twice {half}: not the end of the single press')
        a = read(HERE / f'after-{half}-r0001.json')
        need(a['start_image_sha256'] == one['image_sha256'] and a['stopped'] is None and a['script'] == [] and a['week_after'] == a['week_before'] + 1, f'after {half}: the start')
        need(a['ticks_hooked'] > 4000 and (a['flags_at_first_tick']['D074'], a['state_at_end']['D074']) == (0, 0), f'after {half}: not watched whole')
        need(f"| {a['draws']:,} | `{a['image_sha256'][:16]}` | {a['goals_for']}-{a['goals_against']} |" in values, f'after {half}: VALUES.md')
        need(a['image_sha256'][:8] not in finding, f'after {half}: a sealed image in the finding')
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T690:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
