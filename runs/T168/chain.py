#!/usr/bin/env python3
"""T168: every T160 pair from its source save under all declared inputs together.

    .cache/venv/bin/python runs/T168/chain.py --run [--commit] [--only NAME]
    .cache/venv/bin/python runs/T168/chain.py --check

The declared inputs: T166's first-eligible-remaining-v2 team selection at the original's refusals
(runtime/emul/team_selection.py) and T167's Watch match setting, set to the target's value before
week 1 when source and target differ (runtime/emul/configuration.py). Both go through the original's
own UI. One append-only row per pair in chain-r0001.jsonl, bound to its T160 row; images stay under
.cache/oracle/T168 (rule 14). --check validates the public record and its agreement with T160, T166
and T167 without originals, and with them repeats the week-4 -> 5 identity pair byte for byte.
"""
import argparse
import copy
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
import team_selection as ts  # noqa: E402


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


t166 = module("t166target", "runs/T166/target.py")
t163, t160 = t166.t163, t166.chain
t167 = module("t167watch", "runs/T167/watch.py")
RECORD = HERE / "chain-r0001.jsonl"
IMAGES = ROOT / ".cache/oracle/T168"
SCHEMA = "all-pairs-declared/1"
RULE = ts.POLICY_V2
KEY_WAITS = t166.KEY_WAITS          # T166: declining substitution offers can exceed T160's 600 waits
WEEK = 144042                       # R32 +0
SEASON_WEEKS = 57                   # the last week: T159 WEEKS = 58 (0-57); T160 played 57, then 0


def encoded(row):
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def source_week(old):
    """The source save's week, as T160's row gives it."""
    if old["weeks"]:
        return old["weeks"][0]["week"] - 1
    return old["stopped"]["week"] - 1


def expected_weeks(start, target):
    """Week numbers from start+1 to target, across the season end (57 -> 0)."""
    out, week = [], start
    while week != target:
        week = 0 if week == SEASON_WEEKS else week + 1
        out.append(week)
        if len(out) > t160.MAX_WEEKS:
            raise ValueError(f"no route from week {start} to {target}")
    return out


def run_pair(old, saves, write=True):
    import oracle
    oracle.MAX_KEY_WAITS = KEY_WAITS
    pair = (old["from"], old["to"])
    source, target = saves[pair[0]], saves[pair[1]]
    if ts.sha(source) != old["from_sha256"] or ts.sha(target) != old["to_sha256"]:
        raise SystemExit(f"T168 FAILED: {pair}: a T160 source/target digest differs")
    o = oracle.Oracle(source, team_policy=RULE)
    setting = cfg.set_watch(o, target[cfg.WATCH]) if source[cfg.WATCH] != target[cfg.WATCH] else None
    earlier = [t160.state(source)]
    earlier[0].key = pair[0]
    outdir = IMAGES / old["from_sha256"][:16]
    if write:
        outdir.mkdir(parents=True, exist_ok=True)
    weeks, image, stopped = [], bytes(source), None
    for number in range(1, t160.MAX_WEEKS + 1):
        started = time.monotonic()
        try:
            image, info = o.week()
        except (oracle.NeedsInput, ts.ChoiceError) as error:    # a refusal v2 cannot answer: a finding
            stopped = {"week": image[WEEK] + 1 if image[WEEK] != SEASON_WEEKS else 0, "screen_line": str(error)}
            break
        info["seconds"] = round(time.monotonic() - started)
        info["rules"], state = t160.rules(image, earlier)
        if info["rules"]["errors"]:
            raise SystemExit(f"T168 FAILED: {pair}: rule errors {info['rules']['errors']}")
        earlier.append(state)
        if write:
            (outdir / f"week-{number:02d}-{image[WEEK]:02d}.1-0").write_bytes(image)
        weeks.append(info)
        print(f"  {pair[0]} -> {pair[1]}: week {image[WEEK]} with {len(info['team_selections'])} "
              f"selections in {info['seconds']} s", flush=True)
        if image[WEEK] == target[WEEK]:
            break
    else:
        raise SystemExit(f"T168 FAILED: {pair}: target week {target[WEEK]} not reached")
    verdict = "stopped" if stopped else ("identical" if image == target else "differs")
    return {
        "schema": SCHEMA, "rule": RULE,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "from": pair[0], "from_sha256": old["from_sha256"], "to": pair[1], "to_sha256": old["to_sha256"],
        "t160_record_sha256": ts.sha(encoded(old)), "start_state_sha256": oracle.START,
        "source_week": source[WEEK], "target_week": target[WEEK], "setting": setting,
        "weeks": weeks, "final_sha256": ts.sha(image), "verdict": verdict, "stopped": stopped,
        "differing_blocks": [] if stopped else t166.difference(image, target),
    }


