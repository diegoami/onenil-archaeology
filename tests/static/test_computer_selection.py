"""T203 (F200): the computer clubs' team selection: 0AB9:9CAC with 99C4, 9A67, 9B42, 9882 and 1B55:500B, 4B4A, 4E81, 4F05, 4F89.

Each changed reading in `check.MUTATIONS` is refused by a scenario here, whether or not the one-week saved window witnesses it."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t203_check", ROOT / "runs/T203/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def pid(base, mod):
    """A player id near `base` with `pid % 3 == mod` (the hand row of 4E81)."""
    return base - base % 3 + mod


def mk(rows, mut=()):
    """rows: (pid, group, position played, rating, fitness, form, card bits), in squad order."""
    p8, p15 = {0: [0] * 8}, {0: [0] * 15}
    for p, g, pos, rating, fit, form, card in rows:
        p8[p] = [0, 0, 0, 0, rating, 0, pos, g]
        p15[p] = [0] * 15
        p15[p][6], p15[p][8], p15[p][0xB] = form, fit, card
    return check.Sel([r[0] for r in rows], len(rows), p8, p15, mut)


def club(starters, reserves, mut=()):
    """Slot 1 a goalkeeper and 2 to 11 strong outfielders (group 1, position 1) unless `starters` overrides a slot; then the reserves."""
    rows = [(2001 + 3 * i, 0 if i == 1 else 1, 0 if i == 1 else 1, 150, 100, 0, 0) for i in range(1, 12)]
    for slot, row in starters.items():
        rows[slot - 1] = row
    return mk(rows + reserves, mut)


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_integer_division_truncates_toward_zero_and_bytes_are_signed():
    assert [check.trunc_div(a, b) for a, b in ((7, 2), (-7, 2), (7, -2), (-7, -2), (118, 16), (-51, 16))] == [3, -3, -3, 3, 7, -3]
    assert [check.sbyte(x) for x in (0, 127, 128, 255)] == [0, 127, -128, -1]


def test_the_style_index_is_the_one_based_place_in_the_string():
    s = mk([])
    assert [s.style(p) for p in (3, 7, 10, 4, 8, 11, 0, 1, 12)] == [1, 2, 3, 4, 5, 6, 0, 0, 0]


def test_the_hand_rows_follow_the_player_id_modulo_three():
    ids = {(m, g): 300 + 3 * (3 * m + k) + m for m in range(3) for k, g in enumerate((0, 3, 4))}
    s = mk([(p, g, 1, 100, 100, 0, 0) for (m, g), p in ids.items()])
    got = [[s.hand(ids[m, g]) for g in (0, 3, 4)] for m in range(3)]
    assert got[0] == [1, 0, 1] and got[1] == [0, 0, 1] and got[2] == [1, 0, 1]


def test_the_mismatches():
    def m(mod, g, pos):
        p = pid(300, mod)
        return mk([(p, g, pos, 100, 100, 0, 0)]).mism(p)
    assert m(0, 1, 3) == 1 and m(0, 3, 3) == 0          # a right-footed (hand 1) player on a left position, and a left-footed one on it
    assert m(1, 4, 4) == 0 and m(1, 3, 4) == 1          # hand 0 on a right position
    assert m(0, 1, 10) == 1 and m(0, 1, 7) == 1 and m(1, 3, 11) == 1 and m(1, 3, 8) == 1 and m(0, 3, 10) == 0 and m(1, 4, 11) == 0   # the six sided positions
    assert m(0, 1, 0) == 1 and m(0, 0, 1) == 1 and m(0, 0, 0) == 0 and m(0, 1, 1) == 0


def test_an_unavailable_player():
    s = mk([(7, 1, 1, 100, 100, 0, 0)])
    assert s.unavail(0) and not s.unavail(7)
    for fit, want in ((1, False), (0, True), (0x80, True), (0xFF, True), (0x7F, False)):
        assert mk([(7, 1, 1, 100, fit, 0, 0)]).unavail(7) == want, fit
    for card in (0x80, 0x20, 0x04, 0x02, 0xA6):
        assert mk([(7, 1, 1, 100, 100, 0, card)]).unavail(7), card
    for card in (0x01, 0x08, 0x10, 0x40, 0x59):
        assert not mk([(7, 1, 1, 100, 100, 0, card)]).unavail(7), card


def test_the_value_of_a_player():
    def v(g, pos, rating, fit, form, mode=1, card=0, p=3):
        return mk([(p, g, pos, rating, fit, form, card)]).val(p, mode)
    assert v(1, 1, 80, 100, 0) == 118 and v(1, 1, 80, 100, 10) == 128 and v(1, 1, 80, 100, 0xF0) == 102 and v(1, 1, 80, 100, 0x1F) == 149
    assert v(1, 1, 80, 100, 0x20) == 118 and v(1, 1, 80, 100, 0x7F) == 118                        # a high form adds nothing to an outfielder
    assert v(0, 0, 80, 100, 0x20) == 111 and v(0, 0, 80, 100, 0x20, mode=0) == 134                # the goalkeeper: minus a sixteenth, or plus 16
    assert v(0, 0, 80, 100, 5) == 123                                                            # a low form is added to a goalkeeper too
    assert v(1, 1, 200, 100, 31) == 256 and v(1, 1, 10, 1, 0) == 0                                # clamped to 0..0x100
    assert v(1, 1, 80, 100, 0, card=0x80) == 0 and v(1, 1, 80, 0, 0) == 0                         # unavailable
    assert v(1, 3, 80, 100, 0) == 59 and v(1, 3, 81, 100, 0) == 59 and v(3, 3, 80, 100, 0) == 118     # a mismatch halves (truncating)


def test_the_registration_keeps_the_first_of_equal_players_and_replaces_with_a_better():
    a, b, c = (pid(300 + 3 * i, 0) for i in range(3))
    s = mk([(a, 1, 1, 100, 100, 0, 0), (b, 1, 1, 100, 100, 0, 0), (c, 1, 1, 101, 100, 0, 0)])
    s.reg(1)
    s.reg(2)
    assert s.D[1] == 1
    s.reg(3)
    assert s.D[1] == 3
    s.D = [0] * 14
    s.p15[c][8] = 0
    s.reg(3)
    assert s.D[1] == 0                                                                          # an unavailable player is not registered


def test_the_search_takes_the_last_matching_group():
    a, b = pid(300, 0), pid(303, 0)
    s = mk([(a, 5, 1, 100, 100, 0, 0), (b, 1, 1, 100, 100, 0, 0), (pid(306, 0), 2, 1, 100, 100, 0, 0)])
    s.D[5], s.D[1] = 1, 2
    assert s.find(pid(306, 0)) == 2                                                             # position 1 prefers groups 5 then 1: the last wins
    s.D[1] = 0
    assert s.find(pid(306, 0)) == 1
    s.D[5] = 0
    assert s.find(pid(306, 0)) == 0


def test_the_search_on_a_sided_position_wants_the_matching_hand():
    left, right = pid(300, 0), pid(301, 1)     # group 3: hand 0 for both rows
    s = mk([(left, 3, 3, 100, 100, 0, 0), (pid(303, 0), 1, 1, 100, 100, 0, 0), (pid(305, 2), 1, 3, 100, 100, 0, 0)])
    s.D[1], s.D[3] = 2, 1                       # position 3 prefers groups 1 then 3; group 1's player has hand 1: skipped
    assert s.find(pid(305, 2)) == 1
    assert right != left


def scen_mask(mut):
    return [mk([(7, 1, 1, 100, 100, 0, c)], mut).unavail(7) for c in (0x80, 0x20, 0x04, 0x02, 0x01, 0x08, 0x10, 0x40)]


def scen_noform(mut):
    return mk([(3, 1, 1, 80, 100, 10, 0)], mut).val(3, 1)


def scen_gkdiv(mut):
    return mk([(3, 0, 0, 80, 100, 0x20, 0)], mut).val(3, 1)


def scen_nohalve(mut):
    return mk([(3, 1, 3, 80, 100, 0, 0)], mut).val(3, 1)


def scen_ge(mut):
    s = mk([(pid(300, 0), 1, 1, 100, 100, 0, 0), (pid(303, 0), 1, 1, 100, 100, 0, 0)], mut)
    s.reg(1)
    s.reg(2)
    return s.D[1]


def scen_first(mut):
    s = mk([(pid(300, 0), 5, 1, 100, 100, 0, 0), (pid(303, 0), 1, 1, 100, 100, 0, 0), (pid(306, 0), 2, 1, 100, 100, 0, 0)], mut)
    s.D[5], s.D[1] = 1, 2
    return s.find(pid(306, 0))


def scen_nopos(mut):
    """A group-2 player plays position 1; a weaker group-1 reserve exists: the natural swap, and the positions follow."""
    old = (pid(2200, 0), 2, 1, 150, 100, 0, 0)
    res = (pid(2300, 0), 1, 1, 70, 100, 0, 0)
    s = club({5: old}, [res], mut)
    s.run()
    return s.s[5] == res[0], s.s[12] == old[0], s.p8[old[0]][6], s.p8[res[0]][6]


def scen_nonat(mut):
    return scen_nopos(mut)[:2]


def scen_nogk1(mut):
    """Slot 1 holds an outfielder: a reserve of his group replaces him, though weaker."""
    old = (pid(2100, 0), 1, 1, 150, 100, 0, 0)
    res = (pid(2300, 0), 1, 1, 70, 100, 0, 0)
    s = club({1: old}, [res], mut)
    s.run()
    return s.s[1] == res[0], s.s[12] == old[0]


def scen_fblast(mut):
    """An unavailable starter and no reserve of the preferred groups: of two reserves of equal weight the first is taken."""
    bad = (pid(2200, 0), 1, 1, 150, 0, 0, 0)
    r1, r2 = (pid(2300, 0), 3, 1, 100, 100, 0, 0), (pid(2400, 0), 4, 1, 100, 100, 0, 0)      # row 1 of 0DA6: groups 3 and 4 both 11
    s = club({5: bad}, [r1, r2], mut)
    s.run()
    return s.s[5] == r1[0], s.s[12] == bad[0], s.s[13] == r2[0]


def scen_nofhalf(mut):
    """Position 3 wants hand 0: the weight of a reserve of the other hand is halved (group 2: 12 to 6) and loses against 11 (group 5)."""
    bad = (pid(2200, 0), 3, 3, 150, 0, 0, 0)
    wrong, right = (pid(2300, 0), 2, 1, 100, 100, 0, 0), (pid(2401, 1), 5, 1, 100, 100, 0, 0)
    s = club({5: bad}, [wrong, right], mut)
    s.run()
    return s.s[5] == right[0], s.s[13] == bad[0]


def scen_nob12(mut):
    g, a, b, c = (pid(2300 + 3 * i, 0) for i in range(4))
    s = mk([(a, 1, 1, 100, 100, 0, 0), (g, 0, 0, 100, 100, 0, 0), (b, 1, 1, 100, 100, 0, 0), (c, 1, 1, 100, 100, 0, 0)], mut)
    s.s = [None] * 11 + s.s                                    # the four players in slots 12 to 15
    s.n = 15
    s.bench()
    return [x for x in s.s[12:16]] == [g, c, b, a]


SCENARIOS = {'mask': scen_mask, 'noform': scen_noform, 'gkdiv': scen_gkdiv, 'nohalve': scen_nohalve, 'ge': scen_ge,
             'first': scen_first, 'nopos': scen_nopos, 'nonat': scen_nonat, 'nogk1': scen_nogk1, 'nofhalf': scen_nofhalf,
             'fblast': scen_fblast, 'nob12': scen_nob12}
EXPECT = {'mask': [True, True, True, True, False, False, False, False], 'noform': 128, 'gkdiv': 111, 'nohalve': 59, 'ge': 1,
          'first': 2, 'nopos': (True, True, 2, 1), 'nonat': (True, True), 'nogk1': (True, True), 'nofhalf': (True, True),
          'fblast': (True, True, True), 'nob12': True}


def test_every_changed_reading_has_a_scenario():
    assert set(SCENARIOS) == set(check.MUTATIONS) == set(EXPECT)


@pytest.mark.parametrize('mut', sorted(check.MUTATIONS))
def test_the_reading_holds_and_its_change_is_refused(mut):
    assert SCENARIOS[mut](()) == EXPECT[mut]
    assert SCENARIOS[mut]((mut,)) != EXPECT[mut]


def test_the_bench_takes_the_better_outfielders_for_slots_13_and_14():
    g, o1, o2, o3 = (pid(2300 + 3 * i, 0) for i in range(4))
    rows = [(g, 0, 0, 100, 100, 0, 0), (o1, 1, 1, 120, 100, 0, 0), (o2, 1, 1, 90, 100, 0, 0), (o3, 1, 1, 100, 100, 0, 0)]
    s = mk(rows)
    s.s = [None] * 12 + [g, o1, o2, o3]
    s.n = 15
    s.bench()
    assert s.s[12:] == [g, o1, o3, o2]
    s2 = mk(rows)                                              # an unavailable player in slot 14 is replaced whatever the values
    s2.p15[o2][8] = 0
    s2.s = [None] * 12 + [g, o1, o2, o3]
    s2.n = 15
    s2.bench()
    assert s2.s[12:] == [g, o1, o3, o2]


def test_the_replacement_weight_of_the_wrong_hand_is_halved_not_quartered():
    """Position 7 wants hand 0. Group 6, hand 1: weight 13, halved 6. Group 12, hand 0: weight 4. The halved one still wins."""
    bad = (pid(2200, 0), 7, 7, 150, 0, 0, 0)
    wrong, right = (pid(2300, 0), 6, 1, 100, 100, 0, 0), (pid(2401, 1), 12, 1, 100, 100, 0, 0)
    s = club({5: bad}, [right, wrong])
    assert [check.DS[0xDA6 + 14 * 7 + g] for g in (6, 12)] == [13, 4] and (s.hand(wrong[0]), s.hand(right[0])) == (1, 0)
    s.run()
    assert s.s[5] == wrong[0] and s.s[12] == right[0] and s.s[13] == bad[0]


def test_an_unavailable_player_in_slot_12_is_replaced_by_an_outfielder():
    a, b, g = (pid(2300 + 3 * i, 0) for i in range(3))
    s = mk([(a, 1, 1, 100, 0, 0, 0), (pid(2400, 0), 1, 1, 100, 100, 0, 0), (pid(2403, 0), 1, 1, 100, 100, 0, 0), (b, 1, 1, 100, 100, 0, 0)])
    s.s = [None] * 11 + s.s
    s.n = 15
    s.bench()
    assert s.s[12] == b and s.s[15] == a


def test_a_club_of_fewer_than_fifteen_has_no_bench_pass():
    rows = [(2001 + 3 * i, 0 if i == 1 else 1, 0 if i == 1 else 1, 150, 100, 0, 0) for i in range(1, 15)]
    s = mk(rows)
    out = s.run()
    assert out == [r[0] for r in rows]


def test_the_saved_season_reproduces_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    by = {g[check.GAME]: g for _, g in check.T189.games()}
    res = check.survey(by[4], by[5], final)
    for name, n in (('home', 76), ('foreign', 96)):
        r = res[name]
        assert (r['clubs'], r['same']) == (n, n) and r['replay_changes'] == r['saved_changes'] > 20
        for m in check.DATA_REFUSED:
            assert r['mutations'][m] < n or res['home' if name == 'foreign' else 'foreign']['mutations'][m] < res['home' if name == 'foreign' else 'foreign']['same']
