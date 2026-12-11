"""T235 (F232): the club's HISTORY + STATS screen: the cited listing, the tables, the constants, the drawing, the reading of a screen, the raising of the history record by the squad, the survey and the record."""
import importlib.util
import json
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t235_check", ROOT / "runs/T235/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T235/screen-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists() and (ROOT / '.cache/One-Nil96/ENGL-95.DAT').exists()
View = check.View
NAMES = ('SUPER LEAGUE', 'PREMIER LEAGUE', 'DIVISION ONE', 'DIVISION TWO', 'DIVISION THREE')


def nz(counts):
    return {k: v for k, v in counts.items() if v}


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 586


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert sorted(check.TABLE_SHAS) == [(0x356, 4), (0x6322, 35), (0x72DE, 1031)]
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_columns_of_the_tables_are_the_constants():
    assert [check.DS[0x356 + i] for i in range(4)] == [74, 69, 51, 57]
    assert check.CUP_COLS == (74, 69) and check.FORM_COLS == (51, 57)


def test_the_constants_of_the_routine():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.HISTORY_AT, check.HISTORY_SIZE, check.DIVISIONS, check.NAMES_AT) == (25, 80, 'DCC0', 46, 5, 6)
    assert (check.TITLES, check.CUPS, check.POINTS, check.GOALS, check.FORM, check.WIN, check.DEFEAT) == (0, 5, 9, 0xA, 0xC, 0x14, 0x18)
    assert check.RECORDS == (0x1C, 0x22, 0x28)
    assert (check.TITLE_ROW, check.TITLE_NAME_COL, check.TITLE_END_COL) == (4, 26, 46)
    assert (check.CUP_ROWS, check.POINTS_ROW, check.GOALS_ROW, check.BEST_COL, check.FORM_ROW) == ((3, 4), 11, 12, 51, 13)
    assert (check.CLUB_ROW, check.CLUB_COL, check.HISTORY_ROWS, check.HISTORY_COL, check.SCORE_COL) == (14, 63, (7, 10), 61, 56)
    assert (check.PLAYER_ROWS, check.PLAYER_NAME_COL, check.PLAYER_NAME_LAST, check.PLAYER_VALUE_COL) == ((19, 20, 21), 49, 61, 66)
    assert (check.SURNAME, check.FIELD, check.FIRST_LIST, check.WIDTH, check.HUMAN_LISTS, check.SQUAD_SLOTS) == (10, 15, 22, 3, (0x58, 0x80), 20)
    assert check.CLUB_RECORD == 62
    assert check.BLOCKS == {'history': 146351, 'clubs': 90186, 'players8': 3, 'players15': 31371, 'initials': 171652, 'game': 144042, 'humans': 144577}
    assert check.GLYPHS == {0x1B: '←', 0x1A: '→'}
    assert check.View._fields == ('names', 'club', 'titles', 'cups', 'points', 'goals', 'form', 'win', 'defeat', 'players')


# ---------------------------------------------------------------- the frame and the drawing

def row(lines, r):
    return lines[r - 1]


def cells(lines, r, first, last):
    return check.T234.cells(row(lines, r), first, last)


FULL = View(NAMES, 'Everton', (3, 0, 12, 0, 100), (1, 2, 3, 4), 123, 456, (5, 6, 7, 8, 9, 10, 11, 12), ('Wolves', 0x31), ('Leeds Utd', 0x02),
            (('A Cole', 7), ('B Mimms', 125), ('C Sutton', 204)))
EMPTY = View(NAMES, 'Everton', (0,) * 5, (0,) * 4, 0, 0, (0,) * 8, None, None, (None, None, None))


def test_the_frame_is_the_two_stored_screens():
    lines = check.frame().lines()
    assert len(lines) == 25
    assert lines[0] == ' ' * 21 + '┌' + '─' * 57 + '┐'
    assert lines[15].endswith('HISTORY + STATS ││') and lines[24].rstrip() == ' ' * 71 + 'Esc-exit'
    assert row(lines, 7)[56] == 'v' and row(lines, 10)[56] == 'v'
    assert check.stored(0x72DE) != check.stored(0x6322)


def test_the_frame_is_what_the_stored_screens_do_not_blank():
    cv = check.frame()
    over = check.T221.Canvas(check.stored(0x72DE))
    assert cv.lines()[24].rstrip() == ' ' * 71 + 'Esc-exit' and over.lines()[24].strip() == ''
    assert [a for a, b in zip(cv.lines(), over.lines()) if a != b] == [cv.lines()[24]]


def test_the_titles_stand_at_the_column_26_and_end_on_the_column_46():
    lines = check.draw(FULL)
    for i, (name, n) in enumerate(zip(NAMES, FULL.titles)):
        assert cells(lines, 4 + i, 26, 25 + len(name)) == name
        assert cells(lines, 4 + i, 44, 46).strip() == str(n)
        assert cells(lines, 4 + i, 26 + len(name), 42).strip() == ''
    assert row(check.draw(EMPTY), 4)[24] == ' ' and row(check.draw(EMPTY), 5)[24] == '*'


