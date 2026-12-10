"""T205 (F202): TV and radio (06E8:0278), sponsorship (0596), ground maintenance (04DB, 1B55:2700) and the league prize money (051B)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t205_check", ROOT / "runs/T205/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def rolls(*outcomes):
    """A draw function that answers 1 for True and 2 for False in turn, and records the n it was asked for."""
    asked, it = [], iter(outcomes)

    def draw(n):
        asked.append(n)
        return 1 if next(it) else 2
    draw.asked = asked
    return draw


def test_the_cited_instructions_and_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_league_week_draws_for_the_tv_then_for_the_radio_by_division():
    for level, (tv_n, radio_n) in enumerate(zip([2, 8, 12, 24, 32], [1, 4, 6, 12, 16])):
        d = rolls(True)
        assert check.tv_radio(0, 7, level, d) == (10000, 1000) and d.asked == [tv_n]                  # a TV payment brings the radio without a draw
        d = rolls(False, True)
        assert check.tv_radio(0, 7, level, d) == (0, 1000) and d.asked == [tv_n, radio_n]
        d = rolls(False, False)
        assert check.tv_radio(0, 7, level, d) == (0, 0) and d.asked == [tv_n, radio_n]


def test_a_cup_week_pays_both_without_a_draw_and_a_friendly_or_a_free_week_pays_nothing():
    for kind in (3, 4, 5, 9):
        d = rolls()
        assert check.tv_radio(kind, 7, 1, d) == (10000, 1000) and d.asked == []
    for kind in (1, 2):
        d = rolls()
        assert check.tv_radio(kind, 7, 1, d) == (0, 0) and d.asked == []
    for kind in (0, 3, 1):
        d = rolls()
        assert check.tv_radio(kind, 0, 1, d) == (0, 0) and d.asked == []


def test_the_pairs_a_fixture_can_pay():
    assert check.possible_tv_radio(0, 5) == {(0, 0), (0, 1000), (10000, 1000)}
    assert check.possible_tv_radio(3, 5) == {(10000, 1000)} and check.possible_tv_radio(1, 5) == {(0, 0)}
    assert check.possible_tv_radio(0, 0) == {(0, 0)}


def test_the_sponsorship_every_sixth_week_by_division_and_place():
    assert [check.sponsorship(w, 1, 1) for w in (6, 12, 18, 54)] == [64000] * 4
    assert [check.sponsorship(w, 1, 1) for w in (1, 5, 7, 11, 13, 56)] == [0] * 6
    assert (check.sponsorship(6, 1, 16), check.sponsorship(6, 1, 2), check.sponsorship(6, 1, 11)) == (49000, 63000, 54000)
    assert [check.sponsorship(6, lv, 1) for lv in range(5)] == [80000, 64000, 48000, 32000, 16000]
    assert check.sponsorship(6, 4, 16) == 1000


def test_the_ground_maintenance_is_a_quarter_of_the_stadium():
    assert [check.ground_maintenance(c) for c in (31, 32, 1, 0, 100)] == [7750, 8000, 250, 0, 25000]


def test_the_prize_money_pays_the_first_three_places():
    assert [check.prize(1, p) for p in (1, 2, 3)] == [70000, 50000, 30000]
    assert [check.prize(0, p) for p in (1, 2, 3)] == [100000, 80000, 60000]
    assert [check.prize(4, p) for p in (1, 2, 3)] == [20000, 10000, 5000]
    assert [check.prize(lv, 4) for lv in range(5)] == [0] * 5 and check.prize(2, 16) == 0
    assert check.prize(1, 0) == 60000                           # the table is read at place 0 too (the previous division's third place)


def test_a_captured_screen_is_read_row_by_row():
    text = (ROOT / 'runs/T56/session-r0001/step-0108.json')
    import json
    s = check.parse_screen(json.loads(text.read_text())['text'])
    assert (s['Gate receipts'], s['TV coverage'], s['Radio coverage'], s['Prize money']) == (24960, 10000, 1000, 25000)
    assert (s['Player salaries'], s['Win bonuses'], s['Staff salaries'], s['Ground maintenance'], s['Sundries']) == (55670, 11134, 4328, 7750, 16833)
    assert (s['TOTAL IN'], s['TOTAL OUT'], s['Club funds'], s['Overdraft facility']) == (60960, 95715, 846556, 2860000)
    assert len(s) == len(check.ROWS)


def test_a_synthetic_screen_with_a_negative_figure_and_empty_rows():
    text = '║ Gate receipts       │ │ │1│2,3│4│ Player salaries        │ │ │ │5│0│\n║ Club funds          │-│1│2,0│0│0│'
    s = check.parse_screen(text)
    assert s == {'Gate receipts': 1234, 'Player salaries': 50, 'Club funds': -12000}


def test_the_committed_screens_hold_the_rows_and_a_changed_sponsorship_base_is_refused():
    seen = check.screens()
    sc = check.screen_survey(seen)
    assert sc['statements'] >= 61 and sc['sums'] == sc['statements'] and sc['tv_without_radio'] == 0 and sc['sponsor_bad'] == 0
    assert sc['tv_values'] == [0, 10000] and sc['radio_values'] == [0, 1000] and sc['ground_values'] == [0, 7750]
    assert set(sc['sponsor_values']) >= {57000, 63000}
    assert check.screen_survey(seen, 40)['sponsor_bad'] > 0 and check.screen_survey(seen, 60)['sponsor_bad'] > 0
    assert check.screen_survey(seen, 47)['sponsor_bad'] == 0 and check.screen_survey(seen, 56)['sponsor_bad'] == 0     # the screens fix the base only within 47 to 56


def test_the_saved_season_holds_the_rows_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['rows_ok'], ss['ground_ok'], ss['sponsor_zero'], ss['places_ok'], ss['levels_ok']) == (10, 10, 10, 10, 50, 50)
    assert 6 not in ss['refuted_periods'] and 5 in ss['refuted_periods'] and 7 in ss['refuted_periods']
    ref = check.refused_fixtures(games)
    assert ref == {'cup_radio_only': 2, 'cup_none': 2, 'league_none': 2, 'league_radio_always': 5, 'friendly_pays': 1}
