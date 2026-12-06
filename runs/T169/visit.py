#!/usr/bin/env python3
"""T169: post-league30 -> new-season, with a visit to the Players screen after the season end.

    .cache/venv/bin/python runs/T169/visit.py --run [--commit]
    .cache/venv/bin/python runs/T169/visit.py --check

F168: the pair's two weeks (57, then 0) need no declared input, and the oracle's week 0 differs from
the human's new-season save only in the human club's record (8 bytes of [DS:D7C2]). Here the oracle
plays the two weeks from the source, requires T168's week digests, then visits Players and leaves
(runtime/emul/squad_visit.py) by one declared route per row. Images stay under .cache/oracle/T169
(rule 14). --check validates the public record without originals and, with them, repeats the
main-menu route byte for byte.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
import configuration as cfg  # noqa: E402
import squad_visit as sv  # noqa: E402
import team_selection as ts  # noqa: E402


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


t168 = module("t168chain", "runs/T168/chain.py")
t160, t166 = t168.t160, t168.t166
RECORD = HERE / "visit-r0001.jsonl"
IMAGES = ROOT / ".cache/oracle/T169"
SCHEMA = "players-visit/1"
PAIR = ("saves/post-league30/SAVE1.1-0", "saves/new-season/SAVE1.1-0")
REPLAY = "menu"
WEEK = t168.WEEK


def encoded(row):
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def t168_row():
    rows = [r for r in t168.recorded() if (r["from"], r["to"]) == PAIR]
    if len(rows) != 1:
        raise SystemExit(f"T169 FAILED: T168's record holds {len(rows)} rows for {PAIR}")
    return rows[0]


def run_route(old, saves, route, write=True):
    import oracle
    source, target = saves[PAIR[0]], saves[PAIR[1]]
    if ts.sha(source) != old["from_sha256"] or ts.sha(target) != old["to_sha256"]:
        raise SystemExit("T169 FAILED: a T168 source/target digest differs")
    o = oracle.Oracle(source)
    earlier = [t160.state(source)]
    earlier[0].key = PAIR[0]
    outdir = IMAGES / route
    if write:
        outdir.mkdir(parents=True, exist_ok=True)
    weeks, image = [], bytes(source)
    for number in range(1, len(old["weeks"]) + 1):
        started = time.monotonic()
        image, info = o.week()
        rules, state = t160.rules(image, earlier)
        if rules["errors"]:
            raise SystemExit(f"T169 FAILED: rule errors {rules['errors']}")
        earlier.append(state)
        if write:
            (outdir / f"week-{number:02d}-{image[WEEK]:02d}.1-0").write_bytes(image)
        weeks.append({"week": image[WEEK], "image_sha256": info["image_sha256"], "draws": info["draws"],
                      "seconds": round(time.monotonic() - started), "rules": rules,
                      "team_selections": info["team_selections"]})
        print(f"  {route}: week {image[WEEK]} in {weeks[-1]['seconds']} s", flush=True)
    receipt = sv.visit(o, route)
    final = o.image()
    if write:
        (outdir / "visited.1-0").write_bytes(final)
    return {
        "schema": SCHEMA, "route": route,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "from": PAIR[0], "from_sha256": old["from_sha256"], "to": PAIR[1], "to_sha256": old["to_sha256"],
        "t168_record_sha256": ts.sha(encoded(old)), "start_state_sha256": oracle.START,
        "weeks": weeks, "visit": receipt, "final_sha256": ts.sha(final),
        "verdict": "identical" if final == target else "differs",
        "differing_blocks": t166.difference(final, target),
    }


def route_keys(route, keys):
    """The receipt's keys follow the declared route: (Up|Down)* Return at row 3, or the spacebar."""
    names = [k["key"] for k in keys]
    if route == "space":
        return names == ["space", "Escape"]
    moves = names[:-2]
    return names[-2:] == ["Return", "Escape"] and len(set(moves)) <= 1 and \
        set(moves) <= {"Up", "Down"} and keys[-2]["row"] == sv.PLAYERS


