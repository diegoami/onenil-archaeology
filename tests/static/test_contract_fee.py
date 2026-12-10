"""T210 (F207): the contract postings of the weekly statement: the signing fee of 0AB9:C0A3, the release pay-off of 0AB9:A0A4 and the staff hire's bonus of 01EF:31EF into the pending contracts, behind 1B55:3875."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t210_check", ROOT / "runs/T210/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

WORDS = [0, 7, 1900, 0x7FFF]            # a small synthetic wage table: the codes 0 ... 3


def test_the_cited_instructions_and_the_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_changed_cited_instruction_is_refused(monkeypatch):
    name, addr, text = check.CITED[7]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']


def test_the_wage_is_twice_the_word_and_the_fee_is_the_word_times_100():
    assert check.wage(215) == 3800 and check.fee(215) == 190000 and check.fee(141) == 37000 and check.fee(176) == 75000
    assert check.wage(2, WORDS) == 3800 and check.fee(2, WORDS) == 190000 and check.fee(1, WORDS) == 700
    assert check.fee(3, WORDS) == 0x7FFF * 100                                       # a word, zero-extended (0D79: xor dx, dx)
    assert check.fee(2, WORDS, factor=50) == 95000
    assert check.wage(141) == 740 and check.fee(141) == 50 * check.wage(141)                         # T125's contract screen: Wage 740, Signing-on fee 37,000


def test_a_player_with_a_year_left_of_the_human_club_costs_no_fee():
    assert check.signing_fee(2, 57, True, WORDS) == 190000 and check.signing_fee(2, 58, True, WORDS) == 0
    assert check.signing_fee(2, 58, False, WORDS) == 190000 and check.signing_fee(2, 200, False, WORDS) == 190000
    assert check.signing_fee(2, 0, True, WORDS) == 190000 and check.signing_fee(2, 59, True, WORDS) == 0


def test_a_release_pays_the_wage_times_the_weeks_left():
    assert check.payoff(112, 87) == 29928 and check.payoff(112, 1) == 344 and check.payoff(112, 0) == 0
    assert check.payoff(2, 255, WORDS) == 3800 * 255 and check.payoff(3, 255, WORDS) == check.w32(0x7FFF * 2 * 255)


def test_the_offered_code_is_the_rating_code_or_the_larger_of_it_and_the_contract_code_above_ten_weeks():
    assert [check.base_code(200, 190, c) for c in (0, 10)] == [190, 190] and [check.base_code(200, 190, c) for c in (11, 58)] == [200, 200]
    assert check.base_code(150, 190, 11) == 190 and check.base_code(190, 190, 5) == 190


def test_the_demanded_code_adds_the_first_draw_and_subtracts_the_second():
    assert check.demand_code(100, 3, 5, 0, 5) == 98 and check.demand_code(100, 5, 3, 0, 5) == 102 and check.demand_code(100, 6, 1, 0, 5) == 105
    assert check.demand_code(254, 6, 1, 0, 5) == 255 and check.demand_code(250, 6, 1, 0, 5) == 255 and check.demand_code(254, 6, 6, 0, 5) == 254
    assert check.demand_code(6, 1, 6, 0, 5) == 4 and check.demand_code(8, 1, 6, 0, 5) == 4 and check.demand_code(9, 1, 6, 0, 5) == 4
    assert check.demand_code(10, 1, 6, 0, 5) == 5 and check.demand_code(10, 1, 6, 0, 10) == 5
    assert check.demand_code(100, 3, 5, 120, 11) == 120 and check.demand_code(100, 3, 5, 90, 11) == 98 and check.demand_code(100, 3, 5, 120, 10) == 98


def test_the_length_is_one_for_an_older_player_else_the_draw():
    assert check.default_length(30, 25, 3) == 1 and check.default_length(25, 25, 3) == 3 and check.default_length(24, 25, 4) == 4 and check.default_length(26, 25, 2) == 1


def test_the_offer_and_the_demand_are_a_year_of_wage_plus_the_fee_spread():
    assert check.offer_value(215, 190000, 1) == 3800 * 58 + 190000 and check.offer_value(215, 190000, 4) == 3800 * 58 + 47500
    assert check.offer_value(215, 190001, 4) == 3800 * 58 + 47500 and check.offer_value(215, -3, 2) == 3800 * 58 - 1             # the signed divide truncates
    assert check.demand_value(215, 190000) == 3800 * 58 + 47500 and check.demand_value(215, 190003) == 3800 * 58 + 47500 and check.demand_value(215, -3) == 3800 * 58
    assert check.demand_value(215, 0) == 3800 * 58


def test_an_offer_below_the_demand_is_refused_for_money_and_an_equal_one_is_not():
    assert check.refuses_money(10, 11) and not check.refuses_money(11, 11) and not check.refuses_money(12, 11)
    assert check.refuses_money(-5, -4) and not check.refuses_money(-4, -5)


def test_internationals_are_demanded_above_code_180_unless_the_clause_is_on_or_the_byte_is_8():
    assert check.refuses_internationals(0xB5, False, 7) and not check.refuses_internationals(0xB4, False, 7)
    assert not check.refuses_internationals(0xB5, True, 7) and not check.refuses_internationals(0xB5, False, 8) and check.refuses_internationals(0xFF, False, 0)


def test_the_fee_keys_step_by_10_100_and_1000_within_zero_and_a_million():
    assert [check.step_fee(5000, k) for k in range(5, 13)] == [5010, 4990, 5010, 4990, 6000, 4000, 5100, 4900]
    assert check.step_fee(5, 6) == 0 and check.step_fee(0, 10) == 0 and check.step_fee(999995, 5) == 1000000 and check.step_fee(1000000, 9) == 1000000
    assert check.step_fee(999000, 9) == 1000000 and check.step_fee(1000, 10) == 0 and check.step_fee(999999, 11) == 1000000


def test_the_money_available_is_funds_less_purchases_and_contracts_plus_sales():
    assert check.available(1000, 100, 10, 1) == 891 and check.available(0, 0, 0, 0) == 0 and check.available(-5, 0, 0, 0) == -5
    assert check.available(0, 7, 0, 0) == -7 and check.available(0, 0, 7, 0) == -7 and check.available(0, 0, 0, 7) == 7


def test_a_staff_hire_pays_58_times_the_cost_per_game_and_an_empty_entry_nothing():
    assert check.staff_bonus(516) == 29928 and check.staff_bonus(1) == 58 and check.staff_bonus(516, hired=False) == 0
    assert check.staff_bonus(0xFFFF) == 0xFFFF * 58
    assert check.staff_cost(4, 129) == 516 and check.staff_cost(16, 255) == 4080 and check.staff_cost(255, 255) == 65025 and check.staff_cost(0, 99) == 0
    assert check.staff_cost(300, 300) == 90000 & 0xFFFF                                              # the high word of the product is dropped


def test_the_chairman_refuses_below_minus_the_overdraft_and_20000():
    assert not check.unaffordable(0, 0, 0, 0, 0, 0) and not check.unaffordable(20000, 0, 0, 0, 0, 0) and check.unaffordable(20001, 0, 0, 0, 0, 0)
    assert not check.unaffordable(120000, 0, 0, 0, 0, 100000) and check.unaffordable(120001, 0, 0, 0, 0, 100000)
    assert check.unaffordable(30000, 10000, 0, 0, 0, 0) is False and check.unaffordable(30001, 10000, 0, 0, 0, 0) is True
    assert check.unaffordable(30000, 10000, 1, 0, 0, 0) is True and check.unaffordable(30000, 10000, 0, 1, 0, 0) is True            # a pending purchase and a pending contract count against
    assert check.unaffordable(30001, 10000, 0, 0, 1, 0) is False and check.unaffordable(30002, 10000, 0, 0, 1, 0) is True           # a pending sale counts for


def test_what_the_chairman_is_asked_is_the_year_of_wage_the_fee_and_the_callers_extra():
    assert check.renewal_cost(215, 190000, 1) == 3800 * 58 + 190000 and check.renewal_cost(215, 190000, 1, 500000) == 3800 * 58 + 690000
    assert check.renewal_cost(215, 0, 3) == 3800 * 58 and check.renewal_cost(0, 100, 3) == 100


def test_an_accepted_contract_adds_the_fee_alone_to_the_pending_contracts():
    assert check.posting(1000, 190000, True) == 191000 and check.posting(1000, 190000, False) == 1000
    assert check.posting(0x7FFFFFF0, 0x20, True) == check.w32(0x80000010)             # a long, wrapping


def test_the_screens_hold_one_staff_bonus_and_three_fees():
    sc = check.screen_survey(check.T205.screens())
    assert sc['statements'] >= 61 and sc['values'][0] == 57 and sorted(sc['values']) == [0, 29928, 37000, 75000, 190000]
    assert sc['as_fee'] == {29928: [], 37000: [141], 75000: [176], 190000: [215]} and sc['as_hire'][29928] == check.SCOUT_COST_PER_GAME == 516 and sc['as_hire'][37000] is None
    f50 = check.screen_survey(check.T205.screens(), factor=50)['as_fee']                              # a factor of 50 would leave 37,000 undecodable and move the codes of the others
    assert f50 == {29928: [], 37000: [], 75000: [205], 190000: [236]}


def test_the_saved_season_holds_the_counter_rule_the_renewals_and_the_posting():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    ss = check.season_survey(games)
    assert (ss['saves'], ss['pairs'], ss['players'], ss['counter_ok']) == (10, 9, 150, 148)
    assert [(r['player'], r['pair'], r['before'], r['after'], r['week']) for r in ss['renewals']] == check.WANT_RENEWALS
    assert (5, 2596, 190000, 190000) in ss['pending'] and all(p[2] == p[3] for p in ss['pending']) and all(ss['afford'])
    assert ss['mutations'] == {'counter_dec_2': 145, 'fee_x2': 1, 'fee_old_code': 1, 'fee_wage_word': 1, 'pending_other_week': 0}
