"""T240 (F237): the manager's nationality list of a new game: the cited listing, the tables, the constants, the page and the row of the default, the keys, the drawing of the box, the committed screens and sessions, and the data-segment reader that now expands the repeated rows."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t240_check", ROOT / "runs/T240/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T240/screen-r0001.json'
COUNTS = {'bars right': 8, 'chosen ENGLAND': 5, 'chosen ITALY': 1, 'chosen SPAIN': 1, 'list screens': 8, 'lists': 7, 'screens drawn': 8}
LEFT, UP, DOWN, RIGHT, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 7, 5, 6, 8, 9, 0xA, 0xB, 0xC, 2, 1


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 482


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0x145E, 9), (0x3138, 67), (0x6322, 35), (0x7076, 209), (0x9A2C, 2064)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.PAGE, check.LAST_START, check.NAMES) == (25, 80, 16, 113, 128)
    assert (check.NAME_AT, check.NAME_SIZE, check.NAME_ROW, check.NAME_COL) == (0x9A2C, 16, 3, 57)
    assert (check.BAR_ROW, check.BAR_COL, check.BAR_WIDTH, check.NAME_ATTR, check.BAR_ATTR) == (2, 56, 17, 2, 0x70)
    assert (check.ARROW_ROW, check.ARROW_COL, check.ARROW_ATTR, check.ARROW_LAST) == (20, 57, 0xE, 0x84)
    assert (check.BOX_ROWS, check.BOX_COLS, check.FRAME_ROWS, check.FRAME_COLS) == ((2, 22), (55, 74), (20, 23), (0, 19))
    assert (check.LEFT, check.UP, check.DOWN, check.RIGHT, check.HOME, check.END, check.PGUP, check.PGDN, check.RETURN) == (7, 5, 6, 8, 9, 10, 11, 12, 2)


def test_the_names():
    assert [check.name(i) for i in (0, 1, 2, 9, 16, 17, 25, 26, 113, 128)] == ['UNKNOWN', 'ALBANIA', 'AUSTRIA', 'ENGLAND', 'ITALY', 'LUXEMBOURG', 'SCOTLAND', 'SPAIN', 'NEPAL', 'YEMEN AR']
    assert all(check.name(i).isupper() or '.' in check.name(i) for i in range(1, 129))


# ---------------------------------------------------------------- the data segment

def test_the_data_segment_has_no_hole():
    ds = check.T216.T189.DS
    assert all(a in ds for a in range(0xA530))
    for hole in (0x13C0, 0x13E0, 0x70C0, 0x70E0):
        base = 0x13A0 if hole < 0x2000 else 0x70A0
        assert [ds[hole + i] for i in range(32)] == [ds[base + i] for i in range(32)]


def test_the_reader_expands_the_repeated_rows(monkeypatch, tmp_path):
    folder = tmp_path / 'static/1-0-exe/data'
    folder.mkdir(parents=True)
    row = lambda a, v: f'{a:04X}  ' + ' '.join(f'{x:02X}' for x in v) + '  |..|'      # noqa: E731
    (folder / 'ds_2864_01.hex').write_text('\n'.join([
        '; a comment', '*', row(0, [1, 2, 3, 4]), '*', row(12, [9, 8, 7, 6]), row(16, [5, 5, 5, 5]), '*', '*', row(32, [0, 1, 2, 3]), '*']) + '\n')
    monkeypatch.setattr(check.T216.T189, 'ROOT', tmp_path)
    got = check.T216.T189.ds_bytes()
    assert [got[i] for i in range(12)] == [1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4]
    assert [got[i] for i in range(12, 20)] == [9, 8, 7, 6, 5, 5, 5, 5]
    assert [got[i] for i in range(20, 32)] == [5, 5, 5, 5] * 3
    assert [got[i] for i in range(32, 36)] == [0, 1, 2, 3]
    assert sorted(got) == list(range(36))


# ---------------------------------------------------------------- the list

def test_the_page_and_row_of_the_default():
    for code, start, row in ((0, 1, 1), (1, 1, 1), (2, 1, 2), (9, 1, 9), (16, 1, 16), (17, 17, 1), (25, 17, 9), (26, 17, 10), (32, 17, 16), (33, 33, 1), (113, 113, 1), (128, 113, 16)):
        nat = check.Nations(code)
        assert (nat.start, nat.row) == (start, row), code
        assert nat.index() == max(code, 1)


def test_the_cursor_keys_move_one_name_and_turn_the_page():
    nat = check.Nations(9)
    assert not nat.press(DOWN) and (nat.start, nat.row) == (1, 10)
    assert not nat.press(RIGHT) and (nat.start, nat.row) == (1, 11)
    assert not nat.press(UP) and (nat.start, nat.row) == (1, 10)
    assert not nat.press(LEFT) and (nat.start, nat.row) == (1, 9)
    nat = check.Nations(16)
    assert not nat.press(DOWN) and (nat.start, nat.row) == (17, 1) and nat.index() == 17
    assert not nat.press(UP) and (nat.start, nat.row) == (1, 16) and nat.index() == 16
    nat = check.Nations(17)
    assert not nat.press(LEFT) and (nat.start, nat.row) == (1, 16)
    nat = check.Nations(32)
    assert not nat.press(RIGHT) and (nat.start, nat.row) == (33, 1)


def test_up_from_the_second_row_goes_to_the_first():
    nat = check.Nations(2)
    assert not nat.press(UP) and (nat.start, nat.row) == (1, 1)
    nat = check.Nations(18)
    assert not nat.press(LEFT) and (nat.start, nat.row) == (17, 1)
    assert not nat.press(LEFT) and (nat.start, nat.row) == (1, 16)


def test_the_first_and_the_last_name_do_not_wrap():
    nat = check.Nations(1)
    for key in (UP, LEFT):
        assert not nat.press(key) and (nat.start, nat.row) == (1, 1)
    nat = check.Nations(128)
    for key in (DOWN, RIGHT):
        assert not nat.press(key) and (nat.start, nat.row) == (113, 16)
    nat = check.Nations(113)
    assert not nat.press(UP) and (nat.start, nat.row) == (97, 16)
    nat = check.Nations(127)
    assert not nat.press(DOWN) and (nat.start, nat.row) == (113, 16)
    nat = check.Nations(112)
    assert not nat.press(DOWN) and (nat.start, nat.row) == (113, 1)


def test_the_page_keys_keep_the_row():
    nat = check.Nations(26)
    assert not nat.press(PGUP) and (nat.start, nat.row) == (1, 10)
    assert not nat.press(PGUP) and (nat.start, nat.row) == (1, 10)
    assert not nat.press(PGDN) and (nat.start, nat.row) == (17, 10)
    nat = check.Nations(100)
    assert not nat.press(PGDN) and (nat.start, nat.row) == (113, 4)
    assert not nat.press(PGDN) and (nat.start, nat.row) == (113, 4)
    nat = check.Nations(60)
    assert not nat.press(PGDN) and (nat.start, nat.row) == (65, 12)
    assert not nat.press(PGUP) and (nat.start, nat.row) == (49, 12)
    nat = check.Nations(20)
    assert not nat.press(PGUP) and (nat.start, nat.row) == (1, 4)


def test_home_end_and_the_other_keys():
    nat = check.Nations(60)
    assert not nat.press(HOME) and (nat.start, nat.row) == (1, 1)
    assert not nat.press(END) and (nat.start, nat.row) == (113, 16) and nat.index() == 128
    for code in (0, 1, 3, 4, 13, 14, 0x20, 0x41, 0xFF):
        nat = check.Nations(60)
        assert not nat.press(code) and (nat.start, nat.row) == (49, 12), code


def test_return_ends_the_list():
    nat = check.Nations(60)
    assert nat.press(RETURN) and (nat.start, nat.row) == (49, 12)
    for code in (UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, ESCAPE):
        assert not check.Nations(60).press(code)


def test_the_page_is_16_names():
    nat = check.Nations(9)
    assert nat.page() == [check.name(i) for i in range(1, 17)]
    assert nat.page()[8] == 'ENGLAND' and nat.page()[15] == 'ITALY'
    nat = check.Nations(26)
    assert nat.page()[0] == 'LUXEMBOURG' and nat.page()[9] == 'SPAIN'
    assert check.Nations(128).page()[-1] == 'YEMEN AR' and check.Nations(128).page()[0] == 'NEPAL'


def test_the_stored_nationality():
    assert check.nationality(9, 26) == 26 and check.nationality(9, 0) == 9 and check.nationality(0, 0) == 0 and check.nationality(16, 1) == 1


def test_the_arrows():
    assert check.arrows(1) == [(20, 58)]
    assert check.arrows(2) == [(20, 57), (20, 58)]
    assert check.arrows(131) == [(20, 57), (20, 58)]
    assert check.arrows(132) == [(20, 57)]
    assert check.arrows(128) == [(20, 57), (20, 58)]


# ---------------------------------------------------------------- the drawing

def test_the_drawing_of_the_first_page():
    rows = check.screen(check.Nations(9))
    assert len(rows) == 25 and all(len(r) == 80 for r in rows)
    assert rows[2][55:74] == '┌─────────────────┐'
    assert rows[3][55:74] == '│ ALBANIA         │'
    assert rows[11][55:74] == '│ ENGLAND         │'
    assert rows[18][55:74] == '│ ITALY           │'
    assert rows[19][55:74] == '├─────────────────┤'
    assert rows[20][55:74] == '├─↑↓-move─────────┤'
    assert rows[21][55:74] == '└─◄┘-select───────┘'
    assert rows[20][0:19] == '├──PLEASE SELECT──┤'
    assert rows[21][0:19] == '├──────YOUR───────┤'
    assert rows[22][0:19] == '└──NATIONALITY────┘'
    assert rows[24].rstrip() == '                                                                       Esc-exit'
    assert rows[0].strip() == '' and rows[1].strip() == ''


def test_a_long_name_fills_the_box_row():
    rows = check.screen(check.Nations(6))
    assert rows[8][55:74] == '│ CZECHOSLOVAKIA  │'
    rows = check.screen(check.Nations(20))
    assert rows[6][55:74] == '│ THE NETHERLANDS │'
    assert rows[5][55:74] == '│ N.IRELAND       │'


def test_a_later_page_is_drawn_from_its_start():
    rows = check.screen(check.Nations(26))
    assert rows[3][55:74] == '│ LUXEMBOURG      │'
    assert rows[12][55:74] == '│ SPAIN           │'
    assert rows[18][55:74] == '│ ' + check.name(32).ljust(16)[:15] + ' │'


def test_the_view_is_the_box_and_the_frame():
    rows = check.screen(check.Nations(9))
    view = check.view(rows)
    assert len(view) == 23 and all(len(r) == 19 for r in view)
    assert view[0] == '┌─────────────────┐' and view[1] == '│ ALBANIA         │'
    assert view[17] == '├─────────────────┤' and view[18] == '├─↑↓-move─────────┤' and view[19] == '└─◄┘-select───────┘'
    assert view[20:] == ['├──PLEASE SELECT──┤', '├──────YOUR───────┤', '└──NATIONALITY────┘']
    assert check.view([''] * 25) == [' ' * 19] * 23
    assert check.view(['x' * 80] * 25)[0] == 'x' * 19 and check.view(['x' * 80] * 25)[22] == 'x' * 19
    other = list(rows)
    other[10] = 'x' * 80
    assert check.view(other) != view
    other = list(rows)
    other[1] = 'x' * 80
    other[22] = other[22][:19] + 'x' * 61
    other[5] = 'x' * 55 + other[5][55:]
    assert check.view(other)[:2] == view[:2]
    other[23] = 'x' * 80
    other[24] = 'x' * 80
    other[0] = 'x' * 80
    other[2] = other[2][:74] + 'x' * 6
    other[3] = other[3][:55] + other[3][55:74] + 'x' * 6
    assert check.view(other) == view
    for r, c in ((2, 55), (21, 73), (20, 0), (22, 18)):
        other = list(rows)
        other[r] = other[r][:c] + 'y' + other[r][c + 1:]
        assert check.view(other) != view, (r, c)
    for r, c in ((2, 54), (2, 74), (1, 60), (22, 19), (19, 5)):
        other = list(rows)
        other[r] = other[r][:c] + 'y' + other[r][c + 1:]
        assert check.view(other) == view, (r, c)


def test_the_highlight():
    nat = check.Nations(9)
    assert check.highlighted(nat, [[4, 'Blackburn R----'], [11, '■■■■■■■■■■■■■■■■││ ENGLAND']])
    assert check.highlighted(nat, [[11, 'ENGLAND']])
    assert not check.highlighted(nat, [[11, 'ENGLAN']])
    assert not check.highlighted(nat, [[10, 'ENGLAND']])
    assert not check.highlighted(nat, [[12, 'ENGLAND']])
    assert not check.highlighted(nat, [])
    assert not check.highlighted(nat, [[11, 'ENGLAND'], [11, 'x ENGLAND']])
    assert check.highlighted(check.Nations(16), [[4, 'AC Milan-------'], [18, 'ITALY']])
    assert check.highlighted(check.Nations(26), [[12, 'SPAIN']])


def test_is_list():
    rows = check.screen(check.Nations(9))
    assert check.is_list(rows)
    assert not check.is_list(rows[:24])
    assert not check.is_list(rows + [''])
    for old, new in (('PLEASE SELECT', 'PLEASE SELEC '), ('NATIONALITY', 'NATIONALITX'), ('↑↓-move', '↑ -move')):
        assert not check.is_list([r.replace(old, new) for r in rows])
    assert not check.is_list([''] * 25)


# ---------------------------------------------------------------- the committed sessions

def sessions():
    return check.T236.sessions()


def find_session(task, number):
    for folder, steps in sessions():
        if folder.endswith(f'{task}/session-r{number:04d}'):
            return folder, steps


def with_step(sess, index, **fields):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1].update(fields)
    return [(folder, steps)]


def list_steps(sess):
    return [i for i, (p, st) in enumerate(sess[1]) if check.is_list(st['text'].split('\n'))]


def test_the_committed_lists_are_the_models_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == [] and counts == COUNTS


def test_the_two_human_session():
    sess = find_session('T44', 1)
    assert len(list_steps(sess)) == 2
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['lists'] == 2 and counts['chosen ENGLAND'] == 2


def test_the_italian_and_the_scottish_sessions():
    counts, bad = check.invariants([find_session('T44', 2)])
    assert bad == [] and counts['chosen ITALY'] == 1 and counts['lists'] == 1
    sess = find_session('T44', 3)
    steps = list_steps(sess)
    assert [sess[1][i][1]['keys'] for i in steps] == [['Return'], ['Down']]
    counts, bad = check.invariants([sess])
    assert bad == [] and counts == {'bars right': 2, 'chosen SPAIN': 1, 'list screens': 2, 'lists': 1, 'screens drawn': 2}


def test_a_changed_default_is_refused():
    sess = find_session('T44', 2)
    i = list_steps(sess)[0]
    folder, steps = sess
    other = find_session('T44', 1)
    swapped = [(folder, [(p, dict(st, text=other[1][list_steps(other)[0]][1]['text'], highlighted=other[1][list_steps(other)[0]][1]['highlighted'])) if k == i else (p, st) for k, (p, st) in enumerate(steps)])]
    counts, bad = check.invariants(swapped)
    assert bad and bad[0][2] is False             # the page is the same (ENGLAND and ITALY are on the first one): the bar is not


def test_a_changed_screen_is_refused():
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    text = sess[1][i][1]['text']
    for old, new in (('ENGLAND', 'ENGLANT'), ('ALBANIA', 'ALBANIX'), ('select', 'selecx')):
        counts, bad = check.invariants(with_step(sess, i, text=text.replace(old, new)))
        assert bad and bad[0][1] is False, old
    for old, new in (('PLEASE SELECT', 'PLEASE SELECX'), ('NATIONALITY', 'NATIONALITX'), ('↑↓', '↑ ')):      # no longer recognised as the list
        counts, bad = check.invariants(with_step(sess, i, text=text.replace(old, new)))
        assert counts.get('list screens', 0) == 0 and bad == [], old


def test_a_changed_bar_is_refused():
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    hl = sess[1][i][1]['highlighted']
    assert [11, '■■■■■■■■■■■■■■■■││ ENGLAND'] in hl
    for new in ([[4, 'Blackburn R----']], [[12, '■■■■■■■■■■■■■■■■││ FINLAND']], [[11, 'ENGLAN']], []):
        counts, bad = check.invariants(with_step(sess, i, highlighted=new))
        assert bad and bad[0][2] is False, new


def test_a_wrong_key_after_the_list_is_refused():
    sess = find_session('T44', 3)
    steps = list_steps(sess)
    counts, bad = check.invariants(with_step(sess, steps[1], keys=[]))
    assert bad and bad[0][2] is False
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Down', 'Down']))
    assert bad
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Up']))
    assert bad
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Next']))
    assert bad
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Escape']))
    assert bad
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Right']))
    assert bad == []


def test_a_list_must_end_on_return():
    sess = find_session('T44', 2)
    folder, steps = sess
    last = list_steps(sess)[-1]
    follower = last + 1
    counts, bad = check.invariants(with_step(sess, follower, keys=['Escape']))
    assert any(b[1] == 'not ended by Return' for b in bad)
    counts, bad = check.invariants(with_step(sess, follower, keys=['Down']))
    assert any(b[1] == 'not ended by Return' for b in bad)
    counts, bad = check.invariants(with_step(sess, follower, keys=['Down', 'Return']))
    assert bad == [] and counts == {'bars right': 1, 'chosen LUXEMBOURG': 1, 'list screens': 1, 'lists': 1, 'screens drawn': 1}


def test_a_session_without_a_season_list_is_skipped():
    folder, steps = find_session('T44', 1)
    assert check.invariants([(folder, steps[:3])]) == ({}, [])


def test_walk_ends_with_the_name_and_the_code():
    folder, steps = find_session('T44', 3)
    found = check.walk(steps, 25)
    assert len(found) == 1 and found[0]['ended'] and found[0]['chosen'] == 'SPAIN' and found[0]['code'] == 26
    found = check.walk(steps, 9)
    assert found[0]['screens'][0][1] is False


# ---------------------------------------------------------------- the record and the command

@pytest.mark.skipif(not REC.exists(), reason='the record is not committed')
def test_the_record_holds_the_counts():
    assert json.loads(REC.read_text()) == {'task': 'T240', 'counts': COUNTS}


def run_main(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, 'argv', ['check.py', *args])
    try:
        check.main()
    except SystemExit as e:
        return e.code, capsys.readouterr().out
    return None, capsys.readouterr().out


def test_the_check_command_prints_the_counts(monkeypatch, capsys):
    code, out = run_main(monkeypatch, capsys, '--check')
    assert code is None
    assert 'T240 listing ok: 482 cited instructions, the 5 tables' in out
    assert "'screens drawn': 8" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert 'exists' in str(code)


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T240 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    changed = with_step(sess, i, text=sess[1][i][1]['text'].replace('ENGLAND', 'ENGLANT'))
    monkeypatch.setattr(check.T236, 'sessions', lambda: changed)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T240 FAILED: the committed screens contradict the rules' in str(code)


def test_the_check_command_refuses_a_record_that_differs(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen.json'
    rec.write_text(json.dumps({'task': 'T240', 'counts': {'lists': 1}}))
    monkeypatch.setattr(check, 'RECORD', rec)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'differs from the record' in str(code)


def test_the_record_is_written_when_absent(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen-r0001.json'
    monkeypatch.setattr(check, 'RECORD', rec)
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    code, out = run_main(monkeypatch, capsys, '--record')
    assert code is None and 'wrote screen-r0001.json' in out
    assert json.loads(rec.read_text()) == {'counts': COUNTS, 'task': 'T240'}
