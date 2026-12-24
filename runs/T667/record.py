#!/usr/bin/env python3
"""T667: the tracked records from the private outputs: keys, draws, saved bytes by block and offset, decoded values and digests. No screen text: each message is
named by this project's own word for it.

    python3 runs/T667/record.py     writes runs/T667/screens-r0001.json and config-r0001.json (never overwritten)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import visits  # noqa: E402

h, OUT = visits.h, visits.OUT
MESSAGES = {'no-league-results': 'no league results', 'statistics-locked': 'not available until', 'no-history': 'no history available'}


def by_block(rows):
    return visits.by_block(rows)


def messages(text):
    return [name for name, part in MESSAGES.items() if part in text.lower()]


def step(s, extra=()):
    out = {k: s[k] for k in ('key', 'draws', 'screen_sha256', 'changed', 'menu', *extra)}
    if found := messages(s['private_text']):
        out['messages'] = found
    return out


def visit(doc):
    first = doc['steps']
    opening = next(s for s in first if s['key'] == 'Return')
    out = {'row': doc['row'], 'steps': [step(s) for s in first], 'changes': doc['changes'], 'files_changed': doc['files_changed'], 'on_main_menu': doc['on_main_menu']}
    if 'reopened_screen' in doc:
        out['reopened_as_first'] = doc['reopened_screen'] == opening['screen_sha256']
    if week := doc.get('week'):
        out['week'] = {'draws': week['draws'], 'image_sha256': week['image_sha256'], 'unlike_control': by_block(week['changes_from_control'])}
    return out


def read(path):
    return json.loads((OUT / path).read_text())


def screens_record():
    states = {}
    for state in ('early', 'later'):
        image = (OUT / f'start-{state}.1-0').read_bytes()
        states[state] = {'start_image_sha256': h.sha(image), 'week_byte': image[144042], 'control_week': read(f'control-{state}.json'),
                         'scenarios': {name: visit(read(f'{state}-{name}.json')) for name in visits.SCENARIOS}}
    league = read('league.json')
    league.update({'start_image_sha256': h.sha((OUT / 'start-league.1-0').read_bytes()), 'scenario': visit(read('league-league-results.json'))})
    season = {'start': read('season-start.json')}
    for name in ('list', 'viewer'):
        doc = read(f'season-{name}.json')
        season[name] = {'steps': [step(s, ('files_written',)) for s in doc['steps']], 'changes': doc['changes'], 'on_main_menu': doc['on_main_menu']}
        if week := doc.get('week'):
            season[name]['week'] = {'draws': week['draws'], 'image_sha256': week['image_sha256'], 'unlike_control': by_block(week['changes_from_control'])}
    return {'states': states, 'league_week': league, 'season': season}


def config_weeks(tag, control):
    doc = read(f'config-weeks-{tag}.json')
    weeks = []
    for week in doc['weeks']:
        n = week['week']
        rows = h.diff((OUT / f'config-{control}-week{n:02d}.1-0').read_bytes(), (OUT / f'config-{tag}-week{n:02d}.1-0').read_bytes())
        weeks.append({**week, 'unlike_control': rows if len(rows) <= 16 else by_block(rows)})
    return {'before': doc['before'], 'changes': doc['changes'], 'weeks': weeks}


def long_weeks():
    """Friendlies off against the control, over the weeks both forks completed (the long run was stopped inside week 12): the draws from the run's log, the
    differing bytes from the week images."""
    draws = {}
    for line in (OUT / 'long.log').read_text().splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] == 'week':
            draws.setdefault(int(parts[2]), {})[parts[0]] = int(parts[3])
    out = []
    for n in sorted(draws):
        a, b = ((OUT / f'config-long-{tag}-week{n:02d}.1-0').read_bytes() for tag in ('control', 'friendlies'))
        out.append({'week': n, 'draws': draws[n]['long-friendlies'], 'control_draws': draws[n]['long-control'], 'unlike_control': h.diff(a, b)})
    return out


def config_record():
    plans = {}
    for path in sorted(OUT.glob('config-*.json')):
        name = path.stem[len('config-'):]
        if name.startswith('weeks-'):
            continue
        doc = json.loads(path.read_text())
        plans[name] = {'before': doc['before'], 'steps': [{k: s[k] for k in ('key', 'row', 'draws', 'changes', 'settings')} for s in doc['steps']], 'changes': doc['changes']}
    return {'keys': plans, 'weeks': {tag: config_weeks(tag, 'control') for tag in ('control', 'sacking', 'autosave', 'friendlies', 'autoselect')},
            'long_friendlies': long_weeks()}


def main():
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=h.ROOT, text=True).strip()
    common = {'task': 'T667', 'code_commit': head, 'start_image_sha256': h.sha((h.OUT / 'start.1-0').read_bytes()), 'watch': 0, 'team_policy': h.POLICY}
    for name, build in (('screens', screens_record), ('config', config_record)):
        path = HERE / f'{name}-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            continue
        path.write_text(json.dumps({**common, **build()}, separators=(',', ':')) + '\n')
        print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
