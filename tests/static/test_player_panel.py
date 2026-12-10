"""T215 (F212): the upper half of the PLAYER DETAILS panel 0AB9:8D6F: the strings it writes, their cells and the rules behind them."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t215_check", ROOT / "runs/T215/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

REC = ROOT / 'runs/T215/panel-r0001.json'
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


def rows_of(r):
    return check.panel_rows(r)


def at(rows, row, col, n):
    """n characters of the panel from (row, col), rows from 2 and columns from 1."""
    return rows[row - 2][col - 1:col - 1 + n]


def cells(r):
    return {(row, col): (text, align) for row, col, text, align in check.placements(r)}


def test_the_cited_instructions_the_tables_and_the_texts_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == [] and check.text_errors() == []
    assert len(check.CITED) == 1002 and len(check.TABLE_SHAS) == 11


def test_a_changed_cited_instruction_a_table_or_a_text_is_refused(monkeypatch):
    name, addr, text = check.CITED[200]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']
    monkeypatch.setitem(check.TABLE_SHAS, (0x93E4 - 0x89, 149), '0' * 64)
    assert check.table_errors() == ['DS:935B']
    monkeypatch.setattr(check, 'TEXTS', [('seg_0AB9_14.asm', '8D54', '(Retiring this year')])
    assert check.text_errors() == ['seg_0AB9_14.asm 8D54']


def test_the_six_players_of_t50_are_written_exactly_from_their_decoded_records():
    p = players()
    assert sorted(p) == sorted(NAMES)
    assert check.replay_players(list(p.values())) == []
    assert all(len(rows_of(x['rec'])) == 11 and all(len(r) == 54 for r in rows_of(x['rec'])) for x in p.values())


def test_the_replay_fails_when_a_decoded_value_or_a_step_changes():
    p = players()
    q = copy.deepcopy(p['T Sheringham'])
    q['rec']['pid'] += 1                        # the foot follows the id mod 3
    assert check.replay_players([q]) == ['T Sheringham']
    q = copy.deepcopy(p['M Hooper'])
    q['rec']['pool'] += 1                       # the height follows the pool byte
    assert check.replay_players([q]) == ['M Hooper']
    q = copy.deepcopy(p['J Gould'])
    q['step'] += 1
    assert check.replay_players([q]) == ['J Gould']


def test_the_screens_of_t50_are_what_the_replay_compares_with():
    s = check.t50_panels()
    assert len(s) == 7 and s[('T Sheringham', 28, 'Tottenham H')][0] == 52
    assert check.header_of(s[('J Gould', 26, 'Coventry City')][1]) == ('J Gould', 26, 'Coventry City')
    assert check.panel_of('no panel') is None and check.header_of(['no header']) is None
    assert check.panel_of('┌─PLAYER DETAILS──┐\n│ T Sheringham    Age 28  Team Tottenham H---- │') is None


def test_the_template_is_the_panel_of_the_empty_id():
    t = check.template()
    assert len(t) == 25 and all(len(r) == 54 for r in t) and t[0].startswith('┌─PLAYER DETAILS') and 'Confidence' in t[5]
    assert t[5][13:29] == '■' * 16 and t[8][13:29] == "■" * 16


def test_the_surname_is_cut_at_ten_letters():
    assert check.surname('Sheringham') == 'Sheringham' and check.surname('Papadopoulos') == 'Papadopoul' and check.surname('Gould') == 'Gould'
    assert at(rows_of(rec(surname='Papadopoulos')), 2, 5, 12) == 'Papadopoul  '


@pytest.mark.parametrize('n,text', [(0, '0'), (7, '7'), (999, '999'), (1000, '1,000'), (12345, '12,345'), (123456, '123,456'), (860000, '860,000'), (1350000, '1,350,000'),
                                    (99999999, '99,999,999'), (100000000, '100,000,000'), (1000000000, '1,000,000,000')])
def test_the_number_has_a_comma_before_each_three_digits(n, text):
    assert check.commas(n) == text


def test_a_negative_number_gets_no_comma_after_the_minus():
    assert check.commas(-120) == '-120' and check.commas(-1200) == '-1,200' and check.commas(-120000) == '-120,000'


def test_the_wage_is_twice_the_word_as_a_word(monkeypatch):
    r = rec()
    assert check.wage(r['p15']) == 2 * check.T211.WORDS[r['p15'][9]] == 1720
    monkeypatch.setattr(check.T211, 'WORDS', [40000] * 256)
    assert check.wage(r['p15']) == 80000 & 0xFFFF == 14464
    assert at(rows_of(r), 4, 47, 5) == '14464'


def test_the_height_is_a_base_by_position_plus_the_pool_byte_mod_six():
    assert [check.height([0, 0, 0, 0, 0, 0, 0, pos], 0) for pos in range(14)] == [71, 68, 71, 67, 67, 67, 68, 67, 67, 67, 65, 65, 71, 67]
    assert [check.height([0] * 8, pool) for pool in range(8)] == [71, 72, 73, 74, 75, 76, 71, 72]
    assert check.height([0] * 7 + [4], 5) == 72


def test_the_feet_and_the_inches_stand_where_the_code_puts_them():
    r = rec('J Gould')                                     # 6' 1"
    rows = rows_of(r)
    assert at(rows, 4, 27, 12) == "Height 6' 1\"" and cells(r)[(4, 34)] == ('6', 'L') and cells(r)[(4, 37)] == ('1', 'R')
    r = rec('M Hooper')                                    # 5'11": two digits end on the column
    rows = rows_of(r)
    assert at(rows, 4, 27, 12) == "Height 5'11\"" and cells(r)[(4, 37)] == ('11', 'R')
    r = rec('T Sheringham')
    assert at(rows_of(r), 4, 27, 12) == "Height 5' 7\""


ROW0 = [1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1]      # the ids that are 0 or 2 mod 3 (DS:12BA = 0, 1, 0)
ROW1 = [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]      # the ids that are 1 mod 3


@pytest.mark.parametrize('pid', [3, 4, 5, 6, 7, 8, 2118, 2581, 1971])
def test_the_foot_is_a_table_row_by_the_id_mod_three(pid):
    row = ROW1 if pid % 3 == 1 else ROW0
    assert [check.foot(pid, [0, 0, 0, 0, 0, 0, 0, pos]) for pos in range(14)] == row


def test_the_foot_word_ends_on_column_42():
    r = rec('J Gould')
    assert cells(r)[(6, 42)] == ('right', 'R') and at(rows_of(r), 6, 38, 12) == 'right footed'
    r = rec('T Flowers')
    assert cells(r)[(6, 42)] == ('left', 'R') and at(rows_of(r), 6, 38, 12) == ' left footed' and at(rows_of(r), 6, 37, 1) == ' '


def test_the_hardness_is_the_count_less_the_low_bit_of_the_third_byte_from_the_age_of_18():
    h = check.hardness
    assert h([0, 18, 0, 0, 10, 10, 0, 0]) == 10 and h([0, 18, 0, 1, 10, 10, 0, 0]) == 9 and h([0, 30, 0, 3, 0, 10, 0, 0]) == 9
    assert h([0, 30, 0, 1, 0, 0, 0, 0]) == 255 and h([0, 30, 0, 0, 0, 0, 0, 0]) == 0       # a byte: 0 - 1 wraps


def test_below_the_age_of_18_the_hardness_falls_by_three_a_year_and_stops_at_zero():
    h = check.hardness
    assert h([0, 17, 0, 1, 0, 10, 0, 0]) == 10 - 1 - 3 and h([0, 16, 0, 0, 0, 10, 0, 0]) == 10 - 1 - 6 and h([0, 15, 0, 1, 0, 10, 0, 0]) == 0
    assert h([0, 17, 0, 0, 0, 0, 0, 0]) == 0 and h([0, 17, 0, 1, 0, 40, 0, 0]) == 40 - 1 - 3 and h([0, 18, 0, 1, 0, 40, 0, 0]) == 40 - 1


def test_the_hardness_word_is_a_table_by_the_hardness():
    assert check.hardness_word([0, 26, 0, 162, 0, 10, 0, 0]) == 'tough' and check.hardness_word([0, 28, 0, 196, 0, 2, 0, 0]) == 'soft'
    assert check.hardness_word([0, 29, 0, 200, 0, 16, 0, 0]) == 'thuggish' and check.hardness_word([0, 26, 0, 190, 0, 14, 0, 0]) == 'rough'


def test_the_leadership_is_the_remainder_by_eight_of_the_third_byte_less_the_count():
    lead = check.leadership
    assert lead([0, 30, 0, 162, 0, 10, 0, 0]) == 0 and lead([0, 28, 0, 196, 0, 2, 0, 0]) == 2 and lead([0, 30, 0, 143, 0, 2, 0, 0]) == 5
    assert lead([0, 30, 0, 20, 0, 20, 0, 0]) == 0 and lead([0, 30, 0, 27, 0, 20, 0, 0]) == 7


def test_the_leadership_is_halved_below_the_age_of_21():
    lead = check.leadership
    assert lead([0, 20, 0, 143, 0, 2, 0, 0]) == 2 and lead([0, 21, 0, 143, 0, 2, 0, 0]) == 5 and lead([0, 19, 0, 7, 0, 0, 0, 0]) == 3 and lead([0, 21, 0, 7, 0, 0, 0, 0]) == 7


def test_a_negative_remainder_is_a_word_and_the_halving_is_unsigned():
    lead = check.leadership
    assert lead([0, 30, 0, 17, 0, 20, 0, 0]) == 0xFFFD and lead([0, 20, 0, 17, 0, 20, 0, 0]) == 0x7FFE
    assert lead([0, 30, 0, 10, 0, 20, 0, 0]) == 0xFFFE - 8 + 8 and lead([0, 30, 0, 15, 0, 20, 0, 0]) == 0xFFFB


def test_the_leadership_word_is_a_table_by_the_remainder():
    w = check.leadership_word
    assert [w([0, 30, 0, 8 + i, 0, 8, 0, 0]) for i in range(4)] == ['none', 'negligible', 'lacking', 'limited']
    assert w([0, 30, 0, 7, 0, 0, 0, 0]) == 'captain' and w([0, 20, 0, 7, 0, 0, 0, 0]) == 'limited'


def test_the_player_retires_when_the_age_is_five_over_the_second_byte():
    assert not check.retiring([0, 28, 24, 0, 0, 0, 0, 0]) and not check.retiring([0, 28, 24, 0, 0, 0, 0, 0])
    assert not check.retiring([0, 29, 25, 0, 0, 0, 0, 0]) and check.retiring([0, 29, 24, 0, 0, 0, 0, 0]) and check.retiring([0, 35, 24, 0, 0, 0, 0, 0])
    rows = rows_of(rec(p8={1: 29}))
    assert at(rows, 11, 32, 20) == '(Retiring this year)'
    assert at(rows_of(rec()), 11, 32, 20) == ' ' * 20


def test_a_player_of_17_has_neither_the_first_position_nor_the_value():
    r = rec(p8={1: 17})
    assert (3, 35) not in cells(r) and (12, 38) not in cells(r) and at(rows_of(r), 3, 35, 7) == '       ' and at(rows_of(r), 12, 38, 7) == '       '
    r = rec(p8={1: 18})
    assert cells(r)[(3, 35)] == ('striker', 'L') and cells(r)[(12, 38)] == ('860,000', 'L')
    assert at(rows_of(r), 3, 27, 15) == '1st pos striker' and at(rows_of(r), 12, 32, 13) == 'Value 860,000'


def test_the_position_is_the_sixth_byte_and_the_first_position_the_seventh():
    r = rec(p8={6: 2, 7: 12})
    assert cells(r)[(3, 8)] == ('centre back', 'L') and cells(r)[(3, 35)] == ('centre forward', 'L')
    assert at(rows_of(r), 3, 3, 16) == 'Pos. centre back' and at(rows_of(r), 3, 27, 22) == '1st pos centre forward'


def test_the_country_is_a_table_by_the_league_byte():
    assert cells(rec(country=9))[(4, 11)] == ('ENGLAND', 'L') and cells(rec(country=6))[(4, 11)] == ('CZECHOSLOVAKIA', 'L')
    assert at(rows_of(rec(country=6)), 4, 3, 22) == 'Country CZECHOSLOVAKIA'


def test_the_team_is_fifteen_dashes_with_the_club_written_over_them_and_none_without_a_club():
    r = rec()
    assert cells(r)[(2, 32)] == ('Tottenham H', 'L') and at(rows_of(r), 2, 27, 20) == 'Team Tottenham H----'
    assert at(rows_of(rec(club='Kosice')), 2, 27, 20) == 'Team Kosice---------'
    r = rec(club='', p8={0: 0})
    assert (2, 32) not in cells(r) and at(rows_of(r), 2, 27, 20) == 'Team ' + ' ' * 15
    assert [t for row, col, t, a in check.placements(r) if (row, col) == (2, 32)] == []


def test_the_first_club_is_a_club(monkeypatch):
    r = rec(club='Arsenal', p8={0: 1})
    assert [t for row, col, t, a in check.placements(r) if (row, col) == (2, 32)] == ['-' * 15, 'Arsenal']


def test_the_dashes_are_written_before_the_club(monkeypatch):
    order = [(row, col, text) for row, col, text, a in check.placements(rec()) if (row, col) == (2, 32)]
    assert order == [(2, 32, '-' * 15), (2, 32, 'Tottenham H')]


def test_the_confidence_word_stops_at_index_32():
    w = lambda v: check.confidence_word([0] * 6 + [v] + [0] * 8)
    assert w(5) == 'tearful' and w(1) == 'none' and w(31) == 'unbeatable' and w(32) == 'over-confident' and w(40) == 'over-confident' and w(127) == 'over-confident'
    assert w(200) == check.word(check.ds(0x935B - 56)) != 'over-confident'                # a byte over 127 is negative: the index is signed


def test_the_fitness_is_the_seventh_byte_and_injured_with_a_zero_eighth():
    w = check.fitness_word
    assert w([0] * 7 + [3, 3] + [0] * 6) == 'unfit' and w([0] * 7 + [20, 3] + [0] * 6) == 'above average'
    assert w([0] * 7 + [20, 0] + [0] * 6) == 'injured' and w([0] * 7 + [3, 0] + [0] * 6) == 'injured'
    assert w([0] * 7 + [0, 3] + [0] * 6) == 'injured'


def test_the_energy_is_the_eighth_byte_and_cannot_play_at_zero():
    w = check.energy_word
    assert w([0] * 8 + [3] + [0] * 6) == 'knackered' and w([0] * 8 + [20] + [0] * 6) == 'active' and w([0] * 8 + [0] + [0] * 6) == "can't play"


def test_the_contract_status_and_the_games_remaining_are_the_thirteenth_and_fourteenth_bytes():
    r = rec(p15={0xD: 2, 0xC: 250})
    assert cells(r)[(11, 19)] == ('listed', 'L') and cells(r)[(12, 19)] == ('250', 'L')
    assert at(rows_of(r), 11, 3, 22) == 'Contract status listed' and at(rows_of(r), 12, 3, 19) == 'Games remaining 250'
    assert cells(rec(p15={0xD: 0}))[(11, 19)] == ('contracted', 'L') and cells(rec(p15={0xD: 3}))[(11, 19)] == ('on trial', 'L') and cells(rec(p15={0xD: 1}))[(11, 19)] == ('none', 'L')


def test_the_value_is_the_input_with_commas():
    assert cells(rec(value=1350000))[(12, 38)] == ('1,350,000', 'L') and cells(rec(value=0))[(12, 38)] == ('0', 'L')


def test_the_age_and_the_initial_and_the_name_stand_where_the_code_puts_them():
    r = rec()
    assert cells(r)[(2, 3)] == ('T', 'L') and cells(r)[(2, 5)] == ('Sheringham', 'L') and cells(r)[(2, 23)] == ('28', 'L')
    assert at(rows_of(r), 2, 3, 22) == 'T Sheringham    Age 28'


def test_the_placements_of_a_player_are_the_cells_the_listing_pushes():
    got = sorted(check.placements(rec()))
    want = sorted([(2, 3, 'T', 'L'), (2, 5, 'Sheringham', 'L'), (3, 8, 'striker', 'L'), (4, 11, 'ENGLAND', 'L'), (2, 23, '28', 'L'), (4, 47, '1720', 'L'), (4, 34, '5', 'L'), (4, 37, '7', 'R'),
                   (6, 14, 'tearful', 'L'), (7, 14, 'unfit', 'L'), (8, 14, 'knackered', 'L'), (9, 14, 'soft', 'L'), (11, 19, 'contracted', 'L'), (12, 19, '12', 'L'),
                   (6, 42, 'right', 'R'), (7, 42, 'lacking', 'L'), (3, 35, 'striker', 'L'), (12, 38, '860,000', 'L'), (2, 32, '-' * 15, 'L'), (2, 32, 'Tottenham H', 'L')])
    assert got == want


def test_the_strings_are_written_over_the_template_and_nothing_else_changes():
    t, r = check.template(), rec()
    rows = rows_of(r)
    assert rows[0][:2] == t[1][:2] and all(len(x) == 54 for x in rows)
    changed = [(i + 2, j + 1) for i, row in enumerate(rows) for j, ch in enumerate(row) if ch != t[i + 1][j]]
    assert changed and all(2 <= row <= 12 for row, col in changed)
    assert rows[3][:54] == t[4][:54] and rows[8] == t[9][:54]            # the rows 5 and 10 are the template's rules


def test_the_fields_partition_the_cells_the_oracle_compares():
    owned = {}
    for k, (row, a, b) in check.FIELDS.items():
        for col in range(a, b):
            assert (row, col) not in owned, (k, owned[(row, col)])
            owned[(row, col)] = k
    assert set(check.FIXED) <= set(check.FIELDS) and len(check.FIXED) == 7
    assert {r for r, c in owned} == {0, 1, 2, 4, 5, 6, 7, 9, 10}


def test_the_branches_the_corpus_counts_name_a_field_each():
    assert all(field in check.FIELDS for field, test in check.BRANCHES.values())
    r = rec()
    assert check.BRANCHES['foot_right'][1](r) and not check.BRANCHES['foot_left'][1](r) and check.BRANCHES['leadership_21_up'][1](r) and not check.BRANCHES['no_club'][1](r)


@pytest.mark.skipif(not SAVE.exists(), reason='no .cache (rule 14)')
def test_the_supplied_save_gives_the_records_and_the_survey_of_the_record():
    save, league = SAVE.read_bytes(), check.LEAGUE.read_bytes()
    assert check.find_players(save, league) == json.loads(REC.read_text())['counts']['players']
    saves, _ = check.load_saves()
    sv = check.survey(check.corpus_panels(), saves, league)
    assert sv == json.loads(REC.read_text())['counts']['survey'] and sv['bad_fixed'] == [] and sv['resolved'] == sv['fixed_all'] == 134
