#!/usr/bin/env python3
"""T254: review #559's fixes that need a run: the writable-mount control of T253 (#562) and the autosave's blocks with a stable read (#561).

    python3 runs/T254/check.py --check                  the committed records against the models of T252 and T253
    python3 runs/T254/check.py --record-control DIR DIR2   write control-r0001.json from the two control runs (append-only)
    python3 runs/T254/check.py --record-blocks DIR DIR DIR DIR   write autosave-blocks-r0001.json from the four runs auto0-1, auto0-2, auto1-1, auto1-2 (append-only)

1. The control (runs/T254/run_control.py): the T253 game and save with the folder mounted writable: the title's question at launch, no `ERROR` row, `y` gives the game's own screen. Two runs.
2. The autosave's blocks (runs/T254/run_autosave.py): T252's route with a stable read of every write, the digest of each of the 28 blocks of the saved game for each observation and the number of
bytes that differ per block between the observations of the game file; T252's model of the writes holds for these runs too.
Records hold digests, counts and decoded numbers (rule 13, 14); the screenshots are rendered screens (committed).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    """A task's checker, loaded once per process (a test run that loads it for its own tests shares it)."""
    key = f't{task}_check'
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules[key] = mod
    return mod


T252 = _load(252)
T253 = _load(253)
CONTROL = HERE / 'control-r0001.json'
BLOCKS = HERE / 'autosave-blocks-r0001.json'
CONTROL_RUNS = ['control1', 'control2']
CONTROL_SHOTS = ['00-launch', '01-after-y']
RUNS = T252.RUNS                                  # auto0-1, auto0-2, auto1-1, auto1-2
BLOCK_NAMES = ['DS:DCD8', 'DS:DCDA', '[DS:D7BA]', '[DS:D7BE]', '[DS:D7C2]', '[DS:D7C6]', '[DS:D7CA]', '[DS:D7CE]', '[DS:D7D2]', 'DS:D7D6', 'DS:DCA6', 'DS:DCAE', '[DS:DCB6]',
               'DS:DCBA', '[DS:DE84]', '[DS:DCBC]', '[DS:DCC0]', '[DS:DCC4]', '[DS:DCC8]', '[DS:DCD4]', '[DS:DCCC]', '[DS:DCD0]', '[DS:D7AA]', 'DS:D936', 'DS:D9E6', '[DS:DCDC]', 'DS:DCE0', '[DS:DCE2]']
SMALL_BLOCK = 64                                  # a block with at most this many differing bytes has them listed


# ---------------------------------------------------------------- the control

def control_errors(rec, directory):
    errs = []
    if sorted(rec['runs']) != CONTROL_RUNS:
        return ['the control runs']
    question = T253.question_row('Do you want to load a saved game')
    for name in CONTROL_RUNS:
        steps = rec['runs'][name]['steps']
        if [s['key'] for s in steps] != [None, 'y'] or [s['shot'] for s in steps] != CONTROL_SHOTS:
            errs.append(f'{name}: the steps')
            continue
        if steps[0]['bottom'] != question:
            errs.append(f'{name}: the launch screen is not the opening question')
        if steps[1]['bottom'].startswith('ERROR') or not steps[1]['bottom']:
            errs.append(f'{name}: the screen after y')
        if any(s['error_rows'] for s in steps):
            errs.append(f'{name}: an ERROR row')
        for s in steps:
            png = directory / name / f"{s['shot']}.png"
            if not png.exists() or hashlib.sha256(png.read_bytes()).hexdigest() != s['sha256']:
                errs.append(f"{name}/{s['shot']}.png: digest")
            elif T253.png_size(png.read_bytes()) != T253.SCREEN_SIZE:
                errs.append(f"{name}/{s['shot']}.png: the size")
    if errs:
        return errs
    strip = lambda r: {**r, 'steps': [{k: v for k, v in s.items() if k != 'sha256'} for s in r['steps']]}
    if strip(rec['runs']['control1']) != strip(rec['runs']['control2']):
        errs.append('the two control runs differ')
    for shot, row in zip(CONTROL_SHOTS, [question, '']):
        cells = T253.differing_cells((directory / 'control1' / f'{shot}.png').read_bytes(), (directory / 'control2' / f'{shot}.png').read_bytes())
        if cells is None or not cells <= T253.blink_cells(row):
            errs.append(f"{shot}: the two runs' screens differ outside the blinking letters")
    return errs


