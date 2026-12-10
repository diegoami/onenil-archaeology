"""T211 (F208): the transfer postings of the weekly statement: the player's transfer value 1B55:485D, the human's bid 01EF:0B1F with the club's answer 070C/07CC and the sale offer 06E8:36EA."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t211_check", ROOT / "runs/T211/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
W = check.WORDS


def test_the_cited_instructions_and_the_tables_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_changed_cited_instruction_is_refused(monkeypatch):
    name, addr, text = check.CITED[11]
    monkeypatch.setattr(check, 'CITED', [(name, addr, text + ' ')])
    assert check.listing_errors() == [f'{name} {addr}: {text} ']


def test_the_tables_are_the_dumps_words():
    assert check.AGE_LIMIT == [28, 31] and check.SALE_PERCENT == [11, 10, 9] and check.LEVEL_ADJ[:6] == [0, 0, 0, -10, -20, -30] and check.LEVEL_ADJ[8] == 1
    assert check.STEPS == {5: 1000, 6: -1000, 7: 1000, 8: -1000, 9: 100000, 10: -100000, 11: 10000, 12: -10000}
    assert len(W) == 258 and W[141] == 370 and W[164] == 590 and W[174] == 715 and W[177] == 765 and W[256] == 20000


def test_the_age_factor_is_16_up_to_the_limit_then_falls_a_year_at_a_time_to_zero():
    assert [check.age_factor(a, False) for a in (20, 28, 29, 30, 44, 45, 60)] == [16, 16, 15, 14, 0, 0, 0]
    assert [check.age_factor(a, True) for a in (26, 31, 32, 33, 47, 60)] == [16, 16, 15, 14, 0, 0]
    assert check.age_factor(30, True) == 16 and check.age_factor(30, False) == 14 and check.age_factor(26, True, [28, 25]) == 15


def test_the_base_is_the_code_plus_the_level_adjustment_not_below_zero():
    assert [check.base_value(141, lv, 0, 40, 0, True) for lv in (0, 1, 2, 3, 4, 5, 8)] == [141, 141, 141, 131, 121, 111, 142]
    assert check.base_value(5, 5, 0, 40, 0, True) == 0 and check.base_value(30, 5, 0, 40, 0, True) == 0 and check.base_value(31, 5, 0, 40, 0, True) == 1
    assert check.base_value(141, 0, 0, 40, 0, True, adj=[7] * 16) == 148


def test_an_outfield_player_in_his_prime_adds_a_tenth_of_the_15_byte_word_and_a_goalkeeper_never():
    assert check.base_value(100, 0, 95, 25, 25, False) == 109 and check.base_value(100, 0, 95, 27, 25, False) == 109 and check.base_value(100, 0, 95, 28, 25, False) == 100
    assert check.base_value(100, 0, 99, 25, 25, False) == 109 and check.base_value(100, 0, 100, 25, 25, False) == 110 and check.base_value(100, 3, 100, 25, 25, False) == 100
    assert check.base_value(100, 0, 95, 25, 25, True) == 100 and check.base_value(100, 0, 0, 25, 25, False) == 100


def test_the_index_is_factor_times_base_over_16_at_most_256():
    assert check.value_index(16, 141) == 141 and check.value_index(15, 141) == 132 and check.value_index(13, 7) == 5 and check.value_index(1, 15) == 0
    assert check.value_index(16, 300) == 256 and check.value_index(16, 256) == 256 and check.value_index(16, 257) == 256 and check.value_index(16, 255) == 255 and check.value_index(0, 200) == 0


def test_the_value_is_the_table_word_of_the_index_times_1000():
    assert check.value_of_index(141) == 370000 and check.value_of_index(164) == 590000 and check.value_of_index(0) == 0 and check.value_of_index(256) == 20000000
    assert check.value_of_index(2, [0, 7, 1900]) == 1900000 and check.value_of_index(2, [0, 7, 1900], unit=500) == 950000
    assert check.value_of_index(1, [0, 0xFFFF]) == 65535000


def test_gould_is_worth_370000_and_a_lower_level_or_older_player_less():
    assert check.transfer_value(141, 0, 26, 0, True) == 370000 and check.transfer_value(141, 2, 26, 0, True) == 370000
    assert check.transfer_value(141, 3, 26, 0, True) == W[131] * 1000 and check.transfer_value(141, 0, 32, 0, True) == W[132] * 1000
    assert check.transfer_value(141, 0, 29, 0, False) == W[132] * 1000 and check.transfer_value(141, 0, 28, 0, False) == 370000
    assert check.default_bid(141, 0, 26, 0, True) == 370000 and check.default_bid(141, 0, 26, 0, True, words=[0] * 258) == 0


def test_the_noisy_code_adds_the_first_draw_subtracts_the_second_and_stays_in_4_to_255():
    assert check.noisy_code(100, 3, 5) == 98 and check.noisy_code(100, 5, 3) == 102 and check.noisy_code(254, 6, 1) == 255 and check.noisy_code(255, 1, 6) == 250 and check.noisy_code(6, 1, 6) == 4
    assert check.noisy_code(9, 1, 6) == 4 and check.noisy_code(10, 1, 6) == 5


def test_the_club_code_doubles_the_gap_to_the_place_and_a_negative_one_reads_as_a_large_word():
    assert check.club_code(100, 10, 2, 1) == 111 and check.club_code(200, 10, 0, 5) == 250 and check.club_code(141, 10, 3, 1) == 194 and check.club_code(160, 0, 0, 0) == 240
    assert check.club_code(30, 50, 0, 0) == 255 and check.club_code(30, 50, 0, 3) == 252      # 2 x 30 - 0x50 - 50 = -70, the unsigned word 65466, capped at 255
    assert check.club_code(128, 0, 0, 0) == 176 and check.club_code(100, 70, 0, 0) == 50 and check.club_code(40, 0, 0, 0) == 4 and check.club_code(39, 0, 0, 0) == 255 and check.club_code(39, 0, 0, 1) == 254


def test_the_club_formula_applies_when_the_code_less_0x50_reaches_the_place():
    assert check.uses_club_code(90, 10) and not check.uses_club_code(89, 10) and check.uses_club_code(80, 0) and not check.uses_club_code(79, 0) and check.uses_club_code(141, 61)
    assert not check.uses_club_code(141, 62)


def test_a_player_with_mark_0_is_asked_for_four_thirds():
    assert check.mark_scaled(370000, 0) == 493333 and check.mark_scaled(370000, 1) == 370000 and check.mark_scaled(370000, 2) == 370000 and check.mark_scaled(100, 0) == 133
    assert check.mark_scaled(0, 0) == 0 and check.mark_scaled(3, 0) == 4 and check.mark_scaled(-3, 0) == -4 and check.mark_scaled(-1, 0) == -1 and check.mark_scaled(-5, 0) == -6


def test_the_asking_price_takes_the_club_or_the_plain_draw_then_the_mark():
    plain = check.transfer_value(check.noisy_code(141, 3, 1), 0, 26, 0, True)
    club = check.transfer_value(check.club_code(141, 10, 3, 1), 0, 26, 0, True)
    assert check.asking_price(141, 100, 3, 1, 1, 0, 26, 0, True) == plain and plain == W[143] * 1000
    assert check.asking_price(141, 10, 3, 1, 1, 0, 26, 0, True) == club and club == W[check.value_index(16, 194)] * 1000
    assert check.asking_price(141, 100, 3, 1, 0, 0, 26, 0, True) == plain * 4 // 3 and club != plain


def test_the_bid_keys_step_the_bid_and_stop_at_zero_and_99999999():
    assert [check.step_bid(5000, k) for k in range(5, 13)] == [6000, 4000, 6000, 4000, 105000, 0, 15000, 0]
    assert [check.step_bid(370000, k) for k in (9, 10, 11, 12)] == [470000, 270000, 380000, 360000]
    assert check.step_bid(99999999, 5) == 99999999 and check.step_bid(99999000, 5) == 99999999 and check.step_bid(99999999, 9) == 99999999 and check.step_bid(99_899_999, 9) == 99999999
    assert check.step_bid(500, 6) == 0 and check.step_bid(1000, 6) == 0 and check.step_bid(0, 10) == 0 and check.step_bid(1001, 6) == 1 and check.BID_MAX == 99_999_999
    b = 370000
    for _ in range(3):
        b = check.step_bid(b, 10)
    assert b == 70000
    for _ in range(3):
        b = check.step_bid(b, 9)
    assert b == 370000


def test_a_computer_club_accepts_a_bid_at_or_above_its_price():
    assert check.accepts_bid(370000, 370000) and check.accepts_bid(370001, 370000) and not check.accepts_bid(369999, 370000) and not check.accepts_bid(70000, 123456)
    assert check.accepts_bid(0, 0) and check.accepts_bid(0, -1)


def test_a_purchase_posts_the_bid_to_the_buyer_and_to_a_human_seller():
    assert check.purchase_postings(370000, False) == dict(buyer_bought=370000, seller_sold=0) and check.purchase_postings(370000, True) == dict(buyer_bought=370000, seller_sold=370000)


def test_a_sale_offer_is_the_value_four_thirds_for_mark_0_or_a_tenth_scaled_without_a_contract():
    assert [check.sale_offer(590000, True, m, 1) for m in (0, 1, 3)] == [786666, 590000, 590000]
    assert [check.sale_offer(590000, False, m, d) for m in (0, 1) for d in (1, 2, 3)] == [649000, 590000, 531000] * 2
    assert check.sale_offer(5, False, 1, 1) == 5 and check.sale_offer(5, False, 1, 3) == 4 and check.sale_offer(-5, False, 1, 3) == -4


def test_a_sale_goes_ahead_without_a_contract_on_the_yes_or_when_the_chairman_overrules():
    assert [check.sale_goes_ahead(c, y, o) for c in (False, True) for y in (False, True) for o in (False, True)] == [True] * 4 + [False, True, True, True]


def test_the_chairman_overrules_when_the_debt_exceeds_the_overdraft_facility():
    assert check.over_the_facility(-1000, 999) and not check.over_the_facility(-1000, 1000) and not check.over_the_facility(0, 0) and not check.over_the_facility(500, 0)
    assert not check.over_the_facility(0, -5) and check.over_the_facility(-1, 0) and not check.over_the_facility(-1000, 5000) and not check.over_the_facility(-5000, 0, has_club=False)


def test_a_sale_adds_the_offer_to_the_pending_sales():
    assert check.sale_posting(0, 590000) == 590000 and check.sale_posting(100, 590000) == 590100 and check.sale_posting(0x7FFFFFF0, 0x20) == check.w32(0x80000010)


def test_the_bid_screen_digits_are_read_between_the_bars():
    text = "║    ║ ┌─┬─┬─┬─┬─┬─┬─┬─┐ ║\n║    ║ │ │ │3│7│0,0│0│0│ ║\n║    ║ └─┴─┴─┴─┴─┴─┴─┴─┘ ║\n"
    assert check.digits_of_bid(text) == 370000 and check.digits_of_bid(text.replace('3│7│0,0│0│0', ' │7│0,0│0│0')) == 70000 and check.digits_of_bid('no digits here') is None


def test_the_committed_bid_records_show_370000_70000_and_370000_after_three_keys_each():
    recs, detail = check.bid_records()
    assert {k: v[0] for k, v in recs.items()} == check.BID_STEPS and detail == dict(age=26, wage=740, goalkeeper=True)
    assert recs['S066-offer-seventy'][1] == ['End'] * 3 and recs['S073-offer-value'][1] == ['Home'] * 3 and check.code_of_wage(740) == [141] and check.code_of_wage(741) == []
    assert check.default_bid(141, 0, 26, 0, True) == recs['S056-market-bid'][0]


def test_the_screens_hold_one_purchase_and_three_sales_each_1000_times_a_word():
    sc = check.screen_survey(check.T205.screens())
    assert sc['statements'] >= 61 and sc['bought'] == {0: 60, 370000: 1} and sc['sold'] == {0: 58, 590000: 1, 715000: 1, 765000: 1}
    assert sc['indices'] == {370000: [141], 590000: [164], 715000: [174], 765000: [177]}
    assert all(not v for v in check.screen_survey(check.T205.screens(), unit=500)['indices'].values())


def test_the_ten_saves_hold_no_transfer_posting():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    assert check.season_survey(games) == dict(saves=10, quiet=10)
