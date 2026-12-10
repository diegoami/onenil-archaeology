"""T187 (F185): the new season's club-list reorder, 06E8:2B01 with its passes, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t187_check", ROOT / "runs/T187/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

LIST = list(range(1, 177))


def run(lst=LIST, ent=(0, 0, 0, 0, 0, 0), level=lambda c: 1, home=lambda c: True):
    return check.reorder(lst, ent, level, home)


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_block_swaps_exchange_the_bottom_three_with_the_top_three_of_the_next_level():
    L, e, t, hits = run()
    assert L[29:35] == [33, 34, 35, 30, 31, 32]                # positions 30..32 <-> 33..35
    assert L[45:51] == [49, 50, 51, 46, 47, 48]                # 46..48 <-> 49..51
    assert L[61:67] == [65, 66, 67, 62, 63, 64]                # 62..64 <-> 65..67
    assert L[:29] == LIST[:29] and L[35:45] == LIST[35:45] and L[67:] == LIST[67:]
    assert e == [0] * 6 and t == [0] * 6 and not any(hits.values())


def test_the_finalists_go_to_the_positions_16_15_14_13_and_the_entries_follow_the_block_swaps():
    # a finalist at position 33 (level 2) is moved by the block swap to 30 before it is swapped to position 16
    L, e, t, hits = run(ent=(100, 0, 33, 120, 0, 0))
    assert t == [16, 0, 15, 14, 0, 0] and e == [100, 0, 30, 120, 0, 0]
    assert L[15] == 100 and L[14] == 33 and L[13] == 120 and hits["finalists"] == 3
    assert L[99] == 16 and L[29] == 15 and L[119] == 14


def test_top_level_finalists_drop_out_and_the_pairs_put_a_club_first():
    lvl = lambda c: 0 if c in (5, 6) else 1                    # noqa: E731
    L, e, t, hits = run(ent=(5, 100, 6, 7, 110, 6), level=lvl)
    # entries 1 and 3 (clubs 5, 6) and 6 (club 6) are zeroed; the pair (1, 2) gives 100 first, (3, 4) gives 7 first,
    # (5, 6) keeps 110 first
    assert e == [100, 0, 7, 0, 110, 0] and t == [16, 0, 15, 0, 14, 0]
    assert t[0] == 16 and L[15] == 100


def test_a_target_skips_a_club_that_is_a_finalist_itself():
    # the club at position 16 is a (top level) finalist: the first target is position 15
    lvl = lambda c: 0 if c == 16 else 1                        # noqa: E731
    L, e, t, hits = run(ent=(16, 100, 0, 0, 0, 0), level=lvl)
    assert e[0] == 100 and t[0] == 15


def test_28e5_foreign_clubs_of_the_positions_17_to_80_go_to_the_end_of_the_block_of_96():
    L, e, t, hits = run(home=lambda c: c not in (20, 21, 120))
    L0, *_ = run()
    assert hits["28E5"] == 2
    assert L[94:96] == [20, 21] and 120 not in L[16:80] and L[19] == 22   # 20, 21 left; their places are taken by 22, ...
    assert sorted(L) == LIST


def test_2956_home_top_level_clubs_of_18_to_96_go_to_position_17():
    lvl = lambda c: 0 if c in (40, 50) else 1                  # noqa: E731
    L, e, t, hits = run(level=lvl)
    # club 40 stays at position 40; club 50 is moved to position 47 by a block swap; both go to 17 and 18
    assert hits["2956"] == 2 and set(L[16:18]) == {40, 50}
    assert sorted(L) == LIST


def test_29e7_a_home_top_level_club_of_the_pool_is_inserted_at_17_and_the_block_shifts():
    lvl = lambda c: 0 if c == 150 else 1                       # noqa: E731
    L, e, t, hits = run(level=lvl)
    L0, *_ = run()
    assert hits["29E7"] == 1 and L[16] == 150
    assert L[17:96] == L0[16:95] and L[149] == L0[95]
    assert sorted(L) == LIST


def test_the_boundaries_of_the_passes():
    # 28E5 scans the positions 17..80
    L, e, t, hits = run(home=lambda c: c != 17)
    assert hits["28E5"] == 1 and L[16] == 18 and L[95] == 17
    L, e, t, hits = run(home=lambda c: c != 80)
    assert hits["28E5"] == 1 and L[95] == 80 and L[79] == 81
    L, e, t, hits = run(home=lambda c: c != 81)
    assert hits["28E5"] == 0 and L[80] == 81
    # 2956 scans the positions 18..96 (the first scan starts at 18)
    L, e, t, hits = run(level=lambda c: 0 if c == 18 else 1)
    assert hits["2956"] == 1 and L[16] == 18 and L[17] == 17
    L, e, t, hits = run(level=lambda c: 0 if c == 96 else 1)
    assert hits["2956"] == 1 and L[16] == 96
    L, e, t, hits = run(level=lambda c: 0 if c == 97 else 1)
    assert hits["2956"] == 0 and hits["29E7"] == 1 and L[16] == 97
    # 29E7 does not take a foreign club of the pool
    L, e, t, hits = run(level=lambda c: 0 if c == 150 else 1, home=lambda c: c != 150)
    assert hits["29E7"] == 0
