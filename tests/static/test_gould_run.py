"""T412 (F407): the Gould purchase record (runs/T412/gould-r0001.json): the checker accepts it against runs/T50's committed step records and refuses a changed field. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t412_run", ROOT / "runs/T412/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t412_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())


def test_the_record_holds():
    run.verify(RECORD)


def test_the_bid_is_compared_with_a_price_of_350000():
    compares = [e for s in RECORD["steps"] for e in s["events"] if e["at"] == "01EF:0844"]
    assert [(c["bid"], c["price"]) for c in compares] == [(70000, 350000), (370000, 350000)]
    assert [c["bid"] >= c["price"] for c in compares] == [False, True]


def test_every_screen_equals_the_originals_recorded_one():
    assert all(s["equal"] and s["screen_text_sha256"] == s["original_text_sha256"] for s in RECORD["steps"])


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


def step(rec, number):
    return next(s for s in rec["steps"] if s["number"] == number)


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "a key": lambda r: step(r, 12)["keys"].append("End"),
    "a step dropped": lambda r: r["steps"].pop(3),
    "a screen differs": lambda r: step(r, 9).update(screen_text_sha256="0" * 64),
    "equal flag": lambda r: step(r, 11).update(equal=False),
    "the price": lambda r: step(r, 15)["events"][0].update(price=825000),
    "the low bid": lambda r: step(r, 13)["events"][0].update(bid=370000),
    "a comparison dropped": lambda r: step(r, 13).update(events=[]),
    "the default bid": lambda r: next(e for e in step(r, 9)["events"] if e["at"].startswith("01EF:0BC5")).update(value=280000),
    "an extra price": lambda r: step(r, 11)["events"].append(copy.deepcopy(step(r, 11)["events"][0])),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