def make_control_record(run1, run2):
    return {'task': 'T254', 'kind': 'control', 'runs': {name: json.loads((Path(d) / 'files.json').read_text()) for name, d in (('control1', run1), ('control2', run2))}}


# ---------------------------------------------------------------- the autosave's blocks

def block_errors(rec):
    errs = []
    if sorted(rec['runs']) != sorted(RUNS):
        return ['the runs']
    for name in RUNS:
        run = rec['runs'][name]
        errs += T252.event_errors(name, run)
        if run['blocks'] != BLOCK_NAMES:
            errs.append(f'{name}: the blocks')
            continue
        if not isinstance(run['unstable_reads'], int) or run['unstable_reads'] < 0:
            errs.append(f'{name}: the unstable reads')
        events = run['events']
        for n, e in enumerate(events):
            if len(e['blocks']) != len(BLOCK_NAMES) or any(len(h) != 16 for h in e['blocks']):
                errs.append(f'{name} write {n}: the block digests')
        for x in range(len(events)):
            for y in range(x + 1, len(events)):
                same_file = events[x]['sha256'] == events[y]['sha256']
                if same_file != (events[x]['blocks'] == events[y]['blocks']):
                    errs.append(f'{name}: writes {x} and {y}: the file and its blocks disagree')
        games = [n for n, e in enumerate(events) if e['file'] == T252.GAME]
        if [(d['from'], d['to']) for d in run['diffs']] != list(zip(games, games[1:])):
            errs.append(f'{name}: the pairs of the game file')
            continue
        for d in run['diffs']:
            per = d['bytes_per_block']
            a, b = events[d['from']]['blocks'], events[d['to']]['blocks']
            if len(per) != len(BLOCK_NAMES) or d['total'] != sum(per) or [c > 0 for c in per] != [u != v for u, v in zip(a, b)]:
                errs.append(f"{name}: the differences {d['from']}-{d['to']}")
            small = {i for i, c in enumerate(per) if 0 < c <= SMALL_BLOCK}
            if {c['block'] for c in d['changes_of_small_blocks']} != small or any(sum(1 for c in d['changes_of_small_blocks'] if c['block'] == i) != per[i] for i in small):
                errs.append(f"{name}: the listed changes {d['from']}-{d['to']}")
    if errs:
        return errs
    for v in (0, 1):
        a, b = rec['runs'][f'auto{v}-1'], rec['runs'][f'auto{v}-2']
        strip = lambda r: {**{k: x for k, x in r.items() if k != 'unstable_reads'}, 'events': [{k: x for k, x in e.items() if k != 'at'} for e in r['events']]}      # the clock and the count of unstable reads are of the host's
        if strip(a) != strip(b):
            errs.append(f'auto{v}: the two runs differ')
    return errs + claim_errors(rec)


RECORD_SIZE, OWN_CLUB = 62, 130                   # the 176 club records of [DS:D7C2] are 0x3E bytes (4F6A: imul ax, [bp - 2], 0x3e); the human club of the save is club 130 (0x82)
CHANGED = [(8002, 0, 23), (8003, 0, 10), (8004, 23, 24), (8006, 24, 25), (8008, 25, 26), (8010, 26, 27), (8012, 27, 28), (8014, 28, 33), (8016, 33, 31), (8018, 31, 0), (8019, 10, 0), (8048, 15, 14)]
SETTING_BLOCK = '[DS:D7D2]'                        # the week-state record, which holds the byte `Auto save game`


