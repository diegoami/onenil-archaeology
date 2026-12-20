"""T436 (F431): the stubbed-callees record (runs/T436/classify-r0001.json): the checker accepts it and refuses a changed field; every routine is one of the listings'; the 12 unread routines are the ones F431 splits."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("t436_run", ROOT / "runs/T436/classify.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t436_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())
UNREAD = {"06E8:2FB1", "0AB9:78B7", "1998:1394", "1B55:3CE5", "1B55:53FB", "1B55:724A", "0AB9:99C4", "0AB9:9B42", "1B55:3B99", "1B55:4B4A", "24BC:0D3F", "0AB9:21D7"}


def test_the_record_holds():
    run.verify(RECORD)


def test_sixty_routines_and_the_counts():
    assert len(RECORD["rows"]) == 60
    assert RECORD["counts"] == {"read": 48, "partial": 5, "covered": 1, "named": 6}


def test_the_unread_routines_are_the_twelve_split_in_f431():
    assert {r["routine"] for r in RECORD["rows"] if r["class"] != "read"} == UNREAD
    text = (ROOT / "findings" / "F431.md").read_text()
    for routine in UNREAD:
        assert f"`{routine}`" in text


def test_every_routine_is_a_routine_of_the_listings():
    lspec = importlib.util.spec_from_file_location("t436_listing", ROOT / "runtime" / "emul" / "listing.py")
    listing = importlib.util.module_from_spec(lspec)
    lspec.loader.exec_module(listing)
    known = {"%04X:%04X" % key for key in listing.routines()}
    assert {r["routine"] for r in RECORD["rows"]} <= known


def test_the_main_sessions_list():
    cls = {r["routine"]: r["class"] for r in RECORD["rows"]}
    assert cls["0AB9:1CA1"] == cls["0AB9:1CBB"] == cls["0AB9:20F5"] == cls["0AB9:A94B"] == cls["0AB9:67D0"] == cls["0AB9:1E28"] == "read"
    assert cls["1B55:3B99"] == "partial" and cls["1B55:3CE5"] == "named" and cls["1B55:724A"] == "named"


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "a class": lambda r: r["rows"][0].update({"class": "magic"}),
    "read without a task": lambda r: next(x for x in r["rows"] if x["class"] == "read").update(tasks=[]),
    "covered with a task": lambda r: next(x for x in r["rows"] if x["class"] == "covered").update(tasks=["T1"]),
    "named with a finding": lambda r: next(x for x in r["rows"] if x["class"] == "named").update(covers=["F1"]),
    "counts": lambda r: r["counts"].update(read=47),
    "a stub table": lambda r: r["rows"][3].update(stubbed_by=["T999"]),
    "a routine": lambda r: r["rows"].pop(),
    "no instructions": lambda r: r["rows"][5].update(instructions=0),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_record_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
