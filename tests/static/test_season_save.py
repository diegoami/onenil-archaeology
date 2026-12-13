"""T243 (F240): the season-end question and the seasonal save: the cited listing, the data lines, the tables, the constants, the name of the file, the state the save writes, the gate of the question, and the committed sessions and the T61 file record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t243_check", ROOT / "runs/T243/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T243/screen-r0001.json'
COUNTS = {'answered yes': 3, 'files of the size of a save': 2, 'questions': 3, 'questions drawn': 3, 'seasonal file named by the rule': 1}
CITED = {(f, a): t for f, a, t in check.CITED}
SESSIONS = check.T242.all_sessions()
BY_FOLDER = dict(SESSIONS)
RECORD = json.loads(check.RECORD_FILES.read_text())
R4 = 'runs/T61/session-r0004'


def cited(name, addr):
    return CITED[(name, addr)]


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_data_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 870 and len(check.DATA_LINES) == 7


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_a_changed_data_line_is_refused(monkeypatch):
    f, a, t = check.DATA_LINES[0]
    monkeypatch.setattr(check, 'CITED', [])
    monkeypatch.setattr(check, 'DATA_LINES', [(f, a, t + 'x')])
    assert check.listing_errors() == [f'{f} {a}: {t}x']
    monkeypatch.setattr(check, 'DATA_LINES', [(f, '0001', t)])
    assert len(check.listing_errors()) == 1


def test_the_data_lines_are_the_strings_the_model_uses():
    texts = {(f, a): t for f, a, t in check.DATA_LINES}
    assert texts[('seg_01EF_07.asm', '4CB6')] == f"pstr '{check.QUESTION}'"
    assert texts[('seg_1B55_12.asm', '7958')] == 'db 01 2E ; ..' and texts[('seg_1B55_12.asm', '798F')] == 'db 01 2E ; ..'
    assert texts[('seg_1B55_01.asm', '00BF')] == 'db 01 30 ; .0' and check.POINT == '.' and check.ZERO == '0'
    assert texts[('seg_232A_01.asm', '054D')] == "pstr '? (Y/N)'" and texts[('seg_232A_01.asm', '06DD')] == "pstr '? (Y/N)'"


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xA2A6, 2), (0xA2CA, 32)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


# ---------------------------------------------------------------- the constants

def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.ROW) == (25, 80, 24)
    assert (check.SEASON_END, check.SAVED_WEEK_STEP) == (0x3A, 1)
    assert check.QUESTION == 'Do you want to save the full seasonal information'
    assert (check.NAME_LIMIT, check.FILE_LIMIT, check.YEAR_LIMIT, check.PATH_LIMIT) == (15, 12, 10, 0x50)
    assert (check.CENTURY, check.ZERO, check.EXTENSION, check.POINT) == (100, '0', '.1-0', '.')
    assert check.LABEL.search('│ SEASON  1994/95 │').groups() == ('1994', '95')
    assert check.LABEL.search('SEASON 1994/9') is None and check.LABEL.search('SEASON1994/95') is None


def test_the_constants_are_the_listing():
    assert cited('seg_01EF_07.asm', '4E78') == f'cmp byte ptr es:[di], {check.SEASON_END:#x}'
    assert cited('seg_1B55_12.asm', '7A57') == f'mov byte ptr es:[di], {check.SEASON_END:#x}'
    assert cited('seg_1B55_12.asm', '79A1') == 'dec byte ptr es:[di]'
    assert cited('seg_1B55_12.asm', '7986') == f'push {check.NAME_LIMIT:#x}' and cited('seg_1B55_12.asm', '79FF') == f'push {check.FILE_LIMIT:#x}'
    assert cited('seg_1B55_12.asm', '7A25') == f'push {check.PATH_LIMIT:#x}' and cited('seg_1B55_01.asm', '00E4') == f'push {check.YEAR_LIMIT:#x}'
    assert cited('seg_1B55_01.asm', '00D0') == f'mov cx, {check.CENTURY:#x}'
    assert cited('seg_01EF_07.asm', '4E8C') == 'call far 1B55:7991' and cited('seg_1B55_12.asm', '7A2D') == 'call 0xde2'
    assert cited('seg_1B55_12.asm', '79EB') == 'add ax, word ptr [0xdcda]' and cited('seg_1B55_12.asm', '79EF') == 'dec ax'
    assert cited('seg_1B55_01.asm', '00EB') == 'cmp byte ptr [bp - 0xc], 1'


# ---------------------------------------------------------------- the name

def test_two_digits():
    for year, want in ((5, '05'), (9, '09'), (0, '00'), (10, '10'), (95, '95'), (100, '00'), (1995, '95'), (1996, '96'), (2000, '00'), (2009, '09'), (65535, '35')):
        assert check.two_digits(year) == want, year


def test_the_name_part_is_the_file_name_up_to_the_first_point():
    assert check.name_part('SAVE1.1-0') == 'SAVE1' and check.name_part('MANUAL.1-0') == 'MANUAL'
    assert check.name_part('A.B.C') == 'A' and check.name_part('.1-0') == '' and check.name_part('NOPOINT') == ''
    assert check.name_part('X.') == 'X'


def test_the_name_part_keeps_15_characters():
    assert check.name_part('ABCDEFGHIJKLMNO.1-0') == 'ABCDEFGHIJKLMNO'
    assert check.name_part('ABCDEFGHIJKLMNOP.1-0') == 'ABCDEFGHIJKLMNO'
    assert check.name_part('ABCDEFGHIJKLMN.1-0') == 'ABCDEFGHIJKLMN'


def test_the_year_is_the_season_plus_the_base_year_less_one():
    assert check.season_year(1995, 1) == 1995 and check.season_year(1995, 2) == 1996 and check.season_year(1994, 3) == 1996
    assert check.season_year(65535, 2) == 0 and check.season_year(0, 0) == 0xFFFF and check.season_year(1995, 0) == 1994


def test_the_seasonal_name():
    assert check.seasonal_name('SAVE1.1-0', 1995) == 'SAVE1.95' and check.seasonal_name('MANUAL.1-0', 1996) == 'MANUAL.96'
    assert check.seasonal_name('SAVE1.1-0', 2000) == 'SAVE1.00' and check.seasonal_name('SAVE1.1-0', 1905) == 'SAVE1.05'
    assert check.seasonal_name('NOPOINT', 1995) == '.95' and check.seasonal_name('.1-0', 1995) == '.95'


def test_the_seasonal_name_keeps_12_characters():
    assert check.seasonal_name('ABCDEFGHI.1-0', 1995) == 'ABCDEFGHI.95'
    assert check.seasonal_name('ABCDEFGHIJ.1-0', 1995) == 'ABCDEFGHIJ.9'
    assert check.seasonal_name('ABCDEFGHIJK.1-0', 1995) == 'ABCDEFGHIJK.'
    assert check.seasonal_name('ABCDEFGHIJKLMNOPQRST.1-0', 1995) == 'ABCDEFGHIJKL'
    assert len(check.seasonal_name('ABCDEFGHIJKLMNO.1-0', 1995)) == 12 and len(check.seasonal_name('A.1-0', 1995)) == 4


# ---------------------------------------------------------------- the save

def state(**kw):
    base = {'week': 0x3A, 'season': 1, 'part': 'SAVE1.1-0', 'path': 'C:\\ONE\\', 'file': 'C:\\ONE\\SAVE1.1-0'}
    base.update(kw)
    return base


def test_the_seasonal_save_writes_the_game_one_week_back_under_the_new_name():
    written, week, after = check.seasonal_save(state(), 1995)
    assert written == 'C:\\ONE\\SAVE1.95' and week == 0x39
    assert after == state()      # DS:D731 is inside the 82 bytes put back (F242): the game's name part stays
    written, week, after = check.seasonal_save(state(season=2, part='MANUAL.1-0'), 1995)
    assert written == 'C:\\ONE\\MANUAL.96' and after['part'] == 'MANUAL.1-0' and after['file'] == 'C:\\ONE\\SAVE1.1-0'


def test_the_week_byte_is_put_back_as_the_constant_not_as_it_was():
    written, week, after = check.seasonal_save(state(week=0x30), 1995)
    assert week == 0x2F and after['week'] == 0x3A
    assert check.seasonal_save(state(week=0), 1995)[1] == 0xFF


def test_the_path_and_the_file_name_are_kept_by_the_save():
    st = state(path='D:\\GAMES\\ONE-NIL\\', file='D:\\GAMES\\ONE-NIL\\X.1-0')
    written, week, after = check.seasonal_save(st, 1995)
    assert written == 'D:\\GAMES\\ONE-NIL\\SAVE1.95' and after['path'] == st['path'] and after['file'] == st['file']
    assert after['part'] == st['part']
    long = state(path='P' * 80)
    assert check.seasonal_save(long, 1995)[0] == 'P' * 80
    assert check.seasonal_save(state(path='P' * 75), 1995)[0] == 'P' * 75 + 'SAVE1'


# ---------------------------------------------------------------- the gate

def test_the_week_advance_asks_at_the_end_of_the_season():
    ask = ('ask', 'Do you want to save the full seasonal information')
    assert check.week_end_events(0x3A, 1) == [ask, 'seasonal save', 'new season']
    assert check.week_end_events(0x3A, 0) == [ask, 'new season']
    for week in (0, 1, 0x39, 0x3B, 0x1A, 0xBA, 0x3A - 1):
        assert check.week_end_events(week, 1) == ['week'], week


# ---------------------------------------------------------------- the screens

def test_the_question_screen_is_the_week_with_the_question_in_the_last_row():
    steps = BY_FOLDER[R4]
    before = check.T242.rows_of(steps[13][1])
    drawn = check.question_screen(before)
    assert drawn == check.T242.rows_of(steps[14][1]) and drawn[:24] == before[:24]
    assert drawn[24] == '■' * 11 + ' Do you want to save the full seasonal information? (Y/N) ' + '■' * 11
    assert len(drawn) == 25 and before[24].strip() == 'press any key'


def test_the_label_of_the_season():
    steps = BY_FOLDER[R4]
    menu = check.T242.rows_of(steps[11][1])
    assert check.T242.is_menu(menu) and check.season_of(menu) == (1994, '95')
    assert check.season_of(['', 'x']) is None


def test_the_questions_of_the_sessions():
    got = check.questions(SESSIONS)
    assert got == [('runs/T61/session-r0002', 69, 'SAVE1.1-0', (1994, '95')), ('runs/T61/session-r0003', 14, 'SAVE1.1-0', (1994, '95')), ('runs/T61/session-r0004', 14, 'SAVE1.1-0', (1994, '95'))]


def test_a_question_before_any_main_screen_has_no_game():
    steps = copy.deepcopy(BY_FOLDER[R4])
    for _, st in steps[:14]:
        st['text'] = st['text'].replace('GAME NAME:', 'GAME NAMX:')
    assert check.questions([(R4, steps)]) == [(R4, 14, None, None)]


# ---------------------------------------------------------------- the committed sessions

def test_the_committed_sessions_agree_with_the_rules():
    counts, bad = check.invariants(SESSIONS, RECORD)
    assert bad == [] and counts == COUNTS


def test_the_record_is_the_counts():
    assert json.loads(REC.read_text()) == {'task': 'T243', 'counts': COUNTS}


def test_the_t61_record():
    assert RECORD['capture'] == 'runs/T61/session-r0004/step-0019.json'
    assert sorted(RECORD['files']) == ['SAVE1.1-0', 'SAVE1.95'] and all(f['bytes'] == check.SAVE.SIZE == 194426 for f in RECORD['files'].values())


def one(upto=None):
    steps = copy.deepcopy(BY_FOLDER[R4])
    return [(R4, steps[:upto] if upto else steps)]


def rec(**kw):
    out = copy.deepcopy(RECORD)
    out.update(kw)
    return out


def test_a_changed_question_row_is_refused():
    sessions = one()
    sessions[0][1][14][1]['text'] = sessions[0][1][14][1]['text'].replace('information?', 'information.')
    counts, bad = check.invariants(sessions, RECORD)
    assert (sessions[0][1][14][0], 'drawn') in bad and 'questions drawn' not in counts


def test_a_question_whose_screen_above_changed_is_refused():
    sessions = one()
    st = sessions[0][1][13][1]
    before = check.T242.rows_of(st)
    assert 'e' in ''.join(before[:24])
    st['text'] = st['text'].replace('e', 'x', 1)
    assert check.T242.rows_of(st)[:24] != before[:24]
    assert (sessions[0][1][14][0], 'drawn') in check.invariants(sessions, RECORD)[1]


def test_a_question_without_an_answer_is_refused():
    sessions = one(15)
    assert (sessions[0][1][14][0], 'no answer') in check.invariants(sessions, RECORD)[1]
    sessions = one()
    sessions[0][1][15][1]['keys'] = ['x']
    assert (sessions[0][1][14][0], 'no answer') in check.invariants(sessions, RECORD)[1]


def test_an_answer_in_the_last_step_is_found():
    counts, bad = check.invariants(one(16), RECORD)
    assert counts['answered yes'] == 1 and bad == []


def test_an_answer_no_is_counted_apart():
    sessions = one()
    sessions[0][1][15][1]['keys'] = ['n']
    counts, bad = check.invariants(sessions, RECORD)
    assert counts['answered no'] == 1 and counts.get('answered yes', 0) == 0 and bad == []
    sessions[0][1][15][1]['keys'] = ['Y']
    assert check.invariants(sessions, RECORD)[0]['answered yes'] == 1


def test_a_file_that_the_rule_does_not_name_is_refused():
    files = copy.deepcopy(RECORD['files'])
    files['SAVE1.96'] = files.pop('SAVE1.95')
    counts, bad = check.invariants(one(), rec(files=files))
    assert any(b[1] == 'file' and b[2] == 'SAVE1.95' for b in bad) and 'seasonal file named by the rule' not in counts
    files = copy.deepcopy(RECORD['files'])
    del files['SAVE1.1-0']
    counts, bad = check.invariants(one(), rec(files=files))
    assert any(b[1] == 'file' for b in bad)


def test_a_file_of_another_size_is_not_counted():
    files = copy.deepcopy(RECORD['files'])
    files['SAVE1.95']['bytes'] += 1
    counts, bad = check.invariants(one(), rec(files=files))
    assert counts['files of the size of a save'] == 1 and bad == []


def test_a_capture_before_the_question_is_refused():
    counts, bad = check.invariants(one(), rec(capture='runs/T61/session-r0004/step-0014.json'))
    assert bad == [('runs/T61/session-r0004/step-0014.json', 'no question before the capture')]
    counts, bad = check.invariants(one(), rec(capture='runs/T61/session-r0004/step-0015.json'))
    assert bad == [] and counts['seasonal file named by the rule'] == 1
    counts, bad = check.invariants(one(), rec(capture='runs/T61/session-r0001/step-0019.json'))
    assert bad == [('runs/T61/session-r0001/step-0019.json', 'no question before the capture')]


def test_a_label_that_is_not_the_name_year_is_refused():
    sessions = one()
    for _, st in sessions[0][1][:14]:
        st['text'] = st['text'].replace('1994/95', '1994/96')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [(R4 + '/step-0019.json', 'label', (1994, '96'))]


def test_a_game_without_a_main_screen_before_the_question_is_refused():
    sessions = one()
    for _, st in sessions[0][1][:14]:
        st['text'] = st['text'].replace('GAME NAME:', 'GAME NAMX:')
    counts, bad = check.invariants(sessions, RECORD)
    assert bad == [('runs/T61/session-r0004/step-0019.json', 'no question before the capture')]


def test_the_last_question_before_the_capture_names_the_file():
    steps = one(16)[0][1]
    later = copy.deepcopy(steps)
    for _, st in later:
        st['text'] = st['text'].replace('1994/95', '1995/96')
    both = [(R4, steps + later)]
    assert [q[1] for q in check.questions(both)] == [14, 30]
    counts, bad = check.invariants(both, rec(capture='runs/T61/session-r0004/step-0040.json'))
    assert bad == [('runs/T61/session-r0004/step-0040.json', 'file', 'SAVE1.96', ['SAVE1.1-0', 'SAVE1.95'])]
    counts, bad = check.invariants(both, rec(capture='runs/T61/session-r0004/step-0020.json'))
    assert bad == []