def test_the_cups_the_wins_in_the_column_69_and_the_rest_in_the_column_74():
    lines = check.draw(FULL)
    assert [cells(lines, 3, 72, 75).strip(), cells(lines, 3, 67, 70).strip()] == ['1', '2']
    assert [cells(lines, 4, 72, 75).strip(), cells(lines, 4, 67, 70).strip()] == ['3', '4']
    assert row(lines, 3)[73] == '1' and row(lines, 3)[68] == '2' and row(lines, 4)[73] == '3' and row(lines, 4)[68] == '4'


def test_the_points_the_goals_and_the_form():
    lines = check.draw(FULL)
    assert cells(lines, 11, 49, 51) == '123' and cells(lines, 12, 49, 51) == '456'
    for k in range(4):
        assert cells(lines, 13 + k, 50, 51).strip() == str(FULL.form[2 * k]) and cells(lines, 13 + k, 56, 57).strip() == str(FULL.form[2 * k + 1])
    assert row(lines, 11)[51] == ' ' and row(lines, 12)[51] == ' ' and row(lines, 13)[57] == ' ' and row(lines, 13)[51] == ' ' and row(lines, 13)[52] == '│'


def test_the_club_field_is_the_dashes_with_the_name_over_them():
    assert cells(check.draw(FULL), 14, 63, 77) == 'Everton--------'
    assert cells(check.draw(FULL), 14, 62, 62) == ' ' and cells(check.draw(FULL), 14, 78, 78) == ' '


def test_a_record_win_or_defeat_has_the_low_nibble_before_the_v_and_the_high_nibble_after():
    lines = check.draw(FULL)
    assert (row(lines, 7)[55], row(lines, 7)[56], row(lines, 7)[57]) == ('1', 'v', '3')
    assert cells(lines, 7, 61, 75) == 'Wolves---------'
    assert (row(lines, 10)[55], row(lines, 10)[56], row(lines, 10)[57]) == ('2', 'v', '0')
    assert cells(lines, 10, 61, 75) == 'Leeds Utd------'
    assert cells(check.draw(EMPTY), 7, 55, 76).strip() == 'v' and cells(check.draw(EMPTY), 10, 55, 76).strip() == 'v'


def test_the_two_nibbles_of_a_score_take_two_digits_each():
    lines = check.draw(FULL._replace(win=('Wolves', 0xFA)))
    assert (row(lines, 7)[53], row(lines, 7)[54], row(lines, 7)[55], row(lines, 7)[56], row(lines, 7)[57], row(lines, 7)[58]) == ('│', '1', '0', 'v', '1', '5')


def test_the_players_the_name_at_the_column_49_and_the_value_ending_on_the_column_66():
    lines = check.draw(FULL)
    for r, (name, n) in zip((19, 20, 21), FULL.players):
        assert cells(lines, r, 49, 48 + len(name)) == name and cells(lines, r, 49 + len(name), 61).strip() == ''
        assert cells(lines, r, 64, 66).strip() == str(n) and row(lines, r)[61] == '│'
    blank = check.draw(EMPTY)
    assert [cells(blank, r, 49, 61).strip() + cells(blank, r, 63, 67).strip() for r in (19, 20, 21)] == ['', '', '']


def test_region_is_the_columns_22_to_80_without_the_blanks_at_the_end():
    assert check.region(['a' * 25, 'b' * 21, '']) == ['a' * 4, '', '']
    assert check.region([' ' * 21 + 'x   ']) == ['x']
    assert len(check.region(check.draw(FULL))) == 25


# ---------------------------------------------------------------- the reading

def screen(view):
    return '\n'.join(check.draw(view))


def test_a_drawn_view_is_read_back_and_drawn_exactly():
    for view in (FULL, EMPTY, FULL._replace(win=('Wolves', 0xFA), defeat=('Leeds Utd', 0x00))):
        assert check.read(screen(view)) == view
        assert check.drawn_exactly(screen(view))


def test_the_browsers_left_list_is_not_read_or_compared():
    lines = check.draw(FULL)
    lines[3] = 'x' * 21 + lines[3][21:]
    lines[24] = 'press any key'.ljust(21) + lines[24][21:]
    assert check.read('\n'.join(lines)) == FULL and check.drawn_exactly('\n'.join(lines))


def test_a_cell_the_routine_does_not_draw_there_is_refused():
    lines = check.draw(FULL)
    for r, c in ((1, 30), (4, 43), (4, 50), (7, 54), (12, 60), (14, 62), (14, 78), (19, 62), (22, 40), (25, 75)):
        bad = [l for l in lines]
        bad[r - 1] = bad[r - 1][:c - 1] + 'x' + bad[r - 1][c:]
        assert not check.drawn_exactly('\n'.join(bad)), (r, c)


def test_a_screen_of_the_wrong_length_is_not_read():
    assert check.read('\n'.join(check.draw(FULL)[:24])) is None
    assert check.read('\n'.join(check.draw(FULL) + [''])) is None
    assert not check.drawn_exactly('abc')


def test_a_number_is_read_from_its_last_cell_and_the_two_before():
    line = ' ' * 40 + '  12 '
    assert check.number(line, 44) == 12 and check.number(line, 43) == 1 and check.number(line, 46) == 2
    assert check.number(' ' * 40 + ' 1x', 43) is None and check.number('', 10) is None and check.number('     123', 8) == 123 and check.number('    1234', 8) == 234


