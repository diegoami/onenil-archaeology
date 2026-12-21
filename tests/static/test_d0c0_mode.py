"""T428 (F423): the 16 records of the mode byte (runs/T428/): the checker accepts them and refuses a changed field; the facts F423 states."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("t428_run", ROOT / "runs/T428/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t428_run"] = run
spec.loader.exec_module(run)
RECORDS = {n: json.loads(run.record_path(n).read_text()) for n in run.SAVES}


def test_the_records_hold():
    for rec in RECORDS.values():
        run.verify_one(rec)
    run.check()


def test_sixteen_saves_fourteen_finished_weeks():
    assert len(RECORDS) == 16
    assert sum(r["ended"] == "main menu" for r in RECORDS.values()) == 14


def test_the_byte_is_zero_and_never_written():
    for r in RECORDS.values():
        assert r["byte"]["address"] == "6E73F" and r["byte"]["after_the_load"] == 0 and r["byte"]["at_the_end"] == 0
        assert r["writes"]["count"] == 0 and r["host_writes_on_the_byte"]["count"] == 0
        assert set(r["reads_020F"]["values"]) <= {"0"} and set(r["reads_020F"]["pointers"]) <= {"6E73F"}


def test_the_read_counts():
    reads = {n: r["reads_020F"]["count"] for n, r in RECORDS.items()}
    assert reads["One-Nil96"] == reads["post-purchase-t126"] == 76650
    assert reads["league16"] == reads["league24"] == 0
    assert sum(1 for n, r in RECORDS.items() if r["ended"] == "main menu" and r["watch_match"] == 0 and r["reads_020F"]["count"] == 140) == 10


def test_the_two_saves_that_stop_on_an_input():
    stopped = {n for n, r in RECORDS.items() if r["ended"] != "main menu"}
    assert stopped == {"league-four-reloaded", "new-season"}
    text = (ROOT / "findings" / "F423.md").read_text()
    for n in stopped | {"league16", "league24"}:
        assert f"`{n}`" in text


def changed(name, mutate):
    rec = copy.deepcopy(RECORDS[name])
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": ("cup-winner", lambda r: r.update(schema="x")),
    "an end": ("cup-winner", lambda r: r.update(ended="done")),
    "the byte is not 0x17": ("cup-winner", lambda r: r["byte"].update(address="6E740")),
    "read sums": ("cup-winner", lambda r: r["reads_020F"].update(count=141)),
    "pointer sums": ("cup-winner", lambda r: r["reads_020F"]["pointers"].update({"6E73F": 1})),
    "write sums": ("cup-winner", lambda r: r["writes"].update(count=3)),
    "week did not advance": ("cup-winner", lambda r: r.update(week_after=0)),
    "stop without a reason": ("new-season", lambda r: r.update(stopped_on=None)),
    "finished with a stop": ("cup-winner", lambda r: r.update(stopped_on="x")),
    "host write counts": ("cup-winner", lambda r: r["host_writes_on_the_byte"].update(first=[1], count=0)),
    "negative entries": ("cup-winner", lambda r: r["entries"].update({"86E9": -1})),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_record_is_refused(name):
    save, mutate = MUTATIONS[name]
    with pytest.raises(SystemExit):
        run.verify_one(changed(save, mutate))
