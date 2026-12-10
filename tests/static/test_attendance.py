"""T208 (F205): the gate receipts and the attendance of a shown match: 1B55:284E with 2735 (a club's support) and 2700 (the stadium)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t208_check", ROOT / "runs/T208/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_the_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_division_truncates_toward_zero_and_a_byte_is_signed():
    assert [check.trunc_div(a, b) for a, b in ((7, 2), (-7, 2), (7, -2), (-7, -2), (41168, 30))] == [3, -3, -3, 3, 1372]
    assert [check.s8(b) for b in (0, 1, 127, 128, 254, 255)] == [0, 1, 127, -128, -2, -1]


def test_the_factor_is_8_for_a_friendly_12_for_the_league_and_15_for_the_cups():
    assert [check.factor(k) for k in range(11)] == [12, 8, 8, 15, 15, 15, 15, 15, 15, 8, 15]


def test_the_support_term_reproduces_the_week_4_and_week_5_clubs():
    # the human club (place 1, 133 supporters, home) and its friendly opponent (no place, 83 supporters, away)
    assert check.support_term(1, 133, 1, 1) == 18088 and check.support_term(0, 83, 0, 1) == 1372
    assert check.support_term(9, 126, 0, 0) == 3326 and check.support_term(11, 133, 1, 0) == 18088 * 20 * 12 // (30 * 8)


def fake_table():
    t = [0] * 0x1100
    for i in range(24):
        t[0x1022 + i] = 100 + i
    return t


def test_the_row_is_chosen_by_the_venue_and_the_step_of_the_supporters():
    t = fake_table()
    base = lambda fans, venue: check.support_term(1, fans, venue, 0, t) * 30 // (30 * fans * 12)         # recovers the table value
    assert [base(f, 0) for f in (17, 18, 35, 36, 197, 198, 255)] == [100, 101, 101, 102, 110, 111, 111]
    assert [base(f, 1) for f in (17, 18, 198, 255)] == [112, 113, 123, 123]
    assert [base(100, v) for v in (0, 1, 2, 255)] == [105, 117, 117, 117]                                # any non-zero venue nibble is the second row


def test_the_place_term_is_31_minus_the_place_and_each_constant_matters():
    t = fake_table()
    f = lambda **kw: check.support_term(5, 96, 0, 0, t, **kw)                      # 96 / 18 = 5 (value 105), 96 / 16 = 6 (value 106)
    assert f() == (26 * 105 * 96 * 12) // 30
    assert f(base=32) == (27 * 105 * 96 * 12) // 30 and f(use_place=False) == (31 * 105 * 96 * 12) // 30
    assert f(step=16) == (26 * 106 * 96 * 12) // 30 and f(step=20) == (26 * 104 * 96 * 12) // 30
    assert f(div=20) == (26 * 105 * 96 * 12) // 20 and f(fixed=15) == (26 * 105 * 96 * 15) // 30
    assert check.support_term(40, 90, 0, 0, t) < 0 and check.support_term(40, 90, 0, 0, t) == check.trunc_div(-9 * 105 * 90 * 12, 30)
    assert check.support_term(40, 91, 0, 3, t) == -42997                       # -1289925 / 30 truncates toward zero


def test_the_stadium_cap_leaves_the_draw_in_1_to_50_below_cap_plus_one():
    assert [check.capped(a, 31000, 12) for a in (30000, 31000, 31001, 40000)] == [30000, 31000, 30989, 30989]
    assert [check.capped(31001, 31000, d) for d in (1, 50)] == [31000, 30951]


def test_the_neutral_cap_is_75_thousand_for_the_cups_and_110_otherwise_and_compares_thousands():
    assert [check.neutral_capped(80000, k, 448) for k in (3, 4)] == [75000 - 448] * 2 and [check.neutral_capped(80000, k, 448) for k in (0, 1, 5, 9)] == [80000] * 4
    assert check.neutral_capped(75999, 3, 7) == 75999 and check.neutral_capped(76000, 3, 7) == 74993 and check.neutral_capped(75000, 3, 7) == 75000
    assert check.neutral_capped(110999, 0, 7) == 110999 and check.neutral_capped(111000, 0, 7) == 109993


def test_the_gate_is_half_the_attendance_times_the_price_and_the_kinds_adjustment():
    assert [check.gate(30989, 1, k) for k in (0, 1, 2, 3, 4, 5)] == [61978, 46483, 46483, 77472, 77472, 77472]
    assert [check.gate(1000, 1, k) for k in (6, 7, 8, 9)] == [3500, 3000, 3000, 2500]
    assert check.gate(-3, 1, 3) == -7                                          # the signed divide truncates toward zero
    assert check.gate(20652, 1, 1) == 30978 and check.gate(31990, 1, 3) == 79975
    assert [check.gate(1000, lv, 0) for lv in range(5)] == [(6 - 1) * 500, 2000, 2000, 2000, 2000]


def test_the_history_entry_is_thousands_remainder_and_club():
    assert check.history_entry(20652, 130) == bytes([20, 140, 2, 130]) and check.history_entry(999, 5) == bytes([0, 231, 3, 5])
    assert check.history_entry(74552, 130) == bytes([74, 552 & 255, 552 >> 8, 130])


def test_the_history_reads_the_managers_weeks_with_a_club_byte(monkeypatch):
    monkeypatch.setattr(check, 'HISTORY', 100)
    img = bytearray(1000)
    for w, att, c in ((1, 25841, 130), (4, 20652, 130), (58, 999, 130)):
        img[100 + 4 * (w - 1):100 + 4 * w] = check.history_entry(att, c)
    assert check.history(bytes(img)) == [(1, 25841, 130), (4, 20652, 130), (58, 999, 130)]
    img[100 + 0xE8 + 4 * 2:100 + 0xE8 + 4 * 3] = check.history_entry(12345, 99)
    assert check.history(bytes(img), manager=2) == [(3, 12345, 99)]


def test_the_home_side_is_the_one_whose_entry_says_venue_1():
    assert check.sides(None, 5, 104, 1) == (check.HUMAN, 104) and check.sides(None, 9, 106, 0) == (106, check.HUMAN) and check.sides(None, 37, 102, 2) == (102, check.HUMAN)


def test_the_terms_of_two_sides_are_summed_from_the_fans_the_calendar_and_the_places(monkeypatch):
    monkeypatch.setattr(check, 'FANS', 10)
    img = bytearray(400)
    img[10 + 130 - 1], img[10 + 49 - 1] = 133, 83
    monkeypatch.setattr(check, 'cal', lambda image, c, w: {130: (1, 49, 65), 49: (1, 130, 64)}[c])
    assert check.side_terms(bytes(img), 4, (130, 49), {130: 1, 49: 0}) == 18088 + 1372
    assert check.side_terms(bytes(img), 4, (130, 49), {130: 1, 49: 0}, fixed=12) == check.trunc_div(30 * 17 * 133 * 12, 30) + check.trunc_div(31 * 2 * 83 * 12, 30)


def test_the_window_is_two_draws_of_1_to_999():
    assert [check.window(1000, a) for a in (1001, 1002, 2998, 2999)] == [False, True, True, False]


def test_the_saved_season_holds_the_gate_the_records_and_the_caps():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['gate_ok'], ss['away_paid'], ss['history'], ss['entries_ok'], ss['in_bounds'], ss['over_cap'], ss['neutral_over']) == (10, 10, 7, 48, 48, 48, 0, 0)
    assert len(ss['cap_draws']) == 22 and ss['cap_draws'][0] == 1 and ss['cap_draws'][-1] == 50 and ss['neutral_draws'] == [448]
    assert (ss['exact'], ss['capped']) == (7, 2) and ss['levels'] == [1] and ss['kinds'] == [0, 1, 3]
    assert ss['mutations']['factor_8'] == (1, 0) and ss['mutations']['no_venue_row'] == (0, 0) and ss['mutations']['factor_12'] == (5, 1)
    assert all(v != (7, 2) for v in ss['mutations'].values())
