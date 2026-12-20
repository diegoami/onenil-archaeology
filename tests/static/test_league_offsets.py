"""T416 (F411): the league-offsets record (runs/T416/offsets-r0001.json): the checker accepts it and refuses a changed field; the offsets follow F03's table moved by each file's N. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
spec = importlib.util.spec_from_file_location("t416_run", ROOT / "runs/T416/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t416_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())


def test_the_record_holds():
    run.verify(RECORD)


def test_the_r20_offsets_of_the_four_files():
    assert {f["file"]: f["pair_reads"]["first"] for f in RECORD["files"]} == {"ENGL-94.DAT": 59084, "ENGL-95.DAT": 59114, "ITAL-94.DAT": 60632, "SCOT-94.DAT": 59136}


def test_each_file_ends_where_r20_ends():
    for f in RECORD["files"]:
        assert f["pair_reads"]["first"] + 2 * run.PAIRS == f["size"]


def test_the_shift_is_the_files_n():
    for f in RECORD["files"]:
        assert f["pair_reads"]["first"] - run.F03["R20"] == f["n_decoded"] + 1 - run.F03_N1


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "file order": lambda r: r["files"].reverse(),
    "another file read": lambda r: r["files"][0].update(files_read=["ENGL-94.DAT", "ENGL-95.DAT"]),
    "a header read": lambda r: r["files"][1]["header_reads"].pop(),
    "an offset": lambda r: r["files"][1]["header_reads"][12].__setitem__(0, 42342),
    "a size": lambda r: r["files"][2]["header_reads"][11].__setitem__(1, 26043),
    "n": lambda r: r["files"][3].update(n_decoded=26042),
    "pair reads": lambda r: r["files"][0]["pair_reads"].update(count=7839),
    "not consecutive": lambda r: r["files"][0]["pair_reads"].update(consecutive=False),
    "first pair": lambda r: r["files"][1]["pair_reads"].update(first=59084),
    "past the file": lambda r: r["files"][1].update(size=66953),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))