def test_a_title_or_a_cup_or_a_form_cell_that_is_not_a_number_is_not_read():
    for r, c in ((4, 46), (3, 74), (3, 69), (4, 69), (11, 51), (12, 51), (13, 51), (16, 57)):
        lines = check.draw(FULL)
        lines[r - 1] = lines[r - 1][:c - 1] + 'x' + lines[r - 1][c:]
        assert check.read('\n'.join(lines)) is None, (r, c)


def test_a_history_row_is_read_as_a_club_and_a_score_byte():
    line = lambda r, v: check.draw(v)[r - 1]
    assert check.read_history(line(7, FULL)) == ('Wolves', 0x31) and check.read_history(line(10, FULL)) == ('Leeds Utd', 0x02)
    assert check.read_history(line(7, EMPTY)) is None
    assert check.read_history(line(7, FULL._replace(win=('Wolves', 0xFF)))) == ('Wolves', 0xFF)
    full = line(7, FULL)
    assert check.read_history(full[:60] + ' ' * 15 + full[75:]) is False
    assert check.read_history(full[:54] + '  ' + full[56:]) is False and check.read_history(full[:57] + '  ' + full[59:]) is False
    assert check.read_history(full[:54] + '16' + full[56:]) is False and check.read_history(full[:57] + '16' + full[59:]) is False
    assert check.read_history(full[:54] + '15' + full[56:]) == ('Wolves', 0x3F)
    lone = line(7, EMPTY)
    assert check.read_history(lone[:60] + 'Wolves' + lone[66:]) is False


def test_a_player_row_is_read_as_a_text_and_a_number():
    line = lambda v, i=0: check.draw(v)[19 + i - 1]
    assert check.read_player(line(FULL)) == ('A Cole', 7) and check.read_player(line(FULL, 2)) == ('C Sutton', 204)
    assert check.read_player(line(EMPTY)) is None
    full = line(FULL)
    assert check.read_player(full[:48] + ' ' * 13 + full[61:]) is False
    assert check.read_player(full[:63] + '   ' + full[66:]) is False
    assert check.read_player(line(EMPTY)[:63] + '  7' + line(EMPTY)[66:]) is False
    assert check.read_player(line(EMPTY)[:48] + 'Z' + line(EMPTY)[49:]) is False


def test_a_row_with_a_value_the_routine_does_not_write_is_not_read():
    lines = check.draw(FULL)
    lines[18] = lines[18][:63] + '   ' + lines[18][66:]
    assert check.read('\n'.join(lines)) is None


# ---------------------------------------------------------------- the committed screens

def test_the_committed_history_screens_are_three_and_each_is_drawn_exactly():
    screens = check.corpus_screens()
    assert len(screens) == 3 and sum(n for _, n in screens.values()) == 3
    assert all(check.drawn_exactly(t) for t in screens)
    assert sorted(f for f, _ in screens.values()) == [f'runs/T53/session-r0001/step-{n:04d}.json' for n in (18, 19, 20)]


def test_the_committed_screens_show_empty_histories_and_players():
    views = [check.read(t) for t in check.corpus_screens()]
    assert sorted((v.club, v.players[1], v.players[2]) for v in views) == [('Aston Villa', ('D Atkinson', 57), ('P McGrath', 184)), ('Blackburn R', ('A Shearer', 33), ('N Marker', 111)),
                                                                           ('Manchester Utd', ('B McLair', 121), ('B McLair', 204))]
    assert all(v.players[0] is None and v.win is None and v.defeat is None and v.titles == (0,) * 5 and v.form == (0,) * 8 for v in views)
    assert all(v.names == NAMES for v in views)


def test_the_counts_of_the_committed_screens_and_their_failures():
    counts, bad = check.invariants(check.corpus_screens())
    assert bad == [] and counts == {'screens': 3, 'records': 3, 'season row blank': 3, 'total row shown': 3, 'games row shown': 3, 'record win and defeat blank': 3,
                                    'titles, cups and form all 0': 3}
    broken = {screen(FULL)[:200] + 'x' + screen(FULL)[201:]: ['f.json', 1]}
    assert check.invariants(broken)[1] == ['f.json']
    both = {screen(FULL): ['a', 2], screen(EMPTY): ['b', 1]}
    counts, bad = check.invariants(both)
    assert bad == [] and counts == {'screens': 2, 'records': 3, 'total row shown': 1, 'games row shown': 1, 'record win and defeat blank': 1, 'titles, cups and form all 0': 1, 'season row blank': 1}


# ---------------------------------------------------------------- a synthetic saved game

class League:
    """A league file as far as the model reads it: the division names, the club names and the surnames."""
    def __init__(self):
        self.data = bytes(6) + b''.join(bytes([len(n)]) + n.encode().ljust(15, b'\0') for n in NAMES + ('SIX', 'SEVEN'))
        self.clubs = {5: 'Everton', 7: 'Wolves', 9: 'Leeds Utd'}

    def club_name(self, club):
        return self.clubs.get(club, f'Club {club}')

    def surname(self, pid):
        return {20: 'Cole', 21: 'Mimms', 22: 'Sutton', 23: 'Flowers', 24: 'Extraordinary'}.get(pid, f'P{pid}')


