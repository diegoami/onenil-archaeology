"""T234 (F231): the club's fixture list: the cited listing, the tables, the opening and the keys, the row's values, its drawing, the reading of a screen, the saved games' survey and the record."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t234_check", ROOT / "runs/T234/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T234/screen-r0001.json'
HAVE_SAVES = (ROOT / '.cache/saves/new-season/SAVE1.1-0').exists()
Row = check.Row
T227 = check.T227
FRIENDLY, LEAGUE = T227.competition(3, 1), T227.competition(3, 0)


def nz(counts):
    return {k: v for k, v in counts.items() if v}


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert len(check.CITED) == 424


def test_a_changed_cited_text_is_refused(monkeypatch):
    f, a, t = check.CITED[0]
    monkeypatch.setattr(check, 'CITED', [(f, a, t + ' x')])
    assert check.listing_errors() == [f'{f} {a}: {t} x']
    monkeypatch.setattr(check, 'CITED', [(f, '0000', t)])
    assert len(check.listing_errors()) == 1


def test_the_tables_are_the_bytes_read_and_a_changed_byte_is_refused(monkeypatch):
    assert check.table_errors() == []
    assert len(check.TABLE_SHAS) == 6
    base = dict(check.DS)
    for (a, n) in check.TABLE_SHAS:
        for off in (0, n - 1):
            patched = dict(base)
            patched[a + off] ^= 1
            monkeypatch.setattr(check, 'DS', patched)
            assert check.table_errors() == [f'DS:{a:X}']


def test_the_constants_of_the_routine():
    assert (check.SCREEN_ROWS, check.SCREEN_COLS, check.LAST_WEEK, check.PAGE, check.FIRST_ROW) == (25, 80, 58, 16, 4)
    assert check.FIRSTS == (1, 17, 33, 49)
    assert (check.TICK_COL, check.MONTH_COL, check.DAY_COL, check.ATT_COL, check.CLUB_COL, check.VENUE_COL, check.LABEL_COL, check.SCORE_COL) == (23, 25, 29, 30, 32, 48, 56, 76)
    assert (check.GOALS_GAP, check.TICK, check.ENTRY_SIZE, check.ENTRY_WEEK) == (2, '√', 174, 3)
    assert (check.CLUB_RECORD, check.DONE_AT, check.SLOTS, check.SLOT_SIZE, check.WEEK_SIZE, check.SCORE_SIZE) == (62, 0x3A, (1, 2), 232, 4, 58)
    assert check.GLYPHS == {0x1B: '←', 0x1A: '→'}
    assert (check.NAME_CELLS, check.LEFT_CELLS, check.LABEL_CELLS, check.KINDS) == ((32, 46), (2, 21), (56, 73), 11)
    assert check.VENUES == ('away', 'home', 'neutral')
    assert check.KEY_NAMES == {'Prior': check.T214.PGUP, 'Next': check.T214.PGDN}
    assert (check.T214.PGUP, check.T214.PGDN) == (0xB, 0xC)


def test_the_months_and_days_of_the_game_weeks():
    assert [check.month_of(w) for w in (1, 2, 10, 19, 26, 32, 38, 44, 49, 54, 57, 58)] == ['Aug', 'Aug', 'Spt', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mch', 'Apr', 'Apr', '']
    assert [check.day_of(w) for w in (1, 2, 3, 10, 51, 53, 57, 58)] == [3, 7, 10, 4, 20, 31, 24, 0]
    assert [check.day_of(w) for w in range(1, 59)].count(0) == 1


def test_the_labels_of_a_week_are_the_competitions():
    assert check.labels_of(58) >= {'League match', 'End of season', 'Testimonial'} and len(check.labels_of(58)) == 10
    assert 'End of season' in check.labels_of(58) and '\x0f\x01' not in check.labels_of(58)
    assert check.labels_of(3) >= {LEAGUE, FRIENDLY}


# ---------------------------------------------------------------- the opening and the keys

def test_the_first_week_when_the_screen_opens():
    assert [check.open_first(c) for c in (0, 1, 15, 16, 17, 31, 32, 33, 47, 48, 49, 58)] == [1, 1, 1, 17, 17, 17, 33, 33, 33, 49, 49, 49]


def test_page_up_and_page_down_move_the_first_week_by_16_within_1_and_49():
    assert [check.page(f, check.T214.PGDN) for f in (1, 17, 33, 49)] == [17, 33, 49, 49]
    assert [check.page(f, check.T214.PGUP) for f in (1, 17, 33, 49)] == [1, 1, 17, 33]
    for key in (check.T214.UP, check.T214.DOWN, check.T214.LEFT, check.T214.RIGHT, check.T214.HOME, check.T214.END, check.T214.RET, check.T214.ESC, None):
        assert [check.page(f, key) for f in (1, 17, 33, 49)] == [1, 17, 33, 49]


def test_the_last_week_of_a_page():
    assert [check.last_week(f) for f in (1, 17, 33, 49)] == [16, 32, 48, 58]
    assert check.last_week(43) == 58 and check.last_week(42) == 57


# ---------------------------------------------------------------- the frame

def test_the_frame_is_the_three_stored_screens():
    lines = check.frame().lines()
    assert len(lines) == 25
    assert lines[1] == ' ' * 21 + '┌' + '─' * 51 + '┬─────┐'
    assert lines[20] == ' ' * 21 + '└──PgDn,PgUp-more' + '─' * 35 + '┴─────┘'
    assert lines[21].startswith('├─←→-division─────┤') and lines[22].startswith('└─◄┘-watch game───┘')
    assert lines[24].rstrip().endswith('Esc-exit') and lines[24].rstrip().index('Esc-exit') == 71
    assert lines[3] == ' ' * 21 + '│' + ' ' * 51 + '│     │' and lines[2] == lines[3] and lines[19] == lines[3]
    assert check.frame_row() == lines[3] and check.frame_row() is check.frame_row()


def test_the_stored_screens_use_the_arrows_of_the_screens():
    assert '←→' in check.stored(0x1AD6)[21] and '\x1b' not in ''.join(check.stored(0x1AD6))


# ---------------------------------------------------------------- the values of a row

def blank_image():
    save = importlib.util.spec_from_file_location('save', ROOT / 'tools/data/save.py')
    mod = importlib.util.module_from_spec(save)
    save.loader.exec_module(mod)
    return bytearray(mod.SIZE)


def entry(img, club, week, kind, opp, status):
    o = check.blocks()['[DS:D7CA]'] + 174 * (club - 1) + 3 * (week - 1)
    img[o:o + 3] = bytes([kind, opp, status])


def record(img, slot, week, club, thousands, rest):
    o = check.blocks()['[DS:DCDC]'] + 232 * (slot - 1) + 4 * (week - 1)
    img[o:o + 4] = bytes([thousands, rest & 255, rest >> 8, club])


def score(img, club, week, home, away):
    img[check.blocks()['[DS:D7CE]'] + 58 * (club - 1) + week - 1] = home | away << 4


def passed(img, n):
    img[check.blocks()['[DS:D7D2]']] = n


def done(img, club, value=1):
    img[check.blocks()['[DS:D7C2]'] + 62 * (club - 1) + 0x3A] = value


def synthetic():
    """Club 5: week 3 a friendly at home against 7 (played 2-1, 30,961 watched), week 4 a league match away at 9 (played 0-3), week 5 a league match at home against 8, week 6 a cup tie without an opponent."""
    img = blank_image()
    entry(img, 5, 3, 1, 7, 0x41)
    entry(img, 5, 4, 0, 9, 0x40)
    entry(img, 5, 5, 0, 8, 0x01)
    entry(img, 5, 6, 3, 0, 0x00)
    entry(img, 7, 3, 1, 5, 0x40)
    entry(img, 9, 4, 0, 5, 0x41)
    score(img, 5, 3, 2, 1)
    score(img, 7, 3, 1, 2)
    score(img, 5, 4, 0, 3)
    score(img, 9, 4, 3, 0)
    record(img, 1, 3, 5, 30, 961)
    record(img, 1, 4, 5, 33, 294)
    passed(img, 4)
    done(img, 5)
    return img


def test_the_calendar_entry_is_read_at_the_week_before():
    img = synthetic()
    assert check.calendar(img, 5, 3) == (1, 7, 0x41) and check.calendar(img, 5, 6) == (3, 0, 0)
    assert check.calendar(img, 5, 2) == (0, 0, 0) and check.calendar(img, 5, 3, shift=0) == (0, 9, 0x40)
    img2 = blank_image()
    entry(img2, 176, 58, 10, 3, 1)
    entry(img2, 176, 1, 4, 3, 2)
    assert check.calendar(img2, 176, 58) == (10, 3, 1) and check.calendar(img2, 176, 1) == (4, 3, 2)
    assert check.calendar(img2, 175, 58) == (0, 0, 0)


def test_a_played_home_match_has_its_attendance_its_score_and_no_tick_off_the_current_week():
    img = synthetic()
    r = check.row_of(img, 5, 3)
    assert r == Row(3, False, [30961], 'Aug', 10, FRIENDLY, 7, 'home', (2, 1))
    r = check.row_of(img, 5, 4)
    assert r == Row(4, False, [33294], 'Aug', 14, T227.competition(4, 0), 9, 'away', (0, 3))
    r = check.row_of(img, 5, 5)
    assert r == Row(5, True, [], 'Aug', 17, T227.competition(5, 0), 8, 'home', None)
    r = check.row_of(img, 5, 6)
    assert r == Row(6, False, [], 'Aug', 21, T227.competition(6, 3), None, None, None)


def test_the_tick_is_the_week_after_the_weeks_passed_for_a_club_that_is_done():
    img = synthetic()
    assert [check.row_of(img, 5, w).tick for w in range(2, 8)] == [False, False, False, True, False, False]
    done(img, 5, 0)
    assert not any(check.row_of(img, 5, w).tick for w in range(1, 59))
    done(img, 5, 7)
    assert check.row_of(img, 5, 5).tick and check.row_of(img, 5, 5, now=3).tick is False and check.row_of(img, 5, 4, now=3).tick
    assert check.row_of(img, 5, 2, tick_any=True).tick and check.row_of(img, 6, 2, tick_any=True).tick is False
    done(img, 5, 0)
    assert not check.row_of(img, 5, 5, tick_any=True).tick


def test_the_venue_words_and_the_missing_opponent():
    img = blank_image()
    for status, word in ((0, 'away'), (1, 'home'), (2, 'neutral'), (3, '?'), (0x41, 'home'), (0x4F, '?'), (0x80, 'away')):
        entry(img, 2, 7, 0, 3, status)
        assert check.row_of(img, 2, 7).venue == word
    entry(img, 2, 7, 0, 0, 0x01)
    assert check.row_of(img, 2, 7).venue is None and check.row_of(img, 2, 7).opponent is None


def test_a_match_is_played_when_the_high_nibble_is_above_1():
    img = blank_image()
    entry(img, 2, 7, 0, 3, 0x01)
    score(img, 2, 7, 5, 6)
    assert check.row_of(img, 2, 7).score is None
    entry(img, 2, 7, 0, 3, 0x11)
    assert check.row_of(img, 2, 7).score is None
    entry(img, 2, 7, 0, 3, 0x21)
    assert check.row_of(img, 2, 7).score == (5, 6)
    entry(img, 2, 7, 0, 3, 0x81)
    assert check.row_of(img, 2, 7).score == (5, 6)
    entry(img, 2, 7, 0, 3, 0xF1)
    assert check.row_of(img, 2, 7).score == (5, 6) and check.row_of(img, 2, 7, swap=True).score == (6, 5)


def test_the_score_byte_is_the_clubs_home_nibble_low_and_away_nibble_high():
    img = blank_image()
    entry(img, 3, 9, 0, 4, 0x41)
    img[check.blocks()['[DS:D7CE]'] + 58 * 2 + 8] = 0x21
    assert check.score_of(img, 3, 9) == (1, 2) and check.row_of(img, 3, 9).score == (1, 2)
    img[check.blocks()['[DS:D7CE]'] + 58 * 3 + 8] = 0x4F
    assert check.score_of(img, 4, 9) == (15, 4)
    assert check.score_of(img, 3, 8) == (0, 0) and check.score_of(img, 2, 9) == (0, 0)
    entry(img, 176, 58, 0, 3, 0x41)
    img[check.blocks()['[DS:D7CE]'] + 58 * 175 + 57] = 0x35
    assert check.score_of(img, 176, 58) == (5, 3)


def test_the_attendance_is_the_thousands_and_the_word_of_the_record_of_the_club():
    img = blank_image()
    entry(img, 5, 3, 0, 7, 0x41)
    record(img, 1, 3, 5, 25, 841)
    assert check.attendance(img, 5, 3) == [25841] and check.attendance(img, 6, 3) == []
    assert check.attendance(img, 5, 2) == [] and check.attendance(img, 5, 4) == []
    record(img, 1, 3, 5, 0, 0x1234)
    assert check.attendance(img, 5, 3) == [0x1234]
    record(img, 1, 3, 5, 255, 65535)
    assert check.attendance(img, 5, 3) == [255000 + 65535]
    record(img, 2, 3, 5, 1, 2)
    assert check.attendance(img, 5, 3) == [255000 + 65535, 1002]
    assert check.attendance(img, 5, 3, slots=(2,)) == [1002] and check.attendance(img, 5, 3, slots=(1,)) == [255000 + 65535]
    record(img, 2, 3, 6, 1, 2)
    assert check.attendance(img, 5, 3) == [255000 + 65535] and check.attendance(img, 6, 3) == [1002]
    assert check.attendance(img, 5, 3, club_at=0) == [] and check.attendance(img, 5, 3, club_at=2) == []
    record(img, 2, 58, 5, 9, 9)
    assert check.attendance(img, 5, 58) == [9009] and check.attendance(img, 5, 57) == []


def test_the_weeks_after_the_game_read_as_it_was_are_unplayed():
    img = synthetic()
    r = check.row_of(img, 5, 4, now=3)
    assert r.attendance == [] and r.score is None and r.tick is True and r.venue == 'away'
    r = check.row_of(img, 5, 3, now=3)
    assert r.attendance == [30961] and r.score == (2, 1)
    assert check.row_of(img, 5, 4, now=4).score == (0, 3) and check.row_of(img, 5, 3, now=2).score is None and check.row_of(img, 5, 3, now=2).attendance == []
    assert check.row_of(img, 5, 3, now=0).tick is False and check.row_of(img, 5, 1, now=0).tick
    assert check.row_of(img, 5, 58).score is None


def test_the_rows_of_a_page():
    img = synthetic()
    rows = check.rows_of(img, 5, 1)
    assert [r.week for r in rows] == list(range(1, 17)) and [r.week for r in check.rows_of(img, 5, 49)] == list(range(49, 59))
    assert check.rows_of(img, 5, 1, now=3)[3].score is None and check.rows_of(img, 5, 1)[3].score == (0, 3)


# ---------------------------------------------------------------- the drawing

def one(row, name='Everton', **reading):
    cv = check.T221.Canvas([check.frame_row()])
    check.draw_row(cv, 1, row, lambda n: name, **reading)
    return cv.lines()[0].ljust(80)


FULL = Row(3, True, [30961], 'Aug', 10, FRIENDLY, 7, 'home', (2, 1))


def test_the_cells_of_a_drawn_row():
    line = one(FULL)
    assert line[22] == '√' and line[23] == ' '
    assert line[24:30] == '30,961' and line[30] == ' '
    assert line[31:46] == 'Everton--------' and line[47:51] == 'home' and line[55:55 + len(FRIENDLY)] == FRIENDLY
    assert line[74] == ' ' and line[75] == '2' and line[76] == ' ' and line[77] == '1' and line[78] == ' '
    assert line[21] == '│' and line[73] == '│' and line[79] == '│'


def test_the_date_stands_where_there_is_no_attendance_and_not_with_one():
    row = FULL._replace(attendance=[], tick=False)
    line = one(row)
    assert line[24:31] == 'Aug 10 ' and line[22] == ' ' and line[23] == ' '
    assert one(row._replace(day=7))[24:31] == 'Aug 7  '
    assert one(row._replace(day=0))[24:31] == 'Aug    '
    assert one(row._replace(day=0, month=''))[24:31] == ' ' * 7
    assert one(FULL)[24:31] == '30,961 '
    assert one(FULL, both=True)[24:30] == 'Aug910'


def test_an_attendance_is_right_aligned_to_the_column_30():
    for value, text in ((999, '999'), (1000, '1,000'), (30961, '30,961'), (255000 + 65535, '320,535')):
        line = one(FULL._replace(attendance=[value]))
        assert line[30 - len(text):30] == text and line[30] == ' ' and line[23:30 - len(text)].strip() == ''
    two = one(FULL._replace(attendance=[111111, 5]))
    assert two[23:30] == '111,115' and two[22] == '√'


def test_a_row_without_an_opponent_draws_no_club_venue_or_score():
    row = FULL._replace(opponent=None, venue=None, score=None)
    line = one(row)
    assert line[31:55] == ' ' * 24 and line[55:55 + len(FRIENDLY)] == FRIENDLY and line[75:78] == '   '
    line = one(FULL._replace(score=None))
    assert line[75:78] == '   ' and line[31:46] == 'Everton--------'


def test_the_score_has_the_home_goals_right_aligned_and_the_away_goals_left_aligned():
    line = one(FULL._replace(score=(12, 34)))
    assert line[74:76] == '12' and line[76] == ' ' and line[77:79] == '34'
    line = one(FULL._replace(score=(0, 0)))
    assert line[75] == '0' and line[77] == '0'


def test_a_long_name_fills_the_field_and_a_short_one_leaves_dashes():
    assert one(FULL, name='Manchester Utd')[31:46] == 'Manchester Utd-' and one(FULL, name='Q.P.R')[31:46] == 'Q.P.R----------'
    assert one(FULL, name='')[31:46] == '-' * 15


def test_the_drawing_has_the_frame_and_rows_from_the_row_4():
    img = synthetic()
    lines = check.draw(check.rows_of(img, 5, 1), lambda n: f'Club {n}')
    assert len(lines) == 25 and lines[3][24:30] == 'Aug 3 '
    assert lines[5][24:30] == '30,961' and 'Club 7' in lines[5] and lines[5][55:55 + len(FRIENDLY)] == FRIENDLY
    assert lines[6][22] == ' ' and 'Club 9' in lines[6] and lines[6][74:79] == ' 0 3 ' and lines[6][24:30] == '33,294'
    assert lines[7][22] == '√' and lines[7][24:31] == 'Aug 17 '
    assert lines[18][24:31] == 'Spt 25 '
    assert lines[19] == check.frame().lines()[19] and lines[20].count('PgDn,PgUp-more') == 1
    assert check.draw([], lambda n: n) == check.frame().lines()
    last = check.draw(check.rows_of(img, 5, 49), lambda n: n)
    assert last[12][55:67] == 'League match' and last[13] == check.frame().lines()[13]


# ---------------------------------------------------------------- the reading

def test_a_drawn_row_is_read_back():
    for row in (FULL, FULL._replace(attendance=[], tick=False), FULL._replace(attendance=[], day=0), FULL._replace(attendance=[999], opponent=None, venue=None, score=None),
                FULL._replace(attendance=[], month='', day=0, opponent=None, venue=None, score=None), FULL._replace(score=(15, 0))):
        got = check.read_row(one(row, name='Q.P.R'))
        date = None if row.attendance else (row.month, row.day)
        assert got == check.ReadRow(row.tick, row.attendance[0] if row.attendance else None, date, 'Q.P.R' if row.opponent else None, row.venue, row.label, row.score)


def test_the_tick_cell_and_the_cells_beside_it():
    line = one(FULL._replace(tick=False))
    assert check.read_row(line).tick is False
    assert check.read_row(line[:21] + '√' + line[22:]).tick is False and check.read_row(line[:21] + '√' + line[22:]).attendance == 30961
    assert check.read_row(line[:23] + '√' + line[24:]) is None
    assert check.read_row(line[:22] + '√' + line[23:]).tick is True
    assert check.read_row(line[:22] + 'x' + line[23:]) is None


def test_a_row_that_is_none_of_the_routines_is_not_read():
    line = one(FULL)
    assert check.read_row(line[:24] + 'x' + line[25:]) is None
    assert check.read_row(line[:74] + '  1' + line[77:]) is None
    assert check.read_row(line[:77] + ' ' + line[78:]) is None
    assert check.read_row(line[:75] + ' ' + line[76:]) is None
    assert check.read_row(line[:75] + 'x' + line[76:]) is None
    row = one(FULL._replace(attendance=[]))
    assert check.read_row(row[:24] + ' ABC 4 ' + row[31:]) is None
    assert check.read_row(row[:24] + ' ' + row[25:30] + 'x' + row[31:]) is None


def test_the_attendance_cells_end_at_the_column_30():
    line = one(FULL)
    assert check.read_row(line).attendance == 30961
    shifted = line[:24] + ' ' + line[24:29] + line[30:]
    assert check.read_row(shifted) is None
    wide = line[:23] + '1' + line[24:]
    assert check.read_row(wide).attendance == 130961
    after = line[:30] + '1' + line[31:]
    assert check.read_row(after) is None
    before = line[:22] + '1' + line[23:]
    assert check.read_row(before) is None


def test_the_date_cells():
    row = one(FULL._replace(attendance=[], tick=False, day=7))
    assert check.read_row(row).date == ('Aug', 7)
    assert check.read_row(one(FULL._replace(attendance=[], day=15))).date == ('Aug', 15)


def test_the_label_cells_and_the_neighbours():
    line = one(FULL)
    assert check.read_row(line).label == FRIENDLY
    assert check.read_row(line[:54] + 'x' + line[55:]).label == FRIENDLY
    longest = 'Eurpn Cup R#1 L#1'
    assert check.read_row(one(FULL._replace(label=longest))).label == longest
    cut = line[:72] + 'x' + line[73:]
    assert check.read_row(cut).label.endswith('x') and check.read_row(line[:73] + 'x' + line[74:]).label == FRIENDLY


def test_the_screen_is_read_down_to_the_first_row_without_a_label():
    img = synthetic()
    names = {5: 'Club', 7: 'Seven', 9: 'Nine', 8: 'Eight'}
    text = '\n'.join(check.draw(check.rows_of(img, 5, 49), lambda n: names.get(n, '?')))
    s = check.read(text)
    assert len(s.rows) == 10 and s.rows[-1].label == T227.competition(58, 0)
    full = '\n'.join(check.draw(check.rows_of(img, 5, 1), lambda n: names.get(n, '?')))
    assert len(check.read(full).rows) == 16
    lines = full.split('\n')
    lines[6] = lines[6][:55] + ' ' * 18 + lines[6][73:]
    assert len(check.read('\n'.join(lines)).rows) == 3
    assert check.read('\n'.join(check.frame().lines())) is None
    lines = full.split('\n')
    lines[9] = lines[9][:22] + 'x' + lines[9][23:]
    assert check.read('\n'.join(lines)) is None


def test_the_rows_of_a_screen_with_the_dates_of_the_tables():
    s = check.Screen((check.ReadRow(False, None, ('Aug', 3), 'A', 'home', FRIENDLY, None), check.ReadRow(True, 123, None, None, None, FRIENDLY, (1, 0))))
    rows = check.model_rows(1, s)
    assert [(r.week, r.month, r.day, r.attendance) for r in rows] == [(1, 'Aug', 3, []), (2, 'Aug', 7, [123])]
    assert rows[1].tick and rows[1].score == (1, 0) and rows[0].opponent == 'A' and rows[0].venue == 'home'
    assert check.model_rows(49, check.Screen(s.rows))[1].week == 50


def sample_text(first, names=None, **kw):
    img = synthetic()
    return '\n'.join(check.draw(check.rows_of(img, 5, first, **kw), lambda n: (names or {}).get(n, f'C{n}')))


def test_a_drawn_screen_fits_the_first_week_it_was_drawn_at():
    assert check.fits(sample_text(1)) == [1]
    assert check.fits(sample_text(17)) == [17]
    assert check.fits(sample_text(33)) == [33]
    assert check.fits(sample_text(49)) == [49]


def test_the_date_of_a_row_without_attendance_must_be_the_tables():
    text = sample_text(1)
    lines = text.split('\n')
    lines[3] = lines[3][:28] + '9' + lines[3][29:]
    assert check.fits('\n'.join(lines)) == []
    lines = text.split('\n')
    lines[3] = lines[3][:24] + 'Spt' + lines[3][27:]
    assert check.fits('\n'.join(lines)) == []


def test_the_label_must_be_one_the_week_can_have():
    text = sample_text(1)
    lines = text.split('\n')
    lines[3] = lines[3][:55] + 'Nonsense'.ljust(18) + lines[3][73:]
    assert check.fits('\n'.join(lines)) == []
    assert check.fits(text) == [1]


def test_a_screen_with_the_wrong_number_of_rows_fits_no_first_week():
    lines = sample_text(49).split('\n')
    assert check.fits('\n'.join(lines)) == [49]
    lines2 = sample_text(1).split('\n')
    lines2[18] = lines2[18][:55] + ' ' * 18 + lines2[18][73:]
    assert check.fits('\n'.join(lines2)) == []
    assert check.fits('\n'.join(check.frame().lines())) == []


def test_a_cell_the_routine_does_not_draw_is_a_difference_and_the_left_list_is_not():
    text = sample_text(1)
    lines = text.split('\n')
    assert check.differences(check.frame().lines(), '\n'.join(check.frame().lines())) == []
    mod = list(lines)
    mod[4] = mod[4][:2] + 'Blackburn R' + mod[4][13:]          # the browser's left list
    assert check.fits('\n'.join(mod)) == [1]
    mod = list(lines)
    mod[4] = mod[4][:21] + 'x' + mod[4][22:]
    assert check.fits('\n'.join(mod)) == []
    mod = list(lines)
    mod[20] = mod[20][:22] + 'x' + mod[20][23:]
    assert check.fits('\n'.join(mod)) == []
    mod = list(lines)
    mod[21] = 'x' + mod[21][1:]
    assert check.fits('\n'.join(mod)) == []
    mod = list(lines)
    mod[24] = 'x' + mod[24][1:]
    assert check.fits('\n'.join(mod)) == []
    mod = list(lines)
    mod[1] = 'x' + mod[1][1:]
    assert check.fits('\n'.join(mod)) == [1]
    mod = list(lines)
    mod[0] = 'x' + mod[0][1:]
    assert check.fits('\n'.join(mod)) == []
    drawn, other = check.frame().lines(), check.frame().lines()
    other[1] = other[1][:20] + 'x' + other[1][21:]
    assert check.differences(drawn, '\n'.join(other)) == []
    other = check.frame().lines()
    other[1] = other[1][:21] + 'x' + other[1][22:]
    assert check.differences(drawn, '\n'.join(other)) == [(2, 22)]
    other = check.frame().lines()
    other[21] = 'x' + other[21][1:]
    assert check.differences(drawn, '\n'.join(other)) == [(22, 1)]
    other = check.frame().lines()
    other[1] = 'x' + other[1][1:]
    assert check.differences(drawn, '\n'.join(other)) == []
    other = check.frame().lines()
    other[20] = other[20][:21] + 'x' + other[20][22:]
    assert check.differences(drawn, '\n'.join(other)) == [(21, 22)]
    other = check.frame().lines()
    other[21 - 1] = 'x' + other[21 - 1][1:]
    assert check.differences(drawn, '\n'.join(other)) == []
    other = check.frame().lines()
    other[0] = 'x' + other[0][1:]
    assert check.differences(drawn, '\n'.join(other)) == [(1, 1)]


def test_the_mask_keeps_a_blank_club_field_blank_and_dashes_a_name():
    line = one(FULL, name='Everton')
    masked = check.mask(line)
    assert masked[10:25] == '-' * 15 and len(masked) == 59 and masked[0] == '│'
    assert check.mask(one(FULL._replace(opponent=None, venue=None, score=None)))[10:25] == ' ' * 15
    assert check.mask(line.rstrip())[10:25] == '-' * 15
    assert check.mask(one(FULL, name='Everton')) == check.mask(one(FULL, name='A'))
    assert check.row_line(FULL) == check.mask(one(FULL, name=''))
    assert check.row_line(FULL, both=True) != check.row_line(FULL)


# ---------------------------------------------------------------- the keys of the sessions

def pair_texts(first_a, first_b, keys, where='s'):
    prev = {'number': 1, 'text': sample_text(first_a)}
    cur = {'number': 2, 'text': sample_text(first_b), 'keys': keys}
    return [(prev, cur, where)]


def test_the_replay_follows_the_pages():
    c, bad = check.replay(pair_texts(1, 17, ['Next']))
    assert bad == [] and nz(c) == {'PgDn keys': 1, 'steps that move the first week': 1, 'steps that stay on the screen': 1}
    c, bad = check.replay(pair_texts(17, 1, ['Prior']))
    assert bad == [] and nz(c) == {'PgUp keys': 1, 'steps that move the first week': 1, 'steps that stay on the screen': 1}
    c, bad = check.replay(pair_texts(1, 1, ['Down', 'Right']))
    assert bad == [] and nz(c) == {'other keys': 2, 'steps that stay on the screen': 1}
    c, bad = check.replay(pair_texts(1, 33, ['Next', 'Next']))
    assert bad == [] and c['PgDn keys'] == 2
    c, bad = check.replay(pair_texts(49, 49, ['Next']))
    assert bad == [] and c['steps that move the first week'] == 0
    c, bad = check.replay(pair_texts(1, 1, ['Prior']))
    assert bad == []


def test_the_replay_refuses_a_screen_the_keys_do_not_give():
    c, bad = check.replay(pair_texts(1, 33, ['Next']))
    assert bad == ['s step 2: the model gives the first week 17, the screen 33']
    c, bad = check.replay(pair_texts(1, 17, []))
    assert bad == ['s step 2: the model gives the first week 1, the screen 17']
    c, bad = check.replay(pair_texts(17, 33, ['Prior']))
    assert len(bad) == 1


def test_the_replay_counts_the_steps_that_leave_and_skips_a_previous_screen_that_is_not_a_list():
    prev = {'number': 1, 'text': sample_text(1)}
    out = {'number': 2, 'text': 'x\n' * 24 + 'x', 'keys': ['Escape']}
    c, bad = check.replay([(prev, out, 's'), (out, prev, 's')])
    assert bad == [] and nz(c) == {'other keys': 1, 'steps that leave the screen': 1}
    c, bad = check.replay([(prev, {'number': 2, 'text': sample_text(1)}, 's')])
    assert bad == [] and nz(c) == {'steps that stay on the screen': 1}
    c, bad = check.replay([(out, prev, 's')])
    assert bad == [] and c == {}
    bad_prev = {'number': 1, 'text': '\n'.join(check.frame().lines())}
    c, bad = check.replay([(bad_prev, prev, 's')])
    assert bad == ['s step 1: the screen does not fix its first week']
    broken = sample_text(1).replace('Aug 3', 'Aug 4')
    c, bad = check.replay([({'number': 1, 'text': broken}, prev, 's')])
    assert bad == ['s step 1: the screen does not fix its first week']


def test_the_session_pairs_are_the_consecutive_numbered_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    for d, numbers in (('a', (1, 2, 4)), ('b', (7,))):
        for n in numbers:
            p = tmp_path / 'runs' / d / f'step-{n:04d}.json'
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({'text': 'x', 'number': n}))
    (tmp_path / 'runs/a/step-0009.json').write_text(json.dumps({'text': 'x'}))
    (tmp_path / 'runs/a/step-0010.json').write_text(json.dumps(['x']))
    pairs = check.session_pairs()
    assert [(p['number'], c['number'], w) for p, c, w in pairs] == [(1, 2, 'runs/a')]


def test_the_list_test_and_the_first_week_of_a_text():
    assert check.is_list(sample_text(1)) and not check.is_list('x\n' * 24 + 'x') and not check.is_list('\n'.join(check.frame().lines()[:24]))
    assert check.first_of(sample_text(17)) == 17 and check.first_of('\n'.join(check.frame().lines())) is None


def write_step(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'text': text}))


def test_the_corpus_takes_only_the_fixture_lists(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    good = sample_text(1)
    write_step(tmp_path / 'runs/A/step-0001.json', good)
    write_step(tmp_path / 'runs/B/step-0001.json', good)
    write_step(tmp_path / 'runs/B/step-0002.json', good.replace('PgDn,PgUp-more', 'PgDn,PgUp-mora'))
    write_step(tmp_path / 'runs/C/step-0001.json', '\n'.join(good.split('\n')[:24]))
    write_step(tmp_path / 'runs/C/step-0002.json', 'x\n' * 19 + 'PgDn,PgUp-more\n' + 'x\n' * 4 + 'x')
    (tmp_path / 'runs/D').mkdir()
    (tmp_path / 'runs/D/step-0001.json').write_text(json.dumps(['PgDn,PgUp-more']))
    (tmp_path / 'runs/D/step-0002.json').write_text(json.dumps({'nothing': 'PgDn,PgUp-more'}))
    found = check.corpus_screens()
    assert list(found.values()) == [['runs/A/step-0001.json', 2]]
    assert list(found) == ['\n'.join(l.rstrip() for l in good.split('\n'))]


def test_the_invariants_count_the_values_and_refuse_a_screen_that_fits_no_week():
    good = sample_text(1)
    counts, bad = check.invariants({good: ['a', 2]}, [])
    assert bad == [] and counts['records'] == 2 and counts['rows'] == 16 and counts['rows with an attendance'] == 2 and counts['rows with a tick'] == 1
    assert counts['rows with an opponent'] == 3 and counts['rows with a score'] == 2 and counts['screens'] == 1 and counts['distinct first weeks'] == 1
    assert counts['rows with a date and no day'] == 0
    last = sample_text(49)
    counts, bad = check.invariants({good: ['a', 1], last: ['b', 1]}, [])
    assert counts['distinct first weeks'] == 2 and counts['rows with a date and no day'] == 1
    counts, bad = check.invariants({good.replace('Aug 3', 'Aug 4'): ['c', 1]}, [])
    assert counts == {} and bad[0][0] == 'c'
    counts, bad = check.invariants({good: ['a', 1]}, [({'number': 1, 'text': good}, {'number': 2, 'text': sample_text(33), 'keys': ['Next']}, 's')])
    assert bad == [('replay', 's step 2: the model gives the first week 17, the screen 33')]


# ---------------------------------------------------------------- the survey

def test_the_survey_counts_and_accepts_a_consistent_game(monkeypatch):
    img = synthetic()
    sts = [('x', type('I', (), {'img': img})(), 'sha')]
    c, bad = check.survey(sts)
    assert bad == []
    assert c['rows'] == 176 * 58 and c['played rows'] == 4 and c['rows with an attendance'] == 2 and c['rows with an opponent'] == 5
    assert c['rows with a tick'] == 1 and c['neutral rows'] == 0 and c['rows with an attendance from the second record'] == 0


def survey_bad(img):
    return check.survey([('x', type('I', (), {'img': img})(), 'sha')])[1]


def test_the_survey_refuses_a_broken_rule():
    img = synthetic()
    score(img, 7, 3, 2, 1)
    assert survey_bad(img) == ['x club 5 week 3: the opponent\'s score is not the exchange', 'x club 7 week 3: the opponent\'s score is not the exchange']
    img = synthetic()
    score(img, 5, 5, 1, 0)
    assert survey_bad(img) == ['x club 5 week 5: a score without a played match']
    img = synthetic()
    entry(img, 5, 7, 0, 0, 0x40)
    assert survey_bad(img) == ['x club 5 week 7: played without an opponent']
    img = synthetic()
    entry(img, 5, 7, 0, 3, 0x04)
    assert survey_bad(img) == ['x club 5 week 7: the venue nibble']
    img = synthetic()
    entry(img, 5, 7, 0, 0, 0x01)
    assert survey_bad(img) == ['x club 5 week 7: a venue without an opponent']
    img = synthetic()
    entry(img, 5, 5, 12, 8, 0x01)
    assert survey_bad(img) == ['x club 5 week 5: the label']
    img = synthetic()
    record(img, 1, 5, 5, 1, 1)
    assert survey_bad(img) == ['x club 5 week 5: an attendance without a played match']
    img = synthetic()
    record(img, 1, 6, 5, 1, 1)
    assert survey_bad(img) == ['x club 5 week 6: an attendance without a played match']
    img = synthetic()
    entry(img, 6, 6, 0, 0, 0x41)
    record(img, 1, 6, 6, 1, 1)
    assert survey_bad(img) == ['x club 6 week 6: a venue without an opponent', 'x club 6 week 6: played without an opponent', 'x club 6 week 6: an attendance without a played match']


def test_the_survey_counts_a_neutral_venue_and_a_second_record():
    img = synthetic()
    entry(img, 5, 8, 0, 8, 0x42)
    entry(img, 8, 8, 0, 5, 0x42)
    score(img, 5, 8, 1, 1)
    score(img, 8, 8, 1, 1)
    record(img, 2, 8, 5, 4, 4)
    c, bad = check.survey([('x', type('I', (), {'img': img})(), 'sha')])
    assert bad == [] and c['neutral rows'] == 2 and c['rows with an attendance from the second record'] == 1 and c['rows with an attendance'] == 3


# ---------------------------------------------------------------- the saved games

def test_the_states_are_the_saved_games_or_none_without_the_cache():
    sts = check.states()
    assert [s[0] for s in sts] == [s[0] for s in check.T227.states()]
    if not HAVE_SAVES:
        assert sts == [] and check.state_counts({'x': ['p', 1]}) == ({}, [])


def test_the_corpus_counts_the_committed_screens():
    screens = check.corpus_screens()
    assert len(screens) == 6 and sum(n for _, n in screens.values()) == 10
    counts, bad = check.invariants(screens, check.session_pairs())
    assert bad == []
    assert counts == {'distinct first weeks': 3, 'records': 10, 'replay: PgDn keys': 1, 'replay: PgUp keys': 1, 'replay: other keys': 6, 'replay: steps that leave the screen': 4,
                      'replay: steps that move the first week': 2, 'replay: steps that stay on the screen': 6, 'rows': 90, 'rows with a date and no day': 1, 'rows with a score': 9,
                      'rows with a tick': 3, 'rows with an attendance': 7, 'rows with an opponent': 73, 'screens': 6}
    assert sorted(check.first_of(t) for t in screens) == [1, 1, 1, 1, 17, 49]


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are not in .cache')
def test_the_saved_games_locate_the_screens_and_refuse_the_controls():
    screens = check.corpus_screens()
    counts, bad = check.state_counts(screens)
    assert bad == []
    assert counts['saved games'] == 12 and counts['screens chosen'] == 6 and counts['screens drawn exactly with the learned names'] == 6 and counts['names learned'] == 43
    assert counts['controls refused'] == len(check.CONTROLS) == 6 and counts['screens read as the game was earlier than saved'] == 3
    assert counts['survey: rows'] == 12 * 176 * 58 and counts['survey: played rows'] == 27416
    assert counts['survey: rows with an attendance from the second record'] == 0
    assert counts["screens opened at 075D's first week"] == 4 and counts['openings at the first week 1'] == 2 and counts['openings at the first week 49'] == 2


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are not in .cache')
def test_the_club_of_a_screen_is_the_one_whose_rows_it_is_and_a_wrong_club_is_not():
    screens = check.corpus_screens()
    sts = check.states()
    found, chosen, names, errs = check.resolve(screens, sts)
    assert errs == [] and len(chosen) == 6
    clubs = sorted({chosen[t][2] for t in chosen})
    assert clubs == [11, 114, 130]
    text = [t for t in screens if screens[t][0].endswith('step-0044.json')][0]
    assert chosen[text] == ('interrupted-week-file', 1, 11, 1) and names[11] == 'Manchester Utd'
    assert check.drawn_exactly(text, chosen[text], names, sts)
    assert not check.drawn_exactly(text, ('interrupted-week-file', 1, 114, 1), names, sts)
    assert not check.drawn_exactly(text, ('interrupted-week-file', None, 11, 1), names, sts)
    opp = check.row_of(sts[0][1].img, 11, 1, 1).opponent
    assert not check.drawn_exactly(text, chosen[text], {**names, opp: 'x'}, sts)
    assert not check.drawn_exactly(text, chosen[text], {k: v for k, v in names.items() if k != opp}, sts)
    for label, reading in check.CONTROLS.items():
        assert check.drawn_exactly(text, chosen[text], names, sts, **reading) == (label not in ('the calendar entry of the week, not of the week before', 'the goals exchanged'))


@pytest.mark.skipif(not HAVE_SAVES, reason='the saved games are not in .cache')
def test_the_record_is_what_the_check_finds():
    rec = json.loads(REC.read_text())
    screens = check.corpus_screens()
    counts, bad = check.invariants(screens, check.session_pairs())
    state, bad2 = check.state_counts(screens)
    assert bad == [] and bad2 == [] and rec['task'] == 'T234' and rec['counts'] == counts and rec['states'] == state


# ---------------------------------------------------------------- the reading, harder

def test_the_controls_are_the_six_changed_readings():
    assert check.CONTROLS == {
        'the calendar entry of the week, not of the week before': dict(shift=0),
        'the goals exchanged': dict(swap=True),
        'the date drawn with the attendance': dict(both=True),
        'the attendance of the second record only': dict(slots=(2,)),
        'the attendance club byte at +0': dict(club_at=0),
        'the tick on every week of a club that is done': dict(tick_any=True),
    }
    assert check.ROW_READINGS == ('shift', 'swap', 'slots', 'club_at', 'tick_any')
    assert check.split_reading(dict(shift=0, both=True, slots=(2,))) == (dict(shift=0, slots=(2,)), dict(both=True))


def test_a_three_digit_day_and_an_unformatted_attendance_are_not_read():
    date = one(FULL._replace(attendance=[], tick=False, day=7))
    assert check.read_row(date[:28] + '123' + date[31:]) is None
    assert check.read_row(one(FULL._replace(attendance=[5]))).attendance == 5
    assert check.read_row(one(FULL._replace(attendance=[55]))).attendance == 55
    line = one(FULL._replace(attendance=[], month='', day=0))
    assert check.read_row(line[:26] + '1234' + line[30:]) is None
    assert check.read_row(line[:27] + '234' + line[30:]).attendance == 234
    assert check.read_row(line[:23] + '123,456' + line[30:]).attendance == 123456 and check.read_row(line[:25] + '12,45' + line[30:]) is None


def test_the_cell_after_the_date_and_the_cells_of_the_venue_and_the_score():
    date = one(FULL._replace(attendance=[], tick=False, day=7))
    assert check.read_row(date[:30] + 'x' + date[31:]) is None
    blank = one(FULL._replace(attendance=[], tick=False, month='', day=0))
    assert check.read_row(blank).date == ('', 0) and check.read_row(blank).club == 'Everton'
    assert check.read_row(blank[:30] + 'x' + blank[31:]) is None
    line = one(FULL)
    assert check.read_row(line[:54] + 'x' + line[55:]).venue == 'home   x'
    assert check.read_row(line[:47] + 'x' + line[48:]).venue == 'xome'
    for score in ((3, 12), (12, 3), (10, 10), (0, 0), (9, 99)):
        assert check.read_row(one(FULL._replace(score=score))).score == score
    two = one(FULL._replace(score=(3, 12)))
    assert check.read_row(two[:79] + 'x' + two[80:]) is not None and check.read_row(two[:79] + 'x' + two[80:]).score == (3, 12)


def test_the_left_cells_of_a_screen_are_the_browsers_to_the_column_21():
    lines = sample_text(1).split('\n')
    for row, col in ((1, 0), (3, 20), (4, 0), (4, 19), (19, 20), (20, 0), (20, 20)):
        mod = list(lines)
        mod[row] = mod[row][:col] + 'x' + mod[row][col + 1:]
        assert check.fits('\n'.join(mod)) == [1], (row, col)
    for row, col in ((1, 21), (3, 21), (19, 21), (20, 21), (21, 0), (21, 5), (22, 0), (24, 70), (0, 0), (0, 40)):
        mod = list(lines)
        mod[row] = mod[row].ljust(80)[:col] + 'x' + mod[row].ljust(80)[col + 1:]
        assert check.fits('\n'.join(mod)) == [], (row, col)


# ---------------------------------------------------------------- the survey, harder

def test_the_survey_flags_a_venue_nibble_of_3_and_does_not_count_it_neutral():
    img = synthetic()
    entry(img, 5, 7, 0, 3, 0x03)
    c, bad = check.survey([('x', type('I', (), {'img': img})(), 'sha')])
    assert bad == ['x club 5 week 7: the venue nibble'] and c['neutral rows'] == 0
    img = synthetic()
    entry(img, 5, 7, 0, 3, 0x02)
    c, bad = check.survey([('x', type('I', (), {'img': img})(), 'sha')])
    assert bad == [] and c['neutral rows'] == 1


def test_a_match_with_the_high_nibble_2_is_played_and_one_with_1_is_not():
    img = synthetic()
    entry(img, 5, 8, 0, 8, 0x21)
    entry(img, 8, 8, 0, 5, 0x21)
    score(img, 5, 8, 3, 4)
    score(img, 8, 8, 4, 3)
    record(img, 1, 8, 5, 2, 2)
    c, bad = check.survey([('x', type('I', (), {'img': img})(), 'sha')])
    assert bad == [] and c['played rows'] == 6 and c['rows with an attendance'] == 3
    img = synthetic()
    entry(img, 5, 8, 0, 8, 0x11)
    entry(img, 8, 8, 0, 5, 0x11)
    score(img, 5, 8, 3, 4)
    score(img, 8, 8, 4, 3)
    assert survey_bad(img) == ['x club 5 week 8: a score without a played match', 'x club 8 week 8: a score without a played match']
    record(img, 1, 8, 5, 2, 2)
    assert survey_bad(img)[0] == 'x club 5 week 8: a score without a played match' and 'x club 5 week 8: an attendance without a played match' in survey_bad(img)
    img = synthetic()
    entry(img, 5, 8, 0, 8, 0x01)
    record(img, 1, 8, 5, 2, 2)
    assert survey_bad(img) == ['x club 5 week 8: an attendance without a played match']
    img = synthetic()
    record(img, 1, 9, 5, 2, 2)
    assert survey_bad(img) == ['x club 5 week 9: an attendance without a played match']


# ---------------------------------------------------------------- the search, on a made-up saved game

class Img:
    def __init__(self, img):
        self.img = img


def calendar_of(img, club, weeks):
    for w, (kind, opp, status) in weeks.items():
        entry(img, club, w, kind, opp, status)


CAL = {1: (1, 7, 0x01), 2: (1, 8, 0x00), 3: (0, 9, 0x01), 16: (0, 7, 0x00)}


def lookalikes():
    """Clubs 5, 1, 176 and the cells before club 1's entry (the club 0) and after club 176's (the club 177) with the same calendar; club 6 with one more match in the last week of the page."""
    img = blank_image()
    for club in (5, 1, 176, 0, 177):
        calendar_of(img, club, CAL)
    calendar_of(img, 6, {**CAL, 16: (0, 7, 0x01)})
    passed(img, 3)
    return img


def test_the_search_finds_the_clubs_1_to_176_with_the_screens_rows_and_no_other():
    img = lookalikes()
    text = screen_text(img, 5, 1)
    hits = check.locate(text, [1], [('x', Img(img), 's')])
    assert sorted({h[2] for h in hits}) == [1, 5, 176] and {h[3] for h in hits} == {1}
    assert {h[1] for h in hits} == {None, 0, 1, 2}
    assert check.locate(text, [17], [('x', Img(img), 's')]) == []
    other = screen_text(img, 6, 1)
    assert sorted({h[2] for h in check.locate(other, [1], [('x', Img(img), 's')])}) == [6]
    assert check.locate(screen_text(img, 5, 17), [17], [('x', Img(img), 's')]) != [] and check.locate(screen_text(img, 5, 17), [1], [('x', Img(img), 's')]) == []


def screen_text(img, club, first, names=None):
    return '\n'.join(check.draw(check.rows_of(img, club, first), lambda n: (names or {}).get(n, f'C{n}')))


def test_the_search_compares_every_row_of_the_page_including_the_last():
    img = lookalikes()
    entry(img, 3, 16, 0, 7, 0x00)
    for w, v in CAL.items():
        entry(img, 3, w, *v)
    entry(img, 3, 16, 0, 7, 0x01)
    text = screen_text(img, 5, 1)
    assert 3 not in {h[2] for h in check.locate(text, [1], [('x', Img(img), 's')])}
    text16 = screen_text(img, 3, 1)
    assert 5 not in {h[2] for h in check.locate(text16, [1], [('x', Img(img), 's')])}
    img2 = blank_image()
    calendar_of(img2, 5, CAL)
    calendar_of(img2, 4, {**CAL, 1: (1, 7, 0x00)})
    passed(img2, 4)
    assert [h[2] for h in check.locate(screen_text(img2, 5, 1), [1], [('x', Img(img2), 's')])] == [5] * 5


def test_the_name_a_screen_highlights_is_the_clubs(tmp_path, monkeypatch):
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    (tmp_path / 'a.json').write_text(json.dumps({'highlighted': [[4, 'Blackburn R----'], [9, 'x']]}))
    (tmp_path / 'b.json').write_text(json.dumps({'highlighted': []}))
    (tmp_path / 'c.json').write_text(json.dumps({}))
    assert check.highlighted('a.json') == 'Blackburn R' and check.highlighted('b.json') is None and check.highlighted('c.json') is None


def test_the_names_are_learned_one_to_one_and_a_conflict_or_a_repeat_refuses_the_hit(monkeypatch):
    img = blank_image()
    calendar_of(img, 5, {1: (1, 7, 0x01), 2: (1, 8, 0x00)})
    calendar_of(img, 6, {1: (2, 7, 0x00), 2: (2, 9, 0x01)})
    passed(img, 4)
    sts = [('x', Img(img), 's')]
    five = screen_text(img, 5, 1, {7: 'Seven', 8: 'Eight'})
    six = screen_text(img, 6, 1, {7: 'Sevenx', 9: 'Nine'})
    repeat = screen_text(img, 6, 1, {7: 'Seven2', 9: 'Eight'})
    lights = {'five': 'Five', 'six': 'Six', 'rep': 'Five2'}
    monkeypatch.setattr(check, 'highlighted', lambda path: lights[path])
    found, chosen, names, bad = check.resolve({five: ['five', 1], six: ['six', 1]}, sts)
    assert [h[2] for h in found[five]] == [5] * 5 and [h[2] for h in found[six]] == [6] * 5
    assert chosen == {five: ('x', None, 5, 1)} and names == {5: 'Five', 7: 'Seven', 8: 'Eight'} and bad == []
    found, chosen, names, bad = check.resolve({five: ['five', 1], repeat: ['rep', 1]}, sts)
    assert chosen == {five: ('x', None, 5, 1)} and names == {5: 'Five', 7: 'Seven', 8: 'Eight'}
    ok = screen_text(img, 6, 1, {7: 'Seven', 9: 'Nine'})
    found, chosen, names, bad = check.resolve({five: ['five', 1], ok: ['six', 1]}, sts)
    assert chosen == {five: ('x', None, 5, 1), ok: ('x', None, 6, 1)} and names == {5: 'Five', 7: 'Seven', 8: 'Eight', 6: 'Six', 9: 'Nine'}
    assert check.learn({}, ('x', None, 5, 1), five, 'Five', sts) == [] and check.learn({7: 'Z'}, ('x', None, 5, 1), five, None, sts) == [(7, 'Seven')]
    assert check.learn({5: 'Y'}, ('x', None, 5, 1), five, 'Five', sts) == [(5, 'Five')] and check.learn({5: 'Five'}, ('x', None, 5, 1), five, 'Five', sts) == []


def test_the_state_counts_report_a_screen_no_saved_game_explains_and_a_drawing_that_is_not_the_screen(monkeypatch):
    img = blank_image()
    calendar_of(img, 5, {1: (1, 7, 0x01), 2: (1, 8, 0x00)})
    passed(img, 1)
    done(img, 5)
    other = blank_image()
    calendar_of(other, 5, {1: (2, 7, 0x00)})
    five = screen_text(img, 5, 1, {7: 'Seven', 8: 'Eight'})
    alien = screen_text(other, 5, 1, {7: 'Seven'})
    monkeypatch.setattr(check, 'states', lambda: [('x', Img(img), 's')])
    monkeypatch.setattr(check, 'highlighted', lambda path: 'Five')
    counts, bad = check.state_counts({five: ['p', 1]})
    assert bad == [] and counts['screens chosen'] == 1 and counts['screens drawn exactly with the learned names'] == 1 and counts['names learned'] == 3
    assert counts['saved games'] == 1 and counts['screens'] == 1 and counts['screens located in a saved game'] == 1 and counts['screens read as the game was earlier than saved'] == 0
    assert counts['survey: rows'] == 176 * 58 and counts['controls refused'] == 2
    counts, bad = check.state_counts({five: ['p', 1], alien: ['q', 1]})
    assert bad == ['q: no club and saved game explain the screen'] and counts['screens chosen'] == 1
    monkeypatch.setattr(check, 'drawn_exactly', lambda *a, **k: False)
    counts, bad = check.state_counts({five: ['p', 1]})
    assert bad == ["p: the routine's drawing is not the screen"] and 'screens drawn exactly with the learned names' not in counts


def test_a_drawing_with_the_names_is_exactly_the_screen_and_a_wrong_name_is_not():
    img = blank_image()
    calendar_of(img, 5, {1: (1, 7, 0x01)})
    text = screen_text(img, 5, 1, {7: 'Seven'})
    sts = [('x', Img(img), 's')]
    hit = ('x', None, 5, 1)
    assert check.drawn_exactly(text, hit, {7: 'Seven'}, sts) and not check.drawn_exactly(text, hit, {7: 'Sevex'}, sts) and not check.drawn_exactly(text, hit, {}, sts)
    assert not check.drawn_exactly(text, ('x', None, 5, 17), {7: 'Seven'}, sts) and not check.drawn_exactly(text, ('x', None, 6, 1), {7: 'Seven'}, sts)
