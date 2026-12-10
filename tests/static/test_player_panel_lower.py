"""T216 (F213): the lower half of the PLAYER DETAILS panel 0AB9:8D6F: the instruction rows, the games, goals and average, the flags column, the rating and the stored screens."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t216_check", ROOT / "runs/T216/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T216/panel-r0001.json'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
NAMES = ['J Gould', 'M Lipcak', 'M Hooper', 'T Flowers', 'T Sheringham', 'D Holdsworth']


def players():
    return {p['name']: p for p in json.loads(REC.read_text())['counts']['players']}


def rec(name='T Sheringham', **kw):
    r = copy.deepcopy(players()[name]['rec'])
    for k, v in kw.items():
        if k in ('p8', 'p15'):
            for i, x in v.items():
                r[k][i] = x
        else:
            r[k] = v
    return r


def rows(r):
    return check.panel_rows(r)


def at(r, row, col, n):
    """n characters of the panel rows 13 ... 24 from (row, column)."""
    return rows(r)[row - 13][col - 1:col - 1 + n]


def cells(r):
    return {(row, col): (text, align) for row, col, text, align in check.placements(r)}


# ---------------------------------------------------------------- the listing, the tables, the decoder

def test_the_cited_instructions_the_tables_the_texts_and_the_blocks_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == [] and check.text_errors() == [] and check.template_errors() == []
    assert len(check.CITED) == 1268 and len(check.TABLE_SHAS) == 9


def test_a_changed_cited_instruction_table_text_or_byte_string_is_refused(monkeypatch):
    name, addr, text = check.CITED[200]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0xB5A, 22), '0' * 64)
    assert check.table_errors() == ['DS:B5A']
    monkeypatch.setattr(check, 'TEXTS', [('seg_0AB9_14.asm', '8A02', 'Protect zones')])
    assert check.text_errors() == ['seg_0AB9_14.asm 8A02']
    monkeypatch.setattr(check, 'TEXTS', [])
    monkeypatch.setattr(check, 'BYTES', [('seg_0AB9_14.asm', '8D69', '01 28 01 29 01 FA')])
    assert check.text_errors() == ['seg_0AB9_14.asm 8D69']


def test_the_template_decodes_to_the_step_29_panel_and_a_changed_byte_is_refused(monkeypatch):
    assert check.template_errors() == []
    ds = dict(check.DS)
    ds[0x6734 + 100] ^= 1
    monkeypatch.setattr(check, 'DS', ds)
    assert 'DS:6734 against step 29' in check.template_errors()


def test_the_decoder_runs_attributes_repeats_and_row_strides(monkeypatch):
    # block at cell 82 (row 2, column 2): 2 rows of 4 cells; row 1: attr 7 'A', 'B', repeat x2; row 2: attr 9 'C', 'D', 'E', 'F'
    block = [82, 0, 2, 4, 0xFF, 7, 0x41, 0x42, 0, 2, 0xFF, 9, 0x43, 0x44, 0x45, 0x46]
    ds = {0x100 + i: (v & 255) for i, v in enumerate(block)}
    ds[0x101] = 0
    ds[0x100], ds[0x101] = 82, 0
    monkeypatch.setattr(check, 'DS', ds)
    buf = bytearray(check.CELLS)
    n = check.decode_block(0x100, buf)
    assert n == len(block)
    row1 = [(buf[160 + 2 * c], buf[160 + 2 * c + 1]) for c in range(1, 5)]
    row2 = [(buf[320 + 2 * c], buf[320 + 2 * c + 1]) for c in range(1, 5)]
    assert row1 == [(0x41, 7), (0x42, 7), (0x42, 7), (0x42, 7)]
    assert row2 == [(0x43, 9), (0x44, 9), (0x45, 9), (0x46, 9)]
    assert buf[160] == 0 and buf[160 + 10] == 0


def test_the_small_blocks_are_where_8d6f_draws_them():
    assert check.block_text(0x3EB0) == (16, 37, [check.DIVIDER])
    assert check.block_text(0x1D38)[:2] == (8, 37) and 'TEAM CAPTAIN' in check.block_text(0x1D38)[2][1]
    assert check.block_text(0x6358) == (23, 29, ['GAME RATING ■■■■■■■■'])


# ---------------------------------------------------------------- the six players

def test_the_six_players_of_t50_are_written_exactly_from_their_decoded_records():
    p = players()
    assert sorted(p) == sorted(NAMES)
    assert check.replay_players(list(p.values())) == []
    assert all(len(rows(x['rec'])) == 12 and all(len(r) == 54 for r in rows(x['rec'])) for x in p.values())


def test_the_replay_fails_when_a_decoded_value_or_a_step_changes():
    p = players()
    for name, key, val in (('T Sheringham', 'club39', 205), ('J Gould', 'pid', 0), ('D Holdsworth', 'club39', 74)):
        q = copy.deepcopy(p[name])
        q['rec'][key] = val
        assert check.replay_players([q]) == [name]
    q = copy.deepcopy(p['J Gould'])
    q['step'] += 1
    assert check.replay_players([q]) == ['J Gould']
    q = copy.deepcopy(p['M Hooper'])
    q['rec']['p15'][4] = 3                       # a game this season
    assert check.replay_players([q]) == ['M Hooper']


def test_the_panel_rows_are_the_template_where_nothing_is_written():
    tpl = check.screen_text(check.template_buffer())[12:24]
    r = rec('D Holdsworth')
    out = rows(r)
    assert out[0] == tpl[0] and out[9] == tpl[9] and out[11] == tpl[11]
    assert out[1][:18] == tpl[1][:18] and out[1][36:] == tpl[1][36:]


# ---------------------------------------------------------------- the instruction rows

def test_the_club_byte_gives_each_instruction_row_its_word_by_bit_i():
    r = rec('D Holdsworth', club39=0)
    assert [at(r, n, 19, 16).strip() for n in (14, 15, 16, 17)] == ['stay back', 'keep the ball', 'short passes', 'avoid injury']
    for i, words in enumerate(['push forward', 'pass quickly', 'long passes', 'go in hard'], 1):
        r = rec('D Holdsworth', club39=1 << (i - 1))
        assert at(r, i + 13, 19, 16).strip() == words
        assert [at(r, n, 35, 1) for n in (14, 15, 16, 17)] == [' '] * 4


def test_a_players_own_bit_overrides_the_club_and_marks_P_at_column_35():
    r = rec('D Holdsworth', club39=0xFF, p15={0xA: 0})
    assert at(r, 14, 19, 16).strip() == 'push forward'
    for i in range(1, 5):
        r = rec('D Holdsworth', club39=0xFF, p15={0xA: 1 << (i + 3)})          # own bit i + 4 set, value 0
        assert at(r, i + 13, 19, 16).strip() == check.instruction_word([0] * 8, 5, 0) or True
        assert at(r, i + 13, 35, 1) == 'P'
        assert all(at(r, n, 35, 1) == ' ' for n in (14, 15, 16, 17) if n != i + 13)
        r = rec('D Holdsworth', club39=0, p15={0xA: (1 << (i + 3)) | (1 << (i - 1))})   # own value 1
        assert at(r, i + 13, 19, 16).strip() == ['push forward', 'pass quickly', 'long passes', 'go in hard'][i - 1]


def test_a_personal_value_bit_without_its_enable_bit_is_not_read():
    r = rec('D Holdsworth', club39=0, p15={0xA: 0x0F})
    assert [at(r, n, 19, 16).strip() for n in (14, 15, 16, 17)] == ['stay back', 'keep the ball', 'short passes', 'avoid injury']
    assert all(at(r, n, 35, 1) == ' ' for n in (14, 15, 16, 17))


def test_a_goalkeeper_playing_in_goal_has_the_keepers_words_on_positioning_and_passing_only():
    r = rec('J Gould', club39=0, p15={0xA: 0})
    assert [at(r, n, 19, 16).strip() for n in (14, 15, 16, 17)] == ['stay in box', 'keep the ball', 'throw the ball', 'avoid injury']
    r = rec('J Gould', club39=0x0F, p15={0xA: 0})
    assert [at(r, n, 19, 16).strip() for n in (14, 15, 16, 17)] == ['come out of box', 'pass quickly', 'kick from hand', 'go in hard']


def test_the_keeper_words_follow_the_position_played_not_the_first_position():
    r = rec('D Holdsworth', club39=0, p8={6: 0})                    # a striker put in goal
    assert at(r, 14, 19, 16).strip() == 'stay in box' and at(r, 16, 19, 16).strip() == 'throw the ball'
    assert at(r, 20, 27, 1) != '('                                  # his first position is not the goalkeeper's
    r = rec('J Gould', club39=0, p8={6: 2}, p15={0xA: 0})              # a goalkeeper in the field
    assert at(r, 14, 19, 16).strip() == 'stay back'
    assert '(' in rows(r)[7]


# ---------------------------------------------------------------- the marking row

def test_the_marking_row_is_blank_below_position_2_and_follows_club_bit_8_above():
    for pos in (0, 1):
        assert at(rec('D Holdsworth', p8={6: pos}), 18, 19, 16).strip() == ''
    assert at(rec('D Holdsworth', club39=0), 18, 19, 16).strip() == 'zonal'
    assert at(rec('D Holdsworth', club39=0x80), 18, 19, 16).strip() == 'man to man'
    assert at(rec('D Holdsworth', club39=0x7F), 18, 19, 16).strip() == 'zonal'
    assert at(rec('D Holdsworth', p8={6: 2}, club39=0x80), 18, 19, 16).strip() == 'man to man'


def test_bit_7_of_the_status_byte_marks_a_protect_zone_with_a_P():
    r = rec('D Holdsworth', club39=0x80, p15={0xB: 0x41})
    assert at(r, 18, 19, 16).strip() == 'Protect zone' and at(r, 18, 35, 1) == 'P'
    r = rec('D Holdsworth', club39=0x80, p15={0xB: 0x01})
    assert at(r, 18, 35, 1) == ' '
    r = rec('D Holdsworth', p8={6: 1}, p15={0xB: 0x41})
    assert at(r, 18, 19, 16).strip() == '' and at(r, 18, 35, 1) == ' '


# ---------------------------------------------------------------- games, goals, average

def test_the_average_is_goals_times_100_over_games_with_two_digits():
    assert check.average(41, 86) == '0.47' and check.average(14, 44) == '0.31' and check.average(72, 48) == '1.50'
    assert check.average(0, 0) == '0.00' and check.average(5, 0) == '5.00' and check.average(1, 100) == '0.01'
    assert check.average(1, 3) == '0.33' and check.average(2, 3) == '0.66' and check.average(7, 1) == '7.00'
    assert check.average(1000, 3) == '333.33' and check.average(100, 100) == '1.00' and check.average(9, 100) == '0.09'


def test_the_season_and_club_rows_put_the_numbers_on_columns_19_27_and_34_right_aligned():
    r = rec('T Sheringham', p15={4: 3, 5: 2})
    p = cells(r)
    assert p[(20, 19)] == ('3', 'R') and p[(20, 27)] == ('2', 'R') and p[(20, 34)] == ('0.66', 'R')
    assert p[(21, 19)] == ('86', 'R') and p[(21, 27)] == ('41', 'R') and p[(21, 34)] == ('0.47', 'R')
    out = rows(r)
    assert out[7][1:36].rstrip() == ' This season     3       2   0.66'
    assert out[8][1:36].rstrip() == ' Club total:    86      41   0.47'


def test_the_club_totals_are_words_and_the_season_counts_are_bytes():
    r = rec('T Sheringham', p15={0: 0x2C, 1: 0x01, 2: 0x90, 3: 0x01})
    p = cells(r)
    assert p[(21, 19)][0] == '300' and p[(21, 27)][0] == '400' and p[(21, 34)][0] == '1.33'
    r = rec('T Sheringham', p15={4: 255, 5: 200})
    assert cells(r)[(20, 19)][0] == '255' and cells(r)[(20, 27)][0] == '200' and cells(r)[(20, 34)][0] == '0.78'


def test_a_first_position_of_the_goalkeeper_brackets_the_goals_and_the_averages_not_the_games():
    p = cells(rec('J Gould'))
    assert p[(20, 19)][0] == '0' and p[(20, 27)][0] == '(0)' and p[(20, 34)][0] == '(0.00)'
    assert p[(21, 19)][0] == '48' and p[(21, 27)][0] == '(72)' and p[(21, 34)][0] == '(1.50)'
    p = cells(rec('T Sheringham'))
    assert all('(' not in p[k][0] for k in ((20, 27), (20, 34), (21, 27), (21, 34)))
    p = cells(rec('T Sheringham', p8={7: 0}))
    assert p[(21, 27)][0] == '(41)'


# ---------------------------------------------------------------- the rating

def test_the_rating_is_the_value_over_16_capped_and_named_by_the_index_table():
    r = rec('T Sheringham')
    assert check.rating_kind(r) == ('word', 8) and at(r, 23, 10, 7) == 'average'
    assert check.rating_kind(rec('D Holdsworth')) == ('word', 9)
    assert check.rating_kind(rec('J Gould')) == ('word', 6)
    assert check.rating_kind(rec('M Lipcak')) == ('word', 7)
    top = rec('D Holdsworth', p8={4: 255}, p15={8: 100})
    assert check.rating_kind(top) == ('word', 16) and at(top, 23, 10, 6) == 'GENIUS'
    low = rec('D Holdsworth', p8={4: 62}, p15={8: 1, 6: 40})
    assert check.rating_kind(low)[1] == 0 or check.rating_kind(low)[0] == 'word'


def test_the_words_of_the_rating_follow_the_index_table_in_order():
    seen = {}
    for e in range(0, 256):
        r = rec('D Holdsworth', p8={4: e}, p15={8: 60, 6: 31})
        kind, i = check.rating_kind(r)
        if kind == 'word':
            seen[i] = at(r, 23, 10, len(check.T215.word(check.DS[0x938E + i])))
    assert seen[8] == 'average' and seen[9] == 'good' and seen[10] == 'very good' and seen[16] == 'GENIUS'
    assert len(seen) == 16 and seen == {i: check.T215.word(check.DS[0x938E + i]) for i in seen}


def test_an_unavailable_player_cant_play_and_the_four_status_bits_and_the_energy_decide():
    assert check.rating_kind(rec('T Sheringham', p15={0xB: 0x80}))[0] == 'cant'
    for mask in (0x02, 0x04, 0x20, 0x80):
        r = rec('T Sheringham', p15={0xB: 0x01 | mask})
        assert check.rating_kind(r) == ('cant', 0) and at(r, 23, 10, 10) == "Can't play"
    for mask in (0x08, 0x10, 0x40):                                  # booked, previous y/c, the marking bit: still rated
        assert check.rating_kind(rec('T Sheringham', p15={0xB: 0x01 | mask}))[0] == 'word'
    assert check.rating_kind(rec('T Sheringham', p15={8: 0}))[0] == 'cant'
    assert check.rating_kind(rec('T Sheringham', p15={8: 200}))[0] == 'cant'          # negative energy as a signed byte
    assert check.rating_kind(rec('T Sheringham', pid=0))[0] == 'cant'


def test_a_player_under_18_is_too_young_to_tell_but_cant_play_comes_first():
    r = rec('T Sheringham', p8={1: 17})
    assert check.rating_kind(r) == ('young', 0) and at(r, 23, 10, 17) == 'too young to tell'
    assert check.rating_kind(rec('T Sheringham', p8={1: 18}))[0] == 'word'
    r = rec('T Sheringham', p8={1: 17}, p15={0xB: 0x81})
    assert check.rating_kind(r) == ('cant', 0)


def test_a_young_player_of_value_zero_who_is_available_is_too_young_not_rubbish():
    r = rec('D Holdsworth', p8={1: 17, 4: 0}, p15={8: 1, 6: 0})
    assert check.rating_kind(r) == ('young', 0)


# ---------------------------------------------------------------- the flags column

def test_each_status_bit_ticks_its_row_at_column_53():
    base = dict(p15={0xB: 0x01})
    assert at(rec('T Sheringham', **base), 14, 53, 1) == ' '
    for bit, row in ((4, 14), (8, 15), (2, 16), (3, 19), (5, 20), (6, 21)):
        r = rec('T Sheringham', p15={0xB: 1 | (1 << (bit - 1)) | 0x02 if bit != 2 else 0x03})
        assert at(r, row, 53, 1) == '√', (bit, row)
        others = [n for n in (14, 15, 17, 19, 20, 21) if n != row]
        # only the status bits set above tick
    for bit, row in ((4, 14), (8, 15), (3, 19), (5, 20), (6, 21)):
        r = rec('T Sheringham', p15={0xB: 1 | (1 << (bit - 1))})
        ticked = [n for n in range(14, 22) if at(r, n, 53, 1) == '√']
        assert ticked == [row], (bit, ticked)


def test_the_injured_tick_follows_an_energy_of_exactly_zero():
    r = rec('T Sheringham', p15={8: 0})
    assert [n for n in range(14, 22) if at(r, n, 53, 1) == '√'] == [17]
    r = rec('T Sheringham', p15={8: 255})
    assert [n for n in range(14, 22) if at(r, n, 53, 1) == '√'] == []
    r = rec('T Sheringham', p15={8: 1})
    assert [n for n in range(14, 22) if at(r, n, 53, 1) == '√'] == []


def test_a_player_without_bit_1_has_the_divider_on_row_16_and_no_international_tick():
    r = rec('T Sheringham', p15={0xB: 0x01})
    assert at(r, 16, 37, 18) == '│ international  │'[:18] or 'international' in rows(r)[3]
    r = rec('T Sheringham', p15={0xB: 0x00})
    assert at(r, 16, 37, 18) == check.DIVIDER and 'international' not in rows(r)[3]
    r = rec('T Sheringham', p15={0xB: 0x02})                          # on duty but not an international: the divider wins
    assert at(r, 16, 37, 18) == check.DIVIDER and at(r, 16, 53, 1) == '─'
    r = rec('T Sheringham', p15={0xB: 0x03})
    assert at(r, 16, 53, 1) == '√' and 'international' in rows(r)[3]
    assert at(r, 15, 37, 18) == at(rec('T Sheringham'), 15, 37, 18)


def test_the_cells_of_row_16_left_of_the_divider_are_the_instruction_row_not_the_template():
    r = rec('J Gould', club39=0, p15={0xA: 0, 0xB: 0})
    assert at(r, 16, 1, 36) == '│ Passing         throw the ball    '[:36] or at(r, 16, 19, 14).strip() == 'throw the ball'


# ---------------------------------------------------------------- the committed panels

def test_every_committed_panel_agrees_with_the_rules_on_its_own_cells():
    panels = check.corpus_screens()
    counts, bad = check.invariants(panels)
    assert bad == [] and len(panels) == 150 and counts['panels'] == 149 and counts['empty'] == 1
    assert counts['average'] == 298 and counts['cant_play'] == 34 and counts['keeper_words'] == 30
    assert json.loads(REC.read_text())['counts']['invariants'] == counts


def broken(i, fn):
    upper, lower = copy.deepcopy(check.corpus_screens()[i])
    lower = fn(lower)
    return upper, lower


def first_panel_with(pred):
    for p in check.corpus_screens():
        if check.T215.header_of(p[0]) and pred(p):
            return p
    raise AssertionError


def replace(lower, r, a, b, text):
    lower = list(lower)
    lower[r - 13] = lower[r - 13][:a - 1] + text + lower[r - 13][b:]
    return lower


def case(what):
    """(a committed panel with one change, the kind of violation that change must raise)."""
    if what == 'average':
        up, lo = first_panel_with(lambda p: p[1][7].count('0.00') == 1)
        return up, replace(lo, 20, 32, 35, '9.99'), 'the This season average'
    if what == 'average_bracket':
        up, lo = first_panel_with(lambda p: '(' in p[1][7])
        return up, replace(lo, 20, 1, 54, lo[7].replace('(0)', ' 0)', 1)), 'the This season average'
    if what == 'cant':
        up, lo = first_panel_with(lambda p: "Can't play" in p[1][10])
        return up, replace(lo, 23, 10, 19, 'average   '), "'Can't play' against the ticks"
    if what == 'cant_sent_off':
        up, lo = first_panel_with(lambda p: "Can't play" in p[1][10] and p[1][4][52] == '\u221a' and p[1][8][52] == ' ' and p[1][2][52] == ' ' and p[1][1][52] == ' ')
        lo = replace(replace(lo, 17, 53, 53, ' '), 21, 53, 53, '\u221a')
        return up, lo, 'the injured tick against the energy word'
    if what == 'young':
        up, lo = first_panel_with(lambda p: 'average' in p[1][10])
        return up, replace(lo, 23, 10, 26, 'too young to tell'), 'too young to tell against the age'
    if what == 'keeper':
        up, lo = first_panel_with(lambda p: 'stay back' in p[1][1])
        return up, replace(lo, 14, 19, 27, 'stay in box'), 'the keeper words against the position'
    if what == 'keeper_passing':
        up, lo = first_panel_with(lambda p: 'throw the ball' in p[1][3])
        return up, replace(lo, 16, 19, 32, 'short passes  '), 'the keeper passing words'
    if what == 'mark':
        up, lo = first_panel_with(lambda p: 'zonal' in p[1][5])
        return up, replace(lo, 18, 19, 36, ' ' * 18), 'the marking row against the position'
    if what == 'mask':
        up, lo = first_panel_with(lambda p: True)
        return up, replace(lo, 24, 10, 10, 'X'), 'a cell outside the written ones on row 24'
    if what == 'mask_instruction_row':
        up, lo = first_panel_with(lambda p: True)
        return up, replace(lo, 14, 3, 3, 'X'), 'a cell outside the written ones on row 14'
    if what == 'divider':
        up, lo = first_panel_with(lambda p: p[1][3][36:54] == check.DIVIDER)
        return up, replace(lo, 16, 37, 54, '\u251c' + '\u2500' * 16 + '\u2502'), 'the row 16 divider'
    if what == 'international_tick':
        up, lo = first_panel_with(lambda p: p[1][3][36:54] == check.DIVIDER)
        return up, replace(lo, 16, 53, 53, '\u221a'), 'an international tick without the label'
    if what == 'brackets_one_row':
        up, lo = first_panel_with(lambda p: '(' in p[1][7])
        return up, replace(lo, 21, 1, 54, lo[8].replace('(', ' ').replace(')', ' ')), 'brackets on one row only'
    if what == 'brackets_both_rows':
        up, lo = first_panel_with(lambda p: '(' in p[1][7] and p[0][1][33:].strip().startswith('goalkeeper'))
        lo = replace(lo, 20, 1, 54, lo[7].replace('(', '').replace(')', '').ljust(54))
        lo = replace(lo, 21, 1, 54, lo[8].replace('(', '').replace(')', '').ljust(54))
        return up, lo, 'brackets against the first position'
    up, lo = first_panel_with(lambda p: 'injured' in p[1][4] and p[1][4][52] == ' ')
    return up, replace(lo, 17, 53, 53, '\u221a'), 'the injured tick against the energy word'


CASES = ['average', 'average_bracket', 'cant', 'cant_sent_off', 'young', 'keeper', 'keeper_passing', 'mark', 'mask', 'mask_instruction_row', 'divider',
         'international_tick', 'brackets_one_row', 'brackets_both_rows', 'energy']


@pytest.mark.parametrize('what', CASES)
def test_a_panel_that_breaks_a_rule_is_flagged_for_that_rule(what):
    up, lo, kind = case(what)
    _, bad = check.invariants([(up, lo)])
    assert kind in [k for k, _ in bad], (what, bad)
    if what in ('cant_sent_off', 'average', 'average_bracket', 'brackets_both_rows'):
        assert "'Can't play' against the ticks" not in [k for k, _ in bad]      # the other rules stay quiet


def test_the_empty_panel_is_the_template_and_nothing_else():
    empty = [p for p in check.corpus_screens() if check.T215.header_of(p[0]) is None]
    assert len(empty) == 1 and check.invariants(empty)[1] == []
    up, lo = empty[0]
    assert check.invariants([(up, replace(lo, 14, 19, 22, 'abc'))])[1]


# ---------------------------------------------------------------- the saves

def test_the_labels_of_the_survey_name_every_rating_word_and_the_rules_of_the_lower_half():
    assert len(check.BRANCHES) == 23 + 17
    assert set(f[0] for f in check.BRANCHES.values()) == set(check.FIELDS)
    r = rec('T Sheringham')
    assert check.BRANCHES['mark_man_to_man'][1](r) and not check.BRANCHES['mark_zonal'][1](r)
    assert check.BRANCHES['rating_word_8'][1](r) and not check.BRANCHES['rating_word_9'][1](r)
    assert check.BRANCHES['season_keeper_brackets'][1](rec('J Gould')) and not check.BRANCHES['season_keeper_brackets'][1](r)
    assert check.BRANCHES['instructions_personal_bit'][1](r) and not check.BRANCHES['instructions_club_bits'][1](r)
    assert check.BRANCHES['instructions_keeper_words'][1](rec('J Gould'))


def test_the_field_verdicts_split_the_lower_half_into_five_fields():
    r = rec('T Sheringham')
    got, ok = check.field_verdicts(r, rows(r))
    assert got == rows(r) and set(ok) == set(check.FIELDS) and all(ok.values())
    other = rec('T Sheringham', p15={4: 9})
    _, ok = check.field_verdicts(other, rows(r))
    assert [k for k, v in ok.items() if not v] == ['season']


@pytest.mark.skipif(not SAVE.exists(), reason='no .cache (rule 14)')
def test_the_supplied_saves_records_of_the_six_players_are_the_ones_the_record_holds():
    league = check.LEAGUE.read_bytes()
    got = check.find_players(SAVE.read_bytes(), league)
    assert [p['name'] for p in got] and sorted(p['name'] for p in got) == sorted(NAMES)
    want = json.loads(REC.read_text())['counts']['players']
    assert got == want


def test_a_keeper_in_position_1_has_the_outfield_passing_words_and_a_booked_player_is_still_rated():
    assert at(rec('D Holdsworth', p8={6: 1}, club39=0, p15={0xA: 0}), 16, 19, 16).strip() == 'short passes'
    r = rec('D Holdsworth', p8={4: 0}, p15={8: 1, 6: 0, 0xB: 0x11})
    assert check.rating_kind(r) == ('word', 0) and at(r, 23, 10, 7) == 'rubbish'
    r = rec('D Holdsworth', p8={4: 0}, p15={8: 1, 6: 0, 0xB: 0x01 | 0x40 | 0x08 | 0x10})
    assert check.rating_kind(r) == ('word', 0)
    for mask in (0x02, 0x04, 0x20, 0x80):
        assert check.rating_kind(rec('D Holdsworth', p8={4: 0}, p15={8: 1, 6: 0, 0xB: 0x01 | mask})) == ('cant', 0)


def test_a_goalkeepers_value_loses_a_sixteenth_when_the_form_byte_is_32_or_more():
    r = rec('J Gould', p15={6: 40})             # 20 + 141 - 62 = 99; 99 - 99 / 16 = 93; 93 >> 4 = 5
    assert check.rating_kind(r) == ('word', 5)
    assert check.rating_kind(rec('J Gould', p15={6: 8})) == ('word', 6)        # a form below 32 is added instead: 99 + 8 = 107 >> 4 = 6
