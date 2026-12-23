"""T641: the claims of runs/T641/check.py hold for the records, and each refuses a wrong rule."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t641_check', ROOT / 'runs/T641/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.records()


def test_the_records_hold_the_claims():
    assert check.all_problems() == []


def test_a_wrong_decline_key_is_refused():
    assert check.notice_keys(RECORDS, declines=(None,))
    assert check.notice_keys(RECORDS, declines=(None, 'Escape', 'space'))


def test_a_forced_notice_that_stays_shut_is_refused():
    assert check.forced_opens(RECORDS, opens=False)


def test_a_draw_at_the_stop_is_refused():
    assert check.stops_cost_no_draw(RECORDS, cost=1)


def test_later_draws_that_differ_without_a_substitution_are_refused():
    assert check.later_draws(RECORDS, same_without_substitution=False)


def test_wrong_substitution_rules_are_refused():
    assert check.substitution(RECORDS, places=(10, 12))
    assert check.substitution(RECORDS, count_step=0)


def test_a_refused_swap_that_wrote_more_is_refused():
    assert check.refused_changes_nothing_more(RECORDS, extra=1)


def test_a_player_out_moved_elsewhere_is_refused():
    assert check.resort(RECORDS, to=10)
    assert check.resort(RECORDS, to=12)


def test_a_wrong_tactics_byte_is_refused():
    assert check.tactics(RECORDS, offset=check.TACTICS + 1)


def test_a_full_time_screen_that_wrote_nothing_at_the_squad_is_refused():
    assert check.full_time(RECORDS, squad_bytes=())


def test_a_wrong_cited_line_is_refused():
    assert check.pins({'seg_0AB9_11.asm': ['6BC4  6A 00           push 0']})


def test_a_wrong_kick_order_is_refused():
    assert check.kick_order(RECORDS, orders={'undo': list(range(1, 11))})
    assert check.kick_order(RECORDS, out_of=11)


def test_a_watched_interval_that_writes_otherwise_is_refused():
    assert check.watched_interval(RECORDS, same_writes=False)