def differing_blocks(a, b):
    return [BLOCK_NAMES[i] for i, (u, v) in enumerate(zip(a['blocks'], b['blocks'])) if u != v]


def claim_errors(rec):
    """What the autosave's file differs from the viewer's later save by (setting 1): 12 bytes of one block, in the human club's record (a run of words that moves one place, and a byte); and what
    the setting changes (the same games differ by the week-state block alone)."""
    errs = []
    runs = rec['runs']
    for name in ('auto1-1', 'auto1-2'):
        run = runs[name]
        diff = run['diffs'][-1]                              # the autosave (write 2) against the viewer's save (write 3)
        small = BLOCK_NAMES.index('[DS:D7C2]')
        if [(d['from'], d['to']) for d in run['diffs']][-1] != (2, 3) or diff['total'] != 12 or diff['bytes_per_block'][small] != 12:
            errs.append(f'{name}: the autosave and the viewer differ by 12 bytes of [DS:D7C2]')
        if [(c['offset'], c['from'], c['to']) for c in diff['changes_of_small_blocks']] != CHANGED:
            errs.append(f'{name}: the changed bytes')
        first, last = (OWN_CLUB - 1) * RECORD_SIZE, OWN_CLUB * RECORD_SIZE
        if not all(first <= c['offset'] < last for c in diff['changes_of_small_blocks']):
            errs.append(f'{name}: the changes are not in the human club\'s record')
        if differing_blocks(run['events'][2], run['events'][3]) != ['[DS:D7C2]']:
            errs.append(f'{name}: the blocks that differ')
    for n, (x, y) in enumerate((('auto1-1', 'auto0-1'), ('auto1-2', 'auto0-2'))):
        on, off = runs[x]['events'], runs[y]['events']
        for what, a, b in (('the crafted game', on[0], off[0]), ('the seasonal game', on[1], off[1]), ('the viewer\'s save', on[3], off[2])):
            if differing_blocks(a, b) != [SETTING_BLOCK]:
                errs.append(f'{x} and {y}: {what} differs by more than the week-state block')
    return errs


def make_blocks_record(dirs):
    named = {Path(d).name: Path(d) for d in dirs}
    if sorted(named) != sorted(RUNS):
        raise SystemExit('the runs are ' + ', '.join(RUNS))
    runs = {}
    for name, d in named.items():
        f = json.loads((d / 'files.json').read_text())
        f['steps'] = list(f.pop('files'))                  # the tags of the steps: their file snapshots hold times that differ between runs
        runs[name] = f
    return {'task': 'T254', 'kind': 'autosave-blocks', 'runs': runs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record-control', nargs=2, metavar='DIR')
    ap.add_argument('--record-blocks', nargs=4, metavar='DIR')
    a = ap.parse_args()
    for path, args, make in ((CONTROL, a.record_control, lambda x: make_control_record(*x)), (BLOCKS, a.record_blocks, make_blocks_record)):
        if args:
            if path.exists():
                raise SystemExit(f'{path.name} exists: records are immutable (rule 13)')
            path.write_text(json.dumps(make(args), indent=1, sort_keys=True) + '\n')
            print(f'wrote {path.relative_to(ROOT)}')
    for path, errors in ((CONTROL, lambda r: control_errors(r, HERE / 'control-r0001')), (BLOCKS, block_errors)):
        if not path.exists():
            raise SystemExit(f'T254 FAILED: {path.name} is missing')
        errs = errors(json.loads(path.read_text()))
        if errs:
            raise SystemExit(f'T254 FAILED ({path.name}):\n  ' + '\n  '.join(errs[:40]))
    print('T254 ok: the control (a writable mount: no bar) and the autosave runs with block digests')
    return 0


if __name__ == '__main__':
    sys.exit(main())