def blank_image():
    save = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(save)
    save.loader.exec_module(mod)
    return bytearray(mod.SIZE)


def set_squad(img, club, ids, at=None):
    base = check.BLOCKS['clubs'] + 62 * (club - 1) if at is None else at
    for k, pid in enumerate(ids):
        img[base + 2 * k:base + 2 * k + 2] = struct.pack('<H', pid)


def set_player(img, pid, position, games, goals, season, initial='A'):
    img[check.BLOCKS['players8'] + 8 * pid + 7] = position
    w15 = check.BLOCKS['players15'] + 15 * pid
    img[w15:w15 + 4] = struct.pack('<HH', games, goals)
    img[w15 + 5] = season
    img[check.BLOCKS['initials'] + pid] = ord(initial)


def set_record(img, club, **fields):
    at = check.BLOCKS['history'] + 46 * (club - 1)
    for off, value in fields.items():
        data = value if isinstance(value, (bytes, bytearray)) else bytes([value])
        img[at + int(off[1:], 16):at + int(off[1:], 16) + len(data)] = data


def humans(img, first, second=0):
    img[check.BLOCKS['humans']:check.BLOCKS['humans'] + 2] = bytes([first, second])


def squad_game():
    """Club 5: a goalkeeper with 200 games and 300 'goals', three players; club 7 holds the record of a player of club 5."""
    img = blank_image()
    set_squad(img, 5, [20, 21, 22, 23])
    set_player(img, 20, 3, 50, 12, 4, 'A')
    set_player(img, 21, 2, 60, 12, 6, 'B')
    set_player(img, 22, 4, 40, 9, 6, 'C')
    set_player(img, 23, 0, 200, 300, 9, 'D')
    return img


def entries(rec):
    return [(struct.unpack_from('<HH', rec, at), rec[at + 4], rec[at + 5]) for at in check.RECORDS]


def test_the_history_record_is_46_bytes_and_the_squad_is_20_slots_without_the_empty_ones():
    img = squad_game()
    assert len(check.history_record(img, 5)) == 46 and len(check.history_record(img, 176)) == 46
    img[check.BLOCKS['history'] + 46 * 4 + 5] = 7
    img[check.BLOCKS['history'] + 46 * 5 + 5] = 9
    assert check.history_record(img, 5)[5] == 7 and check.history_record(img, 6)[5] == 9 and check.history_record(img, 4)[5] == 0
    assert check.squad(img, 5) == [20, 21, 22, 23] and check.squad(img, 6) == []
    set_squad(img, 5, [0, 20, 0, 21])
    assert check.squad(img, 5) == [20, 21]
    set_squad(img, 8, list(range(100, 121)))
    assert check.squad(img, 8) == list(range(100, 120))
    set_squad(img, 176, [30])
    assert check.squad(img, 176) == [30] and check.squad(img, 175) == []


def test_a_human_club_is_either_of_the_two_clubs_of_the_managers():
    img = blank_image()
    humans(img, 130, 11)
    assert [check.is_human(img, c) for c in (130, 11, 12, 0)] == [True, True, False, False]
    humans(img, 0, 11)
    assert check.is_human(img, 11) and not check.is_human(img, 130) and check.is_human(img, 0)


def test_the_second_squad_of_a_human_club_is_the_list_of_its_manager():
    img = blank_image()
    humans(img, 5, 7)
    game = check.BLOCKS['game']
    set_squad(img, 0, [40, 41], at=game + 0x58)
    set_squad(img, 0, [50, 0, 52], at=game + 0x80)
    assert check.second_squad(img, 5) == [40, 41] and check.second_squad(img, 7) == [50, 52] and check.second_squad(img, 6) == []
    humans(img, 7, 5)
    assert check.second_squad(img, 7) == [40, 41] and check.second_squad(img, 5) == [50, 52]
    set_squad(img, 0, list(range(60, 81)), at=game + 0x58)
    assert check.second_squad(img, 7) == list(range(60, 80))


def test_an_entry_is_written_with_the_id_the_value_the_initial_and_the_position():
    img = squad_game()
    rec = bytearray(46)
    check.put(rec, 0x22, img, 21, 777)
    assert bytes(rec[0x22:0x28]) == struct.pack('<HH', 21, 777) + b'B' + bytes([2]) and not any(rec[:0x22]) and not any(rec[0x28:])


def test_the_squad_raises_the_three_records_and_a_goalkeeper_only_the_games():
    img = squad_game()
    rec = bytearray(46)
    for pid in (20, 21, 22, 23):
        check.offer(rec, img, pid)
    games, goals, season = entries(rec)[2], entries(rec)[1], entries(rec)[0]
    assert games == ((23, 200), ord('D'), 0) and goals == ((20, 12), ord('A'), 3) and season == ((21, 6), ord('B'), 2)
    keeper = bytearray(46)
    check.offer(keeper, img, 23)
    assert entries(keeper) == [((0, 0), 0, 0), ((0, 0), 0, 0), ((23, 200), ord('D'), 0)]
    allowed = bytearray(46)
    check.offer(allowed, img, 23, keepers=True)
    assert entries(allowed) == [((23, 9), ord('D'), 0), ((23, 300), ord('D'), 0), ((23, 200), ord('D'), 0)]


