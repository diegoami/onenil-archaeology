"""T241 (F238): the saved-game list of the opening question: the cited listing, the data lines, the tables, the constants, the search and the names, the selection and its keys, the drawing, the committed screens and sessions."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t241_check", ROOT / "runs/T241/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T241/screen-r0001.json'
COUNTS = {'bars right': 3, 'games of the choice': 1, 'list screens': 3, 'lists': 1, 'loaded without a list': 1, 'screens drawn': 3}
LEFT, UP, DOWN, RIGHT, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 7, 5, 6, 8, 9, 0xA, 0xB, 0xC, 2, 1


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_data_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 1008 and len(check.DATA_LINES) == 5


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_a_changed_data_line_is_refused(monkeypatch):
    f, a, t = check.DATA_LINES[1]
    monkeypatch.setattr(check, 'CITED', [])
    monkeypatch.setattr(check, 'DATA_LINES', [(f, a, t + 'x')])
    assert check.listing_errors() == [f'{f} {a}: {t}x']
    monkeypatch.setattr(check, 'DATA_LINES', [(f, '0001', t)])
    assert len(check.listing_errors()) == 1


def test_the_data_lines_are_the_strings_the_model_uses():
    texts = {a: t for f, a, t in check.DATA_LINES}
    assert texts['0307'] == f"pstr '{check.EXTENSION}'" and texts['0383'] == f"pstr '{check.MASK}'"
    assert texts['0256'] == 'db 01 2E ; ..' and check.DOT == '.'
    assert texts['0368'] == "pstr 'Looking for saved games...'" and texts['0389'] == "pstr 'Cannot find any saved games'"


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xEA6, 4), (0x4366, 19), (0x6AE8, 297), (0x8238, 235)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.ROWS, check.MAX_FILES) == (25, 80, 9, 40)
    assert (check.NAME_COL, check.NAME_MAX, check.FIRST_ROW, check.BAR_COL, check.BAR_WIDTH, check.BAR_AT) == (27, 12, 14, 26, 18, 13)
    assert (check.NAME_ATTR, check.BAR_ATTR, check.FIRST_SEL, check.FIRST_TOP) == (0x1F, 0x70, 1, 1)
    assert [check.DS[0xEA6 + i] for i in range(4)] == [1, 0, 1, 0]
    assert (check.MASK, check.EXTENSION) == ('*.1-0', '.1-0')
    assert (check.LEFT, check.UP, check.DOWN, check.RIGHT, check.HOME, check.END, check.PGUP, check.PGDN, check.RETURN, check.ESCAPE) == (7, 5, 6, 8, 9, 10, 11, 12, 2, 1)
    assert check.GAME_ON.search('│ GAME NAME: MANUAL    │').group(1) == 'MANUAL'
    assert check.QUESTION == 'Do you want to load a saved game'


# ---------------------------------------------------------------- the search and the names

def test_a_name_is_the_file_name_up_to_the_first_point():
    assert check.saved_name('MANUAL.1-0') == 'MANUAL' and check.saved_name('SAVE1.1-0') == 'SAVE1'
    assert check.saved_name('A.B.C') == 'A' and check.saved_name('.1-0') == ''
    assert check.saved_name('NOPOINT') == ''
    assert check.saved_name('X.') == 'X'


def test_a_name_keeps_12_characters():
    assert check.saved_name('ABCDEFGHIJKL.1-0') == 'ABCDEFGHIJKL'
    assert check.saved_name('ABCDEFGHIJKLM.1-0') == 'ABCDEFGHIJKL'
    assert check.saved_name('ABCDEFGHIJK.1-0') == 'ABCDEFGHIJK'


def test_the_search_finds_at_most_40_files_in_order():
    files = [f'F{i:02d}.1-0' for i in range(60)]
    got = check.find_saved(files)
    assert len(got) == 40 and got[0] == 'F00' and got[39] == 'F39' and got == [f'F{i:02d}' for i in range(40)]
    assert check.find_saved(files[:39]) == [f'F{i:02d}' for i in range(39)]
    assert check.find_saved(files[:41]) == [f'F{i:02d}' for i in range(40)]
    assert check.find_saved([]) == [] and check.find_saved(['B.1-0', 'A.1-0']) == ['B', 'A']


def test_the_file_of_a_choice():
    assert check.file_of('MANUAL') == 'MANUAL.1-0' and check.file_of('') == '.1-0'


# ---------------------------------------------------------------- the selection

def test_the_list_opens_on_the_first_name():
    lst = check.SavedList(['MANUAL', 'SAVE1'])
    assert (lst.sel, lst.top, lst.n) == (1, 1, 2)
    assert lst.chosen() == 'MANUAL' and lst.window() == ['MANUAL', 'SAVE1']


def test_the_keys_move_the_selection():
    lst = check.SavedList(['MANUAL', 'SAVE1'])
    assert not lst.press(DOWN) and (lst.sel, lst.top) == (2, 1) and lst.chosen() == 'SAVE1'
    assert not lst.press(DOWN) and (lst.sel, lst.top) == (2, 1)
    assert not lst.press(UP) and (lst.sel, lst.top) == (1, 1) and lst.chosen() == 'MANUAL'
    assert not lst.press(UP) and (lst.sel, lst.top) == (1, 1)
    assert not lst.press(END) and (lst.sel, lst.top) == (2, 1)
    assert not lst.press(HOME) and (lst.sel, lst.top) == (1, 1)
    assert not lst.press(PGDN) and (lst.sel, lst.top) == (2, 1)
    assert not lst.press(PGUP) and (lst.sel, lst.top) == (1, 1)


def test_escape_and_the_other_keys_do_nothing():
    for code in (ESCAPE, LEFT, RIGHT, 0, 3, 0x20, 0x41, 0xFF):
        lst = check.SavedList(['MANUAL', 'SAVE1'], 2, 1)
        assert not lst.press(code) and (lst.sel, lst.top) == (2, 1), code


def test_return_ends_the_list():
    lst = check.SavedList(['MANUAL', 'SAVE1'], 2, 1)
    assert lst.press(RETURN) and lst.chosen() == 'SAVE1'
    assert (lst.sel, lst.top) == (2, 1)


def test_a_long_list_scrolls_by_the_nine_row_window():
    names = [f'G{i:02d}' for i in range(1, 13)]
    lst = check.SavedList(names)
    for _ in range(8):
        lst.press(DOWN)
    assert (lst.sel, lst.top) == (9, 1) and lst.chosen() == 'G09'
    lst.press(DOWN)
    assert (lst.sel, lst.top) == (9, 2) and lst.chosen() == 'G10' and lst.window()[0] == 'G02' and len(lst.window()) == 9
    lst.press(END)
    assert (lst.sel, lst.top) == (9, 4) and lst.chosen() == 'G12' and lst.window()[-1] == 'G12'
    assert len(check.SavedList(names[:3]).window()) == 3
    assert len(check.SavedList([f'G{i}' for i in range(50)]).names) == 40


# ---------------------------------------------------------------- the drawing

def test_the_screen_of_the_list():
    rows = check.screen(check.SavedList(['MANUAL', 'SAVE1']))
    assert len(rows) == 25
    assert rows[13] == '                         ┌──────────────────┐'
    assert rows[14] == '                         │ MANUAL           │'
    assert rows[15] == '                         │ SAVE1            │  use ↓↑ to move'
    assert rows[16] == '                         │                  │'
    assert rows[17] == '                         │                  │  hit ◄┘ to select'
    assert rows[18] == '                         │                  │  saved game'
    assert rows[23] == '                         └──────────────────┘'
    assert rows[24] == '' and rows[0] == ''
    assert rows[11] == '                    Advanced management for football addicts'
    assert rows[4].startswith('                       ▐▀▀▌')
    assert 'starting season' not in '\n'.join(rows)


def test_a_stored_screen_blank_overwrites():
    layer = check.layer(0x4366)
    assert any(written and ch == ' ' for row in layer for ch, written in row)
    assert any(not written for row in layer for ch, written in row)
    title = check.layer(0x6AE8)
    assert sum(1 for row in title for ch, written in row if written) > 100


def test_the_names_are_drawn_from_the_first_listed_one():
    names = [f'G{i:02d}' for i in range(1, 13)]
    lst = check.SavedList(names, 9, 4)
    rows = check.screen(lst)
    assert rows[14].endswith('│ G04              │') and rows[22].endswith('│ G12              │')
    assert check.screen(check.SavedList(['A', 'B'], 1, 2))[14].endswith('│ B                │')


def test_the_highlight():
    lst = check.SavedList(['MANUAL', 'SAVE1'])
    assert check.highlighted(lst) == [[14, 'MANUAL']]
    lst.press(DOWN)
    assert check.highlighted(lst) == [[15, 'SAVE1']]
    assert check.highlighted(check.SavedList(['A', 'B'], 3, 1)) == [[16, '']]
    assert check.highlighted(check.SavedList([f'G{i:02d}' for i in range(1, 13)], 9, 4)) == [[22, 'G12']]


def test_is_list():
    rows = check.screen(check.SavedList(['MANUAL', 'SAVE1']))
    assert check.is_list(rows)
    assert not check.is_list(rows[:24]) and not check.is_list(rows + [''])
    assert not check.is_list([r.replace('hit ◄┘ to select', 'hit ◄┘ to selec ') for r in rows])
    assert not check.is_list([r.replace('saved game', 'starting season') for r in rows])
    assert not check.is_list([''] * 25)


def test_apply_keys():
    lst = check.SavedList(['MANUAL', 'SAVE1'])
    assert not check.apply_keys(lst, ['Down']) and lst.sel == 2
    assert check.apply_keys(lst, ['Up', 'Return']) and lst.sel == 1
    assert not check.apply_keys(check.SavedList(['A', 'B']), [])
    lst = check.SavedList(['A', 'B'])
    assert check.apply_keys(lst, ['Return', 'Down']) and lst.sel == 1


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


def test_the_restored_files_are_the_saved_games():
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    assert check.restored(sess[1], i) == ['MANUAL.1-0', 'SAVE1.1-0']
    assert check.restored(sess[1], 0) is None and check.restored(sess[1], 11) is None
    assert check.restored(sess[1], i - 1) == ['MANUAL.1-0', 'SAVE1.1-0']


def test_the_committed_lists_are_the_models_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == [] and counts == COUNTS


def test_the_session_with_a_list():
    sess = find_session('T43', 3)
    steps = list_steps(sess)
    assert [sess[1][i][1]['keys'] for i in steps] == [['y'], ['Down'], ['Escape']]
    counts, bad = check.invariants([sess])
    assert bad == [] and counts == {k: v for k, v in COUNTS.items() if k != 'loaded without a list'}


def test_the_session_with_no_list():
    counts, bad = check.invariants([find_session('T43', 2)])
    assert bad == [] and counts == {'loaded without a list': 1}


def test_a_changed_screen_is_refused():
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    text = sess[1][i][1]['text']
    for old, new in (('MANUAL', 'MANUAX'), ('SAVE1', 'SAVE2'), ('use ↓↑ to move', 'use ↑↓ to move')):
        counts, bad = check.invariants(with_step(sess, i, text=text.replace(old, new)))
        assert bad and bad[0][1] is False, old
    counts, bad = check.invariants(with_step(sess, i, text=text.replace('saved game', 'saved gamx')))      # no longer the list: the screens after it are taken for a new one
    assert bad and counts['list screens'] == 2


def test_a_changed_bar_is_refused():
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    assert sess[1][i][1]['highlighted'] == [[14, 'MANUAL']]
    for new in ([[15, 'MANUAL']], [[14, 'SAVE1']], [[14, 'MANUA']], [], [[14, 'MANUAL'], [15, 'SAVE1']]):
        counts, bad = check.invariants(with_step(sess, i, highlighted=new))
        assert bad and bad[0][2] is False, new


def test_a_wrong_key_in_the_list_is_refused():
    sess = find_session('T43', 3)
    steps = list_steps(sess)
    counts, bad = check.invariants(with_step(sess, steps[1], keys=[]))
    assert bad and bad[0][2] is False
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Down', 'Down']))
    assert bad == [] or bad[0][2] is False
    counts, bad = check.invariants(with_step(sess, steps[1], keys=['Up']))
    assert bad
    counts, bad = check.invariants(with_step(sess, steps[2], keys=['Up']))
    assert bad and bad[0][2] is False
    counts, bad = check.invariants(with_step(sess, steps[2], keys=['Down']))
    assert bad == []                                          # the bar is already on the last name
    counts, bad = check.invariants(with_step(sess, steps[2], keys=['Escape']))
    assert bad == []


def test_the_game_loaded_is_the_file_chosen():
    sess = find_session('T43', 3)
    last = list_steps(sess)[-1] + 1
    assert sess[1][last][1]['keys'] == ['Up', 'Return']
    counts, bad = check.invariants(with_step(sess, last, keys=['Return']))
    assert bad and bad[0][1] == 'game' and bad[0][2:] == ('MANUAL', 'SAVE1')
    counts, bad = check.invariants(with_step(sess, last, keys=['Up', 'Return', 'Down']))
    assert bad == []
    counts, bad = check.invariants(with_step(sess, last, text=sess[1][last][1]['text'].replace('GAME NAME: MANUAL', 'GAME NAME: SAVE1')))
    assert bad and bad[0][1] == 'game'
    counts, bad = check.invariants(with_step(sess, last, text='no game here'))
    assert bad and bad[0][3] == 'MANUAL' and bad[0][2] is None


def test_a_list_must_end_on_return():
    sess = find_session('T43', 3)
    last = list_steps(sess)[-1] + 1
    counts, bad = check.invariants(with_step(sess, last, keys=['Up', 'Escape']))
    assert any(b[1] == 'not ended by Return' for b in bad)
    counts, bad = check.invariants(with_step(sess, last, keys=[]))
    assert any(b[1] == 'not ended by Return' for b in bad)


def test_a_list_without_a_restart_record_is_skipped():
    sess = find_session('T43', 3)
    folder, steps = sess
    steps = copy.deepcopy(steps)
    for p, st in steps:
        st['restart'] = None
    counts, bad = check.invariants([(folder, steps)])
    assert counts == {} and bad == []


def test_a_restart_with_other_files_changes_the_names():
    sess = find_session('T43', 3)
    folder, steps = sess
    steps = copy.deepcopy(steps)
    for p, st in steps:
        if st.get('restart'):
            st['restart']['restored_files'] = {'SAVE1.1-0': 'x'}
    counts, bad = check.invariants([(folder, steps)])
    assert bad and bad[0][1] is False


def test_the_loaded_game_without_a_list_is_counted():
    folder, steps = find_session('T43', 2)
    found, direct = check.walk(steps)
    assert found == [] and direct == 1
    found, direct = check.walk(find_session('T43', 3)[1])
    assert len(found) == 1 and direct == 0


# ---------------------------------------------------------------- the record and the command

@pytest.mark.skipif(not REC.exists(), reason='the record is not committed')
def test_the_record_holds_the_counts():
    assert json.loads(REC.read_text()) == {'task': 'T241', 'counts': COUNTS}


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
    assert 'T241 listing ok: 1008 cited instructions, 5 data lines, the 4 tables' in out
    assert "'screens drawn': 3" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert 'exists' in str(code)


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T241 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    sess = find_session('T43', 3)
    i = list_steps(sess)[0]
    changed = with_step(sess, i, text=sess[1][i][1]['text'].replace('MANUAL', 'MANUAX'))
    monkeypatch.setattr(check.T236, 'sessions', lambda: changed)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T241 FAILED: the committed screens contradict the rules' in str(code)


def test_the_check_command_refuses_a_record_that_differs(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen.json'
    rec.write_text(json.dumps({'task': 'T241', 'counts': {'lists': 2}}))
    monkeypatch.setattr(check, 'RECORD', rec)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'differs from the record' in str(code)


def test_the_record_is_written_when_absent(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen-r0001.json'
    monkeypatch.setattr(check, 'RECORD', rec)
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    code, out = run_main(monkeypatch, capsys, '--record')
    assert code is None and 'wrote screen-r0001.json' in out
    assert json.loads(rec.read_text()) == {'counts': COUNTS, 'task': 'T241'}
