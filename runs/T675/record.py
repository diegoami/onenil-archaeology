#!/usr/bin/env python3
"""T675: the tracked records from the private outputs: draws, decoded values, saved bytes by block and offset (a change inside a name as place, length and digests:
runs/T672/observe.py's split), digests. No screen text.

    python3 runs/T675/record.py     writes runs/T675/settings-r0001.json and week12-r0001.json (never overwritten)
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import settings  # noqa: E402

_spec = importlib.util.spec_from_file_location('t675_t672', ROOT / 'runs/T672/observe.py')
T672 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T672)
h, OUT = settings.h, settings.OUT
PAIRS = (('friendlies-on', 'friendlies-off'), ('free-on', 'free-off'), ('friendlies-on', 'free-on'), ('autoselect-on', 'autoselect-off'),
         ('autoselect-off', 'autoselect-off-picks'), ('autoselect-off', 'autoselect-off-stray'))


def job(name):
    doc = json.loads((OUT / f'{name}.json').read_text())
    events, notices = [], []
    for event in doc['events']:
        if event['kind'] == 'delay' and event['what'] == 'notice':
            notices.append([event['run_week'] if 'run_week' in event else event['week'], event['draws'], event['ticks_word']])
            continue
        events.append({k: v for k, v in event.items() if k != 'private_text'})
    return {'turned_off': doc['turned_off'], 'setting_bytes': doc['setting_bytes'], 'start_image_sha256': doc['start_image_sha256'],
            'changes_before_the_week': doc['changes_before_the_week'], 'weeks': doc['weeks'], 'week_error': doc.get('week_error'), 'events': events, 'notices': notices}


def pair(a, b):
    out = []
    for n in (1, 2):
        rows, text = T672.split(*((OUT / f'{name}-week{n}.1-0').read_bytes() for name in (a, b)))
        out.append({'week': n, 'changes': rows, 'changes_text': text})
    return out


def delays(name):
    return [d for line in (OUT / name).read_text().splitlines() if 'delay' in (d := json.loads(line))]


def week12():
    slow, fast = delays('w12-slow.jsonl'), delays('w12-fast.jsonl')
    image = (OUT / 'w12-fast.1-0').read_bytes()
    stops = [json.loads(line) for line in (OUT / 'w12-fast.jsonl').read_text().splitlines()]
    return {'start_image_sha256': h.sha(settings.W11.read_bytes()), 'week_byte_after': image[settings.GAME_STATE], 'image_sha256': h.sha(image),
            'key_waits': max(d.get('waits', 0) for d in stops),
            'waited_out': [[d['draws'], d['delay'], d['per']] for d in slow], 'skipped': [[d['draws'], d['delay'], d['per']] for d in fast],
            'week_draws': json.loads((OUT / 'friendlies-on.json').read_text())['weeks'][0]['draws']}


def main():
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=h.ROOT, text=True).strip()
    common = {'task': 'T675', 'code_commit': head, 'team_policy': h.POLICY, 'watch': 0}
    for name, build in (('settings', lambda: {'jobs': {n: job(n) for n in settings.JOBS}, 'pairs': {f'{a} / {b}': pair(a, b) for a, b in PAIRS}}), ('week12', week12)):
        path = HERE / f'{name}-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            continue
        path.write_text(json.dumps({**common, **build()}, separators=(',', ':')) + '\n')
        print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
