#!/usr/bin/env python3
"""T672: the committed records, derived from the private images of the runs (`.cache/oracle/T672`), with no week played.

    python3 runs/T672/derive.py            write weeks-r0001.json ... from run1, run2, run3 (refuses to overwrite)

The runs first wrote every differing byte as a value, bytes of the game's names among them; those records are not on
main. Here every list of bytes is computed again from the images with `observe.split`, and each list outside the names
is compared with what the run itself recorded, byte for byte."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t672_observe', HERE / 'observe.py')
observe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observe)

RUNS = {'run1': ['trial-escape', 'trial-proposed', 'offer-no', 'offer-yes', 'trial-other', 'trial-low', 'keep-no', 'keep-yes'],
        'run2': ['keep-no', 'keep-yes'], 'run3': ['offer-yes', 'trial-proposed', 'keep-yes']}


def same(old_rows, new_rows, where):
    """The run's own list, without its rows in the names, is the list computed here."""
    by_name = {name: destination for destination, (name, _) in observe.T657.TABLES.items()}
    widths = dict(observe.T657.TABLES.values())
    kept = []
    for table, row, offset, a, b in old_rows:
        destination = by_name.get(table, table)
        if not observe.is_text(destination, row * widths.get(table, 0) + offset):
            kept.append([table, row, offset, a, b])
    assert kept == new_rows, f'{where}: the images give another list'
    return len(old_rows) - len(kept)


def scenario(folder, name):
    old = json.loads((folder / f'{name}.json').read_text())
    assert old['done']
    raw = (ROOT / old['start_file']).read_bytes()
    assert observe.sha(raw) == old['start_file_sha256']
    hidden = 0
    if 'visit' in old:
        image = (folder / f'{name}.visit').read_bytes()
        assert observe.sha(image) == old['visit']['image_sha256']
        rows, text = observe.split(raw, image)
        hidden += same(old['visit']['changes'], rows, f'{name} visit')
        old['visit']['changes'], old['visit']['changes_text'] = rows, text
    for n, week in enumerate(old['weeks'], 1):
        assert observe.sha((folder / f'{name}.week{n}').read_bytes()) == week['image_sha256']
        for k, question in enumerate(week['questions'], 1):
            images = {label: (folder / f'{name}.week{n}.q{k}.{label}').read_bytes() for label in question['image_sha256']}
            assert {label: observe.sha(v) for label, v in images.items()} == question['image_sha256']
            before = question.pop('written')
            observe.question_changes(question, images)
            assert list(before) == list(question['written'])
            for step, rows in before.items():
                hidden += same(rows, question['written'][step], f'{name} week {n} {step}')
        week['team_selections'] = [observe.clean_selection(t) for t in week['team_selections']]
    return old, hidden


def main():
    for number, (run, names) in enumerate(RUNS.items(), 1):
        folder = ROOT / '.cache/oracle/T672' / run
        record = {'schema': 'onenil-arch/t672-week-answers/2', 'policy': observe.POLICY, 'derived_from': run,
                  'starts': {k: {'file': v[0], 'sha256': v[1]} for k, v in observe.STARTS.items()}, 'scenarios': {}}
        total = 0
        for name in names:
            result, hidden = scenario(folder, name)
            total += hidden
            control = observe.SCENARIOS[name]['control']
            result['plan'] = {'visit': observe.SCENARIOS[name]['visit'], 'weeks': list(observe.SCENARIOS[name]['weeks'])}
            if run == 'run1' and name.startswith('keep'):
                result['plan']['weeks'][0] = {'3B6B': [observe.RETURN, observe.SPACE]}   # the first plan of the keep arms
            if control:
                for n, week in enumerate(result['weeks'], 1):
                    mine, other = folder / f'{name}.week{n}', folder / f'{control}.week{n}'
                    if other.exists():
                        week['unlike_control'] = observe.counts(other.read_bytes(), mine.read_bytes())
            record['scenarios'][name] = result
        with open(HERE / f'weeks-r{number:04d}.json', 'x') as handle:
            json.dump(record, handle, separators=(',', ':'))
            handle.write('\n')
        print(run, f'{total} bytes in names recorded as digests')


if __name__ == '__main__':
    main()
