"""T237 (F234): the starting-season list of a new game: the cited listing, the tables, the constants, the file finder, the season text and the file name, the selector's keys, the list's drawing, the committed list screens, the choice and the league files."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t237_check", ROOT / "runs/T237/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T237/screen-r0001.json'
HAVE_LEAGUES = all((ROOT / '.cache/One-Nil96' / n).exists() for n in ('ENGL-94.DAT', 'ENGL-95.DAT', 'ITAL-94.DAT', 'SCOT-94.DAT'))
DOWN, UP, HOME, END, PGUP, PGDN, RETURN = check.DOWN, check.UP, check.HOME, check.END, check.PGUP, check.PGDN, check.RETURN


def files(n):
    return [(9, 1990 + i) for i in range(n)]


def lst(n, sel=1, top=1):
    return check.SeasonList(files(n), sel, top)


def keys(l, *codes):
    done = False
    for c in codes:
        done = l.press(c)
    return done


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 1106
    assert len(check.DATA_LINES) == 8


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_a_changed_data_line_is_refused(monkeypatch):
    f, a, t = check.DATA_LINES[1]
    assert (a, t) == ('012C', "pstr 'TRIA'")
    monkeypatch.setattr(check, 'CITED', [])
    monkeypatch.setattr(check, 'DATA_LINES', [(f, a, "pstr 'TRIB'")])
    assert check.listing_errors() == [f"{f} {a}: pstr 'TRIB'"]
    monkeypatch.setattr(check, 'DATA_LINES', [(f, '012D', t)])
    assert len(check.listing_errors()) == 1
    monkeypatch.setattr(check, 'DATA_LINES', [(f, a, t)])
    assert check.listing_errors() == []


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0xEAA, 1), (0xEAC, 2), (0x6AE8, 297), (0x8238, 235), (0x9A2C, 512)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.ROWS, check.MAX_FILES) == (25, 80, 9, 40)
    assert (check.NAME_COL, check.SEASON_COL, check.FIRST_ROW, check.BAR_COL, check.BAR_WIDTH) == (27, 36, 14, 26, 18)
    assert (check.NAME_ATTR, check.SEASON_ATTR, check.BAR_ATTR) == (0x1F, 0x17, 0x70)
    assert (check.DOWN, check.UP, check.HOME, check.END, check.PGUP, check.PGDN, check.RETURN, check.ESCAPE) == (6, 5, 9, 10, 11, 12, 2, 1)
    assert check.LIST_MASK == '*.DAT'
    assert (check.FIRST_SEL, check.FIRST_TOP) == (1, 1)
    assert check.STEM_ODD == {2: 'TRIA'}
    assert (check.COUNTRY_AT, check.COUNTRY_SIZE) == (0x9A2C, 16)
    assert check.FILES == (('ENGL-94.DAT', 9, 1994), ('ENGL-95.DAT', 9, 1995), ('ITAL-94.DAT', 16, 1994), ('SCOT-94.DAT', 25, 1994))
    assert (check.DIVISION_NAMES_AT, check.DIVISION_SIZE, check.CLUB_COUNTRY_AT) == (6, 16, 2934)
    assert check.SEASON_ON.search('SEASON  1993/94').group(1) == '1993/94'
    assert check.SEASON_ON.search('SEASON 1993/94') and not check.SEASON_ON.search('SEASON 1993-94')


# ---------------------------------------------------------------- the texts

def test_the_country_names():
    assert [check.country_name(c) for c in (0, 1, 2, 9, 16, 20, 25, 31)] == ['UNKNOWN', 'ALBANIA', 'AUSTRIA', 'ENGLAND', 'ITALY', 'THE NETHERLANDS', 'SCOTLAND', 'WALES']


def test_the_two_digits_of_a_year():
    assert [check.two_digits(y) for y in (1994, 1995, 1905, 1900, 2000, 100, 99, 9, 0, 1999)] == ['94', '95', '05', '00', '00', '00', '99', '09', '00', '99']


def test_the_season_text():
    assert [check.season_text(y) for y in (1994, 1995, 1906, 2000, 1)] == ['1993/94', '1994/95', '1905/06', '1999/00', '0/01']
    assert check.season_text(0) == '65535/00'
    assert check.season_text(10000) == '9999/00'


def test_the_file_names_of_the_four_files():
    for name, country, year in check.FILES:
        assert check.file_name(country, year) == name


def test_the_file_name_of_other_countries():
    assert check.file_name(2, 1994) == 'TRIA-94.DAT'
    assert check.file_name(8, 1995) == 'EIRE-95.DAT'
    assert check.file_name(19, 1994) == 'NIRE-94.DAT'               # the point becomes a blank, the blank is deleted
    assert check.file_name(20, 1994) == 'THEN-94.DAT'               # THE NETHERLANDS
    assert check.file_name(6, 1994) == 'CZEC-94.DAT'
    assert check.file_name(17, 2005) == 'LUXE-05.DAT'


def test_a_short_or_lowercase_name_in_the_table(monkeypatch):
    patched = dict(check.DS)
    for i, ch in enumerate(b'\x02ab'):
        patched[check.COUNTRY_AT + check.COUNTRY_SIZE * 40 + i] = ch
    for i, ch in enumerate(b'\x03abc'):
        patched[check.COUNTRY_AT + check.COUNTRY_SIZE * 41 + i] = ch
    for i, ch in enumerate(b'\x06a.b c.'):
        patched[check.COUNTRY_AT + check.COUNTRY_SIZE * 42 + i] = ch
    monkeypatch.setattr(check, 'DS', patched)
    assert check.country_name(40) == 'ab'
    assert check.file_name(40, 1994) == 'AB---94.DAT'
    assert check.file_name(41, 1994) == 'ABC--94.DAT'
    assert check.file_name(42, 1994) == 'ABC--94.DAT'               # 'a b c ' without the blanks is ABC, padded


# ---------------------------------------------------------------- the finder

def test_the_finder_returns_the_files_in_the_order_of_the_search():
    found = [('B.DAT', bytes([16, 0xCA, 7, 9, 9])), ('A.DAT', bytes([9, 0xCB, 7]))]
    assert check.find_files(found) == [(16, 1994), (9, 1995)]


def test_the_finder_skips_a_file_it_cannot_read():
    found = [('A.DAT', None), ('B.DAT', bytes([9, 0xCA, 7])), ('C.DAT', bytes([9, 0xCA])), ('D.DAT', b''), ('E.DAT', bytes([25, 0xCA, 7]))]
    assert check.find_files(found) == [(9, 1994), (25, 1994)]


def test_the_finder_stops_at_forty_files():
    found = [(f'{i}.DAT', bytes([i, 0xCA, 7])) for i in range(45)]
    got = check.find_files(found)
    assert len(got) == 40 and got[0] == (0, 1994) and got[-1] == (39, 1994)
    found = [(f'{i}.DAT', None) for i in range(10)] + [(f'{i}.DAT', bytes([i, 0xCA, 7])) for i in range(45)]
    got = check.find_files(found)
    assert len(got) == 40 and got[-1] == (39, 1994)
    assert len(check.find_files(found[:49])) == 39
    assert check.find_files([]) == []


# ---------------------------------------------------------------- the selector

def test_down_moves_the_selection_then_the_window():
    l = lst(12)
    for want in [(2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 1), (9, 1), (9, 2), (9, 3), (9, 4)]:
        assert keys(l, DOWN) is False
        assert (l.sel, l.top) == want
    assert keys(l, DOWN) is False and (l.sel, l.top) == (9, 4)           # the file 12 is the last


def test_down_stops_at_the_last_file():
    l = lst(4)
    keys(l, DOWN, DOWN, DOWN)
    assert (l.sel, l.top) == (4, 1)
    keys(l, DOWN)
    assert (l.sel, l.top) == (4, 1)
    l = lst(1)
    keys(l, DOWN)
    assert (l.sel, l.top) == (1, 1)
    l = lst(9)
    keys(l, *[DOWN] * 12)
    assert (l.sel, l.top) == (9, 1)
    l = lst(10)
    keys(l, *[DOWN] * 12)
    assert (l.sel, l.top) == (9, 2)


def test_up_moves_the_selection_then_the_window():
    l = lst(12, 9, 4)
    for want in [(8, 4), (7, 4), (6, 4), (5, 4), (4, 4), (3, 4), (2, 4), (1, 4), (1, 3), (1, 2), (1, 1)]:
        keys(l, UP)
        assert (l.sel, l.top) == want
    keys(l, UP)
    assert (l.sel, l.top) == (1, 1)
    l = lst(4, 2, 1)
    keys(l, UP, UP)
    assert (l.sel, l.top) == (1, 1)
    l = lst(12, 1, 2)
    keys(l, UP)
    assert (l.sel, l.top) == (1, 1)


def test_the_page_keys():
    l = lst(20)
    keys(l, PGDN)
    assert (l.sel, l.top) == (1, 10)
    keys(l, PGDN)
    assert (l.sel, l.top) == (1, 12)
    keys(l, PGDN)
    assert (l.sel, l.top) == (9, 12)
    keys(l, PGDN)
    assert (l.sel, l.top) == (9, 12)
    keys(l, PGUP)
    assert (l.sel, l.top) == (9, 3)
    keys(l, PGUP)
    assert (l.sel, l.top) == (9, 1)
    keys(l, PGUP)
    assert (l.sel, l.top) == (1, 1)
    keys(l, PGUP)
    assert (l.sel, l.top) == (1, 1)


def test_the_page_keys_at_the_edges_of_the_window():
    assert move_of(1, 1, 18, PGDN) == (1, 10)               # top + 8 < 18 and top + 18 = 19 > 18: 18 - 9 + 1 = 10
    assert move_of(1, 1, 19, PGDN) == (1, 10)
    assert move_of(1, 1, 17, PGDN) == (1, 9)                # 17 - 8
    assert move_of(1, 1, 9, PGDN) == (9, 1)
    assert move_of(1, 1, 10, PGDN) == (1, 2)
    assert move_of(1, 1, 11, PGDN) == (1, 3)
    assert move_of(1, 1, 27, PGDN) == (1, 10)               # top + 18 = 19 <= 27
    assert move_of(1, 1, 28, PGDN) == (1, 10)
    assert move_of(5, 10, 27, PGDN) == (5, 19)              # 28 > 27: 27 - 8 = 19
    assert move_of(5, 9, 27, PGDN) == (5, 18)               # 27 > 27 is false: top + 9
    assert move_of(5, 10, 28, PGDN) == (5, 19)
    assert move_of(3, 5, 4, PGDN) == (4, 5)
    assert move_of(3, 5, 13, PGDN) == (9, 5)                # top + 8 = 13 >= 13
    assert move_of(3, 5, 14, PGDN) == (3, 6)                # 13 < 14, 5 + 18 > 14: 14 - 8
    assert move_of(5, 10, 12, PGUP) == (5, 1)               # top < 10
    assert move_of(5, 9, 12, PGUP) == (5, 1)
    assert move_of(5, 10, 40, PGUP) == (5, 1)               # 10 > 10 is false: top - 9 = 1
    assert move_of(5, 11, 40, PGUP) == (5, 2)
    assert move_of(5, 2, 40, PGUP) == (5, 1)
    assert move_of(5, 1, 40, PGUP) == (1, 1)
    assert move_of(5, 1, 3, PGUP) == (1, 1)


def move_of(sel, top, n, key):
    return check.move(sel, top, n, key)


def test_home_and_end():
    assert move_of(5, 7, 20, HOME) == (1, 1)
    assert move_of(5, 7, 20, END) == (9, 12)
    assert move_of(1, 1, 5, END) == (5, 1)
    assert move_of(1, 1, 9, END) == (9, 1)
    assert move_of(1, 1, 10, END) == (9, 2)
    assert move_of(1, 1, 1, END) == (1, 1)
    assert move_of(1, 1, 40, END) == (9, 32)
    assert move_of(1, 1, 8, END) == (8, 1)


def test_the_other_keys_change_nothing():
    for key in (0, 1, 3, 4, 7, 8, 13, 14, 15, 0xC9, 0xFF):
        assert move_of(3, 4, 20, key) == (3, 4)


def test_return_ends_the_list_and_no_other_key_does():
    l = lst(4, 2, 1)
    for key in (1, 5, 6, 7, 8, 9, 10, 11, 12, 13):
        assert l.press(key) is False
    l = lst(4)
    assert l.press(RETURN) is True and (l.sel, l.top) == (1, 1)
    l = lst(4, 3, 1)
    assert l.press(RETURN) is True and (l.sel, l.top) == (3, 1)


def test_the_choice_is_the_file_of_the_selected_row():
    l = check.SeasonList([(9, 1994), (9, 1995), (16, 1994), (25, 1994)])
    assert l.chosen() == (9, 1994)
    keys(l, DOWN)
    assert l.chosen() == (9, 1995)
    keys(l, DOWN, DOWN)
    assert l.chosen() == (25, 1994)
    keys(l, HOME)
    assert l.chosen() == (9, 1994)
    keys(l, END)
    assert l.chosen() == (25, 1994)
    l = check.SeasonList([(c, 2000) for c in range(12)])
    keys(l, END)
    assert l.chosen() == (11, 2000)
    keys(l, PGUP)
    assert l.chosen() == (8, 2000)


def test_the_list_keeps_forty_files_at_most():
    l = check.SeasonList([(c % 30, 1994) for c in range(50)])
    assert l.n == 40 and len(l.files) == 40
    keys(l, END)
    assert (l.sel, l.top) == (9, 32) and l.chosen() == (39 % 30, 1994)


def test_the_window_shows_nine_files_from_the_top():
    l = lst(12)
    assert len(l.window()) == 9 and l.window()[0] == (9, 1990) and l.window()[-1] == (9, 1998)
    keys(l, END)
    assert l.window()[0] == (9, 1993) and l.window()[-1] == (9, 2001) and len(l.window()) == 9
    assert len(lst(4).window()) == 4
    assert len(lst(9).window()) == 9
    assert lst(0).window() == []
    assert len(lst(10, 1, 2).window()) == 9
    assert len(lst(10, 1, 3).window()) == 8


def test_a_row_is_the_country_with_the_season_over_it():
    l = check.SeasonList([(9, 1994), (20, 1995), (2, 1906)])
    cells = l.row_text(0)
    assert ''.join(cells[26:44]) == ' ENGLAND  1993/94 '
    cells = l.row_text(1)
    assert ''.join(cells[26:44]) == ' THE NETHE1994/95 '        # the season is written over the 15 letters of the name
    assert ''.join(cells[26:44]).strip() == 'THE NETHE1994/95'
    cells = l.row_text(2)
    assert ''.join(cells[26:44]) == ' AUSTRIA  1905/06 '
    assert len(cells) == 80


# ---------------------------------------------------------------- the drawing

def test_the_first_screen_of_the_four_files():
    l = check.new_list()
    rows = check.screen(l)
    assert len(rows) == 25
    assert rows[13] == '                         ┌──────────────────┐'
    assert rows[14] == '                         │ ENGLAND  1993/94 │'
    assert rows[15] == '                         │ ENGLAND  1994/95 │  use ↓↑ to move'
    assert rows[16] == '                         │ ITALY    1993/94 │'
    assert rows[17] == '                         │ SCOTLAND 1993/94 │  hit ◄┘ to select'
    assert rows[18] == '                         │                  │  starting season'
    assert rows[23] == '                         └──────────────────┘'
    assert rows[24] == ''
    assert rows[0] == '' and rows[4].startswith('                       ▐▀▀▌')
    assert check.highlighted(l) == [[14, 'ENGLAND  1993/94']]
    keys(l, DOWN, DOWN)
    assert check.highlighted(l) == [[16, 'ITALY    1993/94']]
    assert check.screen(l) == rows


def test_the_screen_of_a_scrolled_list():
    l = lst(12)
    keys(l, END)
    rows = check.screen(l)
    assert rows[14].strip().startswith('│ ENGLAND  1992/93 │'[:3]) and '1992/93' in rows[14]
    assert '1991/92' not in ''.join(rows)
    assert '2000/01' in rows[22] and '1999/00' in rows[21]
    assert check.highlighted(l) == [[22, 'ENGLAND  2000/01']]
    l = lst(12, 5, 2)
    assert check.highlighted(l) == [[18, 'ENGLAND  1994/95']]


def test_a_bar_beyond_the_files_is_empty():
    l = lst(3, 5, 1)
    assert check.highlighted(l) == [[18, '']]


def test_the_stored_screen_is_the_box_and_the_help():
    rows = check.screen(lst(0))
    assert rows[13] == '                         ┌──────────────────┐'
    assert rows[15].endswith('use ↓↑ to move') and rows[17].endswith('hit ◄┘ to select') and rows[18].endswith('starting season')
    assert all(r == '' or r.startswith('                         ') for r in rows[13:24])


def test_the_list_screen_is_recognised():
    rows = check.screen(check.new_list())
    assert check.is_list(rows)
    assert not check.is_list(rows[:24])
    assert not check.is_list([r.replace('to select', 'to selec ') for r in rows])
    assert not check.is_list([r.replace('starting season', 'starting seaso ') for r in rows])
    assert not check.is_list([''] * 25)


def test_the_club_browser_is_recognised_and_read():
    sess = find_session('T44', 1)
    shown = [(p, st['text'].split('\n')) for p, st in sess[1] if check.browser(st['text'].split('\n'))]
    assert shown
    lines = shown[0][1]
    assert check.first_club(lines) == 'Manchester Utd'
    title, names = check.browser_list(lines)
    assert title == 'PREMIER LEAGUE' and names[:3] == ['Manchester Utd', 'Blackburn R', 'Newcastle Utd'] and len(names) == 16 and names[-1] == 'Manchester City'
    assert not check.browser(check.screen(check.new_list()))
    assert not check.browser(lines[:24])
    assert not check.browser([lines[0].replace('FIRST TEAM', 'LAST TEAM')] + lines[1:])
    assert not check.browser([lines[0].replace('┌─', '──', 1)] + lines[1:])


# ---------------------------------------------------------------- the committed sessions

def sessions():
    return check.T236.sessions()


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


def with_keys(sess, index, keys_):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1]['keys'] = keys_
    return [(folder, steps)]


def with_step(sess, index, **fields):
    folder, steps = sess
    steps = copy.deepcopy(steps)
    steps[index][1].update(fields)
    return [(folder, steps)]


def list_index(sess, n=0):
    return [i for i, (p, st) in enumerate(sess[1]) if check.is_list(st['text'].split('\n'))][n]


def files_cache():
    return check.league_files()


def test_the_committed_lists_are_the_models_drawings():
    counts, bad = check.invariants(sessions())
    assert bad == []
    assert counts == {'bars right': 9, 'browsers shown': 7, 'chosen ENGL-94.DAT': 1, 'chosen ENGL-95.DAT': 4, 'chosen ITAL-94.DAT': 1, 'chosen SCOT-94.DAT': 1,
                      'list screens': 9, 'lists': 7, 'screens drawn': 9, 'seasons not shown': 1, 'seasons shown': 6}


def test_the_counts_without_the_league_files():
    counts, bad = check.invariants(sessions())
    assert bad == []
    assert counts['lists'] == 7 and counts['list screens'] == 9 and counts['screens drawn'] == 9 and counts['bars right'] == 9
    assert counts['browsers shown'] == 7 and counts['seasons shown'] == 6 and counts['seasons not shown'] == 1
    assert 'browsers of the file' not in counts
    assert counts['chosen ENGL-95.DAT'] == 4 and counts['chosen ENGL-94.DAT'] == 1 and counts['chosen ITAL-94.DAT'] == 1 and counts['chosen SCOT-94.DAT'] == 1


def test_a_changed_row_of_a_list_screen_is_refused():
    sess = find_session('T44', 1)
    i = list_index(sess)
    for old, new in (('ENGLAND  1993/94', 'ENGLAND  1993/95'), ('ENGLAND  1994/95', 'ENGLAND  1994/94'), ('ITALY    1993/94', 'ITALY   1993/94'), ('SCOTLAND 1993/94', 'SCOTLAND 1993/94 '.replace('SCOT', 'SCOR')),
                     ('use ↓↑ to move', 'use ↑↓ to move'), ('starting season', 'starting seasons')):
        changed = with_text(sess, i, lambda t, old=old, new=new: t.replace(old, new))
        assert check.invariants(changed)[1], old


def test_a_changed_bar_is_refused():
    sess = find_session('T44', 1)
    i = list_index(sess)
    st = sess[1][i][1]
    assert st['highlighted'] == [[14, 'ENGLAND  1993/94']]
    for hl in ([[15, 'ENGLAND  1993/94']], [[14, 'ENGLAND  1994/95']], [[14, 'ENGLAND  1993/94'], [15, 'ENGLAND  1994/95']], [], [[14, 'ENGLAND  1993/94 ']], [[13, 'ENGLAND  1993/94']]):
        assert check.invariants(with_step(sess, i, highlighted=hl))[1], hl
    assert check.invariants(with_step(sess, i, highlighted=[[14, 'ENGLAND  1993/94']]))[1] == []


def test_the_keys_of_the_steps_after_the_list_move_the_selection():
    sess = find_session('T44', 2)
    after = list_index(sess) + 1
    assert sess[1][after][1]['keys'] == ['Down', 'Down', 'Return']
    assert check.invariants([sess])[1] == []
    # the season shown (1993/94) is the year 1994 of three of the four files: only the file of 1995 contradicts it without the league files
    for keys_, year_ok in ((['Return'], True), (['Down', 'Return'], False), (['Down', 'Down', 'Down', 'Return'], True), (['Down', 'Up', 'Return'], True), (['End', 'Return'], True),
                           (['Home', 'Down', 'Down', 'Return'], True), (['Down', 'Down', 'Down', 'Down', 'Return'], True), (['Next', 'Return'], True), (['Down', 'Down', 'Up', 'Return'], False)):
        changed = with_keys(sess, after, keys_)
        counts, bad = check.invariants(changed)
        assert (bad == []) == year_ok, keys_
        if HAVE_LEAGUES:
            bad = check.invariants(changed, files_cache())[1]
            assert (bad == []) == (keys_ in (['Home', 'Down', 'Down', 'Return'],)), keys_
    changed = with_keys(sess, after, ['Down', 'Down'])
    assert check.invariants(changed)[1]


def test_the_escape_key_leaves_the_list_as_it_is():
    sess = find_session('T42', 2)
    first = list_index(sess)
    assert [sess[1][first + k][1]['keys'] for k in (1, 2, 3)] == [['Escape'], ['Down'], ['Return']]
    assert check.invariants([sess])[1] == []
    assert check.invariants(with_keys(sess, first + 1, ['Down']))[1]
    assert check.invariants(with_keys(sess, first + 1, ['Up']))[1] == []
    assert check.invariants(with_keys(sess, first + 1, ['Left']))[1] == []
    assert check.invariants(with_keys(sess, first + 1, ['Home']))[1] == []
    assert check.invariants(with_keys(sess, first + 1, ['Prior']))[1] == []
    assert check.invariants(with_keys(sess, first + 1, ['Next']))[1]
    assert check.invariants(with_keys(sess, first + 1, ['Return']))[1]


def test_a_list_that_never_ends_is_refused():
    sess = find_session('T44', 1)
    after = list_index(sess) + 1
    changed = with_keys(sess, after, ['Down'])
    assert check.invariants(changed)[1]
    changed = with_keys(sess, after, [])
    assert check.invariants(changed)[1]


def test_the_season_after_the_choice_must_be_the_chosen_files():
    sess = find_session('T42', 3)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'SEASON' in st['text'])
    assert '1994/95' in sess[1][first][1]['text']
    changed = with_text(sess, first, lambda t: t.replace('1994/95', '1993/94'))
    assert check.invariants(changed)[1]
    changed = with_text(sess, first, lambda t: t.replace('1994/95', '1994/96'))
    assert check.invariants(changed)[1]
    sess = find_session('T44', 1)
    first = min(i for i, (p, st) in enumerate(sess[1]) if 'SEASON' in st['text'])
    changed = with_text(sess, first, lambda t: t.replace('1993/94', '1994/95'))
    assert check.invariants(changed)[1]


def test_a_session_that_never_shows_the_season_or_the_browser_is_counted_not_refused():
    sess = find_session('T42', 2)
    counts, bad = check.invariants([sess])
    assert bad == [] and counts['seasons not shown'] == 1 and counts.get('seasons shown', 0) == 0
    folder, steps = find_session('T44', 1)
    steps = [(p, st) for p, st in steps if not check.browser(st['text'].split('\n'))]
    counts, bad = check.invariants([(folder, steps)])
    assert bad == [] and counts['browsers not shown'] == 1 and counts.get('browsers shown', 0) == 0


def test_the_first_club_of_the_browser_must_head_the_list():
    sess = find_session('T44', 1)
    shown = [i for i, (p, st) in enumerate(sess[1]) if check.browser(st['text'].split('\n'))][0]
    changed = with_text(sess, shown, lambda t: t.replace('┌─Manchester Utd-─', '┌─Blackburn R----─', 1))
    assert check.invariants(changed)[1]
    changed = with_text(sess, shown, lambda t: t.replace('│ Manchester Utd- │', '│ Blackburn R---- │', 1).replace('│ Blackburn R---- │ │ energy', '│ Manchester Utd- │ │ energy', 1))
    assert check.invariants(changed)[1]


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_clubs_after_the_choice_are_the_chosen_files():
    files_ = files_cache()
    counts, bad = check.invariants(sessions(), files_)
    assert bad == [] and counts['browsers of the file'] == 7
    sess = find_session('T44', 2)
    shown = [i for i, (p, st) in enumerate(sess[1]) if check.browser(st['text'].split('\n'))][0]
    for old, new in (('SERIE A', 'PREMIER LEAGUE'), ('AC Milan-------', 'Manchester Utd-'), ('│ Juventus------- │', '│ Arsenal-------- │')):
        changed = with_text(sess, shown, lambda t, old=old, new=new: t.replace(old, new, 1))
        assert check.invariants(changed, files_)[1], old
    assert check.invariants([sess], files_)[1] == []
    sess = find_session('T44', 3)
    shown = [i for i, (p, st) in enumerate(sess[1]) if check.browser(st['text'].split('\n'))][0]
    changed = with_text(sess, shown, lambda t: t.replace('│ Celtic--------- │', '│ Juventus------- │', 1))
    assert check.invariants(changed, files_)[1]


def test_the_league_files_are_checked_against_made_up_files():
    files_ = [('ENGL-94.DAT', (9, 1994), 'PREMIER LEAGUE', {'Manchester Utd', 'Blackburn R', 'Newcastle Utd', 'Arsenal', 'Leeds Utd', 'Wimbledon', 'Sheffield Wed', 'Liverpool', 'Q.P.R', 'Aston Villa',
                                                              'Coventry City', 'Norwich City', 'West Ham Utd', 'Chelsea', 'Tottenham H', 'Manchester City'}),
              ('ENGL-95.DAT', (9, 1995), 'PREMIER LEAGUE', set()), ('ITAL-94.DAT', (16, 1994), 'SERIE A', set()), ('SCOT-94.DAT', (25, 1994), 'PREMIER LEAGUE', set())]
    counts, bad = check.invariants([find_session('T44', 1)], files_)
    assert bad == [] and counts['browsers of the file'] == 1
    counts, bad = check.invariants([find_session('T44', 1)], [files_[0][:3] + (files_[0][3] - {'Arsenal'},)] + files_[1:])
    assert bad
    counts, bad = check.invariants([find_session('T44', 1)], [files_[0][:2] + ('SERIE A', files_[0][3])] + files_[1:])
    assert bad


def test_the_header_counts():
    ok = [(n, (c, y), 't', set()) for n, c, y in check.FILES]
    assert check.header_counts(ok) == ({'files': 4, 'headers right': 4}, [])
    for k, (n, c, y) in enumerate(check.FILES):
        for hd in ((c + 1, y), (c, y + 1)):
            bad_files = list(ok)
            bad_files[k] = (n, hd, 't', set())
            assert check.header_counts(bad_files)[1], (n, hd)
    renamed = list(ok)
    renamed[0] = ('ENGL-9X.DAT', (9, 1994), 't', set())
    assert check.header_counts(renamed)[1]
    assert check.header_counts(ok[:3])[1]
    assert check.header_counts(ok[::-1])[1]
    assert check.header_counts(ok + [('ZZZZ-99.DAT', (1, 1999), 't', set())])[1]


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_league_files_of_the_cache():
    files_ = files_cache()
    assert [f[0] for f in files_] == ['ENGL-94.DAT', 'ENGL-95.DAT', 'ITAL-94.DAT', 'SCOT-94.DAT']
    assert [f[1] for f in files_] == [(9, 1994), (9, 1995), (16, 1994), (25, 1994)]
    assert [f[2] for f in files_] == ['PREMIER LEAGUE', 'PREMIER LEAGUE', 'SERIE A', 'PREMIER LEAGUE']
    assert [len(f[3]) for f in files_] == [79, 79, 79, 79]
    assert 'Manchester Utd' in files_[0][3] and 'AC Milan' in files_[2][3] and 'Rangers' in files_[3][3]
    assert 'Rangers' not in files_[0][3] and 'AC Milan' not in files_[3][3]
    assert check.header_counts(files_) == ({'files': 4, 'headers right': 4}, [])


def fake_league(country=9, year=1994, own=(1, 176), top='XYZ'):
    data = bytearray(30000)
    data[0] = country
    data[1:3] = year.to_bytes(2, 'little')
    data[22] = len(top)
    data[23:23 + len(top)] = top.encode()
    for k in range(1, 177):
        name = f'C{k}'.encode()
        at = 118 + 16 * (k - 1)
        data[at] = len(name)
        data[at + 1:at + 1 + len(name)] = name
        data[2934 + k - 1] = country if k in own else country + 1
    data[2933] = country        # the byte before the first club's number
    data[3110] = country        # the byte after the last
    return bytes(data)


def test_the_league_files_are_read_from_the_cache(monkeypatch, tmp_path):
    folder = tmp_path / '.cache/One-Nil96'
    folder.mkdir(parents=True)
    (folder / 'B-95.DAT').write_bytes(fake_league(16, 1995, own=(2, 3, 175), top='SERIE A'))
    (folder / 'A-94.DAT').write_bytes(fake_league())
    (folder / 'A.TXT').write_bytes(b'x')
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    got = check.league_files()
    assert [g[0] for g in got] == ['A-94.DAT', 'B-95.DAT']
    assert got[0][1:] == ((9, 1994), 'XYZ', {'C1', 'C176'})
    assert got[1][1:] == ((16, 1995), 'SERIE A', {'C2', 'C3', 'C175'})
    (folder / 'C-94.DAT').write_bytes(fake_league(25, 1994, own=tuple(range(1, 177)), top=''))
    got = check.league_files()
    assert got[2][1:3] == ((25, 1994), '') and len(got[2][3]) == 176 and 'C1' in got[2][3] and 'C176' in got[2][3]


def test_a_bar_on_the_row_after_the_last_file_is_empty():
    assert check.highlighted(lst(3, 4, 1)) == [[17, '']]
    assert check.highlighted(lst(3, 3, 1)) == [[16, 'ENGLAND  1991/92']]
    assert check.highlighted(lst(9, 9, 1)) == [[22, 'ENGLAND  1997/98']]


def test_an_empty_name_in_the_table(monkeypatch):
    patched = dict(check.DS)
    patched[check.COUNTRY_AT + check.COUNTRY_SIZE * 40] = 0
    monkeypatch.setattr(check, 'DS', patched)
    assert check.country_name(40) == ''
    assert check.file_name(40, 1994) == '-----94.DAT'


def test_the_header_check_needs_both_the_row_and_the_name(monkeypatch):
    monkeypatch.setattr(check, 'FILES', (('ENGL-94.DAT', 9, 1994),))
    assert check.header_counts([('ENGL-94.DAT', (9, 1994), 't', set())])[1] == []
    assert check.header_counts([('ENGL-94.DAT', (9, 2094), 't', set())])[1]         # the name is the same, the header is not the row
    monkeypatch.setattr(check, 'FILES', (('ENGL-XX.DAT', 9, 1994),))
    assert check.header_counts([('ENGL-XX.DAT', (9, 1994), 't', set())])[1]          # the header is the row, the name is not the one 013C builds


def test_no_league_files_without_the_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    assert check.league_files() == []
    (tmp_path / '.cache/One-Nil96').mkdir(parents=True)
    assert check.league_files() == []


# ---------------------------------------------------------------- the record and the command

@pytest.mark.skipif(not REC.exists(), reason='the record is not committed')
def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T237'
    counts, _ = check.invariants(sessions())
    assert rec['counts'] == counts
    assert rec['headers'] == {'browsers of the file': 7, 'files': 4, 'headers right': 4}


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
    assert 'T237 listing ok: 1106 cited instructions, 8 data lines, the 5 tables' in out
    assert "'list screens': 9" in out


def test_a_record_is_never_overwritten(monkeypatch, capsys):
    code, _ = run_main(monkeypatch, capsys, '--record')
    assert code is not None and ('exists' in str(code) or 'needs' in str(code))


def test_the_check_command_refuses_a_changed_cited_text(monkeypatch, capsys):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + 'x')])
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T237 FAILED (listing or tables)' in str(code)


def test_the_check_command_refuses_a_contradicting_screen(monkeypatch, capsys):
    sess = find_session('T44', 1)
    i = list_index(sess)
    changed = with_text(sess, i, lambda t: t.replace('ITALY', 'SPAIN'))
    monkeypatch.setattr(check.T236, 'sessions', lambda: changed)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T237 FAILED: the committed screens contradict the rules' in str(code)


@pytest.mark.skipif(not HAVE_LEAGUES, reason='the league files are private')
def test_the_check_command_refuses_a_file_that_contradicts_its_row(monkeypatch, capsys):
    real = check.league_files()
    bad = [(real[0][0], (9, 1993), real[0][2], real[0][3])] + real[1:]
    monkeypatch.setattr(check, 'league_files', lambda: bad)
    code, _ = run_main(monkeypatch, capsys, '--check')
    assert 'T237 FAILED' in str(code)
