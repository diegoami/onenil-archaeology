"""T404 (F399): the start-seed record (runs/T404/seed-r0001.json): the checker accepts it and refuses a changed field. No originals are read."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("t404_run", ROOT / "runs/T404/run.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t404_run"] = run
spec.loader.exec_module(run)
RECORD = json.loads(run.RECORD.read_text())


def test_the_record_holds():
    run.verify(RECORD)


def test_the_verdict_is_what_the_record_says():
    assert RECORD["verdict"] == {"seconds_do_not_matter": True, "minute_matters": True, "hour_matters": True}


def test_the_first_draws_do_not_use_the_clock():
    """The 1,977 draws before the clock seeds the generator are the same in the four runs."""
    assert {r["draws"]["first_draw_with_the_clock_seed"] for r in RECORD["rows"]} == {1977}


def changed(mutate):
    rec = copy.deepcopy(RECORD)
    mutate(rec)
    return rec


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "clock order": lambda r: r["rows"].reverse(),
    "declared time": lambda r: r["rows"][1]["clock"].update(time=[10, 0, 38, 50]),
    "declared date": lambda r: r["rows"][0]["clock"].update(date=[1995, 8, 2, 2]),
    "seed after (seconds)": lambda r: r["rows"][1]["seed_after"].update(a51e=0),
    "no seeded draw": lambda r: r["rows"][2]["draws"].update(first_draw_with_the_clock_seed=None),
    "draw digest": lambda r: r["rows"][1]["draws"].update(sequence_sha256="0" * 64),
    "same minute differs": lambda r: r["rows"][2]["draws"].update(sequence_sha256=r["rows"][0]["draws"]["sequence_sha256"]),
    "verdict": lambda r: r["verdict"].update(minute_matters=False),
    "pair count": lambda r: r["rows"][0]["pairs"].update(players=3919),
    "differences listed": lambda r: r["rows"][0]["pairs"].update(differ=1),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_field_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify(changed(MUTATIONS[name]))


PAIRS = json.loads((ROOT / "runs/T404/pairs-r0001.json").read_text())
spec_pairs = importlib.util.spec_from_file_location("t404_pairs", ROOT / "runs/T404/pairs.py")
pairs = importlib.util.module_from_spec(spec_pairs)
sys.modules["t404_pairs"] = pairs
spec_pairs.loader.exec_module(pairs)


def test_the_pairs_record_holds():
    pairs.verify(PAIRS)


def test_the_loaders_values_survive_to_week_0():
    assert PAIRS["players_differing"]["at_the_loaders_offset_59114"] == 0 and PAIRS["guest_writes_to_plus1_and_plus3"] == 0
    assert PAIRS["players_differing"]["at_f03_offset_59084"] == 3484


PAIR_MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "read count": lambda r: r["loader_reads"].update(count=7839),
    "first position": lambda r: r["loader_reads"].update(first_position=59084),
    "equal bytes": lambda r: r["loader_reads"].update(equal_bytes=7839),
    "a guest write": lambda r: r.update(guest_writes_to_plus1_and_plus3=1),
    "differing": lambda r: r["players_differing"].update(at_the_loaders_offset_59114=1),
    "the wrong offset shows no difference": lambda r: r["players_differing"].update(at_f03_offset_59084=0),
}


@pytest.mark.parametrize("name", sorted(PAIR_MUTATIONS))
def test_a_changed_pairs_field_is_refused(name):
    rec = copy.deepcopy(PAIRS)
    PAIR_MUTATIONS[name](rec)
    with pytest.raises(SystemExit):
        pairs.verify(rec)
