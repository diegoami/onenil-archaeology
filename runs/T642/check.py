#!/usr/bin/env python3
"""T642 (F637): the three stretch records against each other and against T619's week record. Reads tracked files only.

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
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T642: plain, empty and demo stretches: ok')
    sys.exit(bool(found))
