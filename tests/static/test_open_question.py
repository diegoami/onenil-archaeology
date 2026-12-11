"""T239 (F236): the opening question of the game: the cited listing, the data lines, the tables, the message row (padding, centring, filling, attributes), the keys of the wait and the answer, the branch, the committed screens and sessions."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t239_check", ROOT / "runs/T239/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T239/screen-r0001.json'
COUNTS = {'answered no': 7, 'answered yes': 2, 'name prompts after no': 7, 'questions': 9, 'questions drawn': 9, 'saved games after yes: list': 1, 'saved games after yes: menu': 1}
ROW = '■■■■■■■■■■■■■■■■■■■ Do you want to load a saved game? (Y/N) ■■■■■■■■■■■■■■■■■■■■'


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_data_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 700 and len(check.DATA_LINES) == 5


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
    texts = {a: t for f, a, t in check.DATA_LINES}
    assert texts['0C99'] == f"pstr '{check.QUESTION}'"
    assert texts['054D'] == f"pstr '{check.LETTERS}'" and texts['06DD'] == f"pstr '{check.SUFFIX}'"
    assert texts['0548'] == 'db 01 20 02 2E 2E ; . ...'
    assert (check.BLANK, check.DOTS) == (' ', '..')


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0x6AE8, 297), (0xA2A6, 2), (0xA2CA, 32)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.ROW, check.LINE) == (25, 80, 24, 80)
    assert (check.FILL, check.YES, check.ESCAPE) == ('■', 0x59, 1)
    assert (check.ROW_ATTR, check.BLINK_ATTR, check.LETTER_ATTR) == (3, 0x82, 0x87)
    assert (check.QUESTION, check.SUFFIX, check.LETTERS) == ('Do you want to load a saved game', '? (Y/N)', '? (Y/N)')
    assert check.NAME_PROMPT == 'Please enter name of new game'
    assert len(check.KEYS) == 32 and sum(bin(b).count('1') for b in check.KEYS) == 5


# ---------------------------------------------------------------- the message row

def test_clip():
    assert check.clip('x' * 80) == 'x' * 80
    assert check.clip('x' * 81) == 'x' * 80 and check.clip('x' * 200) == 'x' * 80
    assert check.clip('') == '' and check.clip('abc') == 'abc'


def test_padded():
    assert check.padded('abc') == ' abc '
    assert check.padded(' abc') == ' abc '
    assert check.padded('  abc') == '  abc '
    assert check.padded('') == '  '
    assert check.padded('x' * 78) == ' ' + 'x' * 78 + ' '
    assert check.padded('x' * 79) == ' ' + 'x' * 79 and len(check.padded('x' * 79)) == 80
    assert check.padded('x' * 80) == ' ' + 'x' * 79 and check.padded(' ' + 'x' * 79) == ' ' + 'x' * 79
    assert check.padded(' ' + 'x' * 78) == ' ' + 'x' * 78 + ' '


def test_the_row_is_80_cells_whatever_the_message():
    for n in range(0, 90):
        row = check.row_text('a' * n)
        assert len(row) == 80, n
        assert set(row) <= {'a', ' ', '■'}


def test_the_message_is_centred():
    assert check.row_text('abc') == '■' * 37 + ' abc ' + '■' * 38
    assert check.row_text('ab') == '■' * 38 + ' ab ' + '■' * 38
    assert check.row_text('abcd') == '■' * 37 + ' abcd ' + '■' * 37
    assert check.row_text(' abc') == '■' * 37 + ' abc ' + '■' * 38
    assert check.row_text('a' * 78) == ' ' + 'a' * 78 + ' '
    assert check.row_text('a' * 79) == ' ' + 'a' * 79
    assert check.row_text('') == '■' * 39 + '  ' + '■' * 39
    assert check.row_text('x') == '■' * 38 + ' x ' + '■' * 39


def test_the_question_row():
    assert check.question_row() == ROW
    assert check.question_row('abc') == check.row_text('abc? (Y/N)')
    assert check.question_row('x' * 75) == check.row_text('x' * 75 + '? (Y/N)')
    assert len(check.question_row('x' * 90)) == 80
    assert check.question_row('x' * 90) == ' ' + 'x' * 79


def test_the_screen_is_the_title_with_the_question():
    rows = check.screen()
    assert len(rows) == 25 and rows[24] == ROW
    assert rows[:24] == [r.rstrip() for r in check.template_rows()][:24]
    assert rows[11] == '                    Advanced management for football addicts'
    assert rows[4].startswith('                       ▐▀▀▌')
    assert check.screen('abc')[24] == check.question_row('abc').rstrip()
    assert check.screen('abc')[:24] == rows[:24]


def test_the_attributes():
    row = check.question_row()
    cells = check.attributes(row)
    assert len(cells) == 80 and [c for c, a in cells] == list(range(80))
    assert [c for c, a in cells if a == check.LETTER_ATTR] == [55, 57]
    assert row[55] == 'Y' and row[57] == 'N'
    assert {a for c, a in cells if a != check.LETTER_ATTR} == {check.ROW_ATTR}
    blink = check.attributes(check.row_text('Finding data files...'))
    assert {a for c, a in blink} == {check.BLINK_ATTR}
    assert check.attributes('abc..d') == [(c, 0x82) for c in range(6)]
    assert check.attributes('abc') == [(c, 3) for c in range(3)]
    mixed = check.attributes('.. ? (Y/N)')
    assert mixed[4] == (4, 0x82) and mixed[3] == (3, 0x82) and mixed[0] == (0, 0x82) and mixed[6] == (6, 0x87) and mixed[8] == (8, 0x87) and mixed[7] == (7, 0x82)
    first = check.attributes('? (Y/N) ? (Y/N)')
    assert [c for c, a in first if a == 0x87] == [3, 5]
    assert check.attributes('x? (Y/N)')[0] == (0, 3) and check.attributes('x? (Y/N)')[4] == (4, 0x87)


# ---------------------------------------------------------------- the keys

def test_the_keys_that_end_the_wait():
    assert [k for k in range(256) if check.accepted(k)] == [1, 78, 89, 110, 121]
    assert not check.accepted(0) and not check.accepted(2) and not check.accepted(255) and not check.accepted(0x20)


def test_the_answer():
    assert check.answer(ord('Y')) == 1 and check.answer(ord('y')) == 1
    assert check.answer(ord('N')) == 0 and check.answer(ord('n')) == 0
    assert check.answer(1) == 0
    assert [k for k in range(256) if check.answer(k) is None] == [k for k in range(256) if k not in (1, 78, 89, 110, 121)]
    assert [k for k in range(256) if check.answer(k) == 1] == [89, 121]
    assert [k for k in range(256) if check.answer(k) == 0] == [1, 78, 110]


def test_upper():
    assert check.upper(ord('a')) == ord('A') and check.upper(ord('z')) == ord('Z') and check.upper(ord('m')) == ord('M')
    assert check.upper(0x60) == 0x60 and check.upper(0x7B) == 0x7B and check.upper(ord('A')) == ord('A') and check.upper(0) == 0 and check.upper(255) == 255


def test_the_branch():
    assert check.branch(1) == 'load' and check.branch(0) == 'new'
    assert check.branch(True) == 'load' and check.branch(False) == 'new'


def test_decide_takes_the_first_key_that_ends_the_wait():
    assert check.decide(['n']) == 0 and check.decide(['y']) == 1 and check.decide(['Escape']) == 0
    assert check.decide(['Return', 'y']) == 1 and check.decide(['Down', 'n', 'y']) == 0 and check.decide(['y', 'n']) == 1
    assert check.decide(['Return']) is None and check.decide([]) is None and check.decide(['Down', 'Up']) is None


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


def with_text(sess, index, fn):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1]['text'] = fn(steps[index][1]['text'])
    return [(folder, steps)]


def test_the_committed_questions_are_the_models_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == [] and counts == COUNTS


def test_the_yes_sessions():
    sess = find_session('T43', 3)
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['answered yes'] == 1 and counts['saved games after yes: list'] == 1
    sess = find_session('T43', 2)
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['answered yes'] == 1 and counts['saved games after yes: menu'] == 1 and counts['answered no'] == 1


def test_a_changed_question_screen_is_refused():
    sess = find_session('T44', 1)
    for old, new in (('Do you want', 'Do you wanT'), ('(Y/N)', '(Y/n)'), ('■■■■■■■■■■■■■■■■■■■ Do', '■■■■■■■■■■■■■■■■■■  Do'), ('football addicts', 'football addict '), ('NEW', 'NEX')):
        counts, bad = check.invariants(with_text(sess, 0, lambda t, old=old, new=new: t.replace(old, new)))
        if old == 'Do you want':
            assert counts.get('questions', 0) == 0 and bad == []           # no longer recognised as the question
        else:
            assert bad and bad[0][1] == 'drawn', old


def test_a_screen_without_the_question_is_not_counted():
    sess = find_session('T44', 1)
    counts, bad = check.invariants(with_text(sess, 0, lambda t: t.replace('Do you want to load a saved game', 'Do you want to save a loaded game')))
    assert counts.get('questions', 0) == 0
    counts, bad = check.invariants([(sess[0], sess[1][:0])])
    assert counts == {} and bad == []


def test_a_wrong_answer_is_refused():
    sess = find_session('T44', 1)
    assert check.invariants([sess])[1] == []
    assert sess[1][1][1]['keys'] == ['n']
    counts, bad = check.invariants(with_step(sess, 1, keys=['y']))
    assert bad and bad[0][1] == 'yes'
    counts, bad = check.invariants(with_step(sess, 1, keys=['Escape']))
    assert bad == []
    counts, bad = check.invariants(with_step(sess, 1, keys=['N']))
    assert bad == []
    counts, bad = check.invariants(with_step(sess, 1, keys=['Y']))
    assert bad and bad[0][1] == 'yes'
    counts, bad = check.invariants(with_step(sess, 1, keys=['Return', 'n']))
    assert bad == []
    counts, bad = check.invariants(with_step(sess, 1, keys=['Return']))
    assert bad and bad[0][1] == 'no answer'
    counts, bad = check.invariants(with_step(sess, 1, keys=[]))
    assert bad and bad[0][1] == 'no answer'


def test_a_wrong_screen_after_the_answer_is_refused():
    sess = find_session('T44', 1)
    counts, bad = check.invariants(with_text(sess, 1, lambda t: t.replace('Please enter name of new game', 'Please enter name of old game')))
    assert bad and bad[0][1] == 'no'
    sess = find_session('T43', 3)
    folder, steps = sess
    yes_at = [i for i, (p, st) in enumerate(steps) if st['keys'] == ['y']][0]
    counts, bad = check.invariants(with_text(sess, yes_at, lambda t: 'nothing'))
    assert bad and bad[0][1] == 'yes'
    counts, bad = check.invariants(with_text(sess, yes_at, lambda t: t.replace('saved game', 'saved gam')))
    assert bad
    counts, bad = check.invariants(with_text(sess, yes_at, lambda t: t.replace('use ↓↑ to move', 'use ↓ to move')))
    assert bad


def test_a_question_at_the_end_of_a_session_is_not_answered():
    folder, steps = find_session('T44', 1)
    counts, bad = check.invariants([(folder, steps[:1])])
    assert bad == [] and counts == {'questions': 1, 'questions drawn': 1, 'questions unanswered': 1}


def test_a_question_followed_by_its_answer_is_answered():
    folder, steps = find_session('T44', 1)
    counts, bad = check.invariants([(folder, steps[:2])])
    assert bad == [] and counts == {'questions': 1, 'questions drawn': 1, 'answered no': 1, 'name prompts after no': 1}


def test_reached():
    assert check.reached('\n'.join([''] * 24 + ['Please enter name of new game   :  x'])) == 'name'
    assert check.reached('\n'.join(['Please enter name of new game'] + [''] * 24)) is None
    assert check.reached('\n'.join([''] * 24)) is None
    assert check.reached('\n'.join([''] * 25 + ['Please enter name of new game'])) is None
    assert check.reached('use ↓↑ to move\nsaved game') == 'list'
    assert check.reached('use ↓↑ to move') is None and check.reached('saved game') is None
    assert check.reached('║ NEXT PLAYER') == 'menu' and check.reached('║ PLAY NEXT GAME') == 'menu'
    assert check.reached('NEXT PLAYER') is None and check.reached('') is None


def test_is_question():
    rows = check.screen()
    assert check.is_question(rows)
    assert not check.is_question(rows[:24])
    assert not check.is_question(rows + [''])
    assert not check.is_question([''] * 25)
    other = list(rows)
    other[24], other[23] = '', rows[24]
    assert not check.is_question(other)


# ---------------------------------------------------------------- the record and the command

@pytest.mark.skipif(not REC.exists(), reason='the record is not committed')
def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    assert rec == {'task': 'T239', 'counts': COUNTS}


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
    assert 'T239 listing ok: 700 cited instructions, 5 data lines, the 3 tables' in out
    assert "'questions drawn': 9" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert 'exists' in str(code)


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T239 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    sess = find_session('T44', 1)
    changed = with_text(sess, 0, lambda t: t.replace('(Y/N)', '(Y/n)'))
    monkeypatch.setattr(check.T236, 'sessions', lambda: changed)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T239 FAILED: the committed screens contradict the rules' in str(code)


def test_the_check_command_refuses_a_record_that_differs(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen.json'
    rec.write_text(json.dumps({'task': 'T239', 'counts': {'questions': 1}}))
    monkeypatch.setattr(check, 'RECORD', rec)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'differs from the record' in str(code)
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert 'differs from the record' in str(code)


def test_the_record_is_written_when_absent(monkeypatch, capsys, tmp_path):
    rec = tmp_path / 'screen-r0001.json'
    monkeypatch.setattr(check, 'RECORD', rec)
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    code, out = run_main(monkeypatch, capsys, '--record')
    assert code is None and 'wrote screen-r0001.json' in out
    assert json.loads(rec.read_text()) == {'counts': COUNTS, 'task': 'T239'}
