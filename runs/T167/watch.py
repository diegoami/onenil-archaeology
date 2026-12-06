#!/usr/bin/env python3
"""T167: T160's two Watch-on pairs, with Watch match set to the target's value through the original UI.

    .cache/venv/bin/python runs/T167/watch.py --run [--commit]
    .cache/venv/bin/python runs/T167/watch.py --check

F160: the shipped save and post-purchase-t126 (week 0, Watch match on) differ from their target,
interrupted-week-file (week 4, Watch match off), and before any week only in game-state +0xF2.
Here the declared input is that setting: runtime/emul/configuration.py turns it to the target's
value through Game configuration, then the oracle plays to week 4 as T160 did. One row per pair is
appended to watch-r0001.jsonl; images stay under .cache/oracle/T167 (rule 14). --check validates
the public record without originals and, with them, repeats the shipped save's pair byte for byte.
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


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


chain = module("t160chain", "runs/T160/chain.py")
RECORD = HERE / "watch-r0001.jsonl"
IMAGES = ROOT / ".cache/oracle/T167"
SCHEMA = "watch-input/1"
PAIRS = [("One-Nil96/SAVE1.1-0", "saves/interrupted-week-file/SAVE1.1-0"),
         ("saves/post-purchase-t126/SAVE1.1-0", "saves/interrupted-week-file/SAVE1.1-0")]
REPLAY = PAIRS[0]
# The receipt's route from the oracle's start (main row 17, the box entered at Continue): open,
# Down to Watch match, toggle, Up to Continue, leave. verify() requires this shape, not a key count.
ROUTE = [("Return", cfg.CONTINUE), ("Down", cfg.WATCH_MATCH), ("Return", cfg.WATCH_MATCH),
         ("Up", cfg.CONTINUE), ("Return", cfg.GAME_CONFIGURATION)]


def encoded(row):
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def t160_rows():
    rows = {(r["from"], r["to"]): r for r in chain.recorded()}
    missing = [p for p in PAIRS if p not in rows]
    if missing:
        raise SystemExit(f"T167 FAILED: T160's record lacks {missing}")
    return rows


def difference(image, target):
    import save
    out = []
    for (block, size), offset in zip(save.BLOCKS, chain.offsets()):
        count = sum(a != b for a, b in zip(image[offset:offset + size], target[offset:offset + size]))
        if count:
            out.append({"block": block, "bytes_differing": count, "size": size})
    return out


def run_pair(pair, old, saves, write=True):
    import oracle
    source, target = saves[pair[0]], saves[pair[1]]
    if cfg.sha(source) != old["from_sha256"] or cfg.sha(target) != old["to_sha256"]:
        raise SystemExit(f"T167 FAILED: {pair}: a T160 source/target digest differs")
    want = target[cfg.WATCH]
    o = oracle.Oracle(source)
    setting = cfg.set_watch(o, want)
    earlier = [chain.state(source)]
    earlier[0].key = pair[0]
    outdir = IMAGES / old["from_sha256"][:16]
    if write:
        outdir.mkdir(parents=True, exist_ok=True)
    weeks, image = [], None
    for number in range(1, chain.MAX_WEEKS + 1):
        started = time.monotonic()
        image, info = o.week()
        info["seconds"] = round(time.monotonic() - started)
        info["rules"], state = chain.rules(image, earlier)
        if info["rules"]["errors"]:
            raise SystemExit(f"T167 FAILED: {pair}: rule errors {info['rules']['errors']}")
        earlier.append(state)
        if write:
            (outdir / f"week-{number:02d}-{image[oracle.WEEK]:02d}.1-0").write_bytes(image)
        weeks.append(info)
        print(f"  {pair[0]} -> {pair[1]}: week {image[oracle.WEEK]} in {info['seconds']} s, "
              f"{info['draws']} draws", flush=True)
        if image[oracle.WEEK] == target[oracle.WEEK]:
            break
    else:
        raise SystemExit(f"T167 FAILED: {pair}: week {target[oracle.WEEK]} not reached")
    diff = difference(image, target)
    return {
        "schema": SCHEMA,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "from": pair[0], "from_sha256": old["from_sha256"], "to": pair[1], "to_sha256": old["to_sha256"],
        "t160_record_sha256": cfg.sha(encoded(old)), "start_state_sha256": oracle.START,
        "setting": setting, "weeks": weeks, "final_sha256": cfg.sha(image),
        "verdict": "identical" if image == target else "differs", "differing_blocks": diff,
    }


def verify(old, row, target_week=None):
    where = f"T167 FAILED: {row.get('from')} -> {row.get('to')}: "
    if row.get("schema") != SCHEMA:
        raise SystemExit(where + "schema differs")
    for key in ("from", "from_sha256", "to", "to_sha256"):
        if row[key] != old[key]:
            raise SystemExit(where + f"{key} differs from T160")
    if row["t160_record_sha256"] != cfg.sha(encoded(old)):
        raise SystemExit(where + "the T160 row binding differs")
    s = row["setting"]
    if s["setting"] != "Watch match" or s["before"] != 1 or s["want"] != 0 or s["after"] != 0 or \
            s["draws"] != 0 or s["before_sha256"] != row["from_sha256"]:
        raise SystemExit(where + "the setting receipt is not Watch match 1 -> 0 on the source, without draws")
    if [(k["key"], k["row"]) for k in s["keys"]] != ROUTE or s["main_row_before"] != cfg.GAME_CONFIGURATION:
        raise SystemExit(where + "the setting's keys are not the original menu's declared route")
    if s["after_sha256"] == s["before_sha256"]:
        raise SystemExit(where + "the setting did not change the state")
    weeks = [w["week"] for w in row["weeks"]]
    if weeks != list(range(1, len(weeks) + 1)) or not weeks or \
            (target_week is not None and weeks[-1] != target_week):
        raise SystemExit(where + f"the weeks {weeks} are not 1 to the target's week")
    if any(w["rules"]["errors"] for w in row["weeks"]):
        raise SystemExit(where + "a week has rule errors")
    if row["final_sha256"] != row["weeks"][-1]["image_sha256"]:
        raise SystemExit(where + "the final image is not the last week's")
    if (row["verdict"] == "identical") != (row["final_sha256"] == row["to_sha256"]) or \
            row["verdict"] not in ("identical", "differs") or \
            (row["verdict"] == "identical") == bool(row["differing_blocks"]):
        raise SystemExit(where + "verdict, digests and differing blocks disagree")


def check(saves):
    old, lines = t160_rows(), recorded()
    got = [(r["from"], r["to"]) for r in lines]
    if sorted(got) != sorted(PAIRS):
        raise SystemExit(f"T167 FAILED: the record holds {got}, expected exactly {PAIRS}")
    for row in lines:
        pair = (row["from"], row["to"])
        verify(old[pair], row, saves[pair[1]][144042] if saves else None)
    print(f"T167 record ok: {len(lines)} Watch-on pairs, Watch match set 1 -> 0 through the original menu; "
          + "; ".join(f"{r['from']}: {r['verdict']}" for r in lines))
    if not saves:
        print("T167 skipped original replay: no 96 saves under .cache")
        return
    row = next(r for r in lines if (r["from"], r["to"]) == REPLAY)
    with chain.locked():
        again = run_pair(REPLAY, old[REPLAY], saves, write=False)
    same = ("final_sha256", "verdict", "differing_blocks")
    if any(again[k] != row[k] for k in same) or again["setting"]["after_sha256"] != row["setting"]["after_sha256"] \
            or [w["image_sha256"] for w in again["weeks"]] != [w["image_sha256"] for w in row["weeks"]]:
        raise SystemExit("T167 FAILED: the shipped save's pair did not repeat byte for byte")
    print(f"T167 original check ok: {REPLAY[0]} -> week {again['weeks'][-1]['week']} repeated byte for byte")


def commit():
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"T167: {len(recorded())} Watch-on pairs recorded (append-only)\n\n"
                    "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
                    "Claude-Session: https://claude.ai/code/session_01DzM9LQK8B8GoiMREC2nnAP"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--commit", action="store_true")
    args = parser.parse_args()
    saves = chain.corpus()
    if args.run:
        if not saves:
            raise SystemExit("T167: --run needs the private 96 corpus")
        old = t160_rows()
        done = {(r["from"], r["to"]) for r in recorded()}
        for pair in PAIRS:
            if pair in done:
                continue
            with chain.locked():
                row = run_pair(pair, old[pair], saves)
            with RECORD.open("a") as output:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{pair[0]} -> {pair[1]}: {row['verdict']} "
                  f"{[d['block'] for d in row['differing_blocks']]}", flush=True)
            if args.commit:
                commit()
    if args.check:
        check(saves)


if __name__ == "__main__":
    main()