def verify_setting(row, where):
    s = row["setting"]
    if s is None:
        return
    if s["setting"] != "Watch match" or s["draws"] != 0 or s["before_sha256"] != row["from_sha256"] or \
            s["after"] != s["want"] or s["before"] == s["want"] or s["after_sha256"] == s["before_sha256"]:
        raise SystemExit(where + "the setting receipt is not one draw-free change of Watch match on the source")
    if [(k["key"], k["row"]) for k in s["keys"]] != t167.ROUTE or s["main_row_before"] != cfg.GAME_CONFIGURATION:
        raise SystemExit(where + "the setting's keys are not the original menu's declared route")


def verify(old, row):
    where = f"T168 FAILED: {row.get('from')} -> {row.get('to')}: "
    if row.get("schema") != SCHEMA or row.get("rule") != RULE:
        raise SystemExit(where + "schema or rule differs")
    for key in ("from", "from_sha256", "to", "to_sha256"):
        if row[key] != old[key]:
            raise SystemExit(where + f"{key} differs from T160")
    if row["t160_record_sha256"] != ts.sha(encoded(old)) or row["source_week"] != source_week(old):
        raise SystemExit(where + "the T160 row binding differs")
    verify_setting(row, where)
    weeks = [w["week"] for w in row["weeks"]]
    want = expected_weeks(row["source_week"], row["target_week"])
    if row["verdict"] == "stopped":
        if not row["stopped"] or not row["stopped"].get("screen_line") or weeks != want[:len(weeks)] or \
                len(weeks) == len(want) or row["stopped"]["week"] != want[len(weeks)] or row["differing_blocks"]:
            raise SystemExit(where + "the stopped row is inconsistent")
    elif weeks != want or row["stopped"] is not None:
        raise SystemExit(where + f"the weeks {weeks} are not {want}")
    if any(w["rules"]["errors"] for w in row["weeks"]):
        raise SystemExit(where + "a week has rule errors")
    final = row["weeks"][-1]["image_sha256"] if row["weeks"] else row["from_sha256"]
    if row["final_sha256"] != final:
        raise SystemExit(where + "the final image is not the last week's")
    if row["verdict"] not in ("identical", "differs", "stopped") or \
            (row["verdict"] == "identical") != (row["final_sha256"] == row["to_sha256"]) or \
            (row["verdict"] == "differs") != bool(row["differing_blocks"]):
        raise SystemExit(where + "verdict, digests and differing blocks disagree")
    # T160 played the same source with no input: until the first input, the weeks are T160's.
    for mine, theirs in zip(row["weeks"], old["weeks"]):
        if row["setting"] is not None or mine["team_selections"]:
            break
        if mine["image_sha256"] != theirs["image_sha256"]:
            raise SystemExit(where + f"week {mine['week']} differs from T160's before any declared input")
    if any(w["team_selections"] for w in row["weeks"]) and row["weeks"]:
        # T163's public selection validator, given the pair as a repair row ending on its last week.
        suffix_old = copy.deepcopy(old)
        suffix_old["stopped"] = {"week": row["weeks"][-1]["week"]}
        t163.verify(suffix_old, {
            "schema": "declared-xi-repair/1", "rule": RULE, "from": row["from"], "from_sha256": row["from_sha256"],
            "to": row["to"], "to_sha256": row["to_sha256"], "stopped": suffix_old["stopped"],
            "weeks": row["weeks"], "final_sha256": row["final_sha256"], "verdict": "played-past-stop"})


