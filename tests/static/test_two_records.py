"""T249 (F245): the seasonal history list with two records and the viewer of each, on a second season's end."""
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t249_check", ROOT / "runs/T249/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
RUN = check.HERE / 'run-r0001'
T244 = check.T244


def mutated(path, value):
    rec = copy.deepcopy(RECORD)
    node = rec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    if path[0] == 'shots':
        rec['repeat'][path[1]] = value
    return rec


def errors_of(rec):
    return check.record_errors(rec, RUN)


def test_the_committed_record_holds():
    assert errors_of(RECORD) == [] and check.record_errors(RECORD) == [] and RECORD['task'] == 'T249'
    assert RECORD['emulator'] == 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T249/run.py'
    assert RECORD['keys'] == check.ROUTE and len(check.ROUTE) == 14 and len(check.SHOTS) == 15 == len(check.SHOT_FILES) == len(RECORD['shots'])
    assert RECORD['shots'] == RECORD['repeat'] and RECORD['table_second'] == RECORD['table_second_repeat']


def test_the_list_keys_are_the_routes_keys_that_the_list_reads():
    assert check.LIST_KEYS == ['Down', 'Down', 'Up', 'Up', 'Return', 'Down', 'Return', 'Escape']
    assert check.ROUTE[:5] == ['Down', 'Down', 'Up', 'Up', 'Return'] and check.ROUTE[-3:] == ['Escape'] * 3
    assert check.NEWEST_LISTS == [check.SHOTS[k] for k in (0, 3, 4, 8)] and check.OLDER_LISTS == [check.SHOTS[k] for k in (1, 2, 9, 13)]
    assert check.CODES == {'Up': 5, 'Down': 6, 'Return': 2, 'Escape': 1}
    assert check.SEASONAL_FILES == ('SAVE1.96', 'SAVE1.95') and check.SEASON_WEEK == 0x39 and check.GAME_FILE == 'SAVE1.1-0'


def test_the_model_of_the_cursor_on_two_records():
    keys = [check.CODES[k] for k in check.LIST_KEYS]
    assert check.list_positions(2, keys) == ([2, 2, 1, 1, 1, 2, 2, 2], [1, 2])
    assert check.list_positions(2, [6, 6, 6]) == ([2, 2, 2], [])
    assert check.list_positions(2, [5, 5]) == ([1, 1], [])
    assert check.list_positions(1, [2, 6, 2]) == ([1, 1, 1], [1, 1])
    assert check.list_positions(3, [10, 9, 2]) == ([3, 1, 1], [1])


def test_the_files_that_the_viewer_opens_follow_the_years_of_the_records():
    record = check.record_bytes
    assert len(record(1998)) == 0x3B and record(1998)[0x18] == 1 and record(1998)[0x27:0x29] == (1998).to_bytes(2, 'little') and not any(record(1998)[:0x18]) and not any(record(1998)[0x19:0x27]) and not any(record(1998)[0x29:])
    assert check.viewer_files([record(1998), record(1997)]) == ['SAVE1.96', 'SAVE1.95']
    assert check.viewer_files([record(1999)]) == ['SAVE1.97'] and check.viewer_files([record(2000), record(1999), record(1998)]) == ['SAVE1.98', 'SAVE1.97', 'SAVE1.96']
    assert RECORD['history'] == [{'index': 1, 'year': 1998}, {'index': 2, 'year': 1997}]


def test_the_screens_of_the_run():
    s = {k[:-4]: v for k, v in RECORD['shots'].items()}
    t248 = json.loads(check.T248.RECORD.read_text())['shots']
    assert s['02-list-older'] == s['03-list-older-again'] == s['10-list-older'] == s['14-list-after-older'] == t248['01-history-list.png']
    assert s['01-list-newest'] == s['04-list-newest-again'] == s['05-list-newest-top'] == s['09-list-after-newest'] != s['02-list-older']
    assert s['11-viewer-older'] == s['13-back-older'] == t248['02-viewer.png'] and s['12-table-older'] == t248['item1.png']
    assert s['06-viewer-newest'] == s['08-back-newest'] != s['11-viewer-older'] and s['07-table-newest'] != s['12-table-older']
    assert len({s['15-menu'], s['01-list-newest'], s['02-list-older'], s['06-viewer-newest']}) == 4


