"""T204 (F201): the weekly statement of a human manager's club: 06E8:067E with 0657, and the CASH FLOW screen 1B55:38EF."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t204_check", ROOT / "runs/T204/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def rec(**kw):
    r = {0x04: 0}
    r.update({o: 0 for o in range(0x06, 0x5E, 4)})
    r.update({int(k[1:], 16): v for k, v in kw.items()})
    return r


def distinct():
    """Every field of the statement different and non-zero (a power of two each), the pending ones included."""
    r = rec()
    for i, o in enumerate(sorted(r)):
        r[o] = 1 << i
    r[check.CASH] = -1_000_000                                   # overdrawn: the interest is non-zero
    return r


def test_the_cited_instructions_labels_and_rows_are_in_the_listing_and_the_dump():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_sixteen_rows_and_the_totals():
    assert [r[0] for r in check.IN_ROWS] == [0x1E, 0x26, 0x06, 0x0A, 0x2E, 0x0E, 0x12]
    assert [r[0] for r in check.OUT_ROWS] == [0x4A, 0x4E, 0x04, 0x46, 0x36, 0x3E, 0x42, 0x16]
    assert (check.TOTAL_IN, check.TOTAL_OUT, check.CASH) == (0x56, 0x5A, 0x52)
    assert check.PENDING == [(0x1A, 0x1E), (0x22, 0x26), (0x2A, 0x2E), (0x32, 0x36), (0x3A, 0x3E)]


def test_the_integer_helpers():
    assert [check.trunc_div(a, b) for a, b in ((7, 2), (-7, 2), (661, 660), (-661, 660))] == [3, -3, 1, -1]
    assert [check.sdword(x) for x in (0, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x100000000)] == [0, 2147483647, -2147483648, -1, 0]


def test_the_interest_starts_below_minus_660_and_is_the_overdraft_over_660():
    assert [check.interest(c) for c in (1, 0, -1, -660)] == [0, 0, 0, 0]
    assert [check.interest(c) for c in (-661, -1319, -1320, -1321, -66000, -2_000_000)] == [1, 1, 2, 2, 100, 3030]


def test_a_week_settles_the_totals_the_cash_and_the_moves():
    r = rec(**{'_1a': 38761, '_06': 10000, '_0a': 1000, '_4a': 58060, '_46': 7750, '_32': 370000, '_3a': 37000})
    r[0x04] = 4200
    r[check.CASH] = 452000
    s = check.settle(r)
    assert s[check.TOTAL_IN] == 49761 and s[check.TOTAL_OUT] == 4200 + 58060 + 7750 + 370000 + 37000
    assert s[check.CASH] == 452000 + 49761 - 477010
    assert (s[0x1E], s[0x1A], s[0x36], s[0x32], s[0x3E], s[0x3A]) == (38761, 0, 370000, 0, 37000, 0)
    assert (s[0x06], s[0x0A], s[0x46], s[0x4A]) == (10000, 1000, 7750, 58060)                  # the other rows stay


def test_the_interest_is_read_from_the_funds_before_the_week_is_added():
    r = rec(**{'_1a': 100000})
    r[check.CASH] = -10000
    s = check.settle(r)
    assert s[0x42] == 15 and s[check.TOTAL_OUT] == 15 and s[check.CASH] == -10000 + 100000 - 15
    r[check.CASH] = -660
    assert check.settle(r)[0x42] == 0
    r[check.CASH] = 5000
    assert check.settle(r)[0x42] == 0


def test_the_staff_salary_is_a_word_and_the_sums_wrap_in_32_bits():
    r = rec()
    r[0x04] = 0xFFFF
    s = check.settle(r)
    assert s[check.TOTAL_OUT] == 0xFFFF
    r = rec(**{'_1a': 0x7FFFFFFF})
    r[check.CASH] = 1
    s = check.settle(r)
    assert s[check.TOTAL_IN] == 0x7FFFFFFF and s[check.CASH] == check.sdword(1 + 0x7FFFFFFF)


def test_a_sum_of_fields_wraps_like_the_32_bit_total():
    assert check.in_sum({0x1E: 0x7FFFFFFF, 0x26: 1}, [0x1E, 0x26]) == -2 ** 31


def test_the_record_of_a_manager_reads_at_the_stride_and_its_widths(monkeypatch):
    monkeypatch.setitem(check.T189.OFF, '[DS:DCC4]', 7)
    assert check.STRIDE == 0x5E
    img = bytearray(7 + 2 * 0x5E)
    base = 7 + 0x5E
    img[base + 4:base + 6] = (0xFFFE).to_bytes(2, 'little')
    img[base + 0x52:base + 0x56] = (-5).to_bytes(4, 'little', signed=True)
    img[base + 0x5A:base + 0x5E] = (123456).to_bytes(4, 'little')
    r = check.record_of(bytes(img), 2)
    assert r[0x04] == 0xFFFE and r[0x52] == -5 and r[0x5A] == 123456 and r[0x06] == 0
    assert check.record_of(bytes(img), 1)[0x5A] == 0 and sorted(r) == [0x04] + list(range(0x06, 0x5E, 4))


@pytest.mark.parametrize('mut', sorted(check.MUTATIONS))
def test_every_changed_field_list_is_refused_on_a_full_statement(mut):
    s = check.settle(distinct())
    s[0x1A] = s[0x22] = s[0x2A] = s[0x32] = s[0x3A] = 3          # postings made after the week
    side, fields = check.MUTATIONS[mut]
    key = check.TOTAL_IN if side == 'IN' else check.TOTAL_OUT
    good = check.IN_FIELDS if side == 'IN' else check.OUT_FIELDS
    assert check.in_sum(s, good) == s[key]
    assert check.in_sum(s, fields) != s[key]


def test_the_saved_season_holds_the_statement_and_changed_lists_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = sorted(check.T189.games() + [('post-league30', final)], key=lambda t: t[1][check.GAME])
    cnt = check.survey(games)
    assert (cnt['saves'], cnt['in_ok'], cnt['out_ok'], cnt['chain_4_5']) == (10, 10, 10, 1)
    assert cnt['pending_nonzero'] == [(5, 0x3A)] and cnt['interest_zero'] == cnt['cash_positive'] == 10
    assert sorted(m for m, v in cnt['mutations'].items() if v < 10) == sorted(check.DATA_REFUSED)