def test_a_value_takes_an_entry_only_when_it_is_above_and_the_first_of_equal_values_stays():
    img = squad_game()
    rec = bytearray(46)
    for pid in (20, 21):
        check.offer(rec, img, pid)
    assert entries(rec)[1][0] == (20, 12) and entries(rec)[0][0] == (21, 6) and entries(rec)[2][0] == (21, 60)
    loose = bytearray(46)
    for pid in (20, 21):
        check.offer(loose, img, pid, strict=False)
    assert entries(loose)[1][0] == (21, 12)
    set_record(img, 5, **{'x22': struct.pack('<HH', 50, 12) + b'Z' + bytes([4])})
    stored = check.history_record(img, 5)
    check.offer(stored, img, 20)
    assert entries(stored)[1][0] == (50, 12)
    stored = check.history_record(img, 5)
    check.offer(stored, img, 20, strict=False)
    assert entries(stored)[1][0] == (20, 12)


def test_the_stored_record_is_kept_when_it_is_higher():
    img = squad_game()
    set_record(img, 5, **{'x28': struct.pack('<HH', 99, 500) + b'Q' + bytes([3])})
    rec = check.history_record(img, 5)
    check.offer(rec, img, 23)
    assert entries(rec)[2] == ((99, 500), ord('Q'), 3)


def test_the_games_and_the_goals_can_be_exchanged_as_a_control():
    img = squad_game()
    rec = bytearray(46)
    check.offer(rec, img, 22, swap=True)
    assert entries(rec)[2][0] == (22, 9) and entries(rec)[1][0] == (22, 40)


def test_a_player_without_goals_does_not_take_the_scorer_records():
    img = blank_image()
    set_player(img, 20, 3, 5, 0, 0)
    rec = bytearray(46)
    check.offer(rec, img, 20)
    assert entries(rec) == [((0, 0), 0, 0), ((0, 0), 0, 0), ((20, 5), ord('A'), 3)]


def test_the_view_of_a_club_is_its_record_raised_by_the_squad():
    img = squad_game()
    set_record(img, 5, x00=bytes([0, 1, 2, 3, 4]), x05=bytes([5, 6, 7, 8]), x09=77, x0a=struct.pack('<H', 300), x0c=bytes(range(10, 18)),
               x14=bytes([7, 3, 0x21, 0]), x18=bytes([9, 1, 0x03, 0]))
    view = check.view_of(img, League(), 5)
    assert view == View(NAMES, 'Everton', (0, 1, 2, 3, 4), (5, 6, 7, 8), 77, 300, tuple(range(10, 18)), ('Wolves', 0x21), ('Leeds Utd', 0x03),
                        (('B Mimms', 6), ('A Cole', 12), ('D Flowers', 200)))
    assert check.drawn_exactly(screen(view))


def test_the_second_squad_is_offered_only_for_a_human_club():
    img = squad_game()
    set_player(img, 24, 5, 10, 500, 20, 'E')
    set_squad(img, 0, [24], at=check.BLOCKS['game'] + 0x58)
    assert check.view_of(img, League(), 5).players[1] == ('A Cole', 12)
    humans(img, 5)
    view = check.view_of(img, League(), 5)
    assert view.players[0] == ('E Extraordin', 20) and view.players[1] == ('E Extraordin', 500) and view.players[2] == ('D Flowers', 200)
    humans(img, 6, 5)
    assert check.view_of(img, League(), 5).players[1] == ('A Cole', 12)
    set_squad(img, 0, [24], at=check.BLOCKS['game'] + 0x80)
    assert check.view_of(img, League(), 5).players[1] == ('E Extraordin', 500)


def test_a_surname_is_cut_at_ten_letters_after_the_initial_and_a_space():
    img = blank_image()
    set_squad(img, 5, [24])
    set_player(img, 24, 5, 10, 500, 20, 'E')
    assert check.view_of(img, League(), 5).players[1][0] == 'E Extraordin' and len('Extraordin') == check.SURNAME
    assert check.entry_name(League(), bytearray([24, 0, 1, 0, 70, 3]) + bytes(40), 0) == 'F Extraordin'


def test_the_view_without_the_squad_is_the_stored_record():
    img = squad_game()
    assert check.view_of(img, League(), 5, squads=False).players == (None, None, None)
    set_record(img, 5, x1c=struct.pack('<HH', 22, 5) + b'C' + bytes([4]))
    assert check.view_of(img, League(), 5, squads=False).players == (('C Sutton', 5), None, None)


def test_a_record_is_empty_when_its_club_byte_is_0():
    img = blank_image()
    set_record(img, 5, x14=bytes([0, 3, 0x21, 0]))
    assert check.view_of(img, League(), 5).win is None
    set_record(img, 5, x14=bytes([9, 3, 0x21, 0]))
    assert check.view_of(img, League(), 5).win == ('Leeds Utd', 0x21)


# ---------------------------------------------------------------- locating a screen in saved games

