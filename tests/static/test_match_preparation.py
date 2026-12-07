"""T179 (F178): a computer club's match preparation, 1998:0C7A, from the committed listing and tables."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t179_check", ROOT / "runs/T179/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
S = check.listing("seg_1998_02.asm")


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_only_computer_clubs_and_slots_1_to_11():
    assert S["0C93"] == "call far 1B55:0E7A" and S["0C9A"] == "je 0xc9f" and S["0C9C"] == "jmp 0xd6e"
    assert S["0CE0"] == "cmp word ptr [bp - 4], 0x14"        # the clearing: slots 1..20
    assert S["0D25"] == "mov word ptr [bp - 4], 1" and S["0D68"] == "cmp word ptr [bp - 4], 0xb"   # the roles: 1..11
    assert S["0D20"] == "call far 1B55:7777"                  # the sort comes before the roles are written
    assert int("0D20", 16) < int("0D64", 16)


def test_the_tables_are_the_committed_dump():
    assert [check.tab(a) for a in range(0, 4)] == [144, 163, 220, 247]
    assert check.role_row(1) == [0, 1, 2, 2, 5, 6, 7, 8, 9, 13, 13]
    assert check.role_row(2) == [0, 1, 2, 2, 6, 6, 10, 11, 9, 12, 13]      # 9 after 11: not ascending
    assert check.role_row(2) != sorted(check.role_row(2))


def test_the_rules_see_a_wrong_image():
    n = check.save.SIZE
    res = check.rules(bytes(n), bytes(60000))      # all zero: no club carries its formation
    assert len(res["slots 1..11 hold the role row of A"][1]) == 176 and len(res["rec[0x39] = tab[A]"][1]) == 176


def test_the_record_agrees():
    rec = json.loads((ROOT / "runs/T179/roles-r0001.json").read_text())
    assert set(rec["states"]) == {"post-league30", "new-season"}
    assert all(v["computer_clubs"] == 175 for v in rec["states"].values())
