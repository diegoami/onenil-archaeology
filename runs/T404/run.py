#!/usr/bin/env python3
"""T404: the program's start seed: does the clock decide a new game's draws? (A11 of onenil's Gate N)

    python3 runs/T404/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T404/run.py --check      the record's consistency (public); with the originals, the first clock repeated

The harness is T323's (the Unicorn machine of runtime/emul from the pinned title state, the new game's declared keys, set A: ENGL-95.DAT,
ONE player, Arsenal, ENGLAND). Only the DOS clock (`int 21h` AH 0x2C: `Guest.clock`) is declared: four runs of the same answers
with the clocks below. The new game's Randomize (`01EF:2CF7` calling `26C9:181A`) stores CX (hour:minute) in DS:A51C and DX
(second:hundredths) in DS:A51E; the generator `24BC:0CDC` reads A51C only (F02 item 4, F175).

A row holds the declared clock, the seed words before and after the new game, the draws (count, sequence digest, the first five)
and the week-0 player pairs against the league file's R20 pairs (count of the players whose byte +1 or +3 differs, the first few
differences as decoded values). The images stay private (rule 14); the league file is read, not recorded. Captures take .cache/capture.lock.
"""
import argparse
from collections import Counter
import fcntl
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
RECORD = HERE / "seed-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "start-seed/1"
R20 = 59084                 # F03: the league file's player pairs
PLAYERS = 3920
RECORDS_AT = 0xD7BA         # DS:D7BA, the 8-byte player records
SEED_AT = 0xA51C            # DS:A51C (hour:minute) and A51E (second:hundredths)
DATE = (1995, 8, 1, 2)
CLOCKS = [      # (id, why, (hour, minute, second, hundredths))
    ("c1", "the base clock", (10, 0, 0, 0)),
    ("c2", "the same minute, other seconds and hundredths", (10, 0, 37, 50)),
    ("c3", "the next minute", (10, 1, 0, 0)),
    ("c4", "another hour, the same minute and seconds as c1", (11, 0, 0, 0)),
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_t323():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def one_run(t323, clock_id, why, clock):
    ng = t323.NewGame(t323.SETS[0])
    g, w = ng.g, ng.w
    g.clock = {"date": DATE, "time": clock}
    before = (g.rd(SEED_AT), g.rd(SEED_AT + 2))
    ng.play()
    draws = [e for e in w.events if e["kind"] == "draw"]
    sequence = ";".join(f"{e['n']}:{e['seed_before']}:{e['value']}" for e in draws)
    table = g.mem(g.far(RECORDS_AT), 8 * (PLAYERS + 1))
    league = (CACHE / "One-Nil96" / "ENGL-95.DAT").read_bytes()
    differ = []
    delta1, game3 = Counter(), Counter()
    for k in range(1, PLAYERS + 1):
        file_pair = (league[R20 + 2 * (k - 1)], league[R20 + 2 * (k - 1) + 1])
        game_pair = (table[8 * k + 1], table[8 * k + 3])
        delta1[game_pair[0] - file_pair[0]] += 1
        game3[game_pair[1]] += 1
        if file_pair != game_pair:
            differ.append({"k": k, "file": list(file_pair), "game": list(game_pair)})
    seeded = (clock[0] << 8) | clock[1]
    first_seeded = next((i for i, e in enumerate(draws) if e["seed_before"] == seeded), None)
    return {
        "id": clock_id, "why": why, "clock": {"date": list(DATE), "time": list(clock)},
        "seed_before": {"a51c": before[0], "a51e": before[1]},
        "seed_after": {"a51c": g.rd(SEED_AT), "a51e": g.rd(SEED_AT + 2)},
        "draws": {"count": len(draws), "sequence_sha256": sha(sequence.encode()), "first_draw_with_the_clock_seed": first_seeded,
                  "first": [[e["n"], e["seed_before"], e["value"]] for e in draws[:5]]},
        "pairs": {"players": PLAYERS, "differ": len(differ), "first_differences": differ[:8],
                  "byte1_game_minus_file": dict(delta1.most_common(6)), "byte3_game_values": dict(game3.most_common(6))},
    }


def verify(rec):
    where = "T404 FAILED: "
    if rec.get("schema") != SCHEMA:
        raise SystemExit(where + "schema differs")
    rows = {r["id"]: r for r in rec["rows"]}
    if [r["id"] for r in rec["rows"]] != [c[0] for c in CLOCKS]:
        raise SystemExit(where + "the clocks are not the declared ones")
    for r, (cid, _, clock) in zip(rec["rows"], CLOCKS):
        if r["clock"]["time"] != list(clock) or r["clock"]["date"] != list(DATE):
            raise SystemExit(where + f"{cid}: the clock is not the declared one")
        h, m, s, cs = clock
        if r["draws"]["count"] <= 0 or len(r["draws"]["sequence_sha256"]) != 64 or r["pairs"]["players"] != PLAYERS:
            raise SystemExit(where + f"{cid}: a bad draw or pair record")
        if r["seed_after"]["a51e"] != (s << 8 | cs) or r["draws"]["first_draw_with_the_clock_seed"] is None:
            raise SystemExit(where + f"{cid}: DS:A51E is not the declared second:hundredths, or no draw is seeded by the declared hour:minute")
        if r["pairs"]["differ"] < len(r["pairs"]["first_differences"]):
            raise SystemExit(where + f"{cid}: fewer differences than listed")
    same = lambda a, b: rows[a]["draws"]["sequence_sha256"] == rows[b]["draws"]["sequence_sha256"]
    verdict = {"seconds_do_not_matter": same("c1", "c2"), "minute_matters": not same("c1", "c3"), "hour_matters": not same("c1", "c4")}
    if rec["verdict"] != verdict:
        raise SystemExit(where + f"the verdict {rec['verdict']} is not {verdict}")


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    t323 = load_t323()
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rows = []
        for cid, why, clock in CLOCKS:
            print(f"  {cid}: {clock}", flush=True)
            rows.append(one_run(t323, cid, why, clock))
    same = lambda a, b: rows[a]["draws"]["sequence_sha256"] == rows[b]["draws"]["sequence_sha256"]
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "answers": "set A of runs/T323", "rows": rows,
           "verdict": {"seconds_do_not_matter": same(0, 1), "minute_matters": not same(0, 2), "hour_matters": not same(0, 3)}}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T404 ok: {len(rec['rows'])} clocks, verdict {rec['verdict']}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.run:
        run()
    else:
        check()


if __name__ == "__main__":
    main()