def states_of(*images):
    return [(f's{i}', SimpleNamespace(img=img), 'sha') for i, img in enumerate(images)]


def test_a_screen_is_located_in_the_club_and_the_saved_game_whose_view_it_is():
    one, two = squad_game(), squad_game()
    set_player(two, 21, 2, 60, 13, 6, 'B')
    view = check.view_of(two, League(), 5)
    assert check.locate(view, states_of(one, two), League()) == [('s1', 5)]
    assert check.locate(check.view_of(one, League(), 5), states_of(one, two), League()) == [('s0', 5)]
    assert check.locate(check.view_of(one, League(), 5), states_of(one, one), League()) == [('s0', 5), ('s1', 5)]


def test_a_control_changes_the_view_that_is_looked_for(monkeypatch):
    img = squad_game()
    view = check.view_of(img, League(), 5)
    assert check.locate(view, states_of(img), League(), keepers=True) == []
    assert check.locate(view, states_of(img), League(), squads=False) == []
    assert check.locate(view, states_of(img), League(), swap=True) == []
    assert check.locate(view, states_of(img), League(), strict=False) == []


def test_the_controls_are_the_three_changed_readings():
    assert check.CONTROLS == {
        'a goalkeeper takes the scorer rows': dict(keepers=True),
        'the squad is not offered': dict(squads=False),
        'the games and the goals exchanged': dict(swap=True),
    }


def run_states(monkeypatch, images, text_of):
    monkeypatch.setattr(check.T234, 'states', lambda: states_of(*images))
    monkeypatch.setattr(check, 'league_file', League)
    return check.state_counts({text_of: ['f', 1]})


def test_the_counts_of_a_synthetic_game_and_a_screen_located_once(monkeypatch):
    img = squad_game()
    counts, bad = run_states(monkeypatch, [img, blank_image()], screen(check.view_of(img, League(), 5)))
    assert bad == []
    assert counts['screens located once'] == 1 and counts['saved games'] == 1 and counts['clubs'] == 1
    assert counts['controls refused'] == {'a goalkeeper takes the scorer rows': 1, 'the squad is not offered': 1, 'the games and the goals exchanged': 1}
    assert counts['survey']['clubs'] == 352


def test_a_screen_that_is_nowhere_or_in_two_places_is_a_contradiction(monkeypatch):
    img = squad_game()
    text = screen(check.view_of(img, League(), 5))
    assert run_states(monkeypatch, [blank_image()], text)[1][0] == ('located in', 0)
    assert ('located in', 2) in run_states(monkeypatch, [img, img], text)[1]


def test_a_control_that_changes_nothing_is_a_contradiction(monkeypatch):
    img = blank_image()
    set_squad(img, 5, [20])
    set_player(img, 20, 3, 5, 5, 0)
    counts, bad = run_states(monkeypatch, [img], screen(check.view_of(img, League(), 5)))
    assert ('control not refused', 'a goalkeeper takes the scorer rows') in bad and ('control not refused', 'the games and the goals exchanged') in bad
    assert ('control not refused', 'the squad is not offered') not in bad and len(bad) == 2


def test_without_saved_games_or_league_file_nothing_is_counted(monkeypatch):
    monkeypatch.setattr(check.T234, 'states', lambda: [])
    assert check.state_counts({'x': 1}) == ({}, [])
    monkeypatch.setattr(check.T234, 'states', lambda: states_of(blank_image()))
    monkeypatch.setattr(check, 'league_file', lambda: None)
    assert check.state_counts({'x': 1}) == ({}, [])


def test_the_league_file_is_the_english_one_of_the_cache():
    league = check.league_file()
    if league is None:
        assert not (ROOT / '.cache/One-Nil96/ENGL-95.DAT').exists()
    else:
        assert league.club_name(130) == 'Blackburn R' and league.surname(2581) == 'Flowers'
        assert check.division_names(league.data) == NAMES


def test_the_division_names_are_the_first_five_strings_of_the_league_file():
    assert check.division_names(League().data) == NAMES
    assert check.pstr(b'\x03abcdef', 0) == 'abc' and check.pstr(b'x\x02ab', 1) == 'ab'


# ---------------------------------------------------------------- the survey

def test_the_survey_counts_the_entries_the_orders_and_the_human_clubs():
    img = blank_image()
    humans(img, 5)
    set_record(img, 5, x0c=bytes([3, 1, 2, 2, 0, 0, 5, 4]), x14=bytes([7, 3, 0x12, 0]), x18=bytes([9, 3, 0x30, 0]),
               x1c=struct.pack('<HH', 20, 4) + b'A' + bytes([3]), x22=struct.pack('<HH', 21, 9) + b'B' + bytes([2]), x28=struct.pack('<HH', 22, 30) + b'C' + bytes([0]))
    set_squad(img, 5, [20])
    set_squad(img, 0, [21, 22], at=check.BLOCKS['game'] + 0x58)
    counts = check.survey(states_of(img))
    assert counts == {'clubs': 176, 'defeat': 1, 'defeat not ordered': 0, 'entries 0x1c': 1, 'entries 0x22': 1, 'entries 0x28': 1, 'form pairs': 704, 'human clubs': 1,
                      'keepers 0x1c': 0, 'keepers 0x22': 0, 'keepers 0x28': 1, 'second squads': 2, 'win': 1, 'win not ordered': 0}


