#!/usr/bin/env python3
"""T249: the seasonal history list with two records and the viewer of each (F241, F240, F244): a second season's end on the game that T248's route leaves.

    python3 runs/T249/check.py --check                       the model of the list on two records; the committed run of the original
    python3 runs/T249/check.py --record <run1 dir> <run2 dir>   write two-records-r0001.json from two runs of runs/T249/run.py (append-only: refuses to overwrite)

1. The model (T244's, F241 items 3 and 4): the cursor of the list (Up and Down by one, no wrap), the records in use, the file name of the viewer from the record's year.
2. The run (`two-records-r0001.json`): two runs of the original; the screenshots' digests (15 per run, equal in both), the keys, the history records of the game decoded
   from its file (the year word of each record in use), the files of the game directory (`SAVE1.96` written by the season's `y`, `SAVE1.95` untouched), the tables of the
   two seasonal games decoded from their files (numbers only) and the relations between the screens.
Records hold digests, counts and decoded values (rules 13, 14).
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


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T244 = _load(244)
T246 = _load(246)
T248 = _load(248)
RECORD = HERE / 'two-records-r0001.json'
SHOTS = ['01-list-newest', '02-list-older', '03-list-older-again', '04-list-newest-again', '05-list-newest-top', '06-viewer-newest', '07-table-newest', '08-back-newest',
         '09-list-after-newest', '10-list-older', '11-viewer-older', '12-table-older', '13-back-older', '14-list-after-older', '15-menu']
SHOT_FILES = [s + '.png' for s in SHOTS]
ROUTE = ['Down', 'Down', 'Up', 'Up', 'Return', 'Return', 'Escape', 'Escape', 'Down', 'Return', 'Return', 'Escape', 'Escape', 'Escape']
# the keys of runs/T249/run.py once the list is open; the screenshot after the k-th key is SHOTS[k + 1]
LIST_KEYS = ['Down', 'Down', 'Up', 'Up', 'Return', 'Down', 'Return', 'Escape']      # the keys that the list itself reads (the others, Return and Escape inside a viewer, are the viewer's)
CODES = {'Up': T244.UP, 'Down': T244.DOWN, 'Return': T244.RETURN, 'Escape': T244.ESCAPE}
GAME_FILE = T246.GAME_FILE
NEWEST_LISTS = ['01-list-newest', '04-list-newest-again', '05-list-newest-top', '09-list-after-newest']       # the screens of the list with the cursor on the first record
OLDER_LISTS = ['02-list-older', '03-list-older-again', '10-list-older', '14-list-after-older']             # and on the second
SEASONAL_FILES = ('SAVE1.96', 'SAVE1.95')                  # newest first: the files that F240's save wrote for the two seasons
SEASON_WEEK = T248.SEASON_WEEK
ZERO_TABLE = [[0] * 10 for _ in range(16)]                 # a league before its first match (the second seasonal game was saved in the week of the season's end but its table was never played)


def record_bytes(year):
    """A history record in use with the year word (F182: byte 0x18 not 0, the word at 0x27, 0x3B bytes): what the viewer's name is made from."""
    record = bytearray(T244.RECORD_SIZE)
    record[T244.PRESENT_AT] = 1
    record[T244.YEAR_AT:T244.YEAR_AT + 2] = year.to_bytes(2, 'little')
    return bytes(record)


def list_positions(count, keys):
    """T244's model of the list (1AAE ... 1B3B): the cursor after each key and the records that Return opens."""
    pos, out, opened = 1, [], []
    for key in keys:
        if key == T244.RETURN:
            opened.append(pos)
        pos = T244.cursor(key, pos, count)
        out.append(pos)
    return out, opened


def viewer_files(records):
    """The files that the viewer opens for the records in use, newest first (1AE5 ... 1B1A, F241 item 4)."""
    return [T244.viewer_name(GAME_FILE, records, pos) for pos in range(1, len(records) + 1)]


