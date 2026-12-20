"""T420 (F415): the build-writers record (runs/T420/build-r0001.json): the checker accepts it and refuses a changed field; every writer is a routine of the committed listings. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t420_run", ROOT / "runs/T420/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t420_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())


def test_the_record_holds():
    run.verify(RECORD)


def test_every_writer_and_drawer_is_a_routine_of_the_listings():
    import listing
    known = {"%04X:%04X" % key for key in listing.routines()}
    names = {r["routine"] for r in RECORD["writers"]} | set(RECORD["draws"]["before_1977"]) | set(RECORD["draws"]["from_1977"])
    assert names <= known, sorted(names - known)


def test_the_player_records_are_not_written_at_plus_1_and_plus_3():
    for r in RECORD["writers"]:
        if r["array"] == "p8_player_records":
            for a, b in r["first_runs"]:
                assert int(a, 16) % 8 not in (1, 3) or int(a, 16) != int(b, 16), r["routine"]


def test_the_first_1977_draws_are_two_routines():
    assert set(RECORD["draws"]["before_1977"]) == {"01EF:25FD", "01EF:3B5C"}


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "no main menu": lambda r: r.update(main_menu=False),
    "seed point": lambda r: r.update(seeded_from_draw=1978),
    "draw total": lambda r: r["draws"].update(total=61494),
    "draws before": lambda r: r["draws"]["before_1977"].update({"01EF:3B5C": 1}),
    "a window": lambda r: r["writers"][0].update(window="x"),
    "a phase": lambda r: r["writers"][0].update(phase="x"),
    "no bytes": lambda r: r["writers"][0].update(distinct_bytes=0),
    "runs listed": lambda r: r["writers"][0].update(runs=r["writers"][0]["runs"] + 99),
    "unordered run": lambda r: r["writers"][0]["first_runs"].__setitem__(0, ["FF", "01"]),
    "draw before the seed in the tail": lambda r: next(w for w in r["writers"] if w["window"] == "tail").update(phase="before-1977"),
    "no p8 writer": lambda r: [w.update(array="x") for w in r["writers"] if w["array"] == "p8_player_records"],
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
