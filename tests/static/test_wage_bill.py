"""T206 (F203): the player salaries and win bonuses of the weekly statement: 06E8:0030 with 1B55:483C (a wage code's wage) and 1B55:1735 (did the club win)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t206_check", ROOT / "runs/T206/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_the_wage_table_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_wage_is_twice_the_table_word_in_16_bits(monkeypatch):
    assert [check.wage(c) for c in (0, 1, 2, 100)] == [0, 2, 4, 2 * check.WAGE_WORDS[100]]
    assert (check.wage(215), check.wage(217), check.wage(255)) == (3800, 3950, 38000)
    monkeypatch.setattr(check, 'WAGE_WORDS', [0, 40000] + check.WAGE_WORDS[2:])
    assert check.wage(1) == 80000 & 0xFFFF == 14464


def test_the_bill_sums_the_listed_players_and_skips_the_empty_slots():
    codes = {7: 100, 8: 215, 9: 217}
    assert check.bill([7, 0, 8, 0, 9], codes) == check.wage(100) + 3800 + 3950
    assert check.bill([0, 0], codes) == 0 and check.bill([], codes) == 0


def test_a_win_is_more_goals_or_the_deciders_status_nibble():
    assert [check.won(*a) for a in ((2, 1, 4), (1, 1, 4), (0, 2, 4), (1, 1, 8), (0, 2, 8), (0, 0, 0))] == [True, False, False, True, True, False]


def test_the_bonus_is_a_fifth_of_the_bill_on_a_win_in_a_league_or_cup_fixture():
    assert [check.win_bonus(55670, k, 9, True) for k in (0, 3, 4, 5, 6, 7, 8, 10)] == [11134] * 8
    assert [check.win_bonus(55670, k, 9, True) for k in (1, 2, 9)] == [0, 0, 0]
    assert check.win_bonus(55670, 0, 0, True) == 0 and check.win_bonus(55670, 0, 9, False) == 0
    assert (check.win_bonus(55673, 0, 9, True), check.win_bonus(4, 0, 9, True), check.win_bonus(0, 0, 9, True)) == (11134, 0, 0)       # truncated


def test_the_integer_division_truncates_toward_zero():
    assert [check.trunc_div(a, b) for a, b in ((7, 5), (-7, 5), (7, -5), (-7, -5), (55670, 5))] == [1, -1, -1, 1, 11134]


def fake(monkeypatch, first, reserves, codes, manager=1, club=130):
    """A synthetic image: the club record of `club` (20 first-team words), the manager's 20 reserve words, the player records' code byte, one score byte."""
    img = bytearray(40000)
    game, clubs, p15, score = 100, 2000, 12000, 25000
    monkeypatch.setitem(check.T189.OFF, '[DS:D7D2]', game)
    monkeypatch.setattr(check.T193, 'CLUB', clubs)
    monkeypatch.setattr(check.T197, 'P15', p15)
    monkeypatch.setattr(check, 'SCORE', score)
    for k, p in enumerate(first):
        o = clubs + 62 * (club - 1) + 2 * k
        img[o:o + 2] = p.to_bytes(2, 'little')
    base = game + 0x28 * manager + 0x2E
    for s, p in enumerate(reserves, start=1):
        img[base + 2 * s:base + 2 * s + 2] = p.to_bytes(2, 'little')
    for p, c in codes.items():
        img[p15 + 15 * p + 9] = c
    return bytes(img)


def test_the_squad_is_the_clubs_twenty_words_and_the_managers_twenty_reserve_words(monkeypatch):
    img = fake(monkeypatch, [11, 12, 13] + [0] * 17, [21, 22] + [0] * 18, {11: 50, 12: 60, 13: 70, 21: 80, 22: 90})
    f, r = check.squad_ids(img)
    assert f[:4] == [11, 12, 13, 0] and len(f) == 20 and r[:3] == [21, 22, 0] and len(r) == 20
    assert check.season_bill(img) == sum(check.wage(c) for c in (50, 60, 70, 80, 90))
    assert check.season_bill(img, reserves=False) == sum(check.wage(c) for c in (50, 60, 70))
    assert check.season_bill(img, first=False) == check.wage(80) + check.wage(90)
    assert check.season_bill(img, scale=1) == sum(check.WAGE_WORDS[c] for c in (50, 60, 70, 80, 90))


def test_the_twentieth_reserve_slot_and_the_second_manager(monkeypatch):
    img = fake(monkeypatch, [11] + [0] * 19, [0] * 19 + [33], {11: 50, 33: 100})
    assert check.squad_ids(img)[1][19] == 33 and check.season_bill(img) == check.wage(50) + check.wage(100)
    img = fake(monkeypatch, [11] + [0] * 19, [33] + [0] * 19, {11: 50, 33: 100}, manager=2)
    assert check.squad_ids(img, manager=2)[1][0] == 33 and check.squad_ids(img, manager=1)[1][0] == 0


def test_the_result_of_the_week_is_the_score_byte_and_the_calendar_status(monkeypatch):
    img = bytearray(fake(monkeypatch, [], [], {}))
    img[check.SCORE + (130 - 1) * 58 + 16 - 1] = 0x04                  # own 4, opponent 0
    monkeypatch.setattr(check, 'cal', lambda image, c, w: (0, 9, 0x84))
    assert check.result(bytes(img), 16) == (4, 0, 8)
    img[check.SCORE + (130 - 1) * 58 + 17 - 1] = 0x31                  # own 1, opponent 3
    assert check.result(bytes(img), 17)[:2] == (1, 3)


def test_the_screens_hold_the_bonus_and_changed_divisors_are_refused():
    sc = check.screen_survey(check.T205.screens())
    assert sc['statements'] >= 61 and sc['ok'] == sc['statements'] and sc['nonzero'] >= 26
    assert sc['mutations']['divisor_4'] > 0 and sc['mutations']['divisor_6'] > 0
    assert {50900, 52820, 55670, 57170, 57320, 58060} <= set(sc['salaries'])


def test_the_saved_season_holds_the_salaries_and_the_bonuses():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['bill_ok'], ss['bonus_ok'], ss['bill_mismatch']) == (10, 9, 10, [(5, 57170, 57320)])
    assert ss['wins'] == [16, 25, 37, 47, 56] and ss['codes_changed'] == {2596: [217, 215]} and ss['week5_statement_is_week4_bill'] == 1
    assert ss['bonus_mutations_contradicted'] == {'divisor_4': 5, 'divisor_6': 5, 'any_match': 4, 'friendly_counts': 1, 'cups_excluded': 2}
    assert ss['mutations'] == {'scale_1': 10, 'scale_3': 10, 'no_first_team': 10, 'no_reserves': 1}
