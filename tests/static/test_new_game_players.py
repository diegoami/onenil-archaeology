"""T189 (F187): a new game's players: 1B55:56E7 with 535B, 5284, 6557, 6507, 0D1C and 5516, on scripted draws."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t189_check", ROOT / "runs/T189/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class Script:
    """A generator that returns scripted values (then 1) and records the size of each request."""

    def __init__(self, values):
        self.values, self.asked = list(values), []

    def r(self, n):
        self.asked.append(n)
        v = self.values.pop(0) if self.values else 1
        assert 1 <= v <= n, (v, n)
        return v


def run(values, keeper=0, age=26, base=200, n=20):
    sc = Script(values)
    orig = check.Lcg
    check.Lcg = lambda seed: sc
    try:
        return check.generate(1, keeper, age, base, n), sc
    finally:
        check.Lcg = orig


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_generator_is_seeded_per_player_with_the_id():
    assert [check.Lcg(i).r(16) for i in range(1, 12)] == [10, 2, 9, 1, 9, 16, 8, 16, 7, 15, 7]


def test_the_draws_come_in_the_order_of_the_routine():
    out, sc = run([5, 2, 1, 7, 10, 2, 9], age=24)
    # 57B6 random(16); 535B two random(3); 5882 random(32); 0D1C random(n); 6557 random(3); 58E5 random(57); 54A6 random(32)
    assert sc.asked == [16, 3, 3, 32, 20, 3, 57, 32]
    assert out['d5'] == 5 and out['r2'] == 26 + 1 - 2 and out['d6'] == 7


def test_the_rating_window_drawn_by_535b_for_a_keeper_and_a_field_player():
    assert run([1, 3, 1])[0]['r2'] == 26 + 1 - 3                    # a field player: 26 + rb - ra (ra is drawn first)
    assert run([1, 1, 3], keeper=1)[0]['r2'] == 29 + 3 - 1          # a keeper
    assert run([1, 1, 3], age=40)[0]['r2'] == 34                    # 53A4: raised to age - 6


def test_a_zero_age_draws_the_age_first():
    out, sc = run([1, 7, 2, 2, 2], age=0, keeper=1)
    assert sc.asked[:4] == [16, 7, 7, 3]
    assert out['age'] == 7 + 28 - 2                                 # r1 + DS:12DE[keeper] - r2


def test_the_age_penalty_on_the_rating_5284():
    f = check.rating_after_age
    assert f(26, 26, 200) == 200 and f(29, 26, 200) == 200          # the prime window r..r+3
    assert f(30, 26, 200) == 200 * 15 >> 4                          # one year past
    assert f(25, 26, 200) == 200 and f(24, 26, 200) == 200 * 15 >> 4  # (r - a) >> 1
    assert f(60, 26, 200) == 200 * 1 >> 4                           # capped at 15
    assert f(0, 26, 16) == 3


def test_the_contract_term_by_age_6557():
    t = [check.DS[0x1313 + i] for i in range(5)]
    out, sc = run([1, 1, 1, 1, 2], age=30)                          # age > r + 2: the fixed term, no draw
    assert out['term'] == t[1] and sc.asked == [16, 3, 3, 32, 20, 57, 32]
    out, sc = run([1, 1, 1, 1, 2, 2], age=20)                       # under 22: random(2) + 2
    assert sc.asked[5] == 2 and out['term'] == t[2 + 2]
    out, sc = run([1, 1, 1, 1, 2, 3], age=23)                       # 22 to 24: random(3) + 1
    assert sc.asked[5] == 3 and out['term'] == t[3 + 1]


def test_the_contract_term_for_a_player_at_the_window_edge():
    out, sc = run([1, 1, 1, 1, 2, 2], age=26)                       # r = 26, age <= r: random(2) + 1
    assert sc.asked[5] == 2 and out['term'] == check.DS[0x1313 + 2 + 1]
    out, sc = run([1, 1, 1, 1, 2, 1], age=27)                       # age = r + 1: random(2) + 1
    assert sc.asked[5] == 2 and out['term'] == check.DS[0x1313 + 1 + 1]
    out, sc = run([1, 1, 1, 1, 2, 4], age=28)                       # age = r + 2: random(4), the table from index 0
    assert sc.asked[5] == 4 and out['term'] == check.DS[0x1313 + 4]


def test_the_random_n_equal_one_makes_the_flag_and_no_term():
    out, sc = run([1, 1, 1, 1, 1, 9], age=30, n=20)
    assert out['d'] == 2 and out['term'] == 0 and out['c0'] == (0 - 9) & 0xFF
    out, _ = run([1, 1, 1, 1, 2, 5], age=30)
    assert out['d'] == 0 and out['c0'] == (check.DS[0x1314] - 5) & 0xFF


def test_the_fitness_draw_size_depends_on_the_age_against_the_rating_byte():
    _, sc = run([], age=40)                                         # age > r + 4
    assert sc.asked[-1] == 25
    _, sc = run([], age=26)
    assert sc.asked[-1] == 32


def test_the_value_words_of_5516_are_seeded_again_and_need_age_twenty():
    assert check.words_5516(1, 19, 3) == (0, 0)
    g = check.Lcg(1)
    w = 0
    for _ in range(0x14, 22 + 1):
        if g.r(2) == 1:
            w += g.r(32)
    assert check.words_5516(1, 22, 0)[0] == w


def test_the_formation_rows_and_the_extra_slots():
    assert [check.position(2, k) for k in range(1, 12)] == [0, 1, 2, 2, 6, 6, 10, 11, 9, 12, 13]
    assert check.position(2, 12) == 2 and check.position(2, 13) == 6
    assert check.position(2, 14) == check.DS[0x9404 + 28 + 6] and check.position(2, 18) == 0
    assert [k for k in range(1, 21) if check.is_keeper(k)] == [1, 18]


def test_the_age_boundaries_of_the_contract_term_and_the_fitness_draw():
    t = [check.DS[0x1313 + i] for i in range(5)]
    # age 21: under 22, random(2) + 2; age 22: 22 to 24, random(3) + 1 (r = 26 in both: ra = rb)
    out, sc = run([1, 1, 1, 1, 2, 2], age=21)
    assert sc.asked[5] == 2 and out['term'] == t[2 + 2]
    out, sc = run([1, 1, 1, 1, 2, 2], age=22)
    assert sc.asked[5] == 3 and out['term'] == t[2 + 1]
    out, sc = run([1, 1, 1, 1, 2, 2], age=24)
    assert sc.asked[5] == 3
    out, sc = run([1, 1, 1, 1, 2, 2], age=25)                       # 25..: random(2) + 1 while age <= r + 1
    assert sc.asked[5] == 2
    # age r + 2 = 28 draws random(4); age r + 3 = 29 takes the fixed term without a draw
    out, sc = run([1, 1, 1, 1, 2, 3], age=28)
    assert sc.asked[5] == 4 and out['term'] == t[3]
    out, sc = run([1, 1, 1, 1, 2], age=29)
    assert out['term'] == t[1] and sc.asked[5] == 57
    # the fitness draw: age r + 4 = 30 draws random(32), r + 5 = 31 random(25)
    assert run([], age=30)[1].asked[-1] == 32 and run([], age=31)[1].asked[-1] == 25


def test_the_value_words_of_5516_with_scripted_draws():
    def words(values, age, pos):
        sc = Script(values)
        orig = check.Lcg
        check.Lcg = lambda seed: sc
        try:
            return check.words_5516(1, age, pos), sc
        finally:
            check.Lcg = orig
    (w, v), sc = words([2, 5], 20, 0)                               # age 20: one pass; random(2) == 2: no addition
    assert (w, v) == (0, 0) and sc.asked == [2]
    (w, v), sc = words([1, 30, 1, 30], 21, 0)                       # two passes, both add random(32)
    assert w == 60 and sc.asked[:4] == [2, 32, 2, 32]
    (w, v), sc = words([1, 30, 1, 30, 4, 9], 21, 0)                 # a keeper: w + random(w) - random(w >> 1)
    assert sc.asked[4:] == [30, 60] and v == 60 + 9 - 4
    (w, v), sc = words([1, 30, 1, 30, 2, 5], 21, 2)                 # a field player: q = w // DS:12CF[pos] = 7
    assert sc.asked[4:] == [3, 7] and v == 7 + 5 - 2
