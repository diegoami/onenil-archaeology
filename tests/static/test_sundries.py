"""T207 (F204): the sundries and the directors' hand-out of the weekly statement: 06E8:0380 with 1B55:35F5, 364E, 38CA, 265B and 24BC:04C0."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t207_check", ROOT / "runs/T207/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_long_values_wrap_to_signed_32_bits():
    assert [check.w32(x) for x in (0, 5, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 1 << 32, -1)] == [0, 5, 0x7FFFFFFF, -(1 << 31), -1, 0, -1]


def test_division_truncates_toward_zero():
    assert [check.trunc_div(a, b) for a, b in ((7, 2), (-7, 2), (7, -2), (-7, -2), (2920000, 120))] == [3, -3, -3, 3, 24333]


def test_the_place_term_is_the_place_or_byte_five_of_the_first_players_entry():
    assert [check.place_term(p, 99) for p in (0, 1, 16)] == [99, 1, 16]


def test_the_club_value_is_half_the_rating_plus_the_strength_term_times_ten_thousand():
    # rating 139, byte +0x33 = 38, place 11: x = 177 - 38 + 16 - 11 = 144, (139 + 144) / 2 = 141
    assert check.club_value(139, 38, 11) == 1_410_000
    assert check.club_value(139, 38, 1) == 1_460_000
    assert check.club_value(139, 38, 10) == 1_420_000          # 284 / 2
    assert check.club_value(139, 38, 12) == 1_410_000          # 282 / 2
    assert check.club_value(139, 38, 13) == 1_400_000          # 281 / 2 truncates
    assert check.club_value(138, 38, 11) == 1_410_000 and check.club_value(137, 38, 11) == 1_400_000       # the half truncates
    assert check.club_value(0, 255, 16) == check.trunc_div(177 - 255 + 16 - 16, 2) * 10000 == -390_000    # negative: truncated toward zero
    assert check.club_value(0, 254, 16) == -380_000               # -77 / 2 truncates toward zero
    assert check.club_value(1, 255, 16) == check.trunc_div(177 - 255 + 16 - 16 + 1, 2) * 10000 == -380_000


def test_the_club_value_wraps_in_32_bits():
    assert check.club_value(255, 0, 0) == check.w32(check.trunc_div(255 + 177 + 16, 2) * 10000) == 2_240_000


def test_the_overdraft_is_twice_and_the_handout_a_quarter_of_the_value():
    assert check.overdraft(1_460_000) == 2_920_000 and check.handout(1_460_000) == 365_000
    assert check.handout(1_410_000) == 352_500 and check.handout(-10_001) == -2_500                       # truncating
    assert check.overdraft(0x50000000) == check.w32(0xA0000000) == -0x60000000


def test_the_maximum_is_signed():
    assert [check.maximum(a, b) for a, b in ((500, 600), (600, 500), (500, -5), (-5, 500), (7, 7), (500, -(1 << 31)))] == [600, 600, 500, 500, 7, 500]


def test_the_sundries_are_the_overdraft_over_120_less_7000_and_at_least_500():
    assert [check.sundries_base(o) for o in (2_820_000, 2_840_000, 2_860_000, 2_880_000, 2_900_000, 2_920_000)] == [16500, 16666, 16833, 17000, 17166, 17333]
    assert check.sundries_base(840_000) == 500 and check.sundries_base(0) == 500 and check.sundries_base(-5) == 500
    assert check.sundries_base(840_120) == 500 and check.sundries_base(1_200_000) == 3000
    assert check.sundries_base(960_000) == 1000 and check.sundries_base(960_119) == 1000 and check.sundries_base(960_120) == 1001


def test_only_a_fixture_with_an_opponent_and_a_league_or_cup_kind_pays_sundries():
    assert [check.has_sundries(k, 9) for k in (0, 1, 2, 3, 4, 5, 9, 10)] == [True, False, False, True, True, True, True, True]
    assert check.has_sundries(0, 0) is False and check.has_sundries(3, 0) is False


def test_the_directors_chance_is_one_in_a_quarter_of_208_less_the_rating():
    assert [check.chance(r) for r in (0, 4, 139, 208, 209, 255)] == [52, 51, 17, 0, 16383, 16372]


def test_the_statement_without_a_chairman_has_no_handout_and_no_excess():
    assert check.statement(0, 9, 0, -5, 100, 1_460_000, True) == (0, 17333)
    assert check.statement(0, 9, 0, 200_000_000, 100, 1_460_000, False) == (0, 17333)


def test_the_directors_pay_a_quarter_of_the_value_on_a_hit_when_the_funds_are_negative():
    assert check.statement(0, 9, 930, -1, 139, 1_460_000, True) == (365_000, 17333)
    assert check.statement(0, 9, 930, -1, 139, 1_460_000, False) == (0, 17333)
    assert check.statement(0, 9, 930, 0, 139, 1_460_000, True) == (0, 17333)               # zero funds are not negative
    assert check.statement(0, 9, 930, 5, 139, 1_460_000, True) == (0, 17333)


def test_the_funds_over_99_million_are_added_to_the_sundries():
    assert check.statement(0, 9, 930, check.CAP, 139, 1_460_000, False) == (0, 17333)
    assert check.statement(0, 9, 930, check.CAP + 1, 139, 1_460_000, False) == (0, 17334)
    assert check.statement(0, 9, 930, check.CAP + 5_000, 139, 1_460_000, True) == (0, 22333)
    assert check.statement(1, 9, 930, check.CAP + 5_000, 139, 1_460_000, False) == (0, 5000)       # a friendly: the excess alone
    assert check.statement(0, 0, 930, 150_000_000, 139, 1_460_000, False) == (0, 51_000_000)
    assert check.statement(1, 9, 930, 10, 139, 1_460_000, False) == (0, 0)


def fake(monkeypatch, chairman, rating, rec33, place, first, b5):
    img = bytearray(60000)
    clubs, staff, p8 = 2000, 20000, 40000
    monkeypatch.setattr(check.T193, 'CLUB', clubs)
    monkeypatch.setattr(check.T193, 'P8', p8)
    monkeypatch.setattr(check, 'STAFF', staff)
    o = clubs + 62 * (check.HUMAN - 1)
    img[o:o + 2] = first.to_bytes(2, 'little')
    img[o + 0x30:o + 0x32] = chairman.to_bytes(2, 'little')
    img[o + 0x33], img[o + 0x36] = rec33, place
    img[staff + 4 * chairman + 2] = rating
    img[p8 + 8 * first + 5] = b5
    return bytes(img)


def test_the_values_are_read_from_the_club_record_the_staff_table_and_the_first_players_entry(monkeypatch):
    img = fake(monkeypatch, 930, 139, 38, 11, 7, 44)
    assert check.values(img) == (930, 139, 38, 11, 44)
    img = fake(monkeypatch, 3, 200, 1, 0, 5, 9)
    assert check.values(img) == (3, 200, 1, 0, 9)


def test_the_screens_hold_the_formula_and_changed_constants_are_refused():
    sc = check.screen_survey(check.T205.screens())
    assert sc['statements'] >= 61 and sc['formula'] == sc['statements'] and sc['directors_zero'] == sc['statements'] and sc['nonzero'] >= 42
    assert all(v >= 42 for v in sc['mutations'].values())
    assert {2820000, 2840000, 2860000, 2880000, 2900000, 2920000} <= set(sc['overdrafts'])


def test_the_saved_season_holds_the_sundries():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['formula_ok'], ss['league_cup'], ss['friendly_zero'], ss['directors_zero'], ss['funds_in_range']) == (10, 10, 9, 1, 10, 10)
    assert ss['chairman'] == [930] and ss['ratings'] == [139]
    assert ss['mutations']['base_0xB0'] == 8 and all(v == 9 for k, v in ss['mutations'].items() if k != 'base_0xB0')
    assert set(ss['overdrafts']) <= {2820000, 2840000, 2880000, 2900000, 2920000}
