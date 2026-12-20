"""T424 (F419): the save-load diff record (runs/T424/saveload-r0001.json): the checker accepts it and refuses a changed field; every toucher is a routine of the committed listings; the boot and the question do not depend on the save. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t424_run", ROOT / "runs/T424/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t424_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())
DEFAULT = RECORD["saves"][RECORD["default"]]


def test_the_record_holds():
    run.verify(RECORD)


def test_there_are_sixteen_saves_and_the_default_loads():
    assert len(RECORD["saves"]) == 16
    assert all(s["phases"][2]["main_menu"] and s["phases"][2]["ok"] for s in RECORD["saves"].values())


def test_every_toucher_is_a_routine_of_the_listings():
    lspec = importlib.util.spec_from_file_location("t424_listing", ROOT / "runtime" / "emul" / "listing.py")
    listing = importlib.util.module_from_spec(lspec)
    lspec.loader.exec_module(listing)
    known = {"%04X:%04X" % key for key in listing.routines()} | {"dos_read"}
    names = set()
    for s in RECORD["saves"].values():
        for p in s["phases"]:
            names |= {r["routine"] for r in p["writers"] + p["net"]} | {r["asker"] for r in p["dos_reads"]}
    assert names <= known, sorted(names - known)


def test_boot_and_question_do_not_depend_on_the_save():
    for s in RECORD["saves"].values():
        for i in (0, 1):
            assert s["phases"][i]["changed_sha256"] == DEFAULT["phases"][i]["changed_sha256"]
            assert s["phases"][i]["net"] == DEFAULT["phases"][i]["net"]


def test_every_load_read_is_asked_by_the_same_routine():
    for s in RECORD["saves"].values():
        assert {r["asker"] for r in s["phases"][2]["dos_reads"]} == {"24BC:11E1"}
        assert sum(r["reads"] for r in s["phases"][2]["dos_reads"]) == 7889


def test_the_one_byte_reads_of_p8_are_7840():
    rows = [r for r in DEFAULT["phases"][2]["dos_reads"] if r["array"] == "p8_player_records" and r["file"].endswith(".DAT")]
    assert [(r["reads"], r["bytes"]) for r in rows] == [(7840, 7840)]


def test_the_boot_fill_gives_the_array_lengths():
    sizes = {r["array"]: r["bytes"] for r in DEFAULT["phases"][0]["writers"] if r["routine"] == "24BC:0222"}
    assert sizes["calendar"] == 40832 and sizes["p15_player_records"] == 58815 and sizes["club_records"] == 13024


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


def d(r):
    return r["saves"][r["default"]]


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "default": lambda r: r.update(default="nope"),
    "phases": lambda r: d(r)["phases"].reverse(),
    "unattributed": lambda r: d(r)["phases"][2].update(unattributed_changed_bytes=1),
    "net sum": lambda r: d(r)["phases"][2]["net"][0].update(bytes=d(r)["phases"][2]["net"][0]["bytes"] + 1),
    "changed count": lambda r: d(r)["phases"][2].update(changed_bytes=1),
    "bad runs": lambda r: d(r)["phases"][2]["writers"][0].update(runs=99),
    "no bytes": lambda r: d(r)["phases"][2]["dos_reads"][0].update(bytes=0),
    "boot digest": lambda r: r["saves"]["cup-winner"]["phases"][0].update(changed_sha256="0" * 64),
    "no main menu": lambda r: d(r)["phases"][2].update(main_menu=False),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_record_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
