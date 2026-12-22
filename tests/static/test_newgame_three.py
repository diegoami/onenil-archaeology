"""T401 (F396): the new-game oracle record for ENGL-94, ITAL-94 and SCOT-94: the plan, the rows, the per-block digests, one mutation per validated field (no original needed)."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t401_run", ROOT / "runs/T401/run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
ROWS = run.recorded()
BLOCKS = run.recorded(run.BLOCKS)


def test_the_plan_declares_the_three_league_files_and_the_clock():
    assert [s["league"] for s in run.SETS] == ["ENGL-94.DAT", "ITAL-94.DAT", "SCOT-94.DAT"]
    assert [s["id"] for s in run.SETS] == ["D", "E", "F"]
    assert run.CLOCK == {"date": (1995, 8, 1, 2), "time": (10, 0, 0, 0)}
    assert all(s["players"] == "ONE" and s["manager"] == "default" for s in run.SETS)


def test_the_record_holds_a_row_per_set_and_its_blocks():
    assert [r["declared"]["id"] for r in ROWS] == ["D", "E", "F"]
    for row in ROWS:
        run.verify(row, next(s for s in run.SETS if s["id"] == row["declared"]["id"]))
        assert row["week0"]["draws"] > 50000 and len(row["weeks"]) == 4
    rows = {r["declared"]["id"]: r for r in ROWS}
    assert len(BLOCKS) == 3
    for rec in BLOCKS:
        run.t323.verify_blocks(rec, rows[rec["set"]])
    assert len({r["week0"]["image_sha256"] for r in ROWS}) == 3


def mutated(row, path, value):
    row = copy.deepcopy(row)
    node = row
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return row


MUTATIONS = [
    (("schema",), "newgame-oracle/1"),
    (("clock", "time"), [10, 0, 1, 0]),
    (("clock", "date"), [1994, 8, 1, 2]),
    (("declared", "club"), "Everton"),
    (("declared", "league"), "ENGL-95.DAT"),
    (("start_state_sha256",), "0" * 64),
    (("week0", "week"), 1),
    (("week0", "size"), 1),
    (("week0", "league_files"), ["ENGL-95.DAT"]),
    (("week0", "draws"), 1),
    (("week0", "menu", "team"), "Everton"),
    (("week0", "menu", "season"), "1994/95"),
    (("week0", "menu", "game_name"), "SAVE2"),
    (("setting", "want"), 1),
    (("setting", "draws"), 3),
    (("weeks",), [{"week": 1, "image_sha256": "0" * 64, "draws": 1, "unsupported": 0}]),
    (("final_sha256",), "0" * 64),
]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["declared"]["id"])
@pytest.mark.parametrize("path,value", MUTATIONS, ids=lambda x: ".".join(x) if isinstance(x, tuple) else "v")
def test_a_changed_field_is_found(row, path, value):
    with pytest.raises(SystemExit):
        run.verify(mutated(row, path, value))


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["declared"]["id"])
def test_a_changed_route_is_found(row):
    bad = copy.deepcopy(row)
    bad["stages"][2]["note"] = "season: ENGLAND 1994/95"
    with pytest.raises(SystemExit):
        run.verify(bad)
    unordered = copy.deepcopy(row)
    unordered["stages"][-1]["draws"] = 1
    with pytest.raises(SystemExit):
        run.verify(unordered)


def test_a_changed_block_list_is_found():
    rows = {r["declared"]["id"]: r for r in ROWS}
    bad = copy.deepcopy(BLOCKS[0])
    bad["images"][0]["blocks"][0]["size"] += 1
    with pytest.raises(SystemExit):
        run.t323.verify_blocks(bad, rows[bad["set"]])
    other = copy.deepcopy(BLOCKS[0])
    other["images"][1]["image_sha256"] = "0" * 64
    with pytest.raises(SystemExit):
        run.t323.verify_blocks(other, rows[other["set"]])


class FakeScreen:
    def __init__(self, lines):
        self._lines = lines

    def lines(self):
        return self._lines


def test_the_division_is_read_from_the_browser_box_for_any_league():
    assert run.division_of(FakeScreen(["", "", "│ SERIE A         │ ├─X"])) == "SERIE A"
    assert run.division_of(FakeScreen(["", "", "│ PREMIER LEAGUE  │ ├─X"])) == "PREMIER LEAGUE"
    assert run.division_of(FakeScreen(["", "", "no box here"])) == ""