def verify(old, row):
    where = f"T169 FAILED: route {row.get('route')}: "
    if row.get("schema") != SCHEMA or row.get("route") not in sv.ROUTES:
        raise SystemExit(where + "schema or route differs")
    for key in ("from", "from_sha256", "to", "to_sha256"):
        if row[key] != old[key]:
            raise SystemExit(where + f"{key} differs from T168")
    if row["t168_record_sha256"] != ts.sha(encoded(old)):
        raise SystemExit(where + "the T168 row binding differs")
    if [(w["week"], w["image_sha256"]) for w in row["weeks"]] != \
            [(w["week"], w["image_sha256"]) for w in old["weeks"]]:
        raise SystemExit(where + "the weeks are not T168's")
    if any(w["rules"]["errors"] or w["team_selections"] for w in row["weeks"]):
        raise SystemExit(where + "a week has rule errors or a team selection")
    v = row["visit"]
    if v["route"] != row["route"] or v["before_sha256"] != row["weeks"][-1]["image_sha256"] or \
            v["after_sha256"] != row["final_sha256"] or v["draws"] != 0:
        raise SystemExit(where + "the visit is not one draw-free step from the last week to the final image")
    if not route_keys(row["route"], v["keys"]):
        raise SystemExit(where + "the visit's keys are not the declared route")
    if v["differing_blocks"] not in ([], [ts.BLOCK], ["[DS:D7BA]", ts.BLOCK]) or \
            sorted(v["roster_before"]) != sorted(v["roster_after"]) or \
            v["count_after"] != sum(1 for pid in v["roster_after"] if pid):
        raise SystemExit(where + "the visit changed more than the squad order and its count")
    if (row["verdict"] == "identical") != (row["final_sha256"] == row["to_sha256"]) or \
            row["verdict"] not in ("identical", "differs") or \
            (row["verdict"] == "identical") == bool(row["differing_blocks"]):
        raise SystemExit(where + "verdict, digests and differing blocks disagree")


def check(saves):
    old, rows = t168_row(), recorded()
    if sorted(r["route"] for r in rows) != sorted(sv.ROUTES):
        raise SystemExit(f"T169 FAILED: the record holds routes {[r['route'] for r in rows]}, not {sv.ROUTES}")
    for row in rows:
        verify(old, row)
        if row["verdict"] != "identical":
            raise SystemExit(f"T169 FAILED: route {row['route']} {row['verdict']}: {row['differing_blocks']}")
    v = rows[0]["visit"]
    print(f"T169 record ok: {len(rows)} routes, both identical to {PAIR[1]} after T168's weeks "
          f"{[w['week'] for w in old['weeks']]}; +0x32 {v['count_before']} -> {v['count_after']}, no draw")
    if not saves:
        print("T169 skipped original replay: no 96 saves under .cache")
        return
    row = next(r for r in rows if r["route"] == REPLAY)
    with t160.locked():
        again = run_route(old, saves, REPLAY, write=False)
    if again["final_sha256"] != row["final_sha256"] or again["verdict"] != row["verdict"] or \
            [w["image_sha256"] for w in again["weeks"]] != [w["image_sha256"] for w in row["weeks"]]:
        raise SystemExit("T169 FAILED: the main-menu route did not repeat byte for byte")
    print(f"T169 original check ok: the {REPLAY} route repeated byte for byte ({again['verdict']})")


def commit():
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"T169: {len(recorded())} visit routes recorded (append-only)\n\n"
                    "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
                    "Claude-Session: https://claude.ai/code/session_01DzM9LQK8B8GoiMREC2nnAP"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--commit", action="store_true")
    args = parser.parse_args()
    saves = t160.corpus()
    if args.run:
        if not saves:
            raise SystemExit("T169: --run needs the private 96 corpus")
        old = t168_row()
        done = {r["route"] for r in recorded()}
        for route in sv.ROUTES:
            if route in done:
                continue
            with t160.locked():
                row = run_route(old, saves, route)
            verify(old, row)
            with RECORD.open("a") as output:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{route}: {row['verdict']} {[d['block'] for d in row['differing_blocks']]}", flush=True)
            if args.commit:
                commit()
    if args.check:
        check(saves)


if __name__ == "__main__":
    main()