def run_errors(rec):
    """What the two runs of runs/T249/run.py must show. `rec` is the record."""
    errs, shots = [], rec['shots']
    if sorted(shots) != sorted(SHOT_FILES) or rec['repeat'] != shots:
        return ['the screenshots are not the two runs\'']
    if rec['keys'] != ROUTE or rec['table_second_repeat'] != rec['table_second']:
        errs.append('the keys are not the route, or the second run decoded another table')
    d = lambda name: shots[name + '.png']
    count = len(rec['history'])
    records = [record_bytes(h['year']) for h in rec['history']]
    if count != 2 or [h['index'] for h in rec['history']] != [1, 2] or rec['history'][0]['year'] != rec['history'][1]['year'] + 1:
        errs.append('the game does not hold two records in use, the newer first and a year apart')
        return errs
    # the list: the cursor of the model, and the screens at the same position are equal, at two positions different
    positions, opened = list_positions(count, [CODES[k] for k in LIST_KEYS])
    newest, older = {d(n) for n in NEWEST_LISTS}, {d(n) for n in OLDER_LISTS}
    if (positions, opened) != ([2, 2, 1, 1, 1, 2, 2, 2], [1, 2]) or len(newest) != 1 or len(older) != 1 or newest == older:
        errs.append('the list does not follow the cursor of the model: Down, Down, Up, Up without wrapping')
    t248 = T248.json.loads(T248.RECORD.read_text())['shots']
    if older != {t248['01-history-list.png']} or d('11-viewer-older') != t248['02-viewer.png'] or d('12-table-older') != t248['item1.png']:
        errs.append('the older record is not the seasonal game of T248')
    if d('06-viewer-newest') == d('11-viewer-older') or d('07-table-newest') == d('12-table-older') or d('08-back-newest') != d('06-viewer-newest') or d('13-back-older') != d('11-viewer-older'):
        errs.append('the two viewers do not show two games with the menu back on Escape')
    if len({d('15-menu'), *newest, *older, d('06-viewer-newest')}) != 4:
        errs.append('the main menu does not follow the list')
    if viewer_files(records) != list(SEASONAL_FILES):
        errs.append('the files that the model opens are not the seasonal files')
    if rec['table_first'] != [list(r) for r in T248.READING] or rec['table_second'] != ZERO_TABLE:
        errs.append('the tables of the two seasonal games are not the screens\'')
    files = rec['files']
    newest, oldest = files.get(SEASONAL_FILES[0]), files.get(SEASONAL_FILES[1])
    if not newest or (newest['week'], newest['season'], newest['bytes']) != (SEASON_WEEK, 2, T246.SIZE):
        errs.append('the second season\'s file is not the game a week back')
    if not oldest or oldest['sha256'] != rec['seasonal_save_sha256'] or (oldest['week'], oldest['season']) != (SEASON_WEEK, 1):
        errs.append('the first season\'s file was written again')
    current = files.get(GAME_FILE)
    if not current or (current['week'], current['season']) != (0, 3) or sorted(files) != sorted([GAME_FILE, *SEASONAL_FILES]):
        errs.append('the current game is not the third season\'s, with the two seasonal files beside it')
    if rec['names'] != {'D731': GAME_FILE, 'D73E': 'C:\\' + GAME_FILE, 'D6EC': 'C:\\'}:
        errs.append('the names are not the game\'s')
    if rec['source_week_byte'] == SEASON_WEEK or rec['source_save_sha256'] == rec['crafted_save_sha256']:
        errs.append('the save was not crafted')
    return errs


def record_errors(rec, directory=HERE / 'run-r0001'):
    errs = run_errors(rec)
    if errs and errs[0].startswith('the screenshots'):
        return errs
    bad = [f'{n}: digest' for n in SHOT_FILES if hashlib.sha256((directory / n).read_bytes()).hexdigest() != rec['shots'][n]]
    return errs + bad


def make_record(run1, run2):
    d1, d2 = Path(run1), Path(run2)
    raw, other = json.loads((d1 / 'files.json').read_text()), json.loads((d2 / 'files.json').read_text())
    last = raw['files'][next(reversed(raw['files']))]
    return {'task': 'T249', 'crafted_save_sha256': raw['crafted_save_sha256'], 'source_save_sha256': raw['source_save_sha256'], 'seasonal_save_sha256': raw['seasonal_save_sha256'],
            'source_week_byte': raw['source_week_byte'], 'emulator': 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T249/run.py', 'keys': ROUTE,
            'names': raw['before'], 'history': raw['history'], 'table_first': raw['table_first'], 'table_second': raw['table_second'],
            'table_second_repeat': other['table_second'], 'shots': {f: hashlib.sha256((d1 / f).read_bytes()).hexdigest() for f in SHOT_FILES},
            'repeat': {f: hashlib.sha256((d2 / f).read_bytes()).hexdigest() for f in SHOT_FILES},
            'files': {n: {k: v[k] for k in ('sha256', 'bytes')} | {'week': v['week_byte'], 'season': v['season_byte']} for n, v in last.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T249 FAILED:\n  ' + '\n  '.join(errs))
        print('T249 run ok: two records in the list, the cursor without wrap, the viewer of each record opens its seasonal file')
    return 0


if __name__ == '__main__':
    sys.exit(main())
