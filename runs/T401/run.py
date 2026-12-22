#!/usr/bin/env python3
"""T401: the new-game oracle record for ENGL-94, ITAL-94 and SCOT-94 (T323 recorded ENGL-95 only).

    python3 runs/T401/run.py --plan
    python3 runs/T401/run.py --run [--set ID ...]     append one row per answer set not yet recorded (refuses to overwrite a recorded set)
    python3 runs/T401/run.py --blocks                 derive the per-block digests of the recorded sets from the private images
    python3 runs/T401/run.py --check                  the record's consistency (public); with the originals, the first row repeated byte for byte

The harness is T323's (`runs/T323/run.py`: the Unicorn machine of runtime/emul from the pinned title state, keys only: `n`, Return on the game name, the declared season row, ONE player, the declared club, the default manager name, the declared nationality; the
week-0 image; Watch match off through the original's own menu, T167; weeks 1-4 through the week oracle, T160), with three changes: the declared answers are those of the other three league files (the season rows ENGLAND 1993/94, ITALY 1993/94, SCOTLAND 1993/94),
the club browser's division is read from its box (SERIE A is not an English name) and **the DOS clock is declared** (T404: the new game's `Randomize` reads it): date 1995-08-01 (a Tuesday) and time 10:00:00.00 in every row. The files' layouts are F411's (the pool size N from each
header; R13 on move by N + 1 - 26,043).

A row holds: the declared answers and clock, every key with the screen digest and the cumulative RNG draw count after it, the week-0 image's digest and size, the setting's receipt and each week's image digest, draws, key waits and decoded result. Images stay under
.cache/oracle/T401 (rule 14), digests only here. Captures take .cache/capture.lock (rule 18).
"""
import argparse
import fcntl
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "data"), str(ROOT / "runs" / "T323")]
spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
t323 = importlib.util.module_from_spec(spec)
sys.modules["t323_run"] = t323
spec.loader.exec_module(t323)

RECORD = HERE / "newgame-r0001.jsonl"
BLOCKS = HERE / "blocks-r0001.jsonl"
IMAGES = CACHE / "oracle" / "T401"
SCHEMA = "newgame-oracle/2"
CLOCK = {"date": (1995, 8, 1, 2), "time": (10, 0, 0, 0)}
SETS = [
    {"id": "D", "league": "ENGL-94.DAT", "season": "ENGLAND 1993/94", "players": "ONE", "division": "PREMIER LEAGUE", "club": "Arsenal", "manager": "default", "nationality": "ENGLAND"},
    {"id": "E", "league": "ITAL-94.DAT", "season": "ITALY 1993/94", "players": "ONE", "division": "SERIE A", "club": "AC Milan", "manager": "default", "nationality": "ITALY"},
    {"id": "F", "league": "SCOT-94.DAT", "season": "SCOTLAND 1993/94", "players": "ONE", "division": "PREMIER LEAGUE", "club": "Rangers", "manager": "default", "nationality": "SCOTLAND"},
]
SET_KEYS = t323.SET_KEYS
WEEKS = t323.WEEKS
IMAGE_SIZE = t323.IMAGE_SIZE


def division_of(screen):
    """The division the club browser shows: the label of its box (`│ SERIE A         │`), whatever the league."""
    for line in screen.lines()[2:3]:
        parts = line.split("│")
        if len(parts) > 2 and parts[1].strip():
            return " ".join(parts[1].split())
    return ""


class ClockedNewGame(t323.NewGame):
    def __init__(self, declared):
        super().__init__(declared)
        self.g.clock = {"date": CLOCK["date"], "time": CLOCK["time"]}


t323.division_of = division_of
t323.NewGame = ClockedNewGame
t323.IMAGES = IMAGES


def recorded(path=RECORD):
    return t323.recorded(path)


def run_set(declared, write=True):
    row = t323.run_set(declared, write)
    row["schema"] = SCHEMA
    row["clock"] = {"date": list(CLOCK["date"]), "time": list(CLOCK["time"])}
    return row


