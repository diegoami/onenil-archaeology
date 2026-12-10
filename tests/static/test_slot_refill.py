"""T191 (F188): the slot refill 1B55:6170 with 5B7E, 5E5C and 5C2F."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t191_check", ROOT / "runs/T191/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def used(*ids):
    s = set(ids)
    return lambda pid: 1 if pid in s else 0


def test_the_first_free_id_is_taken_from_the_blocks_in_order():
    block1 = range(1 * 20 - 19, 1 * 20 + 1)                       # block 1: ids 1..20
    assert check.first_free_id(used(), [1, 2, 3]) == 1
    assert check.first_free_id(used(*block1), [1, 2, 3]) == 21
    assert check.first_free_id(used(1, 2, 3, 5), [1, 2, 3]) == 4
    # the blocks are scanned in the order of the club's bytes, not by number
    assert check.first_free_id(used(), [5, 1, 2]) == 81
    assert check.first_free_id(used(*range(81, 100)), [5, 1, 2]) == 100
    assert check.first_free_id(used(*range(1, 21), *range(81, 101)), [5, 1, 2]) == 21


def test_a_full_set_of_blocks_has_no_free_id_and_the_fallback_scans_upwards_and_wraps():
    full = used(*range(1, 61))
    assert check.first_free_id(full, [1, 2, 3]) is None
    assert check.fallback_id(full, 10) == 61
    taken = used(*range(0xDBE, 0xDC1))
    assert check.fallback_id(taken, 0xDBE) == 1                    # past 0xDC0 it goes back to 1
    assert check.fallback_id(used(), 0) == 0                       # the sentinel record is empty: id 0 is returned


def test_the_age_and_rating_windows():
    assert check.age_window(1) == (22, 25) and check.age_window(0) == (19, 22)
    assert check.rating_window(1, 24) == (27, 31)                  # 29 + rb - ra, rb and ra in 1..3
    assert check.rating_window(0, 24) == (24, 28)
    assert check.rating_window(1, 40) == (34, 34)                  # raised to age - 6


def test_the_tables():
    assert [check.DS[0x1312 + i] for i in range(2)] == [21, 24]
    assert check.DS[0x12E2] == 21 and check.DS[0x12E3] == 65
