#!/usr/bin/env python3
"""T642 (F637): the stretch records against each other, their scripts and T619's week record. Reads tracked files only.

    python3 runs/T642/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import keyscript  # noqa: E402


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    plain, empty, demo = (read(HERE / f'stretch-{m}-r0001.json') for m in ('plain', 'empty', 'demo'))
    start = read(ROOT / 'runs/T619/weeks/week-23-r0001.json')['entry']['image_sha256']
    need(all(r['image_start_sha256'] == start and r['draws'] == r['stretch_draws'] == 4000 and r['stopped_at_the_stretch'] for r in (plain, empty, demo)), 'the stretch')
    need(plain['plain'] and not empty['plain'] and 'keys' not in plain and empty['script'] == [] and empty['keys'] == [], 'what each run carried')
    need((plain['draw_sequence_sha256'], plain['image_sha256'], plain['loop_keys']) == (empty['draw_sequence_sha256'], empty['image_sha256'], empty['loop_keys']),
         'with no script the run changes: draws, image or keys differ')
    need(demo['script'] == read(HERE / 'demo-script.json'), 'the demo script')
    keyscript.check_script(demo['script'])
    keys = demo['keys']
    need([(k['entry'], k['key'], k['where'], k['taken']) for k in keys] == [(0, 'Esc', 'poll', True), (1, 'Return', 'team', True), (2, 'Down', 'poll', True), (3, 'Left', 'poll', True)], 'the keys')
    need((keys[0]['poll'], keys[1]['poll'], keys[2]['poll'], keys[3]['poll']) == (300, 300, 900, 1000), 'the polls')
    need(keys[1]['draws_after'] == keys[0]['draws_before'], 'the team screen left as it was opened draws nothing')
    need((keys[2]['view_before'], keys[2]['view_after']) == (0, 1) and [v for _, v in demo['view_changes']] == [0, 1], 'the view')
    need(demo['screen_waits'] == {'team': 1, 'order': 0}, 'one team screen wait in play')
    need(demo['draw_sequence_sha256'] == plain['draw_sequence_sha256'] and demo['image_sha256'] != plain['image_sha256'], 'the demo stretch: the same draws, another image (view and speed)')
    sub, both, goal = (read(HERE / f'stretch-{m}-r0001.json') for m in ('sub', 'subtactic', 'goal'))
    for name, r, script, draws in (('sub', sub, 'sub-script', 9000), ('subtactic', both, 'subtactic-script', 9000), ('goal', goal, 'goal-script', 42000)):
        need(r['script'] == read(HERE / f'{script}.json') and r['draws'] == r['stretch_draws'] == draws and r['stopped_at_the_stretch'], f'{name}: the script or the stretch')
        need([k['entry'] for k in r['keys']] == list(range(len(r['script']))) and all(k['taken'] for k in r['keys']), f'{name}: a key missed or not taken')
    need(sub['image_start_sha256'] == both['image_start_sha256'] == goal['image_start_sha256'], 'the same save')
    for name, r in (('sub', sub), ('subtactic', both)):
        keys = r['keys']
        notice = keys[5]
        need((keys[0]['poll'], keys[0]['tick'], notice['where'], notice['tick'], r['notices']) == (1309, 60, 'notice', 112, 1), f'{name}: the request at tick 60, the notice at tick 112')
        need((keys[2]['D6E2_before'], keys[2]['D6E2_after']) == (0, 1), f'{name}: the request')
        swap = keys[19]
        first, then = set(swap['squad_before'][:11]), set(swap['squad_after'][:11])
        need((first - then, then - first, swap['D6E2_before'], swap['D6E2_after']) == ({2596}, {2592}, 1, 0), f'{name}: 2596 off, 2592 on, the request used up')
        need(r['polls'] - notice['poll'] > 500, f'{name}: the polls after the stoppage')
    changed = [(k['entry'], k['key'], k['tactics_before'], k['tactics_after']) for k in both['keys'] if k['tactics_before'] != k['tactics_after']]
    need(changed == [(26, 'Return', 67, 66)] and both['keys'][22]['at'] == {'minute': 2} and both['keys'][22]['minutes_left'] == 88, 'the tactic at minute 2')
    need(sub['keys'] == both['keys'][:22] and all(k['tactics_after'] == 67 for k in sub['keys']), 'the two substitution runs agree')
    need((goal['goals'], [(k['poll'], k['tick'], k['draws_before'], k['minutes_left']) for k in goal['keys']]) == (1, [(15449, 703, 33769, 75)]), 'the key after the first goal')
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T642: plain, empty, demo, sub, subtactic and goal stretches: ok')
    sys.exit(bool(found))
