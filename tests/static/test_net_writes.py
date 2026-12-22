"""T499 / F494: the records of the net writes of 0AB9:D5D6(1) in week 1 (parsed records only; no cache needed)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs" / "T499"
SPEC = importlib.util.spec_from_file_location("netwrites", RUNS / "netwrites.py")
NW = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(NW)
RECORDS = [json.loads(p.read_text()) for p in sorted(RUNS.glob("net-week-*-r0002.json"))]


def test_twelve_scenarios_each_validated():
    assert sorted(r["scenario"][len("week-"):] for r in RECORDS) == sorted(NW.SAVES)
    for r in RECORDS:
        NW.verify_one(r)


def test_no_heap_block_changes_but_screens_and_stack():
    allowed = {"DS", "screen_D08E", "screen_D096", "text_screen", "stack"}
    calls = [c for r in RECORDS for c in r["d5d6_calls"]]
    assert len(calls) == 19
    for c in calls:
        assert set(c["net"]) <= allowed
        assert "game_record" not in c["net"] and "heap_other" not in c["net"]


def test_ds_counts_per_returned_call_and_the_two_stopped_scenarios():
    stopped = {r["scenario"] for r in RECORDS if r["ended"].startswith("needs input")}
    assert stopped == {"week-league-four-reloaded", "week-new-season"}
    for r in RECORDS:
        for i, c in enumerate(r["d5d6_calls"]):
            n = c["net"]["DS"]["bytes"]
            if r["scenario"] in stopped:
                assert c["returned"] is False and n == 137
            else:
                assert c["returned"] is True and n in ((33, 34) if i == 0 else (36, 37, 39, 40))


def test_every_ds_byte_has_writers_and_the_innermost_is_one_of_them():
    for r in RECORDS:
        for c in r["d5d6_calls"]:
            for off, before, after, inner, writers in c["net"]["DS"]["items"]:
                assert before != after and writers and inner in writers and "0AB9:D5D6" in writers


def test_screens_after_each_call_and_the_keys():
    for r in RECORDS:
        for i, c in enumerate(r["d5d6_calls"]):
            seq = c["screen_after"]
            if not c["returned"]:
                assert seq == []
                continue
            assert seq and seq[0]["keys"] == "space"
            if r["scenario"] in ("week-post-league30", "week-post-league30-t115", "week-post-league30-t116"):
                continue
            if i == 0:
                # the first call is followed by a press-any-key screen, then the PLAY GAME menu with PLAY GAME already highlighted: Return, no Down
                assert [(x["highlighted"], x["keys"]) for x in seq] == [([], "space"), (["PLAY GAME"], "Return")]


def test_r0001_records_are_the_same_nets():
    for p in sorted(RUNS.glob("net-week-*-r0001.json")):
        a = json.loads(p.read_text())
        b = json.loads(p.with_name(p.name.replace("r0001", "r0002")).read_text())
        for x, y in zip(a["d5d6_calls"], b["d5d6_calls"]):
            assert x == {k: v for k, v in y.items() if k != "screen_after"}