def test_the_survey_flags_a_keeper_in_the_scorer_rows_an_unordered_score_and_a_best_below_the_counter():
    img = blank_image()
    set_record(img, 5, x0c=bytes([1, 2, 0, 0, 0, 0, 0, 0]), x14=bytes([7, 3, 0x22, 0]), x18=bytes([9, 3, 0x22, 0]),
               x1c=struct.pack('<HH', 20, 4) + b'A' + bytes([0]), x22=struct.pack('<HH', 21, 9) + b'B' + bytes([0]))
    counts = check.survey(states_of(img))
    assert counts['keepers 0x1c'] == 1 and counts['keepers 0x22'] == 1 and counts['best below now'] == 1 and counts['win not ordered'] == 1 and counts['defeat not ordered'] == 1
    assert 'keepers 0x28' not in counts and 'entries 0x28' not in counts


def test_a_contradicting_survey_is_reported_by_the_states(monkeypatch):
    img = squad_game()
    set_record(img, 6, x1c=struct.pack('<HH', 20, 4) + b'A' + bytes([0]), x0c=bytes([0, 1, 0, 0, 0, 0, 0, 0]), x14=bytes([7, 3, 0x20, 0]))
    counts, bad = run_states(monkeypatch, [img], screen(check.view_of(img, League(), 5)))
    assert {b[0] for b in bad} == {'keepers 0x1c', 'best below now', 'win not ordered'}


# ---------------------------------------------------------------- the record and the main

@pytest.mark.skipif(not HAVE_SAVES, reason='no saved games')
def test_the_record_is_what_the_check_finds():
    rec = json.loads(REC.read_text())
    screens = check.corpus_screens()
    counts, bad = check.invariants(screens)
    state, bad2 = check.state_counts(screens)
    assert bad == [] and bad2 == [] and rec['task'] == 'T235' and rec['counts'] == counts and rec['states'] == state


def test_the_committed_record_holds_the_counts_of_the_screens():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T235' and rec['counts'] == check.invariants(check.corpus_screens())[0]
    assert rec['states']['screens located once'] == 3 and rec['states']['saved games'] == 1 and rec['states']['clubs'] == 3
    assert rec['states']['controls refused'] == {'a goalkeeper takes the scorer rows': 1, 'the games and the goals exchanged': 3, 'the squad is not offered': 3}
    assert rec['states']['survey']['keepers 0x22'] == 0 and rec['states']['survey']['keepers 0x1c'] == 0 and rec['states']['survey']['clubs'] == 2112


def test_main_refuses_to_overwrite_a_record_and_reports(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['check', '--check'])
    assert check.main() is None
    assert 'T235 listing ok: 586 cited instructions, the 3 tables' in capsys.readouterr().out
    monkeypatch.setattr(sys, 'argv', ['check', '--record'])
    if HAVE_SAVES:
        with pytest.raises(SystemExit, match='immutable'):
            check.main()


def test_main_fails_on_a_changed_listing(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    monkeypatch.setattr(sys, 'argv', ['check', '--check'])
    with pytest.raises(SystemExit, match='listing or tables'):
        check.main()


def test_main_fails_on_a_screen_that_is_not_drawn_by_the_routine(monkeypatch):
    monkeypatch.setattr(check, 'corpus_screens', lambda: {screen(FULL)[:300] + 'x' + screen(FULL)[301:]: ['f.json', 1]})
    monkeypatch.setattr(sys, 'argv', ['check', '--check'])
    with pytest.raises(SystemExit, match='contradict'):
        check.main()


# ---------------------------------------------------------------- the cells beside the ones read, the corpus filter, the entries without a value

def put_cell(lines, r, c, ch):
    out = list(lines)
    out[r - 1] = out[r - 1].ljust(80)[:c - 1] + ch + out[r - 1].ljust(80)[c:]
    return out


def test_a_history_row_reads_exactly_the_cells_of_its_two_numbers_and_its_field():
    line = check.draw(FULL)[6]
    assert check.read_history(line[:59] + 'x' + line[60:]) == ('Wolves', 0x31)
    assert check.read_history(line[:53] + 'x' + line[54:]) == ('Wolves', 0x31)
    assert check.read_history(line[:74] + 'x' + line[75:]) == ('Wolves--------x', 0x31)
    assert check.read_history(line[:75] + 'x' + line[76:]) == ('Wolves', 0x31)
    assert check.read_history(line[:60] + 'x' + line[61:]) == ('xolves', 0x31)
    only_low = check.draw(EMPTY)[6]
    assert check.read_history(only_low[:55] + '3' + only_low[56:]) is False
    only_high = check.draw(EMPTY)[6]
    assert check.read_history(only_high[:57] + '3' + only_high[58:]) is False
    only_field = check.draw(EMPTY)[6]
    assert check.read_history(only_field[:60] + '-' + only_field[61:]) is False


def test_a_player_row_reads_the_cells_of_the_value_and_ignores_the_rule_beside_them():
    blank = check.draw(EMPTY)[18]
    assert check.read_player(blank[:63] + '7' + blank[64:]) is False
    assert check.read_player(blank[:62] + 'x' + blank[63:]) is None
    assert check.read_player(blank[:64] + '7' + blank[65:]) is False
    assert check.read_player(blank[:65] + '7' + blank[66:]) is False
    assert check.read_player(blank[:60] + 'x' + blank[61:]) is False


def test_the_names_and_the_club_field_are_read_to_their_last_cell():
    lines = check.draw(FULL)
    assert check.read('\n'.join(put_cell(lines, 4, 42, 'x'))).names[0] == 'SUPER LEAGUE' + ' ' * 4 + 'x'
    assert check.read('\n'.join(put_cell(lines, 4, 43, 'x'))).names[0] == 'SUPER LEAGUE'
    assert check.read('\n'.join(put_cell(lines, 14, 77, 'x'))).club == 'Everton' + '-' * 7 + 'x'
    assert check.read('\n'.join(put_cell(lines, 14, 78, 'x'))).club == 'Everton'
    assert check.read('\n'.join(put_cell(lines, 14, 62, 'x'))).club == 'Everton'


def write_step(root, name, payload):
    path = root / 'runs' / 'x' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload))


