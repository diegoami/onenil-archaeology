"""T408 (F403): the boot-regions record (runs/T408/regions-r0001.json): the checker accepts it and refuses a changed field; every writer is a routine of the committed listings. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t408_run", ROOT / "runs/T408/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t408_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())


def test_the_record_holds():
    run.verify(RECORD)


def test_every_writer_is_a_routine_of_the_listings():
    lspec = importlib.util.spec_from_file_location("t408_listing", ROOT / "runtime" / "emul" / "listing.py")
    listing = importlib.util.module_from_spec(lspec)
    lspec.loader.exec_module(listing)
    known = {"%04X:%04X" % key for key in listing.routines()}
    writers = {w for p in RECORD["phases"] for r in p["regions"].values() for w in list(r["writers"]) + list(r["service_changes"])}
    assert writers and writers <= known, sorted(writers - known)


def test_the_load_reads_the_seed_from_the_file():
    load = next(p for p in RECORD["phases"] if p["phase"] == "load")
    assert load["regions"]["A4E8-A52B"]["service_changes"] == {"24BC:11E1": ["A51C", "A51D"]}


def test_the_question_writes_nothing():
    question = next(p for p in RECORD["phases"] if p["phase"] == "question")
    assert all(not r["writers"] for r in question["regions"].values())


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "regions": lambda r: r["regions"].reverse(),
    "phase order": lambda r: r["phases"].reverse(),
    "no main menu": lambda r: r.update(main_menu=False),
    "changed count": lambda r: r["phases"][0]["regions"]["A4E8-A52B"].update(changed_bytes=0),
    "digest equal": lambda r: r["phases"][0]["regions"]["DE06-DE45"].update(sha256_after=r["phases"][0]["regions"]["DE06-DE45"]["sha256_before"]),
    "attribution": lambda r: r["phases"][0]["regions"]["DE06-DE45"]["changed_by_last_writer"].update({"x": 1}),
    "service changes": lambda r: r["phases"][2]["regions"]["A4E8-A52B"]["service_changes"].update({"y": ["A51C"]}),
    "bad writer": lambda r: next(iter(r["phases"][0]["regions"]["A4E8-A52B"]["writers"].values())).update(writes=0),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
