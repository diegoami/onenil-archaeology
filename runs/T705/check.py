#!/usr/bin/env python3
"""T705 (F698): the sampled watched weeks, from the committed records alone.

    python3 runs/T705/check.py --check       records, decoded calendar facts, the pairs in a row and the finding's table
    python3 runs/T705/check.py --table       print the table of the finding
    python3 runs/T705/check.py --mutation    each changed fact must be refused
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KIND = {0: 'league', 3: 'League Cup', 4: 'FA Cup', 6: 'European Cup'}
VENUE = {0: 'away', 1: 'home', 2: 'neutral'}


def load():
    records = {int(p.name[5:7]): json.loads(p.read_text()) for p in sorted(HERE.glob('week-*-r0001.json'))}
    decoded = {w['week']: w for p in sorted(HERE.glob('decoded-r*.json')) for w in json.loads(p.read_text())['weeks']}
    images = json.loads((HERE / 'images.json').read_text())
    return records, decoded, images


def score(byte):
    return byte & 0xF, byte >> 4


def repairs(record):
    return len(record['team_selections'])


def line(n, record, d):
    kind, other, flags = d['before']
    if other:
        goals = '%d-%d' % score(d['result_byte'])
        if d['after'][2] >> 4 == 8:
            goals += ', won after a level score'
        elif d['opponent']['after'][2] >> 4 == 8:
            goals += ', lost after a level score'
        match = f"{KIND[kind]} | {VENUE[flags & 0xF]} | {other} | {goals}"
    else:
        match = 'no match | - | - | -'
    keys = len(record['screens']) - 1
    return f"| {n} | {match} | {record['draws']:,} | {repairs(record)} | {keys} | `{record['image_sha256'][:8]}` |"


def verify(records, decoded, images):
    assert set(records) == set(decoded), 'a week without its decoding'
    for n, r in records.items():
        d = decoded[n]
        assert r['week'] == n and r['week_before'] == n - 1 and r['week_after'] == n, n
        assert r['start_image_sha256'] == images[f'week-{n:02d}'] == d['start_image_sha256'], n
        assert r['image_sha256'] == d['end_image_sha256'], n
        assert r['flags_F2_F6'][0] == 1 and r['stopped'] is None and r['resumed_at'] == [], n
        assert r['screens'][-1][0] == 'main menu after the week: stop', n
        assert r['calendar_entry'] == d['before'] and r['result_byte'] == d['result_byte'], n
        kind, other, flags = d['before']
        if not other:
            assert kind == 5 and (r['ticks_hooked'] > 0) == (n == 57) and d['row_before'] == d['row_after'], n
            continue
        o = d['opponent']
        assert o['club'] == other and r['ticks_hooked'] > 0, n
        assert score(d['result_byte']) == score(o['result_byte'])[::-1], n
        assert o['before'][:2] == [kind, d['club']] and d['after'][:2] == [kind, other], n
        assert d['after'][2] & 0xF == flags & 0xF and sorted((d['after'][2] >> 4, o['after'][2] >> 4)) in ([4, 4], [4, 8]), n
        for side, goals in ((d, score(d['result_byte'])), (o, score(o['result_byte']))):
            before, after = side['row_before'], side['row_after']
            if kind:
                assert before == after, n
            else:
                won, against = goals
                assert after[0] - before[0] == 1 and after[1] - before[1] == (2 if won > against else 1 if won == against else 0), n
                assert (after[8] - before[8], after[9] - before[9]) == (won, against), n
    final = decoded[57]['others']
    assert [(c['club'], c['before'], score(c['result_byte'])) for c in final] == [(17, [6, 69, 18], (3, 5)), (69, [6, 17, 18], (5, 3))], 'the final'
    assert records[56]['image_sha256'] == images['week-57'], '56 to 57'
    shoot = json.loads((HERE / 'shootout-week-14-r0001.json').read_text())
    assert shoot['sequence_sha256'] == records[14]['sequence_sha256'] and '0AB9:8408' in shoot['draw'][0] and shoot['index'] < records[14]['draws'], 'the shoot-out draw'
    census = (ROOT / 'runs/T478/census-r0009.json').read_text()
    assert images['week-10'] in census, "week 10 starts from T478's end of week 9"


def mutation(records, decoded, images):
    def change(f):
        r, d, i = copy.deepcopy((records, decoded, images))
        f(r, d, i)
        try:
            verify(r, d, i)
        except AssertionError:
            return
        raise SystemExit('a mutation passed')
    change(lambda r, d, i: r[40].update(result_byte=1))
    change(lambda r, d, i: d[34]['opponent'].update(result_byte=1))
    change(lambda r, d, i: d[54]['row_after'].__setitem__(1, d[54]['row_after'][1] - 1))
    change(lambda r, d, i: i.update({'week-57': '0' * 64}))
    change(lambda r, d, i: d[57]['others'][1].update(result_byte=0x35 ^ 1))
    change(lambda r, d, i: r[10].update(image_sha256='0' * 64))


def main():
    records, decoded, images = load()
    mode = sys.argv[1:]
    if mode == ['--table']:
        for n in sorted(records):
            print(line(n, records[n], decoded[n]))
        return 0
    if mode == ['--mutation']:
        mutation(records, decoded, images)
        print('F698: every mutation refused')
        return 0
    if mode != ['--check']:
        print(__doc__)
        return 2
    verify(records, decoded, images)
    text = (ROOT / 'findings/F698.md').read_text()
    for n in sorted(records):
        assert line(n, records[n], decoded[n]) in text, f'the finding lacks week {n}'
    print(f'F698: {len(records)} weeks ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
