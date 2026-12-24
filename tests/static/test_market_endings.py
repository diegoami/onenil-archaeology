"""T663: the claims of runs/T663/check.py hold for the record, and each refuses a wrong rule."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t663_check', ROOT / 'runs/T663/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
REC = check.load()


def test_the_record_holds_the_claims():
    assert check.all_problems() == []


def test_a_wrong_account_of_a_refused_bid_is_refused():
    assert check.refused_bids(REC, seed_bytes=0)
    assert check.refused_bids(REC, second_pending=170000)


def test_another_money_limit_is_refused():
    assert check.money(REC, slack=0)
    assert check.money(REC, slack=19000)
    assert check.money(REC, slack=21000)


def test_a_wrong_gate_message_is_refused():
    assert check.gates(REC, gates_={'squad-30': ('full-squad', None)})


def test_another_offer_rule_is_refused():
    assert check.terms(REC, per_wage=2)
    assert check.terms(REC, divisor=4)
    assert check.terms(REC, slack=100000)


def test_one_refusal_more_or_fewer_is_refused():
    assert check.giving_up(REC, more=1)
    assert check.giving_up(REC, more=-1)


def test_another_price_or_mark_is_refused():
    assert check.sale(REC, price=900000)
    assert check.sale(REC, mark=1)


def test_a_wrong_answer_to_a_week_without_a_goalkeeper_is_refused():
    assert check.keeper_sold(REC, first='no-goalkeeper')
    assert check.keeper_sold(REC, after='too-few-players')


def test_draws_that_keep_the_visits_are_refused():
    assert check.own_draws(REC, subtract=False)
