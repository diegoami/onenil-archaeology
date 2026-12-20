"""T420 (F415): the build-writers record (runs/T420/build-r0002.json): the checker accepts it and refuses a changed field; every writer is a routine of the committed listings. No originals are read."""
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
    lspec = importlib.util.spec_from_file_location("t420_listing", ROOT / "runtime" / "emul" / "listing.py")
    listing = importlib.util.module_from_spec(lspec)
    lspec.loader.exec_module(listing)
    known = {"%04X:%04X" % key for key in listing.routines()}
    names = {r["routine"] for r in RECORD["writers"]} | set(RECORD["draws"]["before_1977"]) | set(RECORD["draws"]["from_1977"])
    assert names <= known, sorted(names - known)


def test_the_player_records_are_not_written_at_plus_1_and_plus_3():
    rows = [r for r in RECORD["writers"] if r["array"] == "p8_player_records"]
    assert {r["routine"] for r in rows} == {"1B55:5284", "1B55:535B", "1B55:56E7"}
    assert all(r["loader_bytes_written"] == 0 for r in rows)


def test_the_blocks_are_the_allocators_and_the_calendar_is_30624_bytes():
    blocks = RECORD["blocks"]
    assert blocks["calendar"]["length"] == 30624 and blocks["block_D7CE"]["length"] == 10208 and blocks["club_records"]["length"] == 10912
    assert int(blocks["calendar"]["end_linear"], 16) == int(blocks["block_D7CE"]["start_linear"], 16)
    fill = [r for r in RECORD["writers"] if r["routine"] == "24BC:0222" and r["array"] == "calendar"]
    assert [r["distinct_bytes"] for r in fill] == [30624]


def test_the_text_screen_below_the_old_stack_window_is_seen():
    assert any(r["array"] == "screen_D08E" for r in RECORD["writers"])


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
    "a loader byte written": lambda r: next(w for w in r["writers"] if w["array"] == "p8_player_records").update(loader_bytes_written=1),
    "no p8 writer": lambda r: [w.update(array="x") for w in r["writers"] if w["array"] == "p8_player_records"],
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