def test_the_corpus_keeps_only_the_complete_history_screens(monkeypatch, tmp_path):
    good = screen(FULL)
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    write_step(tmp_path, 'step-0001.json', {'text': good})
    write_step(tmp_path, 'step-0002.json', {'text': good})
    write_step(tmp_path, 'step-0003.json', {'text': screen(EMPTY)})
    write_step(tmp_path, 'step-0004.json', {'keys': 'HISTORY + STATS'})
    write_step(tmp_path, 'step-0005.json', ['HISTORY + STATS', 'text'])
    write_step(tmp_path, 'step-0006.json', {'text': good.replace('HISTORY + STATS', 'HISTORY + STATZ')})
    write_step(tmp_path, 'step-0007.json', {'text': good.replace('Esc-exit', 'Esc-exiz')})
    write_step(tmp_path, 'step-0008.json', {'text': good + '\nx'})
    write_step(tmp_path, 'step-0009.json', {'text': 'nothing'})
    write_step(tmp_path, 'step-0010.json', {'text': good + '\nx', 'other': 'HISTORY + STATS'})
    seen = check.corpus_screens()
    assert seen == {'\n'.join(l.rstrip() for l in good.split('\n')): ['runs/x/step-0001.json', 2], '\n'.join(l.rstrip() for l in screen(EMPTY).split('\n')): ['runs/x/step-0003.json', 1]}
    other = good.split('\n')
    other[15] = other[15].replace('HISTORY + STATS', '               ')
    write_step(tmp_path, 'step-0011.json', {'text': '\n'.join(other) + ' HISTORY + STATS'})
    assert len(check.corpus_screens()) == 2


def test_an_entry_with_no_value_is_not_shown_whatever_its_other_bytes_hold():
    img = blank_image()
    set_record(img, 5, x1c=struct.pack('<HH', 300, 0) + b'A' + bytes([3]), x22=struct.pack('<HH', 256, 0) + b'B' + bytes([2]), x28=struct.pack('<HH', 1, 0) + b'C' + bytes([2]))
    assert check.view_of(img, League(), 5, squads=False).players == (None, None, None)
    assert check.survey(states_of(img)).get('entries 0x1c') is None and check.survey(states_of(img)).get('keepers 0x1c') is None
    assert 'entries 0x22' not in check.survey(states_of(img)) and 'entries 0x28' not in check.survey(states_of(img))


def test_every_club_of_a_saved_game_can_be_located_and_the_club_0_is_none():
    img = blank_image()
    set_record(img, 1, x09=11)
    set_record(img, 176, x09=22)
    states = states_of(img)
    assert check.locate(check.view_of(img, League(), 1), states, League()) == [('s0', 1)]
    assert check.locate(check.view_of(img, League(), 176), states, League()) == [('s0', 176)]
    assert check.locate(check.view_of(img, League(), 0), states, League()) == []
    assert check.locate(check.view_of(img, League(), 177), states, League()) == []


def test_the_invariants_count_each_row_by_itself():
    total_only = EMPTY._replace(players=(None, ('B Mimms', 5), None))
    games_only = EMPTY._replace(players=(None, None, ('C Sutton', 6)))
    season_only = EMPTY._replace(players=(('A Cole', 1), None, None), win=('Wolves', 0x10))
    both = EMPTY._replace(players=(None, ('B Mimms', 7), ('C Sutton', 8)))
    counts, bad = check.invariants({screen(total_only): ['a', 1], screen(games_only): ['b', 1], screen(season_only): ['c', 1], screen(both): ['d', 1]})
    assert bad == [] and counts == {'screens': 4, 'records': 4, 'season row blank': 3, 'total row shown': 2, 'games row shown': 2, 'record win and defeat blank': 3,
                                    'titles, cups and form all 0': 4}
    counts, bad = check.invariants({screen(total_only): ['a', 1], screen(both): ['d', 1], screen(EMPTY): ['e', 1]})
    assert bad == [] and counts['total row shown'] == 2 and counts['games row shown'] == 1
