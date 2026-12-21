"""T444 (F439): the stub census (runs/T444/): the records pass the checker and are refused when changed; F439 holds the table the records make; the call sites are re-read from the listings."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("t444_census", ROOT / "runs/T444/census.py")
run = importlib.util.module_from_spec(spec)
sys.modules["t444_census"] = run
spec.loader.exec_module(run)
RECS = run.load_records()
BY = {r["scenario"]: r for r in RECS}


def test_the_records_hold():
    for rec in RECS:
        run.verify_one(rec)
    run.check()


def test_thirty_one_scenarios_and_eighty_five_routines():
    assert len(RECS) == 31
    assert len(run.summarize(RECS)) == 85
    assert len(run.STUBBED) == 107


def test_pops_never_differ_and_the_numbers_f439_states():
    f = run.findings(run.summarize(RECS))
    assert len(f) == 112
    assert not [x for x in f if x["pops_other"]]
    assert sum(x["writes"] for x in f) == 96
    assert sum(1 for x in f if x["ah_dirty"]) == 48
    assert sum(1 for x in f if x["word_outside"]) == 83 and sum(1 for x in f if x["al_outside"]) == 79
    assert sum(x["unchecked"] for x in f) == 12


def test_f439_holds_the_table_of_the_records():
    assert run.table(run.summarize(RECS)) in (ROOT / "findings" / "F439.md").read_text()


def test_the_pointer_lines_are_in_place():
    for n in (351, 375, 379, 435, 443, 447, 451):
        assert "F439" in (ROOT / "findings" / f"F{n}.md").read_text().splitlines()[-1]


def test_the_call_sites_are_re_read_from_the_listings():
    sites = run.call_sites()
    assert set(sites) <= set(run.STUBBED)
    assert sum(len(v) for v in sites.values()) == 1963
    for routine, rows in sites.items():
        assert all(ret.count(":") == 1 for ret, call in rows)


def test_the_domains_record_covers_every_task_that_stubs():
    dom = json.loads((ROOT / "runs/T444/domains-r0001.json").read_text())
    tasks = {t for entries in run.STUBBED.values() for t in entries}
    assert tasks <= set(dom["tasks"])


def changed(name, mutate):
    rec = copy.deepcopy(BY[name])
    mutate(rec)
    return rec


def first(rec):
    return next(iter(rec["routines"].values()))


MUTATIONS = {
    "schema": lambda r: r.update(schema="x"),
    "a routine": lambda r: r["routines"].update({"0000:0000": first(r)}),
    "no calls": lambda r: first(r).update(calls=0),
    "more returns than calls": lambda r: first(r).update(pops={"2": first(r)["calls"] + 1}),
    "a run list": lambda r: next(iter(next(x for x in r["routines"].values() if x["changed"])["changed"].values())).update(runs=0),
    "no bytes": lambda r: next(iter(next(x for x in r["routines"].values() if x["changed"])["changed"].values())).update(bytes=0),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_changed_record_is_refused(name):
    with pytest.raises(SystemExit):
        run.verify_one(changed("week-cup-winner", MUTATIONS[name]))