def agreements(rows, t166_rows, t167_rows):
    """Done-when 3: the earlier partial records' finals, reached again from the source saves."""
    by_pair = {(r["from"], r["to"]): r for r in rows}
    out = []
    for r in t166_rows:
        mine = by_pair[(r["from"], r["to"])]
        if mine["final_sha256"] != r["final_sha256"]:
            raise SystemExit(f"T168 FAILED: {r['from']} -> {r['to']} does not end on T166's final")
        out.append(("T166", r["from"], r["to"]))
    for r in t167_rows:
        if (r["from"], r["to"]) == t167.REPLAY:
            if by_pair[(r["from"], r["to"])]["final_sha256"] != r["final_sha256"]:
                raise SystemExit(f"T168 FAILED: {r['from']} does not end on T167's final")
            out.append(("T167", r["from"], r["to"]))
    identity = by_pair[t160.IDENTITY]
    if identity["verdict"] != "identical":
        raise SystemExit("T168 FAILED: the identity pair is not identical")
    return out


def check(saves):
    old = {(r["from"], r["to"]): r for r in t160.recorded()}
    rows = recorded()
    got = [(r["from"], r["to"]) for r in rows]
    if sorted(got) != sorted(old) or len(got) != len(set(got)):
        raise SystemExit(f"T168 FAILED: the record holds {len(got)} pairs, not T160's {len(old)}")
    for row in rows:
        verify(old[(row["from"], row["to"])], row)
    agreed = agreements(rows, t166.recorded(), t167.recorded())
    counts = {v: sum(r["verdict"] == v for r in rows) for v in ("identical", "differs", "stopped")}
    print(f"T168 record ok: {len(rows)} pairs ({counts['identical']} identical, {counts['differs']} differ, "
          f"{counts['stopped']} stopped); {len(agreed)} earlier finals reached again; "
          f"{sum(len(w['team_selections']) for r in rows for w in r['weeks'])} declared selections, "
          f"{sum(r['setting'] is not None for r in rows)} settings")
    if not saves:
        print("T168 skipped original replay: no 96 saves under .cache")
        return
    with t160.locked():
        again = run_pair(old[t160.IDENTITY], saves, write=False)
    row = next(r for r in rows if (r["from"], r["to"]) == t160.IDENTITY)
    if again["final_sha256"] != row["final_sha256"] or again["verdict"] != "identical":
        raise SystemExit("T168 FAILED: the identity pair did not repeat")
    print("T168 original check ok: the week-4 -> 5 identity pair repeated byte for byte")


def commit():
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"T168: {len(recorded())} pairs recorded (append-only)\n\n"
                    "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
                    "Claude-Session: https://claude.ai/code/session_01DzM9LQK8B8GoiMREC2nnAP"],
                   cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--only")
    args = parser.parse_args()
    saves = t160.corpus()
    if args.run:
        if not saves:
            raise SystemExit("T168: --run needs the private 96 corpus")
        done = {(r["from"], r["to"]) for r in recorded()}
        # Short pairs first, so the first milestone lands early.
        for old in sorted(t160.recorded(), key=lambda r: len(expected_weeks(source_week(r), saves[r["to"]][WEEK]))):
            pair = (old["from"], old["to"])
            if pair in done or (args.only and args.only not in pair[0] and args.only not in pair[1]):
                continue
            with t160.locked():
                row = run_pair(old, saves)
            with RECORD.open("a") as output:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{pair[0]} -> {pair[1]}: {row['verdict']} "
                  f"{[d['block'] for d in row['differing_blocks']]} {row['stopped'] or ''}", flush=True)
            if args.commit:
                commit()
    if args.check:
        check(saves)


if __name__ == "__main__":
    main()
