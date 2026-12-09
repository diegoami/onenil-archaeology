"""T178 (F177): the season-end rules' predictions against the original's week-56 and week-0 saves.
The saves are private (rule 14); these tests run the rule functions on what is public."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t178_check", ROOT / "runs/T178/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_tables_are_the_committed_dump():
    assert [check.T1(i) for i in range(7)] == [220, 200, 185, 180, 178, 178, 200]
    assert check.T2 == [40, 12, 8]


def test_the_age_penalty_on_the_rating():
    f = check.aged_rating
    assert f(27, 26, 200) == 200 and f(29, 26, 200) == 200          # the prime window r..r+3
    assert f(30, 26, 200) == 200 * 15 >> 4                          # one year past: 1/16 off
    assert f(20, 26, 200) == 200 * 13 >> 4                          # six years short: (26-20)>>1 = 3
    assert f(26 + 3 + 40, 26, 200) == 200 * 1 >> 4                  # capped at 15 years past
    assert f(25, 26, 255) == 255                                    # (26-25)>>1 = 0: one year short, no penalty
    assert f(24, 26, 255) == 255 * 15 >> 4                          # 2 short: t = 1


def test_the_rules_see_an_unaged_unrated_image():
    n = check.save.SIZE
    zero = bytes(n)
    res = check.rules(zero, zero, bytes(5000))
    assert res["F173 +0x38 = 10"][0] == 176 and len(res["F173 +0x38 = 10"][1]) == 176
    assert res["F174 club bytes +0x3B..+0x3D: a club of the same country"][1]


def test_the_second_record_adds_the_human_squad_rules():
    rec = json.loads((ROOT / "runs/T178/season-end-r0002.json").read_text())
    assert len(rec["rules"]) == 15 and check.RECORD.name == "season-end-r0002.json"
    assert rec["rules"]["F171 human retiree: gone from his club's squad"] == 1
    old = json.loads((ROOT / "runs/T178/season-end-r0001.json").read_text())
    assert {k: v for k, v in rec["rules"].items() if k in old["rules"]} == old["rules"]


def test_the_record_agrees():
    rec = json.loads((ROOT / "runs/T178/season-end-r0001.json").read_text())
    assert (rec["source"], rec["target"]) == ("post-league30", "new-season")
    assert len(rec["rules"]) == 13 and all(v > 0 for v in rec["rules"].values())
    assert rec["rules"]["F171 stayer: age + 1"] == 2694
    assert rec["rules"]["F174 club bytes +0x3B..+0x3D: a club of the same country"] == 528
