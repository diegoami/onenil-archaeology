"""T236 (F233): the line editor of the new-game prompts: the cited listing, the tables, the constants, the key translation, the editor's keys, the field's drawing, the committed prompt screens and the league files."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t236_check", ROOT / "runs/T236/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T236/screen-r0001.json'
HAVE_LEAGUES = all((ROOT / '.cache/One-Nil96' / n).exists() for n in ('ENGL-94.DAT', 'ENGL-95.DAT', 'ITAL-94.DAT', 'SCOT-94.DAT'))
B = check.FILL


def ed(text='', maxlen=12, width=12, ins=1):
    return check.Editor(text, maxlen, width, ins)


def press(e, *names):
    """The keys by their names; True when the editor ended."""
    done = False
    for n in names:
        done = e.press(check.code_of(n))
    return done


def shown(e):
    cells, at = e.redraw()
    return check.field_text(cells), at


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 1203


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xEC6, 61), (0x226C, 64), (0x49B2, 53), (0x6AE8, 297), (0xA332, 1), (0xA33F, 172)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_editor():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.KEYTAB_AT, check.PLANE, check.INSERT_AT) == (25, 80, 0xA33F, 0x56, 0xA332)
    assert check.KEYPAD == (0x47, 0x53) and check.SCAN_CAPS == 0x3A and check.SCAN_SHIFT == (0x2A, 0x36)
    assert (check.FILL, check.BLANK, check.CURSOR_CELL, check.WHITE, check.FIELD_COLOUR) == (0xB1, 0x20, 2, 0xF, 6)
    assert (check.ESC, check.RETURN, check.LEFT, check.RIGHT, check.HOME, check.END, check.INSERT, check.DELETE, check.BACKSPACE) == (1, 2, 7, 8, 9, 0xA, 0xD, 0xE, 0xF)
    assert (check.UNDO_MAX, check.STRING_MAX) == (0xFF, 0xFF)
    assert check.GAME_PROMPT == dict(name='game', row=25, c0=36, c1=45, maxlen=80)
    assert check.MANAGER_PROMPT == dict(name='manager', row=23, c0=4, c1=16, maxlen=12)
    assert (check.GAME_DEFAULT, check.MANAGER_WIDTH, check.SURNAME_MAX) == ('Save1', 12, 10)
    assert check.GLYPH == {0x10: '►', 0x1B: '←', 0x1A: '→', 0xB1: '▒', 0x02: '☻'}
    assert check.INSERT_DEFAULT == 1
    assert len(check.KEYTAB) == 172
    assert check.COMMITTED_DEFAULTS == {'Blackburn R': 'K Dalglish', 'Manchester Utd': 'A Ferguson', 'AC Milan': 'F Capello', 'Rangers': 'W Smith'}
    assert (check.INITIALS_AT, check.NAMES_AT, check.STAFF) == (3286, 4287, 1001)
    assert check.LEAGUE_FILES == {'Blackburn R': ('ENGL-94.DAT', 'ENGL-95.DAT'), 'Manchester Utd': ('ENGL-94.DAT', 'ENGL-95.DAT'), 'AC Milan': ('ITAL-94.DAT',), 'Rangers': ('SCOT-94.DAT',)}


# ---------------------------------------------------------------- the key translation

def test_the_codes_of_the_keys_the_editor_knows():
    codes = {'Escape': 1, 'Return': 2, 'Up': 5, 'Down': 6, 'Left': 7, 'Right': 8, 'Home': 9, 'End': 0xA, 'Prior': 0xB, 'Next': 0xC, 'Insert': 0xD, 'Delete': 0xE, 'BackSpace': 0xF, 'Tab': 4, 'space': 0x20}
    assert {k: check.code_of(k) for k in codes} == codes


def test_the_letters_digits_and_the_shift_plane():
    assert check.code_of('m') == 0x6D and check.code_of('1') == 0x31 and check.code_of('0') == 0x30 and check.code_of('.') == 0x2E
    assert check.scan_of('M') == (0x32, True) and check.scan_of('m') == (0x32, False)
    assert check.translate(0x32, shift=True) == 0x4D and check.translate(0x32) == 0x6D
    assert check.translate(0x03) == 0x32 and check.translate(0x03, shift=True) == 0x22      # '2' and '"'
    assert check.translate(0x04, shift=True) == 0x9C                                          # the pound sign
    assert check.scan_of('"') == (0x03, True)


def test_the_cursor_keys_always_read_the_plane_zero_and_caps_lock_changes_letters_only():
    assert check.translate(0x47, shift=True) == 9 and check.translate(0x53, shift=True) == 0xE and check.translate(0x4D, shift=True) == 8
    assert check.translate(0x10, shift=True) == 0x51 and check.translate(0x10) == 0x71     # a scan code outside the cursor keys reads the plane
    assert check.translate(0x46, shift=True) == check.translate(0x46) == 0
    assert check.translate(0x32, caps=True) == 0x4D and check.translate(0x32, shift=True, caps=True) == 0x6D
    assert check.translate(0x03, caps=True) == 0x32 and check.translate(0x03, shift=True, caps=True) == 0x22
    assert check.translate(0x47, caps=True) == 9
    assert check.translate(0x3B) == 0xC9 and check.translate(0x3B, shift=True) == 0xDD
    assert check.translate(0x39) == 0x20


def test_a_key_the_sessions_do_not_name_is_refused():
    with pytest.raises(KeyError):
        check.scan_of('Pause')
    with pytest.raises(KeyError):
        check.scan_of('ab')


def test_the_editor_reads_the_low_byte_of_the_key_word():
    assert check.code_of('Return') == 2
    assert check.NAMED_SCANS['Return'] == 0x1C and check.NAMED_SCANS['Delete'] == 0x53 and check.NAMED_SCANS['BackSpace'] == 0x0E


def test_capitals():
    assert check.up(ord('a')) == ord('A') and check.up(ord('z')) == ord('Z') and check.up(0x60) == 0x60 and check.up(0x7B) == 0x7B
    assert check.up(ord('A')) == ord('A') and check.up(0xE9) == 0xE9 and check.up(0) == 0


def test_copy_of_a_string():
    s = bytearray(256)
    s[0:6] = bytes([5]) + b'Save1'
    assert check.pas_copy(s, 1, 5) == b'Save1' and check.pas_copy(s, 2, 3) == b'ave'
    assert check.pas_copy(s, 0, 2) == b'Sa' and check.pas_copy(s, -3, 2) == b'Sa'
    assert check.pas_copy(s, 5, 9) == b'1' and check.pas_copy(s, 6, 9) == b'' and check.pas_copy(s, 9, 1) == b''
    assert check.pas_copy(s, 1, 0) == b'' and check.pas_copy(s, 1, -2) == b'' and check.pas_copy(s, 1, 4) == b'Save'
    assert check.pas_copy(s, 3, 3) == b've1'


# ---------------------------------------------------------------- the keys

def test_the_first_key_replaces_the_whole_name_with_a_capital():
    e = ed('Save1')
    press(e, 'm')
    assert (e.text, e.p, e.first) == ('M', 2, False)
    press(e, 'a')
    assert (e.text, e.p) == ('Ma', 3)


def test_the_first_key_is_used_up_by_a_key_the_editor_ignores():
    for ignored in ('Up', 'Down', 'Tab', 'Prior', 'Next', 'Home'):
        e = ed('Save1')
        press(e, ignored)
        assert e.first is False and e.text == 'Save1'
        press(e, 'x')
        assert e.text == 'xSave1' and e.p == 2


def test_the_first_key_can_be_a_blank_and_a_blank_name_ends_empty():
    e = ed('Save1')
    press(e, 'space')
    assert (e.text, e.p) == (' ', 2)
    assert press(e, 'Return') and e.text == ''


def test_a_key_in_the_middle_is_inserted_with_the_insert_flag_and_written_over_without_it():
    e = ed('Save1', 12, 12, ins=1)
    press(e, 'Home', 'x')
    assert e.text == 'xSave1' and e.p == 2
    e = ed('Save1', 12, 12, ins=0)
    press(e, 'Home', 'x')
    assert e.text == 'xave1' and e.p == 2
    e = ed('Save1', 12, 12, ins=0)
    press(e, 'End', 'x')
    assert e.text == 'Save1x' and e.p == 7
    e = ed('Save1', 12, 12, ins=1)
    press(e, 'End', 'x')
    assert e.text == 'Save1x'


def test_a_full_string_is_written_over_even_with_the_insert_flag():
    e = ed('abcdefghijkl', 12, 12, ins=1)
    press(e, 'Home', 'x')
    assert e.text == 'xbcdefghijkl' and e.p == 2
    e = ed('abcdefghijk', 12, 12, ins=1)
    press(e, 'Home', 'x')
    assert e.text == 'xabcdefghijk' and len(e.text) == 12


def test_the_insert_key_toggles_the_flag():
    e = ed('Save1')
    assert e.ins == 1
    press(e, 'Insert')
    assert e.ins == 0 and e.first is False
    press(e, 'Insert')
    assert e.ins == 1
    e = ed('Save1', ins=0)
    press(e, 'Insert')
    assert e.ins == 1


def test_the_last_cell_sets_the_length():
    e = ed('', 3, 3)
    press(e, 'a', 'b', 'c')
    assert (e.text, e.p) == ('Abc', 3)
    press(e, 'd')
    assert (e.text, e.p) == ('Abd', 3)
    press(e, 'e')
    assert (e.text, e.p) == ('Abe', 3)
    e = ed('', 4, 4)
    press(e, 'a', 'b')
    assert (e.text, e.p) == ('Ab', 3)
    press(e, 'c')
    assert (e.text, e.p) == ('Abc', 4)
    press(e, 'd')
    assert (e.text, e.p) == ('Abcd', 4)


def test_the_writing_over_the_last_cell_with_a_shorter_string_keeps_the_stale_bytes_between():
    e = ed('', 4, 4)
    press(e, 'Home', 'Home')
    e.s[1:4] = b'xyz'
    e.s[0] = 1
    e.p = 4
    e.first = False
    press(e, 'q')
    assert e.s[0] == 4 and bytes(e.s[1:5]) == b'xyzq'


def test_a_capital_after_a_blank():
    e = ed('ab', 12, 12)
    press(e, 'End', 'space', 'c')
    assert e.text == 'ab C' and e.p == 5
    e = ed('ab', 12, 12)
    press(e, 'End', 'c')
    assert e.text == 'abc'
    e = ed('a b', 12, 12)
    press(e, 'End', 'c')
    assert e.text == 'a bc'


def test_a_capital_at_the_start_when_the_length_is_32():
    e = ed('a' * 32, 80, 9)
    press(e, 'Home', 'x')
    assert e.text == 'X' + 'a' * 32
    e = ed('a' * 31, 80, 9)
    press(e, 'Home', 'x')
    assert e.text == 'x' + 'a' * 31
    e = ed('a' * 33, 80, 9)
    press(e, 'Home', 'x')
    assert e.text == 'x' + 'a' * 33


def test_delete_removes_the_cell_under_the_cursor():
    e = ed('Save1')
    press(e, 'Home', 'Delete')
    assert (e.text, e.p) == ('ave1', 1)
    e = ed('Save1')
    press(e, 'Home', 'Right', 'Right', 'Delete')
    assert (e.text, e.p) == ('Sae1', 3)
    e = ed('Save1')
    press(e, 'End', 'Delete')
    assert e.text == 'Save1'
    e = ed('Save1')
    press(e, 'Home', *['Delete'] * 5)
    assert e.text == ''
    press(e, 'Delete', 'Delete', 'Delete')
    assert e.text == '' and e.p == 1


def test_backspace_moves_back_and_deletes_and_at_the_start_deletes_the_first_cell():
    e = ed('Save1')
    press(e, 'Home', 'Right', 'Right', 'BackSpace')
    assert (e.text, e.p) == ('Sve1', 2)
    e = ed('Save1')
    press(e, 'Home', 'BackSpace')
    assert (e.text, e.p) == ('ave1', 1)
    e = ed('Save1')
    press(e, 'End', 'BackSpace')
    assert (e.text, e.p) == ('Save', 5)
    press(e, 'BackSpace', 'BackSpace')
    assert (e.text, e.p) == ('Sa', 3)


def test_left_moves_and_drops_a_blank_at_the_end():
    e = ed('Save1')
    press(e, 'Left')
    assert e.p == 1
    press(e, 'End', 'Left')
    assert (e.text, e.p) == ('Save1', 5)
    e = ed('ab')
    press(e, 'End', 'Right')
    assert (e.text, e.p) == ('ab ', 4)
    press(e, 'Left')
    assert (e.text, e.p) == ('ab', 3)
    e = ed('ab')
    press(e, 'End')
    assert e.p == 3
    e = ed('ab c')
    press(e, 'End', 'Left')
    assert (e.text, e.p) == ('ab c', 4)
    e = ed('a  ')
    press(e, 'Home', 'Right', 'Right')
    assert e.p == 3
    press(e, 'Right')
    assert e.p == 4 and e.text == 'a  '
    press(e, 'Left')
    assert e.p == 3 and e.text == 'a '


def test_left_drops_the_last_blank_only_when_the_cursor_lands_on_it():
    e = ed('ab')
    press(e, 'End', 'Right', 'Right')
    assert (e.text, e.p) == ('ab  ', 5)
    press(e, 'Left')
    assert (e.text, e.p) == ('ab ', 4)
    press(e, 'Left')
    assert (e.text, e.p) == ('ab', 3)
    e = ed('ab')
    press(e, 'End', 'Right')
    assert e.text == 'ab ' and e.p == 4
    press(e, 'Left')
    assert e.text == 'ab' and e.p == 3


def test_right_pads_a_blank_after_the_end_and_stops_at_the_maximum():
    e = ed('Save1')
    press(e, 'Right')
    assert (e.text, e.p) == ('Save1', 2)
    press(e, 'End')
    assert e.p == 6
    press(e, 'Right')
    assert (e.text, e.p) == ('Save1 ', 7)
    e = ed('abc', 4, 4)
    press(e, 'End')
    assert e.p == 4
    press(e, 'Right')
    assert (e.text, e.p) == ('abc', 4)
    e = ed('ab', 4, 4)
    press(e, 'End', 'Right')
    assert (e.text, e.p) == ('ab ', 4)


def test_right_pads_with_a_blank_even_without_the_insert_flag():
    e = ed('ab', 12, 12, ins=0)
    press(e, 'End', 'Right')
    assert (e.text, e.p) == ('ab ', 4)


def test_home_and_end():
    e = ed('Save1', 3, 3)
    press(e, 'End')
    assert e.p == 3
    press(e, 'Home')
    assert e.p == 1
    e = ed('Save1', 80, 9)
    press(e, 'End')
    assert e.p == 6
    e = ed('Save1', 6, 9)
    press(e, 'End')
    assert e.p == 6
    e = ed('Save1', 5, 9)
    press(e, 'End')
    assert e.p == 5


def test_escape_restores_the_name_and_ends():
    e = ed('Save1')
    assert press(e, 'Home', 'Delete', 'Delete', 'x', 'Escape')
    assert e.text == 'Save1' and e.p == 1 and e.done
    e = ed('Save1')
    assert press(e, 'm', 'Escape') and e.text == 'Save1'


def test_the_undo_copy_is_taken_when_the_editor_opens():
    e = ed('Save1')
    assert e.undo == bytes([5]) + b'Save1'
    e = ed('')
    assert e.undo == bytes([0])


def test_return_ends_and_drops_the_blanks_at_the_end():
    e = ed('ab')
    assert press(e, 'End', 'Right', 'Right', 'Return')
    assert e.text == 'Ab' and e.p == 1 and e.done
    e = ed('a b ')
    assert press(e, 'Return') and e.text == 'A b'
    e = ed('   ')
    assert press(e, 'Return') and e.text == ''
    e = ed('')
    assert press(e, 'Return') and e.text == ''
    e = ed('x')
    assert not press(e, 'Right')
    assert not e.done


def test_the_editor_runs_on_until_escape_or_return():
    e = ed('Save1')
    for name in ('Home', 'Delete', 'Up', 'Down', 'Tab', 'Insert', 'End', 'Prior', 'Next'):
        assert press(e, name) is False
    assert press(e, 'm') is False
    assert press(e, 'Return') is True


def test_a_function_key_is_ignored():
    e = ed('Save1')
    e.press(0xC9)
    e.press(0xDD)
    e.press(0xCD)
    assert e.text == 'Save1' and e.p == 1 and not e.done and e.first is False


def test_a_character_outside_the_printable_range_is_ignored():
    e = ed('Save1')
    press(e, 'Home')
    for code in (0x1F, 0x7F, 0x80, 0xFF, 0, 3):
        e.press(code)
    assert e.text == 'Save1' and e.p == 1
    e.press(0x20)
    assert e.text == ' Save1'
    e.press(0x7E)
    assert e.text == ' ~Save1'


def test_the_cell_after_the_last_is_a_letter_not_a_capital_when_the_blank_before_is_the_length_byte():
    e = ed('', 12, 12)
    e.first = False
    press(e, 'x')
    assert e.text == 'x'


# ---------------------------------------------------------------- the string helpers

def test_insert_delete_and_put():
    e = ed('abc', 12, 12)
    e._insert(ord('X'), 2)
    assert e.text == 'aXbc'
    e._insert(ord('Y'), 0)
    assert e.text == 'YaXbc'
    e._insert(ord('Z'), 99)
    assert e.text == 'YaXbcZ'
    e._delete(2, 2)
    assert e.text == 'YbcZ'
    e._delete(0, 1)
    assert e.text == 'YbcZ'
    e._delete(1, 0)
    assert e.text == 'YbcZ'
    e._delete(256, 1)
    assert e.text == 'YbcZ'
    e._delete(255, 1)
    assert e.text == 'YbcZ'
    e._delete(1, 300)
    assert e.text == ''
    e = ed('a' * 255, 255, 12)
    e._insert(ord('b'), 1)
    assert e.text == 'b' + 'a' * 254
    e = ed('abc')
    e._delete(2, -1)
    assert e.text == 'abc'


def test_a_string_set_keeps_the_stale_bytes_past_its_end():
    e = ed('abcdef')
    e._set(b'xy')
    assert e.s[0] == 2 and bytes(e.s[1:7]) == b'xycdef'
    e._set(b'q' * 300)
    assert e.s[0] == 255


# ---------------------------------------------------------------- the field's drawing

def test_the_field_of_the_default_names():
    e = ed('Save1', 80, 9)
    assert shown(e) == ('Save1▒▒▒▒', 0)
    e = ed('', 12, 12)
    assert shown(e) == (' ' + '▒' * 11, 0)
    e = ed('K Dalglish', 12, 12)
    assert shown(e) == ('K Dalglish▒▒', 0)
    e = ed('W Smith', 12, 12)
    assert shown(e) == ('W Smith▒▒▒▒▒', 0)


def test_the_field_after_typing_shows_a_blank_under_the_cursor():
    e = ed('Save1', 80, 9)
    press(e, 'Home', *['Delete'] * 8, *'manual')
    assert shown(e) == ('Manual ▒▒', 6)
    e.finish()
    assert shown(e) == ('Manual▒▒▒', 0)


def test_the_blank_is_not_drawn_while_the_cursor_is_inside_the_text():
    e = ed('Save1', 80, 9)
    press(e, 'End')
    assert shown(e) == ('Save1 ▒▒▒', 5)
    press(e, 'Left')
    assert shown(e) == ('Save1▒▒▒▒', 4)


def test_the_first_letter_is_always_a_capital_and_the_stale_byte_of_an_empty_name_too():
    e = ed('manual', 12, 12)
    assert shown(e)[0].startswith('Manual') and e.text == 'Manual'
    e = ed('', 12, 12)
    e.s[1] = ord('a')
    shown(e)
    assert e.s[1] == ord('A') and e.text == ''


def test_a_name_longer_than_the_field_scrolls_with_the_cursor():
    e = ed('abcde', 80, 5)
    press(e, 'End')
    assert shown(e) == ('bcde ', 4)
    press(e, 'Left')
    assert shown(e) == ('Abcde', 4)
    e = ed('abcdefgh', 80, 5)
    press(e, 'End')
    assert shown(e) == ('efgh ', 4)
    press(e, 'Left')
    assert shown(e) == ('defgh', 4)
    press(e, 'Home')
    assert shown(e) == ('Abcde', 0)
    press(e, 'Right', 'Right')
    assert shown(e) == ('Abcde', 2)
    press(e, 'Right', 'Right')
    assert shown(e) == ('Abcde', 4)
    press(e, 'Right')
    assert shown(e) == ('bcdef', 4)


def test_the_scroll_never_goes_below_the_first_cell_and_the_fill_starts_after_the_text():
    e = ed('ab', 80, 5)
    assert shown(e) == ('Ab▒▒▒', 0)
    press(e, 'End')
    assert shown(e) == ('Ab ▒▒', 2)
    e = ed('abcd', 80, 5)
    press(e, 'End')
    assert shown(e) == ('Abcd ', 4)


def test_a_field_of_one_cell():
    e = ed('', 1, 1)
    assert shown(e) == (' ', 0)
    press(e, 'a')
    assert e.text == 'A' and shown(e) == ('A', 0)


# ---------------------------------------------------------------- the screens

def lines_of(rows):
    return rows + [''] * (25 - len(rows))


def test_the_game_screen_is_the_title_with_the_row_over_it():
    e = ed('Save1', 80, 9)
    lines = check.game_screen(e, False)
    assert len(lines) == 25
    assert lines[24] == 'Please enter name of new game   :  Save1▒▒▒▒.1-0     ' + '■' * 27
    assert lines[4].strip().startswith('▐▀▀▌ ▐▀▀▌ ▐▀▀▌')
    assert lines[11].strip() == 'Advanced management for football addicts'
    lines = check.game_screen(ed('Save1', 80, 9), True)
    assert lines[24] == 'Please enter name of new game   :  ☻ave1▒▒▒▒.1-0     ' + '■' * 27
    e = ed('Save1', 80, 9)
    press(e, 'End')
    assert check.game_screen(e, True)[24].startswith('Please enter name of new game   :  Save1☻▒▒▒.1-0')


def test_the_manager_rows():
    box, bar = check.manager_rows(ed('K Dalglish', 12, 12), False)
    assert box == ['├──PLEASE ENTER───┤', '├───YOUR NAME─────┤', '└─►K Dalglish▒▒◄──┘']
    assert bar == ' Type in an initial followed by your surname'
    box, _ = check.manager_rows(ed('K Dalglish', 12, 12), True)
    assert box[2] == '└─►☻ Dalglish▒▒◄──┘'
    box, _ = check.manager_rows(ed('', 12, 12), False)
    assert box[2] == '└─► ▒▒▒▒▒▒▒▒▒▒▒◄──┘'


def test_the_prompts_are_told_by_the_last_row():
    base = [''] * 25
    assert check.prompt_of(base) is None
    assert check.prompt_of(base[:24]) is None
    game = base[:24] + ['Please enter name of new game   :  Save1']
    assert check.prompt_of(game) == 'game'
    manager = base[:24] + [' Type in an initial followed by your surname']
    assert check.prompt_of(manager) == 'manager'
    assert check.prompt_of(base[:24] + ['Type']) is None


def sessions():
    return check.sessions()


def first_prompt_screens(kind):
    for folder, steps in sessions():
        for path, st in steps:
            lines = st['text'].split('\n')
            if check.prompt_of(lines) == kind:
                return path, lines


def test_a_screen_is_the_drawing_with_the_cursor_shown_or_hidden_and_a_changed_cell_is_refused():
    path, lines = first_prompt_screens('game')
    e = ed('Save1', 80, 9)
    assert check.screen_matches('game', e, lines) in ('shown', 'hidden')
    wrong = ed('Save2', 80, 9)
    assert check.screen_matches('game', wrong, lines) is None
    moved = lines[:]
    moved[24] = moved[24].replace('Save1', 'Sa☻e1').replace('☻ave1', 'S☻ve1')
    assert check.screen_matches('game', e, moved) is None
    moved = lines[:]
    moved[24] = moved[24].replace('▒▒▒▒', '▒▒▒ ')
    assert check.screen_matches('game', e, moved) is None
    moved = lines[:]
    moved[5] = moved[5] + 'x'
    assert check.screen_matches('game', e, moved) is None
    moved = lines[:]
    moved[24] = moved[24].replace('.1-0', '.1-1')
    assert check.screen_matches('game', e, moved) is None


def test_the_manager_screen_is_refused_when_a_cell_changes():
    path, lines = first_prompt_screens('manager')
    club = check.club_of(lines)
    e = check.new_editor('manager', lines)[0]
    assert check.screen_matches('manager', e, lines) in ('shown', 'hidden')
    for r, old, new in ((20, 'PLEASE', 'PLEASX'), (20, '├', '│'), (20, 'ENTER───┤', 'ENTER───│'), (21, 'YOUR', 'YOUX'), (22, '►', '◄'), (22, '└', '│'), (22, '▒▒◄', '▒ ◄'), (22, '◄──┘', '◄──│'), (24, 'Type', 'Tipe')):
        bad = lines[:]
        bad[r] = bad[r].replace(old, new, 1)
        if bad != lines:
            assert check.screen_matches('manager', e, bad) is None, (r, old)
    other = ed('K Dalgliss', 12, 12)
    assert check.screen_matches('manager', other, lines) is None
    assert club


def test_the_club_of_a_browser_screen():
    assert check.club_of(['                    ┌─Blackburn R----─────────────────┐  ╔═FIRST TEAM═══╦═╗']) == 'Blackburn R'
    assert check.club_of(['                    ┌─Manchester Utd-─────────────────┐']) == 'Manchester Utd'
    assert check.club_of(['                    ┌─AC Milan-------─────────────────┐']) == 'AC Milan'


def test_a_default_editor_for_each_prompt():
    e, club = check.new_editor('game', [''])
    assert (e.text, e.maxlen, e.width, club) == ('Save1', 80, 9, None)
    e, club = check.new_editor('manager', ['                    ┌─Rangers--------─────────────────┐'])
    assert (e.text, e.maxlen, e.width, club) == ('W Smith', 12, 12, 'Rangers')
    with pytest.raises(KeyError):
        check.new_editor('manager', ['                    ┌─Arsenal---------─────────────────┐'])


def test_keys_apply_until_the_editor_ends():
    e = ed('Save1')
    assert check.apply_keys(e, ['Home', 'Delete', 'Return', 'x', 'y']) is True
    assert e.text == 'Ave1'
    e = ed('Save1')
    assert check.apply_keys(e, ['Home']) is False
    assert check.apply_keys(ed('Save1'), []) is False


def test_the_names_the_main_menu_shows():
    lines = [''] * 25
    lines[1] = '│ TEAM            │ │ formation                 4-4-2 │  │ GAME NAME: SAVE1    │'
    lines[2] = '├ Blackburn R---- ┤'
    lines[4] = '├ Dalglish        ┤'
    assert check.game_name_on(lines) == 'SAVE1'
    assert check.manager_on(lines) == ('Blackburn R', 'Dalglish')
    lines[1] = 'nothing'
    assert check.game_name_on(lines) is None
    lines[4] = '├                 ┤'
    assert check.manager_on(lines)[1] == ''
    lines[2] = '├ Manchester Utd- ┤'
    assert check.manager_on(lines)[0] == 'Manchester Utd'


# ---------------------------------------------------------------- the manager's name

def test_the_default_name_of_a_manager():
    assert check.manager_default(ord('K'), 'Dalglish') == 'K Dalglish'
    assert check.manager_default(ord('A'), 'Abcdefghij') == 'A Abcdefghij'
    assert check.manager_default(ord('A'), 'Abcdefghijk') == 'A Abcdefghij'
    assert check.manager_default(ord('A'), 'Abcdefghijkl') == 'A Abcdefghij'
    assert check.manager_default(ord('F'), '') == 'F '


def test_the_entry_returned_by_the_editor():
    e = ed('K Dalglish')
    assert check.manager_entry(e) == (ord('K'), 'Dalglish')
    e = ed('KDalglish')
    assert check.manager_entry(e) == (ord('K'), 'Dalglish')
    e = ed('W  Smith')
    assert check.manager_entry(e) == (ord('W'), ' Smith')
    e = ed('K Abcdefghijklmn', 255, 12)
    assert check.manager_entry(e) == (ord('K'), 'Abcdefghij')
    e = ed('K Abcdefghij', 255, 12)
    assert check.manager_entry(e) == (ord('K'), 'Abcdefghij')
    e = ed('K Abcdefghi', 255, 12)
    assert check.manager_entry(e) == (ord('K'), 'Abcdefghi')
    e = ed('', 12, 12)
    e.s[1:3] = b'K '
    assert check.manager_entry(e) == (ord('K'), '')
    e = ed('A')
    assert check.manager_entry(e) == (ord('A'), '')
    e = ed('A ')
    assert check.manager_entry(e) == (ord('A'), '')
    e = ed('Ab')
    assert check.manager_entry(e) == (ord('A'), 'b')
    e = ed('A bc')
    assert check.manager_entry(e) == (ord('A'), 'bc')


def test_the_entry_does_not_change_the_editor():
    e = ed('K Dalglish')
    check.manager_entry(e)
    assert e.text == 'K Dalglish'


# ---------------------------------------------------------------- the committed sessions

def test_the_committed_prompts_are_the_editors_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == []
    assert counts == {'cursor hidden': 11, 'cursor shown': 6, 'edited game': 2, 'edited manager': 1, 'empty surname': 1, 'names game': 7, 'names manager': 7, 'names not shown game': 1,
                      'names shown game': 6, 'names shown manager': 7, 'prompts game': 7, 'prompts manager': 7, 'screens game': 9, 'screens manager': 8}


def find_session(task, number):
    for folder, steps in sessions():
        if folder.endswith(f'{task}/session-r{number:04d}'):
            return folder, steps


def with_text(sess, index, fn):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    path, st = steps[index]
    st['text'] = fn(st['text'])
    return [(folder, steps)]


def with_keys(sess, index, keys):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1]['keys'] = keys
    return [(folder, steps)]


def test_a_changed_key_of_the_typed_name_is_refused():
    sess = find_session('T43', 3)
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['edited game'] == 1
    keys = sess[1][2][1]['keys']
    assert keys[-6:] == ['m', 'a', 'n', 'u', 'a', 'l']
    changed = with_keys(sess, 2, keys[:-1] + ['e'])
    assert check.invariants(changed)[1]
    changed = with_keys(sess, 2, keys[:-1])
    assert check.invariants(changed)[1]
    assert check.invariants(with_keys(sess, 2, keys[1:]))[1] == []         # Home is redundant: the cursor is at 1 already
    assert check.invariants(with_keys(sess, 2, keys[:1] + keys[3:]))[1] == []       # three Delete too many: five empty the name
    changed = with_keys(sess, 2, keys[:1] + keys[6:])
    assert check.invariants(changed)[1]
    changed = with_keys(sess, 2, keys[:1] + keys[4:])
    assert check.invariants(changed)[1] == []
    changed = with_keys(sess, 2, keys[:1] + keys[5:])
    assert check.invariants(changed)[1]


def test_the_name_shown_by_the_main_menu_must_be_the_one_typed():
    sess = find_session('T43', 3)
    last = max(i for i, (p, st) in enumerate(sess[1]) if 'GAME NAME: MANUAL' in st['text'])
    changed = with_text(sess, last, lambda t: t.replace('GAME NAME: MANUAL', 'GAME NAME: MANUAK'))
    assert check.invariants(changed)[1] == []     # only the first screen after the prompt is compared
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'GAME NAME: MANUAL' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('GAME NAME: MANUAL', 'GAME NAME: SAVE1  '))
    assert check.invariants(changed)[1]
    changed = with_text(sess, first, lambda t: t.replace('GAME NAME: MANUAL', 'GAME NAME: manual'))
    assert check.invariants(changed)[1]


def test_the_manager_shown_by_the_main_menu_must_be_the_surname():
    sess = find_session('T43', 3)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'GAME NAME' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('├ Dalglish        ┤', '├ K Dalglish      ┤'))
    assert check.invariants(changed)[1]
    changed = with_text(sess, first, lambda t: t.replace('├ Dalglish        ┤', '├                 ┤'))
    assert check.invariants(changed)[1]
    sess = find_session('T42', 3)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'GAME NAME' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('├                 ┤', '├ Dalglish        ┤', 1))
    assert check.invariants(changed)[1]


def test_the_emptied_manager_name_is_an_empty_surname_on_the_main_menu():
    sess = find_session('T42', 3)
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['empty surname'] == 1
    keys = sess[1][6][1]['keys']
    assert keys[0] == 'Home' and keys[1:] == ['Delete'] * 12
    changed = with_keys(sess, 6, keys[:-8])
    assert check.invariants(changed)[1]
    assert check.invariants(with_keys(sess, 6, keys[:-2]))[1] == []         # ten Delete empty the ten letters of 'K Dalglish'
    assert check.invariants(with_keys(sess, 6, keys[:-3]))[1]


def test_a_prompt_that_the_next_step_does_not_end_is_refused():
    sess = find_session('T43', 3)
    after = max(i for i, (p, st) in enumerate(sess[1]) if check.prompt_of(st['text'].split('\n')) == 'game') + 1
    changed = with_keys(sess, after, ['Home'])
    assert check.invariants(changed)[1]
    changed = with_keys(sess, after, [])
    assert check.invariants(changed)[1]


def test_a_session_that_ends_with_escape_returns_the_default():
    sess = find_session('T42', 2)
    prompts = check.walk_session(sess[1])
    assert len(prompts) == 1 and prompts[0]['kind'] == 'game' and prompts[0]['text'] == 'Save1'
    assert prompts[0]['ended'] is True and check.downstream(prompts[0]) is None
    assert sess[1][2][1]['keys'] == ['Escape']


def test_the_prompts_of_a_two_player_game():
    sess = find_session('T44', 1)
    prompts = check.walk_session(sess[1])
    assert [(p['kind'], p['club'], p['text']) for p in prompts] == [('game', None, 'Save1'), ('manager', 'Manchester Utd', 'A Ferguson'), ('manager', 'Blackburn R', 'K Dalglish')]
    assert [check.downstream(p) for p in prompts] == [True, True, True]
    assert [p['entry'] for p in prompts[1:]] == [(ord('A'), 'Ferguson'), (ord('K'), 'Dalglish')]


def test_the_typed_game_name_of_the_manual_session():
    sess = find_session('T43', 2)
    prompts = check.walk_session(sess[1])
    assert [(p['kind'], p['text']) for p in prompts] == [('game', 'Manual'), ('manager', 'K Dalglish')]
    assert [len(p['screens']) for p in prompts] == [2, 1]
    assert [[lab for _, lab in p['screens']] for p in prompts] == [['hidden', 'hidden'], ['hidden']]
    prompts = check.walk_session(find_session('T43', 3)[1])
    assert [[lab for _, lab in p['screens']] for p in prompts] == [['shown', 'shown'], ['shown']]


def test_every_screen_label_is_shown_or_hidden():
    labels = {lab for _, steps in sessions() for p in check.walk_session(steps) for _, lab in p['screens']}
    assert labels == {'shown', 'hidden'}


def test_the_sessions_found():
    folders = [f for f, _ in sessions()]
    assert folders == ['runs/T42/session-r0002', 'runs/T42/session-r0003', 'runs/T43/session-r0002', 'runs/T43/session-r0003', 'runs/T44/session-r0001', 'runs/T44/session-r0002', 'runs/T44/session-r0003']


# ---------------------------------------------------------------- the league files

@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_defaults_of_the_four_committed_clubs_are_the_staff_entries_of_the_league_files():
    counts, bad = check.league_counts()
    assert bad == []
    assert counts == {'defaults': 704, 'defaults checked': 6, 'defaults cut': 0, 'initials not capitals': 0, 'names not printable': 0}


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_a_changed_default_or_league_byte_is_refused(monkeypatch):
    real = check.league_bytes
    for name, at in (('ENGL-95.DAT', check.INITIALS_AT + 130), ('ENGL-95.DAT', check.NAMES_AT + 11 * 130 + 1), ('ITAL-94.DAT', check.INITIALS_AT + 32), ('SCOT-94.DAT', check.NAMES_AT + 11 * 7 + 5), ('ENGL-94.DAT', check.INITIALS_AT + 11)):
        def patched(n, name=name, at=at):
            data = real(n)
            if n == name:
                data = bytearray(data)
                data[at] ^= 1
                data = bytes(data)
            return data
        monkeypatch.setattr(check, 'league_bytes', patched)
        assert check.league_counts()[1], (name, at)
    monkeypatch.setattr(check, 'league_bytes', real)
    monkeypatch.setitem(check.COMMITTED_DEFAULTS, 'Rangers', 'W Smyth')
    assert check.league_counts()[1] == [('Rangers', 'SCOT-94.DAT')]


def test_without_the_league_files_nothing_is_checked(monkeypatch):
    monkeypatch.setattr(check, 'league_bytes', lambda name: None)
    assert check.league_counts() == ({}, [])


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_staff_entry_of_a_club():
    data = check.league_bytes('ENGL-95.DAT')
    assert check.staff_entry(data, 130) == (ord('K'), 'Dalglish')
    assert check.staff_entry(data, 11) == (ord('A'), 'Ferguson')
    assert check.manager_default(*check.staff_entry(check.league_bytes('ITAL-94.DAT'), 32)) == 'F Capello'
    assert check.manager_default(*check.staff_entry(check.league_bytes('SCOT-94.DAT'), 7)) == 'W Smith'
    assert check.staff_entry(data, 0) == (0, '')


# ---------------------------------------------------------------- the record

def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T236'
    counts, _ = check.invariants(sessions())
    assert rec['counts'] == counts
    assert rec['leagues'] == {'defaults': 704, 'defaults checked': 6, 'defaults cut': 0, 'initials not capitals': 0, 'names not printable': 0}
    assert rec['saved']['saved games'] == 12 and rec['saved']['clubs not on their own number']['league8'] == 0 and rec['saved']['clubs not on their own number']['new-season'] == 18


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
    assert 'T236 listing ok: 1203 cited instructions, the 6 tables' in out
    assert "'prompts game': 7" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert code is not None and ('exists' in str(code) or 'needs' in str(code))


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T236 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    real = check.sessions()
    bad = copy.deepcopy(real)
    path, st = bad[1][1][1]
    st['text'] = st['text'].replace('Save1', 'Save2')
    monkeypatch.setattr(check, 'sessions', lambda: bad)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T236 FAILED: the committed screens contradict the rules' in str(code)


def test_the_check_command_refuses_a_contradicting_league_file(monkeypatch, capsys):
    monkeypatch.setattr(check, 'league_counts', lambda: ({}, [('Rangers', 'SCOT-94.DAT')]))
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T236 FAILED: the league files contradict the defaults' in str(code)


# ---------------------------------------------------------------- the controls of the model's boundaries

def test_caps_lock_changes_the_letters_from_a_to_z_and_nothing_else():
    assert check.translate(0x1E, caps=True) == ord('A') and check.translate(0x2C, caps=True) == ord('Z')
    assert check.translate(0x29, caps=True) == 0x60 and check.translate(0x1A, caps=True) == ord('[')
    assert check.translate(0x1E, shift=True, caps=True) == ord('a') and check.translate(0x2C, shift=True, caps=True) == ord('z')
    assert not any(0x7A < b < 0x80 for b in check.KEYTAB[:check.PLANE])             # no character of the plane 0 lies just above z


def test_the_buffer_is_256_bytes_with_the_length_first():
    for text in ('', 'abc', 'a' * 255):
        e = ed(text, 255, 12)
        assert len(e.s) == 256 and e.s[0] == len(text) and bytes(e.s[1:1 + len(text)]) == text.encode()
        assert e.undo == bytes([len(text)]) + text.encode()


def test_delete_guards():
    e = ed('a' * 254 + 'b', 255, 12)
    e._delete(255, 1)
    assert e.text == 'a' * 254
    e = ed('a' * 254 + 'b', 255, 12)
    e._delete(1, 300)
    assert e.text == ''
    e = ed('abc')
    e._delete(0, 2)
    assert e.text == 'abc'
    e._delete(-1, 2)
    assert e.text == 'abc'
    e._delete(1, 0)
    assert e.text == 'abc'
    e._delete(2, -1)
    assert e.text == 'abc'


def test_overwrite_mode_writes_over_the_cell_when_the_length_is_the_cursor():
    e = ed('Save1', 12, 12, ins=0)
    press(e, 'Home', 'Right', 'Right', 'Right', 'Right')
    assert e.p == 5
    press(e, 'x')
    assert e.text == 'Savex' and e.p == 6
    e = ed('Save1', 12, 12, ins=0)
    press(e, 'Home', 'Right', 'Right', 'Right', 'Right', 'Right')
    assert e.p == 6
    press(e, 'x')
    assert e.text == 'Save1x'


def test_backspace_and_left_from_the_second_cell():
    e = ed('Save1')
    press(e, 'Home', 'Right', 'BackSpace')
    assert (e.text, e.p) == ('ave1', 1)
    e = ed('Save1')
    press(e, 'Home', 'Right', 'Left')
    assert (e.text, e.p) == ('Save1', 1)
    e = ed('Save1')
    press(e, 'Home', 'Right', 'Right', 'Left')
    assert e.p == 2


def test_the_cells_outside_the_box_are_not_the_editors():
    path, lines = first_prompt_screens('manager')
    e = check.new_editor('manager', lines)[0]
    moved = lines[:]
    moved[21] = moved[21][:19] + 'x' + moved[21][20:]
    assert check.screen_matches('manager', e, moved) in ('shown', 'hidden')
    moved[21] = moved[21][:18] + 'x' + moved[21][19:]
    assert check.screen_matches('manager', e, moved) is None


def test_the_names_the_main_menu_shows_are_read_from_their_fifteen_cells():
    lines = [''] * 25
    lines[2] = '├ ' + 'A' * 15 + 'B┤'
    lines[4] = '├ ' + 'C' * 15 + 'D┤'
    assert check.manager_on(lines) == ('A' * 15, 'C' * 15)
    lines[2] = '├ ' + 'A' * 13 + '--' + ' ┤'
    assert check.manager_on(lines)[0] == 'A' * 13


def test_two_prompts_in_a_row_are_two_prompts():
    texts = {}
    for folder, steps in sessions():
        if folder.endswith('T42/session-r0003'):
            texts = {i: st for i, (p, st) in enumerate(steps)}
    steps = [('a', {'text': texts[1]['text'], 'keys': []}), ('b', {'text': texts[5]['text'], 'keys': []})]
    prompts = check.walk_session(steps)
    assert [(p['kind'], p['club'], len(p['screens'])) for p in prompts] == [('game', None, 1), ('manager', 'Blackburn R', 1)]
    steps = [('a', {'text': texts[1]['text'], 'keys': []}), ('b', {'text': texts[1]['text'], 'keys': ['Home']}), ('c', {'text': texts[2]['text'], 'keys': ['Return']})]
    prompts = check.walk_session(steps)
    assert len(prompts) == 1 and prompts[0]['ended'] is True and len(prompts[0]['screens']) == 2


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_first_and_the_last_club_of_a_league_file_are_found(monkeypatch):
    data = check.league_bytes('ENGL-95.DAT')
    league = check.WORLD.League(data)
    first, last = league.club_name(1), league.club_name(176)
    assert first != last
    monkeypatch.setattr(check, 'LEAGUE_FILES', {first: ('ENGL-95.DAT',), last: ('ENGL-95.DAT',)})
    monkeypatch.setattr(check, 'COMMITTED_DEFAULTS', {first: check.manager_default(*check.staff_entry(data, 1)), last: check.manager_default(*check.staff_entry(data, 176))})
    assert check.league_counts()[1] == []
    monkeypatch.setitem(check.COMMITTED_DEFAULTS, last, 'X Nobody')
    assert check.league_counts()[1] == [(last, 'ENGL-95.DAT')]


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_a_club_numbered_outside_the_league_is_not_looked_for(monkeypatch):
    class Padded(check.WORLD.League):
        def club_name(self, club):
            return 'Rangers' if club in (0, 177) else super().club_name(club)
    monkeypatch.setattr(check.WORLD, 'League', Padded)
    assert check.league_counts()[1] == []


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_survey_counts_the_initials_and_the_characters_outside_their_ranges(monkeypatch):
    real = check.league_bytes

    def patched_with(offset, value):
        def f(name):
            data = real(name)
            if name == 'ENGL-95.DAT':
                data = bytearray(data)
                data[offset] = value
                data = bytes(data)
            return data
        return f
    base = check.league_counts()[0]
    for value, expected in ((64, 1), (65, 0), (90, 0), (91, 1), (0x20, 1), (0x61, 1)):
        monkeypatch.setattr(check, 'league_bytes', patched_with(check.INITIALS_AT + 5, value))
        got = check.league_counts()[0]['initials not capitals'] - base['initials not capitals']
        assert got == expected - (1 if base['initials not capitals'] else 0) or got == expected, value
    for value, expected in ((0x1F, 1), (0x20, 0), (0x7D, 0), (0x7E, 0), (0x7F, 1), (0x41, 0)):
        monkeypatch.setattr(check, 'league_bytes', patched_with(check.NAMES_AT + 11 * 5 + 1, value))
        assert check.league_counts()[0]['names not printable'] - base['names not printable'] == expected, value


# ---------------------------------------------------------------- the saved games

def fake_state(name, differing=()):
    img = bytearray(b'\xa5') * (check.OFF['[DS:D7C2]'] + 62 * 176 + 100)   # no club 0 or 177 reads as a manager number
    for club in range(1, 177):
        at = check.OFF['[DS:D7C2]'] + 62 * (club - 1) + check.MANAGER_WORD
        img[at:at + 2] = ((club + 1 if club in differing else club)).to_bytes(2, 'little')
    from types import SimpleNamespace
    return (name, SimpleNamespace(img=bytes(img)), 'sha')


def all_states(**differing):
    names = list(check.EARLY_SAVES) + ['league10', 'new-season']
    return [fake_state(n, differing.get(n.replace('-', '_'), ())) for n in names]


def test_the_saved_game_counts(monkeypatch):
    monkeypatch.setattr(check.T234, 'states', lambda: all_states(league10=(3, 4), new_season=(176,)))
    counts, bad = check.saved_counts()
    assert bad == []
    assert counts == {'saved games': 6, 'clubs not on their own number': {'interrupted-week-file': 0, 'league-one-verified': 0, 'league-four-reloaded': 0, 'league8': 0, 'league10': 2, 'new-season': 1}}
    for name in check.EARLY_SAVES:
        for club in (1, 176):
            monkeypatch.setattr(check.T234, 'states', lambda name=name, club=club: all_states(**{name.replace('-', '_'): (club,)}))
            assert check.saved_counts()[1] == [name]
    monkeypatch.setattr(check.T234, 'states', lambda: all_states(interrupted_week_file=(2,), league_four_reloaded=(5,)))
    assert check.saved_counts()[1] == ['interrupted-week-file', 'league-four-reloaded']
    monkeypatch.setattr(check.T234, 'states', lambda: all_states()[1:])
    assert check.saved_counts()[1] == ['interrupted-week-file']
    monkeypatch.setattr(check.T234, 'states', lambda: [])
    assert check.saved_counts() == ({}, [])


def test_the_early_saved_games_and_the_word():
    assert check.EARLY_SAVES == ('interrupted-week-file', 'league-one-verified', 'league-four-reloaded', 'league8')
    assert check.MANAGER_WORD == 0x28
    assert check.u16(b'\x34\x12', 0) == 0x1234 and check.u16(b'\x00\x34\x12', 1) == 0x1234 and check.u16(b'\xff\xff', 0) == 0xFFFF


@pytest.mark.skipif(not (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists(), reason='the saved games are private')
def test_the_first_saved_games_hold_every_manager_on_his_own_club():
    counts, bad = check.saved_counts()
    assert bad == []
    assert counts['clubs not on their own number'] == {'cup-winner': 15, 'interrupted-week-file': 0, 'league-four-reloaded': 0, 'league-one-verified': 0, 'league10': 6, 'league12-cup-qf': 11, 'league16': 13,
                                                       'league24': 18, 'league8': 0, 'new-season': 18, 'post-league30': 18, 'post-league30-t115': 18}


def test_the_check_command_refuses_a_saved_game_off_its_club(monkeypatch, capsys):
    monkeypatch.setattr(check, 'saved_counts', lambda: ({'saved games': 1}, ['league8']))
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T236 FAILED: the first saved games hold managers off their clubs' in str(code)