def test_the_tables_files_and_names_of_the_run():
    assert RECORD['table_first'] == [list(r) for r in check.T248.READING] and RECORD['table_second'] == check.ZERO_TABLE and len(check.ZERO_TABLE) == 16 and check.T248.table_errors(check.ZERO_TABLE) == []
    files = RECORD['files']
    assert sorted(files) == ['SAVE1.1-0', 'SAVE1.95', 'SAVE1.96']
    assert (files['SAVE1.96']['week'], files['SAVE1.96']['season'], files['SAVE1.96']['bytes']) == (0x39, 2, 194426)
    assert files['SAVE1.95']['sha256'] == RECORD['seasonal_save_sha256'] and (files['SAVE1.95']['week'], files['SAVE1.95']['season']) == (0x39, 1)
    assert (files['SAVE1.1-0']['week'], files['SAVE1.1-0']['season']) == (0, 3)
    assert RECORD['names'] == {'D731': 'SAVE1.1-0', 'D73E': 'C:\\SAVE1.1-0', 'D6EC': 'C:\\'}
    assert RECORD['source_week_byte'] == 0 and RECORD['crafted_save_sha256'] != RECORD['source_save_sha256']


def test_a_wrong_set_of_screenshots_or_a_run_that_differs_is_refused():
    rec = copy.deepcopy(RECORD)
    del rec['shots']['15-menu.png']
    assert errors_of(rec) == ['the screenshots are not the two runs\'']
    assert errors_of(mutated(['repeat', '06-viewer-newest.png'], '0' * 64)) == ['the screenshots are not the two runs\'']
    bad = 'the keys are not the route, or the second run decoded another table'
    assert errors_of(mutated(['keys'], RECORD['keys'][:-1])) == [bad]
    other = copy.deepcopy(RECORD['table_second'])
    other[0][0] = 1
    assert errors_of(mutated(['table_second_repeat'], other)) == [bad]


@pytest.mark.parametrize('history', [[], [{'index': 1, 'year': 1998}], [{'index': 1, 'year': 1998}, {'index': 2, 'year': 1996}],
                                     [{'index': 2, 'year': 1998}, {'index': 3, 'year': 1997}], [{'index': 1, 'year': 1997}, {'index': 2, 'year': 1998}],
                                     [{'index': 1, 'year': 1998}, {'index': 2, 'year': 1997}, {'index': 3, 'year': 1996}]])
def test_a_history_that_is_not_two_records_a_year_apart_the_newer_first_is_refused(history):
    assert errors_of(mutated(['history'], history)) == ['the game does not hold two records in use, the newer first and a year apart']


def test_a_list_that_does_not_follow_the_cursor_is_refused():
    s = RECORD['shots']
    follow = 'the list does not follow the cursor of the model: Down, Down, Up, Up without wrapping'
    for name in ('03-list-older-again', '04-list-newest-again', '05-list-newest-top', '09-list-after-newest', '10-list-older', '14-list-after-older'):
        assert follow in errors_of(mutated(['shots', name + '.png'], '0' * 64))
    assert follow in errors_of(mutated(['shots', '02-list-older.png'], s['01-list-newest.png']))
    assert 'the older record is not the seasonal game of T248' in errors_of(mutated(['shots', '02-list-older.png'], s['01-list-newest.png']))


def test_viewers_that_coincide_or_do_not_come_back_are_refused():
    s = RECORD['shots']
    older = 'the older record is not the seasonal game of T248'
    for name in ('11-viewer-older', '12-table-older'):
        assert older in errors_of(mutated(['shots', name + '.png'], '0' * 64))
    two = 'the two viewers do not show two games with the menu back on Escape'
    assert two in errors_of(mutated(['shots', '06-viewer-newest.png'], s['11-viewer-older.png']))
    assert two in errors_of(mutated(['shots', '07-table-newest.png'], s['12-table-older.png']))
    assert two in errors_of(mutated(['shots', '08-back-newest.png'], s['07-table-newest.png']))
    assert two in errors_of(mutated(['shots', '13-back-older.png'], s['12-table-older.png']))
    menu = 'the main menu does not follow the list'
    assert menu in errors_of(mutated(['shots', '15-menu.png'], s['01-list-newest.png']))
    assert menu in errors_of(mutated(['shots', '15-menu.png'], s['02-list-older.png']))
    assert menu in errors_of(mutated(['shots', '15-menu.png'], s['06-viewer-newest.png']))


