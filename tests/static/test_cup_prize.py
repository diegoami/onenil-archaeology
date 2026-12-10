"""T209 (F206): the cup appearance money of the weekly statement: 1B55:34B1 with DS:108A, posted by the cup draws 06E8:0AD1 and 1384 and by the final's winner 1B55:72D6."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t209_check", ROOT / "runs/T209/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_the_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_prize_is_the_word_of_the_kind_times_1000():
    assert check.prize_words()[3:] == [25, 40, 0, 100, 75, 75]
    assert [check.appearance_money(k) for k in range(3, 9)] == [25000, 40000, 0, 100000, 75000, 75000]
    assert check.appearance_money(3, check.mutated_table({3: 30})) == 30000 and check.appearance_money(4, check.mutated_table({3: 30})) == 40000
    assert check.appearance_money(8, check.mutated_table({8: 300})) == 300000                       # a word, not a byte


def test_a_fixture_pays_only_with_an_opponent_and_the_kind_asked_for():
    assert [check.posts(k, o, 3) for k, o in ((3, 5), (3, 0), (4, 5), (0, 5), (3, 255))] == [True, False, False, False, True]


def test_the_week_handler_draws_the_next_round_of_the_two_domestic_cups_except_after_the_finals():
    assert [check.draw_round(w) for w in (8, 14, 18, 25, 31)] == [(14, 3), (18, 3), (25, 3), (31, 3), (37, 3)]
    assert [check.draw_round(w) for w in (23, 29, 35, 41, 46)] == [(29, 4), (35, 4), (41, 4), (46, 4), (51, 4)]
    assert check.draw_round(37) is None and check.draw_round(51) is None
    assert [check.draw_round(w) for w in (0, 1, 5, 10, 12, 20, 58)] == [None] * 7


def test_the_domestic_finals_are_the_weeks_37_and_51():
    assert [check.final_kind(w) for w in (37, 51, 48, 53, 57, 36, 0)] == [3, 4, None, None, None, None, None]


def entries(**by_week):
    return lambda w: by_week.get(f'w{w}', (0, 0))


def test_the_draw_pays_the_next_rounds_fixture_and_nothing_else():
    e = entries(w31=(3, 99), w25=(3, 7))
    assert check.expected_prize(25, e, False) == 25000
    assert check.expected_prize(25, entries(w31=(3, 0)), False) == 0                                 # eliminated: no fixture in the next round
    assert check.expected_prize(25, entries(w31=(4, 99)), False) == 0
    assert check.expected_prize(23, entries(w29=(4, 3)), False) == 40000
    assert check.expected_prize(24, e, False) == 0 and check.expected_prize(26, e, True) == 0


def test_the_final_pays_the_winner_only():
    e = entries(w37=(3, 5), w51=(4, 6))
    assert check.expected_prize(37, e, True) == 25000 and check.expected_prize(37, e, False) == 0
    assert check.expected_prize(51, e, True) == 40000 and check.expected_prize(51, e, False) == 0
    assert check.expected_prize(37, entries(w37=(3, 0)), True) == 0 and check.expected_prize(37, entries(w37=(4, 5)), True) == 0


def test_the_changed_readings_change_the_schedule():
    e = entries(w31=(3, 99), w25=(3, 7), w37=(3, 5))
    assert check.expected_prize(25, e, False, no_draw=True) == 0 and check.expected_prize(37, e, True, no_final=True) == 0
    assert check.expected_prize(25, entries(w25=(3, 7)), False, this_week=True) == 25000 and check.expected_prize(25, entries(w25=(3, 7)), False) == 0
    assert check.expected_prize(37, entries(w0=(3, 9)), False, draw_finals=True) == 25000            # a draw in a final week would read DS:02FC[37] = week 0


def test_the_possible_prizes_are_zero_one_table_prize_or_two():
    p = check.possible_prizes()
    assert {0, 25000, 40000, 50000, 75000, 100000, 65000, 150000, 200000} <= p and 30000 not in p and 45000 not in p
    assert 8000 not in p and 53000 not in p and 13105000 not in p                       # the kinds 0 ... 2 (a league match and the friendlies) are never posted
    assert 25000 not in check.possible_prizes(check.mutated_table({3: 30})) and 30000 in check.possible_prizes(check.mutated_table({3: 30}))


def test_the_screens_hold_prizes_among_the_sums_and_refuse_a_changed_table():
    sc = check.screen_survey(check.T205.screens())
    assert sc['statements'] >= 61 and sc['possible'] == sc['statements']
    assert sc['values'][0] == 52 and sc['values'][25000] == 6 and sc['values'][40000] == 1 and sc['values'][50000] == 1 and sc['values'][100000] == 1
    for ch in check.TABLE_MUTATIONS.values():
        assert check.screen_survey(check.T205.screens(), check.mutated_table(ch))['possible'] < sc['statements']


def test_the_saved_season_holds_the_schedule():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['ok']) == (10, 10) and ss['paid'] == [(25, 25000), (37, 25000)] and ss['draws'] == [(25, 31, 3)] and ss['finals'] == [(37, 1)]
    assert ss['mutations'] == {'no_draw': 1, 'no_final': 1, 'draw_finals': 0, 'this_week': 0}
