"""T242 (F239): the save (F7) and quit (F10) commands of the main menu and the saved-game transfer: the cited listing, the data lines, the tables, the constants, the commands, the questions, the retry, the blocks, the two passes of a load, and the committed sessions."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t242_check", ROOT / "runs/T242/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T242/screen-r0001.json'
COUNTS = {'F10 questions': 2, 'F7 elsewhere': 3, 'F7 elsewhere unchanged': 3, 'F7 on the menu': 27, 'files saved by F7': 5,
          'n gives the menu back': 2, 'questions drawn': 2, 'reloads equal to the F7 game': 4, 'reloads of another file': 1,
          'screens unchanged by F7': 27}
CITED = {(f, a): t for f, a, t in check.CITED}
SESSIONS = dict(check.all_sessions())
T43 = 'runs/T43/session-r0003'


def cited(name, addr):
    return CITED[(name, addr)]


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_and_data_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 1105 and len(check.DATA_LINES) == 7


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
    assert texts['0917'] == f"pstr '{check.DOTS}'"
    assert texts['0E04'] == f"pstr '{check.QUIT_TEXT}'" and texts['0E22'] == f"pstr '{check.SAVE_TEXT}'"
    assert texts['118A'] == f"pstr '{check.RETRY_TEXT}'"
    assert texts['054D'] == "pstr '? (Y/N)'" and texts['06DD'] == "pstr '? (Y/N)'"


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xEAE, 23), (0xA2A6, 2), (0xA2CA, 32), (0xA33F, 172)]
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
    assert (check.SAVE_KEY, check.QUIT_KEY) == (0xCF, 0xD2)
    assert check.SCANS == {'F7': 0x41, 'F10': 0x44}
    assert (check.AUTO_SAVE, check.NO_ERROR, check.ABORT, check.FIRST_PASS) == (0xF4, 0, 0xFF, 1)
    assert (check.NAMES_AT, check.NAME_STEP, check.EXTENSION, check.DOTS) == (0xEAE, 11, '.1-0', '.....')
    assert (check.QUIT_TEXT, check.SAVE_TEXT, check.RETRY_TEXT) == ('Are you sure you want to quit', 'Do you want to save this game', 'try again')
    assert check.TEXTS == ['Saving', 'Loading']
    assert check.GAME_ON.search('│ GAME NAME: MANUAL    │').group(1) == 'MANUAL'


def test_the_constants_are_the_listing():
    assert cited('seg_0006_03.asm', '1C8F') == f'cmp byte ptr [0xde88], {check.QUIT_KEY:#x}'
    assert cited('seg_0006_03.asm', '1C9E') == f'cmp byte ptr [0xde88], {check.SAVE_KEY:#x}'
    assert cited('seg_0006_03.asm', '1C96') == 'call far 1B55:0E40' and cited('seg_0006_03.asm', '1CA5') == 'call far 1B55:0DE2'
    assert cited('seg_1B55_02.asm', '0E57') == f'cmp byte ptr es:[di + {check.AUTO_SAVE:#x}], 0'
    assert cited('seg_232A_02.asm', '11AE') == f'cmp word ptr [0xdf02], {check.ABORT:#x}'
    assert cited('seg_1B55_02.asm', '0C52') == f'mov word ptr [0xdf02], {check.ABORT:#x}'
    assert cited('seg_1B55_01.asm', '096D') == f'cmp byte ptr [{check.NAMES_AT + 2 * check.NAME_STEP:#x}], 0'
    assert cited('seg_1B55_01.asm', '0935') == f'imul di, ax, {check.NAME_STEP:#x}' and cited('seg_1B55_01.asm', '0938') == f'add di, {check.NAMES_AT:#x}'
    assert check.DS[check.NAMES_AT + 2 * check.NAME_STEP] == check.FIRST_PASS


def test_the_keys_and_their_codes():
    assert check.key_code('F7') == 0xCF and check.key_code('F10') == 0xD2
    assert check.key_code('F7', True) == 0xE3 and check.key_code('F10', True) == 0xE6
    assert check.code_of('F7') == 0xCF and check.code_of('F10') == 0xD2
    assert check.code_of('n') == 0x6E and check.code_of('Return') == 2 and check.code_of('Escape') == 1


# ---------------------------------------------------------------- the commands

def test_the_menu_loop_gives_two_keys_to_the_commands():
    assert check.command(0xD2) == 'quit' and check.command(0xCF) == 'save'
    assert sorted(c for c in range(256) if check.command(c)) == [0xCF, 0xD2]
    assert check.command(check.key_code('F7', True)) is None and check.command(check.key_code('F10', True)) is None


def test_the_quit_asks_first():
    assert check.quit_events(0, 0, 0) == [('ask', 'Are you sure you want to quit')]
    assert check.quit_events(0, 1, 1) == [('ask', 'Are you sure you want to quit')]


def test_the_quit_asks_to_save_unless_auto_save_is_on():
    quit_q, save_q = ('ask', 'Are you sure you want to quit'), ('ask', 'Do you want to save this game')
    assert check.quit_events(1, 0, 1) == [quit_q, save_q, 'save', 'halt']
    assert check.quit_events(1, 0, 0) == [quit_q, save_q, 'halt']
    assert check.quit_events(1, 1, 0) == [quit_q, 'save', 'halt']
    assert check.quit_events(1, 1, 1) == [quit_q, 'save', 'halt']
    assert check.quit_events(1, 0xF4, 0) == [quit_q, 'save', 'halt']


def test_the_retry_asks_unless_there_is_no_error_or_the_abort_word():
    assert check.retry(0, 0, 1) == ('give up', False) and check.retry(0, 1, 1) == ('give up', False)
    assert check.retry(0x25, 0, 1) == ('again', True) and check.retry(0x25, 1, 1) == ('again', True)
    assert check.retry(0x25, 0, 0) == ('give up', True)
    assert check.retry(0x25, 1, 0) == ('halt', True)
    assert check.retry(0xFF, 0, 1) == ('give up', False)
    assert check.retry(0xFF, 1, 1) == ('halt', False)
    assert check.retry(0xFF, 1, 0) == ('halt', False)
    assert check.retry(1, 0, 0) == ('give up', True) and check.retry(0xFE, 0, 1) == ('again', True)


def test_the_save_loop_repeats_while_the_user_says_try_again():
    assert check.save_loop([(1, 0, 0)]) == (1, 'saved')
    assert check.save_loop([(0, 0x25, 1), (1, 0, 0)]) == (2, 'saved')
    assert check.save_loop([(0, 0x25, 1), (0, 0x25, 1), (1, 0, 0)]) == (3, 'saved')
    assert check.save_loop([(0, 0x25, 0)]) == (1, 'give up')
    assert check.save_loop([(0, 0xFF, 1)]) == (1, 'give up')
    assert check.save_loop([(0, 0, 1)]) == (1, 'give up')
    assert check.save_loop([(0, 0x25, 1), (0, 0x25, 0), (1, 0, 0)]) == (2, 'give up')
    with pytest.raises(IndexError):
        check.save_loop([(0, 0x25, 1)])


# ---------------------------------------------------------------- the blocks

def test_the_blocks_are_those_of_the_save_layout():
    assert len(check.BLOCKS) == 28 and check.HEADER == 2
    assert check.BLOCKS == check.SAVE.BLOCKS and sum(s for _, s in check.BLOCKS) == check.SAVE.SIZE == 194426
    assert check.BLOCKS[0] == ('DS:DCD8', 1) and check.BLOCKS[1] == ('DS:DCDA', 2) and check.BLOCKS[2] == ('[DS:D7BA]', 0x7A88)
    assert check.BLOCKS[-1] == ('[DS:DCE2]', 0x4674) and check.BLOCKS[10] == ('DS:DCA6', 8)


def test_the_blocks_are_read_from_the_cited_instructions(monkeypatch):
    rows = [(f, a, t) for f, a, t in check.CITED if f == 'seg_1B55_01.asm' and '091D' <= a <= '0ADB']
    assert sum(1 for _, _, t in rows if t == 'call 0x8d9') == 28
    swapped = [(f, a, t.replace('0x7a88', '0x7a89')) for f, a, t in check.CITED]
    monkeypatch.setattr(check, 'CITED', swapped)
    blocks, header = check.listing_blocks()
    assert blocks[2] == ('[DS:D7BA]', 0x7A89) and header == 2
    monkeypatch.setattr(check, 'CITED', [(f, a, t.replace('0xdcda', '0xdcdb')) for f, a, t in check.CITED])
    assert check.listing_blocks()[0][1] == ('DS:DCDB', 2)
    monkeypatch.setattr(check, 'CITED', [(f, a, t.replace('0xd7be', '0xd7bf')) for f, a, t in check.CITED])
    assert check.listing_blocks()[0][3] == ('[DS:D7BF]', 0xE5BF)
    monkeypatch.setattr(check, 'CITED', check.CITED + [('seg_0006_03.asm', '1000', 'call 0x8d9')])
    assert len(check.listing_blocks()[0]) == 28
    monkeypatch.setattr(check, 'CITED', [(f, a, t.replace('cmp byte ptr [0xec4], 0', 'cmp byte ptr [0xec5], 0')) for f, a, t in check.CITED])
    with pytest.raises(StopIteration):
        check.listing_blocks()


def test_a_write_moves_the_28_blocks_and_closes_with_success():
    moved, result, flag = check.transfer(False, 1)
    assert moved == check.BLOCKS and result == 1 and flag == 1
    assert check.transfer(False, 0) == (check.BLOCKS, 1, 0)


def test_a_write_stops_at_the_first_block_that_fails():
    for k in range(28):
        moved, result, flag = check.transfer(False, 0, k)
        assert moved == check.BLOCKS[:k + 1] and result == 0 and flag == 0, k
    assert check.transfer(False, 0, 28) == (check.BLOCKS, 1, 0)


def test_a_read_never_fails_and_the_first_pass_keeps_two_blocks():
    moved, result, flag = check.transfer(True, 1)
    assert moved == check.BLOCKS[:2] and result == 1 and flag == 0
    moved, result, flag = check.transfer(True, 0)
    assert moved == check.BLOCKS and result == 1 and flag == 0
    assert check.transfer(True, 0, 5) == (check.BLOCKS, 1, 0)
    assert check.transfer(True, 1, 0) == (check.BLOCKS[:2], 1, 0)


def test_a_write_does_not_stop_at_the_header_and_keeps_the_flag():
    moved, result, flag = check.transfer(False, 1)
    assert len(moved) == 28 and flag == 1
    assert check.transfer(False, 1, 1) == (check.BLOCKS[:2], 0, 1)


def test_the_message_is_the_name_of_the_flag_and_five_points():
    assert check.message(0) == 'Saving.....' and check.message(1) == 'Loading.....'
    row, attrs = check.message_row(0)
    assert row == '■' * 33 + ' Saving..... ' + '■' * 34 and len(row) == 80 and attrs == {0x82}
    row, attrs = check.message_row(1)
    assert row == '■' * 33 + ' Loading..... ' + '■' * 33 and attrs == {0x82}
    assert check.message(False) == 'Saving.....' and check.message(True) == 'Loading.....'


# ---------------------------------------------------------------- the file step and the load

def test_the_file_step_of_a_save():
    events, value, flag, err = check.file_step(0, 0, 0, True, 1)
    assert events == ['create', check.BLOCKS] and value == 1 and flag == 1 and err is None
    events, value, flag, err = check.file_step(0, 0, 0, False, 1)
    assert events == ['create'] and value == 0 and flag == 1 and err is None
    events, value, flag, err = check.file_step(0, 0, 0, True, 0, 3)
    assert events == ['create', check.BLOCKS[:4]] and value == 0 and flag == 0


def test_the_file_step_of_a_load():
    events, value, flag, err = check.file_step(1, 1, 0, True, 1)
    assert events == ['list', 'open', check.BLOCKS[:2]] and value == 1 and flag == 0 and err is None
    events, value, flag, err = check.file_step(1, 0, 0, True, 0)
    assert events == ['open', check.BLOCKS] and value == 1 and flag == 0
    events, value, flag, err = check.file_step(1, 0, 0, False, 0)
    assert events == ['open'] and value == 0 and err is None


def test_the_kept_key_one_stops_the_file_step_before_the_open():
    events, value, flag, err = check.file_step(1, 1, 1, True, 1)
    assert events == ['list'] and value == 0 and flag == 1 and err == 0xFF
    events, value, flag, err = check.file_step(0, 0, 1, True, 1)
    assert events == [] and value == 0 and err == 0xFF
    assert check.file_step(0, 0, 0, True, 1)[0] == ['create', check.BLOCKS]
    assert check.file_step(0, 0, 2, True, 1)[0] == ['create', check.BLOCKS]


def test_a_load_is_two_passes_the_second_reads_everything():
    first, second, (v1, v2, flag) = check.load_passes()
    assert first == ['list', 'open', check.BLOCKS[:2]] and second == ['open', check.BLOCKS] and (v1, v2, flag) == (1, 1, 0)
    assert first[2][0] == ('DS:DCD8', 1) and first[2][1] == ('DS:DCDA', 2)


# ---------------------------------------------------------------- the screens

def test_the_menu_of_the_sessions():
    steps = SESSIONS[T43]
    menu = check.rows_of(steps[9][1])
    assert check.is_menu(menu) and check.game_of(menu) == 'MANUAL' and check.money_of(menu) == '438,400'
    assert menu[24] == ' INS-Change information  SPACEBAR-Squad' and len(menu) == 25
    assert not check.is_menu(menu[:24]) and not check.is_menu(menu + [''])
    assert not check.is_menu([r.replace('GAME NAME:', 'GAME NAME') for r in menu])
    assert not check.is_menu(check.rows_of(steps[13][1]))
    assert check.money_of(['', '']) is None and check.money_of(['MONEY', 'x']) is None
    assert check.money_of(['', 'MONEY', '├ 12 x']) == '12' and check.money_of(['MONEY', '├ 7,000 x', '']) == '7,000'


def test_the_quit_question_is_the_menu_with_the_question_in_the_last_row():
    steps = SESSIONS[T43]
    menu = check.rows_of(steps[9][1])
    drawn = check.quit_screen(menu)
    assert drawn == check.rows_of(steps[10][1])
    assert drawn[:24] == menu[:24]
    assert drawn[24] == '■' * 21 + ' Are you sure you want to quit? (Y/N) ' + '■' * 21
    assert check.quit_screen(menu)[24] != check.quit_screen([r for r in menu])[23]


# ---------------------------------------------------------------- the committed sessions

def test_the_committed_sessions_agree_with_the_rules():
    counts, bad = check.invariants(check.all_sessions())
    assert bad == [] and counts == COUNTS


def test_the_record_is_the_counts():
    assert json.loads(REC.read_text()) == {'task': 'T242', 'counts': COUNTS}


def one(folder=T43, upto=None):
    steps = copy.deepcopy(SESSIONS[folder])
    return [(folder, steps[:upto] if upto else steps)]


def test_the_session_of_the_new_file():
    counts, bad = check.invariants(one())
    assert bad == [] and counts == {'F10 questions': 1, 'F7 on the menu': 1, 'files saved by F7': 1, 'n gives the menu back': 1,
                                    'questions drawn': 1, 'reloads equal to the F7 game': 1, 'screens unchanged by F7': 1}


def test_a_changed_question_row_is_refused():
    sessions = one()
    st = sessions[0][1][10][1]
    st['text'] = st['text'].replace('quit?', 'quit.')
    assert len(check.invariants(sessions)[1]) >= 1
    sessions = one()
    st = sessions[0][1][10][1]
    st['text'] = st['text'].replace('4-4-2', '4-4-3')
    assert len(check.invariants(sessions)[1]) >= 1


def test_a_menu_that_changes_after_f7_is_refused():
    sessions = one()
    sessions[0][1][9][1]['text'] = sessions[0][1][9][1]['text'].replace('4-4-2', '4-4-3')
    assert ('runs/T43/session-r0003/step-0009.json', 'F7 changed the screen') in check.invariants(sessions)[1]


def test_a_menu_that_does_not_come_back_after_n_is_refused():
    sessions = one()
    sessions[0][1][11][1]['text'] = sessions[0][1][11][1]['text'].replace('4-4-2', '4-4-3')
    counts, bad = check.invariants(sessions)
    assert any(b[1] == 'answer' for b in bad) and 'n gives the menu back' not in counts


def test_a_yes_to_the_quit_is_not_a_screen_the_rules_know():
    sessions = one()
    sessions[0][1][11][1]['keys'] = ['y']
    assert ('runs/T43/session-r0003/step-0010.json', 'answer', ['y']) in check.invariants(sessions)[1]
    sessions[0][1][11][1]['keys'] = ['x']
    assert ('runs/T43/session-r0003/step-0010.json', 'answer', ['x']) in check.invariants(sessions)[1]


def test_a_question_that_is_the_last_step_has_no_answer_yet():
    counts, bad = check.invariants(one(upto=11))
    assert bad == [] and counts['F10 questions'] == 1 and 'n gives the menu back' not in counts
    counts, bad = check.invariants(one(upto=12))
    assert bad == [] and counts['n gives the menu back'] == 1


def test_f10_off_the_menu_is_refused():
    sessions = one()
    sessions[0][1][9][1]['text'] = sessions[0][1][8][1]['text'].replace('GAME NAME:', 'GAME NAMEX')
    sessions[0][1][8][1]['text'] = sessions[0][1][8][1]['text'].replace('GAME NAME:', 'GAME NAMEX')
    sessions[0][1][10][1]['text'] = sessions[0][1][10][1]['text'].replace('GAME NAME:', 'GAME NAMEX')
    assert any(b[1] == 'F10 off the menu' for b in check.invariants(sessions)[1])


def test_a_file_that_is_not_among_the_saved_files_is_refused():
    sessions = one()
    restart = sessions[0][1][12][1]['restart']
    del restart['saved_files']['MANUAL.1-0']
    counts, bad = check.invariants(sessions)
    assert ('runs/T43/session-r0003/step-0012.json', 'F7 file missing', 'MANUAL') in bad
    assert 'files saved by F7' not in counts and 'F7 file missing' not in counts


def test_a_reload_with_other_money_is_refused():
    sessions = one()
    st = sessions[0][1][16][1]
    st['text'] = st['text'].replace('438,400', '438,500')
    counts, bad = check.invariants(sessions)
    assert any(b[1] == 'money' and b[2:] == ('438,400', '438,500') for b in bad)
    assert 'reloads equal to the F7 game' not in counts


def test_a_reload_of_another_game_is_counted_apart():
    sessions = one()
    st = sessions[0][1][16][1]
    st['text'] = st['text'].replace('GAME NAME: MANUAL', 'GAME NAME: OTHER ').replace('438,400', '1,000')
    counts, bad = check.invariants(sessions)
    assert bad == [] and counts['reloads of another file'] == 1 and 'reloads equal to the F7 game' not in counts


def test_f7_elsewhere_is_counted_apart():
    sessions = one('runs/T50/session-r0001')
    counts, bad = check.invariants(sessions)
    assert bad == [] and counts['F7 elsewhere'] == 1 and counts['F7 elsewhere unchanged'] == 1 and counts['F7 on the menu'] == 2
    sessions = one('runs/T50/session-r0001')
    first = [i for i, (_, st) in enumerate(sessions[0][1]) if st['keys'] == ['F7']][0]
    sessions[0][1][first][1]['text'] += 'x'
    assert len(check.invariants(sessions)[1]) == 1


def test_the_second_f7_after_a_restart_waits_for_its_own_menu():
    counts, bad = check.invariants(one('runs/T54/session-r0001'))
    assert bad == [] and counts['files saved by F7'] == 1 and counts['reloads equal to the F7 game'] == 1


def test_the_counts_of_a_reload_wait_for_a_restart():
    sessions = one()
    steps = sessions[0][1]
    for _, st in steps:
        st.pop('restart', None)
    counts, bad = check.invariants(sessions)
    assert 'files saved by F7' not in counts and 'reloads equal to the F7 game' not in counts and bad == []
