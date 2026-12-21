#!/usr/bin/env python3
"""T444: the domain of the answers each stubbed callee was scripted with in the stub-based models' own cases (the second half of F439's census)

    python3 runs/T444/domains.py --record   append runs/T444/domains-r0001.json (refuses to overwrite: rule 13); needs the task worktrees of the machine-code tasks
    python3 runs/T444/domains.py --check    the record's consistency (public)

For each machine-code task of `TASKS` (its `check.py` as it stands on its branch), the cases of its comparison (the random cases of its seeds, the named cases and the boundary cases) are built
(no routine is run) and the answers scripted for each stub are collected: the set of values, as merged runs. A stub whose script is empty answers 0, so 0 is always in the domain. The census
(`census.py`) compares the answers the real callee gives with this domain. The record holds counts and value ranges only; no original byte is involved.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = HERE / "domains-r0001.json"
SCHEMA = "stub-domains/1"
TASKS = {"T356": "wt356", "T364": "wt364", "T380": "wt380", "T384": "wt384", "T388": "wt388", "T392": "wt392", "T396": "wt396", "T400": "wt400", "T440": "wt440", "T448": "wt448",
         "T452": "wt452", "T456": "wt456"}
MAX_RUNS = 64


def runs_of(values):
    out = []
    for v in sorted(values):
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return out


def one(task, tree):
    """In a subprocess whose working tree is `tree`: the task's cases and the answers scripted for each stub, as {stub name: {'routine', 'values'}}."""
    code = r'''
import importlib.util, json, sys
from pathlib import Path
task, tree = sys.argv[1], Path(sys.argv[2])
sys.path[:0] = [str(tree / "runtime" / "emul"), str(tree / "tools" / "data"), str(tree / "tools" / "static")]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod); return mod
check = load("chk_" + task, tree / "runs" / task / "check.py")
import random
if hasattr(check, "random_cases"):
    cases = check.random_cases()
elif hasattr(check, "FUZZ") and hasattr(check, "random_case") and hasattr(check, "NAMES"):
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng, name) for name in check.NAMES for _ in range(count)]
else:
    print(json.dumps({"unsupported": "the task's check.py has no random cases"})); sys.exit(0)
cases = cases + [n[1:4] for n in check.NAMED] + check.boundary_cases()
names = {name: (seg, off) for (seg, off), (name, *_r) in check.ORACLE.STUBS.items()}
got = {}
for name, args, spec in cases:
    for stub, answers in spec.get("script", {}).items():
        got.setdefault(stub, set()).update(a & 0xFFFF for a in answers)
out = {}
for stub, values in got.items():
    if stub in names:
        seg, off = names[stub]
        out[stub] = {"routine": "%04X:%04X" % (seg, off), "values": sorted(values | {0})}
for stub, (seg, off) in names.items():
    out.setdefault(stub, {"routine": "%04X:%04X" % (seg, off), "values": [0]})
print(json.dumps({"cases": len(cases), "stubs": out}))
'''
    r = subprocess.run([sys.executable, "-c", code, task, tree], capture_output=True, text=True, cwd=tree, timeout=1800)
    if r.returncode:
        raise SystemExit(f"{task}: {r.stderr[-600:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def record():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    out = {}
    for task, wt in TASKS.items():
        got = one(task, f"/home/user/{wt}")
        if "unsupported" in got:
            out[task] = {"unsupported": got["unsupported"]}
            print(f"  {task}: {got['unsupported']}", flush=True)
            continue
        stubs = {}
        for stub, row in got["stubs"].items():
            runs = runs_of(row["values"])
            stubs[stub] = {"routine": row["routine"], "distinct": len(row["values"]), "runs": len(runs), "first_runs": [[f"{a:X}", f"{b:X}"] for a, b in runs[:MAX_RUNS]],
                           "runs_sha256": hashlib.sha256(json.dumps(runs).encode()).hexdigest(), "all_words": len(row["values"]) == 0x10000}
        out[task] = {"cases": got["cases"], "stubs": stubs}
        print(f"  {task}: {got['cases']} cases, {len(stubs)} stubs", flush=True)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "tasks": out}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    verify(rec)


def verify(rec):
    where = "T444 domains FAILED: "
    if rec.get("schema") != SCHEMA or list(rec["tasks"]) != list(TASKS):
        raise SystemExit(where + "schema or tasks differ")
    for t, row in rec["tasks"].items():
        if "unsupported" in row:
            continue
        if row["cases"] <= 0 or not row["stubs"]:
            raise SystemExit(where + f"{t}: no cases or no stubs")
        for s, d in row["stubs"].items():
            if d["distinct"] <= 0 or d["runs"] <= 0 or len(d["first_runs"]) != min(d["runs"], MAX_RUNS) or not any(a == "0" for a, b in d["first_runs"][:1]) and d["first_runs"][0][0] != "0":
                raise SystemExit(where + f"{t} {s}: a bad domain")


def domains():
    return json.loads(RECORD.read_text())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.record:
        record()
    else:
        verify(domains())
        print(f"T444 domains ok: {len(domains()['tasks'])} tasks")


if __name__ == "__main__":
    main()