def verify(row, declared=None):
    where = f"T401 FAILED: set {row.get('declared', {}).get('id')}: "
    if row.get("schema") != SCHEMA:
        raise SystemExit(where + "schema differs")
    d = row["declared"]
    plan = {s["id"]: s for s in SETS}
    if list(d) != list(SET_KEYS) or d["id"] not in plan or d["players"] != "ONE" or d != {k: plan[d["id"]][k] for k in SET_KEYS}:
        raise SystemExit(where + "the declared answers are not the plan's")
    if declared is not None and d != {k: declared[k] for k in SET_KEYS}:
        raise SystemExit(where + "the declared answers differ from the plan")
    if row["clock"] != {"date": list(CLOCK["date"]), "time": list(CLOCK["time"])}:
        raise SystemExit(where + "the clock is not the declared one")
    if row["start_state_sha256"] != t323.STATE or row["start_state_drive"] != t323.STATE_DRIVE:
        raise SystemExit(where + "the start state is not the pinned title state")
    keys = [s["key"] for s in row["stages"]]
    notes = [s["note"] for s in row["stages"]]
    if keys[:2] != ["n", "Return"] or notes[0] != "load question: no, a new game" or notes[1] != "game name: the default":
        raise SystemExit(where + "the route does not begin with n and Return on the default name")
    tail = ["season: " + d["season"], "players: ONE", "club: " + d["club"], "manager name: the default", "nationality: " + d["nationality"]]
    picked = [n for n in notes if n.split(":")[0] in ("season", "players", "club", "manager name", "nationality")]
    if picked != tail:
        raise SystemExit(where + f"the answers pressed {picked} are not the declared {tail}")
    draws = [s["draws"] for s in row["stages"]]
    if draws != sorted(draws) or any(not isinstance(x, int) for x in draws):
        raise SystemExit(where + "the cumulative draw counts decrease")
    w0 = row["week0"]
    if w0["size"] != IMAGE_SIZE or w0["week"] != 0 or d["league"] not in w0["league_files"] or w0["unsupported"] or w0["draws"] != draws[-1] or len(w0["image_sha256"]) != 64:
        raise SystemExit(where + "the week-0 record is wrong (size, week byte, league file, draws, services)")
    menu = w0["menu"]
    if menu["team"] != d["club"] or menu["season"] != d["season"].split()[-1] or menu["game_name"] != "SAVE1":
        raise SystemExit(where + f"the main menu shows {menu}, not the declared club in {d['season'].split()[-1]} as SAVE1")
    s = row["setting"]
    if s["setting"] != "Watch match" or s["want"] != 0 or s["after"] != 0 or s["draws"] != 0 or s["before_sha256"] != w0["image_sha256"] or s["after_sha256"] == s["before_sha256"] and s["before"] != 0:
        raise SystemExit(where + "the setting receipt is not Watch match off on the week-0 image, without draws")
    weeks = [x["week"] for x in row["weeks"]]
    if weeks != list(range(1, WEEKS + 1)):
        raise SystemExit(where + f"the weeks {weeks} are not 1 to {WEEKS}")
    if any(len(x["image_sha256"]) != 64 or x["draws"] < 0 or x["unsupported"] for x in row["weeks"]):
        raise SystemExit(where + "a week has a bad digest or an unsupported service")
    if row["final_sha256"] != row["weeks"][-1]["image_sha256"]:
        raise SystemExit(where + "the final image is not the last week's")


def locked():
    return t323.locked()


def check(replay=True):
    lines = recorded()
    if not lines:
        raise SystemExit("T401 FAILED: the record is empty")
    ids = [r["declared"]["id"] for r in lines]
    if len(set(ids)) != len(ids) or any(i not in {s["id"] for s in SETS} for i in ids):
        raise SystemExit(f"T401 FAILED: the record's sets {ids} repeat or are not declared")
    plan = {s["id"]: s for s in SETS}
    for row in lines:
        verify(row, plan[row["declared"]["id"]])
    print(f"T401 record ok: {len(lines)} answer sets ({', '.join(ids)}); week-0 images " + "; ".join(f"{r['declared']['id']} {r['week0']['draws']} draws" for r in lines))
    rows = {r["declared"]["id"]: r for r in lines}
    blocks = recorded(BLOCKS)
    for rec in blocks:
        t323.verify_blocks(rec, rows[rec["set"]])
    print(f"T401 blocks ok: {len(blocks)} sets of per-block digests (weeks 0-{WEEKS}, 28 blocks each)")
    if replay:
        for rec in blocks:
            again = t323.block_row(rows[rec["set"]])
            if again is not None and again != rec:
                raise SystemExit(f"T401 FAILED: set {rec['set']}: the private images' block digests differ")
    try:
        import match
        match.find_state(t323.STATE)
        available = (CACHE / "One-Nil96" / "1-0.EXE").exists()
    except (SystemExit, ImportError):
        available = False
    if not (replay and available):
        print("T401 skipped original replay: no title state or game files under .cache")
        return
    row = lines[0]
    with locked():
        again = run_set(next(s for s in SETS if s["id"] == row["declared"]["id"]), write=False)
    if any(again[k] != row[k] for k in t323.SAME) or again["week0"]["image_sha256"] != row["week0"]["image_sha256"] or \
            [(w["image_sha256"], w["draws"]) for w in again["weeks"]] != [(w["image_sha256"], w["draws"]) for w in row["weeks"]]:
        raise SystemExit("T401 FAILED: the first row did not repeat byte for byte")
    print(f"T401 original check ok: set {row['declared']['id']} repeated byte for byte (week 0 and weeks 1-{WEEKS}, {row['week0']['draws']} draws to the first menu)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", action="store_true")
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--no-replay", action="store_true")
    p.add_argument("--blocks", action="store_true")
    p.add_argument("--set", action="append")
    a = p.parse_args()
    if a.plan:
        for s in SETS:
            print(json.dumps(s))
    if a.run:
        done = {r["declared"]["id"] for r in recorded()}
        for s in SETS:
            if s["id"] in done or (a.set and s["id"] not in a.set):
                continue
            with locked():
                row = run_set(s)
            with RECORD.open("a") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"set {s['id']} recorded: week 0 {row['week0']['image_sha256'][:16]}, {row['week0']['draws']} draws; final {row['final_sha256'][:16]}", flush=True)
    if a.blocks:
        have = {r["set"] for r in recorded(BLOCKS)}
        for row in recorded():
            if row["declared"]["id"] in have:
                continue
            rec = t323.block_row(row)
            if rec is None:
                raise SystemExit(f"T401: set {row['declared']['id']}: the private images are not under {IMAGES}")
            with BLOCKS.open("a") as out:
                out.write(json.dumps(rec) + "\n")
            print(f"blocks of set {rec['set']} recorded")
    if a.check:
        check(replay=not a.no_replay)


if __name__ == "__main__":
    main()