def test_tables_files_names_and_the_crafting_are_checked():
    tables = 'the tables of the two seasonal games are not the screens\''
    other = copy.deepcopy(RECORD['table_first'])
    other[3][1] += 1
    assert errors_of(mutated(['table_first'], other)) == [tables]
    zero = copy.deepcopy(RECORD['table_second'])
    zero[5][9] = 1
    rec = mutated(['table_second'], zero)
    rec['table_second_repeat'] = zero
    assert errors_of(rec) == [tables]
    for field, value in (('week', 0), ('season', 1), ('bytes', 1)):
        assert errors_of(mutated(['files', 'SAVE1.96', field], value)) == ['the second season\'s file is not the game a week back']
    for field, value in (('sha256', '0' * 64), ('week', 0), ('season', 2)):
        assert errors_of(mutated(['files', 'SAVE1.95', field], value)) == ['the first season\'s file was written again']
    cur = 'the current game is not the third season\'s, with the two seasonal files beside it'
    assert errors_of(mutated(['files', 'SAVE1.1-0', 'season'], 2)) == [cur] and errors_of(mutated(['files', 'SAVE1.1-0', 'week'], 1)) == [cur]
    rec = copy.deepcopy(RECORD)
    rec['files']['SAVE1.97'] = rec['files']['SAVE1.96']
    assert errors_of(rec) == [cur]
    rec = copy.deepcopy(RECORD)
    del rec['files']['SAVE1.96']
    assert errors_of(rec)[0] == 'the second season\'s file is not the game a week back'
    assert errors_of(mutated(['names', 'D6EC'], 'C:\\X\\')) == ['the names are not the game\'s']
    save = 'the save was not crafted'
    assert errors_of(mutated(['source_week_byte'], 0x39)) == [save]
    assert errors_of(mutated(['source_save_sha256'], RECORD['crafted_save_sha256'])) == [save]


def test_a_screenshot_that_is_not_the_recorded_one_is_refused(tmp_path):
    for name in check.SHOT_FILES:
        (tmp_path / name).write_bytes((RUN / name).read_bytes())
    assert check.record_errors(RECORD, tmp_path) == []
    (tmp_path / '07-table-newest.png').write_bytes((RUN / '12-table-older.png').read_bytes())
    assert check.record_errors(RECORD, tmp_path) == ['07-table-newest.png: digest']


def test_the_record_is_made_from_two_runs_of_the_script(tmp_path):
    runs = []
    for k in (1, 2):
        d = tmp_path / f'r{k}'
        d.mkdir()
        for name in check.SHOT_FILES:
            (d / name).write_bytes(f'{name}{k % 1}'.encode())
        raw = {'source_save_sha256': 'aa', 'seasonal_save_sha256': 'ss', 'crafted_save_sha256': 'bb', 'source_week_byte': 7, 'history': [{'index': 1, 'year': 1998}],
               'table_first': [[1]], 'table_second': [[k]], 'before': {'D731': 'X'},
               'files': {'t1': {'SAVE1.1-0': {'sha256': 'c', 'bytes': 3, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 1, 'season_byte': 2, 'year_word': 1995}},
                         't2': {'SAVE1.95': {'sha256': 'd', 'bytes': 4, 'ctime_ns': 9, 'mtime_ns': 8, 'week_byte': 5, 'season_byte': 6, 'year_word': 1995}}}}
        (d / 'files.json').write_text(json.dumps(raw))
        runs.append(d)
    rec = check.make_record(*runs)
    assert rec['task'] == 'T249' and rec['keys'] == RECORD['keys'] and rec['names'] == {'D731': 'X'} and rec['history'] == [{'index': 1, 'year': 1998}]
    assert rec['table_first'] == [[1]] and rec['table_second'] == [[1]] and rec['table_second_repeat'] == [[2]]
    assert rec['files'] == {'SAVE1.95': {'sha256': 'd', 'bytes': 4, 'week': 5, 'season': 6}}
    assert (rec['crafted_save_sha256'], rec['source_save_sha256'], rec['seasonal_save_sha256'], rec['source_week_byte']) == ('bb', 'aa', 'ss', 7) and rec['emulator'] == RECORD['emulator']
    assert rec['shots']['06-viewer-newest.png'] == hashlib.sha256(b'06-viewer-newest.png0').hexdigest() == rec['repeat']['06-viewer-newest.png'] and len(rec['shots']) == 15


def test_a_model_that_opens_other_files_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'viewer_files', lambda records: ['SAVE1.97', 'SAVE1.95'])
    assert errors_of(RECORD) == ['the files that the model opens are not the seasonal files']
