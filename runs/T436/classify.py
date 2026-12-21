#!/usr/bin/env python3
"""T436: the callees that the machine-code tasks T380-T400 stubbed: which of them a finding or a checker reads (A11-A12 of onenil's Gates A and B)

    python3 runs/T436/classify.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T436/classify.py --check      the record's consistency (public)
    python3 runs/T436/classify.py --derive     recompute the classes from the repository as it stands (prints; a later task that reads a routine changes its class)

The stubs are the `STUBS` tables of `runs/T380 ... T400/oracle.py` (the six tasks' oracles, as they stand on their branches: the table below is copied from them,
`STUBBED_BY`); the classes are `runs/T367/derive.py`'s rule on this checkout: **read** (a task's `CITED` list pins at least 90% of the routine's instructions, or pins it whole),
**partial** (10% to 90%), **covered** (a finding's source list holds the address, no task pins it), **named** (only mentions), **unmentioned**. Nothing is run; no original byte is read.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = HERE / "classify-r0001.json"
SCHEMA = "stubbed-callees/1"
CLASSES = ("read", "partial", "covered", "named", "unmentioned")
STUBBED_BY = {
    "06E8:2FB1": ['T392'],
    "0AB9:1CA1": ['T396', 'T400'],
    "0AB9:1CBB": ['T400'],
    "0AB9:1CD6": ['T396'],
    "0AB9:1DB7": ['T400'],
    "0AB9:1DE2": ['T400'],
    "0AB9:1E28": ['T400'],
    "0AB9:1ECC": ['T396'],
    "0AB9:1FB6": ['T396'],
    "0AB9:207F": ['T396'],
    "0AB9:20F5": ['T400'],
    "0AB9:21D7": ['T396'],
    "0AB9:46D4": ['T396'],
    "0AB9:4DFF": ['T396'],
    "0AB9:5A56": ['T400'],
    "0AB9:5B21": ['T400'],
    "0AB9:6305": ['T400'],
    "0AB9:6489": ['T400'],
    "0AB9:67D0": ['T400'],
    "0AB9:6935": ['T400'],
    "0AB9:69B8": ['T400'],
    "0AB9:72BB": ['T396'],
    "0AB9:7423": ['T396'],
    "0AB9:78B7": ['T396'],
    "0AB9:79ED": ['T396'],
    "0AB9:99C4": ['T380'],
    "0AB9:9B42": ['T380'],
    "0AB9:A94B": ['T400'],
    "1998:0273": ['T388'],
    "1998:02DF": ['T388'],
    "1998:0338": ['T388'],
    "1998:039A": ['T388'],
    "1998:03DB": ['T388'],
    "1998:0A16": ['T396'],
    "1998:1394": ['T400'],
    "1B55:0E7A": ['T384', 'T392', 'T400'],
    "1B55:3B99": ['T392'],
    "1B55:3C82": ['T392'],
    "1B55:3CE5": ['T392'],
    "1B55:44DC": ['T388'],
    "1B55:4B4A": ['T380'],
    "1B55:4F89": ['T380'],
    "1B55:53C6": ['T400'],
    "1B55:53FB": ['T380', 'T384'],
    "1B55:5C6E": ['T388'],
    "1B55:724A": ['T388'],
    "1B55:7777": ['T384'],
    "232A:0283": ['T388'],
    "232A:030C": ['T388'],
    "232A:039D": ['T388'],
    "232A:041B": ['T388'],
    "232A:052F": ['T388'],
    "232A:076D": ['T392'],
    "232A:07C9": ['T388'],
    "232A:099B": ['T388'],
    "24BC:0D3F": ['T400'],
    "26C9:0A12": ['T388'],
    "26C9:0BD2": ['T388'],
    "26C9:0BFE": ['T396'],
    "26C9:0C6F": ['T388', 'T396'],
}


def derive_module():
    spec = importlib.util.spec_from_file_location("t367_derive", ROOT / "runs/T367/derive.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def derive():
    d = derive_module()
    d.LIST = sorted(STUBBED_BY)
    rows = []
    for r, area, status, cls, covers, tasks, mentions, touched in d.derive():
        seg, off = r.split(":")
        rows.append({"routine": r, "class": cls, "instructions": len(d.instructions(seg, int(off, 16))), "covers": covers, "tasks": tasks,
                     "mentions": len(mentions), "stubbed_by": STUBBED_BY[r]})
    return rows


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    rows = derive()
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "rule": "runs/T367/derive.py",
           "counts": dict(Counter(r["class"] for r in rows)), "rows": rows}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name, rec["counts"])
    verify(rec)


def verify(rec):
    where = "T436 FAILED: "
    if rec.get("schema") != SCHEMA or [r["routine"] for r in rec["rows"]] != sorted(STUBBED_BY):
        raise SystemExit(where + "schema or routines differ from the stub tables")
    for r in rec["rows"]:
        if r["class"] not in CLASSES or r["instructions"] <= 0 or r["stubbed_by"] != STUBBED_BY[r["routine"]]:
            raise SystemExit(where + f"{r['routine']}: a bad row")
        if r["class"] in ("read", "partial") and not r["tasks"]:
            raise SystemExit(where + f"{r['routine']}: read or partial without a task")
        if r["class"] == "covered" and (r["tasks"] or not r["covers"]):
            raise SystemExit(where + f"{r['routine']}: covered must have a finding and no task")
        if r["class"] in ("named", "unmentioned") and (r["tasks"] or r["covers"]):
            raise SystemExit(where + f"{r['routine']}: {r['class']} with a task or a finding")
    if rec["counts"] != dict(Counter(r["class"] for r in rec["rows"])):
        raise SystemExit(where + "the counts are not the rows'")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T436 ok: {len(rec['rows'])} routines, {rec['counts']}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--derive", action="store_true")
    a = p.parse_args()
    if a.derive:
        for r in derive():
            print(r["routine"], r["class"], r["instructions"], " ".join(r["tasks"][:4]), "stubbed by", " ".join(r["stubbed_by"]))
    elif a.run:
        run()
    else:
        check()


if __name__ == "__main__":
    main()
