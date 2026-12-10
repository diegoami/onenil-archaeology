"""T219 (F216): the human managers' cup draw and results screen 06E8:1B31: the blocks, the titles, the match and leg lines, the aggregate, the ticks, the round-1 layout, the group lists."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t219_check", ROOT / "runs/T219/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T219/draw-r0001.json'


def entry(home, away, goals=None, leg1=None, leg2=None, ticks=()):
    return {'home': home, 'away': away, 'goals': goals, 'ticks': list(ticks), 'leg1': leg1, 'leg2': leg2}


def screen(lines):
    return '\n'.join(lines)


# ---------------------------------------------------------------- the listing

def test_the_cited_instructions_the_tables_and_the_strings_are_pinned():
    assert check.listing_errors() == [] and check.table_errors() == [] and check.text_errors() == []
    assert len(check.CITED) == 1168 and len(check.TABLE_SHAS) == 7 and len(check.TEXTS) == 8 and len(check.BYTES) == 3
    assert {c[0] for c in check.CITED} == {'seg_06E8_03.asm', 'seg_1B55_02.asm', 'seg_1B55_03.asm', 'seg_232A_01.asm'}


def test_a_changed_instruction_table_or_string_is_refused(monkeypatch):
    name, addr, text = check.CITED[30]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0xA26A, 64), '0' * 64)
    assert check.table_errors() == ['DS:A26A']
    monkeypatch.setattr(check, 'TEXTS', [('seg_1B55_03.asm', '18A3', 'x')])
    monkeypatch.setattr(check, 'BYTES', [('seg_1B55_03.asm', '167B', '01 77')])
    assert check.text_errors() == ['seg_1B55_03.asm 18A3', 'seg_1B55_03.asm 167B']


# ---------------------------------------------------------------- the tables, the titles

def test_the_tables_of_the_blocks():
    ds = check.DS
    assert [ds[0x33C + i] for i in range(5)] == [14, 18, 25, 31, 37]            # the League Cup's weeks
    assert [ds[0x342 + i] for i in range(5)] == [29, 35, 41, 46, 51]            # the FA Cup's
    assert [ds[0x347 + k] for k in range(1, 6)] == [2, 2, 13, 21, 21]           # the rows of the blocks
    assert [ds[0x34D + k] for k in range(1, 6)] == [19, 59, 59, 19, 59]         # the columns
    assert [ds[0x354], ds[0x355]] == [12, 0]                                    # the rows at which the lists of the two groups start


def test_the_names_of_the_competitions_and_of_the_rounds():
    assert {k: check.NAMES[k] for k in (3, 4, 6, 7, 8)} == {3: 'League Cup', 4: 'FA Cup', 6: 'Eurpn Cup', 7: 'Cup Win.', 8: 'UEFA Cup'}
    assert [check.round_name(7, w) for w in (0xA, 0x14, 0x12, 0x1B, 0x27, 0x30)] == ['Round 1', 'Round 2', 'Round 3', 'Quarter Finals', 'Semi Finals', 'Final']
    assert [check.round_name(7, w) for w in (0xC, 0x16, 0x23, 0x21, 0x2B, 0x35)] == ['Round 1', 'Round 2', 'Round 3', 'Quarter Finals', 'Semi Finals', 'Final']
    assert [check.round_name(3, w) for w in (8, 0x17, 0xE, 0x1D, 0x19, 0x29, 0x1F, 0x2E)] == ['Round 1', 'Round 1', 'Round 2', 'Round 2', 'Quarter Finals', 'Quarter Finals', 'Semi Finals', 'Semi Finals']
    assert [check.round_name(3, w) for w in (0x25, 0x33, 0x39, 0x30)] == [''] * 4         # the final is named for the kind 7 alone
    assert [check.round_name(7, w) for w in (0x25, 0x33, 0x39)] == ['Final'] * 3
    assert check.round_name(7, 0) == check.round_name(7, 0x40) == ''


def test_a_title_is_the_name_a_space_and_the_round_cut_at_30(monkeypatch):
    assert check.title(7, 0x14) == 'Cup Win. Round 2'
    assert check.title(3, 0x1B) == 'League Cup Quarter Finals'
    assert check.title(6, 0x39) == 'Eurpn Cup '
    assert check.title(4, 0x1B) == 'FA Cup Quarter Finals'
    monkeypatch.setitem(check.NAMES, 4, 'x' * 20)
    assert check.title(4, 0x1B) == 'x' * 20 + ' Quarter F' and len(check.title(4, 0x1B)) == 30


# ---------------------------------------------------------------- the blocks of a game week

def test_the_blocks_of_the_league_cup_and_the_fa_cup():
    assert check.blocks(3, 0) == [(14, 0, 2, 19)]
    assert check.blocks(3, 13) == [(14, 0, 2, 19)]
    assert check.blocks(3, 14) == [(14, 0, 2, 19), (18, 0, 2, 59)]
    assert [b[:1] + b[2:] for b in check.blocks(3, 30)] == [(14, 2, 19), (18, 2, 59), (25, 13, 59), (31, 21, 19)]
    assert len(check.blocks(3, 31)) == 5
    assert [b[:1] + b[2:] for b in check.blocks(3, 60)] == [(14, 2, 19), (18, 2, 59), (25, 13, 59), (31, 21, 19), (37, 21, 59)]
    assert check.blocks(4, 28) == [(29, 0, 2, 19)]
    assert check.blocks(4, 29) == [(29, 0, 2, 19), (35, 0, 2, 59)]
    assert check.blocks(4, 51)[-1] == (51, 0, 21, 59) and len(check.blocks(4, 51)) == 5
    assert all(flag == 0 for gw in range(61) for k in (3, 4) for _, flag, _, _ in check.blocks(k, gw))


def test_the_blocks_of_the_other_competitions_come_in_four_steps():
    for kind in (7, 8):
        assert check.blocks(kind, 0xB) == []
        assert check.blocks(kind, 0xC) == [(0x14, 0x16, 2, 19)]
        assert check.blocks(kind, 0x15) == [(0x14, 0x16, 2, 19)]
        assert check.blocks(kind, 0x16) == [(0x14, 0x16, 2, 19), (0x1B, 0x21, 2, 59)]
        assert check.blocks(kind, 0x21)[2] == (0x27, 0x2B, 13, 59)
        assert len(check.blocks(kind, 0x2A)) == 3
        assert len(check.blocks(kind, 0x2B)) == 4
    assert check.blocks(7, 0x2B)[3] == (0x30, 0, 21, 59)             # the Cup Winners' Cup final is one match
    assert check.blocks(8, 0x2B)[3] == (0x30, 0x35, 21, 59)          # the UEFA Cup's two legs


def test_the_blocks_of_the_european_cup():
    assert check.blocks(6, 0) == [(0x14, 0x16, 2, 19)]
    assert check.blocks(6, 0x34) == [(0x14, 0x16, 2, 19)]
    assert check.blocks(6, 0x35) == [(0x14, 0x16, 2, 19), (0x39, 0, 0x17, 19)]


def test_a_group_week_is_a_week_of_the_kind_5_between_0x16_and_0x39():
    assert [w for w in range(64) if check.group_week(w)] == [27, 33, 39, 43, 48, 53]
    assert [w for w in range(0x17, 0x39) if check.DS[0xA26A + w] == 5] == [27, 33, 39, 43, 48, 53]
    assert check.DS[0xA26A + 0x14] == check.DS[0xA26A + 0x16] == 5 and not check.group_week(0x14) and not check.group_week(0x16)
    assert check.DS[0xA26A + 0x39] == 5 and not check.group_week(0x39)


def test_the_prompt_rows():
    p = check.prompt_rows()
    assert p['draw'] == '   CUP DRAW'.ljust(63) + 'press any key' and p['results'] == '   RESULTS'.ljust(63) + 'press any key'


# ---------------------------------------------------------------- the lines

def test_the_canvas_left_and_right_alignment():
    cv = check.Canvas()
    cv.left(3, 5, 'abc')
    cv.right(4, 5, 'abc')
    assert cv.lines()[2] == '    abc' and cv.lines()[3] == '  abc'
    assert len(cv.lines()) == 25 and cv.lines()[0] == ''


def test_the_aggregate_crosses_the_sides_of_the_second_leg():
    assert check.agg((3, 2), (0, 1)) == (4, 2)
    assert check.agg((0, 0), (5, 1)) == (1, 5)
    assert check.shown((3, 2), None) == (3, 2) and check.shown((3, 2), (0, 1)) == (4, 2)
    assert check.shown((0, 0), (0, 0)) == (0, 0)


def match_line(e, flagged=False, row=3, col=19):
    cv = check.Canvas()
    check.draw_match(cv, row, col, e, flagged)
    return cv.lines()[row - 1]


def test_a_match_line_has_two_dashed_fields_a_v_and_the_goals():
    line = match_line(entry('Ajax', 'Roma', goals=(3, 2)))
    assert line == ' -----------Ajax  3v2  Roma-----------'
    assert line[1:16] == '-' * 11 + 'Ajax' and line[16:18] == '  ' and line[18] == '3' and line[19] == 'v' and line[20] == '2' and line[23:] == 'Roma' + '-' * 11
    assert match_line(entry('Ajax', 'Roma')) == ' -----------Ajax   v   Roma-----------'
    assert match_line(entry('Ajax', 'Roma', goals=(10, 12))).split('Ajax')[1][:6] == ' 10v12'


def test_a_name_of_15_cells_has_no_dashes():
    line = match_line(entry('Eendracht Aalst', 'Aalborg'))
    assert line == ' Eendracht Aalst   v   Aalborg--------'


def test_a_tick_is_drawn_on_the_side_that_won():
    assert match_line(entry('Ajax', 'Roma', goals=(1, 0), ticks=['home'])) == ' -----------Ajax√ 1v0  Roma-----------'
    assert match_line(entry('Ajax', 'Roma', goals=(0, 1), ticks=['away'])) == ' -----------Ajax  0v1 √Roma-----------'
    assert match_line(entry('Ajax', 'Roma', goals=(1, 1), ticks=['home', 'away'])).count('√') == 2


def test_a_two_leg_match_line_shows_the_first_leg_then_the_aggregate():
    e = entry('Ajax', 'Roma', leg1=(3, 2))
    assert match_line(e, True) == ' -----------Ajax  3v2  Roma-----------'
    e['leg2'] = (0, 1)
    assert match_line(e, True) == ' -----------Ajax  4v2  Roma-----------'
    assert match_line(entry('Ajax', 'Roma', goals=(7, 7)), True) == ' -----------Ajax   v   Roma-----------'        # no first leg, no score


def test_the_leg_line():
    cv = check.Canvas()
    check.draw_legs(cv, 4, 19, entry('A', 'B', leg1=(3, 2), leg2=(0, 1)))
    assert cv.lines()[3] == ' 1st leg: 3v2     2nd leg: 0v1'
    cv = check.Canvas()
    check.draw_legs(cv, 4, 19, entry('A', 'B', leg1=(10, 2)))
    assert cv.lines()[3] == ' 1st leg:10v2     2nd leg:  v'
    cv = check.Canvas()
    check.draw_legs(cv, 4, 59, entry('A', 'B'))
    assert cv.lines()[3] == ' ' * 41 + '1st leg:  v      2nd leg:  v'


# ---------------------------------------------------------------- the whole screen

def draw_blocks(kind, gw, entries, prompt='draw', groups=((), ())):
    return check.draw(kind, gw, entries, prompt, groups)


def test_a_block_has_its_title_above_its_matches():
    es = [[entry('Ajax', 'Roma', leg1=(3, 2), leg2=(0, 1), ticks=['home']), entry('Lazio', 'Parma')]]
    lines = draw_blocks(7, 0xC, es, 'results')
    assert lines[0] == 'Cup Win. Round 2' and lines[1] == ''
    assert lines[2] == ' -----------Ajax√ 4v2  Roma-----------'
    assert lines[3] == ' 1st leg: 3v2     2nd leg: 0v1'
    assert lines[4] == ' ----------Lazio   v   Parma----------' and lines[5] == ' 1st leg:  v      2nd leg:  v'
    assert lines[24] == check.prompt_rows()['results'] and len(lines) == 25
    assert all(ln == '' for ln in lines[6:24])


def test_a_block_without_matches_prints_no_title():
    assert draw_blocks(7, 0x16, [[], []], 'draw')[:24] == [''] * 24
    lines = draw_blocks(7, 0x16, [[], [entry('A', 'B')]])
    assert lines[0] == ' ' * 40 + 'Cup Win. Quarter Finals'
    assert lines[2] == ' ' * 41 + '--------------A   v   B--------------'
    assert lines[3] == ' ' * 41 + '1st leg:  v      2nd leg:  v'


def test_the_second_block_is_in_the_right_column():
    es = [[entry('Ajax', 'Roma', leg1=(1, 0))], [entry('Lazio', 'Parma', leg1=(2, 2))]]
    lines = draw_blocks(7, 0x16, es)
    assert lines[0] == 'Cup Win. Round 2' + ' ' * 24 + 'Cup Win. Quarter Finals'
    assert lines[2] == ' -----------Ajax  1v0  Roma-----------   ----------Lazio  2v2  Parma----------'
    assert lines[3] == ' 1st leg: 1v0     2nd leg:  v            1st leg: 2v2     2nd leg:  v'


def test_the_league_cup_blocks_are_single_lines_at_the_table_rows():
    es = [[entry('A', 'B', goals=(1, 0))], [entry('C', 'D')], [entry('E', 'F')], [entry('G', 'H')], [entry('I', 'J')]]
    lines = draw_blocks(3, 60, es)
    assert lines[0] == 'League Cup Round 2' + ' ' * 22 + 'League Cup Round 3'
    assert lines[2] == ' --------------A  1v0  B--------------   --------------C   v   D--------------'
    assert lines[11] == ' ' * 40 + 'League Cup Quarter Finals' and lines[12] == ''
    assert lines[13] == ' ' * 41 + '--------------E   v   F--------------'
    assert lines[19] == 'League Cup Semi Finals' + ' ' * 18 + 'League Cup'
    assert lines[21] == ' --------------G   v   H--------------   --------------I   v   J--------------'
    assert [i for i, ln in enumerate(lines[:24]) if ln] == [0, 2, 11, 13, 19, 21]


def test_a_round_1_screen_runs_in_two_columns():
    es = [entry(f'H{i}', f'A{i}', goals=(1, 0)) for i in range(17)]
    lines = check.draw_round1(7, 0xA, False, es, 'draw')
    assert lines[0] == '' and lines[1] == 'Cup Win. Round 1' and lines[2:5] == [''] * 3
    assert lines[5] == ' -------------H0  1v0  A0-------------   ------------H16  1v0  A16------------'
    assert lines[20] == ' ------------H15  1v0  A15------------'
    assert lines[21] == '' and lines[24] == check.prompt_rows()['draw']


def test_a_flagged_round_1_screen_takes_two_rows_a_tie():
    es = [entry(f'H{i}', f'A{i}', leg1=(1, 0)) for i in range(9)]
    lines = check.draw_round1(8, 0xA, True, es, 'results')
    assert lines[5] == ' -------------H0  1v0  A0-------------   -------------H8  1v0  A8-------------'
    assert lines[6] == ' 1st leg: 1v0     2nd leg:  v            1st leg: 1v0     2nd leg:  v'
    assert lines[19].startswith(' -------------H7') and lines[20].startswith(' 1st leg: 1v0') and lines[21] == ''
    assert lines[7].startswith(' -------------H1')


# ---------------------------------------------------------------- the european cup's group lists

def test_the_group_lists_start_at_the_rows_of_the_table():
    assert check.GROUP_ROWS == {1: 0, 5: 12}
    g1 = [entry(f'A{i}', f'B{i}') for i in range(3)]
    g2 = [entry(f'C{i}', f'D{i}', goals=(1, 1)) for i in range(2)]
    lines = draw_blocks(6, 27, [[]], 'draw', (g1, g2))
    assert [i for i, ln in enumerate(lines[:24]) if ln] == [0, 1, 2, 12, 13]
    assert lines[0] == ' ' * 41 + '-------------A0   v   B0-------------' and lines[2].strip() == '-------------A2   v   B2-------------'
    assert lines[12] == ' ' * 41 + '-------------C0  1v1  D0-------------' and lines[13].strip().startswith('-------------C1')


# ---------------------------------------------------------------- the parse

def test_goals_of_a_match_line():
    assert check.parse_goals(' 3', '2 ') == (3, 2)
    assert check.parse_goals('10', '12') == (10, 12)
    assert check.parse_goals('  ', '  ') is None
    assert check.parse_goals(' 3', '  ') is False and check.parse_goals('  ', '2 ') is False
    assert check.parse_goals('3 ', '2 ') is False and check.parse_goals(' x', '2 ') is False


def test_a_match_line_is_parsed_back():
    e = check.parse_match(' -----------Ajax√ 4v2  Roma-----------', 19)
    assert e == entry('Ajax', 'Roma', goals=(4, 2), ticks=['home'])
    assert check.parse_match(' Eendracht Aalst   v   Aalborg--------', 19)['home'] == 'Eendracht Aalst'
    assert check.parse_match(' -----------Ajax  0v1 √Roma-----------', 19)['ticks'] == ['away']
    for bad in ('', ' ' * 38, ' -----------Ajax   w   Roma-----------', ' -----------Ajax  3v   Roma-----------', ' ----------Ajax   v   Roma-----------',
                ' -----------Ajax   v   Roma----------', ' -----------Ajax x 4v2  Roma-----------', ' -----------Ajax! 4v2  Roma-----------'):
        assert check.parse_match(bad, 19) is None, bad


def test_a_leg_line_is_parsed_back():
    e = entry('A', 'B')
    assert check.parse_legs(' 1st leg: 3v2     2nd leg: 0v1', 19, e) is True and (e['leg1'], e['leg2']) == ((3, 2), (0, 1))
    e = entry('A', 'B')
    assert check.parse_legs(' 1st leg:  v      2nd leg:  v', 19, e) is True and (e['leg1'], e['leg2']) == (None, None)
    e = entry('A', 'B')
    assert check.parse_legs(' 1st leg: 3v2     2nd leg:  v', 19, e) is True and (e['leg1'], e['leg2']) == ((3, 2), None)
    assert check.parse_legs(' 1st leg: 3v2     2nd leg: 0v', 19, entry('A', 'B')) is False
    assert check.parse_legs(' 1st leg: 3v2     3rd leg: 0v1', 19, entry('A', 'B')) is False
    assert check.parse_legs('', 19, entry('A', 'B')) is False


# ---------------------------------------------------------------- explanation

def test_a_drawn_screen_is_explained_by_the_week_that_draws_it():
    es = [[entry('Ajax', 'Roma', leg1=(3, 2), leg2=(0, 1), ticks=['home']), entry('Lazio', 'Parma', leg1=(1, 1))]]
    text = screen(draw_blocks(7, 0xC, es, 'results'))
    kind, prompt, weeks = check.explain(text)
    assert (kind, prompt) == (7, 'results')
    assert [w[0] for w in weeks] == list(range(0xC, 61))        # later weeks add blocks that have no matches, and a block without matches prints nothing
    first, second = weeks[0][1][0]
    assert (first['home'], first['away'], first['leg1'], first['leg2'], first['goals'], first['ticks']) == ('Ajax', 'Roma', (3, 2), (0, 1), (4, 2), ['home'])
    assert (second['leg1'], second['leg2'], second['goals']) == ((1, 1), None, (1, 1)) and weeks[0][2] == [[], []]


def test_each_competition_is_explained():
    for kind, gw in ((3, 14), (4, 29), (8, 0x16), (6, 0x15)):
        blks = check.blocks(kind, gw)
        es = [[entry(f'H{k}', f'A{k}', goals=(2, 1))] for k, _ in enumerate(blks)]
        if kind in (7, 8) or kind == 6:
            es = [[entry(f'H{k}', f'A{k}', leg1=(2, 1))] for k, _ in enumerate(blks)]
        res = check.explain(screen(draw_blocks(kind, gw, es)))
        assert res and res[0] == kind and gw in [w[0] for w in res[2]]


def test_a_group_screen_needs_a_group_week():
    g1 = [entry(f'A{i}', f'B{i}', goals=(1, 0)) for i in range(4)]
    g2 = [entry(f'C{i}', f'D{i}') for i in range(3)]
    es = [[entry('Juve', 'Roma', leg1=(1, 0), leg2=(0, 0))]]
    res = check.explain(screen(draw_blocks(6, 27, es, 'results', (g1, g2))))
    assert res and [w[0] for w in res[2]] == [27, 33, 39, 43, 48, 53]
    assert res[2][0][2] == [g1, g2]
    plain = check.explain(screen(draw_blocks(6, 0x15, es, 'results')))
    assert plain and [w[0] for w in plain[2]] == list(range(61)) and plain[2][0][2] == [[], []]        # no list: every week draws it


def test_a_screen_no_layout_draws_is_refused():
    es = [[entry('Ajax', 'Roma', leg1=(3, 2))]]
    good = draw_blocks(7, 0xC, es)
    assert check.explain(screen(good)) is not None
    for mutate in (
        lambda ls: ls[:0] + ['Cup Win. Round 3'] + ls[1:],                           # the title of another round
        lambda ls: ['UEFA Cap Round 2'] + ls[1:],                                    # a title of no competition
        lambda ls: ls[:2] + [ls[2].replace('v', 'w', 1)] + ls[3:],                   # the v
        lambda ls: ls[:3] + [ls[3].replace('1st', '1xt')] + ls[4:],                  # the leg label
        lambda ls: ls[:24] + [ls[24].replace('CUP DRAW', 'CUP DRAX')],               # the prompt
        lambda ls: ls[:10] + ['stray'] + ls[11:],                                    # text outside the layout
        lambda ls: ls[:1] + ['x'] + ls[2:],                                          # text between the title and the matches
        lambda ls: ls[:2] + [ls[2].replace(' 3v2', ' 3v3')] + ls[3:],                # the first leg's score on the match line differs from the leg line
        lambda ls: ls[:2] + [ls[2].replace('Roma', 'Roma√')] + ls[3:],               # a tick where no tick is drawn
        lambda ls: ls[:0] + ['Cup Win. Round 2' + ' ' * 24 + 'x'] + ls[1:],           # text where a second title would start
    ):
        assert check.explain(screen(mutate(list(good)))) is None
    assert check.explain('') is None and check.explain('CUP DRAW') is None


def test_the_round_1_layout_explains_the_round_1_screens_and_not_the_other():
    es = [entry(f'H{i}', f'A{i}', goals=(1, 0)) for i in range(17)]
    text = screen(check.draw_round1(7, 0xA, False, es, 'results'))
    kind, prompt, weeks, flagged = check.explain_round1(text)
    assert (kind, prompt, flagged) == (7, 'results', False) and 0xA in weeks and 0xC in weeks and 0x17 in weeks
    assert check.explain(text) is None
    es2 = [entry(f'H{i}', f'A{i}', leg1=(1, 0)) for i in range(9)]
    text2 = screen(check.draw_round1(8, 0xA, True, es2, 'draw'))
    assert check.explain_round1(text2)[3] is True and check.explain(text2) is None
    assert check.explain_round1(text2.replace('1st leg', '1st lag')) is None
    assert check.explain_round1('') is None


def test_a_round_1_screen_with_a_wrong_title_week_has_no_week():
    es = [entry('H', 'A')]
    text = screen(check.draw_round1(3, 0xA, False, es, 'draw'))
    assert check.explain_round1(text.replace('Round 1', 'Round 2')) is not None
    weeks = check.explain_round1(text)[2]
    assert 0xA in weeks and 0x14 not in weeks
    assert check.explain_round1(text.replace('Round 1', 'Round 9')) is None


# ---------------------------------------------------------------- the corpus

def test_the_competition_of_a_screen_is_the_one_its_title_names():
    assert check.kind_of(['League Cup Round 1'] + [''] * 24) == 3
    assert check.kind_of([''] * 3 + [' ' * 40 + 'UEFA Cup Round 2'] + [''] * 21) == 8
    assert check.kind_of(['League Cup Round 1', 'FA Cup Round 1'] + [''] * 23) is None
    assert check.kind_of([''] * 25) is None


def test_every_committed_screen_is_drawn_by_the_layout():
    screens = check.corpus_screens()
    assert len(screens) == 63
    counts, bad = check.invariants(screens)
    assert bad == []
    assert counts['screens'] == 63 and counts['both families'] == 0
    assert (counts['blocks kind 3'], counts['blocks kind 4'], counts['blocks kind 6'], counts['blocks kind 7'], counts['blocks kind 8']) == (10, 10, 12, 11, 12)
    assert counts['group matches'] == 216 and counts['second legs played'] == 299


def test_the_record_holds_the_counts():
    rec = json.loads(REC.read_text())
    assert rec['task'] == 'T219'
    counts, bad = check.invariants(check.corpus_screens())
    assert rec['counts'] == counts and bad == []


def test_a_committed_screen_with_a_character_changed_in_the_title_or_the_prompt_is_not_drawn():
    for text, _ in check.corpus_screens():
        lines = text.split('\n')
        title_row = next(i for i, ln in enumerate(lines) if ln and not ln.startswith(' '))
        for i in (title_row, len(lines) - 1):
            bad = list(lines)
            bad[i] = bad[i][:4] + '#' + bad[i][5:]
            assert check.explain('\n'.join(bad)) is None and check.explain_round1('\n'.join(bad)) is None


def test_a_committed_screen_with_a_stray_line_is_not_drawn():
    for text, _ in check.corpus_screens():
        lines = text.split('\n') + [''] * 25
        lines[23] = 'stray'
        bad = '\n'.join(lines[:25])
        assert check.explain(bad) is None and check.explain_round1(bad) is None


def test_an_ambiguous_set_of_weeks_is_all_listed():
    # a screen the layout draws for several game weeks lists them all (the weeks of one step of 192D)
    text = screen(draw_blocks(8, 0xC, [[entry('A', 'B', leg1=(1, 0))]]))
    assert [w[0] for w in check.explain(text)[2]] == list(range(0xC, 61))
    text = screen(draw_blocks(3, 0, [[entry('A', 'B', goals=(1, 0))]]))
    assert [w[0] for w in check.explain(text)[2]] == list(range(61))
    text = screen(draw_blocks(7, 0x16, [[entry('A', 'B', leg1=(1, 0))], [entry('C', 'D', leg1=(1, 0))]]))
    assert [w[0] for w in check.explain(text)[2]] == list(range(0x16, 61))        # the second block needs the week 0x16


# ---------------------------------------------------------------- boundaries

def test_the_steps_of_the_blocks_begin_at_their_game_week():
    for kind in (7, 8):
        assert [len(check.blocks(kind, gw)) for gw in (0xB, 0xC, 0x15, 0x16, 0x20, 0x21, 0x2A, 0x2B, 60)] == [0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_an_unflagged_entry_shows_its_own_goals_and_a_flagged_one_its_legs():
    assert match_line(entry('A', 'B', goals=(2, 1), leg1=(5, 5)), False).split('A')[1][:6] == '  2v1 '
    assert match_line(entry('A', 'B', goals=(2, 1), leg1=(5, 5)), True).split('A')[1][:6] == '  5v5 '
    assert match_line(entry('A', 'B', goals=(2, 1)), True).split('A')[1][:6] == '   v  '


def test_the_legs_of_a_leg_line_have_up_to_two_digits_and_nothing_after():
    e = entry('A', 'B')
    assert check.parse_legs(' 1st leg:10v12    2nd leg:11v10', 19, e) is True and (e['leg1'], e['leg2']) == ((10, 12), (11, 10))
    assert check.parse_legs(' 1st leg: 3v2 x   2nd leg:  v', 19, entry('A', 'B')) is False
    assert check.parse_legs(' 1st leg: 3v2     2nd leg: 0v1 x', 19, entry('A', 'B')) is False
    assert check.parse_legs(' 1st leg: 3v2     2nd leg: 0v1z', 19, entry('A', 'B')) is False
    assert check.parse_legs(' 1st leg: 3v1234  2nd leg:  v', 19, entry('A', 'B')) is False


def test_the_columns_of_a_block_are_read_at_its_column():
    e = check.parse_match(' ' * 41 + '-----------Ajax  3v2  Roma-----------', 59)
    assert e and (e['home'], e['away'], e['goals']) == ('Ajax', 'Roma', (3, 2))
    assert check.parse_match(' ' * 41 + '-----------Ajax  3v2  Roma-----------', 19) is None
    e = entry('A', 'B')
    assert check.parse_legs(' ' * 41 + '1st leg: 3v2     2nd leg: 0v1', 59, e) and e['leg2'] == (0, 1)
    assert check.region('0123456789' * 8, 19) == ('0123456789' * 8)[1:38]


def test_rows_24_and_25_of_a_screen_belong_to_the_layout():
    lines = ['FA Cup Round 1'] + [''] * 23 + ['League Cup x']
    assert check.kind_of(lines) == 4                      # the last row is the prompt's
    assert check.kind_of([''] * 23 + ['FA Cup Round 1', '']) == 4
    assert check.kind_of([''] * 24 + ['FA Cup Round 1']) is None


def test_an_empty_round_name_and_the_range_of_the_weeks_of_the_round_1_layout():
    text = screen(check.draw_round1(3, 0xA, False, [entry('H', 'A')], 'draw'))
    assert check.explain_round1(text)[2] == [8, 0xA, 0xC, 0x17]
    blank = screen(check.draw_round1(3, 0x25, False, [entry('H', 'A')], 'draw'))        # no round name for the League Cup's week 0x25
    weeks = check.explain_round1(blank)[2]
    assert weeks[0] == 0 and weeks[-1] == 0x3F and 0x25 in weeks and 0x40 not in weeks
    assert len(weeks) == 64 - len([w for w in range(0x40) if check.round_name(3, w)])


def test_a_screen_with_a_line_beyond_the_25th_is_refused():
    good = draw_blocks(7, 0xC, [[entry('Ajax', 'Roma', leg1=(3, 2))]])
    assert check.explain(screen(good)) is not None
    assert check.explain(screen(good) + '\nextra') is None
    r1 = check.draw_round1(7, 0xA, False, [entry('H', 'A')], 'draw')
    assert check.explain_round1(screen(r1)) is not None and check.explain_round1(screen(r1) + '\nextra') is None


def test_the_first_block_may_have_no_matches():
    text = screen(draw_blocks(7, 0x16, [[], [entry('A', 'B', leg1=(1, 0))]]))
    res = check.explain(text)
    assert res and [w[0] for w in res[2]] == list(range(0x16, 61)) and res[2][0][1][0] == []


def test_the_corpus_is_the_draw_and_results_screens_of_the_step_records(tmp_path, monkeypatch):
    runs = tmp_path / 'runs' / 'x'
    runs.mkdir(parents=True)
    ok = 'CUP DRAW'
    (runs / 'step-0001.json').write_text(json.dumps({'text': 'League Cup Round 1\n\n   CUP DRAW   press any key'}))
    (runs / 'step-0002.json').write_text(json.dumps({'text': 'League Cup Round 1\n\n   CUP DRAW   press any key'}))             # the same screen
    (runs / 'step-0003.json').write_text(json.dumps({'text': 'x\n   RESULTS    press any key'}))
    (runs / 'step-0004.json').write_text(json.dumps({'text': 'x\n   OTHER      press any key'}))                               # another prompt
    (runs / 'step-0005.json').write_text(json.dumps({'text': 'x\n   RESULTS'}))                                              # no 'press any key'
    (runs / 'step-0006.json').write_text(json.dumps(['press any key']))                                                      # not an object
    (runs / 'step-0007.json').write_text(json.dumps({'note': 'press any key'}))                                              # no text
    (runs / 'other.json').write_text(json.dumps({'text': 'x\n   CUP DRAW  press any key'}))                                  # not a step record
    monkeypatch.setattr(check, 'ROOT', tmp_path)
    got = check.corpus_screens()
    assert [(t.split('\n')[-1].strip()[:7], f) for t, f in got] == [('CUP DRA', 'runs/x/step-0001.json'), ('RESULTS', 'runs/x/step-0003.json')]
